"""Shared business AI service. Excludes the city records host. Costs in USD millions."""

from math import isfinite


def workload(profile, site, requested, prior):
    if profile["contract"] != "iraq.transition/1" or site["currency"] != "USD":
        raise ValueError("Unknown workload contract or tariff currency")
    if not 0 <= profile["availability"] <= 1 or profile["pue"] < 1:
        raise ValueError("Invalid availability or power usage effectiveness")
    price = site["energy"]["electricity_price_per_kwh"]
    kwh = profile["it_kwh_per_user_year"] * profile["pue"]
    limit = profile["max_facility_gwh_year"]
    values = (requested, prior, price, kwh, limit, profile["support_usd_per_user_year"],
              profile["training_usd_per_new_user"], profile["imported_licence_usd_per_user_year"])
    if not all(isfinite(n) and n >= 0 for n in values) or not kwh:
        raise ValueError("Invalid AI workload quantity or price")
    users = min(requested, limit * 1e6 / kwh)
    joins = max(0, users - prior)
    power = users * kwh / 1e6
    fx = users * profile["imported_licence_usd_per_user_year"] / 1e6
    training = joins * profile["training_usd_per_new_user"] / 1e6
    cost = fx + training + users * profile["support_usd_per_user_year"] / 1e6 + power * price
    return {"users": users, "training": training, "cost": cost, "fx": fx, "gwh": power}


def service(profile, site, requested, prior, supplied_gwh, equipment, year):
    """Meter a shared service and settle its equipment reserve. Money in USD m.

    The host owns the initial fleet. Each active subscription pays its share of
    a replacement machine over its life. Only funded seats enter the next fleet.
    """
    if not isfinite(supplied_gwh) or supplied_gwh < 0:
        raise ValueError("Invalid delivered power")
    kwh = profile["it_kwh_per_user_year"] * profile["pue"]
    life = profile["equipment_life_years"]
    unit = profile["replacement_usd_per_seat"] / 1e6
    if life < 1 or unit <= 0 or kwh <= 0:
        raise ValueError("Invalid equipment assumptions")
    capacity = equipment.get("capacity", profile["max_facility_gwh_year"] * 1e6 / kwh)
    opening = equipment.get("cash", 0)
    renewal = 0
    if year and year % life == 0:
        capacity = min(capacity, opening / unit)
        renewal = capacity * unit
    served = min(requested, supplied_gwh * 1e6 / kwh, capacity)
    bill = workload(profile, site, served, prior)
    levy = bill["users"] * unit / life
    cash = max(0, opening + levy - renewal)
    equipment.update(capacity=capacity, cash=cash)
    bill["cost"] += levy
    bill.update(levy=levy, renewal=renewal, equipment_cash=cash, capacity=capacity,
                quality=profile["availability"] * (bill["users"] / requested if requested else 0))
    return bill
