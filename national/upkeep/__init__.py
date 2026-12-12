"""Maintenance study with the previous renewal grid as controls."""

import json
from copy import copy
from pathlib import Path

from inputs.transition import require
from renewal.batch import simulate_policy

ROOT = Path(__file__).resolve().parent
DESIGN = json.loads((ROOT / "design.json").read_bytes())
MODES = DESIGN["policies"]
CAPS = DESIGN["programme_limits_m"]


def run(base, settings, package, cap, mode):
    if package == "Continuation":
        require(cap == 0 and mode == "standard", "invalid comparator")
        return simulate_policy(base, settings, package, 0, "ordinary")
    require(base.p["packages"].get(package) and mode in MODES and 0 < cap <= 520, "unknown policy")
    data = copy(base)
    data.p = base.p.copy()
    if mode != "standard":
        release, workers = MODES[mode]
        data.p["continuity"] = {
            "release": release,
            "workers": workers,
            "reserve": DESIGN["reserve_workers"] if mode == "reserve" else 0,
            "deposits_first": mode == "deposits_first",
            "essential": DESIGN["essential"],
            "rate": DESIGN["rate"],
        }
    return simulate_policy(data, settings, package, cap, "half")
