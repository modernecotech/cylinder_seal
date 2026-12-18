"""Product markets with distinct orders, repeat sales and paid capacity."""

from collections import defaultdict
from math import fsum, inf
from .catalogue import PRODUCTS, FORMATS, check, mix, N
from .competition import delivered
from .fieldwork import documented
from .markets import unique_offers
from .visitors import CHANNELS, TRAVEL, allocate


def progress(t):
    # Retirement of legacy receipts and the old comparison paths only.
    milestones = [
        (0, 12.9),
        (1, 12.9),
        (4, 40),
        (9, 130),
        (14, 325),
        (19, 620),
        (24, 1000),
        (28, 1304),
    ]
    for (start, x), (end, y) in zip(milestones, milestones[1:]):
        if t <= end:
            return (mix(x, y, (t - start) / (end - start)) - 12.9) / (1000 - 12.9)
    raise ValueError("Outside planning horizon")


def eligible(p, s):
    if s.get("source") and not s.get("ready"):
        return 0
    if p.small and s["group"] == "additional":
        return 0
    return {"excluded": 0, "space": p.space, "access": p.access}.get(s["eligibility"], 1)


def market(p, s, t, lead, previous, support, signal, *, feedback=False, relationships=None, record=None, planning=False):
    year = 2026 + t
    if "processing" in s:
        return s["processing"].bid(s["name"], year, previous, planning=planning) | dict(
            channels=support*p.channel/100, service=support*p.service/100, terms=support*p.terms/100)
    if "network" in s:
        return s["network"].bid(s["name"], previous) | dict(
            channels=support*p.channel/100, service=support*p.service/100, terms=support*p.terms/100)
    if "freight" in s:
        return s["freight"].market(year, p, support)
    start = max(2029, s["year"] - lead, s.get("discovery", 2027))
    reach = max(0, min(1, (year - start + 1) / (2051 - start)))
    ratio = (
        s["cost"]
        * ((1 - s["gain"] - p.edge / 100 * min(1, p.robot / 10)) / (1 - p.rival / 100)) ** t
    )
    adjustment = 1 - min(t / N, 1) * p.ai / 100 if s["ai"] else 1
    pool = (
        s["pool"]
        * p.orders
        / 100
        * (1 + p.marketGrowth / 100) ** (year - 2050)
        * adjustment
        * eligible(p, s)
    )
    physical = {
        "visitors": s.get("visitor_limit_bn", p.visitor * 1.5),
        "patients": p.medical * 6.5 * p.access if year >= 2035 else 0,
        "food": p.food * 4,
    }.get(s.get("limit"), inf)
    usable = pool if reach and physical > 0 else 0
    quotes = []
    partners = relationships and s["name"] in relationships.by_product
    if partners:
        if not relationships.outreach:
            portfolio, quotes = relationships.quote(s["name"], year, pool, usable > 0)
            usable = max(0, usable - portfolio)
        # Renewals on paid pilot orders are quoted separately in either policy.
        previous = max(0, previous - fsum(relationships.previous[b["id"]]
                                         for b in relationships.by_product[s["name"]]))
    channels = support * s.get("channel_pct", p.channel) / 100
    effective_channels = mix(support * p.channel / 100, channels, s.get("response", 1))
    service = support * p.service / 100
    terms = support * p.terms / 100 if s["terms"] else 0
    effective = delivered(ratio / (1 - p.reaction / 100), s.get("quote"))
    # A buyer compares the actual offer with the reference quote. The
    # addressable pool is a budget, renewals and bids compete for it once.
    effective *= s.get("price_ratio", 1)
    competitive = min(1, max(0, (1.18 - effective) / 0.28))
    effect = p.uplift / 100
    # Retention and win rates are probabilities. The earlier comparisons
    # imposed extra percentage ceilings even for the strongest offers.
    retention_limit, win_limit = (1, 1) if feedback else (0.95, 0.85)
    loyalty = max(
        0,
        min(retention_limit, s["loyalty"] + effect * (0.16 * service + 0.035 * terms) + 0.2 * (1 - effective)),
    ) * (0.35 + 0.65 * competitive)
    repeat = min(previous * loyalty, usable, physical)
    contested = (usable - repeat) * p.contest / 100
    reached = contested * min(1, reach * s["reach"] * signal * (1 + 1.75 * effective_channels * effect))
    bid = reached * min(1, 0.6 + effect * (0.12 * service + 0.08 * effective_channels))
    win = (
        max(0, min(win_limit, 0.29 + effect * (0.09 * service + 0.07 * terms) + 0.28 * (1 - effective)))
        * competitive
    )
    won = bid * win
    details = {}
    requested = repeat + won
    if partners and relationships.outreach:
        # Commercial teams can prospect only outside the ordinary sales funnel.
        # Existing renewals, reached bids and pilot orders use one market budget.
        remaining = max(0, usable - repeat - reached)
        _, quotes = relationships.quote(s["name"], year, remaining, usable > 0)
        details.update(unreached_bn=remaining, buyer_pool_bn=usable)
    if quotes:
        if record is not None:
            record[s["name"]] = quotes
        requested += sum(q["order_bn"] for q in quotes)
        details.update(market_request_bn=requested, generic_repeat_bn=repeat)
        repeat += sum(q["repeat_bn"] for q in quotes)
    demand = min(physical, requested)
    if not p.open:
        phase = progress(t)
        weight = {"initial": p.sales / 1000, "additional": p.plus / 500}.get(s["group"], 1)
        ceiling = mix(
            s["initial"],
            s["reference"] * weight,
            phase * (1 if s["group"] == "initial" else 0.85 + 0.15 * min(1, phase)),
        )
        demand = min(ceiling, demand)
    return dict(
        **details, demand_bn=demand,
        repeat_bn=min(demand, repeat),
        contested_bn=contested,
        reached_bn=reached,
        bids_bn=bid,
        won_bn=won,
        relative_cost=effective,
        channels=channels,
        service=service,
        terms=terms,
    )


