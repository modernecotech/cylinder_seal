"""Publish the annual work programme and compare launch and export assumptions."""

import argparse
import csv
import json
from math import fsum
from string import Template

from national_statements import annual_accounts, grid, value, replace_tables
from render_readme import ROOT, table  # also locates the national package
from investment_timing import publish_timing
from visitor_economy import publication as visitor_publication
from competitive_investment import STANDARD, publication as competitive_publication
from iraq.life import shared_terms, replay
from iraq.life.publish import OPTIONS, TESTS
from iraq.planning import (
    HERE,
    RATE,
    YEARS,
    build,
    by_year,
    records,
    same,
    service_register,
    export_register,
)
from iraq.planning.projects import (
    FACTORIES,
    NETWORKS,
    SECTORS,
    capital_register,
    project_register,
    service_accounts,
)

DOCS = ROOT / "docs"
OUT = ROOT / "national/output/industrial-plan.html"


class Guide(Template):
    delimiter = "@"


def markets(run, lines):
    """Activity turnover overlaps with household and export accounts. Keep it outside costs."""
    capital = {(r["year"], r["project"]): r for r in lines if r["group"] == "Community facilities"}
    result = []
    for a in run["activities"]:
        if a["year"] not in YEARS:
            continue
        c = capital.get((a["year"], a["activity"]), {})
        result.append(
            dict(
                year=a["year"],
                activity=a["activity"],
                market=a["parent"],
                site_local_iqd_bn=c.get("local_iqd_bn", 0),
                site_fx_usd_m=c.get("fx_usd_m", 0),
                resident_uses_m=a["resident_uses_m"],
                visitor_uses_m=a["visitor_uses_m"],
                household_sales_iqd_bn=a["households_bn"] * RATE,
                public_purchases_iqd_bn=a["public_bn"] * RATE,
                visitor_sales_usd_m=a["visitor_bn"] * 1000,
                rights_usd_m=a["rights_bn"] * 1000,
            )
        )
    same(
        fsum(r["site_fx_usd_m"] for r in result),
        fsum(r["fx_usd_m"] for r in capital.values()),
        "Venue FX",
    )
    same(
        fsum(r["site_local_iqd_bn"] for r in result),
        fsum(r["local_iqd_bn"] for r in capital.values()),
        "Venue IQD",
    )
    return result


def annual_table(rows, headings, fields):
    return grid(
        ["Year", *headings], [[r["year"], *(value(r[k]) for k in fields.split())] for r in rows]
    )


def guide(annual, lines, launch, timing):
    budget = annual_table(
        annual,
        [
            "Capital IQD",
            "Capital FX",
            "Public IQD",
            "Public FX",
            "Upkeep IQD",
            "Upkeep FX",
            "Total IQD",
            "Total FX",
        ],
        "capital_iqd_tn capital_fx_bn public_iqd_tn public_fx_bn upkeep_iqd_tn upkeep_fx_bn programme_iqd_tn programme_fx_bn",
    )
    supply = annual_table(
        annual,
        [
            "Kit ordered",
            "Iraqi invoices",
            "Finished imports",
            "Raw inputs",
            "Specialist parts",
            "Loan draws",
            "Debt service",
        ],
        "machinery_orders_bn iraqi_machinery_bn finished_machine_fx_bn machinery_raw_fx_bn machinery_parts_fx_bn loan_draw_bn debt_service_bn",
    )
    calendar = grid(
        ["Year", "Industrial work", "Infrastructure", "Services and enterprise", "What to verify"],
        [[r["year"], r["industry"], r["works"], r["community"], r["customer_test"]] for r in annual],
    ).replace("---:", "---")
    pilots = [r for r in launch if r["pilot_usd_m"]]
    startup = grid(
        [
            "Proposed first tender",
            "Candidate area",
            "First customer",
            "Local IQD bn",
            "FX $m",
            "Acceptance test",
        ],
        [
            [
                p["package"],
                p["candidate"],
                p["first_customer"],
                value(p["pilot_iqd_bn"]),
                value(p["pilot_fx_usd_m"]),
                p["acceptance"],
            ]
            for p in pilots
        ],
    )
    lots = grid(
        [
            "Order year",
            "Factory programme",
            "Local IQD bn",
            "Plant $m",
            "Controls $m",
            "Spares $m",
            "Loan within FX $m",
            "Opens",
        ],
        [
            [
                p["year"],
                p["package"],
                *(
                    value(p[k])
                    for k in (
                        "local_iqd_bn",
                        "plant_fx_usd_m",
                        "controls_fx_usd_m",
                        "spares_fx_usd_m",
                        "loan_usd_m",
                    )
                ),
                p["opens"],
            ]
            for p in launch
        ],
    )
    remit = grid(
        ["Lead and package", "Iraqi work", "Imported equipment and parts", "Follow-on sale"],
        [
            [
                p["lead"] + " · " + p["package"],
                p["iraqi_scope"],
                p["plant"] + ". " + p["controls"] + ". " + p["spares"] + ".",
                p["next_product"],
            ]
            for p in pilots
        ],
    )
    grouped = by_year(lines)
    sectors = sorted({r["group"] for r in lines})

    def group_row(year, group):
        entries = [r for r in grouped[year] if r["group"] == group]
        return [value(fsum(r[k] for r in entries)) for k in ("local_iqd_bn", "fx_usd_m")]

    breakdown = grid(
        ["Work", "2027 IQD", "2027 FX", "2033 IQD", "2033 FX", "2050 IQD", "2050 FX"],
        [[g, *group_row(2027, g), *group_row(2033, g), *group_row(2050, g)] for g in sectors],
    )
    return Guide((HERE / "guide.md.in").read_text()).substitute(
        timing=timing,
        budget=budget,
        supply=supply,
        calendar=calendar,
        startup=startup,
        lots=lots,
        remit=remit,
        breakdown=breakdown,
    )


