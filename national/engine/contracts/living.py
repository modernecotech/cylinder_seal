"""Incidence of a settled annual account. No second programme, payroll or dividends."""

import json
from math import isclose, isfinite
from numbers import Real

from inputs.transition import require
from engine.social.economy import GROUPS, WEIGHTS, distribute, mean
from engine.social.policy import DESIGN

LABOUR = distribute(1, (1.25, 0.6, 1, 0.9))
PAID = 14
PERSONAL = 77
CHOICE = DESIGN["defaults"]["hours_choice"]


def _valid(x):
    return isinstance(x, Real) and not isinstance(x, bool) and isfinite(x)


def _adjustment(dependents):
    return 1 + 0.22 * (dependents - 0.5)


def _affordable(cash, cost):
    """Share clearing the threshold under society's uniform within-group assumption."""
    return max(0, min(1, (1.45 - cost / cash) / 0.9)) if cash > 0 else 0


def households(
    a,
    *,
    income_m,
    labour_h,
    care_h,
    service,
    adult_m,
    basket,
    ownership,
    travel_h,
    price,
    baseline_m,
    worker_cash_m,
    owner_cash_m,
    automation,
):
    """Allocate a location's annual USD millions and absolute hour changes.

    labour_h is already net of automation. care_h is effective relief available.
    Returns per-adult weekly hours, annual USD and percentages for four groups
    and their weighted mean. Negative incidence remains visible.
    """
    dependents = a["dependents"]
    low, other, owner = a["incomes"]
    values = (
        low,
        other,
        owner,
        dependents,
        income_m,
        baseline_m,
        worker_cash_m,
        owner_cash_m,
        labour_h,
        care_h,
        adult_m,
        basket,
        service,
        price,
        ownership,
        travel_h,
        automation,
    )
    require(all(_valid(v) for v in values), "non-finite or non-numeric household input")
    require(
        min(low, other, owner, dependents, care_h, travel_h, baseline_m) >= 0,
        "negative reference, care or travel",
    )
    require(
        min(adult_m, basket, price, low + other + owner) > 0,
        "missing adult population, basket, price or income weights",
    )
    require(
        all(0 <= x <= 1 for x in (service, ownership, automation)),
        "invalid service, ownership or automation share",
    )
    reference = distribute(
        1, (low, 0.72 * other, other * (0.625 - 0.15 * 0.72) / 0.475, owner)
    )
    weeks = 52e6 * adult_m
    paid = PAID + labour_h / weeks
    require(paid >= -1e-10, "lost more than all paid hours")
    # Displacement is already in the total. Only the composition depends on
    # the gross fraction automated and the mix of newly paid work.
    continued = min(max(0, paid), PAID * (1 - automation))
    added = max(0, paid - continued)
    needs = [x * (0.75 + 0.5 * dependents) for x in (6, 20, 5, 4)]
    relief = care_h / weeks
    fraction = min(1, relief / mean(needs))
    cost = basket * price * _adjustment(dependents)
    residual_m = income_m - baseline_m - worker_cash_m - owner_cash_m
    rows = []
    for i, key in enumerate(GROUPS):
        factor = reference[i]
        baseline = baseline_m * factor / adult_m
        worker = worker_cash_m * (LABOUR[i] if worker_cash_m >= 0 else factor) / adult_m
        private = (1 - ownership) / WEIGHTS[i] if key == "owner" else 0
        surplus = owner_cash_m * (ownership + private) / adult_m
        residual = residual_m * factor / adult_m
        cash = baseline + worker + surplus + residual
        hours = continued * factor + added * LABOUR[i]
        idle = max(0, PAID * factor - hours) * (1 - CHOICE)
        help_h = needs[i] * fraction
        left = needs[i] - help_h
        chosen = min((2, 5, 2, 1)[i], left)
        forced = min((6, 12, 6, 5)[i], left - chosen)
        gap = left - chosen - forced
        free = 168 - PERSONAL - hours - travel_h - forced - idle
        require(free >= chosen, f"{key} time budget exhausted")
        affordable = _affordable(cash, cost)
        secure = service * affordable * (1 - gap / needs[i])
        rows.append(
            {
                "id": key,
                "weight": WEIGHTS[i],
                "baseline": baseline,
                "worker_cash": worker,
                "owner_cash": surplus,
                "other_cash": residual,
                "disposable": cash,
                "basket_usd": cost,
                "service_pct": 100 * service,
                "affordable_pct": 100 * affordable,
                "essential_pct": 100 * secure,
                "paid_h": hours,
                "idle_h": idle,
                "care_need_h": needs[i],
                "service_care_h": help_h,
                "forced_h": forced,
                "chosen_care_h": chosen,
                "care_gap_h": gap,
                "free_h": free,
                "secure_h": free * secure,
                "travel_h": travel_h,
            }
        )
    out = {k: mean(g[k] for g in rows) for k in rows[0] if k not in ("id", "weight")}
    require(
        isclose(out["disposable"] * adult_m, income_m, abs_tol=1e-8, rel_tol=1e-12),
        "household settlement",
    )
    require(isclose(out["paid_h"], paid, abs_tol=1e-9), "paid time settlement")
    out["unused_care_h"] = max(0, relief - mean(needs))
    out["groups"] = rows
    return out


