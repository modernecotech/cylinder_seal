"""Annual observations, intervention profiles and inherited Iraq accounts."""

import json
from functools import lru_cache
from math import isfinite

from engine import NATIONAL
from engine.contracts.base import make
from inputs.transition import require

ROOT = NATIONAL / "adaptive"
WORLDS = json.loads((ROOT / "worlds.json").read_bytes())
PLANS = json.loads((ROOT / "plans.json").read_bytes())
FUTURES = WORLDS["events"]
PROFILES = PLANS["plans"]
YEARS = range(2027, 2052)


def number(k, v):
    require(
        type(v) in (int, float) and isfinite(v) and v >= 0,
        "expected finite non-negative value for " + k,
    )


def policy(key, change=None):
    require(key in PROFILES, "unknown starting policy")
    defaults = PLANS["defaults"]
    require(
        isinstance(change, dict) or change is None, "policy changes must be an object"
    )
    p = defaults | PROFILES[key] | (change or {})
    require(p.keys() == defaults.keys(), "unknown policy field")
    for k, v in p.items():
        if k == "strategy":
            require(
                v in ("imports", "repair", "selective", "broad", "adaptive"),
                "unknown procurement strategy",
            )
        elif k == "energy":
            require(
                v in ("none", "grid", "firm", "flexible"),
                "unknown electricity strategy",
            )
        elif k == "programme_first":
            require(type(v) is bool, "expected boolean priority")
        else:
            number(k, v)
            if k in (
                "margin",
                "ownership",
                "autonomy",
                "exposure",
                "interruption",
                "dependent",
                "power_share",
                "water_share",
            ):
                require(v <= 1, "fraction exceeds one for " + k)
            if k in ("hurdle", "energy_hurdle"):
                require(v > 0, "positive price comparison")
    return p


def path(key, changes=None):
    require(key in FUTURES, "unknown external future")
    require(
        isinstance(changes, dict) or changes is None,
        "use an object keyed by event years",
    )
    knots = FUTURES[key].copy()
    for y, fields in (changes or {}).items():
        require(
            isinstance(fields, dict) and y in {str(y) for y in YEARS}, "invalid event"
        )
        knots[y] = knots.get(y, {}) | fields
    require(all(y in {str(y) for y in YEARS} for y in knots), "outside study horizon")
    obs = WORLDS["defaults"]
    result = []
    for year in YEARS:
        obs = obs | knots.get(str(year), {})
        require(obs.keys() == WORLDS["defaults"].keys(), "unknown external field")
        for k, v in obs.items():
            if k in ("domestic", "foreign"):
                require(type(v) is bool, "availability must be boolean")
                continue
            number(k, v)
            if k in ("chips", "software", "parts"):
                require(v <= 1, "fraction exceeds one for " + k)
            if k not in (
                "oil",
                "parts",
                "chips",
                "software",
                "inflow",
                "quality",
                "generation",
            ):
                require(v > 0, "positive multiplier required for " + k)
        result.append(dict(year=year, **obs))
    return result


def environment(key, changes=None):
    worlds = path(key, changes)
    # A dated step is not a forecast known in advance. Supply annual knots to
    # the inherited interpolating scheduler to avoid any pre-event movement.
    env = make(
        "central",
        {
            k: [[w["year"], w[k]] for w in worlds]
            for k in ("oil", "heat", "cost", "inflow", "generation")
        },
    )
    env.future = key
    env.observations = worlds
    return env


@lru_cache(maxsize=12)
def common(key):
    return environment(key)
