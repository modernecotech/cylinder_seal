"""End customers, paid international work and attribution inside national product markets.

Amounts use 2024 USD millions unless marked otherwise. A buyer group owns one
budget. A distributor, event, funding partner or country label cannot copy it.
"""

from collections import defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import PRODUCTS, check


def identity(value):
    require(
        isinstance(value, str) and value.strip() and value.strip()[0] not in "=+-@",
        "invalid market label",
    )
    return " ".join(value.casefold().split())


def unique_offers(offers, product):
    """A proposal without a documented buyer list gets one pool per product."""
    seen, evidence, labelled = {}, {}, {}
    for offer in offers:
        name = identity(offer[product])
        identified = "buyer_id" in offer or "evidence" in offer
        require(
            labelled.setdefault(name, identified) == identified, "undocumented overlap with named buyers"
        )
        if identified:
            key = ("buyer", identity(offer.get("buyer_id")))
            ref = identity(offer.get("evidence"))
            require(evidence.setdefault(ref, key) == key, "buyer evidence already allocated")
        else:
            key = ("proposal", name)
        terms = {k: v for k, v in offer.items() if k not in (product, "destination")}
        if key in seen:
            require(seen[key] == (name, terms), "conflicting claims on one buyer budget")
            continue
        seen[key] = name, terms
        yield offer


def access(offer):
    """Buyer-paid border costs. Services require permission, never a goods duty."""
    price = offer["price"]
    rate = offer["duty"]
    if offer["origin_verified"]:
        rate -= max(0, rate - offer["preference"]) * offer["utilisation"]
    border = offer["documents"] + offer["delivery"] + offer.get("testing", 0)
    return price * (1 + rate) + border + offer.get("delay", 0), rate


def validate(policy):
    if policy is None:
        return
    require(
        isinstance(policy, dict)
        and set(policy) - {"fund", "wait_for_capacity", "reinvestment"}
        == {"projects", "buyers", "response"},
        "invalid portfolio",
    )
    check(policy["response"], "commercial response", 0, 1)
    require(type(policy.get("fund", True)) is bool, "invalid funding decision")
    require(type(policy.get("wait_for_capacity", False)) is bool, "invalid launch policy")
    if policy.get("reinvestment") is not None:
        check(policy["reinvestment"], "share of prior surplus for outreach", 0, 1)
    projects = policy["projects"]
    require(
        isinstance(projects, dict) and projects and isinstance(policy["buyers"], list), "missing markets"
    )
    for name, project in projects.items():
        identity(name)
        require(
            isinstance(project, dict)
            and set(project) == {"lead", "benefit", "activity", "start", "end", "lag", "lines"},
            "invalid partnership",
        )
        for k in ("lead", "benefit", "activity"):
            identity(project[k])
        check(project["start"], "launch", 2027, 2050, integer=True)
        check(project["end"], "close", project["start"], 2050, integer=True)
        check(project["lag"], "response delay", 1, 24, integer=True)
        require(isinstance(project["lines"], dict) and project["lines"], "missing work orders")
        for purpose, amounts in project["lines"].items():
            identity(purpose)
            require(isinstance(amounts, list) and len(amounts) == 2, "local and foreign bills required")
            for cost in amounts:
                check(cost, "programme cost")
        require(sum(sum(v) for v in project["lines"].values()) > 0, "unfunded project")
    catalogue = {s["name"]: s for s in PRODUCTS if s.get("limit") in (None, "food")}
    for b in policy["buyers"]:
        require(
            isinstance(b, dict)
            and set(b)
            == {
                "id",
                "evidence",
                "project",
                "destination",
                "distributor",
                "buyer",
                "alternative",
                "product",
                "unit",
                "price",
                "rival",
                "budget_m",
                "buyers",
                "contacts",
                "qualification",
                "trial_units",
                "repeat_units",
                "renewal",
                "returns",
                "collection",
                "duty",
                "preference",
                "origin_verified",
                "utilisation",
                "delivery",
                "documents",
                "delay",
                "testing",
                "permitted",
                "channels",
            },
            "invalid customer record",
        )
        for k in ("id", "evidence", "destination", "distributor", "buyer", "alternative", "unit"):
            identity(b[k])
        require(b["project"] in projects and b["product"] in catalogue, "unknown project or product")
        for k in ("price", "rival", "budget_m", "buyers", "trial_units", "repeat_units"):
            require(check(b[k], k) > 0, "positive customer quantities required")
        for k in ("delivery", "documents", "duty", "preference", "contacts", "delay", "testing"):
            check(b[k], k)
        for k in ("qualification", "renewal", "returns", "collection", "utilisation"):
            check(b[k], k, 0, 1)
        require(
            type(b["origin_verified"]) is bool and type(b["permitted"]) is bool, "invalid market access"
        )
        if not catalogue[b["product"]].get("factory"):
            require(not b["duty"] and not b["preference"], "service charged a goods duty")
        weights = b["channels"]
        require(isinstance(weights, dict) and weights, "missing attribution")
        for channel, w in weights.items():
            identity(channel)
            check(w, "credit share", 0, 1)
        require(abs(fsum(weights.values()) - 1) < 1e-10, "duplicate invoice attribution")
    require(list(customers(policy)), "missing customers")
    if "reinvestment" in policy:
        require(set(projects) == {b["project"] for b in customers(policy)}, "missing project buyers")


