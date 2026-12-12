"""Exercise seven maintenance rules on the matched renewal settings."""

import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import fsum
from pathlib import Path

from inputs.transition import RESIDUALS, require
from model import Data
from renewal.batch import EPS, PACKAGES, conditions, measure, writer
from upkeep import CAPS, DESIGN, MODES, run


def policies():
    yield "Continuation", 0, "standard"
    for name in PACKAGES:
        for cap in CAPS:
            for mode in MODES:
                yield name, cap, mode


def evaluate(base, setting, name, cap, mode, baseline):
    x = run(base, setting[1], name, cap, mode)
    return measure_run(base, setting, name, cap, mode, baseline, x)


def measure_run(base, setting, name, cap, mode, baseline, x):
    """Retain the same eligibility and cash checks in paired portfolio experiments."""
    rule = "half" if cap else "ordinary"
    row, _, errors, baseline = measure(base, setting, name, cap, rule, baseline, x)
    annual = x["annual"]
    firms = x["firms"]
    by_year = Counter()
    limits = Counter()
    for s in firms:
        y = s["year"]
        for k in (
            "visit_work",
            "visit_cost",
            "visit_power",
            "visit_jobs",
            "visit_parts",
            "visit_imports",
        ):
            by_year[y, k] += s.get(k, 0)
        if s["deferred_upkeep"] > EPS:
            limits[s.get("visit_limit", "standard")] += s["deferred_upkeep"]
        require(
            s.get("visit_cost", 0) + s.get("deposit_support", 0) <= s["contract"] + EPS,
            "contract components",
        )
        require(
            abs(
                s["maintenance_due"] * (1 - s["activity"])
                - s.get("visit_work", 0)
                - s["deferred_upkeep"]
            )
            < EPS,
            "maintenance mismatch",
        )
    for a in x["applications"]:
        released = a.get("held_renewal_m", 0)
        if released:
            require(
                MODES[mode][0] and a["id"] in DESIGN["essential"] and a["capital_m"] <= EPS,
                "unauthorised release",
            )
        by_year[a["year"], "released"] += released
    for m in x["monthly"]:
        by_year[m["year"], "metered"] += m.get("visit_gwh", 0)
    for a in annual:
        y = a["year"]
        require(by_year[y, "visit_jobs"] <= MODES[mode][1] + EPS, "crew cap")
        require(abs(by_year[y, "metered"] - by_year[y, "visit_power"]) < EPS, "unmetered maintenance")
        if by_year[y, "released"] > EPS:
            prior = annual[y - 2028]
            require(
                y > 2027
                and prior["access"] < base.p["access_floor"]
                and prior["wage_cover"] >= base.p["wage_floor"]
                and max(prior["arrears"], prior["external_gap"], a["committed"]) <= EPS
                and by_year[y, "released"] <= prior["fund"] + EPS,
                "unsafe release during hold",
            )

    def total(k):
        return fsum(by_year[y["year"], k] for y in annual)

    def change(k):
        return fsum(a[k] - b[k] for a, b in zip(annual, baseline, strict=True))

    row.update(
        mode=mode,
        release_m=total("released"),
        visit_work_m=total("visit_work"),
        visit_contract_m=total("visit_cost"),
        visit_jobs=total("visit_jobs"),
        visit_power_gwh=total("visit_power"),
        visit_parts_t=total("visit_parts"),
        visit_imports_m=total("visit_imports"),
        extra_unmet_spending_m=change("household_gap"),
        extra_purchases_m=change("actual_spending"),
        extra_access_pp=100 * change("access") / 25,
        min_wage_cover=min(a["wage_cover"] for a in annual),
    )
    for k in ("roster", "contract", "technicians", "imports", "port", "offpeak", "none", "standard"):
        row["missed_" + k + "_m"] = limits[k]
    return row, errors, baseline


def one(setting):
    d = Data()
    rows = []
    base = None
    maxima = dict.fromkeys(RESIDUALS, 0)
    for name, cap, mode in policies():
        try:
            r, errors, base = evaluate(d, setting, name, cap, mode, base)
        except Exception as e:
            raise ValueError((setting[0], name, cap, mode)) from e
        rows.append(r)
        for k, v in errors.items():
            maxima[k] = max(maxima[k], v)
    return rows, maxima


def build(out, workers):
    require(workers > 0, "positive worker count required")
    out.mkdir(parents=True, exist_ok=False)
    maxima = dict.fromkeys(RESIDUALS, 0)
    partial = out / "runs.partial"
    with partial.open("w", newline="") as f, ProcessPoolExecutor(max_workers=workers) as pool:
        for n, (rows, errors) in enumerate(pool.map(one, conditions()), 1):
            if n == 1:
                table = writer(f, rows)
            else:
                table.writerows(rows)
            for k, v in errors.items():
                maxima[k] = max(maxima[k], v)
            if n == 1 or n % 4 == 0 or n == 129:
                f.flush()
                print(n, "settings", n * len(rows), "runs", flush=True)
    require(n == 129 and n * len(rows) == 16383, "incomplete design")
    (out / "residuals.json").write_text(json.dumps(maxima, sort_keys=True, indent=2) + "\n")
    partial.rename(out / "runs.csv")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--workers", type=int, default=4)
    args = cli.parse_args()
    build(args.directory, args.workers)
