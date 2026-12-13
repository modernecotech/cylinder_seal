"""Stock, qualified labour and cash decisions before household settlement."""

from collections import Counter, defaultdict
from math import fsum

from engine.contracts.base import POLICY, TERMS
from inputs.iraq_workload import workload
from inputs.transition import require


def ratio(supply, need):
    return min(1, max(0, supply) / need) if need > 1e-12 else 1.0


def opening():
    return {
        "treasury": 0.0,
        "external": 0.0,
        "forgone": 0.0,
        "prior": 0.0,
        "retirement": defaultdict(list),
        "stock": Counter(),
        "trained": Counter(),
        "school": defaultdict(Counter),
        "maturity": defaultdict(Counter),
        "loans": Counter(),
        "overdue": Counter(),
        "sites": {},
        "deposit": Counter(),
        "previous_care": Counter(),
    }


def release(state, p, a):
    year = a["year"]
    for k in state["trained"]:
        state["trained"][k] *= 0.94
    state["trained"].update(state["school"].pop(year, {}))
    retired = Counter()
    metal = 0.0
    for name, kind, q, deposit in state["retirement"].pop(year, []):
        state["stock"][name, kind] -= q
        state["deposit"][name] -= deposit
        retired[name] += deposit
        metal += q * POLICY["tonnes"]["steel"][kind]
        require(
            state["stock"][name, kind] >= -1e-7 and state["deposit"][name] >= -1e-7,
            "unfunded retirement",
        )
    limit = p["budget_m"]
    for y, amount in sorted(p["budget_path"].items()):
        if int(y) <= year:
            limit = amount
    return min(limit, a["headroom"]), retired, metal


def trades(place, a, state, p):
    # A small competitive share of observed working time. Training graduates enter with a lag.
    name = place["id"]
    careers = (
        place["manufacturing_share"]
        + place["utilities_share"]
        + place["construction_share"]
    )
    offered = (
        place["residents"]
        * 0.64
        * place["employment_ratio"]
        * place["hours"]
        * place["work_months_year"]
        * place["work_weeks_month"]
        * careers
        * 0.002
    )
    if name == "Baghdad":
        offered = max(0, offered - a["workshop"])
    rates = {
        "civil": 0.25,
        "mechanical": 0.22,
        "electrical": 0.19,
        "cultural": 0.10,
        "waterworks": 0.16,
        "habitat": 0.08,
    }
    return {
        k: v * offered * p["capacity"] + state["trained"][name, k]
        for k, v in rates.items()
    }


