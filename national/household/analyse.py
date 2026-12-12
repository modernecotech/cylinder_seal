"""Reconcile stored household accounts and derive comparisons within the same economic setting."""

import argparse
import csv
import json
from collections import defaultdict
from hashlib import sha256
from math import fsum, isfinite
from pathlib import Path
from statistics import median

from household import DESIGN, GROUPS, ROOT, RULES, coverage
from household.batch import sources
from inputs.transition import RESIDUALS, require
from model import HERE, Data
from renewal.batch import conditions
from run import digest
from sweep.analyse import csv_bytes
from upkeep.analyse import read as read_prior

PRIOR = HERE / "synergy/data/runs.csv"
CHANGES = (
    "gap_m",
    "lower_gap_m",
    "middle_gap_m",
    "higher_gap_m",
    "spent_m",
    "income_m",
    "closing_m",
    "job_years",
    "care_place_years",
    "fee_m",
    "contract_m",
    "industry_sales_m",
    "fx_m",
    "unreplaced_m",
    "maintenance_deferred_m",
    "protected",
    "shared",
)
BENCHMARK = {
    "one_side": "release",
    "matched": "one_side",
    "bands": "matched",
    "regional": "bands",
    "redirect": "regional",
    "guarded": "regional",
    "tight": "regional",
}
TOL = 1e-5


def read(file):
    with file.open(newline="") as f:
        for r in csv.DictReader(f):
            for k, v in r.items():
                require(k is not None and v, "incomplete record")
                if k not in ("package", "rule", "area", "group", "against", "basis"):
                    r[k] = float(v)
                    require(isfinite(r[k]), "nonfinite value")
            yield r


def close(x, y, reason):
    require(abs(x - y) < TOL, reason)


def validate(rows, areas):
    d = Data()
    prior = {
        (r["cell"], r["package"]): r
        for r in read_prior(PRIOR)
        if r["freight_link"] and r["package"] in DESIGN["packages"] and r["limit_m"] in (0, 130)
    }
    require(len(prior) == 645, "missing original controls")
    sequence = (
        (cell, values, rule, name)
        for cell, values in conditions()
        for rule in RULES
        for name in DESIGN["packages"]
    )
    require(len(rows) == 5160, "incomplete grid")
    lookup = {}
    for r, (i, values, rule, name) in zip(rows, sequence, strict=True):
        require(
            (r["cell"], r["rule"], r["package"]) == (i, rule, name)
            and all(r[k] == v for k, v in values.items()),
            "mismatched run",
        )
        basis, share, scope, shift, _guard = RULES[rule]
        require(
            r["transfer_share"] == share
            and r["wallet_count"] == {"pooled": 0, "national": 3, "area": 54}[scope],
            "cash rule",
        )
        expected = coverage(d, basis, share)
        close(r["private_residual_m"], expected["residual_private_m"], "private earnings")
        require(0 <= r["redirect_m"] <= d.g["transfers"] * share * shift * 25 + TOL, "transfer limit")
        require(
            min(
                r[k]
                for k in (
                    "draw_m",
                    "spent_m",
                    "saved_m",
                    "closing_m",
                    "income_m",
                    "gap_m",
                    "private_residual_m",
                )
            )
            >= 0,
            "negative cash",
        )
        initial = d.p["household_savings_m"]
        close(initial + r["saved_m"] - r["draw_m"], r["closing_m"], "savings balance")
        close(initial + r["income_m"], r["closing_m"] + r["spent_m"], "cash balance")
        close(r["gap_m"], sum(r[k + "_gap_m"] for k in ("lower", "middle", "higher")), "band gaps")
        close(
            r["capital_m"] + r["contract_m"] + r["existing_m"] + r["other_transition_m"],
            25000,
            "public budget",
        )
        require(
            0 <= r["shared"] <= r["protected"] <= 1 and 0 < r["initial_demand_ratio"] <= 1,
            "invalid outcome",
        )
        if not r["limit_m"]:
            require(name == "Continuation", "bad control")
            control = r
        else:
            require(r["limit_m"] == DESIGN["limit_m"] and name != "Continuation", "unexpected cap")
        for k, delta in [
            ("gap_m", "extra_unmet_spending_m"),
            ("spent_m", "extra_purchases_m"),
            ("job_years", "extra_job_years"),
            ("fx_m", "extra_imports_m"),
        ]:
            close(r[k] - control[k], r[delta], "incorrect comparison " + k)
        close(
            r["extra_bill_relief_m"] + r["extra_purchases_m"] + r["extra_unmet_spending_m"],
            0,
            "target drift",
        )
        if rule == "release":
            old = prior.pop((i, name))
            for k in old.keys() & r.keys() - {"rule"}:
                require(old[k] == r[k], "prior control drift " + k)
        lookup[i, rule, name] = r
    require(not prior, "unmatched control")
    grouped = defaultdict(list)
    for a in areas:
        grouped[a["rule"], a["package"]].append(a)
        close(a["spent_m"] + a["gap_m"], a["target_m"], "local target")
    expected = {(a["area"], g) for a in d.areas for g in GROUPS}
    require(len(areas) == 1080 and len(grouped) == 20, "area coverage")
    for (rule, name), detail in grouped.items():
        require(
            len(detail) == 54 and {(a["area"], a["group"]) for a in detail} == expected,
            "duplicate or missing group",
        )
        r = lookup[0, rule, name]
        require(r["wallet_count"] == 54, "unexpected area breakdown")
        close(fsum(a["people_2027"] for a in detail), d.a["census"]["people"], "area population")
        for k in ("gap_m", "income_m", "spent_m", "closing_m", "gap_2027_m"):
            close(fsum(a[k] for a in detail), r[k], "area " + k)
        for band, g in zip(("lower", "middle", "higher"), GROUPS, strict=True):
            close(
                fsum(a["gap_m"] for a in detail if a["group"] == g),
                r[band + "_gap_m"],
                "area incidence",
            )
        close(fsum(max(0, a["redirect_m"]) for a in detail), r["redirect_m"], "redirect rollup")
        for area in d.areas:
            close(
                fsum(a["redirect_m"] for a in detail if a["area"] == area["area"]),
                0,
                "transfer crosses regions",
            )
    return lookup


