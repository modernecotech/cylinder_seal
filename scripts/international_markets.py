"""Reproduce the 19 cfb612f review cases and compare funded international partnerships."""

import argparse
import csv
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from io import StringIO
from math import fsum

from render_readme import ROOT, table
from iraq.life import default_terms, replay, international_terms, wallet_terms
from iraq.life.security import assess
from iraq.life.catalogue import PRODUCTS, FORMATS


# Preserve the supplied market diagnostic's definitions and scenario names.
def scenarios():
    # The channel and service values are indices in the source model.
    # No claim is made that the same effort in different countries is equal.
    for name, change, dedicated, competition in [
        ("Basket first", {}, {}, {}),
        ("Half support effectiveness", {"uplift": 50}, {}, {}),
        ("Zero support effectiveness", {"uplift": 0}, {}, {}),
        ("No resident attendance", {"attend": 0}, {}, {}),
        ("Half resident attendance", {"attend": 50}, {}, {}),
        ("Less distribution", {"channel": 100}, {"channel_pct": 100}, {}),
        ("Maximum distribution", {"channel": 200}, {"channel_pct": 200}, {}),
        ("Standard after-sales", {"service": 100}, {}, {}),
        ("Zero after-sales", {"service": 0}, {}, {}),
        ("No targeted distribution premium", {}, {"response": 0}, {}),
        ("Rival benchmark 10% cheaper", {}, {}, {"rival_price": 0.9}),
        ("Parity for new domestic supplier investment", {}, {}, {"allowance_pct": 0}),
        ("Parity plus cheaper rival", {}, {}, {"allowance_pct": 0, "rival_price": 0.9}),
        (
            "Parity plus cheaper rival and maximum distribution",
            {"channel": 200},
            {"channel_pct": 200},
            {"allowance_pct": 0, "rival_price": 0.9},
        ),
        ("Smaller buyer budgets", {"orders": 75}, {}, {}),
        ("Less contestable demand", {"contest": 20}, {}, {}),
        ("Rival export response", {"reaction": 10}, {}, {}),
        (
            "Rival export response plus maximum distribution",
            {"reaction": 10, "channel": 200},
            {"channel_pct": 200},
            {},
        ),
        ("Weaker demand and response to commercial support", {"orders": 75, "uplift": 50}, {}, {}),
    ]:
        t = default_terms()
        t["changes"].update(change)
        t["policy"]["service_push"].update(dedicated)
        t["policy"]["competition"].update(competition)
        yield name, t


def summarise(name, r):
    s = assess(r)
    assert len(r["programme_monthly"]) == 288
    no_price = {p["name"] for p in PRODUCTS if not p.get("reference_price")}
    for y in r["national"][1:]:
        year = y["year"]
        trade = [x for x in r["trade"] if x["year"] == year]
        acts = [x for x in r["activities"] if x["year"] == year]
        bids = [x for x in r["programme_domestic_bids"] if x["year"] == year]
        assert len(trade) == len(PRODUCTS) and len(acts) == len(FORMATS)
        sale = {x["product"]: x["sold_bn"] for x in trade}

        def total(k):
            return fsum(x[k] for x in trade)

        months = [m for m in r["programme_monthly"] if m["year"] == year]

        def flow(key):
            return fsum(m[key] / m["retail_price"] for m in months) / 1000

        issued = flow("issued_m")
        ordinary = y["household_bn"] - issued
        assert issued <= y["local_household_bn"] + 1e-6 and ordinary > 0
        yield dict(
            case=name,
            year=year,
            exports_bn=y["exports_bn"],
            service_exports_bn=y["service_exports_bn"],
            imports_bn=y["imports_bn"],
            consumer_imports_bn=y["consumer_imports_bn"],
            export_fx_after_direct_costs_bn=y["net_export_fx_bn"],
            noncrude_exports_minus_total_imports_bn=y["exports_bn"] - y["imports_bn"],
            sales_fees_bn=y["fees_bn"],
            household_purchases_bn=y["household_bn"],
            local_household_bn=y["local_household_bn"],
            direct_local_pct=100 * y["local_household_bn"] / y["household_bn"]
            if y["household_bn"]
            else "",
            basic_delivery_bn=flow("current_issue_m"),
            optional_delivery_bn=flow("family_issue_m"),
            issue_linked_pct=100 * issued / y["household_bn"],
            ordinary_direct_local_pct=100 * (y["local_household_bn"] - issued) / ordinary,
            annual_purchases_per_person_usd=y["annual_household_use_per_resident_usd"],
            new_exports_bn=total("new_bn"),
            repeat_exports_bn=total("repeat_bn"),
            catalogue_sales_bn=total("sold_bn"),
            no_reference_price_sales_bn=fsum(sale[k] for k in no_price),
            domestic_bid_filled_bn=fsum(x["filled_bn"] for x in bids),
            domestic_bid_requested_bn=fsum(x["requested_bn"] for x in bids),
            domestic_bid_investment_bn=fsum(x["capital_bn"] for x in bids),
            local_activity_rights_bn=fsum(x["rights_bn"] for x in acts),
            visitor_trips_m=y["travel_trips_m"],
            travel_sales_bn=y["travel_sales_bn"],
            food_exports_bn=sale["Branded packaged food"],
            clothing_exports_bn=sale["Clothing & footwear"],
            education_exports_bn=sale["Higher education & learning"],
            media_exports_bn=sale["Books, publishing & information"],
            automation_exports_bn=sale["Robotics & automation"],
            min_opening_margin_entire_run_bn=s["minimum_timing_margin_bn"],
            missed_months_entire_run=s["short_months"],
            status="completed",
        )


