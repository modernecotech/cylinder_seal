"""Rebuild the whole-country industrial and open-trade accounts."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from national_statements import grid, replace_tables
from freedom_reader import proposals, reader
from render_readme import ROOT, table
from iraq.life import gateway_terms, replay
from iraq.life.catalogue import PRODUCTS, FORMATS
from iraq.life.delivery_evidence import terms as evidence_terms
from engine.technology.energy import PROFILE
from iraq.life.freedom import account, capabilities
from iraq.life.everyday import national_account, sharing_offers, tradeoffs, SHARING, NEEDS
from iraq.life.visitors import ROUTES
from iraq.life.gateway import BRANCHES, INDUSTRIES, SHIPMENTS_2026, INPUTS
from iraq.life.handover_report import national_rows
from iraq.life.security import assess, timing_margin
from iraq.life.settlement import InputShortfall
from worker_transition import sustained

BASE = "Open Iraq"
LOWER = "Lower population"
EVIDENCE = "Documented delivery and commissioning"
NO_GRID = "No documented grid projects"
DUTY = "2% final import duty"
SHOCK = "One disrupted oil year"


HOUSING = "Repairs and homes first"
PEOPLE = "Homes and shared services"
EARLY = "Homes, services and earlier automation"
SHARED = "Shared neighbourhood facilities"
EXPAND = "Expandable visitor routes"
MATCH = "Qualified bids across sectors"
BOTH = "Shared facilities and open routes"
WIDE = "Order-led expansion"
QUIET = "Order-led with half visitor demand"
INTEGRATED = "Integrated build"
DISRUPTED = "Integrated build under disruption"
SINGLE = "One session per setup"
# Keep each social comparison in the annual results and the detailed ledgers.
SOCIAL = {
    # Confirmed uses of one setup, expandable routes, allocation by unfilled bids.
    HOUSING: (0, False, False),
    PEOPLE: (2, True, False),
    EARLY: (2, True, False),
    SHARED: (2, False, False),
    SINGLE: (1, False, False),
    EXPAND: (0, True, False),
    MATCH: (0, False, True),
    BOTH: (2, True, False),
    WIDE: (2, True, True),
    QUIET: (2, True, True),
    INTEGRATED: (2, True, False),
    DISRUPTED: (2, True, False),
}
FASTER = dict(ai={"2027": "extensive", "2032": "near"}, robotics={"2027": "extensive", "2037": "near"})


def social_cases():
    """First isolate each change, then combine it and test weaker demand."""
    for name, (turns, routes, bids) in SOCIAL.items():
        terms = gateway_terms()
        policy = terms["policy"]
        if name in (HOUSING, PEOPLE, EARLY, INTEGRATED, DISRUPTED):
            policy["gateway"]["shelter_first"] = True
        if name in (EARLY, INTEGRATED, DISRUPTED):
            policy["technology_progress"].update(FASTER)
        if name in (INTEGRATED, DISRUPTED):
            policy["gateway"].update(early_replacement=True, supervisor_share=0.05)
        if name == DISRUPTED:
            policy["gateway"]["first_oil_factor"] = SHIPMENTS_2026
        if turns:
            policy["service_plan"]["alternatives"] = sharing_offers(turns)
        policy["service_push"].update(expand_routes=routes, match_bids=bids)
        if name == QUIET:
            policy["service_push"]["demand_factor"] = 0.5
        yield name, terms


def cases():
    yield BASE, gateway_terms()
    yield DUTY, gateway_terms(duty=0.02)
    yield "No extra processing", gateway_terms(expansion=0)
    yield "No overseas programme", gateway_terms(outreach=False)
    for recognised in (False, True):
        t = gateway_terms()
        # A hypothetical tariff abroad on goods only. Iraq opening its own
        # market cannot switch on acceptance at another country's border.
        goods = {p["name"] for p in PRODUCTS if p.get("factory")}
        for buyer in t["policy"]["international"]["buyers"]:
            if buyer["product"] in goods:
                buyer.update(duty=0.05, origin_verified=recognised, utilisation=1)
        yield ("Reciprocal preference test" if recognised else "5% duty abroad on partner goods"), t
    for label, share in (("Retain current surplus", 0), ("Reserve all eligible surplus", 1)):
        t = gateway_terms()
        t["policy"]["prosperity"].update(resident_share=share, mature_share=share)
        yield label, t
    build = FASTER | dict(supervisor_share=0.05)
    for name, params in (
        ("Four fifths from opening", dict(take_up=4 / 5)),
        ("Flexible hours", dict(take_up=4 / 5, flexible_hours=True)),
        ("Earlier AI with flexible hours", FASTER | dict(take_up=4 / 5, flexible_hours=True)),
        ("Earlier AI with four fifths from opening", FASTER | dict(take_up=4 / 5)),
        ("Original investment ramp", dict(invest=52)),
        ("Fixed infrastructure list", dict(expand=False)),
        ("New rail only", dict(rail_rehab=False)),
        ("Twice the network requirement", dict(network_intensity=2)),
        ("More industry mentors", dict(supervisor_share=0.05)),
        ("Half the completion rate", dict(completion=0.425)),
        ("No repair cost pass-through", dict(service_pass_through=0)),
        ("Import AI and robot systems", dict(procurement="import_systems")),
        ("Earlier AI and robotics", FASTER),
        ("Earlier automation and more mentors", build),
        ("Earlier grid replacement", dict(early_replacement=True)),
        ("Combined build with earlier grid replacement", build | dict(early_replacement=True)),
        ("Combined build under disruption", build | dict(first_oil_factor=SHIPMENTS_2026)),
        (
            "Earlier replacement under disruption",
            build | dict(first_oil_factor=SHIPMENTS_2026, early_replacement=True),
        ),
        ("No domestic bid allowance", dict(allowance_pct=0)),
        ("Half the prospective buyers", dict(orders=50)),
        ("No accepted automation trials", dict(production_trials=dict(machines=[], ai=[], robotics=[]))),
        ("No documented orders", dict(documented_orders=[])),
        (SHOCK, dict(first_oil_factor=SHIPMENTS_2026)),
        (
            "Disruption with original bank limit",
            dict(first_oil_factor=SHIPMENTS_2026, liquid_credit=False),
        ),
        ("Prolonged disruption", dict(first_oil_factor=SHIPMENTS_2026, oil_factor=SHIPMENTS_2026)),
    ):
        t = gateway_terms(outreach="documented_orders" not in params)
        p = t["policy"]
        for k, value in params.items():
            for group in (p["gateway"], p["technology_progress"], p["competition"], t["changes"]):
                if k in group or (k == "orders" and group is t["changes"]):
                    group[k] = value
                    break
            else:
                p[k] = value
        yield name, t
    yield from social_cases()
    yield LOWER, gateway_terms() | dict(population="fall1")
    grid_only = gateway_terms()
    grid_only["policy"]["grid_projects"] = []
    yield NO_GRID, grid_only
    yield EVIDENCE, evidence_terms()


def total(rows, key):
    return fsum(r[key] for r in rows)


def annual(name, r):
    months = list(national_rows(r))
    entries = []
    for i, y in enumerate(r["national"][1:]):
        year = y["year"]

        def current(key):
            return [a for a in r.get("programme_" + key, []) if a["year"] == year]

        period = months[i * 12 : i * 12 + 12]
        dec = period[-1]
        rate = dec["rate"]
        m = current("monthly")
        lines = current("gateway_lines")
        skills = current("gateway_skills")
        public = current("gateway_works")
        buyers = current("buyer_orders")
        works = [a for a in r["construction"] if a["year"] == year]
        machines = current("automation")
        kit = {}
        for family in ("ai", "robotics"):
            parts = [a for a in machines if a["family"] == family]
            kit[family + "_local_iqd_tn"] = total(parts, "system_local_m") * rate / 1e6
            kit[family + "_fx_bn"] = total(parts, "system_fx_m") / 1000
            kit[family + "_operating_h"] = total(parts, "managed_h")
        cap = y["investment_bn"]
        imported = y["capital_imports_bn"]
        entry = dict(
            case=name,
            year=year,
            residents_m=y["residents_m"],
            real_gdp_bn=y["annual_real_gdp_bn"],
            investment_bn=cap,
            capital_iqd_tn=(cap - imported) * rate / 1000,
            capital_fx_bn=imported,
            export_plant_bn=y["export_capital_bn"],
            works_bn=total(works, "investment_bn"),
            rail_rehab_bn=y["rail_upgrade_bn"],
            restored_km=y["rail_reopened_km"],
            digital_hubs=next(x["operating"] for x in public if x["network"] == "digital"),
            solar_grid_capital_bn=y["grid_capital_bn"],
            commissioned_mw=y["grid_completed_mw"],
            task_gwh=y["task_gwh"],
            task_water_mm3=y["task_water_mm3"],
            tuition_iqd_bn=total(m, "specialist_paid_m") * rate / 1000,
            specialists=total(skills, "available_specialists"),
            new_qualifications=total(skills, "qualified_next_year"),
            specialists_required=total(skills, "required_specialists"),
            **kit,
            processor_capital_bn=y["plant_paid_bn"],
            processor_fx_saved_bn=y["local_input_saving_bn"],
            local_machine_sales_bn=y["source_machines_bn"],
            machine_orders_bn=y["source_machines_orders_bn"],
            supplier_deliveries_bn=total(current("domestic_bids"), "filled_bn"),
            skills_gap_bn=total(lines, "skills_gap_bn"),
            network_gap_bn=total(lines, "network_gap_bn"),
            paid_lines=sum(x["receipts_bn"] > 1e-9 for x in lines),
            line_sales_bn=total(lines, "receipts_bn"),
            line_repeat_bn=total(lines, "repeat_bn"),
            line_net_fx_bn=total(lines, "net_fx_bn"),
            programme_collected_m=total(buyers, "collected_bn") * 1000,
            programme_foreign_cost_m=y.get("market_fx_bn", 0) * 1000,
            oil_bn=y["oil_bn"],
            exports_bn=y["exports_bn"],
            net_non_crude_bn=y["net_exports_bn"],
            imports_bn=y["imports_bn"],
            consumer_imports_bn=y["consumer_imports_bn"],
            service_imports_bn=y["service_imports_bn"],
            trade_bn=y["trade_bn"],
            opening_fx_bn=y["opening_fx_bn"],
            draw_bn=total(m, "bridge_draw_m") / 1000,
            interest_bn=total(m, "bridge_interest_m") / 1000,
            repaid_bn=total(m, "bridge_principal_m") / 1000,
            debt_bn=y["bridge_debt_bn"],
            closing_fx_bn=y["closing_fx_bn"],
            margin_bn=min(map(timing_margin, m)) / 1000,
            customs_iqd_tn=total(m, "customs_paid_m") * rate / 1e6,
            customs_unpaid_iqd_tn=m[-1]["customs_due_m"] * rate / 1e6,
            revenue_iqd_tn=total(m, "revenue_m") * rate / 1e6,
            peak_public_debt_bn=max(x["debt_m"] for x in m) / 1000,
            open_wallet_iqd_tn=total(m, "wallet_paid_m") * rate / 1e6,
            import_choice_bn=total(m, "wallet_import_paid_m") / 1000,
            wallet_choice=m[0]["wallet_choice"],
            home_maintenance=y["gateway_maintenance"],
            issued_iqd_tn=total(m, "issued_m") * rate / 1e6,
            retired_iqd_tn=total(m, "retired_m") * rate / 1e6,
            base_iqd=dec["base_iqd"],
            dividend_iqd=dec["dividend_iqd"],
            paid_fte_m=dec["paid_fte"] / 1e6,
            purchases_per_person=y["annual_household_use_per_resident_usd"],
            household_bn=y["household_bn"],
            care_pct=100 * y["care_need_share"],
            care_gap_hours_m=total(period, "care_gap_h") / 1e6,
            care_unpowered_gwh=fsum(
                max(0, h["care_requested_gwh"] - h["care_spare_gwh"]) for h in period
            ),
            basic_gap_m=total(m, "guarantee_gap_m"),
            short_categories=" / ".join(
                x["category"]
                for x in r["uses"]
                if x["year"] == year and x.get("real_shortage_bn", 0) > 1e-9
            ),
            short_dates=" / ".join(
                f"{year}-{x['month']:02d}" for x in period if not x["minimum_without_pay"]
            ),
            care_gap_dates=" / ".join(f"{year}-{x['month']:02d}" for x in period if not x["care_met"]),
            housing_gap=y["remaining_gap"],
            hdi=y["hdi_conditional"],
            short_months=sum(not h["minimum_without_pay"] for h in period),
            provision_gaps=sum(not h["provision_met"] for h in period),
            **account(y, period, m),
            **national_account(
                y, period, m,
                [x for x in r["uses"] if x["year"] == year and x["payer"] == "household"],
                current("services"), current("visitor_routes"), lines,
            ),
        )
        entries.append(entry)
    return entries, sustained(months, lambda h: h["provision_met"])


def markets(r):
    output = []
    for key in gateway_terms()["policy"]["international"]["projects"]:
        bids = [b for b in r["programme_buyer_orders"] if b["project"] == key]
        cost = [a for a in r["programme_market_work"] if a["project"] == key]
        fx = total(cost, "foreign_usd_m")
        output.append(
            dict(
                destination=key,
                prospect_lists=len(set(x["buyer_id"] for x in bids)),
                products=" / ".join(sorted({x["product"] for x in bids})),
                contacts=total(bids, "contacts"),
                qualified=total(bids, "qualified"),
                trials=total(bids, "trial_buyers"),
                sales_m=total(bids, "collected_bn") * 1000,
                repeat_m=total(bids, "repeat_collected_bn") * 1000,
                foreign_work_m=fx,
                local_work_iqd_m=total(cost, "domestic_iqd_m"),
                retained_after_fx_work_m=total(bids, "retained_bn") * 1000 - fx,
            )
        )
    return output


def run(pair):
    name, t = pair
    try:
        r = replay(**t)
    except InputShortfall as exc:
        detail = {}
        if name == EVIDENCE:
            detail["evidence"] = exc.closed_years
        return dict(case=name, stop=str(exc)), [], detail
    security = assess(r)
    rows, start = annual(name, r)
    last = rows[-1]
    summary = dict(
        case=name,
        stop="",
        exports_bn=last["exports_bn"],
        real_gdp_bn=last["real_gdp_bn"],
        household_each=last["purchases_per_person"],
        basic_iqd=last["base_iqd"],
        dividend_iqd=last["dividend_iqd"],
        basic_gaps=security["short_months"],
        arrears=security["treasury_arrears_months"],
        finance_and_order_pass=security["timing_test_passed"],
        population_path=t["population"],
        care_gaps=security["months_short_care"],
        national_from=start or "Never",
        exposed=security["exposed_months"],
        worst_margin_bn=security["minimum_timing_margin_bn"],
        debt_repaid=security["bridges_repaid"],
        fiscal_iqd_tn=total(rows, "revenue_iqd_tn"),
        customs_iqd_tn=total(rows, "customs_iqd_tn"),
        imports_bn=total(rows, "imports_bn"),
        machinery_fx_bn=total(rows, "capital_fx_bn"),
        skills_gap_bn=total(rows, "skills_gap_bn"),
        network_gap_bn=total(rows, "network_gap_bn"),
        processing_fx_bn=total(rows, "processor_fx_saved_bn"),
        supplier_bn=last["supplier_deliveries_bn"],
        partner_sales_m=total(rows, "programme_collected_m"),
        partner_work_fx_m=total(rows, "programme_foreign_cost_m"),
        oil_first_bn=rows[0]["oil_bn"],
        first_choice=next((x["year"] for x in rows if x["wallet_choice"] == "home"), "Never"),
    )
    detail = {}
    if name == EVIDENCE:
        detail["evidence"] = r["programme_evidence_years"]
    if name == BASE:
        detail = {k: r["programme_gateway_" + k] for k in ("lines", "skills", "works")}
        rates = {r["year"]: r["rate"] for r in national_rows(r)}
        detail["grid"] = []
        for y in r["national"][1:]:
            year = y["year"]
            local = y["grid_capital_bn"] * 1000 - y["grid_build_fx_m"]
            detail["grid"].append(dict(
                year=year, proposal=f"National grid procurement {year}" if y["grid_started_mw"] else "",
                started_mw=y["grid_started_mw"], pipeline_mw=y["grid_pipeline_mw"],
                completed_mw=y["grid_completed_mw"], first_service_year=year + 1 if y["grid_completed_mw"] else "",
                replacement_due=year + 1 + PROFILE["grid"]["life"] if y["grid_completed_mw"] else "",
                operating_stock_mw=y["grid_online_mw"], delivered_gwh=y["task_grid_gwh"],
                build_hours=y["grid_crew_h"], capital_bn=y["grid_capital_bn"],
                local_iqd_bn=local * rates[year] / 1000, imported_usd_m=y["grid_build_fx_m"],
                operation_hours=y["grid_operation_h"], upkeep_usd_m=y["grid_upkeep_m"],
                foreign_upkeep_usd_m=y["grid_service_fx_m"], replacement_value_usd_m=y["grid_renewal_m"],
                confirmed_projects=0,
            ))
        detail.update(
            processors=r["processors"], markets=markets(r), suppliers=r["programme_domestic_bids"]
        )
    if name == BASE or name in SOCIAL:
        detail["routes"] = [dict(case=name, **a) for a in r["programme_visitor_routes"]]
        rates = {row["year"]: row["rate"] for row in national_rows(r)}
        detail["contracts"] = [
            dict(case=name, year=a["year"], activity=a["activity"], title=a["title"],
                 method=a.get("method", "Standard"), unit=a["unit"], delivered=a["delivered"],
                 local_iqd_bn=(a["cost_m"] - a["imports_m"]) * rates[a["year"]] / 1000,
                 imports_usd_m=a["imports_m"], paid_h=a["paid_h"], voluntary_h=a["voluntary_h"],
                 lease_usd_m=a["lease_m"], upkeep_usd_m=a["upkeep_m"])
            for a in r["programme_services"] if name in (BASE, SHARED) or a["activity"] in SHARING
        ]
    return summary, rows, detail


def product_map(detail):
    from iraq.life.gateway import ROUTES

    with (ROOT / "national/iraq/planning/markets.csv").open() as f:
        projects = {a["product"]: a for a in csv.DictReader(f)}
    items = []
    for product, industry in BRANCHES.items():
        route = ROUTES[product]
        p = projects.get(product)
        if not p and product != "Defence equipment sector":
            raise ValueError("No development route for " + product)
        lines = [x for x in detail["lines"] if x["product"] == product]
        start = next((x["year"] for x in lines if x["receipts_bn"] > 1e-9), "None")
        items.append(
            route
            | dict(
                network=INDUSTRIES[industry]["network"],
                task=INDUSTRIES[industry]["task"],
                first_offer=p["first_offer"] if p else "Excluded",
                next_business=p["next_business"] if p else "",
                buyer_test=p["buyer_test"] if p else "",
                resident_activities=" / ".join(a["name"] for a in FORMATS if a["parent"] == product),
                first_receipt=start,
                capital_2027_50_bn=total(lines, "investment_bn"),
                sales_2050_bn=lines[-1]["receipts_bn"],
                net_fx_2050_bn=lines[-1]["net_fx_bn"],
            )
        )
    return items


def compare(rows):
    return grid(
        [
            "National path",
            "Exports $bn",
            "Use each $",
            "Basic gaps¹",
            "Care gaps¹",
            "Treasury late¹",
            "FX exposed¹",
            "Worst FX $bn",
            "Supply from",
        ],
        [
            [
                a["case"],
                *(
                    [
                        f"{a['exports_bn']:,.1f}",
                        f"{a['household_each']:,.0f}",
                        a["basic_gaps"],
                        a["care_gaps"],
                        a["arrears"],
                        a["exposed"],
                        f"{a['worst_margin_bn']:,.2f}",
                        a["national_from"],
                    ]
                    if not a["stop"]
                    else ["—"] * 7 + [a["stop"]]
                ),
            ]
            for a in rows
        ],
    )


def industries(detail):
    rows = []
    for industry, r in INDUSTRIES.items():
        lines = [x for x in detail["lines"] if x["industry"] == industry]
        last = [x for x in lines if x["year"] == 2050]
        rows.append(
            [
                industry,
                f"{int(r['employed_2021']):,}",
                r["capability"],
                r["buyer"],
                r["network"],
                f"{total(lines, 'investment_bn'):,.2f}",
                f"{total(last, 'receipts_bn'):,.2f}",
                f"{total(last, 'net_fx_bn'):,.2f}",
            ]
        )
    return grid(
        [
            "Iraqi base",
            "2021 employed",
            "What to add",
            "First customers to approach",
            "Link",
            "Plant $bn¹",
            "Sales $bn²",
            "Net FX $bn²",
        ],
        rows,
    )


def budgets(years):
    return grid(
        [
            "Year",
            "Capital IQD tn",
            "Capital FX $bn",
            "Works $bn",
            "AI + robots IQD tn",
            "AI + robots FX $bn",
            "Qualifications",
            "Oil $bn",
            "Other exports $bn",
            "Imports $bn",
            "Draw $bn",
            "Interest $bn",
            "Principal $bn",
            "FX close $bn",
        ],
        [
            [
                a["year"],
                f"{a['capital_iqd_tn']:,.1f}",
                f"{a['capital_fx_bn']:,.1f}",
                f"{a['works_bn']:,.1f}",
                f"{a['ai_local_iqd_tn'] + a['robotics_local_iqd_tn']:,.2f}",
                f"{a['ai_fx_bn'] + a['robotics_fx_bn']:,.2f}",
                f"{a['new_qualifications']:,.0f}",
                *[
                    f"{a[k + '_bn']:,.2f}"
                    for k in ("oil", "exports", "imports", "draw", "interest", "repaid", "closing_fx")
                ],
            ]
            for a in years
        ],
    )


def materials(processed):
    output = []
    for name, amount, cap, parts, local, repair, quote in INPUTS:
        rows = [x for x in processed if x["resource"] == name]
        first = next((x["year"] for x in rows if x["used_lots"]), "None")
        output.append(
            [
                name,
                f"{amount:,}",
                f"{amount * 0.05:,.0f}",
                cap,
                parts,
                local,
                repair,
                quote,
                f"{total(rows, 'plant_paid_bn') * 1000:.2f}",
                first,
                f"{1000 * (total(rows, 'avoided_bn') - total(rows, 'imported_bn')):,.2f}",
            ]
        )
    return grid(
        [
            "Input",
            "2024 tonnes",
            "Additional t/y",
            "Plant $/t/y",
            "Parts $/t",
            "Local $/t",
            "Repair $/t",
            "Rival $/t out",
            "Plant $m",
            "First use",
            "FX saved $m",
        ],
        output,
    )


def chart(years, scenarios):
    from xml.sax.saxutils import escape

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 576" role="img" aria-labelledby="title desc">',
        '<title id="title">How local industry could grow under open trade</title>',
        '<desc id="desc">Modelled Iraqi machinery sourcing, real annual export receipts and three whole-country sensitivities. Values and assumptions are in the linked national accounts.</desc>',
        '<rect width="1120" height="576" fill="#faf7ed"/>',
        '<g font-family="Arial, sans-serif">',
    ]
    navy, green, rust = "#12333b", "#007466", "#a34922"

    def label(x, y, msg, size=18, color=navy, weight=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(msg)}</text>'
        )

    def box(x, y, width, height, colour):
        svg.append(f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height}" fill="{colour}"/>')

    label(
        40,
        39,
        "IRAQ     /     OPEN TRADE SCENARIO                                       2027 – 2050",
        16,
        green,
        700,
    )
    label(40, 84, "Build the supply chain, then compete for orders", 36, navy, 700)
    label(
        40,
        119,
        "Both vertical scales start at zero. The three comparisons use the same population path.",
        18,
    )
    sales = [a["exports_bn"] for a in years]
    for x, title, values, scale, colour in (
        (
            40,
            "Iraqi share of machinery orders",
            [
                a["local_machine_sales_bn"] / a["machine_orders_bn"] * 100
                if a["machine_orders_bn"]
                else 0
                for a in years
            ],
            100,
            green,
        ),
        (585, "Annual non-crude receipts, $bn", sales, 100 * (int(max(sales) / 100) + 1), rust),
    ):
        label(x, 166, title, 22, navy, 700)
        for part in (0, 0.5, 1):
            y = 350 - 150 * part
            label(x + 48, y + 6, f"{scale * part:,.0f}" + ("%" if x == 40 else ""), 15, navy, 400, "end")
            box(x + 60, y, 412, 1, "#cad4cb")
        px = [x + 60 + 412 * i / 23 for i in range(24)]
        py = [350 - 150 * v / scale for v in values]
        points = " ".join(f"{a:.2f},{b:.2f}" for a, b in zip(px, py))
        svg.append(f'<polyline points="{points}" stroke="{colour}" fill="none" stroke-width="4"/>')
        for i in (0, 8, 16, 23):
            svg.append(f'<circle cx="{px[i]:.2f}" cy="{py[i]:.2f}" r="5" fill="{colour}"/>')
            label(px[i], 375, str(years[i]["year"]), 16, navy, 400, "middle")
    box(0, 401, 1120, 175, navy)
    label(40, 436, "What changes 2050 non-crude receipts?", 23, "#ffffff", 700)
    for i, (key, title) in enumerate(
        [
            ("Import AI and robot systems", "Import AI and robots"),
            (BASE, "Build locally"),
            ("More industry mentors", "Build locally + more mentors"),
        ]
    ):
        x = 40 + i * 356
        label(x, 470, title, 18, "#e0ece8")
        label(x, 510, f"${scenarios[key]['exports_bn']:,.0f}bn", 30, "#ffcd89", 700)
    label(
        40,
        552,
        "Constant 2024 USD. Sales depend on assumed customers and plant performance. Local access remains unverified.",
        17,
        "#dce9e7",
    )
    return "\n".join(svg + ["</g></svg>", ""])


def freedom_summary(results):
    """Only sustained years, with the complete household and workload comparison beside them."""
    paths = {r["case"]: (r, rows) for r, rows, _ in results}
    rows = []
    for name in (BASE, "Flexible hours", "Earlier AI and robotics", "Earlier AI with flexible hours"):
        summary, annual_rows = paths[name]
        last = annual_rows[-1]
        start = None
        for row in annual_rows:
            if row["available_pct"] > 80 + 1e-8:
                start = None
            elif start is None:
                start = row["year"]
        rows.append(
            [
                name,
                start or "Full offer",
                f"{last['paid_h_per_resident']:,.1f}",
                f"{last['purchases_per_person']:,.0f}",
                f"{last['base_iqd']:,.0f}",
                f"{last['dividend_iqd']:,.0f}",
                summary["basic_gaps"],
                int(total(annual_rows, "foundation_months")),
            ]
        )
    comparison = grid(
        [
            "National case",
            "80% from¹",
            "Paid h/person",
            "Use $/person",
            "Basic IQD",
            "Dividend IQD",
            "Basic gaps",
            "Foundation months",
        ],
        rows,
    )
    fixed = paths["Four fifths from opening"][0]["stop"]
    shock = (
        f"With four-fifths availability from the start, the run stops because {fixed}." if fixed else ""
    )
    return f"""**If a workshop can finish five days of orders in four, who gets the fifth day?** The flexible case lets private workers offer fewer hours when last year's workload left room. The basic domestic order is independent of both employment and the common dividend.

