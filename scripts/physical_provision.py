"""Price physical provision in the national accounts and publish the remaining needs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum

from render_readme import ROOT, table
from national_statements import grid, reconcile, replace_tables, value
from sustainability import accounts
from iraq.life import provision_terms, transition_terms, replay, investment_schedule
from iraq.life.domestic import NETWORK_WORKS
from iraq.life.security import alternatives, standby
from iraq.life.settlement import InputShortfall
from iraq.planning import build

PLAN = "Physical provision"


def experiments():
    cases = {"Basket first": transition_terms(), PLAN: provision_terms()}

    def case(name, **changes):
        terms = provision_terms()
        terms["policy"].update(changes)
        cases[name] = terms
        return terms

    for share in [0, 25, 50, 75]:
        terms = case(f"{share}% of released hours available")
        terms["policy"]["local_technology"]["public_redeployment"] = share / 100
    for item in provision_terms()["policy"]["provision"]:
        terms = case("Only " + item, provision=[item])
        if item != "care":
            terms["policy"]["local_technology"]["public_redeployment"] = transition_terms()["policy"][
                "local_technology"
            ]["public_redeployment"]
    case("No housing continuity", maintain_housing=False)
    case("No volunteering", volunteer_hours=0)
    case("Chip disruption", technology_path="chips")
    slower = case("Slower automation", task_profile="extensive")
    cases["Slower automation with staging"] = dict(alternatives(slower))["Staging alone"]
    case("Less private work after 2033", take_up=0.2, take_up_from=2034)
    case("Oil exports end in 2031", stop_year=2031)
    case("No equipment credit")["policy"]["industry"]["line_bn"] = 0
    cases["Invoice standby"] = standby(cases[PLAN])
    for name, rate in [
        ("Four years to open", cases[PLAN]["policy"]["industry"]["rate"]),
        ("Four years at 9%", 0.09),
    ]:
        terms = case(name)
        terms["policy"]["industry"].update(build_years=4, rate=rate)
        cases[name + " with standby"] = standby(terms)
        offers = dict(alternatives(terms))
        cases[name + " without extra imports"] = offers["No extra wallet imports"]
        cases[name + " with both changes"] = offers["No extra wallet imports / extra care after opening"]
    terms = case("Lower foreign demand")
    terms["changes"].update(reaction=10, orders=60, ai=40)
    terms["policy"]["sourcing"].update(raw_share=0.24, advanced_share=0.1)
    cases["Lower foreign demand with standby"] = standby(terms)
    cases["Lower foreign demand with staging and no extra imports"] = dict(alternatives(terms))[
        "Staged investment"
    ]
    return cases


def bills(orders, ms):
    """These are subsets of settled investment and service spending."""

    def selected(r):
        if r["group"] == "Construction" and r["reference"] in ("homes", "repairs"):
            return "housing"
        if r["group"] == "Grid":
            return "power"
        if r["group"] == "Local programmes":
            if r["reference"] in ("grid", "solar"):
                return "power"
            if r["reference"] in ("desal", "water"):
                return "water"

    result = {}
    for key in ("housing", "power", "water"):
        group = [r for r in orders if selected(r) == key and r["account"] == "Capital"]
        for field in ("local_iqd_bn", "fx_usd_m", "cost_usd_m"):
            result[key + "_" + field] = fsum(r[field] for r in group)
        reconcile(
            key,
            ms[0]["year"],
            result[key + "_cost_usd_m"],
            result[key + "_local_iqd_bn"] / 1.3 + result[key + "_fx_usd_m"],
        )
    fx = fsum(m["extra_care_fx_m"] for m in ms)
    cost = fsum(m["extra_care_m"] for m in ms)
    return result | dict(care_cost_usd_m=cost, care_fx_usd_m=fx, care_local_iqd_bn=1.3 * (cost - fx))


def evaluate(pair):
    name, terms = pair
    try:
        run = replay(**terms)
    except InputShortfall as exc:
        return dict(case=name, status="Incomplete", failure=str(exc)), [], [], []
    score, years, months = accounts(name, terms, run)
    sites = []
    if name in (PLAN, "No housing continuity"):
        groups = NETWORK_WORKS | {"homes", "repairs", "schools", "clinics", "campuses", "beds"}
        fields = "year id asset investment_bn civil_bn due_year starts unit".split()
        sites = [
            dict(case=name, **{key: row[key] for key in fields})
            for row in run["construction"]
            if row["year"] > 2026 and row["id"] in groups
        ]
    end = years[-1]
    score.update(
        homes_clear_from=1 + max((y["year"] for y in years if y["housing_gap"] > 1e-6), default=2026)
        if end["housing_gap"] <= 1e-6
        else None,
        water_2050_mm3=end["water_short_mm3"],
        unserved_2050_gwh=end["unserved_gwh"],
        noncrude_2050_bn=end["noncrude_exports_bn"],
        culture_h=end["culture_h"],
    )
    if name != PLAN:
        return score, [], [], sites
    if not score["timing_test_passed"]:
        raise ValueError("Physical plan fails financing or basket tests")
    _, orders, _ = build(run, policy=terms["policy"], transfer=investment_schedule()["launch_transfer"])
    for row, m in zip(months, run["programme_monthly"], strict=True):
        row.update(
            {
                key: m[key]
                for key in """municipal_need_mm3 municipal_short_mm3 process_need_mm3
                    process_short_mm3 farm_need_mm3 farm_mm3 water_short_mm3 essential_gwh essential_short_gwh
                    unserved_gwh care_room_m care_need_h base_care_h extra_care_h care_gap_h extra_care_limit
                    extra_care_bid_m extra_care_m extra_care_fx_m extra_care_staff_h available_service_h
                    reassigned_h extra_care_gwh extra_care_mm3 extra_care_material_t""".split()
            }
        )
        row["farm_short_mm3"] = max(0, m["farm_need_mm3"] - m["farm_mm3"])
    for i, (row, y) in enumerate(zip(years, run["national"][1:], strict=True)):
        ms = months[i * 12 : i * 12 + 12]
        row.update(bills([r for r in orders if r["year"] == y["year"]], ms))
        row.update(
            {
                key: y[key]
                for key in """home_bid_bn repair_bid_bn grid_decline_gwh
                    grid_advance_replacement_mw grid_started_mw network_site_h task_build_pool_h""".split()
            }
        )
        for key in ("homes", "repairs"):
            project = next(r for r in run["construction"] if r["year"] == y["year"] and r["id"] == key)
            for field in ("starts", "due_year", "ready", "investment_bn"):
                row[key + "_" + field] = project[field]
        reconcile(
            "Paid housing",
            y["year"],
            row["housing_cost_usd_m"],
            (row["homes_investment_bn"] + row["repairs_investment_bn"]) * 1000,
        )
        row.update(
            {
                k: fsum(m[k] for m in ms)
                for k in (
                    "essential_short_gwh",
                    "municipal_short_mm3",
                    "farm_short_mm3",
                    "process_short_mm3",
                    "extra_care_staff_h",
                    "extra_care_h",
                    "care_gap_h",
                )
            }
        )
        row["care_limited_by_staff_months"] = sum(m["extra_care_limit"] == "staff" for m in ms)
    return score, years, months, sites


def publication(cases, runs):
    summary = [s for s, _, _, _ in runs]
    fields = dict.fromkeys((k for s in summary for k in s), "")
    years = [r for _, annual, _, _ in runs for r in annual]
    months = [r for _, _, monthly, _ in runs for r in monthly]
    opening = grid(
        ["2027–50 test", "Basket first", "Physical provision"],
        [
            [label, *[str(s[k]) if k == "homes_clear_from" else value(s[k], p) for s in summary[:2]]]
            for label, k, p in (
                ("Months short of the basic basket", "short_months", 0),
                ("First year the housing deficit clears and stays closed", "homes_clear_from", 0),
                ("Years with unmet power demand across all uses", "years_with_unserved_power", 0),
                ("Unmet water demand in 2050, million m³", "water_2050_mm3", 2),
                ("Public care delivered in 2050, % of estimated need", "care_pct", 1),
                ("Paid hours per adult in 2050", "paid_h", 0),
                ("Annual household purchases per resident in 2050, $", "purchase_2050_usd", 0),
                ("Non-crude exports in 2050, $bn", "noncrude_2050_bn", 1),
                ("Lowest opening FX margin after priority bills, $bn", "minimum_timing_margin_bn", 2),
            )
        ],
    )

    def number(s, k, p=1):
        return value(s[k], p) if s.get(k) is not None else "—"

    tests = grid(
        [
            "Assumption",
            "Basket misses",
            "Minimum FX margin $bn",
            "Drawn $bn",
            "Care % in 2050",
            "Paid h/adult in 2050",
            "Financing and basket",
        ],
        [
            [
                s["case"],
                number(s, "short_months", 0),
                number(s, "minimum_timing_margin_bn", 2),
                number(s, "draws_bn"),
                number(s, "care_pct"),
                number(s, "paid_h", 0),
                s["status"],
            ]
            for s in summary
        ],
    )
    funding = grid(
        [
            "Year",
            "Housing",
            "Power",
            "Water",
            "Extra care",
            "Loan draw $bn",
            "Principal $bn",
            "Interest $bn",
            "Closing FX $bn",
        ],
        [
            [
                y["year"],
                *[
                    value(y[k + "_local_iqd_bn"] / 1000, 3) + " / " + value(y[k + "_fx_usd_m"] / 1000, 3)
                    for k in ("housing", "power", "water", "care")
                ],
                *[value(y[k]) for k in ("draw_bn", "principal_bn", "interest_bn", "closing_fx_bn")],
            ]
            for y in years
        ],
    )
    outcomes = grid(
        [
            "Year",
            "Homes short, thousands",
            "Power short, GWh",
            "Farm water short, million m³",
            "Care %",
            "Paid h/adult",
            "Learning h/adult",
            "Culture h/adult",
        ],
        [
            [
                y["year"],
                value(y["housing_gap"] / 1000, 1),
                *[
                    value(y[k])
                    for k in (
                        "unserved_gwh",
                        "farm_short_mm3",
                        "care_pct",
                        "paid_h",
                        "learning_h",
                        "culture_h",
                    )
                ],
            ]
            for y in years
        ],
    )
    data = ROOT / "docs/data"
    front = ROOT / "NATIONAL_RECORD.md"
    doc = ROOT / "docs/iraq-provision.md"
    return {
        front: replace_tables(front.read_text(), dict(provision=opening)),
        doc: replace_tables(doc.read_text(), dict(funding=funding, tests=tests, outcomes=outcomes)),
        data / "iraq-provision-terms.json": json.dumps(cases[PLAN], indent=2, allow_nan=False) + "\n",
        data / "iraq-provision-cases.json": json.dumps(cases, indent=2, allow_nan=False) + "\n",
        data / "iraq-provision.csv": table([fields | s for s in summary]),
        data / "iraq-provision-years.csv": table(years),
        data / "iraq-provision-months.csv": table(months),
        data / "iraq-provision-sites.csv": table([s for _, _, _, sites in runs for s in sites]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    cases = experiments()
    with ProcessPoolExecutor(args.jobs) as pool:
        runs = list(pool.map(evaluate, cases.items()))
    for path, content in publication(cases, runs).items():
        if path.is_file() and path.read_text() == content:
            continue
        if args.check:
            raise SystemExit(f"Stale provision report in {path.relative_to(ROOT)}")
        path.write_text(content)
    print(len(cases), "physical provision comparisons checked")


if __name__ == "__main__":
    main()
