"""Recompute household spending, production and fiscal consequences in each national run."""

import argparse
import csv
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import fsum
from pathlib import Path

from household import DESIGN, GROUPS, ROOT, RULES
from household.case import simulate
from inputs.transition import RESIDUALS, require
from model import Data
from renewal.batch import conditions
from run import digest
from synergy import MODE
from synergy.batch import provenance
from upkeep.analyse import flags
from upkeep.batch import measure_run


def sources():
    return provenance() | {
        "household/" + k: digest(ROOT / k)
        for k in ("__init__.py", "batch.py", "case.py", "ihses.csv", "design.json")
    }


def evaluate(base, setting, name, rule, baseline):
    cell, values = setting
    cap = 0 if name == "Continuation" else DESIGN["limit_m"]
    data, result = simulate(base, values, name, rule, cap or 130)
    detail, errors, baseline = measure_run(
        data, setting, name, cap, MODE if cap else "standard", baseline, result
    )
    verdict = flags(detail)
    years = result["annual"]
    months = result["monthly"]
    wallets = result.get("wallets", [])
    include = RULES[rule][2] != "pooled"
    count = 0 if not include else 3 if rule == "bands" else 54
    require(len(wallets) == 300 * count, "wallet rows")
    for row in months:
        require(abs(row["household_cash_change_m"]) < 1e-6, "unclosed household cash")
    initial = data.p["household_savings_m"]
    closing = months[-1]["savings_m"]
    draws = fsum(m["savings_draw_m"] for m in months)
    deposits = fsum(m.get("savings_deposit_m", 0) for m in months)
    require(abs(initial + deposits - draws - closing) < 1e-5, "stock change")

    def total(k):
        return fsum(a[k] for a in years)

    groups = Counter()
    for r in result["households"]:
        if r["people"] > 0:
            groups[r["group"]] += r["people"] * r["unmet_usd_person"] / 1e6
    require(abs(fsum(groups.values()) - total("household_gap")) < 1e-5, "incidence")
    keys = (
        "extra_job_years",
        "extra_bill_relief_m",
        "extra_imports_m",
        "extra_unmet_spending_m",
        "extra_purchases_m",
        "extra_water_mm3",
        "mean_reliability_change_pp",
        "contract_m",
        "capital_m",
        "other_transition_m",
        "existing_m",
        "unreplaced_m",
        "maintenance_deferred_m",
        "unfunded_renewal_provision_m",
        "peak_arrears_m",
        "closing_debt_m",
        "peak_unmet_household_m",
    )
    row = dict(
        cell=cell,
        rule=rule,
        package=name,
        limit_m=cap,
        **values,
        **{k: detail[k] for k in keys},
        protected=int(verdict["protected"]),
        shared=int(verdict["shared"]),
        wallet_count=count,
        transfer_share=data.p.get("transfer_cash_share", 1),
        private_residual_m=data.private_income,
        gap_2027_m=years[0]["household_gap"],
        gap_2051_m=years[-1]["household_gap"],
        gap_m=total("household_gap"),
        spent_m=total("actual_spending"),
        income_m=fsum(y["income"] * y["population"] / 1e6 for y in years),
        saved_m=deposits,
        draw_m=draws,
        closing_m=closing,
        redirect_m=fsum(m.get("redirected_m", 0) for m in months),
        lower_gap_m=groups[GROUPS[0]],
        middle_gap_m=groups[GROUPS[1]],
        higher_gap_m=groups[GROUPS[2]],
        job_years=total("employment"),
        care_place_years=total("paid_care_places"),
        additional_participant_years=total("additional_participants"),
        industry_sales_m=total("nonfarm_sales"),
        fee_m=total("fees"),
        fx_m=total("fx"),
        initial_demand_ratio=years[0]["actual_spending"]
        / (years[0]["household_gap"] + years[0]["actual_spending"]),
    )
    by_area = []
    if not cell and count == 54:
        areas = {}
        for r in wallets:
            area = areas.setdefault((r["area"], r["group"]), Counter())
            for k in ("income_m", "redirect_m", "spent_m", "gap_m", "target_m"):
                area[k] += r[k]
            area["closing_m"] = r["closing_m"]
            if r["year"] == 2027:
                area["people_2027"] = r["people"]
                area["gap_2027_m"] += r["gap_m"]
        by_area = [dict(rule=rule, package=name, area=a, group=g, **s) for (a, g), s in areas.items()]
    return row, by_area, errors, baseline


def one(setting):
    data = Data()
    rows = []
    areas = []
    maxima = dict.fromkeys(RESIDUALS, 0)
    for rule in RULES:
        baseline = None
        for name in DESIGN["packages"]:
            try:
                row, detail, errors, baseline = evaluate(data, setting, name, rule, baseline)
            except Exception as exc:
                raise ValueError((setting[0], name, rule)) from exc
            rows.append(row)
            areas.extend(detail)
            for k, v in errors.items():
                maxima[k] = max(maxima[k], v)
    return rows, areas, maxima


def build(out, workers):
    require(workers > 0, "positive worker count required")
    out.mkdir(parents=True, exist_ok=False)
    before = sources()
    maxima = dict.fromkeys(RESIDUALS, 0)
    with ProcessPoolExecutor(workers) as pool, (out / "runs.partial").open("w", newline="") as f:
        for i, (rows, areas, errors) in enumerate(pool.map(one, conditions())):
            if i == 0:
                w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
                w.writeheader()
                with (out / "areas.csv").open("w", newline="") as area:
                    a = csv.DictWriter(area, list(areas[0]), lineterminator="\n")
                    a.writeheader()
                    a.writerows(areas)
            w.writerows(rows)
            for k, v in errors.items():
                require(0 <= v < 1e-5, "unbalanced " + k)
                maxima[k] = max(v, maxima[k])
            if i % 8 == 0:
                print(i + 1, "settings", (i + 1) * len(rows), "runs", flush=True)
    require(before == sources(), "changed inputs")
    (out / "residuals.json").write_text(json.dumps(maxima, sort_keys=True, indent=2) + "\n")
    (out / "runs.partial").rename(out / "runs.csv")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--workers", type=int, default=4)
    args = cli.parse_args()
    build(args.directory, args.workers)
