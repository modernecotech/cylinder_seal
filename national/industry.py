"""Annual applications, shared inputs, asset vintages, contracted service accounts."""

from collections import Counter

import continuity
from engine.investment import invest as invest
from inputs.physical import recovery
from inputs.transition import check_operator, require


def locations(data, x):
    """Relative demand, freight and exposure. All service weights sum to one."""
    f = data.p["freight"]
    weights = {}
    for r in data.areas:
        rural = r["rural"] / r["residents"]
        freight = r["road_km"] * (
            (1 - r["rail_share"]) * f["road_usd_tkm"]
            + r["rail_share"] * f["rail_usd_tkm"]
        )
        match = {
            "cooling": data.t["zones"][r["heat"]] * (1 - rural / 2),
            "food": 0.2 + rural,
            "storage": 1 - rural / 3,
        }.get(x["group"], 1)
        if x["group"] in ("cooling", "food"):
            match *= 1 + data.p["vulnerability_weight"] * r["vulnerability"]
        if x["id"] in ("tourism", "culture"):
            match *= r["visitor_index"]
        weights[r["area"]] = (
            r["residents"] * match / (1 + (freight + f["port_usd_t"]) / 200)
        )
    return {k: v / sum(weights.values()) for k, v in weights.items()}


def production(data, state, case, year):
    """Operating flows for surviving assets. Fees are sales to final users, a subset of spending."""
    p = data.p
    flows = Counter()
    sectors = {}
    for v in state["assets"]:
        k = v["id"]
        q = v["scale"]
        performance = case["performance"] * (
            p["commissioning"] if v["year"] == year else 1
        )
        performance *= max(0.5, 1 - state["damage"][k])
        cost = v["cost"]
        elec = q * v["gwh_m"]
        service = q * v["units_m"] * performance
        f = Counter(
            jobs=v["jobs"],
            installed=q,
            maintenance_due=cost * v["upkeep_share"] * (1 + state["damage"][k]),
            commission=0,
            capital_stock_m=cost,
            capacity=service,
            fee=q * v["fee_share"] * performance,
            upkeep=cost * v["upkeep_share"] * (1 + state["damage"][k]),
            wages=v["jobs"] * p["wage_usd_y"] / 1e6,
            replacements=cost / v["life_y"],
            charge=q * v["charge"] if performance else 0,
            discharge=q * v["discharge"] if performance else 0,
            solar=max(0, -elec) * performance * (k == "solar"),
            process=max(0, elec),
            saving=max(0, -elec) * performance * (k != "solar"),
            comfort=q * v["comfort"] * performance,
            wash=max(0, q * v["water_m3_m"]) / 1e6,
            water_saved=max(0, -q * v["water_m3_m"]) * performance / 1e6,
            operating_fx=cost
            * v["upkeep_share"]
            * (1 + state["damage"][k])
            * v["import_share"],
            stock_t=q * v["mass_t_m"],
        )
        if k == "workshop":
            shop = state["enterprise"]
            f["wages"] *= shop.wage
            f["capacity"] *= shop.productivity
            f["fee"] *= shop.productivity * shop.price
        if v["group"] == "cooling":
            f["saving"] *= p["extensions"]["heat"]
        if k == "grid":
            f["loss_cut"] = service / (
                (data.a["energy"]["federal_2023_twh"] + data.t["kri_twh"]) * 1e6
            )
        if k == "gas":
            volume = case.get("oil_volume", 1)
            f["gas"] = service * volume / 1000
            f["fee"] *= volume
            f["capacity"] *= volume
        if k == "desal":
            from engine.strategy import desalination

            f.update(desalination(service, p["national"]["water"]))
            f["capacity"] = f["desal"] * 1e6
        if k == "water":
            f["reuse"] = f["water_saved"] * 0.15
            f["water_saved"] -= f["reuse"]
            f["leaks"] = f["water_saved"]
        if k == "aggregate":
            # Price is per qualified tonne. Costs attach to all sorted tonnes.
            f["fee"] *= (
                p["extensions"]["qualified_share"] * p["extensions"]["crusher_yield"]
            )
        if k == "care":
            f["capacity"] *= state["consumption_ratio"]
            f["fee"] *= state["consumption_ratio"]
        # Purchases by exposed households respond to the previous funded consumption share.
        if k in ("roof", "pet", "hdpe", "battery", "water", "crops", "dates", "dairy"):
            f["fee"] *= 0.74 + 0.26 * state["consumption_ratio"]
        if k == "tourism":
            # Peak demand must leave room for residents at shared facilities.
            peak = p["visitor_peak_share"]
            documented_only = p.get("national", {}).get("documented_only", False)
            demanded = service * case["visitors"] * (0.52 if documented_only else 1)
            limit = service * p["peak_capacity_share"] * (1 - p["resident_reservation"])
            f["peak_visits"] = min(demanded * peak, limit)
            f["visitor_nights"] = min(service, demanded * (1 - peak) + f["peak_visits"])
            f["denied_visits"] = demanded - f["visitor_nights"]
            occupancy = f["visitor_nights"] / service if service else 0
            f["wash"] *= occupancy
            f["process"] *= occupancy
            f["fee"] *= occupancy
            f["visitor_exports"] = 0 if documented_only else f["fee"] * 0.48
            f["commission"] = f["fee"] * 0.075
            f["operating_fx"] += f["commission"]
        if k == "culture":
            f["cultural_visits"] = service
        if k == "college":
            f["places"] = service
        if k in ("dates", "crops"):
            f["food_saved_t"] = service * (0.14 if k == "dates" else 0.08)
        f["install_jobs"] = q * v["build_jobs_m"] * (v["year"] == year)
        f["committed_m"] = v["public"] * (v["year"] == year)
        f["capital_fx"] = f["committed_m"] * v["import_share"]
        if "choice" in p:
            f["capital_fx"] = cost * v["import_share"] * (v["year"] == year)
        # Working capital is revolving principal, returned from the same facility at expiry.
        f["credit_service"] = (
            cost
            * p["credit_fraction"]
            * p["credit_rate"]
            * (11 / 24 if v["year"] == year else 1)
        )
        if k == "workshop" and p["choice"]["working_cash_m"] is not None:
            f["credit_service"] = 0
        sectors.setdefault(k, Counter()).update(f)
        flows.update(f)
    if "workshop" in sectors:
        shop = sectors["workshop"]
        orders = (
            state["enterprise"].sales_capacity * data.industries["workshop"]["units_m"]
        )
        fraction = min(1, orders / max(1e-8, shop["capacity"]))
        for key in ("capacity", "fee"):
            flows[key] -= shop[key] * (1 - fraction)
            shop[key] *= fraction
    if "national" in p:
        from engine.strategy import qualify

        qualify(p["national"], state, year, sectors)
    return sectors, flows


