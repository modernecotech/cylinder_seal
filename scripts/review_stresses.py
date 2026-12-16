"""Repeat the 31 scenarios from the 0ccf966 review and isolate producer distributions."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from render_readme import ROOT, table
from national_statements import grid, replace_tables
from iraq.life import care_terms, shared_terms, transition_terms, replay
from iraq.life.settlement import InputShortfall
from iraq.planning import HERE, RATE, same


def experiments():
    yield "Shared prosperity", shared_terms()
    yield "Plan 054", care_terms()
    yield "Basket first", transition_terms()
    for fraction in (0, 0.25, 0.50, 1):
        for withdrawal in (0, 0.01, 0.02):
            if fraction == 1 and withdrawal == 0.02:
                continue
            t = transition_terms()
            t["policy"].update(family_orders=fraction, savings_rate=withdrawal)
            yield f"Optional {fraction:.0%}, draw {withdrawal:.0%}", t

    # One-at-a-time variations followed by explicitly joint shocks.
    higher = dict(raw_share=0.24, advanced_share=0.10)
    for label, changes, policy, sourcing in (
        ("More imported inputs", {}, {}, higher),
        ("Capital ratio 2.5", dict(ratio=2.5), {}, {}),
        ("Capital ratio 3", dict(ratio=3), {}, {}),
        ("Modernisation 3%", dict(eff=3), {}, {}),
        ("AI pressure 40%", dict(ai=40), {}, {}),
        ("Competitor cut 10%", dict(reaction=10), {}, {}),
        ("Buyer pool 60%", dict(orders=60), {}, {}),
        ("Slower automation", {}, dict(task_profile="extensive"), {}),
        ("No optional retooling", {}, dict(family_tooling=False), {}),
        ("No family redemption", {}, dict(family_return=0), {}),
        (
            "No bridge credit",
            {},
            dict(industry=transition_terms()["policy"]["industry"] | {"line_bn": 0}),
            {},
        ),
        ("Oil ends 2035", {}, dict(stop_year=2035), {}),
        ("Earlier decline in births", dict(birthChange=-3), {}, {}),
        ("Trade stress", dict(reaction=10, orders=60, ai=40), {}, higher),
        ("Trade and capital stress", dict(reaction=10, orders=60, ai=40, ratio=3), {}, higher),
        (
            "Trade, capital and slower automation",
            dict(reaction=10, orders=60, ai=40, ratio=3),
            dict(task_profile="extensive"),
            higher,
        ),
        (
            "No optional orders, no draw, slower automation",
            {},
            dict(family_orders=0, savings_rate=0, task_profile="extensive"),
            {},
        ),
    ):
        t = transition_terms()
        t["changes"].update(changes)
        t["policy"].update(policy)
        t["policy"]["sourcing"].update(sourcing)
        yield label, t

    for label, rate in (("Low optional demand", 1), ("Low optional demand without redemption", 0)):
        t = transition_terms()
        t["policy"].update(family_orders=0.1, family_return=rate)
        yield label, t

    for rate in (0, 0.005, 0.01, 0.02, 0.04):
        t = transition_terms()
        t["policy"]["retained_payout"] = rate
        yield f"Producer release {rate:.1%}", t


def decision_history(run, terms):
    """Keep the same year's orders and results together in the offline reader."""
    years = {}
    for bid in run["programme_applications"]:
        if "prior_constraint" not in bid:
            continue
        year = bid["year"]
        if year not in years:
            years[year] = dict(
                year=year,
                resource=bid["prior_constraint"],
                action=bid["response"],
                prior=bid["prior_blocked_m"],
                benefit=bid["recoverable_m"],
                cost=bid["support_annual_m"],
                gap=bid["blocked_core_m"],
                need=bid["total_need_m"],
                room=bid["fiscal_room_m"],
                requested=0,
                paid=0,
            )
        row = years[year]
        row["requested"] += bid["feedback_bid_m"]
        row["paid"] += bid["feedback_paid_m"]
    if years:
        control = terms | {"policy": terms["policy"] | {"support_orders": "neither"}}
        try:
            base = replay(**control)
        except InputShortfall as exc:
            for row in years.values():
                row["control_failure"] = str(exc)
        else:
            for a, b in zip(run["programme_annual"], base["programme_annual"], strict=True):
                row = years[a["year"]]
                if b["year"] != row["year"]:
                    raise ValueError("Comparison years differ")
                row["water_change"] = a["water_short"] - b["water_short"]
                row["power_change"] = a["unserved_gwh"] - b["unserved_gwh"]
    return [
        {k: round(v, 3) if isinstance(v, float) else v for k, v in years[y].items()}
        for y in sorted(years)
    ]


