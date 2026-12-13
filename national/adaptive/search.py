"""Compare procurement, ownership and energy decisions over shared, unweighted futures."""

import argparse
import json
from collections import defaultdict
from hashlib import sha256
from itertools import product
from math import fsum
from statistics import fmean

from adaptive.integration import simulate
from adaptive.scenarios import FUTURES, ROOT, common, policy
from coupled.search import encode
from inputs.ensemble import batches, frontier, paired
from inputs.transition import require
from society.archive import read, save

OUTPUT = ROOT / "results.parquet"
AXES = {
    "strategy": ["imports", "repair", "selective", "broad", "adaptive"],
    "energy": ["firm", "grid", "flexible"],
    "ownership": [0, 1],
    "technology_m": [300, 650],
    "budget_m": [8000, 10600],
    "programme_first": [False, True],
}
LEVELS = [
    "secure_h",
    "low_secure_h",
    "carer_secure_h",
    "owner_secure_h",
    "service_pct",
    "essential_pct",
    "delivery_pct",
    "compute_pct",
    "healthy_ha",
    "water_short_mm3",
    "options",
    "unmet_gwh",
]
SUMS = [
    "research_m",
    "failed_m",
    "trials",
    "failed",
    "inventory_m",
    "tech_m",
    "tech_gwh",
    "tech_hours",
    "tech_mm3",
    "tech_fx_m",
    "delivered_gwh",
    "supply_gwh",
    "reused_mm3",
    "surplus_gwh",
    "redirected_m",
    "displaced_m",
    "spend_m",
    "contribution_m",
    "firm_change_m",
    "change_va_m",
    "tax_m",
    "imports_m",
    "oil_m",
    "deferred_m",
    "diverted_mm3",
    "participants",
    "equipment_margin_m",
]


def designs():
    out = {}
    for vals in product(*AXES.values()):
        fields = dict(zip(AXES, vals, strict=True))
        p = policy(fields["strategy"], fields)
        key = sha256(
            json.dumps(p, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()[:12]
        require(key not in out, "duplicate design")
        out[key] = p
    return out


def tidy(record):
    return {k: round(v, 6) if type(v) is float else v for k, v in record.items()}


def summary(key, result):
    a = result["annual"]
    row = {"design": key, "future": result["future"], "status": "ok"}
    for k in LEVELS:
        row[k] = a[-1][k]
        row["mean_" + k] = fmean(r[k] for r in a)
    for k in SUMS:
        row["total_" + k] = fsum(r[k] for r in a)
    for k in [
        "finish_m",
        "renewal_m",
        "debt_m",
        "fund_m",
        "next_upkeep_m",
        "old_arrears_m",
        "total_debt_m",
        "external_gap_m",
        "grid_mw",
        "firm_mw",
    ]:
        row[k] = a[-1][k]
    for k in ["overdue_m", "programme_arrears_m", "paused_m", "external_gap_m"]:
        row["max_" + k] = max(r[k] for r in a)
    row["delta_secure_h"] = a[-1]["secure_h"] - a[0]["secure_h"]
    row["min_delivery_pct"] = min(r["delivery_pct"] for r in a)
    row["min_service_pct"] = min(r["service_pct"] for r in a)
    row["first_firm_year"] = next((r["year"] for r in a if r["firm_mw"] > 1e-7), None)
    if row["first_firm_year"] is None:
        del row["first_firm_year"]
    return tidy(row)


def evaluate(future):
    env = common(future)
    data = []
    for key, p in designs().items():
        try:
            data.append(summary(key, simulate(env, p)))
        except (ArithmeticError, ValueError) as e:
            data.append(
                {"design": key, "future": future, "status": "failed", "error": str(e)}
            )
    return data


def validate(rows):
    return paired(
        rows,
        designs(),
        FUTURES,
        LEVELS + ["total_tech_m", "total_tech_fx_m", "delta_secure_h"],
    )


def compare(rows):
    failed = validate(rows)
    require(
        not failed, "simulation errors, see archive " + str(list(failed.items())[:2])
    )
    by = defaultdict(dict)
    for row in rows:
        by[row["design"]][row["future"]] = row
    table = []
    points = {}
    for key, p in designs().items():
        group = by[key]
        cases = list(group.values())
        entry = {"design": key} | {k: p[k] for k in AXES}
        for k in [
            "mean_secure_h",
            "mean_low_secure_h",
            "mean_delivery_pct",
            "mean_options",
            "total_tech_m",
            "total_tech_fx_m",
            "total_research_m",
            "total_tech_mm3",
            "total_change_va_m",
            "healthy_ha",
            "renewal_m",
        ]:
            entry["across_" + k] = fmean(r[k] for r in cases)
        entry.update(
            worst_delivery_pct=min(r["mean_delivery_pct"] for r in cases),
            normal_delivery_pct=group["normal"]["mean_delivery_pct"],
            shock_delivery_pct=group["embargo"]["mean_delivery_pct"],
            security_gains=sum(r["delta_secure_h"] > 0 for r in cases),
            stress=sum(
                max(
                    r["max_overdue_m"],
                    r["max_programme_arrears_m"],
                    r["max_external_gap_m"],
                    r["old_arrears_m"],
                )
                > 1e-4
                for r in cases
            ),
        )
        entry = tidy(entry)
        points[key] = (
            entry["across_mean_secure_h"],
            entry["worst_delivery_pct"],
            -entry["across_total_tech_fx_m"],
            -entry["across_total_tech_mm3"],
        )
        table.append(entry)
    good = frontier(points)
    return [r | {"frontier": int(r["design"] in good)} for r in table]


def verify(row):
    require(read(OUTPUT, row["design"], row["future"]) == [row], "replay mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = []
    for group in batches(evaluate, FUTURES, args.jobs):
        print(
            group[0]["future"],
            len(group),
            "errors",
            sum(r["status"] != "ok" for r in group),
            flush=True,
        )
        rows.extend(group)
    rows.sort(key=lambda r: (r["design"], r["future"]))
    if not args.check:
        save(OUTPUT, rows)
    require(read(OUTPUT) == rows, "case table differs")
    table = compare(rows)
    path = ROOT / "comparison.csv"
    if not args.check:
        path.write_bytes(encode(table))
    require(path.read_bytes() == encode(table), "comparison differs")
    print(len(rows), "cases,", sum(r["frontier"] for r in table), "on frontier")


if __name__ == "__main__":
    main()
