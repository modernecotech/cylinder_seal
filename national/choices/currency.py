"""Reserve only the uncovered import bill. Amounts in real USD millions."""

from math import fsum

from inputs.transition import require


def cover(rule, key, capital, import_share, enterprise, grid_offer):
    """Currency for non-renewal capital. The facility funds only its named project."""
    imports = capital * import_share
    if key == "grid":
        return min(capital, grid_offer) * import_share, 0
    if key != "workshop":
        return 0, 0
    direct = min(imports, capital * rule["foreign_share"])
    owner = max(0, capital * (1 - rule["foreign_share"] - rule["bank_share"]))
    return direct, min(enterprise.held, owner, max(0, imports - direct))


def reserve(bids, plans, renewal, state, rule, grid_offer, credit_fraction):
    """Share available national currency across net requests before physical rationing.

    A cash-funded renewal and a facility-backed expansion are distinct orders.
    A partially financed order can still use all its pre-existing FX. Scale only
    the part that depends on the national pool. No cross-project lending.
    """
    enterprise = state["enterprise"]
    floor = rule["reserve_floor_m"] or 0
    available = max(0, state["fx"] - floor)
    needs = {}
    for x, q, _, _, _ in bids:
        k = x["id"]
        cost = q * plans[k][0]
        renew = min(cost, renewal[k])
        extra = cost - renew
        rate = x["import_share"]
        direct, held = cover(rule, k, extra, rate, enterprise, grid_offer)
        needs[k] = renew, extra, rate, max(0, cost * rate - direct - held)
    total = fsum(row[3] for row in needs.values())
    ratio = min(1, available / total) if total else 1
    if ratio == 1:
        return bids
    reason = "reserve floor" if floor and state["fx"] > 0 else "available currency"
    out = []
    for bid in bids:
        x, q, request, previous, demand = bid
        k = x["id"]
        renew, extra, rate, need = needs[k]
        if not need:
            out.append(bid)
            continue
        renewal[k] = renew * ratio
        allowance = max(0, (need - renew * rate) * ratio)
        # Find the highest additional bid for which the FX draw and matching
        # sponsor contribution are both attainable at that exact award size.
        lo, hi = 0.0, extra
        for _ in range(56):
            mid = (lo + hi) / 2
            direct, held = cover(rule, k, mid, rate, enterprise, grid_offer)
            if mid * rate - direct <= held + allowance:
                lo = mid
            else:
                hi = mid
        if lo < 1e-10:
            lo = 0
        new = (lo + renewal[k]) / plans[k][0]
        if k == "workshop" and new:
            working = 0 if rule["working_cash_m"] is not None else credit_fraction
            demand["credit"] = working * plans[k][0] + lo * rule["bank_share"] / new
        require(new <= q + 1e-7, "currency enlarged purchase")
        out.append((x, new, request, reason if new < q - 1e-8 else previous, demand))
    return out
