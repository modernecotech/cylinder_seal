"""Physical bottlenecks in the settled national plan. All money in USD millions."""

from math import fsum, isfinite
from inputs.transition import require

# Existing operating coefficients from the college and customs programmes.
LAB_HOURS = 9
PLACES = 7
PORT_TONNES = 15
SUPPORT = ("college", "customs")
RESOURCES = ("technicians", "lab", "seats", "port")


def support_orders(previous, limits, pending, qualified, items, cost=1):
    """Re-price last year's blocked work against resources actually available now.

    Additional classrooms cannot immediately produce a skilled crew. Subtract
    graduates already in the pipeline. The same college supplies lab time and
    places, so only the larger incremental requirement is ordered.
    """
    blocked = previous.get("blocked_m", 0)
    none = {k: 0 for k in SUPPORT}
    result = dict(
        prior_constraint="none",
        target_fill=0,
        opening_fill=0,
        support_annual_m=0,
        recoverable_m=0,
        response="no blocked work",
    )
    if blocked <= 1e-6:
        return none, result
    # Bring the least supplied input up to the next constraint. There is
    # no return from adding further lab capacity while the port is full.
    fractions = {k: limits[k] / previous[k] for k in RESOURCES if previous[k] > 0}
    if not fractions or min(fractions.values()) >= 1:
        return none, result | {"response": "capacity now sufficient"}
    low = min(fractions.values())
    target = min([1.0, *(v for v in fractions.values() if v > low + 1e-9)])
    gaps = {k: max(0, target * previous[k] - limits[k]) for k in RESOURCES}
    trainees = max(0, gaps["technicians"] - pending) / qualified if qualified else 0
    seats = max(gaps["seats"], max(0, trainees - limits["seats"]))
    college = max(gaps["lab"] / LAB_HOURS, seats / PLACES)
    customs = gaps["port"] / PORT_TONNES
    quotes = {"college": college, "customs": customs}
    # Only count work released up to the next constraint. Compare annual
    # capital cost and recoverable work, not the value of all pending bids.
    annual = fsum(
        q * cost * (1 / items[k]["life_y"] + items[k]["upkeep_share"]) for k, q in quotes.items()
    )
    unlocked = min(blocked, previous["core_m"] * (target - low))
    require(isfinite(annual + unlocked), "invalid capacity response")
    result.update(
        prior_constraint="+".join(k for k in RESOURCES if fractions.get(k, 1) <= low + 1e-9),
        opening_fill=low,
        target_fill=target,
        support_annual_m=annual,
        recoverable_m=unlocked,
    )
    if annual > unlocked:
        return none, result | {"response": "cost exceeds recoverable work"}
    if not annual:
        return none, result | {"response": "use existing training places or pipeline"}
    return quotes, result | {
        "response": "bid to expand " + " and ".join(k for k, q in quotes.items() if q)
    }


