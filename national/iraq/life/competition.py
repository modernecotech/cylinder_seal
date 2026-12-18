"""Compare delivered export offers and commission domestic tooling against actual orders.

All quotes are illustrative relative to an equal-quality delivered rival. Domestic
tools cost USD 1.50 per dollar of annual output at parity. Every premium buys less
capacity per dollar of the existing tooling budget, never an export subsidy.
"""
from collections import Counter
from math import fsum
from typing import NamedTuple

from inputs.transition import require
from .catalogue import ATLAS, PRODUCTS, check, read

DATA = read("competition")
PROFILES = {k: p for p in DATA["profiles"] for k in p["products"]}
RESOURCES = {row["resource"] for row in ATLAS}


class Line(NamedTuple):
    name: str
    order: str
    pct: float
    parent: str
    resource: str | None
    area: str
    price: float
    water: float  # incremental cubic metres per dollar of accepted production


LINES = tuple(Line(*r) for r in DATA["domestic"])
SHARES = {k: fsum(r.pct for r in LINES if r.order == k) / 100 for k in ("household", "machines")}


def validate(rule):
    if rule is None:
        return
    require(isinstance(rule, dict) and rule.keys() == DATA["policy"].keys(), "competition policy")
    check(rule["allowance_pct"], "domestic allowance", 0, 100)
    check(rule["irrigation_share"], "farm water share", 0, 1)
    check(rule["factory_first_share"], "factory first offer", 0, 1)
    for field in ("power_cost", "freight_cost", "rival_price"):
        require(check(rule[field], field) > 0, field)
    require(type(rule["screen_exports"]) is bool, "export screening")
    names = {p["name"] for p in PRODUCTS if p["eligibility"] != "excluded"}
    require(names == PROFILES.keys() and sum(len(p["products"]) for p in DATA["profiles"]) == len(names),
            "each civilian export needs one competitive comparison")
    for profile in DATA["profiles"]:
        require(profile["resource"] in RESOURCES | {None} and len(profile["terms"]) == 8,
                "unknown local input or missing cost terms")
        for i, v in enumerate(profile["terms"]):
            check(v, "price exposure", 0, 2 if i == 1 else 1)
    require(len({r.name for r in LINES}) == len(LINES) and max(SHARES.values()) <= 1,
            "overlapping domestic lines")
    for r in LINES:
        require(r.order in SHARES and r.resource in RESOURCES | {None} and r.parent in names
                and r.price > 0 and r.pct > 0 and r.water >= 0, "invalid supplier line")


def quote(profile, site, rule, *, home=False):
    """Separate controllable process cost from external components and delivery."""
    fixed, external, freight, energy, water, local, corridor, digital = profile["terms"]
    # Domestic price inputs already include the local trip and imported equipment.
    # The export benchmark includes the additional international delivery burden.
    route = max(0, freight * rule["freight_cost"] - corridor * site["route"])
    if home:
        route = freight * (rule["freight_cost"] - 1) / 2 - corridor * site["route"] / 2
    power = energy * (rule["power_cost"] * (1 + 2 * site["outage"] - 0.25 * site["solar"]) - 1)
    water_cost = water * site["scarcity"]
    savings = local * site["sourced"] + digital * site["digital"]
    if profile["name"] == "Food and growing systems":
        savings += 0.06 * site["cold"]
    return dict(fixed=0 if home else fixed, external=external, freight=route,
                power=power, water=water_cost, saving=savings, rival=rule["rival_price"])


def delivered(base, terms):
    if terms is None:
        return base
    own = base * (1 - terms["fixed"]) + terms["fixed"] * terms["external"]
    return max(0, own + terms["freight"] + terms["power"] + terms["water"] - terms["saving"]) / terms["rival"]


