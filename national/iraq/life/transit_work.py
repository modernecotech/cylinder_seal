"""Optional work on freight loads. Only the processing fee belongs to Iraq."""

import csv
from math import fsum, isclose

from inputs.transition import require
from .catalogue import DATA, check
from .fieldwork import record, unique
from .markets import identity

FIELDS = ("investment_bn", "sold_bn", "inputs_bn", "fees_bn", "net_bn", "iraqi_inputs_bn",
          "payroll_provision_bn", "upkeep_provision_bn", "levy_provision_bn",
          "owner_accrual_bn", "retained_margin_bn")


def terms():
    with (DATA/"transit_work.csv").open() as f:
        lines = list(csv.DictReader(f))
    for row in lines:
        for k in row.keys()-{"book", "offer", "industry"}:
            row[k] = float(row[k])
    return dict(lines=lines, book_ahead=True, first_bid=2027, shared_terminal=False, first_load=True, paid_traffic=True)


def quote(q, lane, ahead):
    # The normal terminal transfer is already included in the freight offer.
    # With a reserved bay, work and transfer may overlap. Price only added time.
    fee = q["fee_usd"] + (q["booking_usd"] if ahead else 0)
    hours = max(0, q["work_h"]-q["transfer_h"]) if ahead else q["work_h"]+q["queue_h"]
    total = fee + hours*lane["hour_value"]
    return dict(fee_usd=fee, added_h=hours, cost_usd=total, alternative_usd=q["alternative_usd"],
                saving_usd=q["alternative_usd"]-total, ratio=total/q["alternative_usd"])


