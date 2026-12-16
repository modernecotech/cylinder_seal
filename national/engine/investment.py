"""Selection, competing bids, replacement orders and commissioning."""

from collections import Counter
from math import fsum

import continuity
from engine.feedback import capacities, observe
from inputs.physical import recipe
from inputs.transition import require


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
        from engine.currency import cover
        from engine.currency import reserve as reserve_currency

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
    limits = capacities(data, state, year, live, city)
    limits.update(fx=remaining_fx, credit=max(0, bank_room))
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
    weights = p["packages"][package]
    if "feedback" in p:
        asks = p["feedback"]["bids"]
        total = fsum(asks.values())
        weights = {k: v / total if total else 0 for k, v in asks.items()}
        require(budget * share <= total + 1e-6, "orders exceeded the stated need")
    elif "national" in p:
        from engine.strategy import priorities, utility_bids

        weights = priorities(weights, state.get("pressure"))
        if "utility_gaps" in p:
            weights = utility_bids(
                weights, p["utility_gaps"], budget * share, data.industries, installed,
                p["national"]["water"], expansion=p.get("utility_orders"),
            )
    for k, weight in weights.items():
        base = data.industries[k]
        where = data.weights[k]
        heat = sum(where[r["area"]] * t["zones"][r["heat"]] for r in data.areas)
        item = recipe(t, base, case["storage"], age, heat)
        if k == "digital" and "national" in p and year >= p["national"]["start"]:
            # Only new vintages benefit from extended component support.
            item["life_y"] = p["national"]["shock"].get("software_life_y", item["life_y"])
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
        if "feedback" not in p and not case["funded"] and growth < 0.25:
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
        if "utility_orders" in p:
            # The same automated tasks already paid for in the national workload.
            # Keep inspection hours and training places separate from crew time.
            item["build_jobs_m"] *= 1 - p["build_relief"]
            item["service_jobs_m"] *= 1 - p["operating_relief"]
        if "feedback" in p or k in p.get("utility_orders", {}):
            # The gap was already measured after installed supply. Do not
            # apply the old market-size assumption a second time.
            caps.pop("customer demand")
            if k == "desal":
                from engine.strategy import desalination
                water = p["national"]["water"]
                discharge = desalination(item["units_m"], water)["brine"]
                caps["discharge permit"] = max(0, water["brine_limit_mm3"] / discharge - installed(k))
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
    if "utility_orders" in p:
        # Train extra apprentices in unused places at the existing college
        # quote. These optional seats cannot hold up a qualified crew today.
        used = extra = 0
        slots = []
        for x, bid, _, _, demand in bids:
            q = protected[x["id"]] * initial + (bid - protected[x["id"]]) * factor
            funded = plans[x["id"]][0] * p["training_share"] / share * data.industries["college"]["units_m"]
            places = max(0, funded - demand["seats"])
            used += q * demand["seats"]
            extra += q * places
            slots.append((demand, places))
        available_seats = max(0, limits["seats"] - used)
        if "feedback" in p:
            # Count only work delayed for lack of crews. Already funded
            # enrolments and graduates still in training cannot be ordered twice.
            missing = max(0, need["technicians"] - limits["technicians"] - p["feedback"]["pending"])
            entrants = missing / p["qualified_rate"] if p["qualified_rate"] else 0
            available_seats = min(available_seats, max(0, entrants - used))
        fill = min(1, available_seats / extra) if extra else 0
        for demand, places in slots:
            demand["seats"] += fill * places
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
            from engine.decisions import explain

            explain(
                decisions[-1],
                enterprise,
                offered * weights[k] * share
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
    if "feedback" in p:

        observe(p, state, bids, plans, decisions, limits, renewal)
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
