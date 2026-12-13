"""Convert installed plant into material, water and electricity requirements."""


def requirements(recipe, automation):
    return recipe["gwh_m"] * (1 + 0.4 * automation), recipe["water_m3_m"] / 1e6


def capacity(recipe, extensions, stock, power, water, crop, grid_hours):
    # A short local delivery window reduces the useful share of the national allocation.
    site = 0.75 + 0.25 * grid_hours / 24
    factors = {"power": power * site, "water": water}
    units = recipe["units_m"]
    if recipe["id"] == "dates":
        factors["harvest"] = crop
    if recipe["id"] == "aggregate":
        units *= extensions["qualified_share"] * extensions["crusher_yield"]
        if stock and units:
            factors["debris"] = extensions["debris_t"] / (stock * recipe["units_m"])
            factors["road orders"] = extensions["road_buyer_t"] / (stock * units)
    limit = min(factors, key=factors.get)
    return units, factors[limit], limit


def benefits(key, units, scale, energy, water, recipe, teaching):
    sorted_t = scale * recipe["units_m"] if key == "aggregate" else 0
    recovered = units if key == "aggregate" else 0
    return dict(
        power=scale * energy,
        water=scale * water,
        sorted_t=sorted_t,
        recovered_t=recovered,
        rejects_t=sorted_t - recovered,
        places=units * teaching,
    )
