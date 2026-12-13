"""Suggested ranges describe presentation. Only physical and accounting domains bind."""

from copy import copy
from math import isfinite

from inputs.transition import require

# The JSON file holds suggested exploration ranges. List every domain explicitly
# so that a new control needs a deliberate decision before it can be scheduled.
FRACTIONS = {
    "ai",
    "worker_share",
    "grid_loss",
    "care_uptake",
    "milk_loss_avoided",
    "qualified_share",
    "crusher_yield",
    "hub_share",
    "qualified_rate",
    "contract_limit",
    "commissioning",
    "public_tax",
}
NONNEGATIVE = {
    "oil",
    "visitors",
    "inflow",
    "birth",
    "performance",
    "grid_usd_kwh",
    "generator_usd_kwh",
    "abstraction_cap_km3",
    "generation",
    "debris_t",
    "road_buyer_t",
    "port_capacity_t",
    "port_usd_t",
    "road_usd_tkm",
    "rail_usd_tkm",
    "technicians",
    "lab_hours",
    "apprentice_places",
    "fx_cap_m",
    "bank_inflow_m",
    "credit_limit_m",
    "credit_rate",
    "water_usd_m3",
}
# Delivered cost prices a capital unit. The dispatch adapter divides by heat
# when passing cooling and non-cooling savings to the shared physical kernel.
POSITIVE = {"cost", "heat"}


def domain(data, key):
    """Minimum and maximum. None means no bound. POSITIVE excludes zero."""
    require(key in data.drivers, f"unknown driver {key}")
    if key in FRACTIONS:
        return 0, 1
    if key in NONNEGATIVE or key in POSITIVE:
        return 0, None
    if key == "migration":
        return None, None  # realised population cohorts must still stay positive
    if key == "grid_growth":
        return -1, None  # no negative generation stock
    if key == "annual_ceiling_m":
        rail = max(r["rail_capital_usd"] / 1e6 for r in data.city.values())
        return 0, data.g["investment"] - rail
    raise ValueError(f"missing domain for {key}")


def catalogue(data):
    """Keep suggested levels and input validation visible to callers."""
    out = {}
    for name, (section, low, high, unit) in data.drivers.items():
        lower, upper = domain(data, name)
        out[name] = {
            "section": section,
            "unit": unit,
            "suggested": [low, high],
            "minimum": lower,
            "minimum_exclusive": name in POSITIVE,
            "maximum": upper,
        }
    return out


def outside_guidance(data, paths):
    """Report entered levels beyond the suggested interval after validation."""
    result = {}
    for key, knots in paths.items():
        _, low, high, _ = data.drivers[key]
        unusual = [
            [year, value]
            for year, value in knots
            if (low is not None and value < low) or (high is not None and value > high)
        ]
        if unusual:
            result[key] = {"suggested": [low, high], "knots": unusual}
    return result


def schedule(data, paths):
    """A value holds after the last knot. Before the first, retain the underlying scenario."""
    require(isinstance(paths, dict), "paths must be an object")
    start = data.p["start"]
    years = {year: {} for year in range(start, start + data.p["years"])}
    for key, knots in paths.items():
        low, high = domain(data, key)
        unit = data.drivers[key][3]
        require(isinstance(knots, list) and knots, f"missing knots for {key}")
        previous, last = start - 1, 0
        for knot in knots:
            require(isinstance(knot, list) and len(knot) == 2, f"expected [year, value] for {key}")
            y, value = knot
            require(
                type(y) is int and y in years and y > previous,
                f"unordered or invalid year for {key}",
            )
            require(
                type(value) in (int, float)
                and isfinite(value)
                and (low is None or value >= low)
                and (high is None or value <= high)
                and (key not in POSITIVE or value > 0),
                f"invalid {key} ({unit}) at {y}, see python3 -m choices --drivers",
            )
            if previous >= start:
                for i in range(previous + 1, y):
                    years[i][key] = last + (value - last) * (i - previous) / (y - previous)
            years[y][key] = value
            previous, last = y, value
        for i in range(previous + 1, start + data.p["years"]):
            years[i][key] = last
    return years


def apply(base, case, values):
    """Use fresh nested parameter maps. Asset cohorts and cash alone carry history."""
    if not values:
        return base
    d = copy(base)
    d.p = base.p | {k: base.p[k].copy() for k in ("extensions", "freight")}
    d.t = base.t.copy()
    targets = {
        "case": case,
        "policy": d.p,
        "technology": d.t,
        "freight": d.p["freight"],
        "extensions": d.p["extensions"],
    }
    for key, value in values.items():
        section = base.drivers[key][0]
        targets[section]["import_capacity_t" if key == "port_capacity_t" else key] = value
    if "choice" in d.p:
        remap = {
            "credit_limit_m": "credit_cap_m",
            "fx_cap_m": "import_cap_m",
            "annual_ceiling_m": "public_m",
            "contract_limit": "contract_share",
        }
        d.p["choice"] = base.p["choice"] | {remap[k]: v for k, v in values.items() if k in remap}
    if "grid_loss" in values:
        case["loss"] = 0  # explicit path replaces any named loss shock
    return d
