"""Annual paths are independent of the order in which experiments run."""

from copy import copy
from math import isfinite

from inputs.transition import require


def schedule(data, paths):
    """A value holds after the last knot. Before the first, retain the underlying scenario."""
    require(isinstance(paths, dict), "paths must be an object")
    start = data.p["start"]
    years = {year: {} for year in range(start, start + data.p["years"])}
    for key, knots in paths.items():
        require(key in data.drivers, f"unknown driver {key}")
        _, low, high, unit = data.drivers[key]
        if key == "annual_ceiling_m":
            # This driver reallocates existing investment. Other sources use choices.
            high = data.g["investment"] - max(r["rail_capital_usd"] / 1e6 for r in data.city.values())
        require(isinstance(knots, list) and knots, f"missing knots for {key}")
        previous, last = start - 1, 0
        for knot in knots:
            require(isinstance(knot, list) and len(knot) == 2, f"expected [year, value] for {key}")
            y, value = knot
            require(
                type(y) is int and y in years and y > previous, f"unordered or invalid year for {key}"
            )
            require(
                type(value) in (int, float) and low <= value <= high and isfinite(value),
                f"{key} outside {low}–{high} {unit}",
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