def plan(env, a, p, state, programme=None):
    y = a["year"]
    stock = state["stock"]
    limit, retired, metal = release(state, p, a)
    cost = a["cost"]
    available = min(limit, max(0, limit + state["treasury"]))
    currency = max(0, a["fx_room"] + state["external"])
    line = max(0, p["credit_m"] - sum(state["loans"].values()))
    loc = {r["id"]: r for r in env.locations}
    rows = {name: Counter() for name in loc}
    # Authorised orders may roll only on settled capital, excluding inherited rail.
    maturity = state["maturity"].pop(y, Counter())
    dues = {}
    for name, loan in state["loans"].items():
        interest = loan * p["rate"]
        dues[name] = state["overdue"][name] + maturity[name] + interest
        rows[name]["interest_m"] = interest
    cover = ratio(min(available, currency), sum(dues.values()))
    for name, due in dues.items():
        payment = cover * due
        rows[name]["loan_service_m"] = payment
        state["overdue"][name] = due - payment
        state["loans"][name] += rows[name]["interest_m"] - payment
        available -= payment
        currency -= payment
    # Only settled general service contracts support people. No time savings without leases.
    heads = (
        a["unemployment"] * 1200 * p["capacity"]
        + sum(state["previous_care"].values()) * 0.035
    )
    targets = {
        n: r["share"] * (r["equity"] if p["allocation"] == "need" else 1)
        for n, r in loc.items()
    }
    expansion = p["service_m"] * min(1, max(0, (y - p["start"]) / p["service_ramp"]))
    routine = {}
    for n, pl in TERMS.items():
        pilot = max(0, stock[n, n])
        mw = max(0, stock[n, "feeder"])
        routine[n] = (pilot * pl["upkeep"] + 0.035 * mw) * cost
        rows[n].update(installed=pilot, mw=mw, retired_m=retired[n])
    base_need = sum(routine.values())
    target = 0.0
    service_h = 0.55e6 / env.wage

    def operate():
        nonlocal available, currency, heads
        labour = sum(
            rows[n]["installed"] * t["hours"] + rows[n]["mw"] * 1500
            for n, t in TERMS.items()
        )
        support = min(
            ratio(available, base_need),
            ratio(currency, base_need * 0.09),
            ratio(heads, labour),
        )
        for n, price in routine.items():
            row = rows[n]
            row["upkeep_m"] = support * price
            row["deferred_m"] = price * (1 - support)
            row["operating_h"] = support * (
                row["installed"] * TERMS[n]["hours"] + row["mw"] * 1500
            )
            row["funded"] = row["installed"] * support
            row["ready_mw"] = row["mw"] * support
        heads -= labour * support
        available -= base_need * support
        currency -= base_need * support * 0.09

    def buy_services():
        nonlocal target, available, currency, heads
        target = max(
            0, min(expansion, available, currency / 0.16, heads / service_h * cost)
        )
        available -= target
        currency -= target * 0.16
        heads -= target * service_h / cost

    def additional():
        nonlocal available, currency, heads
        if programme is not None:
            available, currency, heads = programme(available, currency, heads, rows)

    if p["priority"] == "maintenance":
        operate()
        if programme is not None and programme.first:
            additional()
            buy_services()
        else:
            buy_services()
            additional()
    else:
        buy_services()
        operate()
        additional()
    # Independent leases use spare facility power. Imported equipment and licences are inside the service bill.
    requests = target / cost * 95 * p["automation"]
    free = max(
        0,
        env.host["max_facility_gwh_year"]
        * 1e6
        / (env.host["it_kwh_per_user_year"] * env.host["pue"])
        - a["base"]["ai_users"],
    )
    digital = workload(env.host, env.site, min(free, requests), state["prior"])
    state["prior"] = digital["users"]
    lease = (
        digital["cost"]
        + digital["users"]
        * env.host["replacement_usd_per_seat"]
        / env.host["equipment_life_years"]
        / 1e6
    )
    require(lease <= target * 0.16 + 1e-8, "unfunded computing")
    # Training and location-specific feeder work compete with expanding the sites.
    tenders = []
    for name in TERMS:
        goal = p["blocks"].get(name, 0)
        if not goal:
            continue
        r = rows[name]
        t = TERMS[name]
        skills = trades(loc[name], a, state, p)
        if p["train"] is not None and y >= p["train"]:
            tuition = max(
                0, min(available, p["training_m"] * min(1, goal / 150), heads / 28000)
            )
            r["training_m"] = tuition
            r["training_h"] = tuition * 28000
            available -= tuition
            heads -= r["training_h"]
            for k, h in t["trades"].items():
                state["school"][y + p["training_lag"]][name, k] += (
                    tuition / cost * 180000 * h / t["build_h"]
                )
        if p["feeders"] is not None and y >= p["feeders"]:
            # PV feeder MW require electrical hours before the local site can use them.
            q = max(
                0,
                min(
                    goal * 0.8 - r["mw"],
                    20,
                    skills["electrical"] / 4100,
                    skills["civil"] / 2600,
                ),
            )
            skills["electrical"] -= q * 4100
            skills["civil"] -= q * 2600
            tenders.append((name, "feeder", q, 1.1, 6700, 0.6))
        if y >= p["starts"].get(name, p["start"]):
            q = max(
                0,
                min(
                    goal - r["installed"],
                    35,
                    min(skills[k] / h for k, h in t["trades"].items()),
                ),
            )
            tenders.append(
                (name, name, q, t["cost"], t["build_h"], POLICY["foreign"][name])
            )
    request = fsum(q * unit * cost for _, _, q, unit, _, _ in tenders)
    imported = fsum(q * unit * cost * fx for _, _, q, unit, _, fx in tenders)
    hours = fsum(q * h for _, _, q, _, h, _ in tenders)
    funding = (
        0
        if sum(state["overdue"].values()) > 1e-7
        else min(p["loan_share"], max(0, line) / request if request else 0)
    )
    raw = {
        k: sum(q * POLICY["tonnes"][k][kind] for _, kind, q, _, _, _ in tenders)
        for k in ("cement", "steel")
    }
    source = {"cement": "Nineveh", "steel": "Baghdad"}
    recovered = metal * p["recovery"] * p["qualified"] * p["processing_yield"]
    supplies = {}
    for k, n in source.items():
        rated = loc[n][k + "_capacity_t"]
        potential = rated * p["condition"] * (1 - p["utilisation"])
        supplies[k] = potential * p["qualified"] * p["contractible"]
        rows[n][k + "_technical_t"] = potential
        rows[n][k + "_available_t"] = supplies[k]
    process_power = raw["cement"] * 0.00011 + raw["steel"] * 0.0006
    process_water = raw["cement"] * 0.0000004 + raw["steel"] * 0.000003
    # Reserve already committed process loads before tendering for material.
    grid_room = a["general_gwh"] * p["power_share"]
    water_room = a["nonfarm_mm3"] * p["water_share"]
    if programme is not None:
        grid_room -= sum(r["process_gwh"] for r in rows.values())
        water_room -= sum(r["process_mm3"] for r in rows.values())
    award = min(
        ratio(supplies["cement"], raw["cement"]),
        ratio(supplies["steel"] + recovered, raw["steel"]),
        ratio(grid_room, process_power),
        ratio(water_room, process_water),
        ratio(available, request * (1 + p["retire_share"] - funding)),
        ratio(currency, imported - request * funding),
        ratio(heads, hours),
    )
    placed = min(recovered, award * raw["steel"])
    rows["Baghdad"].update(
        scrapped_t=metal, substituted_t=placed, rejected_t=metal - placed
    )
    for k, n in source.items():
        rows[n][k + "_supplied_t"] = raw[k] * award
        rows[n]["process_gwh"] += (
            raw[k] * award * (0.00011 if k == "cement" else 0.0006)
        )
        rows[n]["process_mm3"] += (
            raw[k] * award * (0.0000004 if k == "cement" else 0.000003)
        )
    for n, kind, q, unit, h, fx in tenders:
        q *= award
        x = rows[n]
        invoice = q * unit * cost
        deposit = invoice * p["retire_share"]
        close = y + POLICY["lives"][kind] + 1
        state["stock"][n, kind] += q
        state["retirement"][close].append((n, kind, q, deposit))
        state["deposit"][n] += deposit
        x["capital_m"] += invoice
        x["deposit_m"] += deposit
        x["ordered_mw" if kind == "feeder" else "ordered"] += q
        x["build_h"] += q * h
        for k in source:
            x[k + "_t"] += q * POLICY["tonnes"][k][kind]
        x["input_m"] += invoice * fx
        x["draw_m"] += invoice * funding
        state["loans"][n] += invoice * funding
        state["maturity"][y + p["term"]][n] += invoice * funding
    require(
        sum(state["loans"].values()) >= -1e-6 and hours * award <= heads + 1e-5,
        "crew or loan balance",
    )
    for n, r in rows.items():
        share = targets[n]
        r["service_m"] = share * target
        r["input_m"] += (
            0.09 * (r["upkeep_m"] - r["contract_operations_m"]) + 0.16 * r["service_m"]
        )
        r["steel_stock_t"] = sum(
            stock[n, k] * value for k, value in POLICY["tonnes"]["steel"].items()
        )
        r["debt_m"] = max(0, state["loans"][n])
        r["overdue_m"] = state["overdue"][n]
        r["fund_m"] = state["deposit"][n] + r["contract_fund_m"]
        r["seats"] = digital["users"] * share
        r["lease_m"] = lease * share
        r["equipment_fx_m"] = share * (digital["fx"] + lease - digital["cost"])
        r["digital_gwh"] = digital["gwh"] * share
        r["spend_m"] = sum(
            r[k]
            for k in (
                "capital_m",
                "service_m",
                "loan_service_m",
                "training_m",
                "upkeep_m",
                "deposit_m",
            )
        )
        if n in TERMS:
            r["renewal_m"] += (
                cost
                * (stock[n, n] * TERMS[n]["cost"] + stock[n, "feeder"] * 1.1)
                * (1 + p["retire_share"])
            )
            r["next_upkeep_m"] += cost * (
                stock[n, n] * TERMS[n]["upkeep"] + stock[n, "feeder"] * 0.035
            )
    return rows, limit
