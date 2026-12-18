"""Iraq-wide industrial diversification. See national/GATEWAY.md for sources and units."""

from collections import Counter
import csv
from math import fsum, isclose

from .catalogue import DATA, WORKS, check
from .markets import wallet_choice
from .crossroads import Freight, LINE
from .resources import INDEX


def read_rows(name):
    with (DATA / (name + ".csv")).open() as f:
        rows = list(csv.DictReader(f))
    if len({next(iter(r.values())) for r in rows}) != len(rows):
        raise ValueError("Duplicate " + name)
    return rows


INDUSTRIES = {r["industry"]: r for r in read_rows("industries")}
ROUTES = {r["product"]: r for r in read_rows("branches")}
BRANCHES = {k: r["industry"] for k, r in ROUTES.items()}
NETWORK = {w["id"]: w for w in WORKS}

# USGS 2024 tonnes (urea in tonnes N). All engineering terms are scenario bids.
# Resource, tonnes, capital USD/t annual feed, parts, local, repair and competing USD/t output.
INPUTS = (
    ("Cement", 34_000_000, 120, 12, 54, 6, 105),
    ("Steel", 3_020_000, 520, 135, 315, 39, 740),
    ("Gypsum", 1_100_000, 95, 9, 30, 4, 82),
    ("Ammonia and urea industry", 90_000, 690, 83, 225, 33, 620),
)


def processors(expansion):
    """Finance additional processing only. Incumbent tonnes remain committed."""
    check(expansion, "incremental supply")
    plants = []
    for name, base, capex, parts, local, repair, offer in INPUTS:
        tonnes = expansion * base
        if tonnes:
            plants.append(
                dict(
                    resource=name,
                    year=2027,
                    lead=3,
                    life=20,
                    capital_bn=tonnes * capex / 1e9,
                    capacity=tonnes,
                    supply_after_reserve=tonnes,
                    yield_fraction=0.9,
                    qualified=True,
                    imported=parts,
                    local=local,
                    repair=repair,
                    foreign_share=0,
                    offers=dict(asset=offer, export=offer),
                )
            )
    return plants


SHIPMENTS_2025 = 1_243_496_885 / 1_234_294_152
SHIPMENTS_2026 = 533_000_000 * 12 / 9 / 1_234_294_152
IREM_BN = 0.930
IREM_KM = 1047


def terms():
    return dict(
        non_oil_factor=1.015,
        oil_factor=SHIPMENTS_2025,
        first_oil_factor=SHIPMENTS_2025,
        supervisor_share=0.01,
        places_per_campus=500,
        completion=0.85,
        service_pass_through=1.0,
        expand=True,
        network_intensity=1.0,
        duty=0.0,
        course_usd=3000.0,
        additional_products={},
        rail_rehab=True,
        liquid_credit=True,
        early_replacement=False,
        flexible_hours=False,
        shelter_first=False,
    )


def validate(rule, wallet):
    if (
        not isinstance(rule, dict)
        or (set(rule) - {"train_ahead"}) | {"flexible_hours", "shelter_first"} != set(terms())
        or type(rule.get("train_ahead", False)) is not bool
        or type(rule.get("flexible_hours", False)) is not bool
        or type(rule.get("shelter_first", False)) is not bool
        or any(
            type(rule[k]) is not bool
            for k in ("expand", "rail_rehab", "early_replacement", "liquid_credit")
        )
    ):
        raise ValueError("Incomplete gateway terms")
    more = rule["additional_products"]
    if (
        not isinstance(more, dict)
        or more.keys() & BRANCHES.keys()
        or not set(more.values()) <= INDUSTRIES.keys()
    ):
        raise ValueError("Unknown predecessor or duplicate branch")
    if rule["course_usd"] == 0:
        raise ValueError("Course fee must be positive")
    for key, value in rule.items():
        if key not in (
            "train_ahead",
            "expand",
            "rail_rehab",
            "early_replacement",
            "flexible_hours",
            "shelter_first",
            "liquid_credit",
            "additional_products",
        ):
            check(
                value,
                key,
                0,
                1 if key in ("supervisor_share", "completion", "service_pass_through") else float("inf"),
            )
    if not isinstance(wallet, dict) or not isinstance(wallet.get("foreign"), dict):
        raise ValueError("Missing open-market bid")
    wallet_choice(wallet)
    if wallet["foreign"]["duty"] != rule["duty"] or wallet["foreign"]["utilisation"]:
        raise ValueError("Use the same ordinary duty in the national and wallet accounts")


