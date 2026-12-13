"""Compare sequenced economic designs across the same external futures."""

import argparse
import csv
import io
import json
from collections import defaultdict
from math import isfinite
from statistics import fmean

from atlas.design import book, instruction
from atlas.engine import backdrop, run
from atlas.register import ROOT, register
from inputs.ensemble import batches, frontier, paired
from inputs.transition import require
from society.anchors import FUTURES
from society.archive import read, save

ARCHIVE = ROOT / "results.parquet"
SUMMARY = ROOT / "comparison.csv"
AXES = {
    "min_access_pct": 1,
    "mean_food_t": 1,
    "mean_habitat_pct": 1,
    "mean_culture_pct": 1,
    "max_cost_m": -1,
}
METRICS = (
    "access_pct",
    "food_t",
    "habitat_pct",
    "culture_pct",
    "pv_0.03_m",
    "tail_0.03_m",
    "water_mm3",
    "time_h",
    "income_m",
    "place_gap_pct",
    "overdue_m",
)


def specifications():
    keys = list(book())
    policies = [
        {k: v for k, v in instruction(name).items() if k not in ("design", "profile")}
        for name in keys
    ]
    require(
        len({json.dumps(row, sort_keys=True) for row in policies}) == len(keys),
        "duplicate spatial policy",
    )
    return keys


def pack(future, designs, result):
    return [
        {k: d[k] for k in ("design", "profile", "path")}
        | {"future": future, "status": "ok"}
        | {k: round(float(series[i]), 5) for k, series in result.items()}
        for i, d in enumerate(designs)
    ]


def evaluate(future):
    keys = list(book())
    b = backdrop(future)
    places = register()

    def subset(group):
        try:
            result, _, designs = run(b, group, places=places)
            return pack(future, designs, result)
        except (ValueError, ArithmeticError) as error:
            if len(group) == 1:
                return [
                    {
                        "design": group[0],
                        "future": future,
                        "status": "failed",
                        "error": str(error),
                    }
                ]
            middle = len(group) // 2
            return subset(group[:middle]) + subset(group[middle:])

    return [
        r
        for start in range(0, len(keys), 256)
        for r in subset(keys[start : start + 256])
    ]


def validate(rows):
    return paired(rows, specifications(), FUTURES, METRICS)


def compare(rows):
    failures = validate(rows)
    require(not failures, f"unresolved designs, see Parquet: {len(failures)}")
    groups = defaultdict(list)
    for row in rows:
        groups[row["design"]].append(row)
    result = {}
    for key, group in sorted(groups.items()):
        first = group[0]
        result[key] = {
            "design": key,
            "profile": first["profile"],
            "path": first["path"],
            "min_access_pct": min(r["access_pct"] for r in group),
            "mean_food_t": fmean(r["food_t"] for r in group),
            "mean_habitat_pct": fmean(r["habitat_pct"] for r in group),
            "mean_culture_pct": fmean(r["culture_pct"] for r in group),
            "max_cost_m": max(r["pv_0.03_m"] + r["tail_0.03_m"] for r in group),
            "mean_water_mm3": fmean(r["water_mm3"] for r in group),
            "min_time_h": min(r["time_h"] for r in group),
            "max_place_gap_pct": max(r["place_gap_pct"] for r in group),
            "min_income_m": min(r["income_m"] for r in group),
            "max_overdue_m": max(r["overdue_m"] for r in group),
        }
    for row in result.values():
        for k, v in row.items():
            if isinstance(v, float):
                row[k] = round(v, 5)
    keep = frontier(
        {
            k: tuple(r[axis] * sign for axis, sign in AXES.items())
            for k, r in result.items()
        }
    )
    return [r | {"frontier": int(k in keep)} for k, r in result.items()]


def rank(rows, weights):
    """A user's own linear preference on normalised outcomes. Keep ties."""
    require(
        isinstance(weights, dict) and weights and weights.keys() <= AXES.keys(),
        "choose comparison axes",
    )
    require(
        all(
            type(v) in (int, float) and isfinite(v) and v >= 0 for v in weights.values()
        )
        and sum(weights.values()) > 0,
        "invalid weights",
    )
    values = {k: [r[k] * AXES[k] for r in rows] for k in weights}
    low = {k: min(x) for k, x in values.items()}
    span = {k: (max(x) - low[k]) or 1 for k, x in values.items()}

    def score(r):
        return sum(
            w * (AXES[k] * r[k] - low[k]) / span[k] for k, w in weights.items()
        ) / sum(weights.values())

    best = max(map(score, rows))
    return [r | {"score": score(r)} for r in rows if score(r) == best]


def table(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def replay(actual, saved):
    require(len(actual) == len(saved), "case count differs")
    for row, old in zip(actual, saved, strict=True):
        require(row.keys() == old.keys(), "changed metrics")
        for k, v in row.items():
            require(
                old[k] == v or (type(v) is float and abs(old[k] - v) < 0.0000101),
                f"{row['design']}/{row['future']}/{k} differs",
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--weights", type=json.loads)
    args = parser.parse_args()
    if args.weights is not None:
        print(json.dumps(rank(compare(read(ARCHIVE)), args.weights), indent=2))
        return
    specifications()
    rows = [r for group in batches(evaluate, FUTURES, args.jobs) for r in group]
    rows.sort(key=lambda r: (r["design"], r["future"]))
    if not args.check:
        save(ARCHIVE, rows)
    archived = read(ARCHIVE)
    replay(rows, archived)
    summary = compare(archived)
    if args.check:
        require(SUMMARY.read_bytes() == table(summary), "stale comparison")
    else:
        SUMMARY.write_bytes(table(summary))
    print(
        f"{len(rows):,} cases • {len(summary):,} designs • {sum(r['frontier'] for r in summary)} on five-axis frontier"
    )


if __name__ == "__main__":
    main()
