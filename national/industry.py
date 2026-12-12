"""Annual applications, shared inputs, asset vintages, contracted service accounts."""

from collections import Counter

from inputs.physical import recipe
from inputs.transition import require


def locations(data, x):
    """Relative demand, freight and exposure. All service weights sum to one."""
    f = data.p["freight"]
    weights = {}
    for r in data.areas:
        rural = r["rural"] / r["residents"]
        freight = r["road_km"] * (
            (1 - r["rail_share"]) * f["road_usd_tkm"] + r["rail_share"] * f["rail_usd_tkm"]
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
        weights[r["area"]] = r["residents"] * match / (1 + (freight + f["port_usd_t"]) / 200)
    return {k: v / sum(weights.values()) for k, v in weights.items()}


def invest(data, state, case, package, year, city):
    p, t = data.p, data.t
    age = year - p["start"]
    budget = p["annual_ceiling_m"]
    share = 1 - p["training_share"] - p["overlap_share"] - p["protection_share"]
    live, expired = [], []
    for v in state["assets"]:
        (live if v["expiry"] > year else expired).append(v)

    def installed(k):
        return sum(v["scale"] for v in live if v["id"] == k)

    # Only prior graduates and labs can help this year's investments.
    graduates = sum(n for date, n in state["training"] if date <= year < date + 8)
    labs = p["lab_hours"] + installed("college") * 9
    seats = p["apprentice_places"] + installed("college") * 7
    remaining_fx = min(p["fx_cap_m"], max(0, state["fx"] - p["reserve_floor_m"]))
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
        "credit": max(0, p["credit_limit_m"] - state["loans"]),
        "port": p["freight"]["import_capacity_t"],
        "seats": seats,
    }
    # Keep unfunded bids on record. Scale remaining bids in proportion, independent of priority.
    bids = []
    need = Counter()
    for k, weight in p["packages"][package].items():
        base = data.industries[k]
        where = data.weights[k]
        heat = sum(where[r["area"]] * t["zones"][r["heat"]] for r in data.areas)
        item = recipe(t, base, case["storage"], age, heat)
        requested = budget * weight * share
        price = case["cost"]
        caps = {
            "request": requested / price,
            "customer demand": max(0, item["market_m"] - installed(k)),
        }
        if item["feed"]:
            caps[k.upper() + " feed"] = t[k + "_feed_t_y"] / item["feed"]
        # Refuse a new cohort if full-utilisation receipts cannot cover renewal.
        net = (
            item["fee_share"]
            * case["performance"]
            * (case["visitors"] * 0.925 if k == "tourism" else 1)
        )
        net -= item["service_jobs_m"] * p["wage_usd_y"] / 1e6
        net -= price * (
            item["upkeep_share"] + p["credit_fraction"] * (p["credit_rate"] + 1 / item["life_y"])
        )
        if case["commercial"] and net - max(net, 0) * p["public_tax"] < price / item["life_y"]:
            caps["renewal shortfall"] = 0
        if not item["eligible"]:
            caps["qualification"] = 0
        if state["arrears"] > 1e-6 or state["external_gap"] > 1e-6:
            caps["prior financing gap"] = 0
        q = min(caps.values())
        demand = {
            "technicians": item["build_jobs_m"] + item["service_jobs_m"],
            "lab": item["lab_h_m"],
            "fx": item["import_share"] * price,
            "credit": p["credit_fraction"] * price,
            "port": item["mass_t_m"] * item["import_share"],
            "seats": item["build_jobs_m"] * 0.13,
        }
        need.update({key: q * v for key, v in demand.items()})
        bids.append((item, q, requested, min(caps, key=caps.get), demand))
    fractions = {k: limits[k] / n for k, n in need.items() if n > 0}
    factor = min([1, *fractions.values()])
    decisions = []
    totals = Counter()
    for x, bid, request, reason, demand in bids:
        q = bid * factor
        if factor < 1 and bid:
            reason = min(fractions, key=fractions.get)
        cap = q * case["cost"]
        jobs = q * x["service_jobs_m"]
        cost_freight = 0
        for r in data.areas:
            f = p["freight"]
            cost_freight += (
                data.weights[x["id"]][r["area"]]
                * q
                * demand["port"]
                * (
                    f["port_usd_t"]
                    + r["road_km"]
                    * ((1 - r["rail_share"]) * f["road_usd_tkm"] + r["rail_share"] * f["rail_usd_tkm"])
                )
                / 1e6
            )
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
                capital_m=cap,
                limit=reason,
                commissioned_units=q * x["units_m"],
                unit=x["unit"],
                freight_m=cost_freight,
                skill=x["skill"],
                **{k: v * q for k, v in demand.items()},
            )
        )
        totals.update(
            capital=cap,
            imports=q * demand["fx"],
            build_jobs=q * x["build_jobs_m"],
            products=q * x["mass_t_m"],
            feed=q * (x["feed"] or x["mass_t_m"]),
            apprentices=q * demand["seats"],
            pet_t=q * x["feed"] * (x["id"] == "pet"),
            hdpe_t=q * x["feed"] * (x["id"] == "hdpe"),
        )
    for k in need:
        require(factor * need[k] <= limits[k] + 1e-6, k + " exhausted")
    for v in expired:
        totals.update(
            retired=v["mass_t_m"] * v["scale"], recovered=v["mass_t_m"] * v["scale"] * v["recovery"]
        )
    state["assets"] = live
    gross = totals["capital"] / share
    totals.update(
        training=gross * p["training_share"],
        overlap=gross * p["overlap_share"],
        protection=gross * p["protection_share"],
        legacy=max(0, budget - gross),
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
        performance = case["performance"]
        cost = v["cost"]
        elec = q * v["gwh_m"]
        service = q * v["units_m"] * performance
        f = Counter(
            jobs=v["jobs"],
            capital_stock_m=cost,
            capacity=service,
            fee=q * v["fee_share"] * performance,
            upkeep=cost * v["upkeep_share"],
            wages=v["jobs"] * p["wage_usd_y"] / 1e6,
            replacements=cost / v["life_y"],
            charge=q * v["charge"],
            discharge=q * v["discharge"],
            solar=max(0, -elec) * performance * (k == "solar"),
            process=max(0, elec),
            saving=max(0, -elec) * performance * (k != "solar"),
            comfort=q * v["comfort"] * performance,
            wash=max(0, q * v["water_m3_m"]) / 1e6,
            water_saved=max(0, -q * v["water_m3_m"]) * performance / 1e6,
            operating_fx=cost * v["upkeep_share"] * v["import_share"],
            stock_t=q * v["mass_t_m"],
        )
        if k == "water":
            f["reuse"] = f["water_saved"] * 0.15
            f["water_saved"] -= f["reuse"]
            f["leaks"] = f["water_saved"]
        if k == "tourism":
            # Peak demand must leave room for residents at shared facilities.
            peak = p["visitor_peak_share"]
            demanded = service * case["visitors"]
            limit = service * p["peak_capacity_share"] * (1 - p["resident_reservation"])
            f["peak_visits"] = min(demanded * peak, limit)
            f["visitor_nights"] = demanded * (1 - peak) + f["peak_visits"]
            f["denied_visits"] = demanded - f["visitor_nights"]
            f["wash"] *= f["visitor_nights"] / service
            f["process"] *= f["visitor_nights"] / service
            f["fee"] *= f["visitor_nights"] / service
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
        f["committed_m"] = cost * (v["year"] == year)
        f["capital_fx"] = f["committed_m"] * v["import_share"]
        f["credit_service"] = cost * p["credit_fraction"] * (p["credit_rate"] + 1 / v["life_y"])
        sectors.setdefault(k, Counter()).update(f)
        flows.update(f)
    return sectors, flows


def operate(data, sectors, flows, case, crop_ratio, dispatch):
    """Each operator stands on its own. No pooling of losses to manufacture a dividend."""
    p = data.p
    for k, s in sectors.items():
        if k in ("dates", "crops", "battery"):
            ratio = dispatch if k == "battery" else crop_ratio
            for field in ("fee", "food_saved_t"):
                flows[field] -= s[field] * (1 - ratio)
                s[field] *= ratio
        gross = s["fee"] - s["upkeep"] - s["wages"] - s["commission"] - s["credit_service"]
        tax = max(0, gross) * p["public_tax"]
        residue = max(0, gross - tax - s["replacements"])
        reserve = residue * p["reserve_share"]
        retained = residue * p["reinvestment"]
        available = residue - reserve - retained
        worker = available * case["worker_share"]
        citizen = (
            (available - worker) * case["dividend_share"] if case["audited"] and case["settled"] else 0
        )
        m = {
            "margin": gross,
            "unsubsidised": gross - tax - s["replacements"],
            "tax": tax,
            "reserve": reserve,
            "reinvest": retained,
            "worker": worker,
            "citizen": citizen,
            "retained_profit": available - worker - citizen,
            "operating_gap": max(0, -gross),
        }
        s.update(m)
        flows.update(m)
    return flows
