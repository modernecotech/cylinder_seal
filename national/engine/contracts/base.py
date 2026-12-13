"""Observe each common run before changing any account. All money in USD million."""

import json
from functools import lru_cache
from math import isfinite
from types import SimpleNamespace

from engine import NATIONAL, profiles
from engine.geography.register import register
from drivers import schedule
from inputs.transition import require
from model import Data
from engine.social.anchors import FUTURES

ROOT = NATIONAL / "coupled"
POLICY = json.loads((ROOT / "policy.json").read_bytes())
TERMS = json.loads((ROOT / "sites.json").read_bytes())["terms"]
CASES = POLICY["cases"]
PUBLIC = ("central", "rapid", "drought", "compound")
DATES = (2027, 2031, 2034, 2040, 2051)


def settings(key="linked", changes=None):
    require(
        key in CASES and (changes is None or isinstance(changes, dict)),
        "unknown case or invalid changes",
    )
    defaults = POLICY["defaults"]
    p = defaults | CASES[key] | (changes or {})
    require(p.keys() == defaults.keys(), "unknown policy field")
    for k, options in {
        "priority": ["maintenance", "services"],
        "prices": ["fixed", "scarcity"],
        "allocation": ["population", "need"],
    }.items():
        require(p[k] in options, "unknown " + k)

    def number(v, field):
        require(type(v) in (float, int) and isfinite(v) and v >= 0, "invalid " + field)

    def date(x):
        require(type(x) is int and 2027 <= x <= 2051, "choose year in 2027–2051")

    for k, v in p.items():
        if k in ("prices", "priority", "allocation"):
            continue
        if k in ("blocks", "starts", "budget_path"):
            require(isinstance(v, dict), "expected dictionary")
            for name, item in v.items():
                if k == "budget_path":
                    require(name in {str(y) for y in range(2027, 2052)}, "budget year")
                else:
                    require(name in TERMS, "unknown site")
                if k == "starts":
                    date(item)
                else:
                    number(item, k)
            continue
        if k in ("train", "feeders") and v is None:
            continue
        if k in ("train", "feeders", "start"):
            date(v)
        number(v, k)
        if k in ("training_lag", "term", "service_ramp"):
            require(type(v) is int and v >= 1, "whole positive years")
        if k == "basket":
            require(v > 0, "positive basket")
        if k in (
            "loan_share",
            "ownership",
            "survival",
            "pressure",
            "withholding",
            "power_share",
            "water_share",
            "transfer",
            "automation",
            "condition",
            "utilisation",
            "qualified",
            "marginal_imports",
            "contractible",
            "recovery",
            "processing_yield",
        ):
            require(v <= 1, "fraction exceeds one")
    require(p["starts"].keys() <= p["blocks"].keys(), "start for absent site")
    return p


def make(future, overrides=None):
    d = Data()
    loc = register()
    paths = {
        k: v if isinstance(v, list) else [[2027, v]]
        for k, v in (FUTURES[future] | (overrides or {})).items()
    }
    path = schedule(d, paths)
    base = profiles.run(d, "chain", paths=paths)
    for place in loc:
        place["share"] = place["residents"] / d.a["census"]["people"]
    for key, fn in {
        "earnings": lambda r: r["income_person_iqd_month"],
        "equity": lambda r: (
            1 + r["unemployment"] + r["cvi"] + (1 - r["grid_hours_day"] / 24)
        ),
        "grid": lambda r: r["grid_hours_day"],
    }.items():
        denom = sum(fn(r) * r["share"] for r in loc)
        for r in loc:
            r[key] = fn(r) / denom
    years = []
    for i, b in enumerate(base["annual"]):
        y = b["year"]
        t = path[y]
        months = base["monthly"][12 * i : 12 * i + 12]
        adults = (b["working_age"] + b["older"]) / 1e6
        factor = b["population"] / 1e6 / adults
        per = [
            h["income_usd_person"] * factor
            for h in base["households"][4 * i : 4 * i + 3]
        ]
        # Settlement net of the current month's deferrals. Never use last year's arrears twice.
        rail = d.city[y]["rail_capital_usd"] / 1e6

        def available(m, rail=rail):
            return max(
                0,
                (d.g["investment"] - rail) / 12
                - max(0, m["delayed_m"] - m["service_gap_m"]),
            )

        releases = list(map(available, months))
        # Equal service every month requires either current cash or cash received earlier.
        limit = min(sum(releases[:j]) * 12 / j for j in range(1, 13))
        balance = limit
        for i, v in enumerate(releases):
            releases[i] = min(balance, v)
            balance = max(0, balance - releases[i])
        power = [max(0, m["served_gwh"] - m["reserved_gwh"]) for m in months]
        water = [max(0, m["withdrawn_mm3"] - m["farm_mm3"]) for m in months]
        years.append(
            {
                "year": y,
                "base": b,
                "months": months,
                "adult_m": adults,
                "dependents": factor - 1,
                "incomes": per,
                "base_m": sum(
                    m["actual_purchases_m"]
                    - m["savings_draw_m"]
                    + m["household_cash_change_m"]
                    for m in months
                ),
                "service_cost": d.g["services"]
                * max(1, b["population"] / d.a["census"]["people"]),
                "inherited": b["access"],
                "rail_open": d.city[y]["rail_annual_grid_gwh"]
                / d.rail["annual_grid_gwh"],
                "workshop": d.city[y]["rail_local_workshop_hours"],
                "rail_m": rail,
                "heat": t.get("heat", 1),
                "cost": t.get("cost", 1),
                "inflow": t.get("inflow", 1),
                "irrigation": sum(m["crop_ratio"] for m in months) / 12,
                "wet": 1 - b["water_short"] / sum(m["water_need_mm3"] for m in months),
                "general_gwh": min(power) * 12,
                "nonfarm_mm3": min(water) * 12,
                "releases": releases,
                "headroom": sum(releases),
                "fx_room": min(m["reserves_m"] - m["fx_gap_m"] for m in months),
                "unemployment": max(0, b["workforce"] - b["employment"]),
            }
        )
    return SimpleNamespace(
        future=future,
        locations=loc,
        years=years,
        rail_id=d.rail["publication_id"],
        wage=d.p["wage_usd_y"] / 2000,
        legacy_h=d.p["legacy_jobs_m"] * 2000,
        old_fx=d.p["legacy_import_share"],
        host=d.host,
        site=d.site,
        open_debt=d.a["imf"]["debt_bn"] * 1000,
        open_fx=d.a["imf"]["reserves_bn"] * 1000,
        open_buffer=d.p["cash_buffer_m"],
    )


@lru_cache(maxsize=12)
def common(future):
    return make(future)
