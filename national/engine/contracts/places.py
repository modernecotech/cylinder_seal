"""Annual service and habitat effects of funded, commissioned, supplied blocks."""

import csv
import json
from math import isfinite

from engine import NATIONAL
from engine.geography import production
from inputs.habitat import restore
from inputs.transition import require

ROOT = NATIONAL / "coupled"
PROFILE = json.loads((ROOT / "sites.json").read_bytes())
TERMS = PROFILE["terms"]
SITES = PROFILE["sites"]
PILOTS = ("Baghdad", "Nineveh", "Dhi Qar")
FIELDS = [
    "care_places",
    "care_h",
    "travel_saved_h",
    "harvest_t",
    "milled_t",
    "food_t",
    "food_value_m",
    "haul_m",
    "healthy_ha",
    "treated_ha",
    "established_ha",
    "pending_ha",
    "degraded_ha",
    "loss_ha",
    "failure_ha",
    "unused_ha",
    "seasonal_mm3",
    "connectivity_pct",
    "maintained",
    "backlog",
    "participants",
]


def _anchors():
    """Read the same survey estimates, route assumption and boundary as the atlas."""
    crop = production.load()["Nineveh"]
    with (ROOT.parent / "inputs/governorates.csv").open(encoding="utf-8") as stream:
        road = next(r for r in csv.DictReader(stream) if r["area"] == "Nineveh")
    sites = json.loads((ROOT.parent / "atlas/sites.json").read_bytes())
    ramsar = SITES["Dhi Qar"]["evidence"]["ramsar_id"]
    marsh = next(w for w in sites["wetlands"] if w["id"] == ramsar)
    require("Dhi Qar" in marsh["areas"], "Hammar boundary mismatch")
    return crop, float(road["road_km"]), float(marsh["ha"])


CROP, ROAD_KM, MARSH_HA = _anchors()


def _culture(plan, state, units):
    """Unfinished work remains due. Count visits linked to completed maintenance."""
    opening = plan["opening_jobs"] if state is None else state["backlog"]
    due = opening + plan["due_per_year"]
    done = min(due, units * plan["jobs_per_block"])
    return {
        "maintained": done,
        "backlog": due - done,
        "participants": done * plan["visits_per_job"],
    }


def _care(plan, units, rail_open):
    places = units * plan["places"]
    days = places * plan["days"]
    linked = days * plan["linked_share"] * rail_open
    return {
        "care_places": places,
        "care_h": days * plan["daily_hours"],
        "travel_saved_h": linked * plan["round_trip_saving_min"] / 60,
    }


def _mill(plan, units, irrigation, inflow, heat, cost):
    irrigated = CROP["wheat_irrigated_t"] * irrigation ** plan["irrigation_power"]
    rainfed = CROP["wheat_rainfed_t"] * min(1, inflow)
    harvest = (irrigated + rainfed) / max(1, heat) ** plan["heat_power"]
    handled = min(units * plan["capacity_t"], harvest * plan["contract_share"])
    saved = handled * (plan["loss_before"] - plan["loss_after"])
    # The rest of the crop would have moved anyway. Charge only additional haul.
    haul = (
        saved * plan["remote_share"] * ROAD_KM * plan["haul_usd_per_tkm"] * cost / 1e6
    )
    return {
        "harvest_t": harvest,
        "milled_t": handled,
        "food_t": saved,
        "haul_m": haul,
        "food_value_m": saved * plan["value_usd_per_t"] / 1e6 - haul,
    }


def _marsh(plan, state, units, inflow, heat, survival, pressure):
    # Only the fraction arriving in suitable wet conditions supports treatment.
    wet = min(1, inflow / max(1, heat))
    healthy = (
        MARSH_HA * plan["opening_healthy_share"]
        if state is None
        else state["healthy_ha"]
    )
    pending = 0 if state is None else state["pending_ha"]
    stock = restore(
        MARSH_HA,
        healthy,
        pending,
        units * plan["treatment_ha"] * wet,
        pressure,
        survival * wet,
    )
    return {
        "healthy_ha": stock["healthy_ha"],
        "treated_ha": stock["pending_ha"],
        "established_ha": stock["established_ha"],
        "pending_ha": stock["pending_ha"],
        "degraded_ha": stock["degraded_ha"],
        "loss_ha": stock["loss_ha"],
        "failure_ha": stock["failed_ha"],
        "unused_ha": stock["unused_ha"],
        "seasonal_mm3": units * TERMS["Dhi Qar"]["water"] * wet,
        "connectivity_pct": 100 * (stock["healthy_ha"] / MARSH_HA) * wet,
    }


def _valid(value):
    return type(value) in (int, float) and isfinite(value) and value >= 0


def update(
    area,
    state,
    *,
    year,
    units,
    heat,
    irrigation,
    inflow,
    reliability,
    rail_open,
    cost,
    survival,
    pressure,
):
    """Return a new site-year record. Pass None for the first year, then the prior record.

    The caller already settled national reliability, project power, workforce and
    fresh water in units. No further purchase or national reliability haircut here.
    """
    require(area in PILOTS, "unknown pilot")
    require(type(year) is int, "invalid year")
    require(all(map(_valid, (units, heat, inflow, cost))), "invalid scale")
    rates = (irrigation, reliability, rail_open, survival, pressure)
    require(all(_valid(r) and r <= 1 for r in rates), "invalid rate")
    site_id = PILOTS.index(area) + 1
    if state is not None:
        require(
            state.get("site_id") == site_id
            and state.get("season") == year - 1
            and _valid(state.get("backlog")),
            "expected last year's state for this pilot",
        )
    plan = SITES[area]["assumed"]
    out = dict.fromkeys(FIELDS, 0.0)
    if "culture" in plan:
        out.update(_culture(plan["culture"], state, units))
    if area == "Baghdad":
        out.update(_care(plan, units, rail_open))
    elif area == "Nineveh":
        out.update(_mill(plan, units, irrigation, inflow, heat, cost))
    else:
        out.update(_marsh(plan, state, units, inflow, heat, survival, pressure))
    out.update(season=year, site_id=site_id)
    require(all(isfinite(x) for x in out.values()), "site result overflow")
    return {k: float(v) for k, v in out.items()}