def basket_checks():
    """Conditional currency/denominator translation, keeping the original default."""
    from engine.social.anchors import ROOT

    data = json.loads((ROOT.parent / "inputs" / "anchors.json").read_bytes())
    persons = data["census"]["people"] / sum(data["census"]["ages"][1:])
    iqds = data["imf"]["iqd_per_usd"]
    monthly = _adjustment(persons - 1) * iqds / (persons * 12)
    low, high = DESIGN["screening"]["basket"]
    return {
        "persons_per_adult": persons,
        "iqd_per_usd": iqds,
        "default_iqd_person_month": DESIGN["defaults"]["basket"] * monthly,
        "base_usd_adult_year": {
            "default": DESIGN["defaults"]["basket"],
            "low": low,
            "poverty_line_if_monthly": 136601 / monthly,
            "food_and_housing": (89500 + 61700) / monthly,
            "high": high,
        },
    }


def _replay(backdrop, profile, baskets):
    """Change one assumption at a time in the earlier society experiment."""
    from engine.social.economy import simulate

    original = backdrop["years"]
    first = original[0]
    population = first["adult_m"] * (1 + first["dependents"])
    counterfactuals = {}
    for key in ("incomes", "access", "access_denominator"):
        rows = []
        for a in original:
            if key == "access_denominator":
                # Reverse only model.py's per-capita divisor. Keep all funded
                # orders, shortfalls and physical factors on their original path.
                current = a["adult_m"] * (1 + a["dependents"])
                access = a["access"] * current / population
                require(0 <= access <= 1, "counterfactual service fraction")
                rows.append(a | {"access": access})
            else:
                rows.append(a | {key: first[key]})
        counterfactuals[key] = simulate(backdrop | {"years": rows}, profile, trace=True)
    paths = {
        key: simulate(backdrop, profile, {"basket": cost}, trace=True)
        for key, cost in baskets.items()
    }
    return [
        {
            "year": row["year"],
            "population_m": row["backdrop"]["adult_m"]
            * (1 + row["backdrop"]["dependents"]),
            "access_pct": row["backdrop"]["access"] * 100,
            "disposable": row["disposable"],
            "free_h": row["free_h"],
            "secure_h": row["secure_h"],
            "secure_h_if_2027": {
                key: values[i]["secure_h"] for key, values in counterfactuals.items()
            },
            "secure_h_by_basket": {
                key: values[i]["secure_h"] for key, values in paths.items()
            },
        }
        for i, row in enumerate(paths["default"])
    ]


def diagnosis():
    """Repeat three archived society scenarios, independently of coupled settlement."""
    from engine.social.anchors import anchor

    checks = basket_checks()
    tracks = {}
    for future, profiles in (("central", ("mixed",)), ("rapid", ("private", "shared"))):
        backdrop = anchor(future)
        for profile in profiles:
            tracks[f"{future}/{profile}"] = _replay(
                backdrop, profile, checks["base_usd_adult_year"]
            )
    return {"conversion": checks, "society_replays": tracks}


if __name__ == "__main__":
    print(json.dumps(diagnosis(), allow_nan=False, indent=2))