def rollout_tests(run, lots):
    """Change the size of the launch and the pool of potential foreign buyers independently."""
    pilot_bn = fsum(lot["pilot_usd_m"] for lot in lots) / 1000
    annual, summary = [], []
    for pilot in (False, True):
        for buyers in (100, 50):
            terms = shared_terms()
            if pilot:
                terms["policy"]["industry"]["orders_bn"] = [pilot_bn]
            terms["changes"]["orders"] = buyers
            case = run if not pilot and buyers == 100 else replay(**terms)
            years = case["national"][1:]
            works = by_year(case["construction"])
            name = "Pilots only" if pilot else "Full launch"
            for year, y in zip(YEARS, years, strict=True):
                same(year, y["year"], "Rollout year")
                construction = fsum(r["investment_bn"] for r in works[year])
                same(construction, y["programmes_bn"], "Construction orders")
                links = fsum(
                    r["investment_bn"] for r in works[year] if r["id"] in ("roads", "rail")
                )
                annual.append(
                    dict(
                        launch=name,
                        buyer_pool_pct=buyers,
                        year=year,
                        launch_paid_bn=y["industrial_order_bn"],
                        construction_bn=construction,
                        road_rail_bn=links,
                        draw_bn=y["bridge_draw_bn"],
                        min_month_end_fx_bn=y["minimum_fx_bn"],
                        closing_fx_bn=y["closing_fx_bn"],
                        service_sales_bn=y["service_exports_bn"],
                        unfilled_imports_bn=y["denied_bn"],
                        household_purchases_usd=y["annual_household_use_per_resident_usd"],
                    )
                )
            summary.append(
                [
                    name,
                    f"{buyers}%",
                    value(fsum(y["industrial_order_bn"] for y in years), 3),
                    value(fsum(y["bridge_draw_bn"] for y in years)),
                    value(min(y["minimum_fx_bn"] for y in years)),
                    value(years[1]["annual_household_use_per_resident_usd"], 0),
                    value(years[-1]["service_exports_bn"]),
                    value(years[-1]["annual_household_use_per_resident_usd"], 0),
                ]
            )
    return annual, grid(
        ["Launch", "Buyer pool", "Paid", "Borrowed", "Lowest FX", "2028 per person",
         "2050 service sales", "2050 per person"], summary,
    )


