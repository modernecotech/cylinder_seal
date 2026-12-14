"""Sweep the existing export investment control in the coupled national simulation."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from itertools import product
from pathlib import Path

from iraq.life import compare
from iraq.life.catalogue import DESIGN, PATHS
from iraq.life.publish import OPTIONS

# Every path orders the cost of living. Change only the share and the named stress.
CASES = ("living", "drawdown", "limited", "stress")


def investment_path(args):
    population, case, share = args
    policy = OPTIONS[case]["policy"] | {"monthly_iqd": None}
    data = compare(population=population, policy=policy, changes={"exportFund": share})
    rows = []
    for y, m in zip(data["national"][1:], data["programme_annual"], strict=True):
        rows.append(
            dict(
                population=population,
                case=case,
                export_allocation_pct=share,
                year=m["year"],
                coverage_pct=100 * m["covered"],
                all_monthly_costs_covered=int(m["cash_failed_people"] == 0),
                all_orders_filled=int(m["physical_gap_m"] < 1e-7),
                residents_with_shortfall=m["cash_failed_people"],
                real_shortage_bn=m["real_shortage_m"] / 1000,
                monthly_iqd=m["guarantee_iqd"],
                monthly_at_opening_prices_iqd=m["real_credit_iqd"],
                monthly_need_iqd=m["required_iqd"],
                outstanding_trillion_iqd=m["issue_stock_m"] * 0.0013,
                unfilled_claims_trillion_iqd=m["guarantee_arrears_m"] * 0.0013,
                annual_inflation_pct=m["inflation"] * 100,
                retail_index=m["retail_index"],
                **{
                    k: y[k]
                    for k in (
                        "annual_household_use_per_resident_usd",
                        "household_bn",
                        "annual_real_gdp_bn",
                        "remaining_gap",
                        "closing_fx_bn",
                        "exports_bn",
                        "imports_bn",
                        "domestic_capacity_bn",
                        "investment_bn",
                        "trade_bn",
                        "oil_bn",
                        "renewal_paid_bn",
                        "upkeep_bn",
                    )
                },
            )
        )
    return rows


def render(rows, target, population):
    terms = {case: OPTIONS[case]["policy"] | {"monthly_iqd": None} for case in CASES}
    data = dict(
        population=population,
        label=PATHS[population]["label"],
        reference=DESIGN["build"]["exportFund"],
        terms=terms,
        keys=list(rows[0]),
        rows=[list(row.values()) for row in rows],
    )
    source = Path(__file__).parent / "iraq" / "investment.html"
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as out:
        out.write(
            source.read_text(encoding="utf-8").replace("__GRID__", text.replace("<", r"\u003c"))
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--population", choices=PATHS, default="fall1")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--out", type=Path, required=True, help="new CSV file")
    parser.add_argument("--html", type=Path, help="new interactive report alongside the CSV")
    args = parser.parse_args()
    if args.html and (args.html.exists() or args.html.resolve() == args.out.resolve()):
        parser.error("Use a separate new HTML file")
    if args.jobs < 1 or args.out.exists():
        parser.error("Use a positive job count and a new output file")
    control = DESIGN["controls"]["exportFund"]
    shares = range(control["min"], control["max"] + 1, control["step"])
    grid = product([args.population], CASES, shares)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows = [row for path in pool.map(investment_path, grid) for row in path]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    if args.html:
        render(rows, args.html, args.population)
    print(f"{len(CASES) * len(shares)} paths, {len(rows)} annual records in {args.out}")


if __name__ == "__main__":
    main()
