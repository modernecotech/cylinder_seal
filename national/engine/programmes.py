"""Compose funding, maintenance, portfolios and wallets on one national run."""

from copy import copy
from itertools import combinations
from math import fsum, isclose

from engine import wallets
from inputs.transition import require
from model import simulate

TRADE = "Trade and reuse"
MODE = "reserve"


def mix(packages, left, right, pct=50):
    require(
        packages.get(left) and packages.get(right) and left != right,
        "choose two different programmes",
    )
    require(type(pct) is int and 0 < pct < 100, "integer share between 1 and 99 required")
    # Merge overlapping activities into one order, stock and operator account.
    a, b = packages[left], packages[right]
    weights = {
        k: fsum((pct * a.get(k, 0), (100 - pct) * b.get(k, 0))) / 100
        for k in sorted(a.keys() | b.keys())
    }
    require(
        isclose(fsum(weights.values()), 1) and min(weights.values()) > 0, "invalid joint weights"
    )
    return weights


class Programmes:
    """A coherent set of scenario assumptions supplied by the calling study."""

    def __init__(self, spec, renewal, maintenance):
        self.spec = spec
        self.renewal = renewal
        self.maintenance = maintenance
        self.packages = spec["packages"][1:]
        self.rules = renewal["deposit_activity_floors"]
        self.modes = maintenance["policies"]
        self.pairs = {a + " + " + b: (a, b) for a, b in combinations(self.packages, 2)}

    def configure(self, base, name, link=True, pct=50):
        require(type(link) is bool, "invalid freight switch")
        data = copy(base)
        p = base.p
        packages = p["packages"]
        if name in self.pairs:
            packages = packages | {name: mix(packages, *self.pairs[name], pct)}
        else:
            require(name in packages and pct == 50, "unknown package or mix")
        ext = p["extensions"].copy()
        if not link:
            require("freight" in packages[name], "the programme has no freight hub")
            ext["hub_share"] = 0
        data.p = p | {"packages": packages, "extensions": ext}
        return data

    def simulate_policy(self, base, values, name, cap, rule):
        data = copy(base)
        data.p = base.p.copy()
        if cap:
            data.p["programme_limit_m"] = cap
        if self.rules[rule] is not None:
            data.p["deposit_activity_floor"] = self.rules[rule]
        return simulate(
            data,
            name,
            self.renewal["scenario"],
            windows={k: (*self.spec["axes"][k]["years"], v) for k, v in values.items()},
        )

    def run(self, base, settings, package, cap, mode):
        if package == "Continuation":
            require(cap == 0 and mode == "standard", "invalid comparator")
            return self.simulate_policy(base, settings, package, 0, "ordinary")
        require(
            base.p["packages"].get(package) and mode in self.modes and 0 < cap <= 520,
            "unknown policy",
        )
        data = copy(base)
        data.p = base.p.copy()
        if mode != "standard":
            release, workers = self.modes[mode]
            data.p["continuity"] = {
                "release": release,
                "workers": workers,
                "reserve": self.maintenance["reserve_workers"] if mode == "reserve" else 0,
                "deposits_first": mode == "deposits_first",
                "essential": self.maintenance["essential"],
                "rate": self.maintenance["rate"],
            }
        return self.simulate_policy(data, settings, package, cap, "half")

    def household_case(self, base, values, name, rule, limit=130, *, shift=None, share=None):
        require(name in wallets.DESIGN["packages"] and 0 < limit <= 520, "invalid case")
        portfolio = self.configure(base, name) if name in self.pairs else base
        d = wallets.configure(portfolio, rule, shift=shift, share=share)
        cap, mode = (0, "standard") if name == "Continuation" else (limit, MODE)
        return d, self.run(d, values, name, cap, mode)
