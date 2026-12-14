"""Joint national comparisons for the two public books. Run from the project root."""

import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "national"))
from iraq import run
from iraq.life.catalogue import population, settings

PATHS = ("flat", "departures", "recent", "fall1", "constant", "medium")
OIL = ("reference", "oil-price", "oil-volume")
ELIGIBLE = (0, 32, 80)
FUNDING = ("fixed", "limited")
FIELDS = [
    "year",
    "population",
    "workforce",
    "employment",
    "unemployment",
    "low_real",
    "service_paid_m",
    "service_target_m",
    "service_unfunded_m",
    "arrears",
    "reliability",
    "revenue",
    "debt",
    "reserves",
    "exports",
    "ai_users",
    "ai_displaced",
    "ai_shorter",
    "ai_cost",
    "ai_profit",
    "ai_net_profit",
    "distribution_usd",
    "denied_m",
    "active_capital_m",
    "price_index",
    "low_cash",
    "low_basket",
    "committed",
    "lapsed",
]


def trial(case):
    path, oil, eligible, rights = case
    p = settings(path)
    accounts = run(
        "integrated",
        oil,
        rights=rights,
        ownership=0,
        automation=eligible / 100,
        population=p,
    )
    rows = [{k: r[k] for k in FIELDS} for r in accounts["annual"]]
    assert len(rows) == 24
    for step, row in enumerate(rows, 1):
        assert row["year"] == 2026 + step and isclose(
            row["population"], population(p, step) * 1e6
        )
        assert isclose(
            row["service_unfunded_m"],
            max(0, row["service_target_m"] - row["service_paid_m"]),
            abs_tol=1e-6,
        )
        assert row["employment"] <= row["workforce"] + 1e-5
        if not eligible:
            assert row["ai_displaced"] == row["ai_users"] == 0
        tasks = [x for x in accounts["tasks"] if x["year"] == row["year"]]
        row["net_time"] = sum(t["net_fte"] for t in tasks)
        row["entry"] = sum(t["lost_entry_roles"] for t in tasks)
        assert isclose(row["net_time"] * 0.12, row["ai_displaced"], abs_tol=1e-6)
    return ("/".join(map(str, case)), rows)


def comparisons():
    cases = list(product(PATHS, OIL, ELIGIBLE, FUNDING))
    with ProcessPoolExecutor(max_workers=4) as workers:
        runs = dict(workers.map(trial, cases))
    for (path, oil, eligible, rights), rows in zip(cases, runs.values()):
        assert rows[:3] == runs[f"{path}/reference/{eligible}/{rights}"][:3]
    if len(runs) != 108:
        raise ValueError("Incomplete set of comparisons")
    return runs
