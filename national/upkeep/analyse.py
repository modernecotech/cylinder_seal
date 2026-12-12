"""Validate paired upkeep policies and reconstruct the report tables from stored runs."""

import argparse
import csv
import json
from collections import defaultdict
from hashlib import sha256
from math import fsum, isfinite
from pathlib import Path
from statistics import median

from inputs.transition import RESIDUALS, require
from model import HERE, read_json
from renewal.analyse import TEXT, balance, status
from renewal.analyse import read as earlier_records
from renewal.batch import EPS, conditions
from run import digest, inputs
from sweep.analyse import csv_bytes
from upkeep import CAPS, DESIGN, ROOT
from upkeep.batch import policies
from upkeep.fees import sensitivity

POLICY = read_json("policy")
METRICS = (
    "unreplaced_m",
    "maintenance_deferred_m",
    "unfunded_renewal_provision_m",
    "visit_contract_m",
    "contract_m",
    "capital_m",
    "extra_job_years",
    "extra_bill_relief_m",
    "extra_unmet_spending_m",
    "extra_imports_m",
    "extra_access_pp",
)
PREVIOUS = HERE / "renewal/data/runs.csv"


def read(path):
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            for key, v in row.items():
                require(key is not None and v is not None, "invalid row")
                if key == "mode" or key in TEXT or (key == "first_renewal_year" and v == ""):
                    continue
                row[key] = float(v)
                require(isfinite(row[key]), "non-finite " + key)
            yield row


def flags(r):
    result = status(r)
    current = result["upkeep_current"]
    protected = (
        current
        and r["lowest_service_access"] >= POLICY["access_floor"]
        and r["min_wage_cover"] >= POLICY["wage_floor"]
        and r["lowest_essential_pct"] >= 99
    )
    return {
        **result,
        "protected": protected,
        "shared": protected and result["gains"] and r["extra_unmet_spending_m"] < -EPS,
    }


def check(rows):
    require(len(rows) == 16383, "incomplete study")
    old = {
        (r["cell"], r["package"], r["limit_m"]): r
        for r in earlier_records(PREVIOUS)
        if (r["rule"] == "half" and r["limit_m"] in CAPS) or r["package"] == "Continuation"
    }
    require(len(old) == 2451, "control count")
    expected = ((i, values, k, c, m) for i, values in conditions() for k, c, m in policies())
    for r, (i, values, name, cap, mode) in zip(rows, expected, strict=True):
        require(
            (r["cell"], r["package"], r["limit_m"], r["mode"]) == (i, name, cap, mode)
            and all(r[k] == v for k, v in values.items())
            and r["scenario"] == "Renewal first"
            and r["rule"] == ("half" if cap else "ordinary"),
            "misaligned case",
        )
        if mode == "standard":
            control = old.pop((i, name, cap))
            require(all(r[k] == v for k, v in control.items()), "changed prior result")
        balance(r, "authorization_m", ["capital_m", "other_transition_m", "contract_m", "existing_m"])
        balance(r, "renewal_due_m", ["renewal_from_funds_m", "renewal_from_budget_m", "unreplaced_m"])
        balance(r, "maintenance_deferred_m", [k for k in r if k.startswith("missed_")])
        permitted, workers = DESIGN["policies"][mode]
        require(
            0 <= r["release_m"] <= r["renewal_from_funds_m"] + EPS
            and (permitted or not r["release_m"]),
            "invalid renewal release",
        )
        require(0 <= r["visit_jobs"] <= 25 * workers + EPS and r["visit_work_m"] >= 0, "visit capacity")
        require(
            r["authorization_m"] == 25000
            and r["capital_m"] + r["other_transition_m"] <= cap * 25 + EPS
            and r["visit_contract_m"] + r["deposit_support_m"]
            <= r["contract_m"] + EPS
            <= 12000 + 2 * EPS,
            "public envelope",
        )
        rate = DESIGN["rate"]
        for key, price in {
            "visit_contract_m": rate["invoice_per_m"],
            "visit_power_gwh": rate["gwh"],
            "visit_parts_t": rate["parts_t"],
            "visit_imports_m": rate["imported_parts_m"],
            "visit_jobs": rate["wages_per_m"] * 1e6 / POLICY["wage_usd_y"],
        }.items():
            require(abs(r[key] - r["visit_work_m"] * price) < EPS, "visit cost or input " + key)
        if not cap:
            baseline = r
        require(
            abs(r["closing_employment"] - baseline["closing_employment"] - r["extra_closing_jobs"])
            < EPS,
            "employment comparator",
        )
    require(not old, "missing prior controls")


