"""Economic choices, dated overrides and activity bundles. No sampling bounds here."""

import json
from math import fsum, isfinite

from inputs.transition import require
from engine.social.anchors import ROOT
from engine.social.catalogue import load

DESIGN = json.loads((ROOT / "design.json").read_bytes())
PROFILES = DESIGN["examples"] | DESIGN["profiles"]
OPTIONS = {
    "delivery": ("bundle", "independent"),
    "allocation": ("need", "market", "community", "universal"),
    "price": ("fixed", "scarcity"),
    "response": ("steady", "participation", "retreat"),
}
FRACTIONS = {
    "public",
    "worker",
    "levy",
    "care",
    "care_budget",
    "hours_choice",
    "automation",
    "access",
    "capacity",
    "maintenance",
    "green",
    "local",
    "initial_habitat",
    "survival",
    "study",
    "enterprise",
    "recreation",
    "social",
}


def resolve(profile, changes=None):
    require(profile in PROFILES, "unknown institutional starting point")
    base = DESIGN["defaults"] | PROFILES[profile]
    changes = {} if changes is None else changes
    require(
        isinstance(changes, dict) and changes.keys() <= base.keys(),
        "unknown policy field",
    )
    p = base | changes
    for k, v in p.items():
        if k in OPTIONS:
            require(v in OPTIONS[k], "unsupported " + k)
        elif k in ("portfolio", "paths"):
            require(isinstance(v, dict), k + " must be an object")
        else:
            require(type(v) in (int, float) and isfinite(v), "expected finite " + k)
            if k == "geography":
                require(abs(v) <= 1, "invalid geographical weight")
            else:
                require(v >= 0 and (k not in FRACTIONS or v <= 1), "invalid " + k)
    require(p["public"] + p["worker"] <= 1, "ownership exceeds the realised surplus")
    require(
        fsum(p[k] for k in ("social", "recreation", "study", "enterprise")) <= 1,
        "free time assigned twice",
    )
    require(p["week"] <= 168 and p["volunteering"] <= 168, "more than a week")
    require(
        all(p[k] > 0 for k in ("formation", "basket", "productivity", "rollout")),
        "positive scales required",
    )
    require(type(p["variant"]) is int and p["variant"] >= 1, "positive variant id")
    return p


def schedule(profile, changes):
    p = resolve(profile, changes)
    knots = p["paths"]
    if not knots:
        return [p] * 25
    by_year = [{} for _ in range(25)]
    for k, path in knots.items():
        require(
            k in p
            and k not in {"paths", "portfolio", "variant", "initial_habitat", *OPTIONS},
            "expected a continuous policy path: " + k,
        )
        require(isinstance(path, list) and path, "missing path knots")
        prev, old = 2026, 0
        for item in path:
            require(isinstance(item, list) and len(item) == 2, "expected [year,value]")
            year, value = item
            require(
                type(year) is int
                and prev < year <= 2051
                and type(value) in (int, float)
                and isfinite(value),
                "invalid path for " + k,
            )
            if prev > 2026:
                for y in range(prev + 1, year):
                    by_year[y - 2027][k] = old + (value - old) * (
                        (y - prev) / (year - prev)
                    )
            by_year[year - 2027][k] = value
            prev, old = year, value
        for y in range(prev + 1, 2052):
            by_year[y - 2027][k] = old
    return [resolve(profile, p | row) for row in by_year]


def bundle(p, catalogue=None):
    """Budget weights within the non-care account. Care has its own quantity target."""
    book = load() if catalogue is None else catalogue
    if p["portfolio"]:
        weights = p["portfolio"]
        require(
            all(
                k in book
                and not book[k]["reference_only"]
                and type(w) in (int, float)
                and isfinite(w)
                and w > 0
                for k, w in weights.items()
            ),
            "invalid service or weight, check city boundary",
        )
        require(
            abs(fsum(weights.values()) - 1) < 1e-9, "portfolio weights must sum to one"
        )
        return [(book[k], w) for k, w in weights.items()]
    candidates = [
        r
        for r in book.values()
        if r["variant"] == p["variant"] and not r["reference_only"]
    ]
    require(bool(candidates), "no executable activities in variant")
    # An existing reference in a slot is omitted, never ordered again.
    return [(r, 1 / len(candidates)) for r in candidates]