def customers(policy):
    seen, refs = {}, {}
    for row in policy["buyers"]:
        key, ref = identity(row["id"]), identity(row["evidence"])
        require(refs.setdefault(ref, key) == key, "overlapping buyer evidence")
        # A second route to the same cohort consumes no extra customer budget.
        terms = {k: v for k, v in row.items() if k not in ("destination", "distributor")}
        if key in seen:
            require(seen[key] == terms, "conflicting customer budget")
            continue
        seen[key] = terms
        yield row


class Relationships:
    def __init__(self, policy):
        self.projects = policy["projects"]
        self.response = policy["response"]
        self.fund = policy.get("fund", True)
        self.wait = policy.get("wait_for_capacity", False)
        self.ready = set()
        self.outreach = "reinvestment" in policy
        self.rate = policy.get("reinvestment")
        self.first_response = {}
        self.plans = []
        self.scale = defaultdict(lambda: 1.0)
        self.spent = defaultdict(float)
        self.won = defaultdict(float)
        self.by_product = defaultdict(list)
        self.cohorts = {}
        for b in customers(policy):
            self.by_product[b["product"]].append(b)
            self.cohorts[b["id"]] = b
        self.work, self.sales, self.credits = [], [], []
        self.funded = defaultdict(float)
        self.active = defaultdict(float)
        self.previous = defaultdict(float)

    def commission(self, book, row, month, fx, cash, pay):
        """Assign a portion of funded domestic public contracts and pay incremental FX once."""
        year = book.case["year"]
        active = {k: p for k, p in self.projects.items() if p["start"] <= year <= p["end"]}
        launch = {k: p for k, p in active.items() if not self.wait or (year, k) in self.ready}
        local, foreign = (
            fsum(v[i] * self.scale[k, year] for k, p in launch.items() for v in p["lines"].values()) / 12
            for i in (0, 1)
        )
        weights = book.policy.prosperity["weights"]
        domestic = row["partnership_local_m"] * fsum(
            weights[k] for k in ("culture", "science", "technology")
        )
        available = max(0, min(fx, cash)) if not book.strict else 0
        funded = (
            min(1, domestic / local if local else 1, available / foreign if foreign else 1)
            if self.fund
            else 0
        )
        for key, project in active.items():
            fraction = funded if key in launch else 0
            scale = self.scale[key, year]
            if fraction and scale:
                self.first_response.setdefault(key, year + project["lag"])
            self.funded[key, year] += fraction * scale / 12
            for line, (iq, usd) in project["lines"].items():
                iq, usd = iq * scale, usd * scale
                self.spent[key, year] += (iq + usd) * fraction / 12
                self.work.append(
                    dict(
                        year=year,
                        month=month,
                        project=key,
                        purpose=line,
                        lead=project["lead"],
                        activity=project["activity"],
                        partner_benefit=project["benefit"],
                        local_bid_m=iq / 12,
                        foreign_bid_m=usd / 12,
                        funded_share=fraction,
                        domestic_iqd_m=iq * book.data.fx * fraction / 12,
                        foreign_usd_m=usd * fraction / 12,
                        earliest_response=year + project["lag"],
                        decision=(
                            "not funded"
                            if not self.fund
                            else "await capacity"
                            if key not in launch
                            else "no follow-up bid"
                            if not scale
                            else "contracted"
                            if funded == 1
                            else "cash shortfall"
                        ),
                    )
                )
        cost = foreign * funded
        pay("overseas market development", "firms", "external", cost)
        row.update(
            market_local_m=local * funded,
            market_fx_m=cost,
            market_fx_available_m=available,
            market_local_available_m=domestic,
        )
        return cost

    def plan_next(self, year, flows):
        """Bid for follow-up work after payroll, upkeep, tax and owner claims close.

        Retained margin is a signal for next year's request, never a cash
        deposit. The monthly settlement must still fund every invoice.
        """
        for name, p in self.projects.items():
            rows = [q for q in self.sales if q["year"] == year and q["project"] == name]
            retained = 0
            routes = []
            for q in rows:
                v = flows[q["product"]]
                if v["sold_bn"]:
                    retained += v["retained_margin_bn"] * q["collected_bn"] / v["sold_bn"] * 1000
                b = self.cohorts[q["buyer_id"]]
                if b["permitted"] and b["contacts"] and v["input_permission"] and v["capacity_bn"]:
                    routes.append(max(0, b["buyers"] - self.won[b["id"]]) / b["contacts"])
            base = fsum(sum(amounts) for amounts in p["lines"].values())
            spent = self.spent[name, year]
            requested = fsum(q["order_bn"] for q in rows)
            shipped = fsum(q["delivered_bn"] for q in rows)
            # When capacity binds, redirect attention to delivery. Extra
            # promotions cannot serve more first-time buyers than remain.
            delivered = shipped / requested if requested else 0
            room = base * max(routes, default=0)
            if not self.fund:
                bid, reason = 0, "not funded"
            elif year >= p["end"]:
                bid, reason = 0, "complete"
            elif self.rate is None:
                bid, reason = base, "fixed"
            elif year < self.first_response.get(name, year + 1):
                bid, reason = base, "launch"
            else:
                bid = min(room, self.rate * max(0, retained) * delivered)
                reason = "follow-up" if bid else "no qualifying earnings or remaining contacts"
            self.scale[name, year + 1] = bid / base
            self.plans.append(
                dict(
                    year=year,
                    project=name,
                    prior_scale=self.scale[name, year],
                    work_paid_m=spent,
                    collected_m=fsum(q["collected_bn"] for q in rows) * 1000,
                    retained_margin_m=retained,
                    margin_less_work_m=retained - spent,
                    delivery_share=delivered,
                    contact_room_m=room,
                    next_bid_m=bid,
                    first_response=self.first_response.get(name),
                    decision=reason,
                )
            )

    def quote(self, product, year, pool, eligible):
        """Allocate a shared pool once across buyer lists, subject to their own budgets."""
        buyers = self.by_product[product]
        budget = fsum(b["budget_m"] for b in buyers)
        share = min(1, pool * 1000 / budget)
        quotes = []
        for b in buyers:
            key = b["id"]
            project = b["project"]
            funded = self.funded[project, year - self.projects[project]["lag"]]
            landed, rate = access(b)
            # Expected cohorts can be fractional. A dearer bid loses trials and renewals.
            preference = b["rival"] / (landed + b["rival"])
            open_market = b["permitted"] and eligible
            retained = (
                self.active[key] * b["renewal"] * min(1, b["rival"] / landed) if open_market else 0
            )
            # The wider trial tracks distinct first-time buyers across years.
            # Expired subscriptions cannot later be claimed as new acquisitions.
            known = self.won[key] if self.outreach else retained
            contacts = min(max(0, b["buyers"] - known), b["contacts"] * funded)
            qualified = contacts * b["qualification"] * self.response
            trials = qualified * preference if open_market else 0
            limit = b["budget_m"] * share * 1e6 / landed
            repeat = min(limit, retained * b["repeat_units"])
            fresh = min(max(0, limit - repeat), trials * b["trial_units"])
            quotes.append(
                dict(
                    year=year,
                    buyer_id=key,
                    project=project,
                    product=product,
                    buyer=b["buyer"],
                    destination=b["destination"],
                    distributor=b["distributor"],
                    alternative=b["alternative"],
                    evidence=b["evidence"],
                    unit=b["unit"],
                    price=b["price"],
                    rival=b["rival"],
                    landed=landed,
                    duty=rate,
                    avoided_duty_per_unit=(b["duty"] - rate) * b["price"],
                    budget_m=b["budget_m"] * share,
                    prior_paid_buyers=self.active[key],
                    funded_share=funded,
                    **(dict(previously_acquired=known) if self.outreach else {}),
                    contacts=contacts,
                    qualified=qualified,
                    trial_buyers=trials,
                    renewal_buyers=retained,
                    trial_order_units=fresh,
                    repeat_order_units=repeat,
                    order_bn=(fresh + repeat) * b["price"] / 1e9,
                    repeat_bn=repeat * b["price"] / 1e9,
                    loss="access"
                    if not b["permitted"]
                    else "not open"
                    if not eligible
                    else "no funded contacts"
                    if not funded
                    else "no response"
                    if not qualified
                    else "buyer budget"
                    if fresh < trials * b["trial_units"]
                    else "competing supplier",
                )
            )
        return budget * share / 1000, quotes

    def at_risk(self, permitted, orders):
        """Reserve for goods that consume inputs but will not pay in full."""

        def lost(q):
            b = self.cohorts[q["buyer_id"]]
            return q["order_bn"] * (1 - b["collection"] * (1 - b["returns"]))

        return fsum(
            fsum(lost(q) for q in quotes) * permitted[k]["sold_bn"] / permitted[k]["market_request_bn"]
            for k, quotes in orders.items()
            if k in permitted and permitted[k]["market_request_bn"]
        )

    def collect(self, product, flow, quotes, delivered, collection):
        """One delivery factor for the parent line and every buyer drawing on it."""
        share = delivered / flow["market_request_bn"] if flow["market_request_bn"] else 0
        paid = repeated = returns = nonpayment = 0
        units = repeat_units = 0
        for q in quotes:
            key = q["buyer_id"]
            b = self.cohorts[key]
            if b["permitted"] and flow["input_permission"] and flow["capacity_bn"] > 0:
                self.ready.add((q["year"], q["project"]))
            gross = q["order_bn"] * share
            returned = gross * b["returns"]
            fraction = (1 - b["returns"]) * collection * b["collection"]
            collected = gross * fraction
            repeat = q["repeat_bn"] * share * fraction
            unpaid = max(0, gross - returned - collected)
            self.active[key] = (
                share
                * fraction
                * (
                    q["trial_order_units"] / b["trial_units"]
                    + q["repeat_order_units"] / b["repeat_units"]
                )
            )
            self.previous[key] = collected
            self.won[key] += share * fraction * q["trial_order_units"] / b["trial_units"]
            self.sales.append(
                q
                | dict(
                    delivery_share=share,
                    delivered_bn=gross,
                    returned_bn=returned,
                    unpaid_bn=unpaid,
                    paid_buyers=self.active[key],
                    collected_bn=collected,
                    repeat_collected_bn=repeat,
                    first_collected_bn=collected - repeat,
                    paid_units=collected * 1e9 / q["price"],
                    lost_capacity_bn=q["order_bn"] - gross,
                )
            )
            for channel, value in b["channels"].items():
                self.credits.append(
                    dict(year=q["year"], buyer_id=key, channel=channel, credited_bn=value * collected)
                )
            units += collected * 1e9 / q["price"]
            repeat_units += repeat * 1e9 / q["price"]
            paid += collected
            repeated += repeat
            returns += returned
            nonpayment += unpaid
        ordinary = max(0, delivered - fsum(q["order_bn"] for q in quotes) * share)
        ordinary_repeat = min(ordinary * collection, flow["generic_repeat_bn"])
        flow.update(
            market_collected_bn=paid,
            market_repeat_bn=repeated,
            market_paid_units=units,
            market_repeat_units=repeat_units,
            returned_bn=returns,
            uncollected_bn=nonpayment + ordinary * (1 - collection),
            sold_bn=paid + ordinary * collection,
            repeat_bn=repeated + ordinary_repeat,
        )