def register(proposals):
    products = {s["name"]: s for s in PRODUCTS}
    if not isinstance(proposals, list):
        raise ValueError("Expected a list of markets")
    validated = {}
    names = {n.casefold() for n in products}
    for q in proposals:
        fields = {
            "name",
            "destination",
            "discovery",
            "year",
            "qualified",
            "capital",
            "inputs",
            "pool",
            "reach",
            "cost",
            "gain",
            "reference",
            "factory",
            "source",
        }
        fields.update(("buyer_id", "evidence"))
        required = fields - {"reference", "factory", "source", "buyer_id", "evidence"}
        if not isinstance(q, dict) or q.keys() - fields or not required <= q.keys():
            raise ValueError("Incomplete or unknown product terms")
        if type(q.get("factory", True)) is not bool:
            raise ValueError("Specify whether the offer uses shared factory space")
        for key in ("name", "destination"):
            if not isinstance(q[key], str) or not q[key].strip() or q[key].strip()[0] in "=+-@":
                raise ValueError("Expected a product and destination")
        name = q["name"].strip() + " · " + q["destination"].strip()
        if name.casefold() in names or type(q["qualified"]) is not bool:
            raise ValueError("Repeated market or missing qualification")
        names.add(name.casefold())
        for k, lo, hi in (
            ("year", 2029, 2050),
            ("discovery", 2027, 2050),
            ("capital", 0.01, 50),
            ("inputs", 0, 0.9),
            ("reach", 0, 1),
            ("pool", 0, 1e8),
            ("cost", 0.1, 5),
            ("gain", 0, 0.2),
        ):
            check(q[k], k, lo, hi, integer=k in ("year", "discovery"))
        if "source" in q:
            from .ventures import PILOTS, ROUTES

            sources = {
                key + "/" + prod.route for key, pilot in PILOTS.items() for prod in pilot.products
            }
            sources.update("study/" + k for k in ROUTES)
            if type(q["source"]) is not str or q["source"] not in sources:
                raise ValueError("Unknown source design or research route")
        validated[name] = q | dict(
            name=name,
            reference=check(q.get("reference", 0), "reference"),
            initial=0,
            group="proposal",
            factory=q.get("factory", True),
            eligibility="ordinary" if q["qualified"] else "excluded",
            loyalty=0.58,
            ai=False,
            terms=True,
        )
    # Validate every offer before consolidating overlapping destinations.
    for q in unique_offers(proposals, "name"):
        name = q["name"].strip() + " · " + q["destination"].strip()
        products[name] = validated[name]
    return products


def imported_share(product):
    return product["inputs"] + 0.08


def support_cost(p, product):
    return (
        0.012 * product.get("channel_pct", p.channel)
        + 0.008 * p.service + (0.002 * p.terms if product["terms"] else 0)
    ) / 100


def selling_cost(offer, fresh, total):
    return 0.03 * offer["channels"] * fresh + total * (
        0.01 * offer["service"] + 0.015 * offer["terms"]
    )