{comparison}

¹ First year at four-fifths availability through 2050. Paid hours and household purchases are annual 2050 values per resident, including children. The IQD columns are December 2050 amounts per resident. Basic gaps count missed months out of 288. Foundation months count those with the basic order, housing, water and essential electricity together. Local access, actual leisure and happiness remain unknown.

{shock} Compare the two earlier technology runs. The smaller offer leaves paid time unchanged when firms already need fewer hours. Reaching the preferred schedule alone cannot establish that people gained a day off."""


def everyday_summary(results):
    paths = {summary["case"]: rows for summary, rows, _ in results}
    base, shared = paths[BASE], paths[SHARED]
    homes, both = paths[HOUSING], paths[EARLY]
    b, c = base[0], shared[0]

    def closes(rows):
        last_gap = max((i for i, y in enumerate(rows) if y["housing_gap"] > 1e-6), default=-1)
        if last_gap == len(rows) - 1:
            return "still open in 2050"
        return "December " + str(rows[last_gap + 1]["year"])

    def show(row, key):
        return f"{row[key]:,.2f}" if key else "Unknown"

    household = grid(
        ["Everyday need", "What Iraq can currently model", "2027", "2035", "2050"],
        [[name, label, *(show(base[i], key) for i in (0, 8, 23))] for name, label, key in NEEDS],
    )
    s, v, e = base[-1], paths[EXPAND][-1], paths[WIDE][-1]
    intro = f"""**Start with the household.** In January 2027 the model settles the basic order without wages but starts **{b["housing_gap_january"]/1e6:.2f} million homes short**. Giving repairs and housing first call on funded building work closes the shortage in {closes(homes)} instead of {closes(base)}. That raises the months with the basic order, housing, water and essential electricity together from **{int(total(base, "foundation_months"))} to {int(total(homes, "foundation_months"))} out of 288**.

