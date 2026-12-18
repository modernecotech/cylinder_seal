"""National supply responses inside the existing electricity and tooling budgets."""

from math import fsum

from inputs.transition import require
from .catalogue import N, OPEN, check
from .issuance import order_shares


def metered_offers(rows):
    """One consented, documented reading per meter and month. Retain only national GWh."""
    from .fieldwork import record, unique
    from .markets import identity

    require(isinstance(rows, list), "expected a list of off-peak offers")
    references, meters = set(), set()
    months = [[] for _ in range(12 * N)]
    for row in rows:
        record(row, "meter year month offer_ref reading_ref consent verified approved_kwh "
                    "baseline_kwh measured_kwh displaced_kwh")
        year = check(row["year"], "year", OPEN.year + 1, OPEN.year + N, integer=True)
        month = check(row["month"], "month", 1, 12, integer=True)
        key = (identity(row["meter"]), year, month)
        require(key not in meters, "duplicate meter-month")
        meters.add(key)
        for field in ("offer_ref", "reading_ref"):
            unique(references, row[field])
        require(row["consent"] is True and row["verified"] is True, "unverified off-peak shift")
        approved, baseline, measured, displaced = (
            check(row[k + "_kwh"], k) for k in ("approved", "baseline", "measured", "displaced")
        )
        amount = min(approved, displaced, max(0, measured - baseline))
        months[(year - OPEN.year - 1) * 12 + month - 1].append(amount / 1e6)
    return tuple(fsum(month) for month in months)


def reschedule(row, offpeak, share, free, capacity, uptime, bid=None):
    """Serve flexible orders in the same month. No new generation or storage."""
    # Storage and running machinery were dispatched first. Time-critical
    # shortfalls remain at peak and cannot qualify as flexible work.
    unused = max(0, offpeak - row["charge_gwh"] - row["task_surplus_gwh"])
    window = min(unused, max(0, row["curtailed_gwh"]))
    offer = window * share if bid is None else min(bid, window)
    ordinary = max(0, row["unserved_gwh"] - row["essential_short_gwh"])
    moved = min(ordinary, offer, max(0, free))
    # Keep the inherited annual uptime of existing plant. Only the increment
    # from metered work this month can improve this month's domestic offer.
    load = row["load_gwh"] - row["task_surplus_gwh"]
    served = row["served_gwh"] - row["task_gwh"]
    water = row["process_water_ratio"]
    increase = min(max(0, water - max(uptime, served / load)), moved / load)
    row.update(
        flexible_window_gwh=offpeak, flexible_offer_gwh=offer, shifted_gwh=moved,
        initial_curtailment_gwh=row["curtailed_gwh"], initial_load_gwh=load,
        initial_served_gwh=served, flexible_free_gwh=free,
        installed_plant_m=capacity, shifted_capacity_m=capacity * increase,
    )
    row["unserved_gwh"] -= moved
    row["curtailed_gwh"] -= moved
    row["served_gwh"] += moved
    row["reserved_gwh"] += moved
    return capacity * increase


def tool_orders(t, supply, capacity, available, months):
    """Fit the announced basic mix at this year's most constrained order.

    The basic shares move linearly to the final published mix. Protect both
    endpoints, so no intervening year has a greater share of any one line.
    Use the existing one-for-one annual capability conversion convention.
    """
    empty = [0.0] * len(supply)
    if t == N or capacity <= 0 or available <= 0:
        return empty, empty
    pressure = 0.0
    for m in months:
        pool = m["basket_pool_m"] * m["basket_ready"] * m["retail_price"]
        if pool <= 0 and m["guarantee_due_m"] > 0:
            return empty, empty
        if pool > 0:
            pressure = max(pressure, m["guarantee_due_m"] / pool)
    floor = [pressure * max(a, b) for a, b in zip(order_shares(t), order_shares(N), strict=True)]
    shortage = [max(0, a - b) * capacity for a, b in zip(floor, supply, strict=True)]
    spare = [max(0, a - b) * capacity for a, b in zip(supply, floor, strict=True)]
    need, room = fsum(shortage), fsum(spare)
    paid = min(available, need, room)
    if not paid:
        return empty, empty
    return [paid * x / need for x in shortage], [paid * x / room for x in spare]


def retool(book, y, uses):
    """Specialise paid general tools after current claims and supplier awards."""
    rows = [r for r in uses if r["payer"] == "household"]
    spent = fsum(r["targeted_tooling_bn"] for r in rows)
    available = y["tooling_bn"] - y["plant_paid_bn"] - y.get("dedicated_bn", 0) - spent
    capacity = y["domestic_capacity_bn"]
    baseline = book.issuer.supply
    add, release = tool_orders(book.t, baseline, capacity, available, (m for m, _ in book.months))
    y["forward_tools_bn"] = fsum(add)
    for i, (row, buy, move) in enumerate(zip(rows, add, release, strict=True)):
        if capacity:
            baseline[i] += (buy - move) / capacity
        row.update(forward_tools_bn=buy, released_capacity_bn=move, next_supply_share=baseline[i])
        row["targeted_tooling_bn"] += buy
    require(min(baseline) >= 0 and abs(fsum(baseline) - 1) < 1e-9, "unbalanced forward tooling")
