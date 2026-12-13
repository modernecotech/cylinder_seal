"""Hold the power allocation constant when assessing the effect of buying machines."""

import argparse
from math import fsum
from itertools import product
from coupled.search import encode
from inputs.ensemble import batches
from inputs.transition import require
from transition.config import ROOT, FUTURES, LABELS
from transition.pathway import run
from transition.pinned.settlement import same_production
from transition.public import PHYSICAL


def records(key):
    future, hold = key
    rows = []
    for share in (0, 0.25, 0.5, 0.75, 1):
        settings = dict(protect_first=1, new_supply_share=share, hold=hold)
        ref = run(
            future, "near", "citizen", "learning", settings | {"automation_m": 0}
        )["annual"]
        quantities = None
        for owner in LABELS["policies"]:
            annual = run(future, "near", owner, "learning", settings)["annual"]
            if quantities is None:
                quantities = annual
            else:
                same_production(quantities, annual, PHYSICAL)
            for a, b in zip(annual, ref, strict=True):
                require(
                    a["year"] == b["year"] and b["lost_income_m"] == 0,
                    "reference changed",
                )
                require(
                    a["new_power_used_gwh"] <= a["new_power_pool_gwh"] + 1e-6
                    and a["new_power_pool_gwh"]
                    <= a["delivered_gwh"] * share * 0.12 + 1e-6,
                    "unavailable power",
                )
            end = annual[-1]
            rows.append(
                dict(
                    future=future,
                    policy=owner,
                    hold=hold,
                    new_supply_share=share,
                    first_reassignment=next(
                        (r["year"] for r in annual if r["new_power_used_gwh"] > 1e-6),
                        "",
                    ),
                    **{
                        "end_" + k: round(end[k], 6)
                        for k in (
                            "task_deferred_m",
                            "overdue_m",
                            "held_m",
                            "reserve_m",
                            "dividend_m",
                            "delivered_gwh",
                            "old_power_pool_gwh",
                            "new_power_pool_gwh",
                            "new_power_used_gwh",
                            "unmet_gwh",
                            "automation_gwh",
                            "automated_pct",
                            "service_pct",
                            "secure_h",
                            "low_secure_h",
                            "carer_secure_h",
                            "water_mm3",
                            "total_debt_m",
                            "unrecovered_m",
                            "healthy_ha",
                            "participants",
                        )
                    },
                    **{
                        "no_orders_end_" + k: round(ref[-1][k], 6)
                        for k in (
                            "low_secure_h",
                            "secure_h",
                            "service_pct",
                            "unmet_gwh",
                        )
                    },
                    **{
                        "total_" + k: round(fsum(r[k] for r in annual), 6)
                        for k in (
                            "new_power_used_gwh",
                            "automation_m",
                            "compensation_gap_m",
                            "input_m",
                        )
                    },
                )
            )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = encode(
        [
            r
            for group in batches(records, product(FUTURES, (1, 0)), args.jobs)
            for r in group
        ]
    )
    dest = ROOT / "power.csv"
    if not args.check:
        dest.write_bytes(data)
    require(dest.read_bytes() == data, "power comparison changed")