{household}

These national figures track supply. One person can book many journeys and another can have no usable route. The combined household health and learning account cannot establish who obtained medicine. See the [access tests and opening priorities](national/EVERYDAY.md).

**Change the way services work.** Let a school offer evening tuition, a library share its computers and a mobile projection team serve several neighbourhoods. In the shared facilities experiment, the first year buys **{c["tutoring_mh"]-b["tutoring_mh"]:.2f} million more tutoring hours** and **{c["screenings_m"]-b["screenings_m"]:.2f} million more cinema admissions**. The public contracts use **{c["local_services_iqd_bn"]-b["local_services_iqd_bn"]:,.1f} billion more local IQD** and **${b["services_fx_m"]-c["services_fx_m"]:,.1f} million less FX**. With one session per setup the standard methods win.

**Grow services alongside manufacturing.** Education, design, engineering, logistics, software, creative rights and hospitality can earn foreign currency. Allowing additional sites on nine visitor routes raises 2050 trips from **{s["visitor_trips_m"]:.2f}m to {v["visitor_trips_m"]:.2f}m**. Giving every qualifying export bid a proportional allocation as well as sharing facilities yields {e["visitor_trips_m"]:.2f}m trips but reduces total net service earnings from ${s["net_services_bn"]:.1f}bn to ${e["net_services_bn"]:.1f}bn. This extreme case assumes {e["visitor_rooms"]/1e6:.2f}m operating rooms. [Compare the routes and what they displace](national/EVERYDAY.md#services-and-tourism)."""
    compared = grid(
        ["National case", "Basic misses", "Foundation months", "2050 paid hours¹",
         "Purchases¹ $", "Trips m", "Rooms, thousands", "Tourism net FX $bn", "All services net FX $bn"],
        [[name, int(total(rows, "short_months")), int(total(rows, "foundation_months")),
          f"{y['paid_h_per_resident']:.1f}", f"{y['purchases_per_person']:,.0f}",
          f"{y['visitor_trips_m']:.2f}", f"{y['visitor_rooms']/1000:,.1f}",
          f"{y['visitor_net_bn']:.2f}", f"{y['net_services_bn']:.2f}"]
         for name in [BASE, *SOCIAL]
         for rows in [paths[name]] for y in [rows[-1]]],
    )
    routes = {(x["case"], x["route"]): x for _, _, detail in results
              for x in detail.get("routes", []) if x["year"] == 2050}
    tourism = grid(
        ["Purpose", "Location", "What to organise", "Base trips m", "Expandable trips m", "Expandable receipts $m"],
        [[route.name, route.area, route.work, f"{routes[BASE,route.name]['trips']/1e6:.3f}",
          f"{routes[EXPAND,route.name]['trips']/1e6:.3f}", f"{routes[EXPAND,route.name]['sales_bn']*1000:,.1f}"]
         for route in ROUTES],
    )
    passed, options = tradeoffs(results)
    frontier = grid(
        ["National case", "Foundation months", "Broader supply months", "Tutoring hours m", "Paid dividends $bn"],
        [[name, months, supplied, f"{lessons:,.2f}", f"{dividend:,.2f}"]
         for name, (months, supplied, lessons, dividend) in options.items()],
    )
    integrated = paths[INTEGRATED][-1]
    shock = paths[DISRUPTED]
    misses = ", ".join(y["short_dates"] for y in shock if y["short_dates"]) or "none"
    intro += f"""

**Put the changes together.** The integrated build combines the housing, shared facilities and visitor options with earlier AI, robotics, mentoring and grid replacement. In 2050 paid hours per resident fall from {s["paid_h_per_resident"]:.1f} in Open Iraq to {integrated["paid_h_per_resident"]:.1f}, while annual purchases rise from ${s["purchases_per_person"]:,.0f} to ${integrated["purchases_per_person"]:,.0f}. Neither proves more leisure or happiness. With the opening oil disruption, months missing part of the protected order are {misses}. [Compare the trade-offs across all paths](national/EVERYDAY.md#which-plans-merit-another-test)."""
    contrast = f"""**What changes for residents?** Combining earlier automation, shared facilities, repairs first and additional visitor sites gives {both[-1]["paid_h_per_resident"]:.1f} paid hours and ${both[-1]["purchases_per_person"]:,.0f} in purchases per resident in 2050. Open Iraq has {s["paid_h_per_resident"]:.1f} hours and ${s["purchases_per_person"]:,.0f}. The combined case changes several policies. The individual cases below help distinguish their effects.

{compared}

¹ Months span the full 2027–2050 transition. All other figures are for 2050. Paid hours and purchases are annual averages per resident including children. Purchases include earnings and savings. Net FX deducts imported inputs and selling costs before capital and debt service. The last column already includes tourism.

{tourism}

## Which plans merit another test?

Among the {len(results)-1} paths on the same population calendar, {passed} meet the basic order and the [settlement timing test](iraq/life/security.py). This checks Treasury arrears, equipment payments, repayment of the bridge and coverage of immediate invoices from opening FX. Every failed path stays in the [case register](../docs/data/iraq-gateway-cases.csv).

Of those {passed}, the following paths have a trade-off or tie across four measures. A path leaves this table only if another performs at least as well on every measure and better on at least one. Compare more months with the four foundations together, more months passing the broader national supply test, more tutoring hours and larger dividends actually paid. Figures are cumulative over 2027–2050 and compared at the precision shown. The two month counts overlap. Paid hours are reported separately and carry no preference. Dividends use constant 2024 USD equivalent. GDP carries no weight.

{frontier}

These four choices are open to challenge. More tutoring may reflect a need for extra help. A fall in hours may reflect lost opportunities. The lower-population run is reported separately because its national totals use a different denominator. Check voluntary choices, service quality, unequal access, unpaid work and direct life evaluations before recommending any path. The table cannot identify the happiest society."""
    return intro, contrast


def publish(results):
    intro, contrast = everyday_summary(results)
    cases = [dict.fromkeys(results[0][0], "") | a for a, _, _ in results]
    base, years, detail = results[0]
    detail = detail.copy()
    by_name = {x["case"]: x for x in cases}
    duty = by_name[DUTY]
    shock = by_name[SHOCK]
    if not years or len(years) != 24 or len(detail["lines"]) != 1440:
        raise ValueError("Incomplete Iraq programme")
    for key in ("contracts", "routes"):
        detail[key] = [row for _, _, data in results for row in data.get(key, [])]
    detail["evidence"] = next(data["evidence"] for r, _, data in results if r["case"] == EVIDENCE)
    detail["products"] = product_map(detail)
    detail["capabilities"] = capabilities(detail["lines"], detail["works"])
    targets = {
        f"docs/data/iraq-gateway-{name}.csv": table(rows)
        for name, rows in (
            detail | dict(cases=cases, annual=[r for _, data, _ in results for r in data])
        ).items()
    }
    targets["docs/iraq-freedom.html"] = reader(targets)
    targets["docs/images/iraq-gateway.svg"] = chart(years, by_name)
    selected = [y for y in years if y["year"] in (2027, 2030, 2035, 2040, 2045, 2050)]
    key = grid(
        [
            "Year",
            "Residents m",
            "Iraqi machinery¹",
            "Non-crude $bn",
            "Basic IQD",
            "Dividend IQD",
            "Service exports $bn",
            "Paid FTE m",
        ],
        [
            [
                x["year"],
                f"{x['residents_m']:.2f}",
                f"{100 * x['local_machine_sales_bn'] / x['machine_orders_bn']:.1f}%",
                f"{x['exports_bn']:,.1f}",
                f"{x['base_iqd']:,.0f}",
                f"{x['dividend_iqd']:,.0f}",
                f"{x['service_exports_bn']:,.1f}",
                f"{x['paid_fte_m']:.2f}",
            ]
            for x in selected
        ],
    )
    brief = f"""The recovery case covers the basic order in **{288 - base["basic_gaps"]} of 288 months**. Its broader national supply test holds continuously from **{base["national_from"]}**. That wider test includes targeted support and the public service budget. Repeating the disrupted oil year leaves **{shock["basic_gaps"]} months** below the basic order. Local access remains unverified.

{key}

¹ Share of machinery orders supplied by Iraqi builders by invoice value, including imported parts. Service exports are part of non-crude receipts. IQD columns show December amounts per resident. Paid work is measured in full-time equivalents. The simulation assumes buyers, access to inputs and rapid learning."""
    warning = by_name["No documented orders"]["stop"]
    if warning:
        brief += f" With the documented order book empty, the simulation stops. {warning}."
    fast = by_name["Earlier automation and more mentors"]
    brief += f"""

**The combined investment case** brings forward AI and robotics and increases industry mentoring. Under the same recovered oil path, 2050 purchases per resident move from **${base["household_each"]:,.0f} to ${fast["household_each"]:,.0f}** and the common December dividend from **{base["dividend_iqd"]:,.0f} to {fast["dividend_iqd"]:,.0f} IQD**. Household purchases include earnings and savings. The common order stands independently of the dividend."""
    early = by_name["Combined build with earlier grid replacement"]
    brief += f"""

**Reliable power matters for public services.** The combined case sustains the full national test from **{fast["national_from"]}**. Ordering replacement generation one construction cycle earlier moves that date to **{early["national_from"]}**, with 2050 non-crude receipts of **${early["exports_bn"]:,.0f}bn** versus **${fast["exports_bn"]:,.0f}bn**. The test still requires funded crews, imports and completed installations."""
    markets = detail["markets"]
    abroad = by_name["5% duty abroad on partner goods"]
    access = by_name["Reciprocal preference test"]
    margin = total(markets, "retained_after_fx_work_m")
    sign = "a deficit of" if margin < 0 else "a surplus of"
    fiscal = f"""With zero duty, the local repair offer first wins in **{base["first_choice"]}**. The 2% comparison collects **{results[1][1][0]["customs_iqd_tn"]:.2f} trillion IQD** in 2027 and **{duty["customs_iqd_tn"]:.2f} trillion** over the run. The open case changes cumulative Treasury receipts by **{base["fiscal_iqd_tn"] - duty["fiscal_iqd_tn"]:+.2f} trillion IQD** including all downstream tax responses. This is a proxy on household imports. Neither path establishes current statutory revenue or the fiscal cost of abolishing every levy.

Across 11 proposed destinations, the model collects **${total(markets, "sales_m"):.2f}m** over 24 years, including **${total(markets, "repeat_m"):.2f}m** in repeats. After attributed export inputs, selling costs and foreign programme work, **{sign} ${abs(margin):.2f}m** remains before **{total(markets, "local_work_iqd_m") / 1000:.2f}bn IQD** of domestic work. Adding a hypothetical 5% foreign duty on partner goods changes collections to **${abroad["partner_sales_m"]:.2f}m**. Full recognition and use of a hypothetical zero rate gives **${access["partner_sales_m"]:.2f}m**. These customers account for only a small part of the national projection."""
    rows = {a["case"]: years for a, years, _ in results}
    supported = detail["evidence"]
    dated = {v["year"]: v for v in supported}
    x = years[-1]
    last = supported[-1]
    other = rows[LOWER][-1]
    until = last["year"]
    matched = next(row for row in years if row["year"] == until)
    comparison = grid(
        ["National test", "Open Iraq ambition", "Documented delivery and commissioning"],
        [
            [f"Catalogue receipts in {until}, $bn", f"{matched['line_sales_bn']:,.2f}", f"{last['receipts_bn']:,.2f}"],
            [f"Additional grid capacity in service in {until}, GW", f"{detail['grid'][until-2027]['operating_stock_mw']/1000:.2f}", f"{last['grid_online_mw']/1000:.2f}"],
            [f"Closing FX in {until}, $bn", f"{matched['closing_fx_bn']:,.2f}", f"{last['closing_fx_bn']:,.2f}"],
            ["2050 non-crude receipts", f"${x['exports_bn']:,.2f}bn", "Year incomplete" if until < 2050 else f"${by_name[EVIDENCE]['exports_bn']:,.2f}bn"],
            ["Funding test", "Passes on assumed sales" if base["finance_and_order_pass"] else "Fails",
             by_name[EVIDENCE]["stop"] or "See settlement results"],
        ],
    )
    demography = grid(
        ["2050 with the same economic rules", "WPP-based path", "Births falling 1% a year"],
        [[label, *[f"{row[k]:,.{digits}f}" for row in (x, other)]]
         for label, k, digits in (
            ("Residents, millions", "residents_m", 2),
            ("Household purchases, $bn", "household_bn", 1),
            ("Annual purchases per resident, $", "purchases_per_person", 0),
            ("Basic December order per resident, IQD", "base_iqd", 0),
            ("Non-crude exports, $bn", "exports_bn", 1),
            ("Service receipts, $bn", "service_exports_bn", 1),
            ("Service FX after foreign operating costs, $bn", "net_services_bn", 1),
         )],
    )
    headline = f"""**What could pay for the plan?** Use the documented path to assess what the submitted records support. The public register contains no accepted projects, deliveries or trials. Opening oil and existing non-crude activity remain scenario assumptions. Neither path establishes borrowing capacity.

{comparison}

The evidence run stops at the first invoice it cannot cover. A missing year has no projected income or reserve balance. The separate orders-only stress retains assumed grid and technology expansion. Its funding gap differs for that reason.

{demography}

Both demographic paths grow. They change population and age structure together. Purchases include wages and savings. Service earnings are part of non-crude exports and exclude capital and debt payments from the operating deduction."""
    brief = headline + "\n\n" + brief
    comparison_rows = grid(
        ["Year", "Ambition receipts $bn", "Supported receipts $bn", "Ambition net $bn", "Supported net $bn", "Supported closing FX $bn"],
        [[year, *(f"{val:,.3f}" for val in (row["line_sales_bn"], dated[year]["receipts_bn"],
            total([r for r in detail["lines"] if r["year"] == year], "net_fx_bn"), dated[year]["net_fx_bn"],
            dated[year]["closing_fx_bn"]))] for row in years if (year := row["year"]) in dated and year in (2027,2030,2035,2040,2045,until)],
    )
    g = detail["grid"]
    shock_grid = by_name[NO_GRID]
    engineering = f"""The assumed 2027 package starts **{g[0]["started_mw"]/1000:.2f} GW**. The first year alone needs **{g[0]["build_hours"]/1e6:.1f} million installation hours**, **{g[0]["local_iqd_bn"]/1000:.2f} trillion local IQD** and **${g[0]["imported_usd_m"]/1000:.2f}bn FX**. Completion of {g[2]["completed_mw"]/1000:.2f} GW at the end of 2029 contributes power from 2030. These are procurement requirements. No named site, connection or commissioning team has been confirmed for that package.

**No documented grid projects** keeps the ambitious customers and technology assumptions but admits no unsupported additions to this grid programme. In 2050 non-crude receipts fall to **${shock_grid['exports_bn']:,.2f}bn**. The wider national supply test is never sustained. The run completes but fails the timing test.

{comparison_rows}

Receipts here cover the 60 catalogue lines only. The two net columns deduct foreign inputs and selling costs on those lines. National closing FX also reflects oil, inherited exports, imports, financing and other flows."""
    summary = freedom_summary(results)
    for path, blocks in (
        ("NATIONAL_RECORD.md", {"gateway": brief, "freedom": summary, "everyday": intro}),
        ("national/EVERYDAY.md", {"social-comparison": contrast}),
        ("national/FREEDOM.md", {"freedom": summary}),
        ("docs/iraq-public-discussion.md", {"proposals": proposals()}),
        (
            "national/GATEWAY.md",
            dict(
                gateway=brief,
                engineering=engineering,
                cases=compare(cases),
                industries=industries(detail),
                budgets=budgets(years),
                materials=materials(detail["processors"]),
                access=fiscal,
            ),
        ),
    ):
        targets[path] = replace_tables((ROOT / path).read_text(), blocks)
    return targets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(run, cases()))
    for path, contents in publish(results).items():
        file = ROOT / path
        if args.check:
            if not file.is_file() or file.read_text() != contents:
                raise SystemExit("Stale open-trade account in " + path)
        else:
            file.write_text(contents)
    print(
        len(results),
        "national paths,",
        sum(len(a) for _, a, _ in results),
        "complete case-years,",
        len(results[0][2]["lines"]),
        "reference product-years",
    )


if __name__ == "__main__":
    main()
