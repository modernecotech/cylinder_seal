"""Price freight as an Iraqi service. Settle it inside the existing logistics line."""

from math import fsum, isclose

from inputs.transition import require
from .catalogue import check, read
from .fieldwork import record, unique

LINE = "Logistics & distribution"


def terms():
    return read("crossroads")["service"]


def validate(rule):
    record(rule, "existing_operators road_slots fee foreign_cost capital_per_annual_load on_time border_hours late_hours growth lanes")
    for k in ("fee", "foreign_cost", "capital_per_annual_load", "border_hours", "late_hours", "growth"):
        check(rule[k], k)
    require(rule["fee"] > 0 and rule["capital_per_annual_load"] > 0, "missing freight price or capital")
    for k in ("existing_operators", "road_slots"):
        check(rule[k], k, 0, integer=True)
    check(rule["on_time"], "on time", 0, 1)
    require(isinstance(rule["lanes"], list), "expected shipper books")
    ids = set()
    for lane in rule["lanes"]:
        record(lane, "book via mode opens loads tonnes other_cost hours hour_value alternative")
        unique(ids, lane["book"])
        require(lane["mode"] in ("road", "rail") and isinstance(lane["via"], str)
                and lane["via"].strip(), "missing freight connection")
        check(lane["opens"], "first route offer", 2027, integer=True)
        for k in ("loads", "tonnes", "other_cost", "hours", "hour_value", "alternative"):
            check(lane[k], k)
        require(lane["alternative"] > 0 and lane["tonnes"] > 0, "missing rival cost or payload")


class Freight:
    def __init__(self, rule):
        validate(rule)
        self.rule = rule
        self.reference_fee = terms()["fee"]
        self.reserved_bn = rule["road_slots"]*rule["fee"]/1e9
        self.previous = {}
        self.rows = []
        self.rail = False

    def road_need(self, value):
        return max(0, value - self.reserved_bn)

    def product(self, original):
        # Equipment buys physical throughput. A higher fee buys no extra slots.
        r = self.rule
        return original | dict(freight=self, unit_price=r["fee"], reference_price=r["fee"],
                               inputs=r["foreign_cost"]/r["fee"],
                               capital=r["capital_per_annual_load"]/r["fee"])

    def offers(self, year):
        """At commissioning use only the connections and paid clients known today."""
        r = self.rule
        for lane in self.rule["lanes"]:
            age = year - lane["opens"]
            active = age >= 0 and (lane["mode"] == "road" or self.rail)
            pool = lane["loads"]*(1+r["growth"])**age if active else 0
            hours = lane["hours"] + r["border_hours"] + (1-r["on_time"])*r["late_hours"]
            cost = lane["other_cost"] + r["fee"] + hours*lane["hour_value"]
            ratio = cost/lane["alternative"]
            # Renew punctual, paid business only if still competitive. Test
            # the fractional saving as a conversion rate on other prospects.
            loyal = self.previous.get(lane["book"], 0)*r["on_time"] if ratio <= 1 else 0
            repeat = min(pool, loyal)
            new = (pool-repeat)*max(0, 1-ratio)*r["on_time"]
            yield dict(year=year, book=lane["book"], via=lane["via"], mode=lane["mode"], open=active,
                       pool=pool, expected_hours=hours, through_cost=cost, alternative=lane["alternative"],
                       ratio=ratio, returning=repeat, fresh=new, payload_t=lane["tonnes"])

    def market(self, year, p, support):
        lanes = list(self.offers(year))
        price = self.rule["fee"]/1e9
        repeat = fsum(q["returning"] for q in lanes)*price
        won = fsum(q["fresh"] for q in lanes)*price
        pool = fsum(q["pool"] for q in lanes)*price
        return dict(demand_bn=repeat+won, repeat_bn=repeat, won_bn=won, contested_bn=pool-repeat,
                    reached_bn=pool-repeat, bids_bn=pool-repeat, service=support*p.service/100,
                    channels=support*p.channel/100, terms=support*p.terms/100,
                    relative_cost=min((q["ratio"] for q in lanes if q["open"]), default=1))

    def allocations(self, year, flow):
        """Allocate delivered loads and subsequently collected invoices, renewals first."""
        rows = list(self.offers(year))
        fee = self.rule["fee"]/1e9
        total = fsum(q["returning"] for q in rows)
        fresh = fsum(q["fresh"] for q in rows)
        deliveries = flow["delivered_bn"]/fee
        paid = flow["sold_bn"]/fee
        require(paid <= deliveries+1e-6 and deliveries <= total+fresh+1e-6, "freight exceeds loads")

        def share(n, key):
            if key == "returning":
                return min(1, n/total) if total else 0
            return min(1, max(0, n-total)/fresh) if fresh else 0

        for q in rows:
            def fill(n):
                return fsum(q[k]*share(n, k) for k in ("returning", "fresh"))
            loads, collected = fill(deliveries), fill(paid)
            q.update(moved=loads, handled_t=loads*q["payload_t"], paid_loads=collected,
                     repeat_paid=q["returning"]*share(paid, "returning"), receipts_bn=collected*fee,
                     inputs_bn=flow["inputs_bn"]*loads/deliveries if deliveries else 0,
                     on_time_loads=loads*self.rule["on_time"])
        for field, actual in (("receipts_bn", flow["sold_bn"]), ("inputs_bn", flow["inputs_bn"]),
                              ("repeat_paid", flow["repeat_bn"]/fee)):
            require(isclose(fsum(q[field] for q in rows), actual, abs_tol=1e-6), "freight " + field)
        return rows

    def close(self, year, flow):
        rows = self.allocations(year, flow)
        for q in rows:
            self.previous[q["book"]] = q["paid_loads"]
        self.rows.extend(rows)
