"""EcoCollect national resource screen. USD m, GWh, million m³ and tonnes."""

from math import fsum

PRODUCTS = {"roof": "repaired insulated cool roof", "pet": "PET maintained shade", "hdpe": "HDPE shade"}


def cooling(t, product, zone, building):
    c = dict(zip(t["cooling_columns"], t["cooling"][product], strict=True))
    exposed = product in (
        "mineral roof",
        "repaired insulated cool roof",
        "PET maintained shade",
        "HDPE shade",
    )
    factor = t["zones"][zone] * (1 - t["dust_loss"] * exposed)
    # The shade alternatives represent outdoor space, not a whole cooled building.
    if product in (
        "mineral roof",
        "insulation",
        "repaired insulated cool roof",
        "efficient HVAC and ventilation",
    ):
        factor *= t["buildings"][building]
    avoided = c["avoided_kwh_m2_y"] * factor
    life = c["life_y"]
    bill = avoided * (1 - t["generator_share"]) * t["grid_usd_kwh"]
    fuel = avoided * t["generator_share"] * t["generator_usd_kwh"]
    cost = c["usd_m2"] * (1 + c["annual_upkeep"] * life)
    return dict(
        product=product,
        zone=zone,
        building=building,
        **c,
        net_kwh_m2_y=avoided,
        outage_comfort_h_y=c["comfort_h_y"]
        * factor
        * (0 if product == "efficient HVAC and ventilation" else 0.25),
        peak_w_m2=avoided / 1.4,
        extra_usable_h_y=c["comfort_h_y"] * factor,
        grid_bill_usd_m2_y=bill,
        generator_usd_m2_y=fuel,
        treasury_cash_usd=0,
        lifetime_usd_m2=cost,
        usd_per_usable_m2_h=cost / (c["comfort_h_y"] * factor * life),
        net_kgco2e_m2=c["embodied_kgco2e_m2"] - life * avoided * t["grid_kgco2e_kwh"],
    )


def storage(t, name):
    s = dict(zip(t["storage_columns"], t["storage"][name], strict=True))
    r = t["discount"]
    pv = sum((1 + r) ** -y for y in range(1, s["life_y"] + 1))
    delivered = s["cycles_y"] * s["roundtrip"] * s["hot_availability"]
    cost = (
        s["usd_kwh"] * (1 + pv * s["annual_upkeep"])
        + pv * delivered * t["charge_usd_kwh"] / s["roundtrip"]
    )
    return dict(
        path=name,
        **s,
        service="cooling" if name.startswith("thermal") else "electricity",
        useful_kwh_y=delivered,
        usd_per_useful_kwh=cost / (pv * delivered),
        fx_usd_kwh=s["import_share"] * s["usd_kwh"],
    )


def catalogue(t):
    return (
        [cooling(t, p, z, b) for p in t["cooling"] for z in t["zones"] for b in t["buildings"]],
        [storage(t, p) for p in t["storage"]],
    )


def recipe(t, base, route, age, heat):
    x = base.copy()
    k = x["id"]
    x.update(charge=0, discharge=0, path=k, eligible=True, comfort=0, feed=0)
    if k in PRODUCTS:
        p = PRODUCTS[k]
        c = cooling(t, p, "central", "home")
        area = 1e6 / c["usd_m2"]
        x.update(
            path=p,
            units_m=area,
            gwh_m=-area * c["net_kwh_m2_y"] * heat / 1e6,
            comfort=area * c["extra_usable_h_y"] * heat,
            water_m3_m=area * c["wash_l_m2_y"] / 1000,
            mass_t_m=area * c["kg_m2"] / 1000,
            life_y=c["life_y"],
            recovery=c["recovery"],
            import_share=c["import_share"],
            upkeep_share=c["annual_upkeep"],
        )
        if k != "roof":
            x["feed"] = x["mass_t_m"] / t["yield"]
    if k == "battery":
        if route == "least cost":
            options = [storage(t, name) for name in t["storage"]]
            eligible = [
                b
                for b in options
                if b["service"] == "electricity" and b["qualified"] and age >= b["qualification_y"]
            ]
            route = min(eligible, key=lambda b: b["usd_per_useful_kwh"])["path"]
        if route == "staged":
            route = (
                "sodium local service"
                if age < 4
                else ("sodium pack assembly" if age < 6 else "local housings")
            )
        b = storage(t, route)
        capacity = 1e6 / b["usd_kwh"]
        discharge = capacity * b["useful_kwh_y"] / 1e6
        x.update(
            path=route,
            units_m=capacity,
            life_y=b["life_y"],
            import_share=b["import_share"],
            upkeep_share=b["annual_upkeep"],
            charge=discharge / b["roundtrip"],
            discharge=discharge,
            eligible=b["qualified"] and age >= b["qualification_y"] and b["service"] == "electricity",
        )
    return x


