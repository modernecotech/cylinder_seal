"""Cost and compare Iraqi visitor itineraries and internationally marketed products."""

from math import fsum
from string import Template

from national_statements import annual_accounts, grid, value
from render_readme import BLUE, MUTED, TEAL, Figure, table
from iraq.life import default_terms, early_terms, investment_schedule, replay, service_terms
from iraq.life.visitors import CHANNELS, ROUTES, TRAVEL
from iraq.planning import HERE, RATE, build, by_year, export_register, same

FOCUS = "Routes and products"
GRADUAL = "Gradual routes"
GENERAL = "Wider export budget"
BASE = "Original schedule"
EARLY = "Earlier investment"
NORMAL = "Current investment"


def strategy(early, label):
    terms = service_terms(early=early)
    policy = terms["policy"]["service_push"]
    if label == "Original budget with priority":
        policy["export_pct"] = 0
    if label in (GENERAL, "Distribution only"):
        policy.update(visitor_share=0, product_share=0)
    if label == GENERAL:
        policy["channel_pct"] = 0
    if label == "Travel priority only":
        policy.update(visitor_share=0.02, product_share=0)
    if label == GRADUAL:
        policy.update(visitor_share=0.02, product_share=0.05)
    return terms


def cases():
    """Vary the investment offer separately from the distribution and travel proposals."""
    for early in (True, False):
        yield early, BASE, early_terms() if early else default_terms()
        if not early:
            control = default_terms()
            control["changes"]["outputPerMetre"] = investment_schedule()["outputPerMetre"]
            yield False, "Same factory space", control
        for label in ("Original budget with priority", GENERAL, "Distribution only",
                      "Travel priority only", GRADUAL, FOCUS):
            yield early, label, strategy(early, label)
    for label in ("Half the buyers", "Slower automation", "Lower oil price", "Travel disruption",
                  "Costly late hotels", "No distribution gain"):
        for group in (GENERAL, GRADUAL, FOCUS):
            terms = strategy(True, group)
            rule = terms["policy"]["service_push"]
            if label == "Half the buyers":
                terms["changes"]["orders"] = 50
            elif label == "Slower automation":
                terms["policy"]["task_profile"] = "extensive"
            elif label == "Lower oil price":
                terms["future"] = "oil-price"
            elif label == "Travel disruption":
                terms["future"] = "export-loss"
            elif label == "Costly late hotels":
                rule.update(cost_factor=1.5, build_years=5)
            elif label == "No distribution gain":
                rule["response"] = 0
            yield True, group + " · " + label, terms


def results(run, case, schedule):
    flows = by_year(run["trade"])
    for y, a in zip(run["national"][1:], annual_accounts(run), strict=True):
        year = y["year"]
        products = {r["product"]: r for r in flows[year]}
        travel = products[TRAVEL]

        def brands(key):
            return fsum(products[name][key] for name in CHANNELS)

        gross = travel["sold_bn"] + brands("sold_bn")
        retained = travel["net_bn"] + brands("net_bn")
        foreign = fsum(travel[k] + brands(k) for k in ("inputs_bn", "fees_bn"))
        same(gross - foreign, retained, "Net receipts of promoted offers")
        same(fsum(v["investment_bn"] for v in products.values()), y["export_capital_bn"], "Export capital")
        yield dict(
            schedule=schedule, case=case, year=year,
            factory_launch_bn=y["industrial_order_bn"], export_capital_bn=y["export_capital_bn"],
            travel_capital_bn=travel["investment_bn"], product_capital_bn=brands("investment_bn"),
            open_rooms=y.get("travel_rooms", 0), trips_m=y.get("travel_trips_m", 0),
            travel_sales_bn=travel["sold_bn"], travel_net_bn=travel["net_bn"],
            product_sales_bn=brands("sold_bn"), product_net_bn=brands("net_bn"),
            selected_net_bn=retained, selected_cost_fx_bn=foreign,
            non_crude_exports_bn=y["exports_bn"], other_exports_bn=y["exports_bn"] - gross,
            net_export_fx_bn=y["net_export_fx_bn"], gdp_bn=y["annual_real_gdp_bn"],
            purchases_usd=a["purchases_per_person_usd"], current_coverage_pct=a["covered_pct"],
            monthly_iqd=a["monthly_iqd"], prior_claims_bn=a["earlier_claims_bn"],
            paid_fte_m=a["paid_fte_m"], hours_required_bn=y["required_work_h"] / 1e9,
            housing_gap_m=y["remaining_gap"] / 1e6, home_capital_bn=y["home_bn"],
            draw_bn=y["bridge_draw_bn"], interest_bn=y["bridge_interest_bn"],
            principal_bn=y["bridge_principal_bn"], closing_debt_bn=y["bridge_debt_bn"],
            minimum_fx_bn=y["minimum_fx_bn"], closing_fx_bn=y["closing_fx_bn"],
            unfilled_imports_bn=y["denied_bn"],
        )


