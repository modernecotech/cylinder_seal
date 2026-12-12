"""Verify the payment experiment, then pair each response with exactly the same setting."""

import argparse
import csv
import json
from hashlib import sha256
from math import fsum, isfinite
from pathlib import Path
from statistics import median

from inputs.transition import RESIDUALS, require
from model import HERE, Data
from renewal.batch import conditions
from run import digest
from services import DESIGN, ROOT, RULES, configure
from services.batch import keys, sources
from sweep.analyse import csv_bytes

PRIOR = HERE / "household/data/runs.csv"
TOL = 1e-5
OUTCOMES = (
    "paid_2051_usd_person",
    "access_2051",
    "cancelled_m",
    "paid_m",
    "unbudgeted_m",
    "service_gap_m",
    "missed_months",
    "peak_arrears_m",
    "closing_debt_m",
    "closing_arrears_m",
    "job_years",
    "gap_m",
    "lower_gap_m",
    "imports_m",
    "interest_m",
    "programme_capital_m",
    "contracts_m",
    "unreplaced_m",
    "care_place_years",
    "unserved_gwh",
    "water_short_mm3",
)


def read(path):
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            for k, v in row.items():
                require(k and v, "incomplete record")
                if k not in ("population", "package", "rule", "area"):
                    row[k] = float(v)
                    require(isfinite(row[k]), "invalid numeric result")
            yield row


def close(a, b, field):
    require(abs(a - b) < TOL, f"{field} discrepancy {a} vs {b}")


def validate(rows, annual):
    data = Data()
    prior = {
        (r["cell"], r["package"]): r
        for r in read(PRIOR)
        if r["rule"] == DESIGN["household_rule"] and r["package"] in DESIGN["packages"]
    }
    require(len(prior) == 516, "missing previous controls")
    births = {
        path: configure(data, path, "fixed").p["defaults"]["birth"] for path in DESIGN["populations"]
    }
    sequence = ((i, values, *key) for i, values in conditions() for key in keys())
    require(len(rows) == 6192 and len(annual) == 1200, "incorrect experiment size")
    lookup = {}
    for r, (i, v, path, package, rule) in zip(rows, sequence, strict=True):
        key = i, path, package, rule
        require(
            key == (r["cell"], r["population"], r["package"], r["rule"])
            and all(r[k] == x for k, x in v.items()),
            "unexpected policy order or setting",
        )
        lookup[key] = r
        spec = RULES[rule]
        close(r["birth"], births[path], "birth rate")
        if path == "medium":
            close(r["residents_2050"], DESIGN["medium_residents_2050"], "medium 2050")
        if path == "model" and rule == "fixed":
            baseline = prior[i, package]
            for k in (
                "gap_m",
                "lower_gap_m",
                "spent_m",
                "job_years",
                "closing_debt_m",
                "unreplaced_m",
                "care_place_years",
                "existing_m",
            ):
                close(r[k], baseline[k], "previous " + k)
            close(r["imports_m"], baseline["fx_m"], "prior imports")
        close(
            r["target_usd_person"], data.g["services"] * 1e6 / data.a["census"]["people"], "base target"
        )
        close(r["paid_m"] + r["service_gap_m"] + r["unbudgeted_m"], r["target_m"], "target split")
        close(
            r["paid_m"] + r["service_gap_m"], 25 * data.g["services"] + r["ordered_m"], "appropriation"
        )
        close(r["build_loss"], data.p["legacy_jobs_m"] * r["cancelled_m"], "cancelled work")
        close(
            r["fx_switch_m"],
            DESIGN["service_import_share"] * r["extra_paid_m"]
            - data.p["legacy_import_share"] * r["cancelled_m"],
            "imports",
        )
        close(
            r["financing_m"],
            r["closing_debt_m"]
            - data.a["imf"]["debt_bn"] * 1000
            + r["closing_arrears_m"]
            + data.p["cash_buffer_m"]
            - r["closing_contingency_m"],
            "treasury",
        )
        close(
            fsum(
                r[k] for k in ("programme_capital_m", "contracts_m", "existing_m", "other_programme_m")
            ),
            25000,
            "programme",
        )
        require(
            0 <= r["extra_paid_m"] <= r["ordered_m"] + TOL
            and r["ordered_m"] <= r["cancelled_m"] + TOL
            and r["cancelled_m"] <= spec["cap"] * r["ordinary_m"] + TOL,
            "untendered capital",
        )
        require(
            0 <= r["service_jobs"] <= spec["jobs_m"] * r["extra_paid_m"] + TOL,
            "paid service employment",
        )
        require(
            0 <= r["unpaid_months"] <= r["missed_months"] <= 300
            and 0 <= r["worst_access"] <= r["access_2051"] <= 1,
            "access or missed months",
        )
        require(
            (r["missed_months"] == 0) == (r["service_gap_m"] + r["unbudgeted_m"] < TOL), "target months"
        )
        require(
            0 <= r["closing_arrears_m"] <= r["peak_arrears_m"] and r["peak_arrears_m"] + TOL >= 0,
            "arrears",
        )
        if not spec["brake"]:
            close(r["cancelled_m"], r["ordered_m"], "cancelled allocation")
    for n, key in enumerate(keys()):
        line = annual[25 * n : 25 * (n + 1)]
        ref = lookup[(0, *key)]
        for t, y in enumerate(line, 2027):
            require(
                key == (y["population"], y["package"], y["rule"]) and y["year"] == t,
                "reference timeline",
            )
            close(y["residents"] * y["paid_usd_person"] / 1e6, y["service_paid_m"], "per resident")
            close(
                y["service_paid_m"] + y["service_gap"],
                data.g["services"] + y["service_order_m"],
                "annual service",
            )
        for acc, src in [
            ("paid_m", "service_paid_m"),
            ("cancelled_m", "cancelled_m"),
            ("job_years", "employment"),
            ("gap_m", "household_gap"),
            ("service_gap_m", "service_gap"),
        ]:
            close(ref[acc], fsum(y[src] for y in line), acc)
        close(ref["paid_2051_usd_person"], line[-1]["paid_usd_person"], "2051 payment")
    return lookup