def trials():
    yield "Three partnerships", international_terms()
    t = international_terms()
    t["policy"]["international"]["wait_for_capacity"] = True
    yield "Launch with capacity", t
    t = international_terms()
    t["policy"]["international"]["fund"] = False
    yield "No programme", t
    t = international_terms()
    t["policy"]["international"]["response"] = 0
    yield "No customer response", t
    t = international_terms()
    for b in t["policy"]["international"]["buyers"]:
        b["collection"] = 0
    yield "Unpaid pilots", t
    for use in (False, True):
        t = international_terms()
        for b in t["policy"]["international"]["buyers"]:
            if b["id"] in ("jo-grocery", "ae-fashion", "in-fillings", "in-equipment"):
                b.update(duty=0.1, origin_verified=use, utilisation=0.8)
        yield ("Verified origin" if use else "Unverified origin"), t
    yield "Open wallet imports", wallet_terms()
    t = wallet_terms()
    t["policy"]["open_wallet"]["home"].update(maintenance=0)
    yield "Open wallet local service", t
    t = wallet_terms()
    t["policy"]["open_wallet"].update(willingness=5)
    yield "Open wallet decline", t


def by_country(records):
    programmes = {}
    for place in international_terms()["policy"]["international"]["projects"]:
        rows = []
        for year in range(2027, 2051):

            def sums(dataset, keys):
                selected = [r for r in records[dataset] if r["year"] == year and r["project"] == place]
                return [
                    round(fsum(r[k] for r in selected) * (1000 if k.endswith("_bn") else 1), 6)
                    for k in keys
                ]

            rows.append(
                sums("market-work", ("domestic_iqd_m", "foreign_usd_m"))
                + sums(
                    "buyer-orders",
                    (
                        "first_collected_bn",
                        "repeat_collected_bn",
                        "returned_bn",
                        "unpaid_bn",
                        "retained_bn",
                    ),
                )
            )
        programmes[place] = rows
    return programmes


def programme(r):
    work = defaultdict(list)
    for b in r["programme_market_work"]:
        work[b["year"], b["project"], b["purpose"]].append(b)
    totals = []
    for (year, project, line), bills in work.items():
        totals.append(
            dict(
                year=year,
                project=project,
                purpose=line,
                earliest_response=bills[0]["earliest_response"],
                **{
                    k: fsum(b[k] for b in bills)
                    for k in ("local_bid_m", "foreign_bid_m", "domestic_iqd_m", "foreign_usd_m")
                },
            )
        )
    return totals


