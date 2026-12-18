"""Annual cement reservations for paid housing work. Quantities in metric tonnes."""

from collections import defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import OPEN, N, WORKS, check
from .fieldwork import record
from .gateway import processors
from .housing import STANDARD

# Same capital, yield, running costs, lead time and life as the gateway tender.
PLANT = next(p for p in processors(1) if p["resource"] == "Cement")
PRICE = PLANT["capital_bn"] * 1e9 / PLANT["capacity"] / PLANT["yield_fraction"]
CIVIL = next(r["civil"] for r in WORKS if r["id"] == "factories")


def validate(rule):
    record(rule, "net_mt homes_t repairs_t finishing_t expand supply")
    require(rule["supply"] in ("utilities", "delivered"), "unknown cement supply basis")
    for k in ("net_mt", "homes_t", "repairs_t", "finishing_t"):
        check(rule[k], k)
    require(type(rule["expand"]) is bool, "invalid cement terms")


def quote(sites, t, key, money, tonnes):
    """Request only against spendable awards. Repeat the phase order used at settlement."""
    intensity = sites.cement.rule[key + "_t"]
    available = tonnes / intensity if intensity else float("inf")
    if key == "finishing":
        lots = ((line["left"], line["balance_usd"]) for line, _ in sites.pipeline.offers(t))
    else:
        lots = [(float("inf"), sites.price(STANDARD[key], t))]
    need = paid = used = 0
    cash = money
    for count, price in lots:
        charge = min(cash, count*price/1e9)
        units = charge*1e9/price
        accepted = min(units, available)
        need += units * intensity
        paid += charge if accepted == units else accepted*price/1e9
        used += accepted * intensity
        available -= accepted
        cash -= charge
        if cash <= 0:
            break
    return min(money, paid) if used < need else money, need, used


class Cement:
    def __init__(self, rule):
        validate(rule)
        self.rule = rule
        self.due = defaultdict(float)

    def reserve(self, sites, y, awards):
        """Use existing offers first and fund extra capacity only from displaced work."""
        year = y["year"]
        t = year-OPEN.year
        uptime = y["utilisation_limit"] if self.rule["supply"] == "utilities" else 1
        net = self.rule["net_mt"]*1e6
        live = fsum(q for start, q in self.due.items() if start <= year < start + PLANT["life"])
        pending = fsum(q for start, q in self.due.items() if start > year)
        available = (net + live)*uptime
        wanted = used = freed = 0
        for key, bid in awards.items():
            paid, request, served = quote(sites, t, key, bid, max(0, available-used))
            y["cement_" + key + "_bid_bn"] = bid
            y["cement_" + key + "_request_t"] = request
            y["cement_" + key + "_t"] = served
            wanted += request
            used += served
            freed += bid-paid
            awards[key] = paid

        # Do not finance duplicate capacity during commissioning, or chase
        # utility outages with more kilns than the physical order requires.
        missing = max(0, wanted-net-live-pending)
        due = year + PLANT["lead"]
        paid = 0
        if self.rule["expand"] and due <= OPEN.year+N:
            paid = min(freed, missing*PRICE/1e9)
        added = paid*1e9/PRICE
        self.due[due] += added
        awards["cement_works"] = paid
        y.update(cement_uptime=uptime, cement_live_t=live, cement_pending_t=pending, cement_available_t=available,
                 cement_demand_t=wanted, cement_used_t=used, cement_gap_t=max(0, wanted-used),
                 cement_existing_t=min(used, net*uptime), cement_new_t=max(0, used-net*uptime),
                 cement_displaced_bn=freed, cement_works_bn=paid, cement_added_t=added,
                 cement_due=due)

    def asset(self, y):
        year = y["year"]
        return dict(id="cement_works", asset="Additional cement capacity", unit="finished tonnes/year",
                    price_usd=PRICE, starts=y["cement_added_t"], due_year=y["cement_due"],
                    ready=self.due[year], cumulative=fsum(q for start, q in self.due.items() if start <= year),
                    operational=y["cement_live_t"], investment_bn=y["cement_works_bn"],
                    civil_bn=y["cement_works_bn"]*CIVIL, operating_screen_bn=0, uncovered_bn=0)


def funding(y, share, rate):
    """Split the existing investment invoice. No extra FX receipt or GDP for cement."""
    payment = y["cement_works_bn"]
    lots = y["cement_new_t"]/PLANT["yield_fraction"]
    parts = lots*PLANT["imported"]/1e9
    local = lots*(PLANT["local"]+PLANT["repair"])/1e9
    require(parts <= y["housing_fx_bn"]+1e-7 and local*rate <= y["housing_local_iqd_bn"]+1e-6,
            "additional cement costs exceed the paid housing invoice")
    y.update(cement_capital_fx_bn=payment*share, cement_capital_local_iqd_bn=payment*(1-share)*rate,
             cement_parts_fx_bn=parts, cement_running_local_iqd_bn=local*rate)
