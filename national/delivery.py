"""Physical reservations, supplier cash windows and delivered production."""

from collections import Counter
from copy import deepcopy
from math import fsum

import continuity
from industry import operate, production, returns
from inputs import physical
from inputs.transition import require
from people import adoption


def settlement(d, state, case):
    """Identify instalments at risk using the CBI 2025 receipt shares and even capital.

    Use the opening debt rate and omit uncertain new taxes in this ex-ante test.
    Only delay instalments that can be settled by December. Permanent gaps use the
    arrears rules, never another unrecorded source of credit.
    """
    state["blocked"] = []
    if case["timing"]:
        need = d.g["expense"] - d.g["interest"] + state["debt"] * state["rate"]
        revenue = d.g["revenue"] - d.g["oil"] * (1 - case["oil"] * case["remittance"])
        credit = min(need - revenue, d.p["bank_net_limit_m"])
        cash = state["buffer"] - state["arrears"]
        shares = d.fiscal_history[12:]
        total = sum(m["revenue_m_iqd"] for m in shares)
        for r in shares:
            cash += revenue * r["revenue_m_iqd"] / total + (credit - need) / 12
            if cash < -1e-6:
                state["blocked"].append(r["month"])
        if cash < -1e-6:
            state["blocked"] = []
    state["on_time"] = 1 - len(state["blocked"]) / 12


