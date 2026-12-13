"""Cross specific decisions in a matched factorial. IDs only identify the decisions."""

import argparse
import csv
import io
import json
from collections import defaultdict
from hashlib import sha256
from itertools import pairwise, product
from math import fsum
from statistics import fmean

from coupled.base import FUTURES, ROOT, common, settings
from coupled.simulation import simulate
from inputs.ensemble import batches, frontier, paired
from inputs.transition import require
from society.archive import read, save

OUTPUT = ROOT / "results.parquet"
AXES = {
    "service_m": [1600, 7600, 11800],
    "train": [2027, 2036],
    "feeders": [2027, 2036],
    "food": [2027, 2032],
    "marsh": [2027, 2032],
    "ownership": [0, 1],
    "automation": [0, 0.65],
    "allocation": ["population", "need"],
}
LEVELS = [
    "secure_h",
    "essential_pct",
    "service_pct",
    "healthy_ha",
    "low_secure_h",
    "carer_secure_h",
    "free_h",
]
SUMS = [
    "spend_m",
    "redirected_m",
    "displaced_m",
    "change_va_m",
    "tax_m",
    "contribution_m",
    "household_imports_m",
    "firm_change_m",
    "imports_m",
    "diverted_gwh",
    "diverted_mm3",
    "worker_h",
    "lost_h",
    "food_t",
    "participants",
    "maintenance_jobs",
    "care_h",
    "established_ha",
    "failure_ha",
    "deferred_m",
    "draw_m",
    "interest_m",
    "loan_service_m",
    "wage_m",
    "surplus_m",
    "upkeep_m",
]