def evaluate(entry):
    name, t = entry
    r = replay(**t)
    stats = list(summarise(name, r))
    orders = r.get("programme_buyer_orders", [])
    for a, y in zip(stats, r["national"][1:], strict=True):
        months = [m for m in r["programme_monthly"] if m["year"] == a["year"]]
        q = [x for x in orders if x["year"] == a["year"]]

        def amount(k):
            return fsum(x[k + "_bn"] for x in q) * 1000

        def paid(k):
            return fsum(m.get(k + "_m", 0) for m in months)

        a.update(
            lead_sales_m=amount("first_collected"),
            renewal_sales_m=amount("repeat_collected"),
            collected_m=amount("collected"),
            returned_m=amount("returned"),
            unpaid_m=amount("unpaid"),
            unshipped_m=amount("lost_capacity"),
            allocated_cost_m=amount("fees") + amount("imports"),
            domestic_contract_usd_m=paid("market_local"),
            development_fx_m=paid("market_fx"),
            retained_pilot_fx_m=amount("retained") - paid("market_fx"),
            wallet_distribution_m=paid("wallet_paid"),
            wallet_imports_m=paid("wallet_import_paid"),
            wallet_declined_m=paid("wallet_declined"),
            issue_stock_m=months[-1]["issue_stock_m"],
            earnings_bn=(paid("private_earnings") + paid("salary")) / 1000,
            public_care_pct=100 * y["care_need_share"],
            water_short_mm3=paid("water_short_mm3"),
            unserved_gwh=fsum(m["unserved_gwh"] for m in months),
            **{
                k: y[k]
                for k in (
                    "common_export_stock_bn",
                    "resident_distribution_bn",
                    "common_dividend_bn",
                    "resident_savings_bn",
                    "closing_fx_bn",
                    "environment_bn",
                    "cultural_provided_h",
                )
            },
        )
    records = {"buyer-orders": orders, "market-work": programme(r)} if orders else {}
    details = by_country(records) if records else {}
    if name != "Three partnerships":
        return stats, {}, details
    prices = {p["name"]: p for p in PRODUCTS}
    evidence = []
    for f in r["trade"]:
        if f["year"] == 2050:
            p = prices[f["product"]]
            evidence.append(
                dict(
                    product=f["product"],
                    unit=p["unit"],
                    reference_price=p.get("reference_price") or "",
                    capacity_bn=f["capacity_bn"],
                    sales_bn=f["sold_bn"],
                    pilot_receipts_m=1000 * f.get("market_collected_bn", 0),
                    evidence="Catalogue quote only"
                    if p.get("reference_price")
                    else "No reference price",
                )
            )
    return (
        stats,
        records
        | {
            "market-attribution": r["programme_market_attribution"],
            "market-evidence": evidence,
        },
        details,
    )


def detailed(rows):
    # An invoice share can be less than one dollar. Keep enough digits for reconciliation.
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow({k: round(v, 12) if isinstance(v, float) else v for k, v in r.items()})
    return stream.getvalue()


def chart(annual):
    """Compare the same nine buyer groups with two funding schedules."""
    from itertools import accumulate

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 420" role="img" aria-labelledby="title desc">',
        '<title id="title">When should Iraq start paying for overseas sales work?</title>',
        '<desc id="desc">Cumulative foreign selling bills and the change in national FX after direct export costs, compared with reserving the same buyers without paying for the programme.</desc>',
        '<rect width="960" height="420" fill="#f5f7f5" rx="16"/>',
        '<g font-family="Arial, sans-serif" fill="#102e39">',
    ]

    def label(x, y, body, size=16, other=""):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" {other}>{body}</text>')

    label(30, 39, "When should Iraq start paying for overseas sales work?", 26, 'font-weight="bold"')
    label(30, 70, "Cumulative amounts in millions of 2024 US dollars • 2027–2050", 17)
    for i, (case, color) in enumerate(
        [("Three partnerships", "#994521"), ("Launch with capacity", "#00665f")]
    ):
        left = 30 + 471 * i
        out.append(f'<path stroke="{color}" stroke-width="4" d="M{left} 101h36"/>')
        label(
            left + 47,
            107,
            "Start in 2027" if i == 0 else "Start when capacity exists",
            18,
            f'fill="{color}" font-weight="bold"',
        )
    for j, (field, title, lo, hi) in enumerate(
        [
            ("development_fx_m", "Foreign programme costs", 0, 50),
            ("retained_fx_vs_idle_m", "National FX gain vs no programme", -20, 100),
        ]
    ):
        left = 67 + j * 470

        def x(t):
            return left + 345 * t / 23

        def y(v):
            return 360 - (v - lo) * 186 / (hi - lo)

        label(left - 37, 148, title, 19, 'font-weight="bold"')
        for v in [0, 25, 50] if not j else [-20, 0, 50, 100]:
            color = "#7f9198" if v == 0 else "#cad6d6"
            out.append(f'<path d="M{left} {y(v):.1f}h345" stroke="{color}"/>')
            label(left - 9, y(v) + 5, v, 14, 'text-anchor="end"')
        for t in (0, 8, 16, 23):
            label(x(t), 389, 2027 + t, 15, 'text-anchor="middle"')
        for i, (case, color) in enumerate(
            [("Three partnerships", "#994521"), ("Launch with capacity", "#00665f")]
        ):
            values = list(accumulate(a[field] for a in annual if a["case"] == case))
            points = " ".join(f"{x(t):.1f},{y(v):.1f}" for t, v in enumerate(values))
            out.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3.5"/>')
            label(
                x(23) + 7,
                y(values[-1]) + 5 + (12 if j and not i else -2),
                f"{values[-1]:.1f}",
                16,
                f'fill="{color}" font-weight="bold"',
            )
    return "\n".join(out + ["</g></svg>", ""])


