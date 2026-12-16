"""Run the alternative construction calendars through the same monthly accounts."""

from copy import deepcopy
from math import fsum

from national_statements import annual_accounts, grid, value
from render_readme import BLUE, MUTED, RUST, TEAL, Figure, table
from iraq.life import default_terms, early_terms, investment_schedule, replay
from iraq.life.catalogue import PRODUCTS
from iraq.planning import RATE, build, by_year, same
from iraq.planning.projects import capital_register


def scenarios():
    """Match each stress against the current schedule. Do not assume future orders sell."""
    base, early = default_terms(), early_terms()
    original = base["policy"]["industry"]
    amended = early["policy"]["industry"]
    yield "Current", base
    yield "Front-loaded", early
    for key, label in (("orders_bn", "Factory dates only"), ("cover_months", "Credit timing only")):
        case = default_terms()
        case["policy"]["industry"][key] = amended[key]
        yield label, case
    case = early_terms()
    case["policy"]["industry"]["cover_months"] = original["cover_months"]
    yield "Early with original credit timing", case
    protected = early_terms()
    protected["policy"]["preopening_priority"] = 0.45
    yield "Household priority until opening", protected
    for label in ("Lower oil price", "Half the buyers", "Slower automation", "Delayed openings",
                  "Costlier credit", "Combined stress"):
        for name, inputs in (("Current", base), ("Front-loaded", early),
                             ("Household priority", protected)):
            case = deepcopy(inputs)
            policy, changes = case["policy"], case["changes"]
            combined = label == "Combined stress"
            if combined or label == "Lower oil price":
                case["future"] = "oil-price"
            if combined or label == "Half the buyers":
                changes["orders"] = 50
            if combined or label == "Slower automation":
                policy["task_profile"] = "extensive"
            if combined or label == "Delayed openings":
                policy["industry"]["build_years"] += 2
                changes.update(delay=2, lag=3)
            if combined or label == "Costlier credit":
                policy["industry"]["rate"] = 0.09
            yield name + " · " + label, case


