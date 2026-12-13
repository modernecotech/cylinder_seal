"""A price quote, physical production and actual operating payments for one year."""

from . import markets, resources


def operate(d, line, stock, automation, power, water, crop, income, market, age):
    key = line["id"]
    r = d.industries[key]
    energy, wash = resources.requirements(r, automation)
    units, availability, limit = resources.capacity(
        r, d.p["extensions"], stock, power, water, crop, line["grid_hours_day"]
    )
    # Costs per million dollars of plant at full use, in million dollars per year.
    labour = r["service_jobs_m"] * (1 - automation) * d.p["wage_usd_y"] / 1e6
    utilities = energy * d.t["grid_usd_kwh"] + wash * d.p["water_usd_m3"]
    lease = 0.026 * automation
    teaching = line["places_per_unit"] * 120 * units / 1e6
    supplies = line["input_cost"] * units / 1e6
    variable = supplies + labour + utilities + lease + teaching
    stewardship = line.get("stewardship", 0) * units / 1e6
    variable += stewardship
    cost = variable * 1e6 / units if units else line["normal_cost"]
    orders = markets.quote(line, cost, availability, income, market, age)
    physical = stock * units * availability
    economic = physical if orders.price >= cost else 0
    sale = orders.sell(economic)
    used = sale["units"] / units if units else 0
    upkeep = r["upkeep_share"] * stock
    if orders.price < cost:
        limit = "unit cost"
    elif orders.demand < physical:
        limit = "customers"
    return dict(
        **sale,
        **({"stewardship": stewardship * used} if "stewardship" in line else {}),
        **resources.benefits(key, sale["units"], used, energy, wash, r, line["places_per_unit"]),
        capacity=stock * units,
        available=physical,
        limit=limit,
        automation=automation,
        wages=labour * used,
        teaching=teaching * used,
        upkeep=upkeep,
        supplies=supplies * used,
        utilities=utilities * used,
        lease=lease * used,
        operating=variable * used + upkeep,
        operating_imports=(supplies * line["imported"] + lease) * used,
        wear=stock / r["life_y"],
    )
