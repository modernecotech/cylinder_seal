"""A paid order precedes any reduction in conventional hours."""

import json
from math import fsum, isfinite, sqrt
from pathlib import Path

from engine.technology.task_workload import quote, ration

DATA = json.loads(Path(__file__).with_suffix(".json").read_text())
USES = DATA["uses"]
TASKS = DATA["tasks"]


def _check(number, key, fraction=False):
    if (
        type(number) not in (int, float)
        or not isfinite(number)
        or number < 0
        or (fraction and number > 1)
    ):
        raise ValueError("invalid " + key)


def profile(name, overrides=None):
    """Return resolved task specifications. Per-task changes override common values."""
    options = DATA["profiles"]
    if name not in options:
        raise ValueError("unknown automation setting")
    if overrides is None:
        overrides = {}
    if not isinstance(overrides, dict):
        raise ValueError("expected task parameters")
    changed = overrides.get("tasks", {})
    if not isinstance(changed, dict) or changed.keys() - TASKS.keys():
        raise ValueError("unknown task")
    fields = {
        "adoption",
        "potential",
        "error",
        "review",
        "offline",
        "substitute",
        "downtime",
        "fx_share",
    }
    common = {k: v for k, v in overrides.items() if k != "tasks"}
    config = {}
    for key, entry in TASKS.items():
        spec = (
            DATA["defaults"]
            | entry
            | options[name]
            | {"potential": DATA["potential"][name][key]}
        )
        edit = changed.get(key, {})
        if (
            not isinstance(edit, dict)
            or (common.keys() | edit.keys()) - spec.keys()
            or "unit" in common
            or "unit" in edit
        ):
            raise ValueError("unknown task field for " + key)
        p = spec | common | edit
        for k, v in p.items():
            if k != "unit":
                _check(v, k, k in fields)
        if (
            p["pue"] < 1
            or type(p["life"]) is not int
            or p["life"] < 1
            or p["units"] == 0
        ):
            raise ValueError(
                "invalid equipment life, task frequency or facility efficiency"
            )
        for field in ("error", "review", "downtime"):
            _check(p[field] * p["quality_factor"], field, True)
        config[key] = p
    return config


def opening():
    return {"last": None, "stock": {k: [] for k in TASKS}}


def _terms(p, w):
    # Software speeds up cognitive adoption and reduces IT work per transaction.
    # It cannot eliminate the drive energy of physical machinery.
    speed = sqrt(w["ai"])
    factor = p["quality_factor"]
    physical = p["drive_kwh"] > 0
    installed = {"installed_capital": p["capital"] * p["stock_capital"]} if "stock_capital" in p else {}
    return p | installed | {
        "capital": p["capital"]
        * p["capital_factor"]
        * (w["robots"] if physical else 1),
        "adoption": p["adoption"] if physical else min(1, p["adoption"] * speed),
        "it_kwh": p["it_kwh"] * p.get("it_factor", p["energy_factor"]) / speed,
        "drive_kwh": p["drive_kwh"] * p["energy_factor"],
        "downtime": factor * p["downtime"],
        "error": factor * p["error"],
        "review": factor * p["review"],
    }


