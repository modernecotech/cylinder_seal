"""Replan FX use against a failed national settlement. No new cash or orders."""

from math import fsum

from inputs.transition import require
from .catalogue import N, POP, check

FIRST = POP["start"] + 1
LAST = POP["end"]
EPS = 1e-6  # USD 1 in the monthly accounts


def close_year(y, months):
    """Keep only closed national accounts after local invoices have settled."""
    require(len(months) == 12, "incomplete continuity year")
    rows = []
    for month, m in enumerate(months, 1):
        receipts = m["exports_m"] + m.get("personal_conversion_m", 0) + m.get("outward_income_m", 0)
        other = m["net_financing_m"] - m["foreign_returns_m"]
        change = receipts + other - m["imports_m"]
        require(abs(m["opening_fx_m"] + change - m["reserves_m"]) < EPS,
                "unreconciled continuity cash")
        require(m["reserves_m"] + EPS >= m.get("continuity_held_m", 0), "continuity cash spent twice")
        gap = m["essential_gap_m"]
        require(gap >= -EPS, "negative import shortfall")
        rows.append(dict(
            year=y["year"], month=month, residents_m=y["residents_m"],
            opening_m=m["opening_fx_m"], exports_m=m["exports_m"], other_receipts_m=receipts - m["exports_m"],
            draw_m=m["bridge_draw_m"], principal_m=m["bridge_principal_m"], interest_m=m["bridge_interest_m"],
            other_financing_m=other - m["bridge_draw_m"] + m["bridge_principal_m"] + m["bridge_interest_m"],
            imports_m=m["imports_m"], capital_m=m["capital_imports_m"],
            household_m=m["household_imports_m"], services_m=m["service_imports_m"],
            protected_m=m["protected_m"], unfilled_m=gap if gap > EPS else 0,
            target_m=m.get("continuity_target_m", 0), before_expansion_m=m.get("continuity_held_m", 0),
            closing_m=m["reserves_m"], resident_use_m=m["private_use_m"],
            basic_m=m["current_issue_m"], unpaid_basic_m=m["guarantee_gap_m"],
            renewal_gap_m=m["renewal_reserve_m"],
            homes_short_december=round(y["remaining_gap"]) if month == 12 else None,
        ))
    return rows


def requirements(stop):
    """Measure the stress from invoices, only for a failed final January.

    The observed shortfalls include ordinary household choices. They are
    exposure to foreign invoices, not a count of missed basic entitlements.
    """
    require(stop.period == f"{LAST}-01" and stop.fx_gap_m is not None,
            "expected final-year foreign input shortfall")
    check(stop.fx_gap_m, "remaining input bill")
    bills = stop.closed_fx
    require(len(bills) == (N - 1) * 12, "incomplete opening path")
    for i, m in enumerate(bills):
        require((m["year"], m["month"]) == (FIRST + i // 12, 1 + i % 12), "out of sequence FX")
        if i:
            require(abs(bills[i - 1]["closing_m"] - m["opening_m"]) < EPS, "broken FX carry")
    missing = tuple(m["unfilled_m"] for m in bills)
    # Protected production inputs already include the equipment bill.
    # Use only the other two queues plus outstanding orders for a repeat cycle.
    repeat = tuple(m["household_m"] + m["services_m"] + m["unfilled_m"] for m in bills[-12:])
    return missing, repeat, stop.fx_gap_m


def schedule(needs, start, *, carry=False):
    """End-of-month objectives in $m. A backtest with a known stress path."""
    missing, repeat, inputs = needs
    check(start, "saving start", FIRST, LAST - 1, integer=True)
    first = next((i for i, amount in enumerate(missing) if amount), len(missing))
    begin = (start - FIRST) * 12
    require(begin < first, "saving must begin before the first unfilled order")
    cycle = inputs + fsum(repeat)
    forward = cycle if carry else 0
    peak = fsum(missing) + cycle + forward
    # Build the objective evenly before the first gap. Release each gap
    # once, in its original month. January's input test already protects
    # the rest of that year's contracts, so do not reserve those twice.
    build = [peak * max(0, i + 1 - begin) / (first - begin) for i in range(first)]
    release = [forward + cycle + fsum(missing[i + 1:]) for i in range(first, len(missing))]
    last = [forward + fsum(repeat[i + 1:]) for i in range(len(repeat))]
    return tuple(build + release + last)


def construction_review(t, prior, last, delay):
    """Phase a revision to projected import orders over a conventional home build.

    Current invoices are always due in full. Only the projection used to
    reserve cash for later years changes. A new tender cannot shrink the
    planning window for construction already in progress.
    """
    from .housing import LEAD

    if t == 1:
        return 0
    observed = prior["use_imports_bn"] + prior["essential_gap_bn"]
    return observed if t == 2 else last + (observed - last) / (LEAD + delay)


def update(rule, t, prior, *, hold, kit, oil, legacy):
    """Twelve month-end objectives using only information available this January.

    Amounts in the annual accounts are $bn. This stress assumes the observed
    oil run rate falls linearly to zero and the existing legacy shares expire.
    Neither path is a commitment to sell or an entry in the cash account.
    """
    from .trade import progress

    require(rule in ("trailing", "phaseout"), "unknown FX response")
    if t == 1 or (rule == "phaseout" and t <= hold):
        return (0,) * 12
    orders = prior["use_imports_bn"] + prior["essential_gap_bn"]
    if rule == "trailing":
        return (1000 * orders,) * 12
    # Price renewal at the machinery share before local sourcing. Assume no
    # repeated expansion bill and no orders from customers still to be found.
    bill = orders + prior["upkeep_bn"] * kit
    if bill <= 0:
        return (0,) * 12
    inherited = legacy / (1 - progress(t)) if t < N else 0
    gaps = [
        max(0, bill - 0.92 * oil * (N - year) / max(1, N - t)
            - 0.72 * inherited * (1 - progress(year)))
        for year in range(t, N + 1)
    ]
    # Keep a repeat cycle beyond the last scheduled year. Build gradually
    # until the first forecast gap, then release the current gap in twelfths.
    future = fsum(gaps[1:]) + bill
    if gaps[0]:
        return tuple(1000 * (future + gaps[0] * (12 - m) / 12) for m in range(1, 13))
    until = next(i for i, amount in enumerate(gaps) if amount)
    elapsed = t - hold - 1
    return tuple(1000 * future * (elapsed + m / 12) / (elapsed + until) for m in range(1, 13))