class Processing:
    def __init__(self, rule, freight, products):
        from .gateway import INDUSTRIES

        record(rule, "lines book_ahead first_bid shared_terminal first_load paid_traffic")
        require(type(rule["paid_traffic"]) is bool, "invalid investment basis")
        self.paid_traffic = rule["paid_traffic"]
        require(type(rule["first_load"]) is bool, "invalid shipper terms")
        self.first_load = rule["first_load"]
        require(type(rule["shared_terminal"]) is bool, "invalid terminal plan")
        self.shared = rule["shared_terminal"]
        self.first = check(rule["first_bid"], "first processing tender", 2027, integer=True)
        require(type(rule["book_ahead"]) is bool and isinstance(rule["lines"], list), "invalid work plan")
        lanes = {q["book"]: q for q in freight["lanes"]}
        names = {identity(k) for k in products}
        self.lines, self.quotes, self.rows = {}, {}, []
        self.freight = None
        books = set()
        for q in rule["lines"]:
            record(q, "book offer industry fit fee_usd alternative_usd parts_usd capital_usd "
                      "work_h queue_h transfer_h booking_usd renew")
            name = q["offer"]
            unique(names, name)
            unique(books, q["book"])
            require(q["book"] in lanes and q["industry"] in INDUSTRIES, "unknown route or industry")
            lane = lanes[q["book"]]
            for k in ("work_h", "queue_h", "transfer_h", "parts_usd", "booking_usd"):
                check(q[k], k)
            for k in ("fee_usd", "capital_usd", "alternative_usd"):
                require(check(q[k], k) > 0, "unpriced job or equipment")
            for k in ("fit", "renew"):
                check(q[k], k, 0, 1)
            require(q["transfer_h"] <= lane["hours"], "transfer exceeds journey")
            self.lines[name] = q
            self.quotes[name] = quote(q, lane, rule["book_ahead"])

    def products(self):
        for name, q in self.lines.items():
            price = self.quotes[name]["fee_usd"]
            yield name, dict(name=name, initial=0, group="proposal", eligibility="ordinary", discovery=self.first,
                             terms=True, factory=q["industry"] != "Information and communication",
                             unit_price=price, unit="processed load", capital=q["capital_usd"]/price,
                             inputs=q["parts_usd"]/price, processing=self)

    def bid(self, name, year, previous, *, planning=False):
        q, terms = self.lines[name], self.quotes[name]
        price = terms["fee_usd"]/1e9
        returning = new = 0
        if self.freight and year >= self.first and (
                not self.shared or any(r["mode"] == "rail" and r["paid_loads"] > 0 for r in self.freight.rows)):
            lane = next(r for r in self.freight.offers(year) if r["book"] == q["book"])
            if planning and self.paid_traffic:
                # Price additional machinery against the observed flow of paid
                # loads, including new business. Leave sales open to all arrivals.
                today = self.arrivals[q["book"]]
                returning = today["repeat_paid"]*q["fit"]*price
                new = (today["paid_loads"]-today["repeat_paid"])*q["fit"]*price if self.first_load else 0
            else:
                returning = lane["returning"]*q["fit"]*price
                new = lane["fresh"]*q["fit"]*price if self.first_load else 0
        repeat = min(returning, previous*q["renew"]) if terms["ratio"] <= 1 else 0
        contested = returning-repeat+new
        fresh = contested*max(0, 1-terms["ratio"])
        return dict(demand_bn=fresh+repeat, repeat_bn=repeat, won_bn=fresh, contested_bn=contested,
                    reached_bn=contested, bids_bn=contested, relative_cost=terms["ratio"])

    def arrive(self, year, freight_flow):
        # Use the same renewal-first allocation as the final freight account.
        self.arrivals = {q["book"]: q for q in self.freight.allocations(year, freight_flow)}

    def match(self, name, flow):
        """Only the paid freight subset can take up booked service."""
        q = self.lines[name]
        cargo = self.arrivals[q["book"]]
        share = cargo["repeat_paid"]/cargo["returning"] if cargo["returning"] else 0
        repeat = max(0, flow["demand_bn"]-flow["won_bn"])*share
        flow["repeat_bn"] = min(flow["repeat_bn"], repeat)
        eligible = cargo["paid_loads" if self.first_load else "repeat_paid"]*q["fit"]
        terms = self.quotes[name]
        pool = eligible*terms["fee_usd"]/1e9
        return repeat+max(0, pool-repeat)*max(0, 1-terms["ratio"])

    def close(self, year, flows, loads, sourcing):
        by_book = {q["book"]: q for q in loads}
        local = 1-sourcing["raw_share"]-sourcing["advanced_share"]
        for name, q in self.lines.items():
            r, freight = flows[name], by_book[q["book"]]
            terms = self.quotes[name]
            price = terms["fee_usd"]/1e9
            delivered = r["delivered_bn"]/price
            # National FX is already net of replaced inputs. For the processor,
            # the domestic supplier still has to be paid out of that saving.
            suppliers = r["iraqi_inputs_bn"]*local
            self.rows.append(dict(
                year=year, book=q["book"], offer=name, **terms,
                returned=freight["repeat_paid"],
                suitable=freight["paid_loads" if self.first_load else "repeat_paid"]*q["fit"],
                requested=r["demand_bn"]/price, available=r["capacity_bn"]/price,
                delivered=delivered, paid=r["paid_units"], repeat_paid=r["repeat_units"],
                added_load_hours=delivered*terms["added_h"], buyer_saving_bn=delivered*terms["saving_usd"]/1e9,
                domestic_parts_bn=suppliers, direct_value_bn=r["net_bn"]-suppliers,
                **{k: r[k] for k in FIELDS}))

    def verify(self, years, loads, sourcing):
        """Rebuild matched job volumes and distinguish operator and national returns."""
        def equal(x, y):
            require(isclose(x, y, abs_tol=1e-7), "unreconciled transit job")

        by_lane = {(q["year"], q["book"]): q for q in loads}
        rows = {(q["year"], q["offer"]): q for q in self.rows}
        require(len(rows) == len(self.rows) == len(self.lines)*(len(years)-1), "missing or duplicate jobs")
        local = 1-sourcing["raw_share"]-sourcing["advanced_share"]
        for y, _, flows, *_ in years[1:]:
            year = y["year"]
            invited = year >= self.first and (not self.shared or any(
                v["mode"] == "rail" and v["year"] < year and v["paid_loads"] > 0 for v in loads))
            for name, q in self.lines.items():
                r, f = rows[year, name], flows[name]
                cargo = by_lane[year, q["book"]]
                require(r["book"] == q["book"], "wrong freight book")
                for k, v in self.quotes[name].items():
                    equal(r[k], v)
                price = r["fee_usd"]/1e9
                prior = rows[year-1, name]["paid"] if year > 2027 else 0
                returning = cargo["returning"]*q["fit"] if invited else 0
                eligible = returning + (cargo["fresh"]*q["fit"] if invited and self.first_load else 0)
                repeat = min(returning, prior*q["renew"]) if r["ratio"] <= 1 else 0
                asked = repeat+(eligible-repeat)*max(0, 1-r["ratio"])
                matched = cargo["repeat_paid"]/cargo["returning"] if cargo["returning"] else 0
                if not invited or (self.paid_traffic and cargo["paid_loads"] == 0):
                    equal(f["investment_bn"], 0)
                equal(r["requested"], asked)
                equal(r["returned"], cargo["repeat_paid"])
                suitable = cargo["paid_loads" if self.first_load else "repeat_paid"]*q["fit"]
                equal(r["suitable"], suitable)
                booked = repeat*matched+(suitable-repeat*matched)*max(0, 1-r["ratio"])
                equal(r["available"]*price, f["capacity_bn"])
                equal(r["requested"]*price, f["demand_bn"])
                equal(r["delivered"]*price, f["delivered_bn"])
                equal(r["paid"]*price, f["sold_bn"])
                equal(r["repeat_paid"]*price, f["repeat_bn"])
                require(0 <= r["repeat_paid"] <= min(r["paid"], repeat*matched)+1e-6
                        and r["paid"] <= r["delivered"]+1e-6
                        and r["delivered"] <= min(asked, booked, r["available"])+1e-6,
                        "job exceeds paid transport, demand or plant")
                equal(r["buyer_saving_bn"], r["delivered"]*r["saving_usd"]/1e9)
                equal(r["added_load_hours"], r["delivered"]*r["added_h"])
                for key in FIELDS:
                    equal(r[key], f[key])
                equal(r["domestic_parts_bn"], r["iraqi_inputs_bn"]*local)
                equal(r["net_bn"], r["sold_bn"]-r["inputs_bn"]-r["fees_bn"])
                equal(r["direct_value_bn"], r["net_bn"]-r["domestic_parts_bn"])
                equal(r["direct_value_bn"], fsum(r[k] for k in FIELDS[6:]))