def construction_comparison(tests):
    """Compare orders under the two launch schedules with the same buyer pool."""
    cases = {(r["year"], r["launch"]): r for r in tests if r["buyer_pool_pct"] == 100}
    rows = []
    for year in range(2027, 2032):
        row = [year]
        for name in ("Full launch", "Pilots only"):
            r = cases[year, name]
            row.extend([value(r["construction_bn"]), value(r["road_rail_bn"] * 1000)])
        rows.append(row)
    return grid(
        ["Year", "Full launch · construction $bn", "Of which roads and rail $m",
         "Pilots only · construction $bn", "Of which roads and rail $m"],
        rows,
    )


def infrastructure_cases(run):
    """Replay complete economies, including any costs to households and other investment."""
    prior = "residualWorks"
    policy = shared_terms()["policy"]
    cases = [
        ("Earlier allocation", dict(changes=TESTS[prior][1], **OPTIONS[prior])),
        ("Coordinated orders", None),
        ("Twice the site hours", dict(policy=dict(civil_hours_per_m=2 * policy["civil_hours_per_m"]))),
        ("Two extra years to build", dict(changes=dict(delay=2))),
        ("Lower oil price", dict(future="oil-price")),
    ]
    rows, summary = [], []
    for name, changes in cases:
        if changes is None:
            case = run
        elif name == "Earlier allocation":
            case = replay(**changes)
        else:
            terms = shared_terms()
            for key in ("changes", "policy"):
                terms[key].update(changes.get(key, {}))
            case = replay(**terms, future=changes.get("future", "reference"))
        annual_accounts(case)
        construction = by_year(case["construction"])
        programme = by_year(case["programme_applications"])
        years = []
        for y in case["national"][1:]:
            year = y["year"]
            assets = {v["id"]: v for v in construction[year]}
            sites = {v["id"]: v for v in programme[year]}
            row = dict(
                case=name, year=year, network_bid_bn=y.get("network_bid_bn"),
                network_paid_bn=y.get("network_paid_bn"), site_hours_m=(
                    y["network_site_h"] / 1e6 if "network_site_h" in y else None
                ),
                build_hours_m=y["task_build_pool_h"] / 1e6, setup_hours_m=y["task_setup_h"] / 1e6,
                construction_bn=y["programmes_bn"], grid_bn=y["grid_capital_bn"],
                grid_live_gw=y["grid_online_mw"] / 1000, grid_starts_gw=y["grid_started_mw"] / 1000,
                utility_solar_m=sites["solar"]["delivered_m"], desalination_m=sites["desal"]["delivered_m"],
                utility_solar_limit=sites["solar"]["limit"], desalination_limit=sites["desal"]["limit"],
                home_gap=y["remaining_gap"], imports_unfilled_bn=y["denied_bn"],
                lowest_month_end_fx_bn=y["minimum_fx_bn"], loan_draw_bn=y["bridge_draw_bn"],
                purchases_usd=y["annual_household_use_per_resident_usd"], gdp_bn=y["annual_real_gdp_bn"],
            )
            for key in ("roads", "rail"):
                asset = assets[key]
                row.update({
                    key + "_bn": asset["investment_bn"], key + "_starts_km": asset["starts"],
                    key + "_due": asset["due_year"] if asset["starts"] else None,
                    key + "_opened_km": asset["ready"],
                })
            years.append(row)
        rows.extend(years)
        summary.append([
            name, value(fsum(r["roads_bn"] + r["rail_bn"] for r in years[:5])),
            value(years[4]["grid_live_gw"]), value(years[4]["home_gap"] / 1e6),
            value(min(r["lowest_month_end_fx_bn"] for r in years)),
            value(fsum(r["imports_unfilled_bn"] for r in years)), value(years[-1]["purchases_usd"], 0),
        ])
    return rows, grid(
        ["Simulation", "Roads + rail 2027–31 $bn", "Grid online 2031 GW",
         "Housing gap 2031 m", "Lowest FX $bn", "Unfilled imports $bn", "2050 purchases per person $"],
        summary,
    )


