"""The same Iraqi national baseline under alternative task and ownership rules."""

import json
from functools import lru_cache
from math import isclose, isfinite
from pathlib import Path
from engine.technology.scenarios import path, policy
from engine.contracts.base import make, settings
from inputs.transition import require
from engine.technology import innovation
from transition import tasks

ROOT = Path(__file__).parent
SPEC = json.loads((ROOT / "settings.json").read_text())
DEFAULTS = SPEC["defaults"]
LABELS = SPEC["labels"]
FUTURES = SPEC["futures"]


def configuration(level="near", owner="citizen", research="partner", changes=None):
    require(owner in SPEC["policies"], "unknown policy")
    if changes is None:
        changes = {}
    require(
        isinstance(changes, dict) and not changes.keys() - DEFAULTS.keys(),
        "unknown settings",
    )
    p = DEFAULTS | SPEC["policies"][owner] | changes
    for k, v in p.items():
        if type(DEFAULTS[k]) is dict:
            require(isinstance(v, dict), "expected object for " + k)
            continue
        require(type(v) in (int, float) and isfinite(v) and v >= 0, "invalid " + k)
        if k not in (
            "year_hours",
            "phase_years",
            "bridge_years",
            "basket",
            "overlap",
            "rate",
            "security_response",
        ) and not k.endswith(("_m", "_gwh")):
            require(v <= 1, "invalid fraction " + k)
    for k in ("phase_years", "bridge_years"):
        require(type(p[k]) is int and p[k] >= 1, k + " requires positive whole years")
    require(p["protect_first"] in (0, 1), "protect_first must be zero or one")
    require(p["hold"] in (0, 1), "hold must be zero or one")
    require(
        type(p["overlap"]) is int and p["basket"] > 0 and p["year_hours"] > 0,
        "need whole years, positive basket and hours",
    )
    require(
        isclose(
            sum(p[k] for k in ("mutual", "private", "universal", "local")),
            1,
            abs_tol=1e-12,
            rel_tol=0,
        ),
        "ownership must sum to one",
    )
    require(
        p["study"] + p["creative"] + p["volunteer"] <= 1,
        "discretionary time overallocated",
    )
    shared = {k: p[k] for k in ("budget_m", "service_m", "power_share", "water_share")}
    tech = policy(
        "adaptive", shared | {"equipment_gwh": p["equipment_gwh"]} | p["contracts"]
    )
    core = settings(
        "linked",
        shared
        | {k: p[k] for k in ("credit_m", "rate", "loan_share", "basket")}
        | p["regional"],
    )
    require(
        all(tech[k] == core[k] == p[k] for k in shared), "inconsistent shared budgets"
    )
    require(
        not p["regional"].keys()
        & {"automation", "basket", "credit_m", "rate", "loan_share"},
        "use top-level options, not legacy leases",
    )
    core["automation"] = 0
    tech["innovation"] = innovation.profile(research, p["innovation"])
    return p, core, tech, tasks.profile(level, p["tasks"])


@lru_cache(maxsize=24)
def environment(future, events="{}", national="{}"):
    require(future in FUTURES, "unknown future")
    worlds = path("normal" if future == "growth" else future, json.loads(events))
    paths = {
        k: [[w["year"], w[k]] for w in worlds]
        for k in ("oil", "heat", "cost", "inflow", "generation")
    }
    if future == "growth":
        paths.update(birth=0.035, migration=0.003)
    extra = json.loads(national)
    require(not extra.keys() & set(paths), "conflicting national driver")
    env = make("central", paths | extra)
    env.future = future
    env.observations = worlds
    return env