def derive(rows, lookup):
    summary = []
    paired = []
    for r in rows:
        i, name, rule = r["cell"], r["package"], r["rule"]
        if rule in BENCHMARK:
            other = BENCHMARK[rule]
            a = lookup[i, other, name]
            paired.append(
                {
                    "cell": int(i),
                    "package": name,
                    "rule": rule,
                    "against": other,
                    "redirect_m": r["redirect_m"],
                    **{"change_" + k: r[k] - a[k] for k in CHANGES},
                }
            )
    for rule, benchmark in BENCHMARK.items():
        for name in ("All", *DESIGN["packages"]):
            group = [
                r
                for r in paired
                if r["cell"] and r["rule"] == rule and (name == "All" or name == r["package"])
            ]
            summary.append(
                {
                    "rule": rule,
                    "against": benchmark,
                    "package": name,
                    "cases": len(group),
                    "lower_shortfall_reduced": sum(r["change_lower_gap_m"] < -TOL for r in group),
                    "higher_shortfall_increased": sum(r["change_higher_gap_m"] > TOL for r in group),
                    "more_jobs": sum(r["change_job_years"] > 1 for r in group),
                    "fewer_jobs": sum(r["change_job_years"] < -1 for r in group),
                    **{"median_change_" + k: median(r["change_" + k] for r in group) for k in CHANGES},
                }
            )
    d = Data()
    coverage_rows = [
        coverage(d, b, s)
        for b, s in [
            ("original", 1),
            ("gross", 1),
            ("spending", 1),
            ("both", 1),
            ("both", 0.4),
            ("both", 0.5),
        ]
    ]
    return {
        "summary.csv": csv_bytes(summary),
        "changes.csv": csv_bytes(paired),
        "reference.csv": csv_bytes([r for r in rows if r["cell"] == 0]),
        "coverage.csv": csv_bytes(coverage_rows),
    }


def report(directory, check):
    rows = list(read(directory / "runs.csv"))
    lookup = validate(rows, list(read(directory / "areas.csv")))
    residuals = json.loads((directory / "residuals.json").read_bytes())
    require(
        set(residuals) == set(RESIDUALS) and all(0 <= v < TOL for v in residuals.values()),
        "residual check",
    )
    result = derive(rows, lookup)
    receipt = {
        "runs": len(rows),
        "months": len(rows) * 300,
        "controls": 645,
        "wallet_months": int(sum(r["wallet_count"] * 300 for r in rows)),
        "inputs": sources()
        | {
            str(p.relative_to(HERE)): digest(p)
            for p in (
                PRIOR,
                ROOT / "analyse.py",
                HERE / "upkeep/analyse.py",
                HERE / "renewal/analyse.py",
                HERE / "sweep/analyse.py",
            )
        },
        "raw": {k: digest(directory / k) for k in ("runs.csv", "areas.csv", "residuals.json")},
        "derived": {k: sha256(v).hexdigest() for k, v in result.items()},
    }
    result["receipt.json"] = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    for k, v in result.items():
        if check:
            require((directory / k).read_bytes() == v, "drift in " + k)
        else:
            (directory / k).write_bytes(v)
    print(
        "Verified 5,160 runs, 645 prior controls, 4,515 matched changes and 1,080 reference area rows"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report(args.directory, args.check)