def month(t, a, pop, growth, heat, season, drought, city, effects):
    """One aggregate monthly peak/off-peak cycle. No energy crosses month boundaries."""
    w = a["water"]
    env = t["environment_km3"] * 1000 / 12
    supply = w["renewable_km3"] * drought * 1000 / 12
    release = min(env, supply)
    accessible = min(supply - release, t["abstraction_cap_km3"] * 1000 / 12)
    reuse = (w["reuse_km3"] * 1000 + effects["reuse"]) / 12
    municipal = max(0, w["municipal_km3"] * pop * 1000 - effects["leaks"]) / 12
    process = (
        w["industry_km3"] * 1000 / 12 + (effects["wash"] + city["district_freshwater_m3"] / 1e6) / 12
    )
    farm = max(
        0, (w["agriculture_km3"] * 1000 - effects["water_saved"] + effects["leaks"]) * season / 12
    )
    demand = municipal + process + farm
    served = min(demand, accessible + reuse)
    withdrawal = max(0, served - reuse)
    farm_served = max(0, served - municipal - process)
    crop_ratio = min(1, farm_served / farm) if farm else 1
    returns = served * t["return_share"]
    consumption = served - returns
    spill = supply - release - withdrawal
    e = a["energy"]
    domestic = (e["federal_2023_twh"] + t["kri_twh"]) * 1000 * growth / 12
    imports = e["imports_2023_twh"] * 1000 / 12
    domestic += effects["gas"] / 12
    loss = (domestic + imports) * max(0, t["grid_loss"] - effects["loss_cut"])
    solar = effects["solar"] * season / 12
    grid = domestic + imports - loss + solar
    load = t["load_twh_y"] * 1000 * pop * (0.72 + 0.28 * heat) / 12
    rail = city["rail_annual_grid_gwh"] / 12
    host = city["city_records_host_kwh"] / 12e6
    avoided = effects["saving"] * heat / 12
    load += rail + host + (effects["process"] + effects["ai"]) / 12 - avoided
    # A limited share of generation cannot serve the coincident peak without storage.
    offpeak = min(grid, t["offpeak_gwh_y"] / 12)
    charge = min(offpeak, effects["charge"] / 12)
    discharge = charge * effects["discharge"] / effects["charge"] if charge else 0
    delivered = min(load, grid - offpeak + discharge)
    curtailed = grid - charge + discharge - delivered
    return {
        "fresh_mm3": supply,
        "eco_mm3": release,
        "eco_gap_mm3": env - release,
        "withdrawn_mm3": withdrawal,
        "reused_mm3": reuse,
        "consumed_mm3": consumption,
        "returns_mm3": returns,
        "spill_mm3": spill,
        "water_need_mm3": demand,
        "water_short_mm3": demand - served,
        "farm_mm3": farm_served,
        "water_stress": (demand - reuse) / max(1e-9, accessible),
        "crop_ratio": crop_ratio,
        "process_water_ratio": min(1, max(0, served - municipal) / process) if process else 1,
        "water_residual": fsum([supply, reuse, -release, -spill, -consumption, -returns]),
        "generation_gwh": domestic,
        "power_imports_gwh": imports,
        "solar_gwh": solar,
        "network_loss_gwh": loss,
        "load_gwh": load,
        "rail_gwh": rail,
        "host_gwh": host,
        "avoided_gwh": avoided,
        "charge_gwh": charge,
        "discharge_gwh": discharge,
        "storage_loss_gwh": charge - discharge,
        "served_gwh": delivered,
        "unserved_gwh": load - delivered,
        "curtailed_gwh": curtailed,
        "energy_residual": fsum(
            [domestic, imports, solar, discharge, -loss, -charge, -curtailed, -delivered]
        ),
    }


def allocate(t, balance, requests, computing):
    """Reserve monthly grid energy for clinics, public services, pumping, rail and hosting.

    The residual is shared with ordinary demand. Priority tiers buy their
    stated share before the rest of the load is rationed proportionally.
    """
    essential = balance["load_gwh"] * t["essential_fraction"] + (
        balance["rail_gwh"] + balance["host_gwh"]
    ) * (1 - t["essential_fraction"])
    available = balance["served_gwh"]
    first = min(essential, available)
    spare = available - first
    loads = dict(requests, computing=computing, ordinary=balance["load_gwh"] - essential)
    if any(v < 0 for v in loads.values()):
        raise ValueError("Negative power request")
    floors = {k: v * t["priority"].get(k, 0) for k, v in loads.items()}
    floor = sum(floors.values())
    protected = min(1, spare / floor) if floor else 1
    remaining = sum(loads.values()) - floor
    ratio = min(1, max(0, spare - floor) / remaining) if remaining else 0
    served = {k: floors[k] * protected + (v - floors[k]) * ratio for k, v in loads.items()}
    if sum(served.values()) + first > available + 1e-6:
        raise ValueError("Over-allocated grid")
    return {k: served[k] / v if v else 1 for k, v in loads.items()} | {
        "essential": first / essential if essential else 1,
        "essential_gwh": first,
        "allocated_gwh": first + sum(served.values()) - served["ordinary"],
    }


def recovery(t, polymer, retired, collection, buyer, power):
    """One batch in tonnes. Reprocessing is limited by purchases of the same resin."""
    if min(retired, buyer) < 0 or not 0 <= collection <= 1 or not 0 <= power <= 1:
        raise ValueError("Invalid return batch")
    quality = t["resin_quality"].get(polymer, 0)
    accepted = retired * collection * quality
    processed = min(accepted * power, buyer / t["yield"])
    substitute = processed * t["yield"]
    return dict(
        retired_t=retired,
        qualified_t=accepted,
        processed_t=processed,
        substitute_t=substitute,
        reject_t=retired - substitute,
        cost_m=(retired * t["takeback_usd_t"] + processed * t["process_usd_t"]) / 1e6,
        wash_mm3=processed * t["recovery_water_m3_t"] / 1e6,
        power_gwh=processed * t["recovery_kwh_t"] / 1e6,
    )