def returns(data, state, plan, ratio):
    """Prepaid dismantling and same-resin purchases. No credit for an unplaced output."""
    rows = []
    t = data.t
    for v in state["expired"]:
        k = v["id"]
        buyer = max(0, plan[k + "_t"] - plan[k + "_reused"])
        b = recovery(t, k, v["scale"] * v["mass_t_m"], v["recovery"], buyer, ratio)
        require(b["cost_m"] <= v["disposal"] + 1e-7, "unfunded disposal")
        plan[k + "_reused"] += b["substitute_t"]
        plan.update(
            substitute=b["substitute_t"], sorting=b["power_gwh"], washing=b["wash_mm3"]
        )
        rows.append(
            dict(
                id=k,
                installed=v["year"],
                buyer=k if b["substitute_t"] else "none",
                prepaid_m=v["disposal"],
                **b,
            )
        )
    # Stock leaves the in-use boundary on retirement. Internal reuse displaces feed one for one.
    plan["feed"] -= plan["substitute"]
    plan["recovered"] = 0
    return rows


def operate(data, state, sectors, plan, case, limits):
    """Settle paid service, replacement deposits and retained balances independently."""
    p = data.p
    # Include retiring operators even if no new assets were admitted.
    for k, n in state["retiring"].items():
        if n:
            sectors.setdefault(k, Counter())
    needs = Counter()
    for k, s in sectors.items():
        factor = limits.get(k, 0)
        # GWh times USD/kWh and million m³ times USD/m³ both give USD m.
        s["utility"] = (
            s["process"] * data.t["grid_usd_kwh"]
            + s["charge"] * data.t["charge_usd_kwh"]
            + s["wash"] * p["water_usd_m3"]
        )
        net = (
            s["fee"]
            - s["utility"]
            - s["upkeep"]
            - s["commission"]
            - s["wages"]
            - s["credit_service"]
        ) * factor
        needs[k] = max(
            0, s["replacements"] * factor - net + max(net, 0) * p["public_tax"]
        )
    ceiling = (
        min(plan["legacy"], p["annual_ceiling_m"] * p["contract_limit"])
        * case["funded"]
    )
    if "choice" in p:
        # Independent shops have no public operating guarantee.
        needs["workshop"] = 0
        rule = p["choice"]
        if state["arrears"] > 1e-6:
            ceiling *= 0 if rule["arrears_hold"] else 1 - rule["exposed_share"]
        if state["external_gap"] > 1e-6:
            ceiling = 0
    elif state["arrears"] > 1e-6 or state["external_gap"] > 1e-6:
        ceiling = 0
    if "feedback" in p:
        state["contract_need_m"] = sum(needs.values())
        if case["funded"] and state["external_gap"] <= 1e-6 and state["arrears"] <= 1e-6:
            ceiling = plan["legacy"]
    fraction = min(1, ceiling / max(1e-9, sum(needs.values())))
    flows = Counter()
    damage = state["damage"].copy() if "continuity" in p else None
    state["operating"] = Counter()
    for k, s in sectors.items():
        limit = limits.get(k, 0)
        reserve0 = state["reserves"][k]
        fund0 = state["fund"][k]
        contract = needs[k] * fraction
        held = contract * (1 - state["on_time"])
        contract -= held
        costs = (
            s["utility"]
            + s["upkeep"]
            + s["wages"]
            + s["commission"]
            + s["credit_service"]
        )
        deficit = max(0, costs - s["fee"])
        # Working cash has to arrive before the service window. The December
        # payment restores reserves but cannot restore lost operating time.
        draw = min(reserve0, held + max(0, limit * deficit - contract - held))
        if held > 0:
            limit *= min(1, (contract + draw) / (contract + held))
        activity = min(limit, (contract + draw) / deficit) if deficit > 0 else limit
        # A missed service window cannot be sold after settlement.
        loss = (1 - activity) * s["credit_service"]
        if "national" in p:
            for field in ("desal", "brine", "intake", "pipe_loss", "digital_exports",
                          "digital_units", "substitution"):
                s[field] *= activity
        for field in (
            "fee",
            "utility",
            "upkeep",
            "wages",
            "commission",
            "credit_service",
            "jobs",
            "process",
            "saving",
            "solar",
            "charge",
            "discharge",
            "food_saved_t",
            "wash",
            "water_saved",
            "leaks",
            "reuse",
            "comfort",
            "peak_visits",
            "visitor_nights",
            "visitor_exports",
            "cultural_visits",
            "places",
            "operating_fx",
            "gas",
            "loss_cut",
        ):
            s[field] *= activity
        cash_cost = costs * activity
        margin = s["fee"] - cash_cost
        tax = max(0, margin) * p["public_tax"]
        cash = max(0, margin - tax + contract + draw)
        senior = 0
        if k == "workshop" and p["choice"]["debt_first"]:
            # Keep loan service liquid first. Any reduction in renewal deposits stays visible.
            senior = min(
                cash, max(0, state["enterprise"].protected - state["enterprise"].cash)
            )
        deposit = min(s["replacements"], cash - senior)
        surplus = max(0, cash - deposit - senior)
        reserve = surplus * p["reserve_share"]
        retain = surplus * p["reinvestment"]
        available = surplus - reserve - retain
        distributable = available if contract + held + draw < 1e-7 else 0
        # Workshop payouts follow term debt settlement in engine.capital.
        worker = 0.0 if k == "workshop" else distributable * case["worker_share"]
        citizen = (
            (distributable - worker) * case["dividend_share"]
            if case["audited"] and case["settled"]
            else 0
        )
        state["fund"][k] += deposit - state["renewed"][k]
        state["reserves"][k] += reserve + held - draw
        state["damage"][k] = min(
            0.5, max(0, state["damage"][k] + 0.2 * (1 - activity) - 0.08 * activity)
        )
        state["performance"][k] = activity
        state["operating"][k] = s["installed"] * activity
        due = state["retiring"][k]
        lapse = max(0, due - state["renewed"][k] - state["public_renewal"][k])
        if "choice" in p:
            s["private_renewal"] = state["new_replacement"][k]
            lapse = max(0, lapse - s["private_renewal"])
        s.update(
            activity=activity,
            resource_limit=limits.get(k, 0),
            paid_limit=limit,
            delivered=s["capacity"] * activity,
            deferred_upkeep=s["maintenance_due"] - s["upkeep"],
            impairment=loss,
            margin=margin,
            tax=tax,
            cash_cost=cash_cost,
            operating_gap=max(0, deficit * limit - contract - draw),
            unsubsidised=margin - tax - s["replacements"],
            contract=contract + held,
            held=held,
            draw=draw,
            opening_reserve=reserve0,
            reserve=reserve + held,
            closing_reserve=state["reserves"][k],
            opening_fund=fund0,
            renewal_paid=state["renewed"][k],
            renewal_deposit=deposit,
            closing_fund=state["fund"][k],
            renewal_due=due,
            public_renewal=state["public_renewal"][k],
            lapsed=lapse,
            unprovided=max(0, s["replacements"] - deposit),
            reinvest=retain,
            worker=worker,
            citizen=citizen,
            retained_profit=retain + available - worker - citizen + senior,
        )
        check_operator(s)
        flows.update(s)
    deposits_first = p.get("continuity", {}).get("deposits_first", False)
    if "continuity" in p and not deposits_first:
        continuity.visits(data, state, sectors, flows, plan, ceiling, damage)
    if "deposit_activity_floor" in p:
        supplement(state, sectors, flows, ceiling, p["deposit_activity_floor"])
    if deposits_first:
        continuity.visits(data, state, sectors, flows, plan, ceiling, damage)
    plan["contract"] = flows["contract"]
    plan["legacy"] -= plan["contract"]
    return flows