def designs():
    out = {}
    for values in product(*AXES.values()):
        plan = dict(zip(AXES, values, strict=True))
        plan.update(
            budget_m=12500,
            starts={"Nineveh": plan.pop("food"), "Dhi Qar": plan.pop("marsh")},
        )
        key = sha256(
            json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()[:12]
        require(key not in out, "duplicate design")
        out[key] = plan
    return out


def summary(key, run):
    rows = run["annual"]
    first, last = rows[0], rows[-1]
    metrics = {
        k: last[k]
        for k in LEVELS
        + [
            "total_debt_m",
            "debt_m",
            "reserves_m",
            "renewal_m",
            "next_upkeep_m",
            "external_gap_m",
            "overdue_m",
            "old_arrears_m",
            "programme_arrears_m",
            "fund_m",
            "backlog",
        ]
    }
    for k in LEVELS:
        metrics["open_" + k] = first[k]
        metrics["delta_" + k] = last[k] - first[k]
        metrics["min_" + k] = min(x[k] for x in rows)
    metrics.update(
        {
            "total_" + k: fsum(
                x["maintained" if k == "maintenance_jobs" else k] for x in rows
            )
            for k in SUMS
        }
    )
    metrics["max_funding_gap_m"] = max(x["programme_arrears_m"] for x in rows)
    metrics["max_overdue_m"] = max(x["overdue_m"] for x in rows)
    return {"design": key, "future": run["future"], "status": "ok"} | {
        k: round(v, 6) for k, v in metrics.items()
    }


def evaluate(future):
    env = common(future)
    rows = []
    for key, choices in designs().items():
        try:
            rows.append(summary(key, simulate(env, settings("linked", choices))))
        except (ArithmeticError, ValueError) as e:
            rows.append(
                {"design": key, "future": future, "status": "failed", "error": str(e)}
            )
    return rows


def verify(row):
    actual = read(OUTPUT, row["design"], row["future"])
    require([row] == actual, "archived replay differs")


def validate(rows):
    return paired(
        rows,
        designs(),
        FUTURES,
        LEVELS + ["total_spend_m", "external_gap_m", "delta_secure_h"],
    )


def compare(rows):
    grouped = defaultdict(dict)
    failed = validate(rows)
    require(not failed, f"incomplete cases: {len(failed)}, inspect archive")
    for r in rows:
        grouped[r["design"]][r["future"]] = r
    table = {}
    points = {}
    for key, p in designs().items():
        group = grouped[key]
        traj = list(group.values())
        d = {k: v for k, v in p.items() if k != "starts"}
        row = d | {
            "food": p["starts"]["Nineveh"],
            "marsh": p["starts"]["Dhi Qar"],
            "central_delta_h": group["central"]["delta_secure_h"],
            "rapid_delta_h": group["rapid"]["delta_secure_h"],
            "compound_delta_h": group["compound"]["delta_secure_h"],
            "secure_gains": sum(r["delta_secure_h"] > 0 for r in traj),
            "joint_gains": sum(
                all(
                    r["delta_" + m] > 0
                    for m in ("healthy_ha", "secure_h", "essential_pct", "service_pct")
                )
                for r in traj
            ),
            "financial_stress": sum(
                max(
                    r["max_funding_gap_m"],
                    r["max_overdue_m"],
                    r["old_arrears_m"],
                    r["external_gap_m"],
                )
                > 0.0001
                for r in traj
            ),
            "min_delta_h": min(r["delta_secure_h"] for r in traj),
            "mean_delta_h": fmean(r["delta_secure_h"] for r in traj),
            "mean_low_delta_h": fmean(r["delta_low_secure_h"] for r in traj),
            "mean_change_va_m": fmean(r["total_change_va_m"] for r in traj),
            "mean_healthy_ha": fmean(r["healthy_ha"] for r in traj),
            "mean_food_t": fmean(r["total_food_t"] for r in traj),
            "mean_backlog": fmean(r["backlog"] for r in traj),
            "max_displaced_m": max(r["total_displaced_m"] for r in traj),
            "max_renewal_m": max(r["renewal_m"] for r in traj),
        }
        row = {k: round(v, 6) if type(v) is float else v for k, v in row.items()}
        table[key] = row
        points[key] = (
            row["mean_delta_h"],
            row["mean_low_delta_h"],
            row["mean_healthy_ha"],
            row["mean_food_t"],
            -row["max_displaced_m"],
        )
    efficient = frontier(points)
    return [dict(design=k, **v, frontier=int(k in efficient)) for k, v in table.items()]


def matches(comparison):
    """High minus low at identical settings of every other action."""
    records = []
    for field, levels in AXES.items():
        groups = defaultdict(dict)
        for r in comparison:
            group = tuple(r[k] for k in AXES if k != field)
            groups[group][r[field]] = r
        for lo, hi in pairwise(levels):
            for metric in (
                "central_delta_h",
                "mean_delta_h",
                "mean_low_delta_h",
                "mean_food_t",
                "mean_healthy_ha",
                "mean_backlog",
                "max_displaced_m",
            ):
                differences = [g[hi][metric] - g[lo][metric] for g in groups.values()]
                records.append(
                    {
                        "change": field,
                        "before": lo,
                        "after": hi,
                        "metric": metric,
                        "pairs": len(differences),
                        "increases": sum(x > 0 for x in differences),
                        "decreases": sum(x < 0 for x in differences),
                        "minimum": round(min(differences), 6),
                        "mean": round(fmean(differences), 6),
                        "maximum": round(max(differences), 6),
                    }
                )
    return records


def encode(rows):
    out = io.StringIO()
    w = csv.DictWriter(out, rows[0].keys(), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = []
    for result in batches(evaluate, FUTURES, args.jobs):
        print(
            result[0]["future"],
            len(result),
            "failures",
            sum(r["status"] != "ok" for r in result),
            flush=True,
        )
        rows.extend(result)
    rows.sort(key=lambda x: (x["design"], x["future"]))
    if not args.check:
        save(OUTPUT, rows)
    archive = read(OUTPUT)
    require(archive == rows, "result mismatch")
    results = compare(rows)
    for name, table in (
        ("comparison.csv", results),
        ("contrasts.csv", matches(results)),
    ):
        if not args.check:
            (ROOT / name).write_bytes(encode(table))
        require(encode(table) == (ROOT / name).read_bytes(), "stale " + name)
    print(
        len(rows), "complete cases", sum(r["frontier"] for r in results), "on frontier"
    )


if __name__ == "__main__":
    main()