def capital_table(annual, lines):
    """Show every capital invoice once, including investment outside the selected sites."""
    columns = {
        "Launch": ("Launch factories",),
        "Tools and upgrades": ("Supplier tooling", "Factory upgrades"),
        "Domestic supply": ("Domestic expansion", "Local programmes", "Shortage response"),
        "Export goods": ("Export production",),
        "Export services": ("Export services",),
        "Construction": ("Construction", "Community facilities"),
        "Grid and automation": ("Grid", "Automation"),
        "Renewal": ("Maintenance",),
    }
    capital = by_year(r for r in lines if r["account"] == "Capital")
    rows = []
    for a in annual:
        year = a["year"]
        values = [
            fsum(r["cost_usd_m"] for r in capital[year] if r["group"] in groups) / 1000
            for groups in columns.values()
        ]
        total = fsum(values)
        same(total, a["capital_iqd_tn"] * 1000 / RATE + a["capital_fx_bn"], "National capital")
        rows.append([year, *values, total])
    totals = [fsum(column) for column in list(zip(*rows, strict=True))[1:]]
    return grid(
        ["Year", *columns, "All capital"],
        [[year, *map(value, amounts)] for year, *amounts in rows + [["Total", *totals]]],
    )


def service_markets(exports):
    """Rank the modelled service businesses by sales in the final year."""
    products = {}
    for item in exports:
        if item["sector"] == "Services":
            products.setdefault(item["product"], []).append(item)
    rows = []
    for name, history in products.items():
        invested = fsum(
            r["investment_iqd_bn"] / RATE + r["investment_fx_usd_m"] / 1000 for r in history
        )
        first = min((r["year"] for r in history if r["sales_usd_m"] > 0), default="—")
        final = [r for r in history if r["year"] == YEARS[-1]]
        sales = fsum(r["sales_usd_m"] for r in final) / 1000
        retained = fsum(r["retained_fx_usd_m"] for r in final) / 1000
        rows.append((name, invested, first, sales, retained, history[0]["acceptance"]))
    return grid(
        ["Service business", "Capital", "First sale", "2050 sales", "2050 net FX", "Buyer test"],
        [
            [name, value(cost), first, value(sales), value(net), proof]
            for name, cost, first, sales, net, proof in sorted(rows, key=lambda r: -r[3])
        ],
    ).replace("---: |\n", "--- |\n")


def capital_amount(v):
    if 0 < v < 0.0005:
        return "<0.001"
    return value(v, 3 if v < 0.1 else 2)


def investment_scale(capital, heading, key="purpose"):
    """Show the opening year and launch period alongside the full horizon."""
    rows = []
    for name in [*dict.fromkeys(r[key] for r in capital), None]:
        selected = [r for r in capital if name is None or r[key] == name]
        first = [r for r in selected if r["year"] == YEARS.start]
        launch = [r for r in selected if r["year"] <= 2031]
        amounts = [
            fsum(r["cost_usd_bn"] for r in first),
            fsum(r["cost_usd_bn"] for r in launch),
            fsum(r["local_iqd_tn"] for r in launch),
            fsum(r["fx_usd_bn"] for r in launch),
            fsum(r["cost_usd_bn"] for r in selected),
        ]
        rows.append([name or "**Total**", *map(capital_amount, amounts)])
    return grid(
        [heading, "2027 $bn", "2027–31 $bn", "2027–31 IQD tn", "2027–31 FX $bn", "2027–50 $bn"],
        rows,
    )


def factory_budget(launch):
    """Show the paid national order before the initial pilot within it."""
    years = sorted(by_year(launch))

    def amounts(lots):
        orders = by_year(lots)
        costs = [fsum(r["cost_usd_m"] for r in orders[y]) / 1000 for y in years]
        pilots = fsum(r["pilot_usd_m"] for r in lots)
        return [value(fsum(costs)), *map(value, costs), value(pilots, 0)]

    rows = []
    for p in launch:
        if p["year"] == YEARS.start:
            lots = [r for r in launch if r["code"] == p["code"]]
            rows.append([p["package"] + " · " + p["candidate"], *amounts(lots)])
    rows.append(["**All orders**", *amounts(launch)])
    return grid(
        ["Factory and proposed area", "2027–31 $bn", *(f"{y} $bn" for y in years), "Pilot $m"],
        rows,
    )