def outreach_data():
    """Embed compact annual series from the independently reproducible outreach study."""

    def read(file):
        with (ROOT / "docs" / "data" / file).open(newline="") as source:
            return list(csv.DictReader(source))

    def pack(file, groups, fields):
        packed = {}
        for r in read(file):
            key = "|".join(r[k] for k in groups)
            series = packed.setdefault(key, [])
            if int(r["year"]) != 2027 + len(series):
                raise ValueError("Out-of-order outreach study")
            series.append([round(float(r[k]), 6) for k in fields])
        if any(len(s) != 24 for s in packed.values()):
            raise ValueError("Incomplete outreach study")
        return packed

    annual = pack(
        "iraq-outreach.csv",
        ["case", "response_pct", "distribution"],
        [
            "additional_retained_bn",
            "additional_consumer_imports_bn",
            "additional_other_imports_bn",
            "balance_change_bn",
            "reserves_change_bn",
            "investment_change_bn",
            "household_unmet_bn",
            "delayed_elected_bn",
            "annual_household_use_per_resident_usd",
            "care_pct",
            "missed_months_run",
            "fees_bn",
            "collected_m",
            "foreign_work_m",
            "export_gain_vs_wallet_bn",
            "closing_fx_bn",
            "lowest_opening_margin_run_bn",
            "wallet_unfilled_bn",
        ],
    )
    projects = pack(
        "iraq-outreach-projects.csv",
        ["case", "project"],
        [
            "domestic_iqd_m",
            "foreign_m",
            "collected_m",
            "repeat_collected_m",
            "retained_m",
            "lost_capacity_m",
            "retained_margin_m",
            "next_bid_m",
            "funded_months",
        ],
    )
    return {"annual": annual, "projects": projects}


def publication(jobs):
    cases = [*scenarios(), *trials()]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(evaluate, cases))
    annual = [v for rows, _, _ in results for v in rows]
    controls = {v["year"]: v for v in annual if v["case"] == "No customer response"}
    idle = {v["year"]: v for v in annual if v["case"] == "No programme"}
    for a in annual:
        c = controls[a["year"]]
        for k, out in (
            ("exports_bn", "exports"),
            ("export_fx_after_direct_costs_bn", "retained_fx"),
            ("noncrude_exports_minus_total_imports_bn", "noncrude_balance"),
        ):
            a[out + "_vs_silent_m"] = 1000 * (a[k] - c[k])
            a[out + "_vs_idle_m"] = 1000 * (a[k] - idle[a["year"]][k])
    records = {k: v for _, extra, _ in results for k, v in extra.items()}
    files = {"data/iraq-" + k + ".csv": detailed(v) for k, v in records.items()}
    files["data/iraq-market-scenarios.csv"] = table(annual)
    files["diagrams/iraq-market-launch.svg"] = chart(annual)
    for key, t in (("international", international_terms()), ("wallet", wallet_terms())):
        files[f"data/iraq-{key}-terms.json"] = json.dumps(t, indent=2, ensure_ascii=False) + "\n"
    fields = (
        "exports_bn",
        "domestic_bid_filled_bn",
        "direct_local_pct",
        "issue_linked_pct",
        "ordinary_direct_local_pct",
        "export_fx_after_direct_costs_bn",
        "consumer_imports_bn",
        "repeat_exports_bn",
        "collected_m",
        "retained_pilot_fx_m",
        "retained_fx_vs_silent_m",
        "wallet_imports_m",
        "public_care_pct",
        "missed_months_entire_run",
        "retained_fx_vs_idle_m",
        "household_purchases_bn",
    )
    series = {
        name: [[round(v[f], 5) for f in fields] for v in rows]
        for (name, _), (rows, _, _) in zip(cases, results, strict=True)
    }
    programmes = {
        name: details for (name, _), (_, _, details) in zip(cases, results, strict=True) if details
    }
    data = json.dumps(
        dict(series=series, programmes=programmes, **outreach_data()),
        separators=(",", ":"),
        allow_nan=False,
    )
    template = (ROOT / "scripts" / "markets.html").read_text()
    files["iraq-export-markets.html"] = template.replace("__MARKETS__", data)
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    for file, text in publication(args.jobs).items():
        path = ROOT / "docs" / file
        if not args.check:
            path.write_text(text)
        elif path.read_text() != text:
            raise SystemExit(f"Stale international study in {file}")
    print("Compared 19 review cases and 10 international scenarios across 24 years")