def outcomes(run, name):
    """Report actual openings, output, work and household use alongside paid orders."""
    construction = by_year(run["construction"])
    services = by_year(run["programme_services"])
    trades = by_year(run["trade"])
    factories = {r["name"] for r in PRODUCTS if r["factory"]}
    months = by_year(run["programme_monthly"])
    for y, a in zip(run["national"][1:], annual_accounts(run), strict=True):
        year = y["year"]
        assets = {r["id"]: r for r in construction[year]}
        contracts = {r["activity"]: r for r in services[year]}
        goods = [v for v in trades[year] if v["product"] in factories]
        work = y["task_work_h"]
        net = work - y["required_work_h"]
        same(net, y["task_saved_h"] - y["task_support_h"], "Operating time saved")
        yield dict(
            case=name, year=year,
            target_pct=months[year][0]["investment_rate"] * 100,
            household_priority_bn=fsum(m["household_priority_m"] for m in months[year]) / 1000,
            capital_bn=y["investment_bn"],
            capital_iqd_tn=y["local_investment_bn"] * RATE / 1000,
            capital_fx_bn=y["capital_imports_bn"],
            factory_requests_bn=y["industrial_requested_bn"],
            factory_orders_bn=y["industrial_order_bn"],
            factory_deferred_bn=y["industrial_deferred_bn"],
            factory_opened_bn=y["industrial_opened_bn"],
            factory_pipeline_bn=y["industrial_pipeline_bn"],
            domestic_capacity_bn=y["domestic_capacity_bn"],
            supplier_tooling_bn=y["tooling_bn"],
            iraqi_machinery_bn=y["source_machines_bn"],
            machinery_orders_bn=y["source_machines_orders_bn"],
            network_orders_bn=y["network_paid_bn"],
            road_rail_bn=assets["roads"]["investment_bn"] + assets["rail"]["investment_bn"],
            grid_capital_bn=y["grid_capital_bn"],
            grid_online_gw=y["grid_online_mw"] / 1000,
            construction_bn=y["programmes_bn"],
            housing_gap_m=y["remaining_gap"] / 1e6,
            factory_space_m2=assets["factories"]["operational"],
            commissioned_output_bn=y["commissioned_output_bn"],
            export_goods_capital_bn=fsum(r["investment_bn"] for r in goods),
            export_services_capital_bn=fsum(
                r["investment_bn"] for r in trades[year] if r["product"] not in factories
            ),
            goods_sales_bn=fsum(r["sold_bn"] for r in goods),
            service_sales_bn=y["service_exports_bn"],
            blocked_by_space_bn=y["blocked_by_space_bn"],
            task_capital_bn=y["task_capital_bn"],
            gross_hours_bn=work / 1e9, support_hours_bn=y["task_support_h"] / 1e9,
            net_saved_hours_bn=net / 1e9, net_saved_pct=100 * net / work,
            required_hours_bn=y["required_work_h"] / 1e9,
            hours_per_resident=y["required_work_h"] / (1e6 * y["residents_m"]),
            paid_fte_m=a["paid_fte_m"], service_contracts_bn=y["contract_cost_bn"],
            care_visits_m_hours=contracts["care_visits"]["delivered"] / 1e6,
            tutoring_m_hours=contracts["learning_tutoring"]["delivered"] / 1e6,
            leisure_bn=y["domestic_leisure_bn"],
            research_bn=y["science_bn"], shared_technology_bn=y["technology_bn"],
            environment_bn=y["environment_bn"], culture_bn=y["culture_bn"],
            gdp_bn=a["annual_real_gdp_bn"], growth_pct=a["growth_pct"],
            monthly_iqd=a["monthly_iqd"], covered_pct=a["covered_pct"],
            claims_bn=a["earlier_claims_bn"], purchases_usd=a["purchases_per_person_usd"],
            opening_fx_bn=y["opening_fx_bn"], net_export_fx_bn=y["net_export_fx_bn"],
            domestic_imports_bn=a["non_export_imports_bn"],
            minimum_fx_bn=y["minimum_fx_bn"], closing_fx_bn=y["closing_fx_bn"],
            unfilled_imports_bn=y["denied_bn"], essential_import_gap_bn=y["essential_gap_bn"],
            draw_bn=y["bridge_draw_bn"], interest_bn=y["bridge_interest_bn"],
            principal_bn=y["bridge_principal_bn"], closing_debt_bn=y["bridge_debt_bn"],
            overdue_bn=y["bridge_interest_arrears_bn"] + y["bridge_principal_arrears_bn"],
            **{k + "_opened": assets[k]["ready"] for k in (
                "roads", "rail", "transit", "sanitation", "food", "digital", "homes", "repairs",
                "schools", "campuses", "beds", "clinics", "centres", "offices", "parks", "habitat"
            )},
        )


def comparison(rows):
    summary = []
    for name in dict.fromkeys(r["case"] for r in rows):
        years = [r for r in rows if r["case"] == name]
        launch = years[:5]
        summary.append([
            name, value(fsum(r["capital_bn"] for r in launch)),
            value(fsum(r["factory_opened_bn"] for r in launch)),
            value(fsum(r["draw_bn"] for r in years)),
            value(fsum(r["interest_bn"] for r in years)),
            value(min(r["minimum_fx_bn"] for r in years)),
            value(fsum(r["unfilled_imports_bn"] for r in years)),
            value(launch[-1]["purchases_usd"], 0), value(years[-1]["purchases_usd"], 0),
        ])
    return grid(["Schedule", "Capital to 2031", "Factories open by 2031", "Drawn", "Interest",
                 "Lowest FX", "Unfilled imports", "2031 per person $", "2050 per person $"], summary)