def detail(run, terms, name):
    _, lines, _ = build(run, policy=terms["policy"], transfer=investment_schedule()["launch_transfer"])
    invoices = {(r["year"], r["product"]): r for r in export_register(run, lines)}
    flows = by_year(run["trade"])
    routes, offers = [], []
    for year, details in by_year(run["programme_visitor_routes"]).items():
        markets = {r["product"]: r for r in flows[year]}
        paid = invoices.get((year, TRAVEL), {})
        for route, row in zip(ROUTES, details, strict=True):
            share = row["capital_bn"] / markets[TRAVEL]["investment_bn"] if row["capital_bn"] else 0
            local = share * paid.get("investment_iqd_bn", 0)
            fx = share * paid.get("investment_fx_usd_m", 0)
            same(local / RATE + fx / 1000, row["capital_bn"], "Route payments")
            routes.append(dict(
                case=name, **row, area=route.area, facilities=route.work, stay_nights=route.nights,
                daily_usd=route.daily_usd, site_limit=route.limit, local_iqd_bn=local,
                fx_usd_m=fx, prospective_sales_share_pct=100 * route.weight,
            ))
        for product in (TRAVEL, *CHANNELS):
            group, offer, buyer = CHANNELS.get(product, ("Travel", "Nine visitor itineraries",
                                                     "Confirm occupied room nights and repeat visits."))
            r = markets[product]
            cost = invoices.get((year, product), {})
            offers.append(dict(
                case=name, year=year, product=product, group=group, offer=offer, buyer=buyer,
                requested_bn=r["requested_bn"], capital_bn=r["investment_bn"],
                local_iqd_bn=cost.get("investment_iqd_bn", 0), fx_usd_m=cost.get("investment_fx_usd_m", 0),
                open_capacity_bn=r["capacity_bn"], repeat_bn=r["repeat_bn"],
                new_bn=r["new_bn"], sales_bn=r["sold_bn"], inputs_bn=r["inputs_bn"],
                distribution_bn=r["fees_bn"], retained_bn=r["net_bn"],
                upkeep_bn=r["upkeep_provision_bn"], payroll_bn=r["payroll_provision_bn"],
                levy_bn=r["levy_provision_bn"], owner_accrual_bn=r["owner_accrual_bn"],
            ))
    return routes, offers


def summary(rows, stress):
    lines = []
    cases = dict.fromkeys((r["schedule"], r["case"]) for r in rows)
    for schedule, name in cases:
        if (" · " in name) != stress:
            continue
        years = [r for r in rows if (r["schedule"], r["case"]) == (schedule, name)]
        final = years[-1]
        cells = [name] if stress else [schedule, name]
        lines.append(cells + [
            value(fsum(r["export_capital_bn"] for r in years[:9])),
            value(final["trips_m"]), value(final["product_sales_bn"]),
            value(final["selected_net_bn"]), value(final["non_crude_exports_bn"]),
            value(final["gdp_bn"], 0), value(final["purchases_usd"], 0),
        ])
    labels = ["Strategy and stress"] if stress else ["Calendar", "Strategy"]
    return grid(labels + ["Export capital to 2035", "Trips m", "Product sales", "Selected net FX",
                          "All non-crude exports", "GDP", "Purchases per person $"], lines)


