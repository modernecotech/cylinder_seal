"""Publish actual annual values for the matched comparison."""

import json
from itertools import product
from transition.explore import AXES, FIELDS, validate
from transition.config import ROOT
from transition.pathway import run
from transition.pinned.settlement import same_production
from inputs.ensemble import batches

PHYSICAL = (
    "work_mh",
    "cell_orders_mwh",
    "delivery_pct",
    "power_gwh",
    "water_mm3",
    "input_m",
    "automation_m",
    "service_pct",
    "healthy_ha",
    "food_t",
    "participants",
    "renewal_m",
    "total_debt_m",
    "redirected_m",
)


def records(combo):
    future, level, research = combo
    result = []
    base = None
    for owner in AXES["policies"]:
        rows = run(future, level, owner, research)["annual"]
        if base:
            same_production(base, rows, PHYSICAL)
        else:
            base = rows
        for r in rows:
            result.append(
                dict(
                    future=future,
                    policy=owner,
                    level=level,
                    research=research,
                    year=r["year"],
                    **{
                        k: round(r[k], 6) if type(r[k]) is float else r[k]
                        for k in sorted(FIELDS)
                    },
                )
            )
    return result


def build(jobs):
    combos = product(AXES["futures"], AXES["levels"], AXES["research"])
    rows = [r for group in batches(records, list(combos), jobs) for r in group]
    data = AXES | {"rows": rows}
    validate(data)
    return (
        json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        + "\n"
    ).encode()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    dest = ROOT / "public.json"
    raw = build(args.jobs)
    if args.check:
        if dest.read_bytes() != raw:
            raise ValueError("stale comparison")
    else:
        dest.write_bytes(raw)
