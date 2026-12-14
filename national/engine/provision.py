"""Common accounting for delivery independent of individual employment."""


def coverage(basket, services, cash):
    """Direct delivery first. Spend unrestricted cash only on the remainder."""
    if basket <= 0 or min(services, cash) < 0:
        raise ValueError("Expected a positive basket and non-negative provision")
    direct = min(services, basket)
    extra = min(cash, basket - direct)
    return dict(direct=direct / basket, cash=extra / basket, covered=(direct + extra) / basket)


def measure(y, budget, share, live):
    # Only active, commonly financed assets confer non-tradable resident rights.
    y["beneficial_m"] = share * sum(v["cost"] for v in live)
    y["beneficial_usd_person"] = y["beneficial_m"] * 1e6 / y["population"]
    direct = min(y["service_paid_m"], y["service_target_m"] * y["access"])
    per_person = 1e6 / y["population"]
    y.update(coverage(budget, direct * per_person, y["dividend"] * per_person))