def spending(before, after):
    rows = []
    for purpose in [*dict.fromkeys(r["purpose"] for r in before), None]:
        def amounts(data):
            items = [r for r in data if r["year"] <= 2031 and
                     (purpose is None or r["purpose"] == purpose)]
            return [fsum(r[k] for r in items) for k in ("cost_usd_bn", "local_iqd_tn", "fx_usd_bn")]

        old, new = amounts(before), amounts(after)
        rows.append([purpose or "**All capital**", value(old[0]), value(new[0]),
                     value(new[0] - old[0]), value(new[1]), value(new[2])])
    return grid(["2027–31", "Current $bn", "Earlier $bn", "Change $bn", "Earlier IQD tn",
                 "Earlier FX $bn"], rows)


def launch_chart(rows):
    """Show the first five years at the same dates and on a zero baseline."""
    figure = Figure(
        767, "IRAQ    /    FIRST FIVE YEARS", "What reaches residents while factories are built?",
        "Annual investment and the share of living costs covered without wages or dividends. "
        "Compare current dates, earlier orders and earlier orders with priority for residents.",
    )
    cases = [("Current", BLUE), ("Front-loaded", TEAL), ("Household priority until opening", RUST)]
    for x, (label, color) in zip((80, 285, 528), cases, strict=True):
        figure.key(x, 117, label, color)
    years = list(range(2027, 2032))
    for title, k, top, maximum, step in (
        ("Capital paid · $bn at 2024 prices", "capital_bn", 184, 200, 50),
        ("Living costs covered without wages or dividends · %", "covered_pct", 500, 100, 25),
    ):
        figure.text(32, top - 25, title, 20, bold=700)
        x, y = figure.axes(years, top, 190, maximum, step, years, True)
        for j, (label, color) in enumerate(cases):
            selected = [r for r in rows if r["case"] == label and r["year"] in years]
            for i, row in enumerate(selected):
                amount = row[k]
                mid = x(i) + 42 * (j - 1)
                figure.rect(mid - 19, y(amount), 38, y(0) - y(amount), color, 2)
                digits = 1 if k == "covered_pct" and amount < 100 else 0
                figure.text(mid, y(amount) - 6, value(amount, digits), 15, color, 700, "middle")
    figure.text(32, 750, "Coverage measures current deliveries. Earlier unpaid claims remain outstanding.",
                17, MUTED)
    return figure.svg()


def launch_years(rows):
    return grid(
        ["Year", "Local IQD tn", "Capital FX", "Factories paid", "Opened", "Drawn", "Interest",
         "Principal", "Debt left", "Closing FX", "Annual purchases per person $"],
        [[r["year"], *(value(r[k]) for k in (
            "capital_iqd_tn", "capital_fx_bn", "factory_orders_bn", "factory_opened_bn", "draw_bn",
            "interest_bn", "principal_bn", "closing_debt_bn", "closing_fx_bn",
        )), value(r["purchases_usd"], 0)] for r in rows if r["case"] == "Front-loaded"],
    )


def publish_timing(reference, capital):
    rows, outputs, front = [], {}, {}
    transfer = investment_schedule()["launch_transfer"]
    for name, terms in scenarios():
        run = reference if name == "Current" else replay(**terms)
        rows.extend(outcomes(run, name))
        if name == "Front-loaded":
            annual, lines, lots = build(run, policy=terms["policy"], transfer=transfer)
            earlier = capital_register(annual, lines)
            front["earlier-capital"] = spending(capital, earlier)
            outputs["data/iraq-early-capital.csv"] = table(earlier)
            outputs["data/iraq-early-orders.csv"] = table(lots)
            outputs["data/iraq-early-invoices.csv"] = table(lines)
            outputs["data/iraq-early-fx-monthly.csv"] = table(run["programme_foreign_account"])
            outputs["data/iraq-early-domestic-monthly.csv"] = table(run["programme_domestic_account"])
    front["investment-timing"] = comparison(rows)
    outputs["data/iraq-timing.csv"] = table(rows)
    outputs["diagrams/iraq-investment-timing.svg"] = launch_chart(rows)
    return outputs, front, launch_years(rows)
