"""Compare the cost of obtaining a working product on the same underlying invoice."""

import csv
from collections import Counter
from math import fsum

from inputs.transition import require
from .catalogue import DATA, check
from .competition import LINES

with (DATA / "local_value.csv").open() as f:
    TERMS = {r["line"]: {k: float(v) for k, v in r.items() if k != "line"} for r in csv.DictReader(f)}


def terms():
    return dict(lines=list(TERMS), contracts=1, paperwork=1, repair=1, hour_usd=10, downtime=1,
                fee_factor=1, repeat="off")


def validate(rule):
    require(isinstance(rule, dict) and rule.keys() == terms().keys(), "local service terms")
    require(isinstance(rule["lines"], list) and all(k in TERMS for k in rule["lines"])
            and len(set(rule["lines"])) == len(rule["lines"]), "invalid service lines")
    require(rule["repeat"] in ("off", "always", "covered"), "invalid repeat priority")
    for k, v in rule.items():
        if k in ("lines", "repeat"):
            continue
        check(v, k, 0, 1 if k in ("contracts", "paperwork", "repair") else float("inf"))
    require(rule["fee_factor"] > 0, "shared service requires a paid bid")
    require(TERMS.keys() == {line.name for line in LINES}, "missing service bid")
    for spec in TERMS.values():
        for k, v in spec.items():
            check(v, k)
        require(spec["lot_usd"] > 0 and spec["fee_usd"] > 0 and spec["input_share"] <= 1,
                "invalid service cost or intermediate share")


def interval(premium, advantage):
    """Orders uniformly value time at 0–2 times the reference. Integrate, never sample."""
    if not advantage:
        return (0, 2) if premium <= 0 else (0, 0)
    point = min(2, max(0, premium / advantage))
    return (point, 2) if advantage > 0 else (0, point)


def bid(name, ratio, rival, site, rule):
    s = TERMS[name]
    lot = s["lot_usd"]
    papers = site["digital"] * rule["paperwork"]
    parts = site["route"] * rule["repair"]
    hours = s["local_hours"] + papers * (s["desk_hours"] - s["local_hours"])
    days = s["local_days"] + parts * (s["covered_days"] - s["local_days"])
    day = s["day_usd"] * rule["downtime"]
    wage = rule["hour_usd"]
    abroad = s["foreign_hours"]*wage + s["foreign_days"]*day
    local = s["local_hours"]*wage + s["local_days"]*day
    covered = hours*wage + days*day
    fee = s["fee_usd"]*rule["fee_factor"]
    premium = (ratio - 1)*lot*rival
    a, b = interval(premium, abroad - local)
    c, d = interval(premium + fee, abroad - covered)
    # Direct orders have first refusal. Subtract their intersection with the
    # serviced offer, including where the two intervals face opposite ways.
    lo, hi = max(a, c), min(b, d)
    overlap = max(0, hi - lo)
    length = max(0, d - c - overlap) if name in rule["lines"] else 0
    mean = ((d-c)*(c+d) - overlap*(lo+hi))/(2*length) if length > 1e-12 else 0
    return dict(
        lot_usd=lot, foreign_usd=lot*rival, iraqi_usd=lot*rival*ratio, fee_usd=fee,
        foreign_total_usd=lot*rival + abroad, direct_total_usd=lot*rival*ratio + local,
        supported_total_usd=lot*rival*ratio + fee + covered,
        paperwork_hours=hours, downtime_days=days, direct_share=(b-a)/2, extra_share=length/2,
        extra_benefit_usd=max(0, (abroad-covered)*mean-premium-fee),
        break_even_usd=lot*rival+abroad-covered-fee,
    )


def envelope(y, policy):
    # Only domestic technology work that has not already bought engineering.
    local = y["partnership_local_bn"] - y.get("attainment_bn", 0)
    other = local * policy.prosperity["weights"]["technology"] - y["design_contracts_bn"]
    return max(0, other) * policy.local_value["contracts"]


def content(name, saved):
    bought = saved * TERMS[name]["input_share"]
    return dict(local_inputs_bn=bought, direct_value_bn=saved-bought)


class Desk:
    """One annual service reservation per supplier, usable from the following January."""

    def __init__(self, policy):
        self.policy = policy
        self.booked = Counter()

    def open(self, competition):
        self.offers = {k: bid(k.name, ratio, competition.rule["rival_price"], competition.site,
                              self.policy.local_value) for k, ratio in competition.prices.items()}
        self.used = Counter()
        self.called = Counter()

    def eligible(self, line, requested):
        offer = self.offers[line]
        direct = requested * offer["direct_share"]
        supported = min(requested * offer["extra_share"], self.booked[line]*1000/12)
        self.called[line] += supported/1000
        return direct, supported

    def prepare(self, y):
        self.left = y["desk_available_bn"] = envelope(y, self.policy)

    def targets(self, line, orders):
        offer = self.offers[line]
        direct = orders * offer["direct_share"]
        additional = min(orders*offer["extra_share"], self.left*offer["lot_usd"]/offer["fee_usd"])
        return direct, additional

    def close_line(self, r, line, stock, direct, additional):
        offer = self.offers[line]
        next_year = min(additional, max(0, stock-direct))
        fee = offer["fee_usd"]/offer["lot_usd"]
        cost = next_year * fee
        self.left = max(0, self.left-cost)
        r.update(offer, **content(line.name, r["saved_fx_bn"]),
                 booked_bn=self.booked[line], called_bn=self.called[line], supported_bn=self.used[line],
                 buyer_benefit_bn=self.used[line]*offer["extra_benefit_usd"]/offer["lot_usd"],
                 next_booked_bn=next_year, desk_paid_bn=cost)
        self.booked[line] = next_year

    def close(self, y, rows):
        y["desk_paid_bn"] = fsum(r["desk_paid_bn"] for r in rows)
