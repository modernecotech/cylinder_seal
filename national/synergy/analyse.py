"""Verify matched settings and compare joint allocations with two distinct benchmarks."""

import argparse
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median

from inputs.transition import RESIDUALS, require
from model import HERE
from renewal.analyse import balance
from renewal.batch import EPS, conditions
from run import digest
from sweep.analyse import csv_bytes
from synergy import MODE, PAIRS, ROOT, policies
from synergy.batch import provenance
from upkeep.analyse import POLICY, flags, read

PRIOR = HERE / "upkeep/data/runs.csv"
# Incremental changes from matched Continuation, or totals zero in Continuation.
METRICS = (
    "extra_job_years",
    "extra_bill_relief_m",
    "extra_unmet_spending_m",
    "extra_imports_m",
    "extra_water_mm3",
    "mean_reliability_change_pp",
    "contract_m",
    "capital_m",
    "unreplaced_m",
    "maintenance_deferred_m",
    "extra_ai_user_years",
)
JOBS = "extra_job_years"
BILLS = "extra_bill_relief_m"


def validate(rows):
    require(len(rows) == 12900, "incomplete study")
    prior = {
        (r["cell"], r["package"], r["limit_m"]): r
        for r in read(PRIOR)
        if r["mode"] == MODE or not r["limit_m"]
    }
    require(len(prior) == 2451, "missing upkeep controls")
    expected = ((i, values, k, c, int(link)) for i, values in conditions() for k, c, link in policies())
    for r, (cell, values, name, cap, link) in zip(rows, expected, strict=True):
        require(
            (r["cell"], r["package"], r["limit_m"], r["freight_link"]) == (cell, name, cap, link)
            and all(r[k] == v for k, v in values.items())
            and r["mode"] == (MODE if cap else "standard")
            and r["rule"] == ("half" if cap else "ordinary")
            and r["scenario"] == "Renewal first",
            "setting or policy mismatch",
        )
        if name not in PAIRS and link:
            old = prior.pop((cell, name, cap))
            require(all(r[k] == v for k, v in old.items()), "upkeep control drift")
        balance(r, "authorization_m", ["capital_m", "other_transition_m", "existing_m", "contract_m"])
        balance(r, "renewal_due_m", ["unreplaced_m", "renewal_from_funds_m", "renewal_from_budget_m"])
        require(
            r["authorization_m"] == 25000
            and r["existing_m"] >= -EPS
            and r["capital_m"] + r["other_transition_m"] <= 25 * cap + EPS
            and r["visit_contract_m"] + r["deposit_support_m"]
            <= r["contract_m"] + EPS
            <= 12000 + 2 * EPS,
            "duplicate allowance or unpaid contract",
        )
        require(
            r["hub_share"] == link * POLICY["extensions"]["hub_share"]
            and 0 <= r["additional_room_t"] <= r["hub_share"] * r["freight_handled_t"] + EPS,
            "unearned hub capacity",
        )
        if not cap:
            base = r
            require(all(abs(r[k]) <= EPS for k in METRICS), "non-zero benchmark")
        require(
            abs(r["closing_employment"] - base["closing_employment"] - r["extra_closing_jobs"]) <= EPS,
            "employment comparison",
        )
    require(not prior, "missing control")


def paired(r, lookup):
    cell, name, cap = r["cell"], r["package"], r["limit_m"]
    a, b = PAIRS[name]
    left, right = lookup[cell, a, cap], lookup[cell, b, cap]
    midpoint = {k: r[k] - (left[k] + right[k]) / 2 for k in METRICS}
    # Use only changes from baseline, never sum two national incomes or stocks.
    split = {
        k: r[k] - (lookup[cell, a, 65][k] + lookup[cell, b, 65][k]) if cap == 130 else ""
        for k in METRICS
    }
    f = flags(r)
    return {
        "cell": cell,
        "package": name,
        "limit_m": cap,
        "protected": int(f["protected"]),
        "shared": int(f["shared"]),
        "above_midpoint": int(midpoint[JOBS] > 1 and midpoint[BILLS] > 0.001),
        "above_both": int(
            r[JOBS] > max(left[JOBS], right[JOBS]) + 1
            and r[BILLS] > max(left[BILLS], right[BILLS]) + 0.001
        ),
        "above_split": int(split[JOBS] > 1 and split[BILLS] > 0.001) if cap == 130 else "",
        "parent_protections": int(flags(left)["protected"]) + int(flags(right)["protected"]),
        **{k: r[k] for k in METRICS},
        **{"vs_mean_" + k: v for k, v in midpoint.items()},
        **{"vs_split_" + k: v for k, v in split.items()},
    }


