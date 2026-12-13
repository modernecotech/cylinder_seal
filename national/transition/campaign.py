"""Matched institutional contrasts. Preserve failures, distinguish designs from futures."""

import argparse
from itertools import product
from math import fsum
from statistics import fmean

from coupled.search import encode
from inputs.ensemble import batches, paired, frontier
from inputs.transition import require
from society.archive import save, read
from transition.config import FUTURES, LABELS, ROOT
from transition.pathway import run
from transition.public import PHYSICAL
from transition.pinned.settlement import same_production

RESULT = ROOT / "results.parquet"
LEVELS = "automated_pct work_mh secure_h low_secure_h carer_secure_h owner_secure_h essential_pct inequality_h idle_h free_h paid_h healthy_ha participants service_pct liquid_usd".split()
FLOWS = "power_gwh water_mm3 input_m redirected_m automation_m fee_m automation_tax_m lost_income_m compensation_m compensation_gap_m dividend_m profit_m cooperative_m benefit_m research_m failed_m trials failed reject_t recovered_t cell_orders_mwh output_h contribution_m tax_m firm_change_m change_va_m".split()
STOCKS = "old_arrears_m programme_arrears_m total_debt_m external_gap_m reserve_m unrecovered_m next_upkeep_m renewal_m".split()
REGIMES = {
    "standard": {},
    "lean": {
        "credit_m": 0,
        "service_m": 6500,
        "tax": 0.05,
        "overlap": 1,
        "budget_m": 14000,
    },
}


def designs():
    cases = {}
    for level, owner, learn, regime, price, time in product(
        LABELS["levels"],
        LABELS["policies"],
        LABELS["research"],
        REGIMES,
        ("rebate", "markup"),
        ("responsive", "fixed"),
    ):
        d = "-".join([level, owner, learn, regime, price, time])
        options = REGIMES[regime].copy()
        if price == "markup":
            options.update(price_share=0)
        if time == "fixed":
            options.update(choice=0.42, security_response=0)
        cases[d] = (level, owner, learn, options)
    return cases


def tidy(row):
    return {k: round(v, 6) if type(v) is float else v for k, v in row.items()}


def summary(d, f, a):
    row = {"design": d, "future": f, "status": "ok"}
    row.update({k: a[-1][k] for k in LEVELS + STOCKS})
    row.update({"mean_" + k: fmean(r[k] for r in a) for k in LEVELS})
    row.update({"total_" + k: fsum(r[k] for r in a) for k in FLOWS})
    for k in ("secure_h", "low_secure_h", "essential_pct"):
        row["delta_" + k] = a[-1][k] - a[0][k]
        row["worst_" + k] = min(r[k] for r in a)
    row["qualified_years"] = sum(r["cell_ready"] for r in a)
    row["max_finance_gap_m"] = max(
        max(
            r[k]
            for k in [
                "old_arrears_m",
                "programme_arrears_m",
                "overdue_m",
                "external_gap_m",
            ]
        )
        for r in a
    )
    return tidy(row)


def evaluate(f):
    rows = []
    matches = {}
    for d, (level, owner, learn, opts) in designs().items():
        try:
            a = run(f, level, owner, learn, opts)["annual"]
            key = tuple(d.split("-")[i] for i in (0, 2, 3, 4, 5))
            quantities = [{k: r[k] for k in ("year", *PHYSICAL)} for r in a]
            if key in matches:
                same_production(matches[key], quantities, PHYSICAL)
            else:
                matches[key] = quantities
            rows.append(summary(d, f, a))
        except (ArithmeticError, ValueError) as e:
            rows.append(dict(design=d, future=f, status="failed", error=str(e)))
    return rows


def compare(rows):
    cases = designs()
    failures = paired(rows, cases, FUTURES, LEVELS + STOCKS)
    require(not failures, "failed paths " + str(list(failures.items())[:4]))
    groups = {d: [] for d in cases}
    for r in rows:
        groups[r["design"]].append(r)
    table = []
    points = {}
    for d, group in groups.items():
        row = tidy(
            dict(
                design=d,
                mean_secure_h=fmean(r["mean_secure_h"] for r in group),
                worst_low_secure_h=min(r["low_secure_h"] for r in group),
                mean_input_m=fmean(r["total_input_m"] for r in group),
                mean_water_mm3=fmean(r["total_water_mm3"] for r in group),
                gained=sum(r["delta_secure_h"] > 0 for r in group),
                shared_gains=sum(
                    min(r["delta_secure_h"], r["delta_low_secure_h"]) > 0 for r in group
                ),
                gaps=sum(r["max_finance_gap_m"] > 1e-4 for r in group),
            )
        )
        table.append(row)
        points[d] = (
            row["mean_secure_h"],
            row["worst_low_secure_h"],
            -row["mean_input_m"],
            -row["mean_water_mm3"],
        )
    best = frontier(points)
    return [r | {"frontier": int(r["design"] in best)} for r in table]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    records = []
    for rows in batches(evaluate, list(FUTURES), args.jobs):
        print(
            rows[0]["future"],
            len(rows),
            "errors",
            sum(r["status"] != "ok" for r in rows),
            flush=True,
        )
        records += rows
    records.sort(key=lambda r: (r["design"], r["future"]))
    if not args.check:
        save(RESULT, records)
    require(read(RESULT) == records, "archive differs")
    table = compare(records)
    filename = ROOT / "comparison.csv"
    if not args.check:
        filename.write_bytes(encode(table))
    require(filename.read_bytes() == encode(table), "trade-offs differ")
    print(
        len(records), "paths.", sum(r["frontier"] for r in table), "undominated designs"
    )


if __name__ == "__main__":
    main()