def front_tables(annual, projects, launch, services, capital):
    """Keep the front page and reader tied to the same project register."""
    national = by_year(capital)
    calendar = []
    for a, s in zip(annual, services, strict=True):
        year = a["year"]
        industry, works = [
            fsum(r["cost_usd_bn"] for r in national[year] if r["purpose"] == purpose)
            for purpose in (FACTORIES, NETWORKS)
        ]
        calendar.append([
            year,
            f'**${value(industry)}bn** {a["industry"]}',
            f'**${value(works)}bn** {a["works"]}',
            f'**${value(s["contracts_usd_bn"])}bn** in public contracts '
            f'and **${value(s["service_export_capital_usd_bn"])}bn** in export investment. '
            + a["community"],
        ])
    years = by_year(projects)
    regional = []
    for year in YEARS:
        costs = [
            fsum(r["cost_usd_m"] for r in years[year] if r["sector"] == sector)
            for sector in SECTORS
        ]
        regional.append([year, *map(value, costs), value(fsum(costs))])
    outputs = {
        "national-scale": investment_scale(capital, "National capital"),
        "network-scale": investment_scale(
            [r for r in capital if r["purpose"] == NETWORKS], NETWORKS, "component"
        ),
        "regional-totals": grid(
            ["Year", *(sector + " $m" for sector in SECTORS), "Total $m"], regional,
        ),
        "delivery-calendar": grid(
            ["Year", FACTORIES, NETWORKS, "Services and research"],
            calendar,
        ).replace("---:", "---"),
        "launch-orders": factory_budget(launch),
        "tertiary-accounts": annual_table(
            services,
            ["Public contracts", "Households, IQD bn", "Export investment", "Sales",
             "Inputs", "Selling costs", "Net FX"],
            "contracts_usd_bn household_venue_iqd_bn service_export_capital_usd_bn "
            "service_sales_usd_bn service_input_fx_usd_bn selling_fx_usd_bn retained_fx_usd_bn",
        ),
    }
    for sector in SECTORS:
        key = sector.lower()
        proposals = [r for r in years[YEARS.start] if r["sector"] == sector]
        outputs[key + "-sites"] = grid(
            ["Project and candidate area", "Iraqi work", "First buyers and test for expansion",
             "Share of paid orders"],
            [
                [
                    f'**{p["project"]}** · {p["area"]}', p["work"],
                    f'{p["buyer"]}. {p["release_test"]}.',
                    f'{float(p["share_pct"]):.4g}% of *{p["source"]}*',
                ] for p in proposals
            ],
        ).replace("---:", "---")
        headings = [p["project"] for p in proposals]
        amounts = []
        if sector == "Works":
            scales = {
                "km": ("km", 1),
                "route km": ("route km", 1),
                "kW": ("MW", 1000),
                "m3 delivered": ("million m³", 1e6),
            }
            units = {r["project"]: r["unit"] for r in projects if r["unit"]}
            headings = [f"{name} $m / {scales[units[name]][0]}" for name in headings]
        for year in YEARS:
            row = [year]
            for r in years[year]:
                if r["sector"] != sector:
                    continue
                cell = value(r["cost_usd_m"])
                if sector == "Works" and r["cost_usd_m"]:
                    cell += " / " + value(r["quantity"] / scales[r["unit"]][1])
                row.append(cell)
            amounts.append(row)
        outputs[key + "-amounts"] = grid(["Year", *headings], amounts)
    return outputs