def guide(rows, routes, offers):
    route_years = by_year(r for r in routes if r["case"] == GRADUAL)
    offer_years = by_year(r for r in offers if r["case"] == GRADUAL)
    years = [r for r in rows if r["schedule"] == EARLY and r["case"] == GRADUAL]
    itinerary = grid(
        ["Segment and area", "Programme", "Nights", "Daily $", "Site limit per year",
         "2050 rooms", "2050 trips", "2050 collected $m"],
        [[r["route"] + " · " + r["area"], r["facilities"], r["stay_nights"], r["daily_usd"],
          value(r["site_limit"], 0), value(r["open_rooms"], 0), value(r["trips"], 0),
          value(1000 * r["sales_bn"])] for r in route_years[2050]],
    )
    products = grid(
        ["Export market", "Iraqi offer", "Customer test", "2050 sales", "Repeat", "FX costs", "Net FX"],
        [[r["product"], r["offer"], r["buyer"], value(r["sales_bn"]), value(r["repeat_bn"]),
          value(r["inputs_bn"] + r["distribution_bn"]), value(r["retained_bn"])]
         for r in offer_years[2050] if r["product"] != TRAVEL],
    )
    annual = []
    for row in years:
        year = row["year"]
        entries = offer_years[year]
        facilities = route_years[year]
        annual.append([year, value(fsum(r["local_iqd_bn"] for r in entries) / 1000),
                       value(fsum(r["fx_usd_m"] for r in entries) / 1000),
                       value(fsum(r["room_starts"] for r in facilities), 0),
                       value(row["open_rooms"], 0), value(row["trips_m"]),
                       value(fsum(r["guest_nights"] for r in facilities) / 1e6),
                       value(row["travel_sales_bn"]), value(row["product_sales_bn"]),
                       value(row["selected_net_bn"])])
    budget = grid(["Year", "IQD tn", "Capital FX", "Rooms started", "Rooms open", "Trips m",
                   "Nights m", "Travel sales", "Product sales", "Net FX"], annual)
    periods = []
    for name in (GRADUAL, FOCUS):
        for start, end in ((2027, 2029), (2030, 2035), (2036, 2040), (2041, 2050)):
            works = [r for r in routes if r["case"] == name and start <= r["year"] <= end]
            markets = [r for r in offers if r["case"] == name and start <= r["year"] <= end]
            travel = [r for r in markets if r["product"] == TRAVEL]
            same(fsum(r["capital_bn"] for r in works), fsum(r["capital_bn"] for r in travel),
                 "Period travel costs")
            periods.append([
                name, f"{start}–{end}", value(fsum(r["local_iqd_bn"] for r in works) / 1000),
                value(fsum(r["fx_usd_m"] for r in works) / 1000),
                value(fsum(r["rooms_bn"] for r in works)),
                value(fsum(r["capital_bn"] - r["rooms_bn"] for r in works)),
                value(fsum(r["room_starts"] for r in works), 0),
                value(fsum(r["trips"] for r in works) / 1e6),
                value(fsum(r["retained_bn"] for r in travel)),
                value(fsum(r["capital_bn"] for r in markets if r["product"] != TRAVEL)),
            ])
    programme = grid(["Strategy", "Years", "Travel IQD tn", "Travel capital FX", "Rooms",
                      "Other facilities", "Rooms started", "Trips m", "Travel net FX",
                      "Other product capital"], periods)
    totals = []
    for name in dict.fromkeys(r["case"] for r in rows if r["schedule"] == EARLY and " · " not in r["case"]):
        history = [r for r in rows if r["case"] == name and r["schedule"] == EARLY]
        totals.append([name] + [value(fsum(r[k] for r in history)) for k in (
            "travel_capital_bn", "trips_m", "travel_net_bn", "net_export_fx_bn", "draw_bn",
            "interest_bn", "principal_bn",
        )] + [value(history[-1]["closing_debt_bn"]), value(history[-1]["paid_fte_m"])])
    cumulative = grid(["Strategy", "Travel capital", "Trips m", "Travel net FX", "All net export FX",
                       "Loan draws", "Interest", "Principal", "Closing debt", "Paid FTE m"], totals)
    return Template((HERE / "visitors.md.in").read_text()).substitute(
        cumulative=cumulative,
        programme=programme,
        itinerary=itinerary, products=products, budget=budget, stress=summary(rows, True)
    )


def chart(rows):
    fig = Figure(555, "IRAQ    /    EARLIER INVESTMENT    /    2050",
                 "How much does a larger visitor programme deliver?",
                 "Trips on the new routes and annual household purchases per person under seven policies.")
    fig.text(32, 110, "Export strategy", 17, MUTED, 700)
    fig.text(300, 110, "New trips · millions", 17, TEAL, 700)
    fig.text(612, 110, "Purchases per person · 2024 USD", 17, BLUE, 700)
    selected = [r for r in rows if r["schedule"] == EARLY and r["year"] == 2050
                and " · " not in r["case"]]
    for i, row in enumerate(selected):
        y = 150 + 51 * i
        if row["case"] == GRADUAL:
            fig.rect(20, y - 29, 920, 46, "#dceee9", 6)
        fig.text(32, y, row["case"], 17, bold=700 if row["case"] == GRADUAL else 400)
        for start, length, color, key, precision in (
            (300, 210, TEAL, "trips_m", 2), (612, 216, BLUE, "purchases_usd", 0)
        ):
            amount = row[key]
            fig.rect(start, y - 15, length, 16, "#e1e8e8", 3)
            fig.rect(start, y - 15, length * amount / max(r[key] for r in selected), 16, color, 3)
            fig.text(start + length + 80, y, f"{amount:,.{precision}f}", 18, color, 700, "end")
    fig.text(32, 507, "Trips count only the new itineraries. The last five strategies share the same export funding rule.", 16, MUTED)
    fig.text(32, 533, "Actual investment varies with demand, operating costs and competing projects.", 16, MUTED)
    return fig.svg()


def publication(current):
    rows, routes, offers = [], [], []
    for early, name, terms in cases():
        run = current if not early and name == BASE else replay(**terms)
        rows.extend(results(run, name, EARLY if early else NORMAL))
        if early and name in (GRADUAL, FOCUS):
            segments, products = detail(run, terms, name)
            routes.extend(segments)
            offers.extend(products)
    outputs = {
        "data/iraq-visitor-routes.csv": table(routes),
        "data/iraq-product-markets.csv": table(offers),
        "data/iraq-service-comparison.csv": table(rows),
        "diagrams/iraq-visitor-economy.svg": chart(rows),
        "iraq-visitor-economy.md": guide(rows, routes, offers),
    }
    return outputs, summary(rows, False)
