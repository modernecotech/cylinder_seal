"""Annual operation with seasonal power, basin allocations and lagged service effects."""

import numpy as np

from atlas.physical import flow, fractions, ratio, sum_place
from atlas.project import A, C, E, F, G, H, L, M, R, S, V, W
from inputs.transition import require


def operate(z, u, p, a, units, previous, open_habitat, open_culture, installed_land):
    """Operate installed services with two energy seasons and dedicated water endowments."""
    # Only the household survey supplies the local reliability gradient. Scale the
    # programme allocation by national performance and separately metered new capacity.
    local = z["grid"]
    power = (
        z["pool"]
        * min(p["annual_energy_gwh"] * a["reliability"], a["general_gwh"])
        * (0.5 + 0.5 * local)
    )
    # Ring-fence 5% for grid operations before asking how much electricity can be supplied.
    supply = min(p["water_mm3"] * min(a["wet"], a["inflow"]), a["nonfarm_mm3"])
    grid_water = units[:, :, G] * u["water_mm3"][G]
    cooling, _, bypass = flow(grid_water, 0.0, 0.05 * supply, z["basin"], p["reserve"])
    ready = units[:, :, G] * ratio(cooling, grid_water)
    added = ready * np.minimum(u["output"][G] * z["solar"] / 1000, u["supply_gwh"][G])
    added *= np.maximum(0.5, 1 - 0.12 * max(0, a["heat"] - 1))
    load = units * u["power_gwh"]
    load[:, :, G] = ready * u["power_gwh"][G]
    load[:, :, S] *= a["heat"]
    # Allocate the same national grid MWh only once. 15% can cross area lines.
    demand = load.sum(axis=2)
    grid = 0.85 * power + 0.15 * power.sum() * demand / np.maximum(
        1e-15, sum_place(demand)
    )
    available = grid + added
    winter = grid * 0.46 + added * z["winter"] * 0.5
    wf = ratio(winter, demand * 0.39)
    sf = ratio(available - winter, demand * 0.61)
    dispatch = 0.39 * wf + 0.61 * sf
    # Energy-intensive contracts follow dispatch. Care and craft retain manual service.
    powered = units * dispatch[:, :, None]
    powered[:, :, C] = units[:, :, C] * (0.55 + 0.45 * dispatch)
    powered[:, :, H] = units[:, :, H] * (0.65 + 0.35 * dispatch)
    powered[:, :, V] = units[:, :, V] * (0.9 + 0.1 * dispatch)
    # Reuse follows last year's commissioned treatment, never its own current water request.
    powered[:, :, G] = 0
    water = (powered * u["water_mm3"]).sum(axis=2)
    effluent = p["effluent_mm3"] * z["share"]
    reclaimed = np.minimum(
        previous[:, :, W] * min(u["output"][W], u["saved_mm3"][W]), effluent
    )
    fresh, reused, out = flow(water, reclaimed, supply * 0.95, z["basin"], p["reserve"])
    require(np.all(reused <= effluent + 1e-8), "reuse exceeds wastewater input")
    wet = ratio(fresh + reused, water)
    # Pre-treatment electricity is consumed even when usable output falls for lack of water.
    energy = demand * dispatch
    # Consume new generation locally first. Remaining service displaces existing load.
    winter_solar = added * z["winter"] * 0.5
    redirected = np.maximum(0, demand * 0.39 * wf - winter_solar) + np.maximum(
        0, demand * 0.61 * sf - (added - winter_solar)
    )
    require(np.all(redirected <= grid + 1e-6), "excess redirected load")
    require(
        np.all(energy <= available + 1e-6)
        and np.all(sum_place(grid) <= power.sum() + 1e-6),
        "overdrawn feeder",
    )
    active = powered * wet[:, :, None]
    active[:, :, G] = ready
    useful = active * u["output"]
    auto = useful[:, :, A] * z["tech"] * (0.5 * a["quality"] + 0.5 * dispatch)
    workshop = useful[:, :, R] * (1 + 0.25 * ratio(auto, z["pop"] * 15000))
    repair = fractions((workshop + useful[:, :, M]) / (z["pop"] * 14500))
    # Mill and cold-store readiness share the maintenance and accessibility assumptions.
    irrigated = z["irrigated"] * a["irrigation"] ** 0.55
    rainfed = (z["grain"] - z["irrigated"]) * min(1, a["inflow"])
    harvest = (irrigated + rainfed) / max(1, a["heat"] ** 0.35)
    store = useful[:, :, F] * (0.55 + 0.45 * repair)
    packed = np.minimum(store, harvest)
    # 35% can stay local. Three corridors compete for shared dispatch to urban buyers.
    # Remote orders require both a paying customer and positive delivered value.
    buyers = harvest * (0.85 + 0.15 * min(1, a["oil"])) / max(1, a["cost"])
    delivered_share = np.maximum(0, 1 - z["route"] * 0.00032 * a["cost"])
    freight = z["route"] * 0.09 * a["cost"]
    local_sold = np.minimum(0.35 * packed, buyers)
    remote = np.minimum(
        0.65 * packed, (buyers - local_sold) / np.maximum(delivered_share, 1e-9)
    ) * (210 * delivered_share > freight)
    routed = np.zeros_like(remote)
    for mask, share in (
        (z["cluster"] == "north", 0.4),
        (np.isin(z["cluster"], ["central", "metro"]), 0.42),
        (np.isin(z["cluster"], ["river", "port"]), 0.18),
    ):
        service_capacity = (
            p["freight_t"]
            * share
            * (0.7 + 0.3 * repair[:, mask].mean(axis=1, keepdims=True))
        )
        routed[:, mask] = remote[:, mask] * ratio(
            service_capacity, sum_place(remote[:, mask])
        )
    sold = local_sold + routed * delivered_share
    route_ratio = ratio(routed, remote)
    food = sold * p["loss_share"]
    # Domestic grain value accrues separately from budgeted wages. No fiscal savings assumed.
    haul = routed * freight / 1e6
    # Existing freight stays outside this account. Only the avoided loss share is incremental.
    surplus = food * 210 / 1e6 - haul * p["loss_share"]
    require(np.all(surplus >= -1e-9), "unfunded haul loss")
    returned = surplus * z["shared"]
    # Control of land and treatment quality are assumptions, distinct from registered extent.
    site = z["pop"] * 1e6 * p["site_ha_per_person"] + z["site"] * 70000
    footprint = installed_land
    protected = np.minimum(site, useful[:, :, V])
    # Downstream habitat is exposed to upstream withdrawals even within the reserve rule.
    scarcity = (
        0.012
        * fractions(1 - (out + bypass) / max(supply, 1e-12))
        * (z["basin"] == "south")
    )
    damage = (
        0.014 + scarcity + 0.013 * z["risk"] * a["heat"] + 0.032 * (1 - a["wet"])
    ) * (1 - 0.75 * protected / site)
    loss = open_habitat * fractions(damage + 0.14 * footprint / site)
    condition = fractions(
        open_habitat
        - loss
        + np.minimum(1, previous[:, :, E] * u["output"][E] / site)
        * 0.55
        * a["wet"]
        * (1 - open_habitat)
    )
    interest = useful[:, :, H]
    heritage = fractions(
        open_culture * (1 - 0.016 - 0.012 * fractions(interest / (z["pop"] * 550000)))
        + 0.044 * fractions(interest / (z["pop"] * 180000))
    )
    care = (
        useful[:, :, C]
        * 660
        * (1 - z["route"] * 0.00025)
        * (1 + 0.07 * z["metro"] * a["rail_open"])
    )
    baseline = fractions(
        a["access"]
        * (0.61 + 0.44 * local + 0.14 * z["pipe"] + 0.035 * z["metro"] * a["rail_open"])
    )
    relief = fractions(
        0.25 * repair
        + 0.20 * fractions(care / (z["pop"] * 4200000))
        + 0.2 * fractions(added / (z["pop"] * 110))
        + 0.15 * fractions(reused / (z["pop"] * 9))
        + 0.1 * fractions(auto / (z["pop"] * 30000))
        + 0.1 * fractions(useful[:, :, S] / (z["pop"] * 1500000))
    )
    reach = baseline + (1 - baseline) * relief
    return {
        "active": active,
        "power": energy,
        "redirected": redirected,
        "supply": added,
        "water": fresh + cooling,
        "reuse": reused,
        "out": out + bypass,
        "energy_ratio": dispatch,
        "water_ratio": np.minimum(wet, ratio(cooling, grid_water)),
        "harvest": harvest,
        "store": store,
        "food": food,
        "earnings": returned,
        "surplus": surplus,
        "care": care,
        "access": reach,
        "habitat": condition,
        "culture": heritage,
        "visits": interest,
        "repair": repair,
        "auto": auto,
        "trained": useful[:, :, L],
        "shade": useful[:, :, S] * z["shade"],
        "protected": protected,
        "land": footprint,
        "freight_ratio": route_ratio,
        "routed": routed,
        "sold": sold,
        "packed": packed,
        "demand_ratio": ratio(local_sold + remote, packed),
    }