def summary(group):
    half = group[0]["limit_m"] == 130
    return {
        "runs": len(group),
        **{
            k: sum(r[k] for r in group) for k in ("protected", "shared", "above_midpoint", "above_both")
        },
        "shared_above_midpoint": sum(r["shared"] * r["above_midpoint"] for r in group),
        "shared_above_both": sum(r["shared"] * r["above_both"] for r in group),
        "above_split": sum(r["above_split"] for r in group) if half else "",
        "shared_above_split": sum(r["above_split"] * r["shared"] for r in group) if half else "",
        **{"median_" + k: median(r[k] for r in group) for k in METRICS},
        **{"median_vs_mean_" + k: median(r["vs_mean_" + k] for r in group) for k in METRICS},
    }


def tables(rows):
    lookup = {(r["cell"], r["package"], r["limit_m"]): r for r in rows if r["freight_link"]}
    groups = defaultdict(list)
    reference = []
    pairs = []
    hub = []
    for r in rows:
        cell, name, cap = r["cell"], r["package"], r["limit_m"]
        if not r["freight_link"]:
            on = lookup[cell, name, cap]
            delta = {
                k: on[k] - r[k]
                for k in (*METRICS, "port_used_t", "port_limited_bids", "freight_handled_t")
            }
            hub.append(
                {
                    "cell": cell,
                    "package": name,
                    "port_capacity_t": r["port_capacity_t"],
                    "additional_room_t": on["additional_room_t"],
                    "protected_with": int(flags(on)["protected"]),
                    "protected_without": int(flags(r)["protected"]),
                    **{"change_" + k: v for k, v in delta.items()},
                }
            )
        elif name in PAIRS:
            entry = paired(r, lookup)
            if cell == 0:
                reference.append(entry)
            else:
                pairs.append(entry)
                for label in ("All", name):
                    groups[label, cap].append(entry)
    require((len(pairs), len(reference), len(hub)) == (9216, 72, 1161), "comparison count")
    summaries = [{"package": p, "limit_m": c, **summary(g)} for (p, c), g in groups.items()]
    return {
        k + ".csv": csv_bytes(v)
        for k, v in {
            "pairs": pairs,
            "reference": reference,
            "freight": hub,
            "summary": summaries,
        }.items()
    }


def report(directory, check):
    rows = list(read(directory / "runs.csv"))
    validate(rows)
    errors = json.loads((directory / "residuals.json").read_bytes())
    require(
        set(errors) == set(RESIDUALS) and all(0 <= v < 1e-5 for v in errors.values()), "unbalanced run"
    )
    outputs = tables(rows)
    sources = [
        PRIOR,
        HERE / "upkeep/analyse.py",
        HERE / "renewal/analyse.py",
        HERE / "sweep/analyse.py",
        ROOT / "analyse.py",
        ROOT / "case.py",
        HERE / "renewal/case.py",
    ]
    receipt = {
        "runs": len(rows),
        "months": 300 * len(rows),
        "controls": 2451,
        "inputs": provenance(),
        "study": {str(k.relative_to(HERE)): digest(k) for k in sources},
        "raw": {k: digest(directory / k) for k in ("runs.csv", "residuals.json")},
        "derived": {k: sha256(v).hexdigest() for k, v in outputs.items()},
    }
    outputs["receipt.json"] = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    for key, result in outputs.items():
        if check:
            require((directory / key).read_bytes() == result, "drift in " + key)
        else:
            (directory / key).write_bytes(result)
    print("Verified 12,900 cases, 2,451 controls, 9,288 joint programmes and 1,161 freight comparisons")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report(args.directory, args.check)