def deliver(d, state, case, plan, year, pop, age, city, base_jobs):
    """Reserve before promising service. New savings cannot power their own installation."""
    cooling = d.p["extensions"]["heat"]
    t = d.t | {"grid_loss": max(d.t["grid_loss"], case["loss"])}
    sectors, full = production(d, state, case, year)
    _, trial = adoption(
        d,
        {
            "users": state["users"],
            "equipment": deepcopy(state["equipment"]),
            "quality": state.get("quality", 1),
        },
        case,
        age,
        base_jobs,
        1,
    )
    # Maintenance of efficiency assets and pumping also require metered power.
    for k, s in sectors.items():
        s["process"] += s["installed"] * {
            "desal": 0,
            "water": 0.08,
            "repair": 0.04,
            "pet": 0.11,
            "hdpe": 0.09,
        }.get(k, 0.012)
    requests = {k: s["process"] / 12 for k, s in sectors.items()}
    requests["sorting"] = plan["retired"] * t["recovery_kwh_t"] / 12e6

    # Schedule the annual abstraction authorisation against the seasonal
    # irrigation profile. Keep the common base for towns and industry
    # level. This moves permission only. Each month still needs river flow
    # after the ecological release, with no borrowing of physical water.
    months = [t] * 12
    if d.p.get("seasonal_water"):
        annual = t["abstraction_cap_km3"]
        w = d.a["water"]
        fixed = max(0, w["municipal_km3"] * pop + w["industry_km3"] - w["reuse_km3"])
        farm = [w["agriculture_km3"] * (0.8 + 0.2 * heat) for heat in d.heat]
        mean_farm = fsum(farm) / 12
        swing = min(1, max(0, annual - fixed) / mean_farm) if mean_farm else 0
        months = [t | {"abstraction_cap_km3": annual + swing * (v - mean_farm)} for v in farm]

    def run(effects):
        return [
            physical.month(
                month,
                d.a,
                pop,
                case["supply_factor"],
                heat * cooling,
                0.8 + 0.2 * heat,
                case["inflow"],
                city,
                effects,
            )
            for heat, month in zip(d.heat, months, strict=True)
        ]

    chain = None
    if "chain" in state:
        from engine.link import chain_order

        chain = chain_order(d, state, plan, year, trial=True)
        requests["shade_chain"] = chain["power_gwh"] / 12
        full["wash"] += chain["water_mm3"]
    portfolio = plan.get("portfolio")
    if portfolio is not None:
        gwh, mm3 = portfolio.request(d, age, base_jobs, pop)
        requests["projects"] = gwh / 12
        full["wash"] += mm3
    base = run(Counter())
    slots = [physical.allocate(t, r, requests, trial["gwh"] / 12) for r in base]

    def mean(key):
        return fsum(s[key] for s in slots) / 12

    tasks, ai = adoption(
        d, state, case, age, base_jobs, mean("computing"), trial["gwh"] * mean("computing")
    )
    # Test peak water requirements without crediting any yet-unfunded saving.
    water = run(Counter(wash=full["wash"] + plan["retired"] * t["recovery_water_m3_t"] / 1e6))
    water_cap = min(r["process_water_ratio"] for r in water)
    retired = returns(d, state, plan, min(mean("sorting"), water_cap))
    limits = {}
    for k, s in sectors.items():
        limits[k] = (
            fsum(
                min(
                    slot[k],
                    r["crop_ratio"] if k in ("dates", "crops") else 1,
                    r["process_water_ratio"] if s["wash"] else 1,
                )
                for slot, r in zip(slots, water, strict=True)
            )
            / 12
        )
        if k == "aggregate" and s["capacity"]:
            ext = d.p["extensions"]
            yield_t = ext["qualified_share"] * ext["crusher_yield"]
            limits[k] = min(
                limits[k],
                ext["debris_t"] / s["capacity"],
                ext["road_buyer_t"] / (yield_t * s["capacity"]) if yield_t else 0,
            )
        if k == "battery" and s["charge"]:
            limits[k] = min(limits[k], t["offpeak_gwh_y"] / s["charge"])
        if k == "desal" and s["brine"]:
            cap = d.p["national"]["water"]["brine_limit_mm3"]
            limits[k] = min(limits[k], cap / s["brine"])
        if k == "digital" and "national" in d.p:
            # Remote work requires functioning household equipment.
            limits[k] *= state.get("spares", 1)
        if s["operating_fx"] > 0 and not case.get("spares_available", True):
            limits[k] = 0
        if state["external_gap"] > 0 and s["operating_fx"] > 0:
            limits[k] = 0
    if state["external_gap"] > 0:
        # Imported licences cannot be renewed while external invoices are unpaid.
        require(ai["users"] == 0, "unfinanced licences")
    if "continuity" in d.p:
        plan["offpeak"] = min(t["offpeak_gwh_y"], min(r["curtailed_gwh"] for r in base) * 12)
    f = operate(d, state, sectors, plan, case, limits)
    f["wash"] += plan["washing"]
    if chain is not None:
        # Reserve process water only after municipal, baseline industrial and
        # other funded workloads. Do not borrow future water savings.
        w = d.a["water"]
        accessible = min(
            t["abstraction_cap_km3"],
            max(0, w["renewable_km3"] * case["inflow"] - t["environment_km3"]),
        )
        room = max(
            0,
            (accessible + w["reuse_km3"] - w["municipal_km3"] * pop - w["industry_km3"]) * 1000
            - city["district_freshwater_m3"] / 1e6
            - f["wash"],
        )
        chain = chain_order(
            d,
            state,
            plan,
            year,
            power=chain["power_gwh"] * mean("shade_chain"),
            water=min(room, chain["water_mm3"] * water_cap),
        )
        for field, name in (
            ("wash", "water_mm3"),
            ("jobs", "jobs"),
            ("process", "power_gwh"),
            ("tax", "tax_m"),
            ("stock_t", "installed_stock_t"),
        ):
            f[field] += chain[name]
    if portfolio is not None:
        plan["college_places"] = sectors.get("college", {}).get("delivered", 0)
        projects = portfolio.trade(
            d, state, case, plan, mean("projects"), water_cap,
            fsum(r["crop_ratio"] for r in water) / 12,
        )
        plan["projects"] = projects
        f["wash"] += projects["water"]
        f["process"] += projects["power"]
        f["jobs"] += projects["wages"] * 1e6 / d.p["wage_usd_y"]
        f["tax"] += projects["tax"]
    f["ai"] = ai["gwh"]
    f["process"] += plan["sorting"]
    # Spread each flexible annual workload over the months that actually have power.
    ratios = {k: mean(k) for k in slots[0]}
    physics = []
    for ix, (heat, slot) in enumerate(zip(d.heat, slots, strict=True)):

        def scheduled(k, v, slot=slot):
            return v * slot[k] / ratios[k] if ratios.get(k) else 0

        effects = f.copy()
        # The physical kernel applies the demand factor to avoided load too.
        # Cooling vintages already include it. Pump and motor savings stay fixed.
        effects["saving"] /= cooling
        effects["ai"] = scheduled("computing", ai["gwh"])
        if "national" in d.p:
            for field in ("desal", "brine", "intake", "pipe_loss"):
                effects[field] = scheduled("desal", f[field])
            # The pinned kernel takes a single supplemental supply. Separate
            # the two streams again for reporting and verification below.
            effects["reuse"] += effects["desal"]
        effects["process"] = sum(
            scheduled(k, s["process"]) for k, s in sectors.items()
        ) + scheduled("sorting", plan["sorting"])
        if chain is not None:
            effects["process"] += scheduled("shade_chain", chain["power_gwh"])
        if portfolio is not None:
            effects["process"] += scheduled("projects", projects["power"])
        r = physical.month(
            months[ix],
            d.a,
            pop,
            case["supply_factor"],
            heat * cooling,
            0.8 + 0.2 * heat,
            case["inflow"],
            city,
            effects,
        )
        if d.p.get("seasonal_water"):
            r["water_schedule_mm3"] = months[ix]["abstraction_cap_km3"] * 1000 / 12
        if chain is not None:
            r["chain_gwh"] = scheduled("shade_chain", chain["power_gwh"]) / 12
            r["chain_water_mm3"] = chain["water_mm3"] / 12
        r["ai_gwh"] = effects["ai"] / 12
        if "national" in d.p:
            r["desal_gwh"] = scheduled("desal", sectors.get("desal", {}).get("process", 0)) / 12
            for field in ("desal", "brine", "intake", "pipe_loss"):
                r[field + "_mm3"] = effects[field] / 12
            r["reused_mm3"] -= r["desal_mm3"]
            require(abs(r["intake_mm3"] - r["brine_mm3"] - r["pipe_loss_mm3"]
                        - r["desal_mm3"]) < 1e-6, "seawater balance")
        r["production_gwh"] = effects["process"] / 12
        if d.p.get("measure_provision"):
            # Record the same priority order as physical.month, before spare water
            # can be used by the separate task and grid contracts.
            municipal = max(0, d.a["water"]["municipal_km3"] * pop * 1000 - effects["leaks"]) / 12
            process = (
                d.a["water"]["industry_km3"] * 1000
                + effects["wash"]
                + city["district_freshwater_m3"] / 1e6
            ) / 12
            served = r["water_need_mm3"] - r["water_short_mm3"]
            r.update(
                municipal_need_mm3=municipal,
                municipal_short_mm3=max(0, municipal - served),
                process_need_mm3=process,
                process_short_mm3=process * (1 - r["process_water_ratio"]),
                farm_need_mm3=max(0, r["water_need_mm3"] - municipal - process),
                essential_short_gwh=max(
                    0,
                    base[ix]["load_gwh"] * t["essential_fraction"]
                    + (r["rail_gwh"] + r["host_gwh"]) * (1 - t["essential_fraction"])
                    - slot["essential_gwh"],
                ),
            )
        r["essential_ratio"] = slot["essential"]
        r["essential_gwh"] = slot["essential_gwh"]
        r["reserved_gwh"] = slot["allocated_gwh"]
        if "continuity" in d.p:
            continuity.meter(r, f["visit_power"] / 12)
        used = r["essential_gwh"] + r["production_gwh"] + r["ai_gwh"]
        require(
            used <= r["served_gwh"] + 1e-6 and used <= r["reserved_gwh"] + 1e-6,
            f"unserved process power {year} {ix} {used} {r['served_gwh']} {r['reserved_gwh']}",
        )
        physics.append(r)
    require(
        abs(sum(r["discharge_gwh"] for r in physics) - f["discharge"]) < 1e-6,
        "storage service without dispatch",
    )
    return sectors, f, tasks, ai, physics, retired