def verify(result, years, terms, fx):
    """Reconcile project costs, shared output, collections and unique attribution."""
    from iraq.audit import equal

    projects = terms["projects"]
    groups = {b["id"]: b for b in customers(terms)}
    bills = {(r["year"], r["month"], r["project"], r["purpose"]): r for r in result["market_work"]}
    require(len(bills) == len(result["market_work"]), "duplicate work order")
    funds = defaultdict(float)
    plans = {(r["project"], r["year"]): r for r in result.get("market_plans", ())}
    first = {}
    outreach = "reinvestment" in terms
    if outreach:
        require(len(plans) == len(result["market_plans"]), "duplicate follow-up bid")
    for m in result["monthly"]:
        year, month = m["year"], m["month"]
        local = foreign = 0
        for key, p in projects.items():
            if not p["start"] <= year <= p["end"]:
                continue
            for line, (iq, usd) in p["lines"].items():
                row = bills.pop((year, month, key, line), None)
                require(row is not None, "missing market work")
                fraction = check(row["funded_share"], "work", 0, 1)
                scale = plans[key, year]["prior_scale"] if outreach else 1
                iq, usd = iq * scale, usd * scale
                equal("local market bid", row["local_bid_m"], iq / 12)
                equal("foreign market bid", row["foreign_bid_m"], usd / 12)
                equal("domestic contract", row["domestic_iqd_m"], iq * fx * fraction / 12)
                equal("foreign invoice", row["foreign_usd_m"], usd * fraction / 12)
                local += row["domestic_iqd_m"] / fx
                foreign += row["foreign_usd_m"]
                funds[key, year] += fraction * scale / len(p["lines"]) / 12
                if fraction and scale:
                    first.setdefault(key, year + p["lag"])
        equal("local market work", local, m["market_local_m"])
        equal("foreign market work", foreign, m["market_fx_m"])
        require(
            local <= min(m["partnership_local_m"], m["market_local_available_m"]) + 1e-7
            and foreign <= m["market_fx_available_m"] + 1e-7,
            "unfunded market work",
        )
    require(not bills, "unexpected work")
    credits = {
        (r["year"], r["buyer_id"], r["channel"]): r["credited_bn"] for r in result["market_attribution"]
    }
    require(len(credits) == len(result["market_attribution"]), "duplicate channel")
    orders = {(r["year"], r["buyer_id"]): r for r in result["buyer_orders"]}
    require(len(orders) == len(result["buyer_orders"]), "duplicate buyer order")
    previous = defaultdict(float)
    acquired = defaultdict(float)
    for annual, _, flows, *_ in years[1:]:
        year = annual["year"]
        equal(
            "annual development FX",
            annual["market_fx_bn"],
            fsum(m["market_fx_m"] for m in result["monthly"] if m["year"] == year) / 1000,
        )
        totals = defaultdict(float)
        budgets = defaultdict(float)
        partners = defaultdict(list)
        for key, b in groups.items():
            q = orders.pop((year, key), None)
            require(q is not None and q["product"] == b["product"], "missing buyer order")
            product = q["product"]
            flow = flows[product]
            project = b["project"]
            equal("past work", q["funded_share"], funds[project, year - projects[project]["lag"]])
            equal("eligible renewals", q["prior_paid_buyers"], previous[key])
            previous[key] = q["paid_buyers"]
            if outreach:
                equal("prior acquisitions", q["previously_acquired"], acquired[key])
                require(
                    q["contacts"]
                    <= min(b["buyers"] - acquired[key], b["contacts"] * q["funded_share"]) + 1e-6,
                    "unfunded or duplicate contacts",
                )
                acquired[key] += q["first_collected_bn"] * 1e9 / (b["price"] * b["trial_units"])
                require(acquired[key] <= b["buyers"] + 1e-6, "buyer acquired twice")
                budgets[product] += q["budget_m"] / 1000
                partners[project].append(q)
            units = q["trial_order_units"] + q["repeat_order_units"]
            require(
                units * access(b)[0] <= q["budget_m"] * 1e6 + 1e-6
                and q["budget_m"] <= b["budget_m"] + 1e-7,
                "customer budget exceeded",
            )
            require(
                q["repeat_order_units"] <= q["prior_paid_buyers"] * b["repeat_units"] + 1e-6,
                "unearned repeat order",
            )
            equal("customer quote", q["order_bn"], units * b["price"] / 1e9)
            gross = q["delivered_bn"]
            paid = q["collected_bn"]
            equal(
                "single dispatch",
                gross * flow["market_request_bn"],
                flow["delivered_bn"] * q["order_bn"],
            )
            equal("invoice settlement", gross, q["returned_bn"] + q["unpaid_bn"] + paid)
            equal("paid sales", paid, q["first_collected_bn"] + q["repeat_collected_bn"])
            equal("paid units", paid, q["paid_units"] * b["price"] / 1e9)
            equal("goods returned", q["returned_bn"], gross * b["returns"])
            require(
                0 <= paid <= (gross - q["returned_bn"]) * b["collection"] + 1e-10, "invalid collection"
            )
            for channel, w in b["channels"].items():
                equal("share of invoice", credits.pop((year, key, channel), -1), paid * w)
            totals[product] += paid
            # Allocate recorded product costs, including those of failed shipments.
            # These costs were already paid in the national accounts.
            share = gross / flow["delivered_bn"] if flow["delivered_bn"] else 0
            q.update(imports_bn=flow["inputs_bn"] * share, fees_bn=flow["fees_bn"] * share)
            q["retained_bn"] = paid - q["imports_bn"] - q["fees_bn"]
        for name, total in totals.items():
            v = flows[name]
            if outreach:
                require(budgets[name] <= v["unreached_bn"] + 1e-9, "overlapping pilot budgets")
                equal(
                    "remaining buyer pool",
                    v["unreached_bn"],
                    v["buyer_pool_bn"] - v["generic_repeat_bn"] - v["reached_bn"],
                )
            equal("customer receipts", v["market_collected_bn"], total)
            require(
                total <= v["sold_bn"] + 1e-9 and v["delivered_bn"] <= v["capacity_bn"] + 1e-9,
                "double sale",
            )
            equal(
                "product dispatch",
                v["delivered_bn"],
                v["sold_bn"] + v["returned_bn"] + v["uncollected_bn"],
            )
        for name, rows in partners.items():
            p = projects[name]
            base = fsum(sum(cost) for cost in p["lines"].values())
            plan = plans[name, year]
            last = plans.get((name, year - 1), {})
            equal("prior follow-up", plan["prior_scale"] * base, last.get("next_bid_m", base))
            cost = funds[name, year] * base
            equal("actual outreach cost", plan["work_paid_m"], cost)
            retained = 0
            for q in rows:
                v = flows[q["product"]]
                if v["sold_bn"]:
                    retained += (
                        (v["margin_bn"] - v["owner_accrual_bn"])
                        * q["collected_bn"]
                        / v["sold_bn"]
                        * 1000
                    )
            equal("retained after ownership", plan["retained_margin_m"], retained)
            equal("margin less commercial work", plan["margin_less_work_m"], retained - cost)
            volume = fsum(q["order_bn"] for q in rows)
            filled = fsum(q["delivered_bn"] for q in rows) / volume if volume else 0
            equal("delivery signal", plan["delivery_share"], filled)
            room = max(
                (
                    base * max(0, b["buyers"] - acquired[k]) / b["contacts"]
                    for k, b in groups.items()
                    if b["project"] == name
                    and b["contacts"]
                    and b["permitted"]
                    and flows[b["product"]]["capacity_bn"]
                    and flows[b["product"]]["input_permission"]
                ),
                default=0,
            )
            equal("follow-up prospects", plan["contact_room_m"], room)
            expected = base
            if terms["reinvestment"] is not None and year >= first.get(name, year + 1):
                expected = min(room, max(0, retained) * terms["reinvestment"] * filled)
            equal(
                "follow-up bid",
                plan["next_bid_m"],
                expected if year < p["end"] and terms.get("fund", True) else 0,
            )
    require(not orders and not credits, "unmatched order or attribution")


