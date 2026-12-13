"""Reconcile the archive and build an unweighted, non-probabilistic comparison."""

import argparse
import csv
import io
import json
from collections import defaultdict
from statistics import fmean, median

from inputs.ensemble import frontier
from inputs.transition import require
from society.anchors import ROOT
from society.archive import read, validate

AXES = {
    "secure_h": 1,
    "worst_pct": 1,
    "habitat_pct": 1,
    "water_m3": -1,
    "transition_m": -1,
}


def compare(rows, objectives):
    groups = defaultdict(list)
    for r in rows:
        groups[r["design"]].append(r)
    results = []
    for key, batch in sorted(groups.items()):
        if any(r["status"] != "ok" for r in batch):
            continue
        item = {"design": key, "profile": batch[0]["profile"]}
        for field in [
            *AXES,
            "essential_pct",
            "care_gap_h",
            "inequality",
            "imports_m",
            "grants_m",
            "regional_spread",
            "output",
        ]:
            statistic = min if field == "worst_pct" else fmean
            item[field] = round(statistic(r[field] for r in batch), 6)
        item["min_secure_h"] = min(r["secure_h"] for r in batch)
        results.append(item)
    ids = frontier(
        {
            x["design"]: tuple(sign * x[k] for k, sign in objectives.items())
            for x in results
        }
    )
    for x in results:
        x["frontier"] = int(x["design"] in ids)
    return results


def table(batch):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(batch[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(batch)
    return buffer.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--axes",
        nargs="+",
        choices=AXES,
        help="print alternative frontier without replacing the release",
    )
    args = parser.parse_args()
    plans = json.loads((ROOT / "designs.json").read_bytes())
    rows = read(ROOT / "results.parquet")
    failures = validate(plans, rows)
    require(not failures and len(rows) == 36864, "incomplete release, inspect failures")
    lookup = {(r["design"], r["future"]): r for r in rows}
    for r in json.loads((ROOT / "public.json").read_bytes())["rows"]:
        if r["profile"] in ("private", "shared"):
            continue
        stored = lookup[r["profile"] + "-000", r["future"]]
        require(
            all(v == stored[k] for k, v in r.items() if k not in ("groups", "regions")),
            "public view disagrees with archive",
        )
    results = compare(rows, {k: AXES[k] for k in (args.axes or AXES)})
    winners = [x for x in results if x["frontier"]]
    if args.axes:
        print(table(winners).decode(), end="")
        return
    print(len(winners), "non-dominated")
    for profile in sorted({x["profile"] for x in results}):
        group = [x for x in results if x["profile"] == profile]
        require(len(group) == 384, "unbalanced institutional families")
        print(
            profile,
            sum(x["frontier"] for x in group),
            *[
                round(median(x[k] for x in group), 2)
                for k in (*AXES, "essential_pct", "min_secure_h")
            ],
        )
    path = ROOT / "comparison.csv"
    if args.check:
        require(path.read_bytes() == table(results), "changed frontier")
    else:
        path.write_bytes(table(results))


if __name__ == "__main__":
    main()
