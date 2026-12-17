"""Tourism and Iraqi products compete for paid export plant, in constant 2024 USD."""

from collections import Counter
from math import fsum, inf
from typing import NamedTuple

from inputs.transition import require
from .catalogue import PRODUCTS, check, read

TRAVEL = "Tourism & hospitality"
DATA = read("visitor_economy")
CHANNELS = {name: (group, offer, buyer) for name, group, offer, buyer in DATA["products"]}


class Route(NamedTuple):
    name: str
    area: str
    work: str
    weight_pct: float
    nights: float
    daily_usd: float
    room_usd: float
    peak_share: float
    limit: float

    @property
    def price(self):
        return self.nights * self.daily_usd

    @property
    def weight(self):
        return self.weight_pct / 100


ROUTES = tuple(Route(*values) for values in DATA["routes"])


def validate(rule):
    if rule is None:
        return
    optional = {"expand_routes", "match_bids"}
    require(isinstance(rule, dict) and rule.keys() - optional == DATA["policy"].keys(), "visitor policy")
    for key in optional:
        require(type(rule.get(key, False)) is bool, "visitor strategy " + key)
    for key in ("visitor_share", "product_share", "occupancy", "demand_factor", "response"):
        check(rule[key], key, 0, 1)
    require(rule["visitor_share"] + rule["product_share"] <= 1, "overlapping export offers")
    check(rule["export_pct"], "export offer", 0, 100)
    check(rule["channel_pct"], "international distribution", 0, 200)
    check(rule["build_years"], "travel construction lag", 1, 24, integer=True)
    check(rule["people_per_room"], "guests per room", 1)
    check(rule["cost_factor"], "visitor construction costs")
    require(rule["cost_factor"] > 0 and rule["occupancy"] > 0, "invalid visitor supply")
    require(len(CHANNELS) == len(DATA["products"]) and
            CHANNELS.keys() <= {p["name"] for p in PRODUCTS} - {TRAVEL}, "invalid export markets")
    require(len(set(r.name for r in ROUTES)) == len(ROUTES)
            and fsum(r.weight_pct for r in ROUTES) == 100, "visitor mix")
    for r in ROUTES:
        require(min(r.weight, r.nights, r.daily_usd, r.room_usd, r.limit) > 0
                and 0 <= r.peak_share <= 1, "invalid travel route")


class Visitors:
    """Quote a mixed itinerary portfolio and book only its commissioned capacity."""

    def __init__(self, rule, policy, max_trips_m):
        self.rule = rule
        self.peak = policy["peak_capacity_share"]
        self.reserved = policy["resident_reservation"]
        self.nights_per_room = 365 * rule["occupancy"] * rule["people_per_room"]
        # Mix is by prospective receipts. Each dollar goes to exactly one purpose of travel.
        self.limits = {}
        self.costs = {}
        trips_per_dollar = fsum(r.weight / r.price for r in ROUTES)
        for r in ROUTES:
            fraction = r.weight / r.price / trips_per_dollar
            self.limits[r.name] = min(r.limit, max_trips_m * 1e6 * fraction)
        self.max_bn = fsum(self.limits[r.name] * r.price for r in ROUTES) / 1e9
        # In an expansion test, further facilities can serve the same route.
        # Actual slots still come from paid, commissioned rooms and site works.
        # A zero travel market stays closed.
        expanding = rule.get("expand_routes", False) and max_trips_m > 0
        if expanding:
            self.limits = {r.name: inf for r in ROUTES}
            self.max_bn = inf
        # Size facilities by feasible annual trips. A popular route with limited
        # access cannot absorb new rooms in proportion to unconstrained demand.
        self.slots = {}
        for r in ROUTES:
            self.slots[r.name] = (self.limits[r.name] / self.max_bn if self.max_bn and not expanding
                                  else 1e9 * r.weight / r.price)
            costs = DATA["per_annual_trip_usd"] | dict(
                rooms=r.room_usd * r.nights / self.nights_per_room
            )
            # Capital needed for one dollar of annual bookings at normal utilisation.
            self.costs[r.name] = {
                k: v * rule["cost_factor"] * self.slots[r.name] / 1e9 for k, v in costs.items()
            }
        self.capital = fsum(v for costs in self.costs.values() for v in costs.values())
        self.previous = Counter()
        self.records = []

    def book(self, offer, capacity, demand_factor):
        """Reserve peak slots for residents. No carry from a quiet season into peak dates."""
        self.current = []
        repeats = fsum(self.previous.values())
        new = offer["demand_bn"] - offer["repeat_bn"]
        for r in ROUTES:
            previous = self.previous[r.name]
            repeat = offer["repeat_bn"] * previous / repeats if repeats else 0
            requests = (new * r.weight + repeat) * 1e9 / r.price * demand_factor
            slots = capacity * self.slots[r.name]
            peak = min(requests * r.peak_share, slots * self.peak * (1 - self.reserved))
            quiet = min(requests * (1 - r.peak_share), slots * (1 - self.peak))
            booked = min(peak + quiet, self.limits[r.name])
            self.current.append(dict(
                route=r.name, requested_trips=requests, available_trips=slots,
                open_rooms=slots * r.nights / self.nights_per_room,
                peak_bookings=min(peak, booked), other_bookings=max(0, booked - peak),
                booked_bn=booked * r.price / 1e9,
                repeat_bn=min(repeat * demand_factor, booked * r.price / 1e9),
            ))
        return (fsum(row["booked_bn"] for row in self.current),
                fsum(row["repeat_bn"] for row in self.current))

    def settle(self, flow):
        """Apply the national operating and collection losses to actual bookings once."""
        total = fsum(row["booked_bn"] for row in self.current)
        delivered = flow["delivered_bn"] / total if total else 0
        collected = flow["sold_bn"] / total if total else 0
        require(0 <= collected <= delivered + 1e-8 and delivered <= 1 + 1e-8, "visitor sales")
        for r, row in zip(ROUTES, self.current, strict=True):
            paid = row["booked_bn"] * collected
            trips = row["booked_bn"] * delivered * 1e9 / r.price
            self.previous[r.name] = paid
            row.update(
                trips=trips, guest_nights=trips * r.nights, sales_bn=paid,
                repeat_bn=row["repeat_bn"] * collected,
            )
        flow.update(
            visitor_trips_m=fsum(row["trips"] for row in self.current) / 1e6,
            repeat_bn=fsum(row["repeat_bn"] for row in self.current),
        )
        flow["new_bn"] = flow["sold_bn"] - flow["repeat_bn"]

    def record(self, year, flow):
        """Capital components and trip receipts are subsets of the same export account."""
        units = flow["investment_bn"] / self.capital
        for r, row in zip(ROUTES, self.current, strict=True):
            costs = {k + "_bn": units * cost for k, cost in self.costs[r.name].items()}
            self.records.append(dict(
                year=year, **row, **costs, capital_bn=fsum(costs.values()),
                room_starts=units * self.slots[r.name] * r.nights / self.nights_per_room,
                due_year=year + self.rule["build_years"],
            ))


def allocate(rule, asks, paid, left):
    """Use separate offers for travel and products. Release unused money to general ranking."""
    travel = min(max(0, asks[TRAVEL] - paid[TRAVEL]), left * rule["visitor_share"])
    paid[TRAVEL] += travel
    available = {k: max(0, asks[k] - paid[k]) for k in CHANNELS}
    requested = fsum(available.values())
    products = min(requested, left * rule["product_share"])
    if requested:
        for k, cost in available.items():
            paid[k] += products * cost / requested
    return max(0, left - travel - products)