class Competition:
    def __init__(self, rule):
        self.rule = rule
        self.stock = Counter()
        self.records = []
        self.sourced = Counter()
        self.shares = {r: r.pct / 100 for r in LINES}
        self.linked = False
        self.shops = None
        self.desk = None

    def allocate(self, mix):
        """Route each order's screened inputs to distinct eligible suppliers.

        Rows index the ten household uses. Coefficients are illustrative
        purchase weights within the named input and machinery envelopes.
        """
        require(len(mix) == len(DATA["recipes"]) and abs(fsum(mix) - 1) < 1e-8, "invalid order mix")
        self.linked = True
        lines = {r.name: r for r in LINES}
        self.shares = Counter()
        for weight, recipe in zip(mix, DATA["recipes"], strict=True):
            for channel, fraction in SHARES.items():
                lots = [(lines[name], value) for name, value in recipe.items() if lines[name].order == channel]
                size = fsum(value for _, value in lots)
                require(size > 0 and all(v > 0 for _, v in lots), "missing input bill")
                for line, value in lots:
                    self.shares[line] += weight * fraction * value / size

    def open(self, t, trade, places, physics):
        """Use only operating networks and current physical service, never queued bids."""
        def ready(k):
            return min(1, (places.active[k] + places.queue[k, t]) / places.targets[k])

        load = fsum(m["load_gwh"] for m in physics)
        self.site = dict(
            route=(ready("roads") + ready("rail")) / 2, cold=ready("food"), digital=ready("digital"),
            outage=1 - fsum(m["served_gwh"] for m in physics) / load,
            solar=min(1, fsum(max(0, m["solar_gwh"] - m["curtailed_gwh"]) for m in physics) / load),
            scarcity=max(0, min(1, (fsum(m["water_stress"] for m in physics) / 12 - 0.75) * 4)),
        )
        trade.screen = self.rule["screen_exports"]
        for name, profile in PROFILES.items():
            site = self.site | {"sourced": self.sourced[name]}
            trade.products[name] = trade.products[name] | dict(quote=quote(profile, site, self.rule))
        self.opening = self.stock.copy()
        self.orders = Counter()
        self.filled = Counter()
        self.water = self.used = 0
        self.prices = {
            r: delivered(r.price, quote(PROFILES[r.parent], self.site | {"sourced": self.sourced[r]},
                                        self.rule, home=True))
            for r in LINES
        }

    def fill(self, orders, allowance, water):
        """Carve mutually exclusive lots from the original monthly invoices, in USD m."""
        budget = water * self.rule["irrigation_share"]
        self.water += budget
        available = budget
        result = Counter()
        for line in sorted(LINES, key=lambda r: (self.prices[r], r.name)):
            requested = orders[line.order] * self.shares[line] if self.linked else orders[line.order] * line.pct / 100
            self.orders[line] += requested / 1000
            direct, assisted = self.desk.eligible(line, requested) if self.desk else (requested, 0)
            qty = min(direct + assisted, self.stock[line] * 1000 / 12, max(0, allowance))
            if self.shops and line.order == "machines":
                qty = self.shops.fill(line, qty)
            if line.water:
                qty = min(qty, max(0, available) / line.water)
                available -= qty * line.water
            if self.desk:
                self.desk.used[line] += min(assisted, max(0, qty-direct))/1000
            result[line.order] += qty
            self.filled[line] += qty / 1000
            allowance -= qty
        self.used += budget - available
        return result, budget - available

    def invest(self, y, limit, wear, local_share, flows):
        """Allocate capital to the most import value displaced per dollar of tools.

        Reserve the full-year irrigation claim of the surviving stock first.
        Each row gets at most the observed order minus continuing capacity.
        """
        year = y["year"]
        # A catalogue listing earns nothing. Use only last year's supplier performance
        # on the same export input or domestic lot. Never transfer a domestic premium.
        for name, v in flows.items():
            original = v["inputs_bn"] + v["iraqi_inputs_bn"] * local_share
            local_orders = local_filled = 0
            if self.linked:
                local_orders = fsum(self.orders[r] for r in LINES if r.parent == name)
                local_filled = fsum(self.filled[r] for r in LINES if r.parent == name)
            exposure = original + local_orders
            self.sourced[name] = min(1, (v["iraqi_inputs_bn"] + local_filled) / exposure) if exposure > 0 else 0
        self.stock = Counter({r: self.stock[r] * wear for r in LINES})
        remaining = max(0, self.water - 1000 * fsum(self.stock[r] * r.water for r in LINES))
        left = limit
        if self.shops:
            self.shops.prepare(self, y, wear)
        if self.desk:
            self.desk.prepare(y)

        def rank(line):
            first = self.shops and self.shops.priority(line)
            return not first, self.prices[line], line.name

        for line in sorted(LINES, key=rank):
            self.sourced[line] = self.filled[line] / self.orders[line] if self.orders[line] else 0
            cost = self.prices[line]
            machine = self.shops and line.order == "machines"
            target = self.shops.bids[line] if machine else self.orders[line]
            if self.desk:
                direct, additional = self.desk.targets(line, target)
                target = direct + additional
            demand = max(0, target - self.stock[line])
            capacity = 0
            if self.desk and not target:
                decision = "No winning order or service budget"
            elif not self.desk and cost > 1 + self.rule["allowance_pct"] / 100:
                decision = "Above allowance"
            elif year >= 2050 and not machine:
                decision = "Beyond horizon"
            elif machine and self.shops.tested.get(line) == 0:
                decision = "Awaiting paid acceptance and repeat"
            elif machine and not self.shops.accept(line, cost):
                decision = "No domestic tooling bid"
            elif demand < 1e-10:
                decision = "No uncovered order"
            elif line.water and remaining < 1e-8:
                decision = "Water committed"
            elif left < 1e-10:
                decision = "Budget committed"
            else:
                capacity = min(demand, left / (1.5 * cost))
                if machine:
                    capacity = min(capacity, self.shops.room, self.shops.tested.get(line, capacity))
                    self.shops.room = max(0, self.shops.room - capacity)
                if line.water:
                    capacity = min(capacity, remaining / (1000 * line.water))
                if self.desk:
                    decision = "Competitive with support" if self.stock[line]+capacity > direct+1e-10 else "Direct bid"
                else:
                    decision = "Domestic allowance" if cost > 1 else "At or below parity"
            paid = capacity * 1.5 * cost
            remaining = max(0, remaining - 1000 * capacity * line.water)
            left = max(0, left - paid)
            self.stock[line] += capacity
            self.records.append(dict(
                year=year, line=line.name, area=line.area, resource=line.resource or "",
                channel=line.order, parent=line.parent, ratio=cost, decision=decision,
                requested_bn=self.orders[line], open_bn=self.opening[line], filled_bn=self.filled[line],
                saved_fx_bn=self.filled[line] * local_share,
                water_mm3=1000 * self.filled[line] * line.water,
                capital_bn=paid, premium_bn=max(0, paid - 1.5 * capacity),
                installed_next_bn=capacity, due_year=year + 1,
            ))
            if self.desk:
                self.desk.close_line(self.records[-1], line, self.stock[line], direct, additional)
        rows = self.records[-len(LINES):]
        if self.desk:
            self.desk.close(y, rows)
        y.update({"site_" + k: v for k, v in self.site.items()})
        y.update(dedicated_bn=fsum(r["capital_bn"] for r in rows),
                 dedicated_premium_bn=fsum(r["premium_bn"] for r in rows),
                 dedicated_fx_bn=fsum(r["saved_fx_bn"] for r in rows),
                 dedicated_water_mm3=self.used, water_allocation_mm3=self.water)