def supplement(state, sectors, flows, ceiling, floor):
    """Complete eligible deposits only after meeting current service claims.

    Use the unspent part of the existing contract authorisation. A blocked
    instalment prevents this additional commitment for the year. It cannot
    change production or fund a purchase already made in the current year.
    """
    require(
        type(floor) in (int, float) and 0 < floor <= 1,
        "invalid deposit activity threshold",
    )
    spare = max(0, ceiling - flows["contract"]) if state["on_time"] == 1 else 0
    eligible = {
        k: s["unprovided"]
        for k, s in sectors.items()
        if s["activity"] >= floor and s["delivered"] > 0 and s["unprovided"] > 0
    }
    gap = sum(eligible.values())
    fraction = min(1, spare / gap) if gap else 0
    for k, s in sectors.items():
        amount = eligible.get(k, 0) * fraction
        # The unprovided balance is measured after ordinary deposits.
        state["fund"][k] += amount
        for key, change in (
            ("contract", amount),
            ("deposit_support", amount),
            ("renewal_deposit", amount),
            ("closing_fund", amount),
            ("unprovided", -amount),
        ):
            s[key] += change
            flows[key] += change
        check_operator(s)
    flows["unprovided"] = sum(s["unprovided"] for s in sectors.values())
    require(flows["contract"] <= ceiling + 1e-6, "contract ceiling breached")