def step(state, cfg, w, left, demand, wage, *, payments=None, order_scale=1, order_demand=None):
    """Order, operate and retire independent annual capacity for each task.

    Only conventional hours remaining after any legacy AI activity are eligible.
    Saving is net of review and rework. Technical support remains a separate job.
    """
    year = w["year"]
    if state["last"] is not None and year != state["last"] + 1:
        raise ValueError("task years must be consecutive")
    if demand.keys() != USES.keys():
        raise ValueError("provide hours for each use")
    _check(w["ai"], "ai")
    _check(w["robots"], "robots")
    if not w["ai"]:
        raise ValueError("positive computing efficiency required")
    gross = dict.fromkeys(TASKS, 0.0)
    requested = gross.copy()
    if order_demand is not None and order_demand.keys() != USES.keys():
        raise ValueError("provide ordered hours for each use")
    for use, mix in USES.items():
        _check(demand[use], use)
        if not 99.999999 < sum(mix.values()) < 100.000001 or min(mix.values()) < 0:
            raise ValueError("invalid use shares")
        target = demand[use] if order_demand is None else order_demand[use]
        _check(target, use)
        for k, share in mix.items():
            gross[k] += demand[use] * share / 100
            requested[k] += target * share / 100
    terms = {k: _terms(p, w) for k, p in cfg.items()}
    offers = {
        k: quote(p, gross[k] * p["potential"], state["stock"][k], year, w, wage,
                 order_scale=order_scale, order_demand=requested[k] * p.get("order_potential", p["potential"]))
        for k, p in terms.items()
    }
    bill = ration(offers, left)
    if payments is not None:
        payments.update(bill)
    bought, paid = bill["investment"], bill["operation"]
    items, stock = {}, {}
    for k, o in offers.items():
        p = terms[k]
        attempt = paid["fraction"] * o["attempt_h"]
        failed = attempt * p["error"]
        correct = attempt - failed
        review = correct * p["review"]
        if "operating_net_share" in p:
            # Only demonstrated savings from the operating vintages release time.
            _check(p["operating_net_share"], "measured net time", True)
            review = max(review, correct - attempt * p["operating_net_share"])
        saved = correct - review
        stop, normal, alternate = o["order"]
        award_share = bought["fraction"]
        normal *= award_share
        alternate *= award_share
        stock[k] = o["active"]
        if normal + alternate:
            stock[k].append((stop, normal, alternate))
        items[k] = dict(
            unit=p["unit"],
            gross_h=gross[k],
            potential_h=gross[k] * p["potential"],
            installed_h=o["installed_h"],
            retired_h=o["retired_h"],
            orders_h=normal + alternate,
            substitute_h=alternate,
            attempt_h=attempt,
            review_h=review,
            error_h=failed,
            offline_h=o["offline_h"] * paid["fraction"],
            interrupted_h=max(0.0, o["available_h"] - attempt),
            saved_h=saved,
            task_count=p["units"] * attempt,
            verified_count=p["units"] * correct,
            capital_m=o["investment"]["cash_m"] * bought["fraction"],
            upkeep_m=o["operation"]["cash_m"] * paid["fraction"],
            equipment_fx_m=o["investment"]["fx_m"] * bought["fraction"],
            service_fx_m=o["operation"]["fx_m"] * paid["fraction"],
            repair_local_m=o["repair_local_m"] * paid["fraction"],
            gwh=o["operation"]["gwh"] * paid["fraction"],
            mm3=o["operation"]["mm3"] * paid["fraction"],
        )
    totals = {
        field: fsum(item[field] for item in items.values())
        for field in next(iter(items.values()))
        if field != "unit"
    }

    def rate(k):
        return items[k]["saved_h"] / gross[k] if gross[k] else 0

    rates = {
        use: min(1, fsum(rate(k) * share for k, share in mix.items()) / 100)
        if demand[use]
        else 0
        for use, mix in USES.items()
    }
    # Price the next operating year at current demand and terms, without borrowing
    # against estimated earnings or pre-funding a future purchase.
    next_year = [
        quote(terms[k], item["potential_h"], stock[k], year + 1, w, wage)
        for k, item in items.items()
    ]
    state.update(last=year, stock=stock)
    return totals | dict(
        rates=rates,
        by_task=items,
        hours=bought["hours"] + paid["hours"],
        input_m=bought["fx_m"] + paid["fx_m"],
        deferred_m=fsum(o["operation"]["cash_m"] for o in offers.values())
        * (1 - paid["fraction"]),
        renewal_m=fsum(o["renewal_m"] for o in next_year),
        next_upkeep_m=fsum(o["operation"]["cash_m"] for o in next_year),
    )


def replacement(history, years, share):
    """Temporary claim on newly displaced earnings above the recent floor."""
    if type(years) is not int or years < 0:
        raise ValueError("invalid protection period")
    _check(share, "replacement", True)
    return (history[-1] - min(history[-(years + 1) :])) * share