class Gateway:
    def __init__(self, book, trade, places):
        self.rule = book.policy.gateway
        self.freight = None
        if book.policy.freight:
            self.freight = Freight(book.policy.freight)
            trade.products[LINE] = self.freight.product(trade.products[LINE])
        self.branches = BRANCHES | self.rule["additional_products"]
        self.processing = trade.processing
        if self.processing:
            self.processing.freight = self.freight
            self.branches.update({k: q["industry"] for k, q in self.processing.lines.items()})
        self.makers = trade.network
        self.extra_training = {}
        if self.makers:
            self.branches.update({k: q["industry"] for k, q in self.makers.lines.items()})
        self.rail_committed = 0
        self.rehab = {}
        if set(trade.products) != set(self.branches) or set(self.branches.values()) != set(INDUSTRIES):
            raise ValueError("Every product needs a unique industry and supporting network")
        self.base = places.targets.copy()
        if any(row["resource_to_test"] not in INDEX for row in ROUTES.values()):
            raise ValueError("Unlisted input for gateway product")
        self.qualified = Counter()
        if self.freight:
            self.qualified[LINE] = self.freight.rule["existing_operators"]
        self.training = Counter()
        self.lines = []
        self.skills = []
        self.works = []
        self.duty_due = 0
        self.local = 0
        self.units = {}
        for name, r in INDUSTRIES.items():
            if r["input_to_test"] not in INDEX or r["network"] not in NETWORK:
                raise ValueError("Unknown input or public work")
            self.units[name] = float(r["units_per_bn"]) * self.rule["network_intensity"]

    def open(self, t, book, places, trade):
        # No learner, project or equipment order contributes in its booking year.
        self.qualified.update(self.training)
        self.tasks = {}
        for task, row in book.production.service["by_task"].items():
            self.tasks[task] = row["saved_h"] / row["gross_h"] if row["gross_h"] else 0
        self.available = {
            k: (places.active[k] + places.queue[k, t]) * places.p.operatingCoverage / 100
            for k in self.base
        }
        # The first rail spend buys a brownfield upgrade instead of new line.
        # Remove its new-build equivalents before counting any upgraded track.
        mature = [v for due, v in self.rehab.items() if due <= t]
        self.reopened = IREM_KM if fsum(v[0] for v in mature) >= IREM_BN - 1e-9 else 0
        if self.freight:
            self.freight.rail = bool(self.reopened)
        self.available["rail"] = max(
            0,
            self.available["rail"]
            + (self.reopened - fsum(v[1] for v in mature)) * places.p.operatingCoverage / 100,
        )
        self.need_per_bn = {
            name: float(r["specialists_per_bn"]) * (1 - self.tasks[r["task"]])
            for name, r in INDUSTRIES.items()
        }
        # Cost of the repairable offer falls only with operating automation and local parts capability.
        wallet = book.policy.open_wallet
        self.reduction = self.tasks["manufacturing"] * self.local * self.rule["service_pass_through"]
        self.maintenance = wallet["home"]["maintenance"] * (1 - self.reduction)
        book.wallet_choice = wallet_choice(
            wallet | dict(home=wallet["home"] | dict(maintenance=self.maintenance))
        )

        # Capacity already ordered before this year's decisions. One instructor
        # can supervise one annual course, including learners who do not finish.
        self.opening = trade.level.copy()
        for (product, due), amount in trade.queue.items():
            if due >= t:
                self.opening[product] += amount
        # A signed and input-reserved order can pay to train before the plant
        # opens. It cannot create installed capacity or bypass course completion.
        self.training_target = self.opening.copy()
        # When skills blocked a sale, train for the backlog beyond the funded
        # plant. Graduates still need an installed line before they can sell.
        for product, extra in self.extra_training.items():
            self.training_target[product] += extra
        for (product, year), lots in (trade.reservations or {}).items():
            if year == 2026 + t + 1:
                reserved = fsum(v for signed, *_, v in lots if signed < year - 1)
                self.training_target[product] = max(self.training_target[product], reserved)
        if self.freight:
            # Keep specialist and feeder-road requirements per load invariant to the fee.
            self.load_factor = self.freight.reference_fee / self.freight.rule["fee"]
        self.short = {}
        gaps = Counter()
        mentors = Counter()
        for k, name in self.branches.items():
            self.short[k] = max(0, self.training_target[k] * self.staff_rate(k) - self.qualified[k])
            gaps[name] += self.short[k]
            mentors[name] += self.qualified[k]
        seats = self.available["campuses"] * self.rule["places_per_campus"]
        self.guided = {}
        for k, name in self.branches.items():
            offers = (int(INDUSTRIES[name]["employed_2021"]) + mentors[name]) * self.rule[
                "supervisor_share"
            ]
            self.guided[k] = self.short[k] * min(1, offers / gaps[name]) if gaps[name] else 0
        self.demand = fsum(self.guided.values())
        self.places = min(self.demand, seats)
        self.invoice = self.places * self.rule["course_usd"] / 1e6
        self.paid = 0

    def tuition(self, month, free, pay, row):
        """Current operating receipts after debt, workers and replacement. No new issue."""
        bid = max(0, self.invoice * month / 12 - self.paid)
        fee = min(bid, max(0, free)) if row["senior_unpaid_m"] <= 1e-7 else 0
        self.paid += fee
        pay("specialist tuition", "firms", "training providers", fee)
        row.update(specialist_bid_m=bid, specialist_paid_m=fee)
        return fee

    def staff_rate(self, product):
        scale = self.load_factor if self.freight and product == LINE else 1
        return self.need_per_bn[self.branches[product]] * scale

    def connection(self, product, amount):
        branch = self.branches[product]
        if self.freight and product == LINE:
            # Already contracted feeder access is exclusive to this operator.
            return "roads", self.freight.road_need(amount), self.units[branch]*self.load_factor
        return INDUSTRIES[branch]["network"], amount, self.units[branch]

    def dispatch(self, orders):
        """Keep credentials product-specific and share network units across industries."""
        staffed = {}
        link = Counter()
        for k, amount in orders.items():
            staffed[k] = (
                min(amount, self.qualified[k] / self.staff_rate(k))
                if self.staff_rate(k)
                else amount
            )
            network, extra, intensity = self.connection(k, staffed[k])
            link[network] += extra * intensity
        self.gaps = {}
        for k, amount in staffed.items():
            network, extra, _ = self.connection(k, amount)
            share = min(1, self.available[network] / link[network]) if link[network] else 1
            served = (amount-extra) + extra*share
            self.gaps[k] = (orders[k], orders[k] - amount, amount - served)
            orders[k] = served

    def plan(self, t, trade, places, y, assets, flows, book):
        """Use installed and paid pipeline only. More connections compete for next year's budget."""
        if self.freight:
            self.freight.close(y["year"], flows[LINE])
            if self.processing:
                loads = [r for r in self.freight.rows if r["year"] == y["year"]]
                self.processing.close(y["year"], flows, loads, book.policy.sourcing)
        if self.makers:
            from .desert import allocate
            year = y["year"]
            contracts = {r["activity"]: r for r in book.contracts.records if r["year"] == year}
            sites = allocate(self.makers.land, y, assets, contracts, book.data.fx)
            lanes = [q for q in self.freight.rows if q["year"] == year]
            self.makers.close(year, flows, lanes, sites)
        capacity = Counter()
        links = Counter()
        pipeline = Counter()
        for (product, due), amount in trade.queue.items():
            if due > t:
                pipeline[product] += amount
        for k, v in flows.items():
            industry = self.branches[k]
            future = trade.level[k] + pipeline[k]
            if self.freight and k == LINE:
                road, extra, intensity = self.connection(k, future)
                links[road] += extra*intensity
            else:
                capacity[industry] += future
            asked, skills, access = self.gaps[k]
            if self.rule.get("train_ahead"):
                self.extra_training[k] = min(skills, max(0, v["demand_bn"] - future))
            delivered = v["delivered_bn"]
            if delivered > asked - skills - access + 1e-7 or not isclose(
                v["sold_bn"] - v["inputs_bn"] - v["fees_bn"], v["net_bn"], abs_tol=1e-7
            ):
                raise ValueError("Unbacked branch sale")
            link, shared, rate = self.connection(k, delivered)
            routing = {}
            if (self.makers and k in self.makers.lines) or (self.processing and k in self.processing.lines):
                routing["additional_factory"] = trade.products[k]["factory"]
            if self.freight and k == LINE:
                routing = dict(network=link, units_per_bn=rate, reserved_bn=self.freight.reserved_bn)
            self.lines.append(
                dict(
                    year=y["year"],
                    product=k,
                    industry=industry,
                    qualified=self.qualified[k],
                    requested_bn=asked,
                    skills_gap_bn=skills,
                    network_gap_bn=access,
                    other_gap_bn=max(0, asked - skills - access - delivered),
                    available_bn=v["capacity_bn"],
                    paid_pipeline_bn=future,
                    investment_bn=v["investment_bn"],
                    delivered_bn=delivered,
                    receipts_bn=v["sold_bn"],
                    repeat_bn=v["repeat_bn"],
                    iraqi_inputs_bn=v.get("iraqi_inputs_bn", 0),
                    imported_inputs_bn=v["inputs_bn"],
                    selling_bn=v["fees_bn"],
                    net_fx_bn=v["net_bn"],
                    specialists_per_bn=self.staff_rate(k),
                    specialists_used=delivered * self.staff_rate(k),
                    network_units=shared*rate,
                    **routing,
                )
            )
        self.needed = Counter()
        rail = assets["rail"]
        rehab = (
            min(rail["investment_bn"], max(0, IREM_BN - self.rail_committed))
            if self.rule["rail_rehab"]
            else 0
        )
        self.rail_committed += rehab
        self.rehab[rail["due_year"] - 2026] = (rehab, rehab * 1e9 / rail["price_usd"])
        y.update(rail_upgrade_bn=rehab, rail_reopened_km=self.reopened)
        for name, r in INDUSTRIES.items():
            self.needed[r["network"]] += capacity[name] * self.units[name]
        self.needed.update(links)
        fill = self.places / self.demand if self.demand else 0
        funded = self.paid / self.invoice if self.invoice else 0
        self.training = Counter()
        for k, name in self.branches.items():
            start = self.guided[k] * fill * funded
            required = self.training_target[k] * self.staff_rate(k)
            self.training[k] = start * self.rule["completion"]
            task = INDUSTRIES[name]["task"]
            self.skills.append(
                dict(
                    year=y["year"],
                    industry=name,
                    product=k,
                    task=task,
                    saved_fraction=self.tasks[task],
                    capacity_bn=self.opening[k],
                    available_specialists=self.qualified[k],
                    required_specialists=required,
                    awaiting_mentor=self.short[k] - self.guided[k],
                    awaiting_seat=self.guided[k] * (1 - fill),
                    awaiting_funds=self.guided[k] * fill * (1 - funded),
                    tuition_m=start * self.rule["course_usd"] / 1e6,
                    enrolled=start,
                    qualified_next_year=self.training[k],
                )
            )
        if self.rule["places_per_campus"]:
            self.needed["campuses"] = self.demand / self.rule["places_per_campus"]
        coverage = places.p.operatingCoverage / 100
        for k in sorted(set(self.needed) | {"campuses"}):
            if self.rule["expand"] and coverage:
                places.targets[k] = max(self.base[k], places.started[k], self.needed[k] / coverage)
            asset = assets[k]
            self.works.append(
                dict(
                    year=y["year"],
                    network=k,
                    unit=asset["unit"],
                    base_units=self.base[k],
                    required_operating=self.needed[k],
                    operating=self.available[k],
                    starts=asset["starts"],
                    due=asset["due_year"],
                    investment_bn=asset["investment_bn"],
                    added_target=places.targets[k] - self.base[k],
                    next_unfunded_units=max(0, places.targets[k] - places.started[k]),
                )
            )
        self.local = (
            y["source_machines_bn"] / y["source_machines_orders_bn"]
            if y["source_machines_orders_bn"]
            else 0
        )
        y.update(gateway_maintenance=self.maintenance, gateway_reduction=self.reduction)
