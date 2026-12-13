"""Public milestones and one-click alternatives. Do not compute policy outcomes in a browser."""

import argparse
import json

import numpy as np

from atlas.design import instruction
from atlas.engine import LIMITS, backdrop, run
from atlas.register import DEFAULT, IDS, OPTIONS, PLANS, ROOT, register
from inputs.transition import require
from society.anchors import FUTURES

FIELDS = [
    "spend_m",
    "imports_m",
    "water_mm3",
    "power_gwh",
    "food_t",
    "income_m",
    "time_h",
    "habitat_pct",
    "culture_pct",
    "access_pct",
    "renewal_m",
    "debt_m",
    "gap_m",
    "future_upkeep_m",
    "overdue_m",
    "reused_mm3",
    "harvest_t",
    "installed_store_t",
    "operating_store_t",
    "grain_value_m",
]
NATIONAL = ["baseline_debt_m", "inherited_debt_m", "place_gap_pct", "floor_pct"]


def describe(record, designs, places):
    for i, d in enumerate(designs):
        common = {"path": d["path"], "year": record["year"]}
        for j, area in enumerate([r["id"] for r in places] + ["Iraq"]):
            score = record["limits"][i]
            bought = record["most"][i]
            if area == "Iraq":
                amounts = bought.sum(axis=0)
                limits = score.min(axis=0)
                values = {k: float(record["national"][k][i]) for k in FIELDS + NATIONAL}
            else:
                amounts = bought[j]
                limits = score[j]
                values = {k: float(record["local"][k][i, j]) for k in FIELDS}
            yield (
                common
                | {
                    "area": area,
                    "most": IDS[int(np.argmax(amounts))]
                    if amounts.sum() > 0
                    else "none",
                    "limit": LIMITS[int(np.argmin(limits))],
                }
                | {k: round(v, 5) for k, v in values.items()}
            )


def build():
    places = register()
    summary = []
    for future in FUTURES:
        _, history, designs = run(
            backdrop(future), list(PLANS), places=places, detail=True
        )
        for year in history:
            if year["year"] in (DEFAULT["first"], DEFAULT["second"], DEFAULT["end"]):
                summary.extend(
                    {"future": future} | row for row in describe(year, designs, places)
                )
    return {
        "places": places,
        "plans": PLANS,
        "options": OPTIONS,
        "designs": {k: instruction(k) for k in PLANS},
        "rows": summary,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / "public.json"
    data = (
        json.dumps(build(), separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        + "\n"
    )
    if args.check:
        require(
            json.loads(path.read_bytes()) == json.loads(data),
            "outdated atlas milestones",
        )
    else:
        path.write_text(data)
