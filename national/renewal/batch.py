"""Compare renewal contracts inside a fixed public investment allowance."""

import argparse
import csv
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from math import fsum
from pathlib import Path

from comparison import compare
from inputs.transition import RESIDUALS, require
from model import Data, simulate
from sweep.batch import SPEC, settings

ROOT = Path(__file__).resolve().parent
DESIGN = json.loads((ROOT / "design.json").read_bytes())
LIMITS = DESIGN["programme_limits_m"]
RULES = DESIGN["deposit_activity_floors"]
PACKAGES = SPEC["packages"][1:]
EPS = 1e-6


def conditions():
    """Use stable cell numbers from the earlier grid. Cell 0 is a separate reference."""
    yield 0, DESIGN["reference"]
    for i, row in settings():
        if all(row[k] == v for k, v in DESIGN["fixed_from_sweep"].items()):
            yield i, row


def policies():
    yield "Continuation", 0, "ordinary"
    for name in PACKAGES:
        for cap in LIMITS:
            for rule in RULES:
                yield name, cap, rule


def simulate_policy(base, values, name, cap, rule):
    data = copy(base)
    data.p = base.p.copy()
    if cap:
        data.p["programme_limit_m"] = cap
    if RULES[rule] is not None:
        data.p["deposit_activity_floor"] = RULES[rule]
    return simulate(
        data,
        name,
        DESIGN["scenario"],
        windows={k: (*SPEC["axes"][k]["years"], v) for k, v in values.items()},
    )


def evaluate(base, setting, name, cap, rule, baseline):
    run = simulate_policy(base, setting[1], name, cap, rule)
    return measure(base, setting, name, cap, rule, baseline, run)


def measure(base, setting, name, cap, rule, baseline, run):
    """Apply the same 25-year tests to related policy experiments."""
    i, values = setting
    annual = run["annual"]
    require(len(annual) == 25 and len(run["monthly"]) == 300, "incomplete run")
    if baseline is None:
        require(name == "Continuation", "missing comparator")
        baseline = annual
    match = compare(name, DESIGN["scenario"], annual, baseline)
    floor = RULES[rule]
    active = Counter()
    support = Counter()
    installed = []
    for firm in run["firms"]:
        amount = firm.get("deposit_support", 0)
        if amount:
            require(
                floor is not None and firm["activity"] >= floor and firm["delivered"] > 0,
                "ineligible deposit",
            )
            require(amount <= min(firm["contract"], firm["renewal_deposit"]) + EPS, "unfunded deposit")
        support[firm["year"]] += amount
        if firm["installed"] > EPS:
            installed.append(firm["activity"])
        if firm["delivered"] > EPS:
            active[firm["year"]] += 1
    detail = []
    first = None
    for y in annual:
        require(
            y["ceiling"] == 1000 and y["contract"] <= 480 + EPS and y["legacy"] >= -EPS, "budget change"
        )
        allocation = sum(y[k] for k in ("committed", "training", "overlap", "protection"))
        require(
            allocation <= cap + EPS and abs(allocation + y["legacy"] + y["contract"] - 1000) < EPS,
            "unfunded public expenditure",
        )
        if first is None and y["renewal_due"] > EPS:
            first = y
        if i == 0:
            detail.append(
                {
                    "package": name,
                    "limit_m": cap,
                    "rule": rule,
                    "year": y["year"],
                    "programme_m": allocation,
                    "contracts_m": y["contract"],
                    "deposit_support_m": support[y["year"]],
                    "inherited_m": y["legacy"],
                    "due_m": y["renewal_due"],
                    "from_funds_m": y["renewal"],
                    "from_budget_m": y["public_renewal"],
                    "lapsed_m": y["lapsed"],
                    "closing_fund_m": y["fund"],
                    "missing_deposit_m": y["unprovided"],
                    "deferred_maintenance_m": y["maintenance_deferred"],
                    "operator_gap_m": y["operating_gap"],
                    "arrears_m": y["arrears"],
                    "unmet_spending_m": y["household_gap"],
                    "jobs": y["employment"],
                    "bill_relief_m": y["bill_relief"],
                }
            )
    sectors = len(base.p["packages"][name])
    row = dict(
        cell=i,
        **values,
        limit_m=cap,
        rule=rule,
        **match,
        deposit_support_m=fsum(support.values()),
        maintenance_deferred_m=fsum(y["maintenance_deferred"] for y in annual),
        worst_activity=min(installed, default=0),
        all_components_years=sum(active[y["year"]] == sectors for y in annual) if sectors else 0,
        years_due=sum(y["renewal_due"] > EPS for y in annual),
        first_due_m=first["renewal_due"] if first else 0,
        first_unreplaced_m=first["lapsed"] if first else 0,
        extra_closing_jobs=annual[-1]["employment"] - baseline[-1]["employment"],
        lowest_essential_pct=100 * min(y["essential"] for y in annual),
    )
    errors = {k: max(abs(m[k + "_residual"]) for m in run["monthly"]) for k in RESIDUALS}
    return row, detail, errors, baseline


def one_setting(setting):
    data = Data()
    rows = []
    history = []
    maxima = dict.fromkeys(RESIDUALS, 0)
    baseline = None
    for name, cap, rule in policies():
        try:
            row, detail, errors, baseline = evaluate(data, setting, name, cap, rule, baseline)
        except ValueError as e:
            raise ValueError(f"cell {setting[0]}, {name}, {cap}, {rule}: {e}") from e
        rows.append(row)
        history.extend(detail)
        for k, v in errors.items():
            maxima[k] = max(maxima[k], v)
    return rows, history, maxima


def writer(file, rows):
    w = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return w


def build(out, workers):
    require(workers > 0, "positive worker count required")
    out.mkdir(parents=True, exist_ok=False)
    maxima = dict.fromkeys(RESIDUALS, 0)
    partial = out / "runs.partial"
    with partial.open("w", newline="") as f, ProcessPoolExecutor(max_workers=workers) as pool:
        for n, (rows, detail, errors) in enumerate(pool.map(one_setting, conditions()), 1):
            if n == 1:
                table = writer(f, rows)
                with (out / "reference.csv").open("w", newline="") as history:
                    writer(history, detail)
            else:
                table.writerows(rows)
            for k, v in errors.items():
                maxima[k] = max(maxima[k], v)
            if n % 4 == 0 or n == 1 or n == 129:
                f.flush()
                print(f"{n} settings, {n * len(rows)} runs", flush=True)
    require(n == 129, "incomplete design")
    (out / "residuals.json").write_text(json.dumps(maxima, sort_keys=True, indent=2) + "\n")
    partial.rename(out / "runs.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    build(args.directory, args.workers)
