"""Co-financed public work and a resident distribution from retained earnings.

The domestic payment returns to the consolidated supplier account. Only invoices
from international partners consume foreign currency. All amounts are USD m.
"""

from math import fsum
from inputs.transition import require
from .catalogue import N, check

PURPOSES = {
    "environment": "Ecosystem restoration and stewardship",
    "science": "Open science and visiting researchers",
    "technology": "Shared technology and testing facilities",
    "culture": "Cultural access and international exchanges",
}


MONTHLY = (
    """household_priority_m resident_due_m resident_distribution_m partnership_m
partnership_local_m partnership_domestic_m partnership_foreign_m partnership_displaced_m
partnership_floor_m partnership_ready_m partnership_cash_m partnership_fx_m partnership_open
partnership_experience partnership_bills_m""".split()
    + [k + "_m" for k in PURPOSES]
)


def validate(terms):
    if terms is None:
        return
    fields = {
        "resident_share",
        "priority_share",
        "local_share",
        "ramp_months",
        "cover_months",
        "foreign_share",
        "capacity_share",
        "weights",
    }
    require(
        isinstance(terms, dict) and fields <= terms.keys() <= fields | {"mature_share", "joint_bids_m"},
        "invalid public programme",
    )
    if "joint_bids_m" in terms:
        bids = terms["joint_bids_m"]
        require(isinstance(bids, (list, tuple)) and len(bids) == 12*N, "monthly joint contract offers")
        for v in bids:
            check(v, "joint contract bid")
    if "mature_share" in terms:
        check(terms["mature_share"], "mature resident share", 0, 1)
    for k in fields - {"cover_months", "ramp_months", "weights"}:
        check(terms[k], k, 0, 1)
    check(terms["ramp_months"], "months to full scale", 1, 288, integer=True)
    check(terms["cover_months"], "import cover", 1, 36)
    require(0 < terms["foreign_share"] < 1, "need domestic and international partners")
    w = terms["weights"]
    require(isinstance(w, dict) and w.keys() == PURPOSES.keys(), "missing public purpose")
    require(abs(fsum(check(v, "weight", 0, 1) for v in w.values()) - 1) < 1e-10, "invalid shares")


def resident_share(terms, prior):
    """Use the last completed year's supplier record, before taking new orders."""
    if "mature_share" in terms and (
        0 < prior.get("source_machines_orders_bn", 0) <= 2 * prior.get("source_machines_bn", 0)
        and prior["bridge_draw_bn"] <= 1e-9
        and prior["essential_gap_bn"] <= 1e-9
    ):
        return terms["mature_share"]
    return terms["resident_share"]


def commission(t, r, pay, *, cash, fx, bills, idle, capacity, permitted, flexible, kit, experience):
    """Quote pairs of Iraqi and overseas contracts after existing commitments."""
    share = t["foreign_share"]
    floor = max(0, bills) * t["cover_months"] + r.get("bridge_debt_m", 0)
    # Small Iraqi-only contracts can proceed before there is FX for
    # international teams. Use idle plant first, then flexible installation.
    space = max(0, capacity) * t["capacity_share"]
    domestic = min(space, max(0, cash), flexible * (1 - kit) * t["local_share"])
    # Top up the ordinary programme only against quoted health and study
    # places. Use idle supply first, then uncommitted investment.
    extra = 0
    if "attainment_bid_m" in r:
        room = min(space, max(0, cash), max(0, idle) + flexible*(1-kit))
        extra = min(r["attainment_bid_m"], max(0, room-domestic))
        r["attainment_m"] = extra
        domestic += extra
    displaced = max(0, domestic - max(0, idle)) / (1 - kit)
    # Only months with paid foreign work build up delivery experience.
    ramp = min(1, (experience + 1) / t["ramp_months"])
    ready = min(max(0, idle - domestic), (space - domestic) * ramp)
    budget = min(max(0, cash - domestic), ready / (1 - share), max(0, fx - floor) / share)
    if "joint_bids_m" in t:
        # Extra foreign liquidity cannot invent a new bilateral purchase order.
        budget = min(budget, r["joint_bid_m"])
    if not permitted:
        budget = 0
    foreign = budget * share
    budget += domestic
    local = budget - foreign
    pay("public programme contribution", "firms", "public programme", budget)
    pay("Iraqi public contracts", "public programme", "firms", local)
    pay("international public contracts", "public programme", "external", foreign)
    r.update(
        partnership_m=budget,
        partnership_domestic_m=domestic,
        partnership_displaced_m=displaced,
        partnership_bills_m=bills,
        partnership_local_m=local,
        partnership_foreign_m=foreign,
        partnership_floor_m=floor,
        partnership_ready_m=ready,
        partnership_experience=experience,
        partnership_cash_m=max(0, cash),
        partnership_fx_m=max(0, fx),
        partnership_open=int(permitted),
    )
    for name, weight in t["weights"].items():
        r[name + "_m"] = weight * (budget-extra) + (extra if name == "science" else 0)
    return local, foreign, displaced
