"""Test central service purchases against a fixed 2027 amount per resident."""

import json
from copy import copy
from functools import lru_cache
from math import isfinite

from engine import NATIONAL
from finance import treasury
from inputs.transition import require
from engine.opening import headroom
from people import advance

ROOT = NATIONAL / "services"
DESIGN = json.loads((NATIONAL / "inputs" / "public_services.json").read_bytes())
RULES = DESIGN["rules"]


@lru_cache
def match_births(ages, migration, target):
    """Single constant birth rate for a sensitivity matching one published population point."""

    def projected(birth):
        result = ages
        for _ in range(2050 - 2027):
            result, _ = advance(result, {"birth": birth, "migration": migration})
        return sum(result)

    lo, hi = 0.01, 0.04
    require(projected(lo) <= target <= projected(hi), "population outside birth-rate range")
    for _ in range(50):
        mid = (lo + hi) / 2
        if projected(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def configure(base, population, rule, **changes):
    require(population in DESIGN["populations"] and rule in RULES, "unknown service policy or path")
    require(changes.keys() <= RULES[rule].keys(), "unknown service override")
    policy = RULES[rule] | changes
    for key, limit in [("cap", 0.4), ("cover", 1), ("jobs_m", 75)]:
        value = policy[key]
        require(
            type(value) in (float, int) and isfinite(value) and 0 <= value <= limit, "invalid " + key
        )
    share = DESIGN["service_import_share"]
    require(
        type(policy["brake"]) is bool
        and 0 <= share <= 1
        and policy["jobs_m"] * base.p["wage_usd_y"] / 1e6 + share <= 1,
        "service costs or switch",
    )
    data = copy(base)
    options = base.p["defaults"].copy()
    if population == "medium":
        options["birth"] = match_births(
            tuple(base.a["census"]["ages"]), options["migration"], DESIGN["medium_residents_2050"]
        )
    data.p = base.p | {"service_rule": policy, "defaults": options, "service_import_share": share}
    return data


def authorise(d, state, case, city, pop, plan, firm, essential):
    """Tender once. Price paid staffing using this year's twelve bank settlements on copied stocks."""
    rule = d.p["service_rule"]
    ordinary = (headroom(d, city["year"]) - d.p["annual_ceiling_m"]) / 12
    cap = ordinary * rule["cap"]
    target = d.g["services"] * pop / 12
    order = min(cap, max(0, target - d.g["services"] / 12) * rule["cover"])
    stop = rule["brake"] and (case["oil"] * case["remittance"] < 1 or state["arrears"] > 1e-6)
    cancelled = cap if stop else order
    require(0 <= order <= cancelled <= ordinary, "unfunded tender")
    state["service_plan"] = {
        "ordinary_base_m": ordinary,
        "service_target_m": target,
        "service_order_m": order,
        "cancelled_m": cancelled,
    }
    trial = state.copy()
    paid = 0
    for _ in range(12):
        previous = trial["arrears"]
        treasury(d, trial, case, plan, firm)
        gap = max(0, trial["arrears"] - previous - (ordinary - cancelled))
        paid += max(0, order - gap)
    return {
        "finance_brake": int(stop),
        "funded_extra_m": paid,
        "service_jobs": paid * rule["jobs_m"] * essential,
        "lost_build_jobs": 12 * cancelled * d.p["legacy_jobs_m"],
    }
