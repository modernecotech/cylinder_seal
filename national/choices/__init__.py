"""Current-institution reference and independently selectable national experiments."""

import json
from copy import copy
from math import fsum, isfinite
from pathlib import Path

from industry import locations
from inputs.transition import require

ROOT = Path(__file__).resolve().parent
DESIGN = json.loads((ROOT / "design.json").read_bytes())
PROFILES = DESIGN["profiles"]
SHOP = "workshop"


def configure(base, profile="reference", **overrides):
    require(profile in PROFILES, "unknown funding profile")
    defaults = DESIGN["defaults"]
    require(overrides.keys() <= defaults.keys(), "unknown policy")
    policy = defaults | PROFILES[profile] | overrides
    for k, v in policy.items():
        if isinstance(defaults[k], bool):
            require(type(v) is bool, "expected switch " + k)
        elif defaults[k] is None and v is None:
            continue
        else:
            require(type(v) in (float, int) and isfinite(v), "invalid " + k)
            if k in ("inflation", "depreciation"):
                require(v > -1, k + " must exceed -1")
            else:
                require(v >= 0, "invalid " + k)
            if k.endswith(("_hold", "_share")) or k == "tax_recycle":
                require(v <= 1, "invalid fraction " + k)
    require(
        type(policy["years_to_repay"]) is int and policy["years_to_repay"] > 0,
        "invalid maturity",
    )
    require(
        policy["bank_share"] + policy["foreign_share"] <= 1,
        "financing exceeds investment",
    )
    require(
        policy["held_fx_m"] <= policy["equity_m"],
        "FX holdings must be part of owner equity",
    )
    require(policy["chain_port_t_m"] > 0, "equipment freight coefficient")
    require(policy["chain_quality"] <= 1, "invalid PET qualification fraction")
    require(
        type(policy["infra_years"]) is int and policy["infra_years"] > 0,
        "invalid grid maturity",
    )
    space = base.g["investment"] - max(
        r["rail_capital_usd"] / 1e6 for r in base.city.values()
    )
    require(policy["public_m"] <= space, "reallocation exceeds unprotected investment")
    d = copy(base)
    weights = DESIGN["public_mix"].copy() if policy["public_m"] else {}
    if policy["infra_m"]:
        weights.setdefault("grid", 0)
    if policy["workshops_m"]:
        weights[SHOP] = 0
    d.p = base.p | {
        "choice": policy,
        "reserve_floor_m": policy["reserve_floor_m"] or 0,
        "annual_ceiling_m": policy["public_m"],
        "contract_limit": policy["contract_share"],
        "packages": base.p["packages"] | {profile: weights},
    }
    d.industries = base.industries | {SHOP: DESIGN["workshop"]}
    d.weights = base.weights | {SHOP: locations(d, d.industries[SHOP])}
    return d


def prepare(base, profile, changes, paths, mix):
    data = configure(base, profile, **changes)
    require(isinstance(paths, dict), "paths must be an object")
    has_public = data.p["annual_ceiling_m"] > 0 or "annual_ceiling_m" in paths
    if mix is not None:
        require(has_public, "a public mix needs an allocation or a budget path")
        require(
            isinstance(mix, dict) and mix and mix.keys() <= base.industries.keys(),
            "expected public industry weights",
        )
        require(
            all(type(x) in (int, float) and 0 < x <= 1 for x in mix.values())
            and abs(fsum(mix.values()) - 1) < 1e-12,
            "positive weights must sum to one",
        )
    if has_public:
        weights = (DESIGN["public_mix"] if mix is None else mix).copy()
        if data.p["choice"]["infra_m"]:
            weights.setdefault("grid", 0)
        if data.p["choice"]["workshops_m"]:
            weights[SHOP] = 0
        data.p["packages"][profile] = weights
    return data


def simulate_case(data, profile, paths):
    from model import simulate

    options = {"funded": True, "renewal_first": data.p["choice"]["renewal_first"]}
    return simulate(data, profile, "Central", options, paths=paths)


def run(base, profile="reference", *, paths=None, changes=None, mix=None):
    paths = {} if paths is None else paths
    data = prepare(base, profile, changes or {}, paths, mix)
    return simulate_case(data, profile, paths)