def offers(data, state, case, previous, expansion, available, scale, support):
    """Translate service gaps, continuing demand and blocked work into bids."""
    from .strategy import priorities

    p = data.p
    share = 1 - p["training_share"] - p["overlap_share"] - p["protection_share"]
    base = p["annual_ceiling_m"]
    # Opening allocations are an illustrative seed, never an annual maximum.
    starting = base * share * (1 - p["contract_limit"])
    weights = priorities(p["packages"]["reference"], state.get("pressure"))
    # Reopen requests with measured use. Underused assets are serviced
    # before expanding the same line. Missing history uses the opening mix.
    bids = {k: starting * scale * w * state["performance"].get(k, 1) for k, w in weights.items()}
    for k, v in expansion.items():
        if k in bids:
            bids[k] = v * case["cost"]
    for k in SUPPORT:
        bids.setdefault(k, 0)
    pending = fsum(q for y, q in state["training"] if y > case["year"])
    live = [x for x in state["assets"] if x["expiry"] > case["year"]]
    limits = capacities(data, state, case["year"], live, data.city[case["year"]])
    correction, decision = support_orders(
        previous, limits, pending, p["qualified_rate"], data.industries, case["cost"]
    )
    # Counterfactual runs suppress only the additional bid. Preserve the
    # ordinary intake, maintenance and diagnosis in every case. If two
    # resources tie, neither can release the work on its own.
    if support != "both" and any(q for k, q in correction.items() if k != support):
        correction = dict.fromkeys(SUPPORT, 0)
        decision["response"] = "extra order omitted for comparison"
    for k, q in correction.items():
        bids[k] += q * case["cost"]
    # Operating shortfalls are the first call on new appropriations. Unused
    # capital is also available for actual operating bills at settlement.
    service = state.get("contract_need_m", 0)
    wanted = service + fsum(bids.values()) / share
    money = min(wanted, max(0, available))
    p["annual_ceiling_m"] = money
    p["contract_limit"] = min(money, service) / money if money else 0
    p["feedback"] = dict(
        bids=bids,
        correction={k: v * case["cost"] for k, v in correction.items()},
        previous=previous,
        decision=decision,
        pending=pending,
        wanted=wanted,
        available=max(0, available),
    )
    return wanted


def capacities(data, state, year, live, city):
    p = data.p
    graduates = sum(n for date, n in state["training"] if date <= year < date + 8)
    return dict(
        technicians=max(
            0,
            p["technicians"]
            + graduates
            - city["rail_local_workshop_hours"] / 1600
            - sum(v["jobs"] for v in live),
        ),
        lab=p["lab_hours"] + state["operating"]["college"] * LAB_HOURS,
        seats=p["apprentice_places"] + state["operating"]["college"] * PLACES,
        port=p["freight"]["import_capacity_t"]
        + state["operating"]["customs"] * PORT_TONNES
        + state.get("handled", 0) * p["extensions"]["hub_share"],
    )


def observe(p, state, bids, plans, decisions, limits, renewal):
    """Keep only unmet inputs to current work. Recovery projects cannot order themselves."""
    f = p["feedback"]
    raw = {r["id"]: r for r in decisions}
    signals = dict.fromkeys(RESOURCES, 0.0)
    funded = delivered = 0
    for item, qty, request, _, demand in bids:
        k = item["id"]
        r = raw[k]
        target = f["bids"][k]
        relief = f["correction"].get(k, 0)
        portion = relief / target if target else 0
        # Renewal comes first. Do not let an order for additional customs
        # capacity generate another order for its own freight indefinitely.
        price = plans[k][0]
        own = min(qty * price, renewal[k])
        core = qty - min(request, max(0, qty * price - own)) * portion / price
        paid_relief = r["capital_m"] * portion
        paid_core = r["delivered_m"] - paid_relief
        funded += core * price
        delivered += paid_core
        for resource in RESOURCES:
            # Optional additional enrolments are never a prerequisite for today's builds.
            unit = item["build_jobs_m"] * 0.13 if resource == "seats" else demand[resource]
            signals[resource] += core * unit
        r.update(
            need_m=target,
            feedback_bid_m=relief,
            feedback_paid_m=paid_relief,
            funding_gap_m=max(0, target - request),
        )
        require(paid_relief <= relief + 1e-6, "capacity response exceeds tender")
    signals["core_m"] = funded
    signals["blocked_m"] = max(0, funded - delivered)
    state["resource_signals"] = signals
    for r in decisions:
        for k in RESOURCES:
            r[k + "_needed"] = signals[k]
            r[k + "_available"] = limits[k]
        r.update(
            **f["decision"],
            total_need_m=f["wanted"],
            fiscal_room_m=f["available"],
            core_order_m=funded,
            blocked_core_m=signals["blocked_m"],
            prior_blocked_m=f["previous"].get("blocked_m", 0),
            trainees_pending=f["pending"],
        )
