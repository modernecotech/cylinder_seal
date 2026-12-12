"""Six policy responses to demographic growth and fiscal stress, on the common 129 settings."""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from math import fsum
from pathlib import Path

from household.batch import sources as inherited
from inputs.transition import RESIDUALS, require
from model import Data
from renewal.batch import conditions
from run import digest
from services import DESIGN, ROOT, RULES
from services.case import simulate


def sources():
    return inherited() | {
        "services/" + k: digest(ROOT / k) for k in ("design.json", "__init__.py", "batch.py", "case.py")
    }


def keys():
    for path in DESIGN["populations"]:
        for name in DESIGN["packages"]:
            for rule in RULES:
                yield path, name, rule


def evaluate(base, setting, population, package, rule):
    cell, values = setting
    d, result = simulate(base, values, package, population, rule)
    years = result["annual"]
    months = result["monthly"]
    require(
        len(years) == 25 and len(months) == 300 and len(result["wallets"]) == 16200,
        "incomplete account",
    )
    g = d.g

    def total(key):
        return fsum(y[key] for y in years)

    def flow(key):
        return fsum(m[key] for m in months)

    start = years[0]
    end = years[-1]
    target = g["services"] * 1e6 / start["population"]
    controls = []
    old = 0
    for y in years:
        monthly = months[12 * (y["year"] - 2027) : 12 * (y["year"] - 2026)]
        require(abs(y["service_target_m"] - y["population"] * target / 1e6) < 1e-6, "moving target")
        require(
            abs(y["service_paid_m"] + y["service_gap"] - g["services"] - y["service_order_m"]) < 1e-6,
            "service split",
        )
        require(y["service_order_m"] <= y["cancelled_m"] + 1e-6, "unbacked service")
        require(
            abs(y["service_jobs"] - y["funded_extra_m"] * y["essential"] * RULES[rule]["jobs_m"])
            < 1e-5,
            "jobs",
        )
        for m in monthly:
            require(
                m["extra_paid_m"] <= m["service_order_m"] + 1e-6
                and m["cancelled_m"] <= m["ordinary_base_m"] * RULES[rule]["cap"] + 1e-6,
                "unfunded order",
            )
            require(
                abs(m["arrears_m"] - old - m["delayed_m"] + m["arrears_paid_m"]) < 1e-6, "arrears roll"
            )
            old = m["arrears_m"]
        if not cell:
            controls.append(
                dict(
                    population=population,
                    package=package,
                    rule=rule,
                    year=y["year"],
                    residents=y["population"],
                    paid_usd_person=y["service_paid_m"] * 1e6 / y["population"],
                    target_usd_person=target,
                    **{
                        k: y[k]
                        for k in (
                            "access",
                            "service_target_m",
                            "service_paid_m",
                            "service_gap",
                            "service_order_m",
                            "cancelled_m",
                            "funded_extra_m",
                            "lost_build_jobs",
                            "service_jobs",
                            "employment",
                            "household_gap",
                            "debt",
                            "arrears",
                            "essential",
                            "reliability",
                            "water_short",
                        )
                    },
                )
            )
    low_gap = fsum(
        r["people"] * r["unmet_usd_person"] / 1e6
        for r in result["households"]
        if r["group"] == "Lower income"
    )
    row = dict(
        cell=cell,
        package=package,
        population=population,
        rule=rule,
        **values,
        birth=d.p["defaults"]["birth"],
        residents_2050=years[-2]["population"],
        residents_2051=end["population"],
        target_usd_person=target,
        paid_2051_usd_person=end["service_paid_m"] * 1e6 / end["population"],
        access_2051=end["access"],
        worst_access=min(y["access"] for y in years),
        target_m=total("service_target_m"),
        paid_m=total("service_paid_m"),
        ordered_m=total("service_order_m"),
        extra_paid_m=total("funded_extra_m"),
        cancelled_m=total("cancelled_m"),
        ordinary_m=flow("ordinary_base_m"),
        service_gap_m=total("service_gap"),
        unbudgeted_m=fsum(
            max(0, y["service_target_m"] - g["services"] - y["service_order_m"]) for y in years
        ),
        missed_months=sum(m["service_target_m"] - m["service_paid_m"] > 1e-6 for m in months),
        unpaid_months=sum(m["service_gap_m"] > 1e-6 for m in months),
        brake_years=total("finance_brake"),
        peak_arrears_m=max(m["arrears_m"] for m in months),
        closing_arrears_m=end["arrears"],
        closing_debt_m=end["debt"],
        closing_contingency_m=months[-1]["contingency_m"],
        financing_m=total("financing"),
        interest_m=flow("interest_m"),
        peak_fx_gap_m=max(m["fx_gap_m"] for m in months),
        imports_m=total("fx"),
        fx_switch_m=flow("service_fx_change_m"),
        job_years=total("employment"),
        build_loss=total("lost_build_jobs"),
        service_jobs=total("service_jobs"),
        gap_m=total("household_gap"),
        lower_gap_m=low_gap,
        spent_m=total("actual_spending"),
        programme_capital_m=total("committed"),
        contracts_m=total("contract"),
        other_programme_m=total("training") + total("overlap") + total("protection"),
        existing_m=total("legacy"),
        unreplaced_m=total("lapsed"),
        upkeep_gap_m=total("maintenance_deferred"),
        water_short_mm3=total("water_short"),
        unserved_gwh=flow("unserved_gwh"),
        care_place_years=total("paid_care_places"),
    )
    errors = {k: max(abs(m[k + "_residual"]) for m in months) for k in RESIDUALS}
    return row, controls, errors


def one(setting):
    base = Data()
    rows = []
    controls = []
    residuals = dict.fromkeys(RESIDUALS, 0)
    for key in keys():
        try:
            row, records, errors = evaluate(base, setting, *key)
        except Exception as exc:
            raise ValueError((setting[0], key)) from exc
        rows.append(row)
        controls.extend(records)
        for k, err in errors.items():
            residuals[k] = max(residuals[k], err)
    return rows, controls, residuals


def writer(stream, rows):
    w = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    w.writeheader()
    return w


def build(out, workers):
    require(workers > 0, "positive worker count")
    out.mkdir(parents=True, exist_ok=False)
    before = sources()
    residuals = dict.fromkeys(RESIDUALS, 0)
    with ProcessPoolExecutor(workers) as pool, (out / "runs.partial").open("w", newline="") as f:
        for i, (rows, history, errors) in enumerate(pool.map(one, conditions())):
            if not i:
                w = writer(f, rows)
                with (out / "annual.csv").open("w", newline="") as a:
                    writer(a, history).writerows(history)
            w.writerows(rows)
            for key, err in errors.items():
                residuals[key] = max(residuals[key], err)
            if not i % 8:
                print(i + 1, "settings", (i + 1) * len(rows), "runs", flush=True)
    require(before == sources(), "changed sources")
    (out / "residuals.json").write_text(json.dumps(residuals, sort_keys=True, indent=2) + "\n")
    (out / "runs.partial").rename(out / "runs.csv")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--workers", type=int, default=4)
    args = cli.parse_args()
    build(args.directory, args.workers)
