"""Rebuild summaries from the local run records. No model inputs are fitted here."""

import argparse
import csv
import io
import json
from collections import Counter
from hashlib import sha256
from itertools import product
from math import isfinite
from pathlib import Path
from statistics import mean, median

from experiments import METRICS, contrasts, validate
from inputs.transition import RESIDUALS, require
from model import HERE, Data
from publish import audit
from run import digest, inputs
from sweep.batch import ROOT, SPEC, settings

AXES = SPEC["axes"]
PACKAGES = SPEC["packages"]
EPS = 1e-6
REFERENCE = {"bank_inflow_m": 1800, "technicians": 31500, "cost": 1, "ai": 0.32, "contract_limit": 0.48}
LABELS = {"package", "outcome", "scenario"}
BLANKS = {"first_arrears_year", "first_renewal_year"}


def read(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for k, v in row.items():
            if k in LABELS or (v == "" and k in BLANKS):
                continue
            require(k is not None and v is not None, "malformed row")
            row[k] = float(v)
            require(isfinite(row[k]), f"nonfinite {k}")
    return rows


def flags(r):
    return {
        "continuity breach": r["peak_service_gap_m"] > EPS,
        "financing breach": r["peak_arrears_m"] + r["peak_external_shortfall_m"] > EPS,
        "essential power shortfall": r["minimum_essential_pct"] < 99,
        "service curtailed for cash": r["operator_gap_m"] > EPS,
        "renewal gap": r["unfunded_renewal_provision_m"] + r["unreplaced_m"] > EPS,
        "all proposals held": r["package"] != "Continuation" and r["capital_m"] < EPS,
        "household funding unresolved": r["peak_unmet_household_m"] > 0,
    }


def check_runs(rows):
    size = validate(Data(), SPEC)
    require(size == len(rows) == 10240, "expected 1024 complete settings")
    expected = ((number, values, name) for number, values in settings() for name in PACKAGES)
    for r, (i, values, name) in zip(rows, expected, strict=True):
        require(
            (r["cell"], r["package"], r["scenario"]) == (i, name, SPEC["scenario"])
            and all(r[k] == v for k, v in values.items()),
            f"misaligned cell {i} {name}",
        )
        require(
            r["authorization_m"] == 25000 and r["contract_m"] <= 25000 * r["contract_limit"] + EPS,
            "budget cap",
        )
        if name == "Continuation":
            base = r
            require(
                all(abs(value) < EPS for k, value in r.items() if k.startswith("extra_")),
                "unmatched baseline",
            )
        require(
            abs(r["closing_employment"] - base["closing_employment"] - r["extra_closing_jobs"]) < EPS
            and abs(
                r["mean_reliability_pct"]
                - base["mean_reliability_pct"]
                - r["mean_reliability_change_pp"]
            )
            < EPS,
            "incorrect comparison",
        )
        require(
            0 <= r["minimum_essential_pct"] <= 100 + EPS
            and 0 <= r["mean_reliability_pct"] <= 100 + EPS,
            "invalid electricity service",
        )
        require(
            (r["years_in_arrears"] == 0) == (r["first_arrears_year"] == "")
            and 0 <= r["closing_arrears_m"] <= r["peak_arrears_m"] + EPS,
            "arrears",
        )
        first = next((k for k, v in flags(r).items() if v), "no breach in tested flows")
        require(first == r["outcome"], "inconsistent warning")
    # The reference slice fixes the five added factors at the earlier study's assumptions.
    previous = read(HERE / "published" / "cells.csv")
    overlap = [r for r in rows if all(r[k] == v for k, v in REFERENCE.items())]
    require(len(overlap) == len(previous) == 320, "incomplete overlap")
    for old, new in zip(previous, overlap, strict=True):
        for k, v in old.items():
            if k != "cell":
                require(v == new[k], f"old study mismatch {k}, setting {new['cell']}")


def summarise(rows):
    result = {"runs": len(rows)}
    for k in (
        "extra_job_years",
        "extra_closing_jobs",
        "extra_bill_relief_m",
        "extra_imports_m",
        "mean_reliability_change_pp",
        "extra_water_mm3",
        "capital_m",
        "contract_m",
        "renewal_due_m",
        "unreplaced_m",
        "unfunded_renewal_provision_m",
        "peak_arrears_m",
        "closing_arrears_m",
        "closing_debt_m",
        "peak_unmet_household_m",
        "mean_ai_users",
        "total_ai_cost_m",
    ):
        values = [r[k] for r in rows]
        for f in (min, median, max):
            result[f"{f.__name__}_{k}"] = f(values)
    result["positive_jobs_and_relief"] = sum(
        r["extra_job_years"] > EPS and r["extra_bill_relief_m"] > EPS for r in rows
    )
    result["higher_bills"] = sum(r["extra_bill_relief_m"] < -EPS for r in rows)
    result["closing_job_gain"] = sum(r["extra_closing_jobs"] > EPS for r in rows)
    result["unreplaced"] = sum(r["unreplaced_m"] > EPS for r in rows)
    result["with_retirements"] = sum(r["renewal_due_m"] > EPS for r in rows)
    result["passed"] = sum(r["outcome"] == "no breach in tested flows" for r in rows)
    return result


def csv_bytes(rows):
    f = io.StringIO()
    writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode()


def leaders(rows):
    """Count each metric separately. Split a tie evenly within a setting."""
    criteria = {
        "extra_job_years": max,
        "extra_bill_relief_m": max,
        "extra_water_mm3": min,
        "mean_reliability_change_pp": max,
        "extra_imports_m": min,
    }
    counts = {k: Counter() for k in criteria}
    for first in range(0, len(rows), len(PACKAGES)):
        block = rows[first : first + len(PACKAGES)]
        for k, f in criteria.items():
            best = f(r[k] for r in block)
            tied = [r["package"] for r in block if abs(r[k] - best) <= EPS]
            for name in tied:
                counts[k][name] += 1 / len(tied)
    return [{"package": name, **{k: c[name] for k, c in counts.items()}} for name in PACKAGES]


def tables(rows):
    effects = list(contrasts(rows, AXES, PACKAGES))
    require(len(effects) == 550, "incomplete contrasts")
    # Independent signed sums over the full grid plus cash, mass and retirement identities.
    audit(rows, effects, SPEC)
    portfolios = []
    warnings = []
    for name in ["All", *PACKAGES]:
        group = rows if name == "All" else [r for r in rows if r["package"] == name]
        primary = Counter(r["outcome"] for r in group)
        overlap = Counter()
        for r in group:
            overlap.update(flags(r))
        for key in flags(group[0]):
            warnings.append(
                {
                    "package": name,
                    "issue": key,
                    "first": primary[key],
                    "anywhere": overlap[key],
                    "runs": len(group),
                }
            )
        if name != "All":
            portfolios.append(dict(package=name, **summarise(group)))
    funding = []
    for oil, bank in product(AXES["oil"]["levels"], AXES["bank_inflow_m"]["levels"]):
        part = [r for r in rows if r["oil"] == oil and r["bank_inflow_m"] == bank]
        funding.append(
            {
                "oil": oil,
                "bank_inflow_m": bank,
                "runs": len(part),
                "arrears": sum(r["peak_arrears_m"] > EPS for r in part),
                "service_shortfall": sum(r["peak_service_gap_m"] > EPS for r in part),
                "median_peak_arrears_m": median(r["peak_arrears_m"] for r in part),
                "median_closing_arrears_m": median(r["closing_arrears_m"] for r in part),
                "median_closing_debt_m": median(r["closing_debt_m"] for r in part),
            }
        )
    policy = []
    for name in PACKAGES:
        group = [r for r in rows if r["package"] == name]
        for k in ("contract_limit", "technicians", "ai", "bank_inflow_m"):
            lo, hi = AXES[k]["levels"]
            pairs = list(
                zip([r for r in group if r[k] == lo], [r for r in group if r[k] == hi], strict=True)
            )
            require(
                len(pairs) == 512 and all(all(a[t] == b[t] for t in AXES if t != k) for a, b in pairs),
                "unequal pairs",
            )
            for metric in (
                "capital_m",
                "contract_m",
                "extra_job_years",
                "extra_bill_relief_m",
                "extra_closing_jobs",
                "renewal_due_m",
                "unreplaced_m",
                "unfunded_renewal_provision_m",
                "mean_ai_users",
                "total_ai_cost_m",
                "closing_debt_m",
                "closing_arrears_m",
            ):
                delta = [b[metric] - a[metric] for a, b in pairs]
                policy.append(
                    {
                        "package": name,
                        "driver": k,
                        "metric": metric,
                        "low": lo,
                        "high": hi,
                        "mean_change": mean(delta),
                        "median_change": median(delta),
                        "increases": sum(v > EPS for v in delta),
                        "unchanged": sum(abs(v) <= EPS for v in delta),
                        "decreases": sum(v < -EPS for v in delta),
                    }
                )
    return {
        "summary.csv": csv_bytes(portfolios),
        "leaders.csv": csv_bytes(leaders(rows)),
        "warnings.csv": csv_bytes(warnings),
        "funding.csv": csv_bytes(funding),
        "paired.csv": csv_bytes(policy),
        "effects.csv": csv_bytes(effects),
    }


def analyse(out, check):
    rows = read(out / "runs.csv")
    check_runs(rows)
    errors = json.loads((out / "residuals.json").read_bytes())
    require(
        set(errors) == set(RESIDUALS) and all(0 <= v < 1e-5 for v in errors.values()),
        "invalid residuals",
    )
    reports = tables(rows)
    receipt = {
        "scenario": SPEC["scenario"],
        "runs": len(rows),
        "settings": len(rows) // len(PACKAGES),
        "years": len(rows) * 25,
        "months": len(rows) * 300,
        "previous_run_matches": 320,
        "scalar_contrasts": 550 * len(METRICS),
        "study_inputs": inputs(),
        "reference": digest(HERE / "published" / "cells.csv"),
        "scripts": {k: digest(ROOT / k) for k in ("design.json", "batch.py", "analyse.py")},
        "raw": {k: digest(out / k) for k in ("runs.csv", "residuals.json")},
        "derived": {k: sha256(v).hexdigest() for k, v in reports.items()},
    }
    reports["receipt.json"] = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    for k, b in reports.items():
        if check:
            require((out / k).read_bytes() == b, f"{k} differs from the checked analysis")
        else:
            (out / k).write_bytes(b)
    print(
        f"Verified {len(rows)} rows, 320 previous results and {receipt['scalar_contrasts']} contrasts"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    analyse(args.directory, args.check)
