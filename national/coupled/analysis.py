"""Printable trajectories and one-change tests from the same settlement as the reader."""

import argparse
from math import fsum

from coupled.base import CASES, PUBLIC, ROOT, common, settings
from coupled.search import encode
from coupled.simulation import simulate
from inputs.transition import require

VARIANTS = {
    "as specified": {},
    "more expensive essentials": {"basket": 2148.88},
    "scarcity prices": {"prices": "scarcity"},
    "lower service throughput": {"efficiency": 0.65},
    "half service throughput": {"efficiency": 0.5},
    "higher foregone return": {"legacy_yield": 0.12},
    "no foreign project loan": {"credit_m": 0},
    "lower qualified fraction": {"qualified": 0.1},
    "lower establishment survival": {"survival": 0.35},
    "half labour capacity": {"capacity": 0.5},
    "tighter power allocation": {"power_share": 0.003},
}
TOTALS = (
    "spend_m",
    "redirected_m",
    "displaced_m",
    "contribution_m",
    "firm_change_m",
    "change_va_m",
    "imports_m",
    "care_h",
    "food_t",
    "draw_m",
    "interest_m",
    "loan_service_m",
    "maintained",
)
MEASURES = (
    "secure_h",
    "essential_pct",
    "service_pct",
    "healthy_ha",
    "low_secure_h",
    "carer_secure_h",
    "debt_m",
    "renewal_m",
    "next_upkeep_m",
    "fund_m",
)
LOCAL = (
    "capital_m",
    "draw_m",
    "upkeep_m",
    "retired_m",
    "steel_t",
    "cement_t",
    "worker_h",
    "units",
    "power_gwh",
    "water_mm3",
    "transfer_m",
    "care_places",
    "care_h",
    "travel_saved_h",
    "maintained",
    "backlog",
    "participants",
    "contribution_m",
    "secure_h",
    "carer_secure_h",
)


def clean(row):
    return {k: round(v, 6) if type(v) is float else v for k, v in row.items()}


def records():
    trajectory, example, tests = [], [], []
    for f in PUBLIC:
        env = common(f)
        for name in CASES:
            focus = f == "central" and name in {"reference", "baghdad"}
            plan = simulate(
                env, settings(name), keep=range(2027, 2052) if focus else ()
            )
            for n in plan["annual"]:
                row = {"case": name, "future": f, "year": n["year"]} | {
                    k: n[k]
                    for k in MEASURES
                    + TOTALS
                    + (
                        "reference_access_pct",
                        "programme_arrears_m",
                        "overdue_m",
                        "external_gap_m",
                        "lost_h",
                        "worker_h",
                        "household_purchases_m",
                        "total_debt_m",
                        "old_arrears_m",
                    )
                }
                trajectory.append(clean(row))
                if focus:
                    area = next(
                        a
                        for a in plan["areas"]
                        if a["area"] == "Baghdad" and a["year"] == n["year"]
                    )
                    example.append(
                        clean(
                            row
                            | {"baghdad_" + k: area.get(k, 0.0) for k in LOCAL}
                            | {
                                "other_areas_contribution_m": n["contribution_m"]
                                - area["contribution_m"]
                            }
                        )
                    )
    env = common("central")
    for label, change in VARIANTS.items():
        rows = simulate(env, settings("expansion", change))["annual"]
        tests.append(
            clean(
                {
                    "change": label,
                    "field": next(iter(change), "base"),
                    "setting": next(iter(change.values()), "base"),
                    "start_h": rows[0]["secure_h"],
                    "delta_h": rows[-1]["secure_h"] - rows[0]["secure_h"],
                }
                | {k: rows[-1][k] for k in MEASURES}
                | {"total_" + k: fsum(r[k] for r in rows) for k in TOTALS}
            )
        )
    return {
        "trajectory.csv": trajectory,
        "baghdad.csv": example,
        "sensitivity.csv": tests,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for filename, rows in records().items():
        target = ROOT / filename
        data = encode(rows)
        if args.check:
            require(target.read_bytes() == data, "stale " + filename)
        else:
            target.write_bytes(data)