def summary(group):
    screens = [flags(r) for r in group]
    return {
        "runs": len(group),
        **{k: sum(z[k] for z in screens) for k in screens[0]},
        "released": sum(r["release_m"] > EPS for r in group),
        "household_gap": sum(r["peak_unmet_household_m"] > EPS for r in group),
        **{"median_" + k: median(r[k] for r in group) for k in METRICS},
        **{"cases_" + k: sum(r[k] > EPS for r in group) for k in group[0] if k.startswith("missed_")},
    }


def tables(rows):
    groups = defaultdict(list)
    stress = defaultdict(list)
    reference = []
    examples = []
    for r in rows:
        if not r["limit_m"]:
            continue
        if r["cell"] == 0:
            reference.append({**r, **{k: int(v) for k, v in flags(r).items()}})
            continue
        if r["cell"] in (530, 786, 274) and r["package"] == "Maintenance" and r["limit_m"] == 130:
            examples.append({**r, **{k: int(v) for k, v in flags(r).items()}})
        for name in ("All", r["package"]):
            groups[name, r["limit_m"], r["mode"]].append(r)
        stress[r["oil"], r["bank_inflow_m"], r["inflow"], r["mode"]].append(r)
    totals = []
    pairs = []
    for (name, cap, mode), group in groups.items():
        totals.append(dict(package=name, limit_m=cap, mode=mode, **summary(group)))
        if mode == "standard":
            continue
        controls = ["standard"] + (
            ["combined"] if mode in ("reserve", "limited", "deposits_first") else []
        )
        for control in controls:
            paired = list(zip(group, groups[name, cap, control], strict=True))
            require(
                all((a["cell"], a["package"]) == (b["cell"], b["package"]) for a, b in paired),
                "wrong control",
            )
            for metric in METRICS:
                diffs = [a[metric] - b[metric] for a, b in paired]
                pairs.append(
                    {
                        "package": name,
                        "limit_m": cap,
                        "mode": mode,
                        "control": control,
                        "metric": metric,
                        "median_change": median(diffs),
                        "average_change": fsum(diffs) / len(diffs),
                        "increased": sum(d > EPS for d in diffs),
                        "decreased": sum(d < -EPS for d in diffs),
                        "unchanged": sum(abs(d) <= EPS for d in diffs),
                    }
                )
    stress_table = [
        dict(oil=o, bank_inflow_m=b, inflow=w, mode=m, **summary(group))
        for (o, b, w, m), group in stress.items()
    ]
    return {
        f"{k}.csv": csv_bytes(v)
        for k, v in {
            "summary": totals,
            "stress": stress_table,
            "paired": pairs,
            "reference": reference,
            "examples": examples,
            "fees": sensitivity(reference, flags),
        }.items()
    }


def report(directory, verify):
    rows = list(read(directory / "runs.csv"))
    check(rows)
    errors = json.loads((directory / "residuals.json").read_bytes())
    require(
        set(errors) == set(RESIDUALS) and all(0 <= v < 1e-5 for v in errors.values()), "balance failure"
    )
    reports = tables(rows)
    source = [
        *ROOT.glob("*.py"),
        ROOT / "design.json",
        PREVIOUS,
        HERE / "renewal/batch.py",
        HERE / "renewal/analyse.py",
        HERE / "renewal/design.json",
        HERE / "renewal/case.py",
        HERE / "sweep/analyse.py",
        HERE / "sweep/batch.py",
        HERE / "sweep/design.json",
    ]
    receipt = {
        "runs": len(rows),
        "years": 25 * len(rows),
        "months": 300 * len(rows),
        "controls": 2451,
        "model": inputs(),
        "study": {
            str(p.relative_to(HERE)): digest(p)
            for p in source
            if p.name not in {"brief.py", "test_upkeep.py"}
        },
        "raw": {k: digest(directory / k) for k in ["runs.csv", "residuals.json"]},
        "derived": {k: sha256(v).hexdigest() for k, v in reports.items()},
    }
    reports["receipt.json"] = (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode()
    for file, data in reports.items():
        path = directory / file
        if verify:
            require(path.read_bytes() == data, "drift in " + file)
        else:
            path.write_bytes(data)
    print("Verified 16,383 cases, 2,451 controls, contract costs, resource use and matched outcomes")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report(args.directory, args.check)
