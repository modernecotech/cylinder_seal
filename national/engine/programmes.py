"""Compose funding, maintenance, portfolios and wallets on one national run."""

import json
from copy import copy
from itertools import combinations
from math import fsum, isclose

from engine import NATIONAL, wallets
from inputs.transition import require
from model import simulate

SPEC = json.loads((NATIONAL / "sweep/design.json").read_bytes())
RENEWAL = json.loads((NATIONAL / "renewal/design.json").read_bytes())
MAINTENANCE = json.loads((NATIONAL / "upkeep/design.json").read_bytes())
PACKAGES = SPEC["packages"][1:]
RULES = RENEWAL["deposit_activity_floors"]
MODES = MAINTENANCE["policies"]
CAPS = MAINTENANCE["programme_limits_m"]
PAIRS = {a + " + " + b: (a, b) for a, b in combinations(PACKAGES, 2)}
TRADE = "Trade and reuse"
MODE = "reserve"


def mix(packages, left, right, pct=50):
    require(left in PACKAGES and right in PACKAGES and left != right, "choose two different programmes")
    require(type(pct) is int and 0 < pct < 100, "integer share between 1 and 99 required")
    # Merge overlapping activities into one order, stock and operator account.
    a, b = packages[left], packages[right]
    weights = {
        k: fsum((pct * a.get(k, 0), (100 - pct) * b.get(k, 0))) / 100
        for k in sorted(a.keys() | b.keys())
    }
    require(isclose(fsum(weights.values()), 1) and min(weights.values()) > 0, "invalid joint weights")
    return weights


def configure(base, name, link=True, pct=50):
    require(type(link) is bool, "invalid freight switch")
    data = copy(base)
    p = base.p
    packages = p["packages"]
    if name in PAIRS:
        packages = packages | {name: mix(packages, *PAIRS[name], pct)}
    else:
        require(name in packages and pct == 50, "unknown package or mix")
    ext = p["extensions"].copy()
    if not link:
        require("freight" in packages[name], "the programme has no freight hub")
        ext["hub_share"] = 0
    data.p = p | {"packages": packages, "extensions": ext}
    return data


def simulate_policy(base, values, name, cap, rule):
    data = copy(base)
    data.p = base.p.copy()
    if cap:
        data.p["programme_limit_m"] = cap
    if RULES[rule] is not None:
        data.p["deposit_activity_floor"] = RULES[rule]
    return simulate(
        data,
        name,
        RENEWAL["scenario"],
        windows={k: (*SPEC["axes"][k]["years"], v) for k, v in values.items()},
    )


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
            "reserve": MAINTENANCE["reserve_workers"] if mode == "reserve" else 0,
            "deposits_first": mode == "deposits_first",
            "essential": MAINTENANCE["essential"],
            "rate": MAINTENANCE["rate"],
        }
    return simulate_policy(data, settings, package, cap, "half")


def household_case(base, values, name, rule, limit=130, *, shift=None, share=None):
    require(name in wallets.DESIGN["packages"] and 0 < limit <= 520, "invalid case")
    portfolio = configure(base, name) if name in PAIRS else base
    d = wallets.configure(portfolio, rule, shift=shift, share=share)
    cap, mode = (0, "standard") if name == "Continuation" else (limit, MODE)
    return d, run(d, values, name, cap, mode)
