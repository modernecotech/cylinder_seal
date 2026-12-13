"""Annual applications, shared inputs, asset vintages, contracted service accounts."""

from collections import Counter
from math import fsum

import continuity
from inputs.physical import recipe, recovery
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


def invest(data, state, case, package, year, city):
    p, t = data.p, data.t
    age = year - p["start"]
    ceiling = p["annual_ceiling_m"]
    budget = ceiling * (1 - p["contract_limit"] * case["funded"])
    # A smaller programme leaves more capital with inherited work. It never
    # increases the contract ceiling or limits purchases from opening funds.
    if "programme_limit_m" in p:
        require(
            type(p["programme_limit_m"]) in (int, float)
            and 0 < p["programme_limit_m"] <= ceiling,
            "programme allocation",
        )
        budget = min(budget, p["programme_limit_m"])
    rule = p.get("choice")
    offered = budget
    if rule:
        enterprise = state["enterprise"]
        access = (
            rule["access_hold"] is not None and state["access"] < rule["access_hold"]
        )
        wage = rule["wage_hold"] is not None and state["wage_cover"] < rule["wage_hold"]
        arrears = state["arrears"] > 1e-6
        enterprise.frozen = access or wage or (rule["arrears_hold"] and arrears)
        risk = 1 - rule["exposed_share"] if arrears else 1
        budget = 0 if enterprise.frozen else budget * risk * state["supplier"]
    else:
        # The archived studies used explicit administrative holds.
        if state["access"] < p["access_floor"] or state["wage_cover"] < p["wage_floor"]:
            budget = 0
        budget *= state["supplier"]
    # Installation crews need functioning workshops. Commissioning is constrained
    # before contracts are let, using dependable grid supply without new projects.
    grid = (
        (data.a["energy"]["federal_2023_twh"] + t["kri_twh"])
        * p["extensions"]["generation"]
        + data.a["energy"]["imports_2023_twh"]
    ) * (1 - max(case["loss"], t["grid_loss"]))
    workshop = min(
        1, max(0, grid - t["offpeak_gwh_y"] / 1000) / (t["load_twh_y"] * 0.55)
    )
    budget *= workshop
    grid_offer = 0
    if rule:
        from choices.currency import cover
        from choices.currency import reserve as reserve_currency

        grid_offer = (
            state["infra"].quote(year) * workshop if not enterprise.frozen else 0
        )
    expired_cost = Counter()
    share = 1 - p["training_share"] - p["overlap_share"] - p["protection_share"]
    live, expired = [], []
    for v in state["assets"]:
        (live if v["expiry"] > year else expired).append(v)

    for v in expired:
        expired_cost[v["id"]] += v["cost"]

    def installed(k):
        return sum(v["scale"] for v in live if v["id"] == k)

    # Only prior graduates and labs can help this year's investments.
    graduates = sum(n for date, n in state["training"] if date <= year < date + 8)
    labs = p["lab_hours"] + state["operating"]["college"] * 9
    seats = p["apprentice_places"] + state["operating"]["college"] * 7
    remaining_fx = max(0, state["fx"] - p["reserve_floor_m"])
    fx_cap = rule["import_cap_m"] if rule else p["fx_cap_m"]
    credit_cap = rule["credit_cap_m"] if rule else p["credit_limit_m"]
    bank_room = state["bank_cash"]
    if rule:
        # Apply any gross import allowance separately from national reserves.
        remaining_fx = fx_cap if fx_cap is not None else float("inf")
    elif fx_cap is not None:
        remaining_fx = min(fx_cap, remaining_fx)
    if credit_cap is not None:
        bank_room = min(
            bank_room,
            credit_cap
            - state["loans"]
            - (
                sum(x["balance"] for x in enterprise.loans if x["source"] == "bank")
                if rule
                else 0
            ),
        )
    limits = {
        "technicians": max(
            0,
            p["technicians"]
            + graduates
            - city["rail_local_workshop_hours"] / 1600
            - sum(v["jobs"] for v in live),
        ),
        "lab": labs,
        "fx": remaining_fx,
        "credit": max(0, bank_room),
        "port": p["freight"]["import_capacity_t"]
        + state["operating"]["customs"] * 15
        + state.get("handled", 0) * p["extensions"]["hub_share"],
        "seats": seats,
    }
    # A selected crew reservation can trade off other installations against
    # skilled capacity for this year's shade orders. Unused slots stay idle.
    crew_hold = 0
    if rule and rule["chain_scale"]:
        crew_hold = min(limits["technicians"], rule["chain_crews"])
        limits["technicians"] -= crew_hold
    separate = rule and rule["working_cash_m"] is not None
    if separate:
        tied = fsum(
            v["cost"] * p["credit_fraction"] for v in live if v["id"] == "workshop"
        )
        limits["owner working cash"] = max(0, rule["working_cash_m"] - tied)
    # Keep unfunded bids on record. Scale remaining bids in proportion, independent of priority.
    bids = []
    plans = {}
    renewal = Counter()
    need = Counter()
    for k, weight in p["packages"][package].items():
        base = data.industries[k]
        where = data.weights[k]
        heat = sum(where[r["area"]] * t["zones"][r["heat"]] for r in data.areas)
        item = recipe(t, base, case["storage"], age, heat)
        requested = budget * weight * share
        if k == "grid":
            requested += grid_offer
        # Freight is part of the delivered price, and disposal is prepaid.
        f = p["freight"]
        per_t = sum(
            where[r["area"]]
            * (
                f["port_usd_t"]
                + r["road_km"]
                * (
                    (1 - r["rail_share"]) * f["road_usd_tkm"]
                    + r["rail_share"] * f["rail_usd_tkm"]
                )
            )
            for r in data.areas
        )
        freight = item["mass_t_m"] * item["import_share"] * per_t / 1e6
        disposal = (
            item["mass_t_m"]
            * (t["takeback_usd_t"] + t["process_usd_t"] * item["recovery"])
            / 1e6
        )
        price = case["cost"] + freight + disposal
        renewal[k] = min(state["fund"][k], expired_cost[k]) if budget > 0 else 0
        if rule and not enterprise.frozen:
            renewal[k] = min(state["fund"][k], expired_cost[k] * workshop)
        if continuity.release(p, state, case, k, workshop):
            renewal[k] = min(state["fund"][k], expired_cost[k] * workshop)
        plans[k] = (price, freight, disposal)
        growth = state["performance"].get(k, 1)
        if not case["funded"] and growth < 0.25:
            requested = 0
        caps = {
            "request": (requested + renewal[k]) / price,
            "customer demand": max(0, item["market_m"] - installed(k)),
        }
        if k == "aggregate":
            # Limit the order book to full-rate throughput with buyers and segregated feed.
            ext = p["extensions"]
            yield_t = ext["qualified_share"] * ext["crusher_yield"]
            buyers = ext["road_buyer_t"] / yield_t if yield_t else 0
            caps["qualified road demand"] = max(
                0, min(ext["debris_t"], buyers) / item["units_m"] - installed(k)
            )
        if item["feed"]:
            caps[k.upper() + " feed"] = t[k + "_feed_t_y"] / item["feed"]
        # Refuse a new cohort if full-utilisation receipts cannot cover renewal.
        net = (
            item["fee_share"]
            * case["performance"]
            * (min(1, case["visitors"]) * 0.925 if k == "tourism" else 1)
        )
        if k == "aggregate":
            net *= p["extensions"]["qualified_share"] * p["extensions"]["crusher_yield"]
        net -= (
            max(0, item["gwh_m"]) * t["grid_usd_kwh"]
            + item["charge"] * t["charge_usd_kwh"]
            + max(0, item["water_m3_m"]) * p["water_usd_m3"] / 1e6
        )
        net -= item["service_jobs_m"] * p["wage_usd_y"] / 1e6
        working = 0 if separate and k == "workshop" else p["credit_fraction"]
        net -= price * (item["upkeep_share"] + working * p["credit_rate"])
        if rule and k == "workshop":
            enterprise.base_wage = p["wage_usd_y"]
            requested = (
                enterprise.quote(
                    state,
                    case,
                    item,
                    installed(k),
                    price,
                    net,
                    limits["credit"],
                    p["public_tax"],
                )
                * workshop
            )
            caps["request"] = (requested + renewal[k]) / price
        if not requested and not renewal[k]:
            caps["prior performance or continuity floor"] = 0
        if (
            case["commercial"]
            and net - max(net, 0) * p["public_tax"] < price / item["life_y"]
        ):
            caps["renewal shortfall"] = 0
        if not item["eligible"]:
            caps["qualification"] = 0
        if not rule and (state["external_gap"] > 1e-6 or state["arrears"] > 1e-6):
            caps["prior financing gap"] = 0
        if rule and enterprise.frozen:
            caps["selected procurement hold"] = 0
        q = min(caps.values())
        demand = {
            "technicians": item["build_jobs_m"] + item["service_jobs_m"],
            "lab": item["lab_h_m"],
            "fx": item["import_share"] * price,
            "credit": working * price,
            "port": item["mass_t_m"] * item["import_share"],
            "seats": item["build_jobs_m"] * 0.13,
        }
        if separate:
            demand["owner working cash"] = (p["credit_fraction"] - working) * price
        if rule and k == "workshop" and q > 0:
            # Only additional investment needs a term loan. The blended reservation
            # is an upper bound because own renewal money is spent first.
            demand["credit"] += max(0, q * price - renewal[k]) * rule["bank_share"] / q
        need.update({key: q * v for key, v in demand.items()})
        bids.append(
            (
                item,
                q,
                requested,
                min(reversed(caps), key=caps.get) if not q else min(caps, key=caps.get),
                demand,
            )
        )
    if rule:
        bids = reserve_currency(
            bids, plans, renewal, state, rule, grid_offer, p["credit_fraction"]
        )
        need = Counter()
        for _, q, _, _, demand in bids:
            need.update({key: q * v for key, v in demand.items()})
    # Reorder the same bids inside the same sector envelopes and scarce inputs.
    protected = Counter()
    first = Counter()
    if case["renewal_first"]:
        for x, bid, _, _, demand in bids:
            k = x["id"]
            protected[k] = min(bid, expired_cost[k] / plans[k][0])
            first.update({name: protected[k] * v for name, v in demand.items()})
    initial = min([1, *[limits[k] / n for k, n in first.items() if n > 0]])
    fractions = {
        k: max(0, limits[k] - initial * first[k]) / (n - first[k])
        for k, n in need.items()
        if n - first[k] > 1e-9
    }
    # Renewal bids have already taken priority. Hold part of the remaining
    # workforce out of new builds, without increasing the number available.
    reserve = p.get("continuity", {}).get("reserve", 0)
    if reserve and "technicians" in fractions:
        after_renewal = limits["technicians"] - initial * first["technicians"]
        growth_need = need["technicians"] - first["technicians"]
        fractions["technicians"] = max(0, after_renewal - reserve) / growth_need
    factor = min([1, *fractions.values()])
    decisions = []
    totals = Counter()
    for x, bid, request, reason, demand in bids:
        reserved = protected[x["id"]]
        q = reserved * initial + (bid - reserved) * factor
        if q < bid - 1e-8:
            reason = (
                min(fractions, key=fractions.get)
                if initial == 1
                else min(
                    (k for k in first if first[k] > 0),
                    key=lambda k: limits[k] / first[k],
                )
            )
        k = x["id"]
        price, freight, disposal = plans[k]
        cap = q * price
        cost_freight = q * freight
        own = min(cap, renewal[k])
        public = cap - own
        outside = extra_grid = 0
        if rule:
            direct, held = cover(
                rule, k, public, x["import_share"], enterprise, grid_offer
            )
            national = max(0, q * demand["fx"] - direct - held)
            totals.update(national_fx=national, direct_fx=direct, held_used=held)
            if k == "grid":
                extra_grid = min(public, grid_offer)
                totals["extra_grid"] += extra_grid
                public -= extra_grid
        if rule and k == "workshop":
            outside = public
            enterprise.allocate(outside, held)
            totals["enterprise"] += outside
            if separate:
                totals["working_tied"] += cap * p["credit_fraction"]
            public = 0
        if "continuity" in p and budget == 0:
            require(
                public <= 1e-7 and own <= expired_cost[k] + 1e-7,
                "expansion during hold",
            )
        jobs = q * x["service_jobs_m"]
        state["renewed"][k] = own
        state["retiring"][k] = expired_cost[k]
        state["public_renewal"][k] = min(
            public + extra_grid, max(0, expired_cost[k] - own)
        )
        if rule:
            state["new_replacement"][k] = min(outside, max(0, expired_cost[k] - own))
        if q:
            live.append(
                dict(
                    **x,
                    scale=q,
                    cost=cap,
                    expiry=year + x["life_y"],
                    jobs=jobs,
                    year=year,
                    freight=cost_freight,
                    disposal=disposal * q,
                    public=public + extra_grid,
                )
            )
            state["training"].append(
                (year + x["training_y"], q * demand["seats"] * p["qualified_rate"])
            )
        decisions.append(
            dict(
                id=x["id"],
                path=x["path"],
                request_m=request,
                capital_m=public,
                renewal_cash_m=own,
                delivered_m=cap,
                takeback_m=q * disposal,
                limit=reason,
                commissioned_units=q * x["units_m"] * p["commissioning"],
                unit=x["unit"],
                freight_m=cost_freight,
                skill=x["skill"],
                **{k: v * q for k, v in demand.items()},
            )
        )
        if rule:
            if k == "workshop":
                decisions[-1]["credit"] = (
                    0 if separate else cap * p["credit_fraction"]
                ) + outside * rule["bank_share"]
            decisions[-1].update(
                crew_hold=crew_hold,
                opening_reserves_m=state["fx"],
                reserve_floor_m=p["reserve_floor_m"],
                project_fx_m=direct,
                held_fx_m=held,
                national_fx_m=national,
                imports_m=q * demand["fx"],
                infrastructure_m=extra_grid,
                grid_offer_m=grid_offer if k == "grid" else 0,
                prior_access=state["access"],
                prior_wage_cover=state["wage_cover"],
                prior_arrears_m=state["arrears"],
            )
            from choices.decisions import explain

            explain(
                decisions[-1],
                enterprise,
                offered * p["packages"][package][k] * share
                + (rule["infra_m"] if k == "grid" else 0),
                expired_cost[k],
                state["fund"][k],
                outside,
                workshop,
                risk,
                access,
                wage,
                rule,
                limits,
                state["bank_cash"],
            )
        totals.update(
            capital=public,
            renewal=own,
            purchases=cap,
            imports=q * demand["fx"],
            build_jobs=q * x["build_jobs_m"],
            products=q * x["mass_t_m"],
            feed=q * (x["feed"] or x["mass_t_m"]),
            apprentices=q * demand["seats"],
            pet_t=q * x["feed"] * (x["id"] == "pet"),
            hdpe_t=q * x["feed"] * (x["id"] == "hdpe"),
        )
    for k in need:
        require(sum(r[k] for r in decisions) <= limits[k] + 1e-6, k + " exhausted")
    if rule:
        require(
            totals["national_fx"] <= max(0, state["fx"] - p["reserve_floor_m"]) + 1e-6,
            "reserve use",
        )
        totals["free_technicians"] = crew_hold + max(
            0, limits["technicians"] - sum(r["technicians"] for r in decisions)
        )
        totals["free_allowance"] = max(0, limits["fx"] - totals["imports"])
        totals["free_fx"] = max(
            0, state["fx"] - p["reserve_floor_m"] - totals["national_fx"]
        )
        totals["free_port"] = max(0, limits["port"] - sum(r["port"] for r in decisions))
    if "continuity" in p:
        for key in ("technicians", "fx", "port"):
            totals["free_" + key] = max(0, limits[key] - sum(r[key] for r in decisions))
        for r in decisions:
            r["held_renewal_m"] = r["renewal_cash_m"] if budget == 0 else 0
    if separate:
        totals["working_returned"] = fsum(
            v["cost"] * p["credit_fraction"] for v in expired if v["id"] == "workshop"
        )
    state["expired"] = expired
    for v in expired:
        totals.update(
            retired=v["mass_t_m"] * v["scale"],
            recovered=v["mass_t_m"] * v["scale"] * v["recovery"],
        )
    state["assets"] = live
    gross = totals["capital"] / share
    totals.update(
        training=gross * p["training_share"],
        overlap=gross * p["overlap_share"],
        protection=gross * p["protection_share"],
        legacy=max(0, ceiling - gross),
    )
    return decisions, totals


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
            f["gas"] = service / 1000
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
            demanded = service * case["visitors"]
            limit = service * p["peak_capacity_share"] * (1 - p["resident_reservation"])
            f["peak_visits"] = min(demanded * peak, limit)
            f["visitor_nights"] = min(service, demanded * (1 - peak) + f["peak_visits"])
            f["denied_visits"] = demanded - f["visitor_nights"]
            occupancy = f["visitor_nights"] / service if service else 0
            f["wash"] *= occupancy
            f["process"] *= occupancy
            f["fee"] *= occupancy
            f["visitor_exports"] = f["fee"] * 0.48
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
        # Workshop payouts follow term debt settlement in choices.capital.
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