def derive(rows, lookup):
    changes = []
    interactions = []
    summaries = []
    for r in rows:
        key = int(r["cell"]), r["population"], r["package"]
        label = {"cell": key[0], "population": key[1], "package": key[2]}
        fixed = lookup[(*key, "fixed")]
        if r["rule"] == "fixed":
            # Difference in differences. The two rules compete for one envelope.
            both, indexed, brake = (lookup[(*key, k)] for k in ("both", "indexed", "brake"))
            interactions.append(
                label | {k: both[k] - indexed[k] - brake[k] + fixed[k] for k in OUTCOMES}
            )
        else:
            changes.append(label | {"rule": r["rule"]} | {k: r[k] - fixed[k] for k in OUTCOMES})
    for path in DESIGN["populations"]:
        for name in ("All", *DESIGN["packages"]):
            for rule in RULES:
                group = [
                    r
                    for r in rows
                    if r["cell"]
                    and r["population"] == path
                    and r["rule"] == rule
                    and (name == "All" or name == r["package"])
                ]
                controls = [lookup[r["cell"], path, r["package"], "fixed"] for r in group]
                pairs = list(zip(group, controls, strict=True))
                summaries.append(
                    {
                        "population": path,
                        "package": name,
                        "rule": rule,
                        "cases": len(group),
                        "target_all_months": sum(not r["missed_months"] for r in group),
                        "no_unpaid_services": sum(not r["unpaid_months"] for r in group),
                        "no_arrears": sum(r["peak_arrears_m"] < TOL for r in group),
                        "target_without_arrears": sum(
                            not r["missed_months"] and r["peak_arrears_m"] < TOL for r in group
                        ),
                        "target_and_debt_held": sum(
                            not r["missed_months"]
                            and r["peak_arrears_m"] < TOL
                            and r["closing_debt_m"] <= 129500 + TOL
                            for r in group
                        ),
                        "higher_access": sum(
                            r["access_2051"] > b["access_2051"] + TOL for r, b in pairs
                        ),
                        "more_job_years": sum(r["job_years"] > b["job_years"] + 1 for r, b in pairs),
                        "lower_household_gap": sum(r["gap_m"] < b["gap_m"] - TOL for r, b in pairs),
                        "lower_peak_arrears": sum(
                            r["peak_arrears_m"] < b["peak_arrears_m"] - TOL for r, b in pairs
                        ),
                        **{
                            "median_change_" + k: median(r[k] - b[k] for r, b in pairs)
                            for k in OUTCOMES
                        },
                    }
                )
    return {
        "changes.csv": csv_bytes(changes),
        "interactions.csv": csv_bytes(interactions),
        "summary.csv": csv_bytes(summaries),
        "reference.csv": csv_bytes([r for r in rows if not r["cell"]]),
    }


def report(directory, check):
    rows = list(read(directory / "runs.csv"))
    lookup = validate(rows, list(read(directory / "annual.csv")))
    residuals = json.loads((directory / "residuals.json").read_bytes())
    require(
        set(residuals) == set(RESIDUALS) and all(0 <= x < TOL for x in residuals.values()),
        "balance error",
    )
    results = derive(rows, lookup)
    receipt = {
        "runs": len(rows),
        "months": 300 * len(rows),
        "wallet_months": 54 * 300 * len(rows),
        "controls": 516,
        "inputs": sources()
        | {
            str(p.relative_to(HERE)): digest(p)
            for p in (PRIOR, ROOT / "analyse.py", HERE / "sweep/analyse.py")
        },
        "raw": {k: digest(directory / k) for k in ("runs.csv", "annual.csv", "residuals.json")},
        "derived": {k: sha256(v).hexdigest() for k, v in results.items()},
    }
    results["receipt.json"] = (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode()
    for k, v in results.items():
        if check:
            require((directory / k).read_bytes() == v, "changed " + k)
        else:
            (directory / k).write_bytes(v)
    print("Verified 6,192 runs, 516 household controls, 5,160 matched changes and 1,032 interactions")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report(args.directory, args.check)