def outcome(pair):
    label, terms = pair
    policy = terms["policy"]
    data = dict(
        scenario=label,
        optional_rate=policy.get("family_orders"),
        monthly_draw=policy.get("savings_rate", 0),
        monthly_release=policy.get("retained_payout", 0),
        family_redemption=policy.get("family_return", 0),
    )
    try:
        run = replay(**terms)
    except InputShortfall as exc:
        return data | {"failure": str(exc)}
    months = run["programme_monthly"]
    last = run["national"][-1]
    annual = run["programme_annual"][-1]
    years = run["national"][1:]
    low = min(months, key=lambda m: m["reserves_m"])
    peak = max(years, key=lambda y: y["remaining_gap"])
    if len(months) != 288 or last["year"] != 2050:
        raise ValueError("Incomplete national run")

    def person(key):
        return fsum(m[key] / m["retail_price"] for m in months[-12:]) / last["residents_m"]

    orders = last["annual_household_use_per_resident_usd"]
    basic = person("current_issue_m")
    late = person("claim_issue_m")
    optional = person("family_issue_m")
    wallet = orders - person("issued_m")
    same(basic + late + optional + wallet, orders, label)
    return data | dict(
        failure="",
        history=decision_history(run, terms),
        short_months=sum(y["basket_short_months"] for y in run["national"][1:]),
        min_fx_bn=low["reserves_m"] / 1000,
        lowest_fx_year=low["year"],
        peak_missing_homes=peak["remaining_gap"],
        worst_housing_year=peak["year"],
        first_four_unfilled_bn=fsum(r["wallet_unfilled_bn"] for r in years[:4]),
        new_iqd_tn=annual["issued_m"] * RATE / 1e6,
        retired_iqd_tn=annual["retired_m"] * RATE / 1e6,
        care_provided=last["care_provided_h"],
        care_need=last["care_need_h"],
        unknown_access_m=annual["access_unknown_people"] / 1e6,
        months_fx_below_one_million=sum(m["reserves_m"] < 1 for m in months),
        purchases_usd=orders,
        basic_usd=basic,
        claims_usd=late,
        optional_usd=optional,
        wallet_usd=wallet,
        gdp_bn=last["annual_real_gdp_bn"],
        exports_bn=last["exports_bn"],
        services_bn=last["service_exports_bn"],
        paid_h=last["paid_h_per_adult"],
        care_pct=100 * last["care_need_share"],
        hdi=last["hdi_care_target"],
        outstanding_iqd_tn=last["issue_stock_bn"] * RATE / 1000,
        producer_cash_bn=last["producer_cash_bn"],
        deposits_bn=last["resident_savings_bn"],
        retail_index=100 * months[-1]["next_retail_price"],
    )


def sensitivities(rows):
    demand = {}
    release = []
    for row in rows:
        name = row["scenario"]
        if name == "Basket first" or name.startswith("Optional "):
            demand[row["optional_rate"], row["monthly_draw"]] = (
                "Blocked" if row["failure"] else f"${row['purchases_usd']:,.0f}"
            )
        if name == "Basket first" or name.startswith("Producer release "):
            release.append(row)
    return {
        "demand-stress": grid(
            ["Optional demand", "0% draw", "1% draw", "2% draw"],
            [
                [f"{share:.0%}", *(demand[share, draw] for draw in (0, 0.01, 0.02))]
                for share in (0, 0.25, 0.5, 1)
            ],
        ),
        "release-stress": grid(
            [
                "Monthly release",
                "2050 purchases per person",
                "Paid h per adult",
                "Final retail index",
                "Producer cash $bn",
                "Outstanding IQD tn",
            ],
            [
                [
                    "Feedback" if r["monthly_release"] is None else f"{r['monthly_release']:.1%}",
                    *(
                        ["Blocked"] + ["—"] * 4
                        if r["failure"]
                        else [
                            f"${r['purchases_usd']:,.0f}",
                            f"{r['paid_h']:.1f}",
                            f"{r['retail_index']:.1f}",
                            f"{r['producer_cash_bn']:,.0f}",
                            f"{r['outstanding_iqd_tn']:,.0f}",
                        ]
                    ),
                ]
                for r in sorted(
                    release, key=lambda r: -1 if r["monthly_release"] is None else r["monthly_release"]
                )
            ],
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(outcome, experiments()))
    histories = [row.pop("history", []) for row in rows]
    fields = dict.fromkeys((key for row in rows for key in row), "")
    content = table([fields | row for row in rows])
    path = ROOT / "docs/data/iraq-review-stresses.csv"
    page = ROOT / "docs/transition-income.md"
    markdown = replace_tables(page.read_text(), sensitivities(rows))
    reader = (HERE / "stress.html.in").read_text()
    payload = json.dumps(
        [r | {"history": h} for r, h in zip(rows, histories, strict=True)],
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    )
    html = reader.replace("__RUNS__", payload.replace("<", r"\u003c"))
    for output, data in [(path, content), (page, markdown), (ROOT / "docs/iraq-scenarios.html", html)]:
        if args.check:
            if output.read_text() != data:
                raise SystemExit(f"Stale review comparison in {output}")
        else:
            output.write_text(data)
    print(f"{len(rows)} scenarios, {sum(bool(r['failure']) for r in rows)} infeasible")


if __name__ == "__main__":
    main()
