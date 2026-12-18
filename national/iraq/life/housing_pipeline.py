"""Carry pre-2027 work into bids, payments and dated housing handovers."""

from collections import defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import N, OPEN, check
from .fieldwork import record, unique


def validate(rule):
    record(rule, "finish_first projects")
    require(type(rule["finish_first"]) is bool and isinstance(rule["projects"], list),
            "expected an award choice and opening housing register")
    ids = set()
    for row in rule["projects"]:
        record(row, "project units in_stock available first handover balance_usd")
        unique(ids, row["project"])
        total = check(row["units"], "project scope", 1, integer=True)
        check(row["in_stock"], "already included", 0, total, integer=True)
        check(row["available"], "additional opening homes", 0, total-row["in_stock"], integer=True)
        first = check(row["first"], "first award", OPEN.year+1, OPEN.year+N, integer=True)
        check(row["handover"], "earliest occupancy", first, integer=True)
        check(row["balance_usd"], "outstanding cost per unit", 0)


class Pipeline:
    """Units are planning equivalents. Only settled finishing work creates a delivery."""

    def __init__(self, rule, places):
        validate(rule)
        self.lines = []
        self.due = defaultdict(float)
        self.opening = 0
        self.available = sum(row["available"] for row in rule["projects"])
        require(sum(row["in_stock"] for row in rule["projects"]) <= places.stock,
                "opening projects claim more homes than the existing adequate stock")
        places.stock += self.available
        for row in sorted(rule["projects"], key=lambda x: (x["handover"], x["balance_usd"], x["project"])):
            units = row["units"] - row["in_stock"] - row["available"]
            self.opening += units
            if row["balance_usd"] == 0:
                # Service-ready and fully financed before opening, awaiting release.
                t = row["handover"] - OPEN.year
                self.due[t] += units
                places.queue["homes", t] += units
            else:
                self.lines.append(dict(row, left=units))
        self.delivered = 0

    def offers(self, t):
        for line in self.lines:
            if line["first"] <= OPEN.year+t and line["left"]:
                yield line, max(t, line["handover"]-OPEN.year)

    def bid(self, t):
        # Indicative until awards clear. If a finishing bid is short, no
        # fresh build can be awarded ahead of the outstanding balance.
        proposed = defaultdict(float)
        costs = []
        for line, due in self.offers(t):
            proposed[due] += line["left"]
            costs.append(line["left"]*line["balance_usd"]/1e9)
        return fsum(costs), proposed

    def award(self, places, t, amount):
        balance = amount
        late = 0
        for line, due in self.offers(t):
            unit = line["balance_usd"]/1e9
            assigned = min(line["left"], balance/unit)
            bill = assigned*unit
            line["left"] -= assigned
            balance = max(0, balance-bill)
            self.due[due] += assigned
            places.queue["homes", due] += assigned
            places.costs["homes", due] += bill
            if due == t:
                late += assigned
        require(balance < 1e-7, "finishing award exceeds unpaid balance")
        self.delivered += self.due[t]
        unpaid = fsum(r["left"] for r in self.lines)
        return dict(finishing_bn=amount, pipeline_ready=self.due[t], after_december_service=late,
                    pipeline_unfunded=unpaid, pipeline_waiting=max(0, self.opening-unpaid-self.delivered))
