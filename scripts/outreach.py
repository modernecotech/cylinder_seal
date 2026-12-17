"""Replay the customer networks and the cost of wider distribution against open wallet demand."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum
import json

from render_readme import ROOT, table
from iraq.life import outreach_terms, replay
from iraq.life.outreach import cases, compare
from iraq.life.security import assess


def evaluate(case):
    name, response, channel, terms = case
    r = replay(**terms)
    status = assess(r)
    annual = []
    for y in r["national"][1:]:
        year = y["year"]
        m = [x for x in r["programme_monthly"] if x["year"] == year]
        q = [x for x in r.get("programme_buyer_orders", []) if x["year"] == year]
        # Account for oil extraction inputs among remaining imports. The
        # non-crude balance excludes oil receipts and includes every import.
        direct = y["inputs_bn"] + y["fees_bn"]
        retained = y["exports_bn"] - direct
        other = y["imports_bn"] - direct - y["consumer_imports_bn"]
        annual.append(
            dict(
                case=name,
                response_pct=response,
                distribution=channel,
                year=year,
                **{
                    k: y[k]
                    for k in (
                        "exports_bn",
                        "inputs_bn",
                        "fees_bn",
                        "consumer_imports_bn",
                        "capital_imports_bn",
                        "service_imports_bn",
                        "operating_imports_bn",
                        "imports_bn",
                        "investment_bn",
                        "household_bn",
                        "closing_fx_bn",
                        "denied_bn",
                        "wallet_unfilled_bn",
                        "household_unmet_bn",
                        "bridge_debt_bn",
                        "annual_household_use_per_resident_usd",
                        "resident_distribution_bn",
                    )
                },
                retained_noncrude_bn=retained,
                other_imports_bn=other,
                balance_bn=y["exports_bn"] - y["imports_bn"],
                local_pct=100 * y["local_household_bn"] / y["household_bn"],
                named_suppliers_bn=fsum(
                    x["filled_bn"] for x in r["programme_domestic_bids"] if x["year"] == year
                ),
                care_pct=100 * y["care_need_share"],
                elected_imports_bn=fsum(x.get("wallet_import_paid_m", 0) for x in m) / 1000,
                delayed_elected_bn=fsum(
                    x.get("wallet_import_order_m", 0) - x.get("wallet_import_paid_m", 0) for x in m
                )
                / 1000,
                local_work_iqd_m=fsum(
                    x["domestic_iqd_m"] for x in r.get("programme_market_work", []) if x["year"] == year
                ),
                foreign_work_m=1000 * y.get("market_fx_bn", 0),
                **{
                    k + "_m": 1000 * fsum(x[k + "_bn"] for x in q)
                    for k in (
                        "collected",
                        "repeat_collected",
                        "returned",
                        "unpaid",
                        "lost_capacity",
                        "retained",
                    )
                },
                missed_months_run=status["short_months"],
                settled_run=status["settled"],
                lowest_opening_margin_run_bn=status["minimum_timing_margin_bn"],
                universal_access_verified=status["universal_access_verified"],
            )
        )
    network = []
    if name in ("Eleven partners", "Earnings based"):
        for p in r["programme_market_plans"]:
            year, place = p["year"], p["project"]
            orders = [
                q for q in r["programme_buyer_orders"] if q["year"] == year and q["project"] == place
            ]
            work = [w for w in r["programme_market_work"] if w["year"] == year and w["project"] == place]
            network.append(
                dict(
                    case=name,
                    **p,
                    domestic_iqd_m=fsum(x["domestic_iqd_m"] for x in work),
                    foreign_m=fsum(x["foreign_usd_m"] for x in work),
                    **{
                        k + "_m": 1000 * fsum(x[k + "_bn"] for x in orders)
                        for k in ("repeat_collected", "lost_capacity", "returned", "unpaid", "retained")
                    },
                    funded_months=sum(
                        1 for x in work if x["purpose"] == "Sales and aftercare" and x["funded_share"]
                    ),
                )
            )
    return annual, network


def study(jobs):
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(evaluate, cases()))
    rows = [r for annual, _ in results for r in annual]
    if len({(r["case"], r["response_pct"], r["distribution"], r["year"]) for r in rows}) != 24 * len(
        results
    ):
        raise ValueError("missing or overlapping annual trade comparisons")
    base = {(r["response_pct"], r["year"]): r for r in rows if r["case"] == "Reference"}
    wallet = {
        (r["response_pct"], r["year"]): r
        for r in rows
        if r["case"] == "Open wallet" and r["distribution"] == 130
    }
    for r in rows:
        k = r["response_pct"], r["year"]
        r.update(compare(r, base[k], wallet[k]))
    return rows, [r for _, network in results for r in network]


def chart(rows):
    """Two matched paths. A positive annual flow can precede a recovery in reserves."""
    cases = [(136, "#9d421b"), (140, "#00645b")]
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 430" role="img" aria-labelledby="title desc">',
        '<title id="title">Can a better trade year restore earlier reserve losses?</title>',
        '<desc id="desc">Both scenarios improve the trade balance by 2050. At index 136 closing reserves still trail Basket first. At 140 reserves end above the reference.</desc>',
        '<rect width="980" height="430" rx="15" fill="#f6f7f4"/>',
        '<g font-family="Arial,sans-serif" fill="#102e39">',
    ]

    def label(x, y, text, size=16, style=""):
        lines.append(f'<text x="{x}" y="{y}" font-size="{size}" {style}>{text}</text>')

    label(30, 40, "Can a better trade year restore earlier reserve losses?", 26, 'font-weight="bold"')
    label(
        30,
        71,
        "Change from Basket first, $bn at 2024 prices • Import wins the wallet bid • Standard response",
        17,
    )
    for i, (index, color) in enumerate(cases):
        left = 31 + 260 * i
        lines.append(f'<path d="M{left} 104h37" stroke="{color}" stroke-width="4"/>')
        label(left + 49, 110, f"Distribution index {index}", 17, f'fill="{color}" font-weight="bold"')
    for j, (field, title, marks) in enumerate(
        [
            ("balance_change_bn", "Annual non-crude trade balance", [-10, 0, 10, 20, 25]),
            ("reserves_change_bn", "Foreign reserves at year end", [-50, -25, 0, 25, 40]),
        ]
    ):
        left = 69 + 480 * j

        def x(t):
            return left + 340 * t / 23

        def y(v):
            return 366 - 175 * (v - marks[0]) / (marks[-1] - marks[0])

        label(left - 38, 157, title, 19, 'font-weight="bold"')
        for grid in marks:
            color = "#72858b" if grid == 0 else "#c4cecc"
            lines.append(f'<path d="M{left} {y(grid):.1f}h340" stroke="{color}"/>')
            label(left - 10, y(grid) + 5, grid, 14, 'text-anchor="end"')
        for k in (0, 8, 16, 23):
            label(x(k), 398, 2027 + k, 15, 'text-anchor="middle"')
        for index, color in cases:
            data = [
                r[field]
                for r in rows
                if r["case"] == "Open wallet" and r["response_pct"] == 100 and r["distribution"] == index
            ]
            points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(data))
            lines.append(
                f'<polyline points="{points}" stroke="{color}" stroke-width="3.5" fill="none"/>'
            )
            label(
                x(23) + 7, y(data[-1]) + 6, f"{data[-1]:+.1f}", 16, f'fill="{color}" font-weight="bold"'
            )
    return "\n".join(lines + ["</g></svg>", ""])


def publication(jobs):
    annual, network = study(jobs)
    return {
        "diagrams/iraq-trade-balance.svg": chart(annual),
        "data/iraq-outreach.csv": table(annual),
        "data/iraq-outreach-projects.csv": table(network),
        "data/iraq-outreach-terms.json": json.dumps(outreach_terms(), indent=2, ensure_ascii=False)
        + "\n",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for file, content in publication(args.jobs).items():
        p = ROOT / "docs" / file
        if not args.check:
            p.write_text(content)
        elif p.read_text() != content:
            raise SystemExit("Stale international distribution study in " + file)
    print("Checked open wallet FX and distribution against 11 international partners")
