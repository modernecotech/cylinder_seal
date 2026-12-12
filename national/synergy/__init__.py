"""Joint programmes compete for a single national allowance and common resources."""

from copy import copy
from itertools import combinations
from math import fsum, isclose
from pathlib import Path

from inputs.transition import require
from renewal.batch import PACKAGES
from upkeep import CAPS

ROOT = Path(__file__).resolve().parent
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


def policies():
    yield "Continuation", 0, True
    for cap in CAPS:
        for name in (*PACKAGES, *PAIRS):
            yield name, cap, True
    for name in (TRADE, *(n for n, components in PAIRS.items() if TRADE in components)):
        yield name, 130, False
