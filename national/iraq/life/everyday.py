"""Choose how to deliver a service. Count the outcome only after national settlement."""

from math import fsum
from inputs.transition import require
from .catalogue import check

# An invitation to quote against an existing unit of service, not extra production.
# A provider must still deliver the same unit with the original staff and inputs.
SHARING = {
    "cooling_roof": "Travelling roof treatment crew",
    "mobility_dispatch": "Shared neighbourhood dispatch desk",
    "food_kitchen": "School kitchens after class",
    "learning_tutoring": "Evening classrooms in existing buildings",
    "circular_swap": "Garment exchange at market halls",
    "cooling_room": "Library as a heat refuge",
    "digital_access": "Evening access to school computers",
    "culture_cinema": "Mobile projection circuit",
    "circular_furniture": "Shared carpentry and repair benches",
    "heritage_tours": "Shared interpretation equipment",
    "digital_creative": "Community recording studio after hours",
}


def sharing_offers(turns):
    """Sensitivity, not quotations. One more upkeep bill per shared setup for coordination."""
    from .services import contracts

    return [
        dict(activity=r["id"], method=SHARING[r["id"]], first=2027, last=2050,
             turns=turns, coordination_usd=r["maintenance_usd"], accepted=True)
        for r, _ in contracts()[1] if r["id"] in SHARING
    ]


def validate_offers(offers, lines):
    require(isinstance(offers, list), "service offers")
    names = {r["id"] for r, _ in lines}
    seen = set()
    for bid in offers:
        require(isinstance(bid, dict) and set(bid) == {
            "activity", "method", "first", "last", "turns", "coordination_usd", "accepted"
        }, "service offer fields")
        name = bid["method"]
        require(isinstance(name, str) and name.strip() and name not in seen
                and name != "Standard" and isinstance(bid["activity"], str)
                and bid["activity"] in names, "unknown or duplicate service offer")
        seen.add(name)
        check(bid["first"], "service opening year", 2027, 2050, integer=True)
        check(bid["last"], "service closing year", bid["first"], 2050, integer=True)
        check(bid["turns"], "contracted uses of each setup", 1)
        check(bid["coordination_usd"], "coordination per setup")
        require(type(bid["accepted"]) is bool, "service acceptance")


def select(lines, offers, year, import_price):
    """Annual lease tenders. Keep the incumbent on ties. No credit for unused equipment."""
    active = {}
    for b in offers:
        if b["accepted"] and b["first"] <= year <= b["last"]:
            active.setdefault(b["activity"], []).append(b)
    chosen, awards = [], {}
    for spec, weight in lines:
        key = spec["id"]
        lease = spec["capital_usd"] * import_price / spec["life_y"]
        # Normal upkeep is still payable on every unit. An additional local
        # coordination charge and the rental are split between confirmed uses.
        price, method, offer = lease, "Standard", spec
        for bid in sorted(active.get(key, []), key=lambda r: r["method"]):
            turns = bid["turns"]
            fee = bid["coordination_usd"] / turns
            if lease / turns + fee < price - 1e-12:
                method, price = bid["method"], lease / turns + fee
                offer = spec | dict(capital_usd=spec["capital_usd"] / turns,
                                    maintenance_usd=spec["maintenance_usd"] + fee)
        chosen.append((offer, weight))
        awards[key] = dict(method=method, standard_lease_usd=lease,
                           lease_and_coordination_usd=price)
    return chosen, awards

# A household can have access without having to buy, own or use the service.
# Each column is a national indicator. None supplies a count of unique residents.
NEEDS = (
    ("Housing", "Adequate homes per 100 households, December", "homes_pct"),
    ("Transport", "Residents who can reach essentials within 30 minutes, %", None),
    ("Food", "Protected food deliveries, 2024 USD per resident", "basic_food_usd"),
    ("Medicine", "Residents able to fill needed prescriptions, %", None),
    ("Education", "Learners with access to suitable education, %", None),
    ("Clothing", "Protected clothing and footwear, 2024 USD per resident", "basic_clothes_usd"),
    ("Energy", "Months with essential electricity supplied", "power_months"),
    ("Electronics", "Residents with a working device and connectivity, %", None),
    ("Entertainment", "Residents able to choose affordable recreation, %", None),
    ("Furniture", "Households equipped with usable essential furnishings, %", None),
)


def access_bounds(population, counts, joint=None):
    """Intersection bounds for counts of distinct residents in the same country and period."""
    n = check(population, "residents", 1, integer=True)
    require(counts.keys() == {k for k, _, _ in NEEDS}, "one entry for every access category")
    known = [check(x, "residents with access", 0, n, integer=True)
             for x in counts.values() if x is not None]
    lo = max(0, n - sum(n - x for x in known)) if len(known) == len(NEEDS) else 0
    hi = min(known, default=n)
    if joint is not None:
        lo = hi = check(joint, "residents with all ten", lo, hi, integer=True)
    return 100 * lo / n, 100 * hi / n


def floor_month(p):
    """A narrow continuity check. Access to all ten outcomes needs independent evidence."""
    from .security import EPS

    return p["minimum_without_pay"] and p["housing_gap"] <= EPS and p["water_met"] and p["power_met"]


