"""Yearly housing procurement. The offer is a conditional national tender."""

from math import fsum

from inputs.transition import require
from .catalogue import N, OPEN, WORKS, check, residents

STANDARD = {w["id"]: w for w in WORKS if w["id"] in ("homes", "repairs")}
LEAD = STANDARD["homes"]["lag"]


def validate(plan):
    require(isinstance(plan, dict) and plan.keys() == {"ahead", "recovery", "offer"},
            "invalid housing plan")
    check(plan["ahead"], "extra years of household demand", 0, integer=True)
    check(plan["recovery"], "recoverable share of retired housing", 0, 1)
    offer = plan["offer"]
    if offer is not None:
        require(isinstance(offer, dict) and offer.keys() == {"first", "unit_usd", "years", "annual_saving"},
                "invalid serviced home tender")
        check(offer["first"], "first tender", OPEN.year + 1, OPEN.year + N, integer=True)
        require(check(offer["unit_usd"], "installed price") > 0, "nonpositive installed price")
        check(offer["years"], "years to delivery", 1, integer=True)
        require(check(offer["annual_saving"], "annual cost improvement") < 1, "invalid annual saving")


def tender(plan, t):
    offer = plan and plan["offer"]
    if offer and OPEN.year + t >= offer["first"]:
        return offer
    return None


def bids(places, t, coverage):
    """Anticipate demand and retirement. Do not count tenders as completed homes."""
    plan, p = places.housing_plan, places.p
    lead = places.lead(STANDARD["homes"], t)
    repair = places.lead(STANDARD["repairs"], t)
    end = t + lead
    # Keep replacement starts due after 2050 as in the national plan.
    # Do not extend additional forward ordering into an unobserved period.
    through = max(end, min(N, end + int(plan["ahead"])))
    survival = 1 - p.retire / 100
    leaving = places.stock * (p.retire / 100 + (1 - coverage) * 0.01)
    future = places.stock - leaving
    available = places.targets["repairs"] + leaving * plan["recovery"] - places.started["repairs"]
    homes = repairs = 0
    for year in range(t, through + 1):
        if year > t:
            future *= survival
        future += places.queue["homes", year] + places.queue["repairs", year]
        demand = residents(p, year)["households_m"] * 1e6
        if year == t + repair:
            repairs = min(max(0, available), max(0, demand - future))
            future += repairs
        if year >= end:
            # One start can serve successive years. Take the largest deficit
            # at delivery value rather than adding the same family each year.
            homes = max(homes, (demand - future) / survival ** (year - end))
    return {key: count * places.price(STANDARD[key], t) / 1e9
            for key, count in (("repairs", repairs), ("homes", homes))}


def funding(year, assets, months, rate):
    """Attribute already paid investment by its realised pooled import intensity."""
    other = fsum(m["other_investment_m"] for m in months) / 1000
    fx = fsum(m["capital_imports_m"] - m["machinery_m"] - m.get("industrial_imports_m", 0)
              - m.get("city_build_imports_m", 0) for m in months) / 1000
    pool = other - year["task_capital_bn"] - year["grid_capital_bn"]
    foreign = fx - year["task_grid_imports_bn"]
    paid = fsum(assets[k]["investment_bn"] for k in STANDARD)
    require(-1e-7 <= foreign <= pool + 1e-7 and paid <= pool + 1e-7, "housing capital not funded")
    imported = paid * max(0, foreign) / pool if pool > 0 else 0
    year.update(housing_paid_bn=paid, housing_fx_bn=imported,
                housing_local_iqd_bn=(paid - imported) * rate)
