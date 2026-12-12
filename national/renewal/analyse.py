"""Check all renewal cases, previous controls, paired budgets and reference history."""

import argparse
import csv
import json
from collections import defaultdict
from hashlib import sha256
from itertools import product
from math import fsum, isfinite
from pathlib import Path
from statistics import median

from inputs.transition import RESIDUALS, require
from model import HERE
from renewal.batch import (
    DESIGN,
    EPS,
    LIMITS,
    RULES,
    conditions,
    policies,
)
from run import digest, inputs
from sweep.analyse import csv_bytes

TEXT = {"scenario", "package", "rule", "outcome"}


def read(path):
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            for key, v in row.items():
                if key in TEXT or (key == "first_renewal_year" and v == ""):
                    continue
                require(key is not None and v is not None, "bad record")
                row[key] = float(v)
                require(isfinite(row[key]), "non-finite " + key)
            yield row


def status(r):
    """Successive screens never award credit for a programme that did not open."""
    due = r["first_due_m"] > EPS
    replaced = due and r["unreplaced_m"] <= EPS
    covered = replaced and r["unfunded_renewal_provision_m"] <= EPS
    service = (
        covered
        and r["operator_gap_m"] <= EPS
        and r["worst_activity"] >= 0.5
        and r["all_components_years"] == 25
    )
    paid = (
        service
        and max(r["peak_service_gap_m"], r["peak_arrears_m"], r["peak_external_shortfall_m"]) <= EPS
    )
    gains = paid and r["extra_job_years"] > EPS and r["extra_bill_relief_m"] > EPS
    return {
        "reached": due,
        "first_replaced": due and r["first_unreplaced_m"] <= EPS,
        "all_replaced": replaced,
        "fully_provided": covered,
        "service_floor": service,
        "paid": paid,
        "gains": gains,
        "upkeep_current": paid and r["maintenance_deferred_m"] <= EPS,
        "national": r["outcome"] == "no breach in tested flows",
    }


def balance(row, total, parts):
    require(abs(row[total] - fsum(row[k] for k in parts)) <= EPS, "imbalance in " + total)


def validate(rows):
    require(len(rows) == 14061, "incomplete study")
    expected = ((i, v, k, c, t) for i, v in conditions() for k, c, t in policies())
    earlier = {}
    with (HERE / "sweep/data/runs.csv").open() as f:
        for old in csv.DictReader(f):
            if all(float(old[k]) == v for k, v in DESIGN["fixed_from_sweep"].items()):
                earlier[int(old["cell"]), old["package"]] = old
    require(len(earlier) == 1280, "expected matched controls")
    for r, (i, values, name, cap, rule) in zip(rows, expected, strict=True):
        require(
            (r["cell"], r["package"], r["limit_m"], r["rule"]) == (i, name, cap, rule)
            and all(r[k] == v for k, v in values.items())
            and r["scenario"] == DESIGN["scenario"],
            "misaligned policy pair",
        )
        if i and cap in (0, 520) and rule == "ordinary":
            control = earlier.pop((i, name))
            for key, value in control.items():
                if key in r:
                    expected_value = value if key in TEXT or value == "" else float(value)
                    require(r[key] == expected_value, f"control mismatch in {i} {name} {key}")
        if name == "Continuation":
            base = r
        require(
            abs(r["closing_employment"] - base["closing_employment"] - r["extra_closing_jobs"]) <= EPS,
            "employment comparator",
        )
        balance(r, "authorization_m", ["capital_m", "other_transition_m", "existing_m", "contract_m"])
        balance(r, "renewal_due_m", ["renewal_from_budget_m", "renewal_from_funds_m", "unreplaced_m"])
        require(
            0 <= r["deposit_support_m"] <= r["contract_m"] + EPS <= 12000 + 2 * EPS
            and r["authorization_m"] == 25000
            and r["capital_m"] + r["other_transition_m"] <= 25 * cap + EPS,
            "funding limit",
        )
        require(rule != "ordinary" or r["deposit_support_m"] == 0, "support in control")
        require(
            0 <= r["worst_activity"] <= 1 + EPS
            and 0 <= r["all_components_years"] <= 25
            and 0 <= r["first_unreplaced_m"] <= r["first_due_m"] + EPS
            and r["first_due_m"] <= r["renewal_due_m"] + EPS,
            "service or retirement",
        )
    require(not earlier, "missing controls")


