"""Scenario inputs shared by the domestic accounts, settlement model and reader."""

import csv
import json
from math import isfinite
from pathlib import Path
from types import SimpleNamespace

DATA = Path(__file__).with_name("data")


def read(name):
    return json.loads((DATA / (name + ".json")).read_bytes())


DESIGN = read("design")
PATHS = DESIGN["paths"]
OPEN = SimpleNamespace(**DESIGN["opening"])
POP = DESIGN["population"]
N = POP["end"] - POP["start"]
HH = POP["census"] / POP["households"]
WORKS = read("construction")
FORMATS = read("activities")
PRODUCTS = read("products")
with (DATA / "Iraq_Resource_Atlas.csv").open(encoding="utf-8-sig", newline="") as file:
    ATLAS = list(csv.DictReader(file))


def check(value, name, lo=0, hi=float("inf"), *, integer=False):
    if (
        type(value) not in (int, float)
        or not isfinite(value)
        or not lo <= value <= hi
        or (integer and int(value) != value)
    ):
        raise ValueError(f"Invalid {name} ({lo} to {hi})")
    return int(value) if integer else value


def settings(path="fall1", package="build", changes=None):
    packages = {"build": {}} | DESIGN["packages"]
    if path not in PATHS or package not in packages:
        raise ValueError("Unknown population or investment case")
    if changes is None:
        changes = {}
    if not isinstance(changes, dict) or changes.keys() - DESIGN["controls"].keys():
        raise ValueError("Unknown national controls")
    terms = (
        DESIGN["build"]
        | packages[package]
        | {k: v for k, v in PATHS[path].items() if k != "label"}
        | changes
    )
    for k, v in terms.items():
        f = DESIGN["controls"][k]
        terms[k] = check(
            v,
            k,
            f["min"],
            f.get("max", float("inf")),
            integer=k
            in (
                "lag",
                "delay",
                "lead",
                "flow",
                "resize",
                "resizeServices",
                "halt",
                "rank",
                "open",
                "small",
                "space",
                "access",
            ),
        )
    return SimpleNamespace(**terms)


def mix(a, b, r):
    return a + (b - a) * r


def counts(p, t):
    return (
        POP["births"] * (1 + p.birthChange / 100) ** t,
        POP["deaths"] * (1 + p.deathChange / 100) ** t,
        p.migration * 1000,
    )


# WPP 2024 medium, million people, under-15 and 65+ shares. The separate
# Iraq census sensitivity changes only the final total. See HANDOVER.md.
PROJECTIONS = {"wpp2024": 71.928750, "iraq2050": 73.77}


def projection(p, t, age_shares=(0, 0)):
    anchors = (
        (0, OPEN.pop, *age_shares),
        (4, 51.937208, .329, .040),
        (14, 62.223211, .301, .057),
        (24, PROJECTIONS[p.projection], .274, .074),
    )
    for start, end in zip(anchors, anchors[1:]):
        # Construction can look beyond 2050. Extend the last slope for planning only.
        if start[0] <= t <= end[0] or (t > N and end[0] == N):
            fraction = (t - start[0]) / (end[0] - start[0])
            return tuple(mix(a, b, fraction) for a, b in zip(start[1:], end[1:], strict=True))
    raise ValueError("Year outside dated projections")


def population(p, t):
    """People in millions. 2024 counts are proxies at the synthetic 2026 opening."""
    if getattr(p, "projection", None):
        return projection(p, t)[0]
    if not p.flow:
        return OPEN.pop * (p.pop / OPEN.pop) ** (t / N)
    pop = OPEN.pop
    for j in range(1, t + 1):
        births, deaths, migration = counts(p, j)
        pop += births / 1e6 - deaths / 1e6 + migration / 1e6
    return pop


def residents(p, t):
    pop = population(p, t)
    size = mix(HH, p.size, min(1, t / N))
    births, deaths, migration = counts(p, t) if p.flow and t else (None,) * 3
    return dict(
        year=POP["start"] + t,
        residents_m=pop,
        household_size=size,
        households_m=pop / size,
        births_proxy=births,
        deaths_proxy=deaths,
        net_migration=migration,
    )


def cohorts(p, opening_ages):
    """Roll broad age groups forward, keeping the specified national total.

    Preserve the existing model's age transition and relative mortality weights.
    Endpoints specify no events. Use the common constant-birth mix as a
    composition sensitivity, scaled to each total. Never report it as events.
    """
    ages = [x * OPEN.pop * 1e6 / sum(opening_ages) for x in opening_ages]
    path = {}
    for t in range(1, N + 1):
        row = residents(p, t)
        if getattr(p, "projection", None):
            fractions = tuple(opening_ages[i] / sum(opening_ages) for i in (0, 2))
            pop, child, older = projection(p, t, fractions)
            actual = [pop * 1e6 * v for v in (child, 1 - child - older, older)]
            path[row["year"]] = row | dict(ages=actual, residual=sum(actual) - pop * 1e6)
            continue
        base = sum(ages)
        young, working, old = ages
        ages = [young - young / 15, working + young / 15 - working / 50, old + working / 50]
        b, d, m = counts(p, t) if p.flow else counts(settings("constant"), t)
        weights = [young * 0.001, working * 0.002, old * 0.055]
        ages = [v - d * w / sum(weights) for v, w in zip(ages, weights)]
        ages[0] += b
        ages[1] += m
        target = row["residents_m"] * 1e6
        actual = [v * target / sum(ages) for v in ages] if not p.flow else ages
        residual = sum(actual) - (base + b - d + m if p.flow else target)
        if min(actual) < 0 or abs(sum(actual) - target) > 1e-5 or abs(residual) > 1e-5:
            raise ValueError("Inconsistent demographic accounts")
        path[row["year"]] = row | dict(ages=actual, residual=residual)
    return path
