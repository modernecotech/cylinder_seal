"""Distinct follow-on contracts from last year's completed Iraqi work."""

import csv
from collections import defaultdict
from math import fsum, isclose

from inputs.transition import require
from . import desert
from .catalogue import DATA, check
from .fieldwork import record, unique
from .markets import identity


def terms():
    with (DATA / "makers.csv").open() as f:
        lines = list(csv.DictReader(f))
    for row in lines:
        for key in ("source_units_per_bid", "win", "units_per_contract", "price_usd", "rival_usd",
                    "capital_usd", "parts_usd", "renew"):
            row[key] = float(row[key])
        row["factory"] = bool(check(int(row["factory"]), "factory", 0, 1))
    return dict(lines=lines, wait=True, hosts=True, water=1, dry=True, scale=1, priority="proportional")


FIELDS = ("investment_bn", "sold_bn", "inputs_bn", "fees_bn", "net_bn", "iraqi_inputs_bn",
          "payroll_provision_bn", "margin_bn", "owner_accrual_bn")


class Network:
    """A previous delivery can introduce a new buyer. It is never resold as a new order."""

    def __init__(self, rule, freight, products):
        from .gateway import INDUSTRIES

        record(rule, "lines wait hosts water dry scale priority")
        require(type(rule["wait"]) is bool, "expected a buyer waiting policy")
        self.wait = rule["wait"]
        self.pending = defaultdict(float)
        self.paid = defaultdict(float)
        self.land = desert.plan(consent=rule["hosts"], scale=rule["scale"], dry=rule["dry"],
                                water=rule["water"], priority=rule["priority"])
        roots = {u["id"]: "site" for u in self.land["uses"]}
        roots.update({lane["book"]: "route" for lane in freight["lanes"]})
        self.source_units = dict.fromkeys(roots, 0.0)
        self.reached = defaultdict(float)
        self.on_time = freight["on_time"]
        names = {identity(k) for k in (*roots, *products)}
        buyers, sources = set(), set()
        self.lines, self.stages, self.roots = {}, {}, {}
        self.history, self.locations = [], []
        require(isinstance(rule["lines"], list), "missing commercial offers")
        for q in rule["lines"]:
            record(q, "source offer buyer industry factory source_units_per_bid win units_per_contract "
                      "unit price_usd rival_usd capital_usd parts_usd renew")
            name, source = q["offer"], q["source"]
            unique(names, name)
            unique(buyers, q["buyer"])
            unique(sources, source)
            require(source in roots or source in self.lines, "unknown or circular referral")
            require(q["industry"] in INDUSTRIES and type(q["factory"]) is bool, "unmapped industrial offer")
            identity(q["unit"])
            for k in ("source_units_per_bid", "units_per_contract", "price_usd", "rival_usd", "capital_usd"):
                require(check(q[k], k) > 0, "nonpositive bid term")
            for k in ("win", "renew"):
                check(q[k], k, 0, 1)
            check(q["parts_usd"], "imported parts")
            self.lines[name] = q
            self.roots[name] = source if source in roots else self.roots[source]
            self.stages[name] = self.stages.get(source, 0)+1
            self.source_units[name] = 0

    def products(self):
        for name, q in self.lines.items():
            price = q["price_usd"]
            yield name, dict(name=name, initial=0, group="proposal", eligibility="ordinary",
                             terms=True, factory=q["factory"], unit_price=price, unit=q["unit"],
                             capital=q["capital_usd"]/price, inputs=q["parts_usd"]/price, network=self)

    def bid(self, name, previous):
        q = self.lines[name]
        scale = q["price_usd"]/1e9
        leads = self.source_units[q["source"]]/q["source_units_per_bid"]
        ratio = q["price_usd"]/q["rival_usd"]
        bids = leads*q["units_per_contract"]*scale
        fresh = bids*q["win"] + self.pending[name]*scale if ratio <= 1 else 0
        repeat = previous*q["renew"] if ratio <= 1 else 0
        return dict(demand_bn=fresh+repeat, repeat_bn=repeat, won_bn=fresh, contested_bn=bids,
                    reached_bn=bids, bids_bn=bids, relative_cost=ratio)

    def close(self, year, flows, lanes, sites):
        """New business is eligible next year. Renewals cannot introduce the same buyer twice."""
        # Without customer IDs count only expansion in punctual, paid freight.
        # A lost customer returning to a previously served slot earns no second introduction.
        incoming = {}
        for r in lanes:
            key = r["book"]
            eligible = r["paid_loads"] * self.on_time
            incoming[key] = max(0, eligible - self.reached[key])
            self.reached[key] += incoming[key]
        self.locations.extend(sites)
        for u in self.land["uses"]:
            incoming[u["id"]] = fsum(r["delivered"] for r in sites if r["use"] == u["id"])
        for name, q in self.lines.items():
            flow = flows[name]
            scale = q["price_usd"]/1e9
            source = self.source_units[q["source"]]
            bids = source/q["source_units_per_bid"]
            paid, new = flow["paid_units"], flow["new_units"]
            requested = flow["demand_bn"]/scale
            # Ship existing contracts first. Unpaid deliveries have left the
            # factory and cannot also be held as unfilled orders.
            repeat_order = self.paid[name] * q["renew"] if q["price_usd"] <= q["rival_usd"] else 0
            waiting = max(0, requested - max(repeat_order, flow["delivered_bn"]/scale))
            self.history.append(dict(
                year=year, origin=self.roots[name], stage=self.stages[name], offer=name,
                source=q["source"], source_units=source, buyer=q["buyer"], bids=bids, unit=q["unit"],
                price_usd=q["price_usd"], rival_usd=q["rival_usd"], requested=requested,
                available=flow["capacity_bn"]/scale, delivered=flow["delivered_bn"]/scale,
                paid=paid, first_paid=new, repeat_paid=flow["repeat_units"],
                carried=self.pending[name], unfilled_first=waiting,
                **{k: flow[k] for k in FIELDS}))
            self.pending[name] = waiting * q["renew"] if self.wait else 0
            self.paid[name] = paid
            incoming[name] = new
        self.source_units = incoming

    def verify(self, years, lanes):
        """Reconstruct the introduction chain from physical deliveries and national trade."""
        def equal(actual, expected):
            require(isclose(actual, expected, abs_tol=1e-7), "unreconciled introduction or sale")

        work = defaultdict(float)
        for r in lanes:
            year, key = r["year"], r["book"]
            introduced = fsum(v for (y, k), v in work.items() if k == key and y < year)
            work[year, key] = max(0, r["paid_loads"] * self.on_time - introduced)
        for r in self.locations:
            work[r["year"], r["use"]] += r["delivered"]
        rows = {(r["year"], r["offer"]): r for r in self.history}
        require(len(rows) == len(self.history) == (len(years)-1)*len(self.lines),
                "incomplete or duplicate commercial ledger")
        for y, _, flows, *_ in years[1:]:
            year = y["year"]
            for name, q in self.lines.items():
                r, flow = rows[year, name], flows[name]
                require((r["source"], r["buyer"], r["origin"], r["stage"], r["unit"]) ==
                        (q["source"], q["buyer"], self.roots[name], self.stages[name], q["unit"]),
                        "misattributed sale")
                equal(r["source_units"], work[year-1, q["source"]])
                equal(r["bids"], r["source_units"]/q["source_units_per_bid"])
                equal(r["price_usd"], q["price_usd"])
                equal(r["rival_usd"], q["rival_usd"])
                prior = rows.get((year-1, name))
                equal(r["carried"], prior["unfilled_first"] * q["renew"] if self.wait and prior else 0)
                new = r["bids"] * q["units_per_contract"] * q["win"] + r["carried"]
                repeat = rows[year-1, name]["paid"] * q["renew"] if year > 2027 else 0
                equal(r["requested"], new+repeat if q["price_usd"] <= q["rival_usd"] else 0)
                require(0 <= r["first_paid"] <= new+1e-6 and 0 <= r["repeat_paid"] <= repeat+1e-6
                        and r["paid"] <= r["delivered"]+1e-6
                        and r["delivered"] <= min(r["requested"], r["available"])+1e-6,
                        "orders exceed introductions, installed plant or collections")
                equal(r["unfilled_first"], max(0, new-max(0, r["delivered"]-repeat))
                      if q["price_usd"] <= q["rival_usd"] else 0)
                equal(r["paid"], r["first_paid"]+r["repeat_paid"])
                for k, key in (("requested", "demand_bn"), ("available", "capacity_bn"),
                               ("delivered", "delivered_bn"), ("paid", "sold_bn"),
                               ("repeat_paid", "repeat_bn"), ("first_paid", "new_bn")):
                    equal(r[k]*r["price_usd"]/1e9, flow[key])
                for k in FIELDS:
                    equal(r[k], flow[k])
                equal(r["net_bn"], r["sold_bn"]-r["inputs_bn"]-r["fees_bn"])
                work[year, name] = r["first_paid"]
