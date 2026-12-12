"""Link the four PET firms and the additional public grid facility to national accounts."""

from collections import Counter
from copy import deepcopy

from inputs.transition import require


def chain_order(d, state, plan, year, *, trial=False, power=1e12, water=1e12):
    chain = deepcopy(state["chain"]) if trial else state["chain"]
    currency = (
        "reserve floor"
        if d.p["reserve_floor_m"] and state["fx"] > 0
        else "available currency"
    )
    limits = {
        "import allocation": plan["free_allowance"],
        currency: plan["free_fx"],
        "port capacity": plan["free_port"] / d.p["choice"]["chain_port_t_m"],
    }
    sale = chain.step(
        year,
        power_gwh=power,
        water_mm3=water,
        technicians=plan["free_technicians"],
        wage_usd=d.p["wage_usd_y"],
        tax_rate=d.p["public_tax"],
        grid_usd_kwh=d.t["grid_usd_kwh"],
        water_usd_m3=d.p["water_usd_m3"],
        feed_t=max(0, d.t["pet_feed_t_y"] - plan["pet_t"]),
        capital_fx_m=min(limits.values()),
        frozen=state["enterprise"].frozen,
    )
    if not trial:
        for firm in sale["firms"]:
            if firm["constraint"] == "equipment currency":
                firm["constraint"] = min(limits, key=limits.get)
        plan["chain"] = sale
        plan.update(
            imports=sale["imports_m"],
            national_fx=sale["imports_m"],
            feed=sale["feed_t"],
            products=sale["stock_change_t"] + sale["retired_t"],
            retired=sale["retired_t"],
        )
    return sale


def settle_projects(state, year, plan, book):
    grid = state["infra"].settle(year, plan["extra_grid"])
    book.update(grid)
    chain = plan.get("chain", {})
    book.update(
        {"chain_" + k: v for k, v in chain.items() if k not in ("payments", "firms")}
    )
    book.update(
        opening_reserves_m=state["fx"],
        reserve_floor_m=state["enterprise"].r["reserve_floor_m"] or 0,
        national_fx_m=plan["national_fx"],
        direct_fx_m=plan["direct_fx"],
        purchase_imports_m=plan["imports"],
    )
    require(
        abs(
            book["purchase_imports_m"]
            - book["direct_fx_m"]
            - book["held_used_m"]
            - book["national_fx_m"]
        )
        < 1e-6,
        "capital currency sources",
    )
    require(
        book["national_fx_m"] <= max(0, state["fx"] - book["reserve_floor_m"]) + 1e-6,
        "currency overdraw",
    )
    require(
        book["direct_fx_m"] <= book["foreign_new_m"] + grid["infra_capital_m"] + 1e-6,
        "uncommitted currency",
    )


def post(plan, pay):
    b = plan["facility"]
    for key, label, source, target in (
        ("grant", "grid grant", "external", "central"),
        ("new", "grid loan", "external", "central"),
        ("capital", "additional grid investment", "central", "firms"),
        ("paid", "grid amortisation", "central", "external"),
        ("interest", "grid interest", "central", "external"),
    ):
        pay(label, source, target, b["infra_" + key + "_m"] / 12)
    for label, source, target, value in plan.get("chain", {}).get("payments", ()):
        pay(label, source, target, value / 12)
    return (
        b["infra_grant_m"]
        + b["infra_new_m"]
        - b["infra_interest_m"]
        - b["infra_paid_m"]
    ) / 12


def distribute(rows, d, plan):
    """Use the existing grid and PET location weights as explicit regional proxies."""
    chain = Counter(plan.get("chain", {}))
    for r in rows:
        w = d.weights["pet"][r["area"]]
        r["chain_jobs"] = w * chain["jobs"]
        r["chain_capital_m"] = w * chain["capital_m"]
        r["infrastructure_m"] = d.weights["grid"][r["area"]] * plan["extra_grid"]
        r["net_jobs"] += r["chain_jobs"]
        r["incremental_tax_m"] += w * chain["tax_m"]
        r["load_change_gwh"] += w * chain["power_gwh"]
        r["water_change_mm3"] += w * chain["water_mm3"]
        r["household_change_m"] += w * chain["wages_m"]