def national_account(y, period, months, uses, services, routes, products):
    from .catalogue import DESIGN, PRODUCTS
    from .freedom import reconcile
    from .services import contracts
    from .visitors import TRAVEL, ROUTES

    def index(rows, field, expected):
        keyed = {r[field]: r for r in rows}
        require(len(rows) == len(keyed) and keyed.keys() == set(expected)
                and all(r["year"] == y["year"] for r in rows), "invalid national " + field)
        return keyed

    menu = index(services, "activity", (c["id"] for c, _ in contracts()[1]))
    visits = index(routes, "route", (r.name for r in ROUTES))
    for route in ROUTES:
        row = visits[route.name]
        require(0 <= row["trips"] <= min(row["requested_trips"], row["available_trips"]) + 1e-6,
                "unavailable visitor trip")
        reconcile("guest nights", row["guest_nights"], row["trips"] * route.nights)
        require(0 <= row["sales_bn"] <= row["trips"] * route.price / 1e9 + 1e-8,
                "unearned visitor receipt")
    reconcile("visitor rooms", fsum(r["open_rooms"] for r in routes), y["travel_rooms"])
    home = index(uses, "category", DESIGN["householdTypes"])
    extended = {r["product"]: r["additional_factory"] for r in products if "additional_factory" in r}
    require(not extended.keys() & {p["name"] for p in PRODUCTS}, "repeated supply line")
    lines = index(products, "product", [*(p["name"] for p in PRODUCTS), *extended])
    travel = lines[TRAVEL]
    exports = [lines[p["name"]] for p in PRODUCTS if not p.get("factory")]
    exports.extend(lines[k] for k, factory in extended.items() if not factory)
    calendar = [(y["year"], i) for i in range(1, 13)]
    for group in (months, period):
        require([(r["year"], r["month"]) for r in group] == calendar, "incomplete national year")
    reconcile("household use", fsum(r["use_bn"] for r in uses), y["household_bn"])
    reconcile("service exports", fsum(x["receipts_bn"] for x in exports) + y.get("city_exports_bn", 0),
              y["service_exports_bn"])
    for key, column in (("sales_bn", "receipts_bn"), ("capital_bn", "investment_bn"),
                        ("repeat_bn", "repeat_bn")):
        reconcile("visitor " + key, fsum(r[key] for r in routes), travel[column])
    cost = fsum(s["cost_m"] for s in services)
    imports = fsum(s["imports_m"] for s in services)
    reconcile("public contracts", cost, y["contract_cost_bn"] * 1000)
    reconcile("public contract imports", imports, y["contract_fx_bn"] * 1000)
    require(0 <= imports <= cost, "unfunded service imports")
    for r in services:
        if "method" in r:
            require(r["lease_and_coordination_usd"] <= r["standard_lease_usd"], "overpriced method")

    def basic(name):
        return home[name]["basic_delivery_bn"] * 1000 / y["residents_m"]

    return dict(
        foundation_months=sum(floor_month(p) for p in period),
        homes_pct=100 * (1 - y["housing_gap_share"]),
        connection_reservations_m=menu["mobility_dispatch"]["delivered"] / 1e6,
        basic_food_usd=basic("Food and eating at home"),
        medicine_access_pct=None,
        tutoring_mh=menu["learning_tutoring"]["delivered"] / 1e6,
        basic_clothes_usd=basic("Clothing and footwear"),
        power_months=sum(p["power_met"] for p in period),
        device_weeks_m=menu["digital_devices"]["delivered"] / 1e6,
        screenings_m=menu["culture_cinema"]["delivered"] / 1e6,
        chairs_m=menu["circular_furniture"]["delivered"] / 1e6,
        access_all_ten_pct=None, life_evaluation=None,
        local_services_iqd_bn=(cost - imports) * period[-1]["rate"] / 1000,
        services_fx_m=imports,
        new_methods=sum(r.get("method", "Standard") != "Standard" for r in services),
        service_exports_bn=y["service_exports_bn"],
        net_services_bn=fsum(x["net_fx_bn"] for x in exports),
        service_investment_bn=fsum(x["investment_bn"] for x in exports),
        service_repeat_bn=fsum(x["repeat_bn"] for x in exports),
        visitor_receipts_bn=travel["receipts_bn"],
        visitor_net_bn=travel["net_fx_bn"],
        visitor_capital_bn=travel["investment_bn"],
        visitor_trips_m=fsum(x["trips"] for x in routes) / 1e6,
        visitor_nights_m=fsum(x["guest_nights"] for x in routes) / 1e6,
        visitor_rooms=fsum(x["open_rooms"] for x in routes),
        resident_activities_bn=y["domestic_leisure_bn"],
        civic_h_per_adult=y["civic_provided_h"],
        housing_gap_january=period[0]["housing_gap"],
        january_order_met=int(period[0]["minimum_without_pay"]),
    )


def tradeoffs(results):
    """Retain every distinct trade-off and ties. No weights or GDP objective."""
    figures = {}
    for summary, years, _ in results:
        if not summary.get("finance_and_order_pass") or summary.get("population_path", "wpp2024") != "wpp2024":
            continue
        require([y["year"] for y in years] == list(range(2027, 2051)), "incomplete social comparison")
        # A fall in hours cannot establish greater agency. Compare continuity
        # of supply instead, keeping the same population in each comparison.
        figures[summary["case"]] = (
            sum(y["foundation_months"] for y in years),
            -sum(y["provision_gaps"] for y in years),
            round(fsum(y["tutoring_mh"] for y in years), 2),
            round(fsum(y["paid_dividend_bn"] for y in years), 2),
        )

    def better(other, current):
        return other != current and all(a >= b for a, b in zip(other, current, strict=True))

    return len(figures), {
        case: (months, 288 + gaps, tutoring, dividend)
        for case, point in figures.items()
        for months, gaps, tutoring, dividend in [point]
        if not any(better(other, point) for other in figures.values())
    }