def publication(run):
    annual, lines, launch = build(run)
    activity = markets(run, lines)
    for a, c, base in zip(annual, records("calendar.csv"), annual_accounts(run), strict=True):
        if (
            int(c["year"]) != a["year"]
            or a["year"] != base["year"]
            or None in c
            or not all(c.values())
        ):
            raise ValueError("Invalid annual calendar")
        same(a["resident_monthly_iqd"], base["monthly_iqd"], "Resident credit")
        same(a["resident_issue_nominal_iqd_tn"], base["issued_iqd_tn"], "Issue")
        a.update(
            debt_service_bn=a["principal_bn"] + a["interest_bn"],
            **{k: v for k, v in c.items() if k != "year"},
        )
    projects = project_register(lines)
    capital = capital_register(annual, lines)
    exports = export_register(run, lines)
    services = service_accounts(annual, lines, exports, activity)
    tests, scenarios = rollout_tests(run, launch)
    infrastructure, comparison = infrastructure_cases(run)
    timing_files, timing_tables, timing_calendar = publish_timing(run, capital)
    visitor_files, service_table = visitor_publication(run)
    bid_files, bid_table = competitive_publication()
    outputs = {
        "data/iraq-infrastructure.csv": table(infrastructure),
        "data/iraq-capital.csv": table(capital),
        "data/iraq-projects.csv": table(projects),
        "data/iraq-tertiary.csv": table(services),
        "data/iraq-rollout-tests.csv": table(tests),
        "data/iraq-programme.csv": table(annual),
        "data/iraq-invoices.csv": table(lines),
        "data/iraq-industrial-orders.csv": table(launch),
        "data/iraq-local-markets.csv": table(activity),
        "data/iraq-service-orders.csv": table(service_register(run)),
        "data/iraq-export-orders.csv": table(exports),
        "iraq-industrial-plan.md": guide(annual, lines, launch, timing_calendar),
    }
    outputs.update(timing_files)
    outputs.update(visitor_files)
    outputs.update(bid_files)
    # Use the same rounded CSV values in both the HTML and the published downloads.
    data = {
        k: list(csv.DictReader(outputs["data/iraq-" + k + ".csv"].splitlines()))
        for k in (
            "programme",
            "capital",
            "early-capital",
            "timing",
            "competition",
            "domestic-bids",
            "competitive-exports",
            "visitor-routes",
            "product-markets",
            "service-comparison",
            "infrastructure",
            "projects",
            "invoices",
            "industrial-orders",
            "local-markets",
            "service-orders",
            "export-orders",
        )
    }
    data["bidAllowance"] = str(STANDARD)
    with (DOCS / "data/iraq-resident-demand.csv").open(newline="", encoding="utf-8") as file:
        data["demand"] = list(csv.DictReader(file))
    cases = list(dict.fromkeys(row["case"] for row in data["demand"]))
    if len(cases) != 9 or any(
        [int(row["year"]) for row in data["demand"] if row["case"] == case] != list(YEARS)
        for case in cases
    ):
        raise ValueError("Refresh the resident comparisons with scripts/resident_demand.py")
    reference = [row for row in data["demand"] if row["case"] == "14% reference"]
    for base, trial in zip(annual, reference, strict=True):
        same(base["household_purchases_per_person_usd"], float(trial["purchases_per_person_usd"]),
             "Shared prosperity reference purchases")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    html = (HERE / "reader.html").read_text().replace("__PLAN_DATA__", payload)
    front = front_tables(annual, projects, launch, services, capital)
    front.update(timing_tables)
    front["visitor-strategies"] = service_table
    front["competitive-investment"] = bid_table
    front["rollout-tests"] = scenarios
    front["works-ramp"] = construction_comparison(tests)
    front["construction-cases"] = comparison
    front["service-markets"] = service_markets(exports)
    front["capital-uses"] = capital_table(annual, lines)
    front["industrial-plan"] = annual_table(
        annual,
        [
            "Capital IQD",
            "Capital FX",
            "Launch IQD",
            "Launch FX",
            "Public IQD",
            "Public FX",
            "Upkeep IQD",
            "Upkeep FX",
        ],
        "capital_iqd_tn capital_fx_bn launch_iqd_tn launch_fx_bn public_iqd_tn public_fx_bn upkeep_iqd_tn upkeep_fx_bn",
    )
    return outputs, html, front


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    run = replay(**shared_terms())
    if table(annual_accounts(run)) != (DOCS / "data/iraq-domestic-and-fx.csv").read_text():
        raise SystemExit(
            "Refresh the front page with scripts/render_readme.py before building the plan"
        )
    outputs, html, front = publication(run)
    readme = ROOT / "INVESTMENT_PLAN.md"
    current = readme.read_text()
    refreshed = replace_tables(current, front)
    if current != refreshed:
        if args.check:
            raise SystemExit("Stale investment plan in INVESTMENT_PLAN.md")
        readme.write_text(refreshed)
    for name, content in outputs.items():
        file = DOCS / name
        if args.check:
            if file.read_text() != content:
                raise SystemExit("Stale industrial plan output in " + name)
        else:
            file.write_text(content)
    if not args.check:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(html)
        print(OUT)
    print("Checked project allocations, rollout tests, investment, services and FX from 2027 through 2050")


if __name__ == "__main__":
    main()