def validate_history(rows, history):
    reference = [r for r in rows if r["cell"] == 0]
    require(len(history) == 25 * len(reference), "incomplete annual records")
    for i, r in enumerate(reference):
        block = history[i * 25 : (i + 1) * 25]
        for year, y in enumerate(block, 2027):
            require(
                y["year"] == year and all(y[k] == r[k] for k in ("rule", "limit_m", "package")),
                "wrong annual case",
            )
            require(
                y["programme_m"] <= r["limit_m"] + EPS
                and 0 <= y["deposit_support_m"] <= y["contracts_m"] + EPS
                and y["contracts_m"] <= 480 + EPS
                and abs(y["programme_m"] + y["contracts_m"] + y["inherited_m"] - 1000) < EPS,
                "yearly envelope",
            )
            balance(y, "due_m", ["from_funds_m", "from_budget_m", "lapsed_m"])
        for annual, total in [
            ("contracts_m", "contract_m"),
            ("deposit_support_m", "deposit_support_m"),
            ("due_m", "renewal_due_m"),
            ("from_funds_m", "renewal_from_funds_m"),
            ("from_budget_m", "renewal_from_budget_m"),
            ("lapsed_m", "unreplaced_m"),
            ("missing_deposit_m", "unfunded_renewal_provision_m"),
            ("deferred_maintenance_m", "maintenance_deferred_m"),
        ]:
            require(abs(fsum(y[annual] for y in block) - r[total]) < EPS, "history mismatch " + total)


def summary(group):
    flags = [status(r) for r in group]
    return {
        "runs": len(group),
        **{k: sum(row[k] for row in flags) for k in flags[0]},
        **{
            "median_" + k: median(r[k] for r in group)
            for k in (
                "capital_m",
                "contract_m",
                "deposit_support_m",
                "extra_job_years",
                "extra_bill_relief_m",
                "unreplaced_m",
                "renewal_due_m",
                "unfunded_renewal_provision_m",
                "maintenance_deferred_m",
                "worst_activity",
                "extra_imports_m",
                "mean_reliability_change_pp",
                "extra_water_mm3",
            )
        },
    }


def tables(rows):
    groups = defaultdict(list)
    funding = defaultdict(list)
    reference = []
    for r in rows:
        if r["package"] == "Continuation":
            continue
        if not r["cell"]:
            reference.append({**r, **{k: int(v) for k, v in status(r).items()}})
            continue
        for name in ("All", r["package"]):
            groups[name, r["limit_m"], r["rule"]].append(r)
        funding[r["oil"], r["bank_inflow_m"], r["limit_m"], r["rule"]].append(r)
    totals = []
    pairs = []
    for (name, cap, rule), g in groups.items():
        totals.append(dict(package=name, limit_m=cap, rule=rule, **summary(g)))
        if rule == "ordinary":
            continue
        control = groups[name, cap, "ordinary"]
        require(
            all(
                (a["cell"], a["package"]) == (b["cell"], b["package"])
                for a, b in zip(g, control, strict=True)
            ),
            "mismatched pairs",
        )
        for metric in (
            "unreplaced_m",
            "unfunded_renewal_provision_m",
            "extra_job_years",
            "extra_bill_relief_m",
            "capital_m",
            "contract_m",
            "maintenance_deferred_m",
        ):
            delta = [a[metric] - b[metric] for a, b in zip(g, control, strict=True)]
            pairs.append(
                {
                    "package": name,
                    "limit_m": cap,
                    "rule": rule,
                    "metric": metric,
                    "median_change": median(delta),
                    "increased": sum(v > EPS for v in delta),
                    "unchanged": sum(abs(v) <= EPS for v in delta),
                    "decreased": sum(v < -EPS for v in delta),
                }
            )
    by_funding = [
        dict(oil=o, bank_inflow_m=b, limit_m=c, rule=t, **summary(funding[o, b, c, t]))
        for o, b, c, t in product((0.8, 1), (1100, 1800), LIMITS, RULES)
    ]
    return {
        "summary.csv": csv_bytes(totals),
        "paired.csv": csv_bytes(pairs),
        "funding.csv": csv_bytes(by_funding),
        "reference-summary.csv": csv_bytes(reference),
    }


def report(directory, check):
    rows = list(read(directory / "runs.csv"))
    validate(rows)
    validate_history(rows, list(read(directory / "reference.csv")))
    errors = json.loads((directory / "residuals.json").read_bytes())
    require(
        set(errors) == set(RESIDUALS) and all(0 <= v < 1e-5 for v in errors.values()), "bad residuals"
    )
    reports = tables(rows)
    receipt = {
        "runs": len(rows),
        "years": 25 * len(rows),
        "months": 300 * len(rows),
        "controls": 1280,
        "model": inputs(),
        "study": {
            k: digest(HERE / k)
            for k in [
                "renewal/design.json",
                "renewal/batch.py",
                "renewal/analyse.py",
                "sweep/design.json",
                "sweep/batch.py",
                "sweep/analyse.py",
                "sweep/data/runs.csv",
            ]
        },
        "raw": {k: digest(directory / k) for k in ["runs.csv", "reference.csv", "residuals.json"]},
        "derived": {k: sha256(v).hexdigest() for k, v in reports.items()},
    }
    reports["receipt.json"] = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    for k, content in reports.items():
        if check:
            require((directory / k).read_bytes() == content, k + " changed")
        else:
            (directory / k).write_bytes(content)
    print(f"Verified {len(rows):,} renewal runs, 1,280 prior controls and 2,725 annual reference rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report(args.directory, args.check)