class Trade:
    def __init__(self, p, proposals, policy=None):
        self.p = p
        self.products = register(proposals)
        self.network = None
        if policy and policy.makers is not None:
            from .makers import Network
            self.network = Network(policy.makers, policy.freight, self.products)
            self.products.update(self.network.products())
        self.processing = None
        if policy and policy.transit_work is not None:
            from .transit_work import Processing
            self.processing = Processing(policy.transit_work, policy.freight, self.products)
            self.products.update(self.processing.products())
        self.relationships = None
        self.book = self.reservations = None
        self.visitors = None
        self.screen = False
        self.gateway = None
        self.feedback = False
        self.level = {k: s["initial"] for k, s in self.products.items()}
        self.previous = defaultdict(float)
        self.queue = defaultdict(float)
        self.signals = defaultdict(lambda: 1.0)
        for f in FORMATS:
            self.signals[f["parent"]] -= f["share"]

    def price_bids(self):
        for name, item in self.products.items():
            if item.get("reference_price"):
                price = check(item["unit_price"], "contract price", 0)
                if price <= 0:
                    raise ValueError("Contract price must be positive")
                self.products[name] = item | dict(price_ratio=price / item["reference_price"])

    def enable_visitors(self, portfolio):
        self.visitors = portfolio
        # A private quote keeps the common product catalogue unchanged across runs.
        self.products[TRAVEL] = self.products[TRAVEL] | dict(
            capital=portfolio.capital, visitor_limit_bn=portfolio.max_bn,
        )
        for name in (TRAVEL, *CHANNELS):
            self.products[name] = self.products[name] | dict(
                channel_pct=max(self.p.channel, portfolio.rule["channel_pct"]),
                response=portfolio.rule["response"],
            )

    def sell(self, t, available, trial, factory_limit):
        p = self.p
        self.orders = {}
        fixed = {}
        backing = 0
        lead = p.lead if trial >= 1 - 1e-8 else 0
        for k, s in self.products.items():
            self.level[k] += self.queue[k, t]
            fixed[k] = self.level[k] * support_cost(p, s)
            if self.level[k]:
                ordinary = market(p, s, t, lead, self.previous[k], 0, self.signals[k],
                                  feedback=self.feedback, relationships=self.relationships)
                ordinary = documented(self.book, k, t + 2026, t + 2026, ordinary)
                backing += min(self.level[k], ordinary["repeat_bn"])
        charge = sum(fixed.values())
        self.scale = min(1, (available + 0.10 * backing) / charge) if charge else 1
        flows = {}
        requested = {}
        for k, s in self.products.items():
            level = self.level[k]
            m = market(p, s, t, lead, self.previous[k], self.scale if level else 0, self.signals[k],
                       feedback=self.feedback, relationships=self.relationships, record=self.orders)
            m = documented(self.book, k, t + 2026, t + 2026, m)
            requested[k] = min(level, m["demand_bn"])
            if self.visitors and k == TRAVEL:
                factor = self.visit_factor if self.book is None else min(1, self.visit_factor)
                if self.reservations is not None:
                    lots = self.book.get((TRAVEL, t + 2026), ())
                    requested[k], m["repeat_bn"] = self.visitors.documented(m, t + 2026, factor, lots)
                else:
                    requested[k], m["repeat_bn"] = self.visitors.book(m, level, factor)
            flows[k] = m
        if self.gateway:
            self.gateway.dispatch(requested)
        combined = sum(v for k, v in requested.items() if self.products[k].get("factory"))
        share = min(1, factory_limit / combined) if combined else 1
        for k, s in self.products.items():
            level = self.level[k]
            m = flows[k]
            sold = requested[k] * (share if s.get("factory") else 1)
            repeat = min(sold, m["repeat_bn"])
            if k in self.orders and m["market_request_bn"]:
                # Allocate one dispatch across buyer groups, preserving the
                # existing priority for renewals within the residual market.
                portion = sold / m["market_request_bn"]
                residual = sold - portion * sum(q["order_bn"] for q in self.orders[k])
                repeat = min(max(0, residual), m["generic_repeat_bn"]) + portion * sum(
                    q["repeat_bn"] for q in self.orders[k]
                )
            fresh = sold - repeat
            fees = fixed[k] * self.scale + selling_cost(m, fresh, sold)
            flows[k] = m | dict(
                product=k,
                source=s.get("source", ""),
                source_ready=s.get("ready", not s.get("source")),
                capacity_bn=level,
                sold_bn=sold,
                new_bn=fresh,
                repeat_bn=repeat,
                blocked_by_space_bn=requested[k] - sold,
                fees_bn=fees,
                commissioned_bn=self.queue[k, t],
                investment_bn=0,
            )
            self.previous[k] = sold
        return flows

    def invest(self, t, flows, funds, trial, coverage, *, net_priority=False, collection=1,
               goods_share=0):
        p = self.p
        asks = {}
        score = {}
        for k, s in self.products.items():
            v = flows[k]
            prior, capacity, forecast = v["sold_bn"], self.level[k], 0
            prospect = None
            travel = self.visitors and k == TRAVEL
            lag = self.visitors.rule["build_years"] if travel else p.lag
            if t and eligible(p, s) and t + 2026 >= s.get("discovery", 2027):
                for j in range(1, lag + 1):
                    capacity += self.queue[k, t + j]
                    prospect = market(
                        p,
                        s,
                        t + j,
                        p.lead if trial >= 1 - 1e-8 else 0,
                        prior,
                        self.scale,
                        self.signals[k],
                        feedback=self.feedback, relationships=self.relationships, planning=True,
                    )
                    bids = self.book if self.reservations is None else self.reservations
                    prospect = documented(bids, k, t + 2026, t + j + 2026, prospect)
                    forecast = prospect["demand_bn"]
                    if travel:
                        forecast *= self.visit_factor if self.book is None else min(1, self.visit_factor)
                    prior = min(forecast, capacity)
            rate = s["capital"]
            if travel and self.reservations is not None:
                asks[k] = self.visitors.propose(t + 2026, forecast, self.reservations, coverage)
                rate = self.visitors.bid_rate
            else:
                asks[k] = max(0, forecast - capacity) * rate
            if self.screen or "quote" in s:
                # Test a bid at commissioning against the same-quality foreign offer.
                # Current contracts keep their operating costs and collection risk.
                quote = prospect["relative_cost"] if prospect else None
                v.update(commissioning_ratio=quote, prospective_bn=asks[k], due_year=2026 + t + lag)
                for field, amount in ({} if "freight" in s else s.get("quote", {})).items():
                    v["quote_" + field] = amount
                if self.screen and quote is not None and quote > 1:
                    asks[k] = 0
            score[k] = (
                1 - s["inputs"] - 0.02 * v["channels"] - 0.018 * v["service"] - 0.017 * v["terms"]
            ) / rate
            if net_priority and asks[k]:
                # The extra unit must win a new buyer. Use the terms at commissioning
                # and the collection rate observed now, without anticipating shocks.
                margin = (
                    collection
                    - imported_share(s)
                    - support_cost(p, s) * self.scale
                    - selling_cost(prospect, 1, 1)
                )
                score[k] = margin / rate
                if self.screen:
                    # Charge the export pool's annual renewal provision on a new line.
                    score[k] -= 0.05
                if not v["input_permission"] or not v.get("work_coverage", 1) or score[k] <= 0:
                    asks[k] = 0
            v["net_fx_per_capital"] = score[k] if net_priority and asks[k] else None
            v["requested_bn"] = asks[k]
            self.level[k] *= 1 - 0.05 * (1 - coverage)
        requested = sum(asks.values())
        limit = min(funds, requested)
        if not limit:
            return 0
        proportional = 0 if net_priority else 0.5 if p.rank else 1
        # Allocate against the remaining qualified order book across sectors.
        # No preset shares for goods, routes or named brands in this experiment.
        if self.visitors and self.visitors.rule.get("match_bids"):
            proportional = 1
        paid = {k: x * limit / requested * proportional for k, x in asks.items()}
        if proportional < 1:
            left = limit * (1 - proportional)
            ranked = sorted(asks, key=score.get, reverse=True)
            # A first pass for qualified manufacturing bids. Return any
            # unclaimed amount to the common ranking in the same settlement.
            if goods_share:
                allocation = left * goods_share
                for k in ranked:
                    if self.products[k].get("factory"):
                        part = min(allocation, left, asks[k] - paid[k])
                        paid[k] += part
                        allocation -= part
                        left -= part
            if self.visitors:
                left = allocate(self.visitors.rule, asks, paid, left)
            for k in ranked:
                part = min(left, max(0, asks[k] - paid[k]))
                paid[k] += part
                left -= part
        for k, value in paid.items():
            flows[k]["investment_bn"] = value
            lag = self.visitors.rule["build_years"] if self.visitors and k == TRAVEL else p.lag
            rate = self.products[k]["capital"]
            if k == TRAVEL and self.reservations is not None:
                rate = self.visitors.bid_rate
            self.queue[k, t + lag] += value / rate
        return limit
