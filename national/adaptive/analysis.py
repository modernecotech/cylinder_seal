"""One-assumption controls and annual public summaries for the technology study."""

import argparse
import json
from statistics import fmean

from adaptive.integration import simulate
from adaptive.scenarios import FUTURES, PROFILES, ROOT, common, environment, policy
from coupled.search import encode
from inputs.transition import require

CONTROL = {
    "embargo": [
        {"inventory": 0},
        {"inventory": 4},
        {"autonomy": 0},
        {"equipment_gwh": 750},
        {"research_m": 0},
        {"ownership": 0},
        {"ownership": 1},
    ],
    "research": [
        {"equipment_gwh": 250},
        {"equipment_gwh": 750},
        {"equipment_hours": 50000000},
        {"research_m": 10},
        {"research_m": 70},
        {"dependent": 0},
    ],
    "breakthrough": [
        {"energy_hurdle": 2.1},
        {"energy_hurdle": 1},
        {"energy": "none"},
        {"power_m": 1400},
        {"grid_mm3": 0.4},
        {"programme_first": True},
    ],
    "overlap": [{"programme_first": True}, {"technology_m": 750}, {"energy": "none"}],
}


def describe(name, plan, a):
    def total(k):
        return sum(r[k] for r in a)

    def average(k):
        return fmean(r[k] for r in a)

    def first(k):
        return next((r["year"] for r in a if r[k] > 0), "")

    row = {
        "future": name,
        "plan": plan,
        "mean_delivery_pct": average("delivery_pct"),
        "low_delivery_pct": min(r["delivery_pct"] for r in a),
        "mean_secure_h": average("secure_h"),
        "start_h": a[0]["secure_h"],
        "first_firm_year": first("firm_mw"),
        "option_years": total("options"),
        "mean_skill": fmean(fmean(r["capabilities"].values()) for r in a),
    }
    row.update(
        {
            "total_" + k: total(k)
            for k in [
                "research_m",
                "trials",
                "failed",
                "failed_m",
                "tech_m",
                "tech_fx_m",
                "redirected_m",
                "tech_gwh",
                "tech_mm3",
                "tech_hours",
                "delivered_gwh",
                "supply_gwh",
                "oil_m",
                "diverted_mm3",
                "contribution_m",
                "change_va_m",
                "deferred_m",
            ]
        }
    )
    row.update(
        {
            "end_" + k: a[-1][k]
            for k in [
                "secure_h",
                "low_secure_h",
                "carer_secure_h",
                "owner_secure_h",
                "delivery_pct",
                "compute_pct",
                "options",
                "healthy_ha",
                "service_pct",
                "water_short_mm3",
                "unmet_gwh",
                "total_debt_m",
                "external_gap_m",
                "old_arrears_m",
                "next_upkeep_m",
                "renewal_m",
                "finish_m",
            ]
        }
    )
    return {k: round(v, 5) if isinstance(v, float) else v for k, v in row.items()}


def tables():
    rows = json.loads((ROOT / "public.json").read_bytes())["rows"]
    summaries = [
        describe(w, k, [r for r in rows if r["future"] == w and r["plan"] == k])
        for w in FUTURES
        for k in PROFILES
    ]
    contrasts = []
    for w, changes in CONTROL.items():
        for c in [{}] + changes:
            contrasts.append(
                describe(
                    w,
                    json.dumps(c, sort_keys=True),
                    simulate(common(w), policy("adaptive", c))["annual"],
                )
            )
    for w, events in [
        ("research", {"2031": {"quality": 1.15}}),
        ("breakthrough", {"2033": {"oil": 1}}),
        ("breakthrough", {"2044": {"quality": 0.55}}),
        ("embargo", {"2034": {"chips": 1}}),
        ("embargo", {"2034": {"software": 1}}),
        ("embargo", {"2034": {"parts": 1}}),
        ("overlap", {"2034": {"oil": 1}}),
    ]:
        contrasts.append(
            describe(
                w,
                json.dumps(events, sort_keys=True),
                simulate(environment(w, events), policy("adaptive"))["annual"],
            )
        )
    provision = []
    for w in FUTURES:
        for target in (7600, 9600, 11800):
            for power in (500, 750):
                changes = {
                    "budget_m": 13800,
                    "service_m": target,
                    "equipment_gwh": power,
                }
                plan = simulate(common(w), policy("adaptive", changes))
                provision.append(changes | describe(w, "adaptive", plan["annual"]))
    return {
        "named.csv": summaries,
        "controls.csv": contrasts,
        "provision.csv": provision,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, records in tables().items():
        path = ROOT / name
        if not args.check:
            path.write_bytes(encode(records))
        require(encode(records) == path.read_bytes(), "stale " + name)
