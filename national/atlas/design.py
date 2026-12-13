"""Translate institution choices into explicit locations, delivery dates and financing."""

import json
from functools import lru_cache

from engine.geography.register import DEFAULT, IDS, PLANS, ROOT
from inputs.transition import require
from engine.social.policy import resolve

SCENES = ("restore", "industry", "knowledge", "automation", "combined", "conserve")
LABELS = {
    "north": "food",
    "port": "repair",
    "river": "restore",
    "metro": "care",
    "central": "grid",
}


@lru_cache(maxsize=1)
def book():
    return json.loads((ROOT.parent / "society/designs.json").read_bytes())


def instruction(identifier, p=DEFAULT):
    """Fixed paths use matched terms. Exploratory pathways inherit society design IDs."""
    if identifier in PLANS:
        path = identifier
        profile = "shared" if path == "automation" else "mixed"
        pace = 0
        finance = p["loan_share"]
        ownership = (
            p["ownership"] if path != "automation" else p["automation_ownership"]
        )
        technology = p["automation_access"]
        geography = 0
        mix = {k: 1 for k in IDS}
        preference = p["participation"]
    else:
        require(identifier in book(), "unknown path or design")
        profile, changes = book()[identifier]
        policy = resolve(profile, changes)
        number = int(identifier.split("-")[-1])
        path = SCENES[number % len(SCENES)]
        pace = round((policy["rollout"] - 9) / 4)
        finance = p["loan_share"] * (1 - policy["public"] * 0.5)
        ownership = policy["public"] + policy["worker"]
        technology = policy["automation"] * policy["access"]
        geography = policy["geography"]
        preference = p["participation"] * (0.6 + 0.4 * policy["capacity"])
        mix = {
            "care": 0.6 + policy["care"],
            "learn": 0.5 + policy["access"],
            "restore": 0.6 + 2 * policy["green"],
            "conserve": 0.5 + 2 * policy["green"],
            "grid": 0.6 + policy["capacity"],
            "automation": 0.5 + technology,
            "repair": 0.5 + policy["local"],
            "shade": 0.5 + policy["volunteering"] / 3,
            "maintain": 0.5 + policy["maintenance"],
            "food": 0.8 + 0.05 * policy["variant"],
            "water": 0.8 + policy["levy"],
            "heritage": 0.6 + policy["local"],
        }
    chosen = list(PLANS[path])
    for k in p["starts"]:
        if k not in chosen:
            chosen.append(k)
    begin = {}
    weight = {}
    for i, k in enumerate(chosen):
        phase = 3 * i // len(chosen)
        earliest = [p["start"], p["first"] + 1, p["second"] + 1][phase]
        begin[k] = p["starts"].get(
            k, min(p["end"], max(p["start"], earliest + (pace if phase else 0)))
        )
        weight[k] = p["priorities"].get(k, mix[k] * (1.45 - i / len(chosen)))
    return {
        "design": identifier,
        "profile": profile,
        "path": path,
        "start": begin,
        "weight": weight,
        "loan": finance,
        "shared": ownership,
        "tech": technology,
        "geo": geography,
        "willing": preference,
    }
