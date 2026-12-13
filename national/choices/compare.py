"""Small matched changes to assumptions. No thresholds are interpreted as approval criteria."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from math import fsum
from pathlib import Path

from choices import PROFILES, ROOT, run
from inputs.transition import RESIDUALS, require
from model import HERE, Data
from engine.programmes import simulate_policy
from renewal.batch import conditions
from run import digest, inputs
from sweep.analyse import csv_bytes

TESTS = json.loads((ROOT / "tests.json").read_bytes())
TOL = 1e-5
CAUSES = ("policy", "resources", "finance", "economics")


def variants():
    for key in PROFILES:
        yield key, key, {}, "normal", "" if key == "reference" else "reference"
    yield from TESTS["experiments"]


def money(rows, key):
    return fsum(x[key] for x in rows)


def describe(name, profile, changed, condition, against, result):
    years, month, funds, bids = (
        result[k] for k in ("annual", "monthly", "funding", "applications")
    )
    require(len(years) == len(funds) == 25 and len(month) == 300, "incomplete horizon")
    count = Counter(x["cause"] for x in bids if x["unfilled_m"] > 1e-6)
    require(count.keys() <= set(CAUSES), "unexplained rejection")
    equity = (
        PROFILES[profile].get("equity_m", 0)
        if "equity_m" not in changed
        else changed["equity_m"]
    )
    for f in funds:
        equity -= f["equity_m"] + f["equity_cure_m"]
        require(abs(equity - f["remaining_equity_m"]) < TOL, "owner cash")
    for y, f in zip(years, funds, strict=True):
        charges = fsum(
            y[k]
            for k in (
                "committed",
                "contract",
                "legacy",
                "training",
                "overlap",
                "protection",
            )
        )
        require(abs(charges - y["ceiling"]) < TOL, "reallocation")
        require(
            abs(
                f["prior_tax_m"]
                + f["tax_saved_m"]
                - f["earmark_used_m"]
                - f["closing_tax_m"]
            )
            < TOL,
            "earmark",
        )
    for k in RESIDUALS:
        require(max(abs(x[k + "_residual"]) for x in month) < TOL, "balance " + k)
    row = {
        "name": name,
        "against": against,
        "profile": profile,
        "condition": condition,
        "public_m": money(years, "committed"),
        "contracts_m": money(years, "contract"),
        "workshop_capital_m": money(years, "private_m"),
        "equity_m": money(funds, "equity_m"),
        "debt_support_m": money(funds, "equity_cure_m"),
        "retained_m": money(funds, "retained_used_m"),
        "prior_revenue_m": money(funds, "earmark_used_m"),
        "earmarked_m": money(funds, "tax_saved_m"),
        "remaining_earmark_m": funds[-1]["closing_tax_m"],
        "sales_m": money(funds, "sales_m"),
        "repairs": money(funds, "orders"),
        "shop_job_years": money(funds, "service_jobs"),
        "job_years": money(years, "employment"),
        "workshop_tax_m": money(funds, "workshop_tax_m"),
        "programme_tax_m": money(years, "programme_tax_m"),
        "workshop_wage_premium_m": money(years, "workshop_wage_premium_m"),
        "shop_energy_gwh": money(funds, "workshop_power_gwh"),
        "shop_water_mm3": money(funds, "workshop_water_mm3"),
        "imports_m": money(years, "fx"),
        "sovereign_debt_m": years[-1]["debt"],
        "peak_arrears_m": max(m["arrears_m"] for m in month),
        "peak_unpaid_term_m": max(f["overdue_m"] for f in funds),
        "closing_unpaid_term_m": funds[-1]["overdue_m"],
        "owner_working_peak_m": max(f["working_close_m"] for f in funds),
        "working_loan_peak_m": max(x["working_credit_m"] for x in month),
        "renewal_m": money(years, "renewal"),
        "shop_renewals_m": money(funds, "renewal_spent_m"),
        "lapsed_m": money(years, "lapsed"),
        "workshop_lapsed_m": fsum(
            x["lapsed"] for x in result["firms"] if x["id"] == "workshop"
        ),
        "mean_reliability": money(years, "reliability") / 25,
        "access_2051": years[-1]["access"],
        "income_2051": years[-1]["income"],
        "survey_difference_m": money(years, "survey_difference_m"),
        **{cause + "_bids": count[cause] for cause in CAUSES},
    }
    first = funds[0]
    row.update(
        first_workshop_m=first["expansion_m"],
        first_foreign_m=first["foreign_new_m"],
        first_national_fx_m=first["national_fx_m"],
        first_held_fx_m=first["held_used_m"],
        first_project_fx_m=first["direct_fx_m"],
        first_imports_m=first["purchase_imports_m"],
        opening_reserves_m=first["opening_reserves_m"],
        reserve_floor_m=first["reserve_floor_m"],
        closing_reserves_m=years[-1]["reserves"],
        floor_bids=sum(x["detail"] == "reserve floor" for x in bids),
        direct_capital_fx_m=money(funds, "direct_fx_m"),
        national_capital_fx_m=money(funds, "national_fx_m"),
        held_capital_fx_m=money(funds, "held_used_m"),
        infra_closing_m=funds[-1]["infra_closing_m"],
        public_debt_total_m=years[-1]["public_debt_total_m"],
        chain_active_m2=funds[-1].get("chain_active_m2", 0),
        chain_job_years=money(years, "chain_jobs"),
        **{
            k: money(funds, k)
            for k in (
                "infra_capital_m",
                "infra_grant_m",
                "infra_new_m",
                "infra_paid_m",
                "infra_interest_m",
                "infra_revaluation_m",
            )
        },
        **{
            "chain_" + k: fsum(b.get("chain_" + k, 0) for b in funds)
            for k in (
                "sales_m",
                "wages_m",
                "shade_m2",
                "waste_t",
                "power_gwh",
                "water_mm3",
                "tax_m",
                "feed_t",
                "reprocessed_t",
                "capital_m",
                "imports_m",
                "unserved_m2",
            )
        },
    )
    for source in ("bank", "foreign"):
        for key in ("new", "paid", "interest", "interest_due", "revaluation"):
            field = source + "_" + key + "_m"
            row[field] = money(funds, field)
        row[source + "_closing_m"] = funds[-1][source + "_closing_m"]
    return row


def replay(data):
    """Replay the actual Maintenance example without the workshop or new finance options."""
    rows = []
    values = dict(conditions())[530]
    for threshold in (0.50, 0.47, None):
        old = data.p
        try:
            data.p = old | {"access_floor": threshold or 0}
            r = simulate_policy(data, values, "Maintenance", 130, "half")
        finally:
            data.p = old
        last = None
        for y in r["annual"]:
            rows.append(
                {
                    "threshold": threshold if threshold else "off",
                    "year": y["year"],
                    "prior_access": last["access"] if last else 1,
                    "opening_fund_m": last["fund"] if last else 0,
                    "expiry_m": y["renewal_due"],
                    "bought_m": y["renewal"] + y["public_renewal"],
                    "gap_m": y["lapsed"],
                    "access": y["access"],
                    "access_hold": int(
                        threshold is not None
                        and last is not None
                        and last["access"] < threshold
                    ),
                }
            )
            last = y
    return rows


def build():
    data = Data()
    rows = {}
    applications = []
    funding = []
    chain = []
    delta = []
    for args in variants():
        name, profile, changes, condition, against = args
        result = run(
            data, profile, paths=TESTS["conditions"][condition], changes=changes
        )
        require(name not in rows, "duplicate policy id")
        rows[name] = r = describe(*args, result)
        if against:
            base = rows[against]
            delta.append(
                {
                    "name": name,
                    "against": against,
                    **{k: r[k] - base[k] for k in r if type(r[k]) in (int, float)},
                }
            )
        for x in result["applications"]:
            applications.append(
                {
                    "name": name,
                    **{
                        k: x[k]
                        for k in (
                            "year",
                            "id",
                            "proposed_m",
                            "delivered_m",
                            "unfilled_m",
                            "cause",
                            "detail",
                            "opening_renewal_m",
                            "expiring_m",
                            "opening_reserves_m",
                            "reserve_floor_m",
                            "national_fx_m",
                            "project_fx_m",
                            "held_fx_m",
                            "imports_m",
                            "infrastructure_m",
                            "grid_offer_m",
                            "crew_hold",
                            "expected_unit_margin",
                            "access_veto",
                            "wage_veto",
                            "payment_exposure",
                            "prior_access",
                            "prior_wage_cover",
                            "prior_arrears_m",
                        )
                    },
                }
            )
        for x in result["funding"]:
            funding.append({"name": name, **x})
        for x in result.get("chain", ()):
            chain.append({"name": name, **x})
    columns = dict.fromkeys((k for x in funding for k in x), 0)
    outputs = {
        "chain.csv": csv_bytes(chain),
        "results.csv": csv_bytes(list(rows.values())),
        "changes.csv": csv_bytes(delta),
        "decisions.csv": csv_bytes(applications),
        "financing.csv": csv_bytes([columns | x for x in funding]),
        "hold.csv": csv_bytes(replay(data)),
    }
    require(len(funding) == len(rows) * 25, "incomplete funding records")
    stamps = {
        "experiments": len(rows),
        "historical_replays": 3,
        "inputs": inputs()
        | {
            str(p.relative_to(HERE)): digest(p)
            for p in [
                *sorted(ROOT.glob("*.py")),
                *sorted(ROOT.glob("*.json")),
                HERE / "upkeep/design.json",
                HERE / "household/design.json",
                HERE / "renewal/batch.py",
                HERE / "renewal/design.json",
                HERE / "sweep/analyse.py",
                HERE / "sweep/batch.py",
                HERE / "sweep/design.json",
            ]
        },
        "outputs": {k: sha256(raw).hexdigest() for k, raw in outputs.items()},
    }
    outputs["receipt.json"] = (
        json.dumps(stamps, indent=2, sort_keys=True) + "\n"
    ).encode()
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    results = build()
    if not args.check:
        args.out.mkdir(exist_ok=True, parents=True)
    for key, content in results.items():
        path = args.out / key
        if args.check:
            require(path.read_bytes() == content, "mismatch " + key)
        else:
            path.write_bytes(content)
    print(
        f"{len(list(variants()))} policy cases and three historical access replays verified"
    )