def wallet_choice(trial):
    """A comparable pair of bids for the discretionary part of the next payout."""
    require(
        isinstance(trial, dict) and set(trial) == {"share", "willingness", "home", "foreign"},
        "invalid open wallet comparison",
    )
    check(trial["share"], "share recirculated", 0, 1)
    willingness = check(trial["willingness"], "willingness to pay")
    costs = {}
    for key in ("home", "foreign"):
        bid = trial[key]
        fields = {"price", "maintenance", "delay", "life", "quality", "brand", "delivery", "documents"}
        if key == "foreign":
            fields.update(("duty", "preference", "origin_verified", "utilisation"))
        require(isinstance(bid, dict) and set(bid) == fields, "incomplete domestic market bid")
        for field in fields - {"origin_verified"}:
            check(bid[field], field)
        for field in ("price", "life", "quality", "brand"):
            require(bid[field] > 0, "invalid offer")
        if key == "foreign":
            check(bid["utilisation"], "use of preference", 0, 1)
            require(type(bid["origin_verified"]) is bool, "missing origin")
            landed = access(bid)[0]
        else:
            landed = bid["price"] + bid["delivery"] + bid["documents"] + bid["delay"]
        costs[key] = (landed + bid["maintenance"]) / (bid["life"] * bid["quality"] * bid["brand"])
    if min(costs.values()) > willingness:
        return "decline"
    if costs["home"] == costs["foreign"]:
        return "split"
    return min(costs, key=costs.get)
