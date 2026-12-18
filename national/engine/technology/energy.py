"""Supply contracts in USD million, MW, GWh, million cubic metres and hours."""

import json
from math import isfinite

from engine import NATIONAL
from inputs.transition import require

PROFILE = json.loads((NATIONAL / "adaptive" / "energy.json").read_bytes())
ROUTES = ("grid", "firm")
RESOURCES = ("cash_m", "fx_m", "hours", "gwh", "mm3")


def opening():
    return {"year": None, "orders": [], "fleet": []}


def _quote(kind, w, autonomy):
    """One MW in service. Price each bid at current access to replacement parts."""
    t = PROFILE[kind]
    hot = max(1, w["heat"])
    performance = w["quality"] if kind == "firm" else 1 / max(1, w["dust"])
    gross = 8.76 * min(1, t["capacity_factor"] * performance) / hot**0.35
    water = gross * t["water_m3_mwh"] / 1000 * hot**0.4
    consumed = water * t["consumed_share"]
    effluent = water - consumed
    treated = effluent * PROFILE["treatment_yield"]
    pumping = water * PROFILE["pumping_kwh_m3"]
    treatment = effluent * PROFILE["treatment_kwh_m3"]
    own = gross * t["auxiliary"] + pumping + treatment
    available = max(0, gross - own)
    direct = available * t.get("direct_share", 1)
    charge = min(
        available - direct, t.get("storage_mwh", 0) * t.get("cycles", 0) / 1000
    )
    discharge = charge * t.get("roundtrip", 0)
    loss = (direct + discharge) * t["network_loss"]
    net = direct + discharge - loss
    flow = {
        "gross_gwh": gross,
        "internal_gwh": own,
        "pumping_gwh": pumping,
        "treatment_gwh": treatment,
        "charge_gwh": charge,
        "discharge_gwh": discharge,
        "storage_loss_gwh": charge - discharge,
        "curtailed_gwh": available - direct - charge,
        "line_loss_gwh": loss,
        "supply_gwh": net,
        "cooling_mm3": water,
        "consumed_mm3": consumed,
        "reused_mm3": treated,
        "discharge_mm3": effluent - treated,
    }
    # Local qualification substitutes some purchases, at a labour and cost premium.
    switch = 0.35 * autonomy
    productivity = 1 + 0.08 * (w["ai"] - 1) * min(w["chips"], w["software"])
    build_fx = (
        t["build_m"] * t["build_import"] * (1 - switch) * w["imports"] * w["machinery"]
    )
    build = build_fx + t["build_m"] * (1 - t["build_import"] * (1 - 1.2 * switch))
    hours = t["build_hours"] * (1 + switch) / productivity
    cap = {
        "cash_m": build * (1 + PROFILE["closure_share"]),
        "fx_m": build_fx,
        "hours": hours,
        "gwh": t["build_gwh"],
        "mm3": t["build_mm3"],
    }
    fuel = t["fuel_m"] * w["imports"]
    service_fx = t["upkeep_m"] * t["upkeep_import"] * (1 - switch) * w["imports"] + fuel
    service = service_fx + t["upkeep_m"] * (1 - t["upkeep_import"] * (1 - 1.2 * switch))
    op = {
        "cash_m": service,
        "fx_m": service_fx,
        "hours": t["hours"] * (1 + switch),
        "gwh": 0,
        "mm3": water,
    }
    flow["fuel_m"] = fuel
    rate = PROFILE["finance_rate"]
    life = t["life"]
    timing = sum(
        share * (1 + rate) ** i for i, share in enumerate(reversed(t["stages"]))
    )
    pv = sum((1 + rate) ** -i for i in range(1, life + 1))
    # USD million / GWh is numerically USD / kWh. Capital remains due in outages.
    price = (
        (cap["cash_m"] * timing / pv / w["parts"] + service) / net
        if net and w["parts"]
        else None
    )
    return cap, op, flow, price


def step(state, world, policy, limits, *, grid_demand_gwh=None, operating_limits=None, packages=None):
    """Maintain the fleet, finish existing stages, then place this year's orders.

    A national shortfall procures net supply for an unmet load. The separate
    investment study uses a cost comparison against available power instead.
    """
    if grid_demand_gwh is not None:
        require(
            policy["energy"] == "grid"
            and isfinite(grid_demand_gwh)
            and grid_demand_gwh >= 0,
            "invalid grid demand",
        )
    w = world
    year = w["year"]
    require(
        type(year) is int and (state["year"] is None or state["year"] + 1 == year),
        "energy year sequence",
    )
    route = policy["energy"]
    require(route in ("none", "grid", "firm", "flexible"), "unknown energy option")
    hurdle = policy["energy_hurdle"] if "energy_hurdle" in policy else policy["hurdle"]
    left = {k: limits[k] for k in RESOURCES}
    # Later capital orders cannot restore an outage earlier in the year.
    withheld = {}
    if operating_limits is not None:
        for k in RESOURCES:
            require(
                isfinite(operating_limits[k]) and operating_limits[k] >= 0,
                "operating budget",
            )
            withheld[k] = max(0, left[k] - operating_limits[k])
            left[k] = min(left[k], operating_limits[k])
    terms = (hurdle, policy["power_m"], policy["autonomy"], *left.values())
    drivers = (
        w[k]
        for k in (
            "heat",
            "dust",
            "quality",
            "kwh",
            "imports",
            "machinery",
            "ai",
            "parts",
            "chips",
            "software",
        )
    )
    require(
        all(
            type(v) in (int, float) and isfinite(v) and v >= 0
            for v in (*terms, *drivers)
        )
        and type(w["domestic"]) is bool
        and hurdle > 0
        and max(w["parts"], w["chips"], w["software"], policy["autonomy"]) <= 1,
        "invalid power allowance or driver",
    )
    left["cash_m"] = min(left["cash_m"], policy["power_m"])
    state["year"] = year
    quotes = {k: _quote(k, w, policy["autonomy"]) for k in ROUTES}
    decisions = []
    result = dict.fromkeys(
        [
            "capital_m",
            "upkeep_m",
            "input_m",
            "hours",
            "gwh",
            "mm3",
            "renewal_m",
            "next_upkeep_m",
            "firm_mw",
            "grid_mw",
            "retired_mw",
            "retired_m",
            "started_mw",
            "completed_mw",
            "offline_mw",
            "deferred_m",
            "pipeline_mw",
            "pipeline_spent_m",
            "finish_m",
            "paused_m",
            "closure_m",
            "future_upkeep_m",
            "build_mm3",
            "firm_gwh",
            "grid_gwh",
            "closure_paid_m",
        ],
        0.0,
    )
    result.update(dict.fromkeys(quotes["grid"][2], 0.0))

    def pay(units, bill, account):
        quantity = min([units] + [left[k] / v for k, v in bill.items() if v > 0])
        for k, v in bill.items():
            use = quantity * v
            left[k] = max(0, left[k] - use)
            field = {"cash_m": account, "fx_m": "input_m"}.get(k, k)
            result[field] += use
        return quantity

    eligible = []
    for k in ROUTES:
        price = quotes[k][3]
        result[k + "_usd_kwh"] = price
        if route not in (k, "flexible"):
            continue
        if k == "firm" and not w["domestic"]:
            decisions.append("Firm supply unavailable locally")
        elif not w["parts"]:
            decisions.append(k + " lacks parts")
        elif price is None or (grid_demand_gwh is None and price * hurdle > w["kwh"]):
            decisions.append(k + " fails delivered cost test")
        else:
            eligible.append(k)
    def supported(package, cap, op):
        # Project approvals are ceilings on actual invoices, never extra funds.
        # A missing reservation cannot be borrowed from a different site.
        bounds = [package["connected_mw"], package["nameplate_mw"]]
        for field, per_mw in (
            ("local_m", cap["cash_m"] - cap["fx_m"]), ("fx_m", cap["fx_m"]),
            ("hours", cap["hours"]), ("annual_hours", op["hours"]),
            ("annual_upkeep_m", op["cash_m"]), ("annual_fx_m", op["fx_m"]),
        ):
            if per_mw > 0:
                bounds.append(package[field] / per_mw)
        return min(bounds)

    # Installed units have finite calendar lives even if operation is interrupted.
    fleet = []
    for plant in state["fleet"]:
        k = plant["kind"]
        q = plant["mw"]
        if year >= plant["retire"]:
            result["retired_mw"] += q
            result["retired_m"] += plant["closure"]
            continue
        fleet.append(plant)
        result[k + "_mw"] += q
        _, op, flow, _ = quotes[k]
        service = w["parts"] if k == "grid" or w["domestic"] else 0
        if not flow["supply_gwh"]:
            service = 0
        potential = q * service
        if "package" in plant:
            potential = min(potential, supported(plant["package"], dict(cash_m=0, fx_m=0, hours=0), op))
        running = pay(potential, op, "upkeep_m")
        result["offline_mw"] += q - running
        result["deferred_m"] += (q - running) * op["cash_m"]
        for field, value in flow.items():
            result[field] += value * running
        result[k + "_gwh"] += flow["supply_gwh"] * running
    if result["offline_mw"] > 1e-7:
        decisions.append("Part of the fleet is offline")

    for k, amount in withheld.items():
        left[k] += amount
    left["cash_m"] = min(left["cash_m"], max(0, policy["power_m"] - result["upkeep_m"]))
    # Existing works keep priority. A partial invoice cannot complete a stage.
    orders = []

    def advance(order):
        kind = order["kind"]
        cap = quotes[kind][0]
        phases = PROFILE[kind]["stages"]
        due = order["due"]
        active = kind == "grid" or (w["domestic"] and w["quality"] > 0)
        payable = min(due, order["mw"] * w["parts"]) if active else 0
        package = order.get("package")
        if package:
            # Reprice each unpaid stage. A cost shock can strand a partially
            # built project until the remaining work fits the reservation.
            if order["stage"] == len(phases) - 1 and year + 1 < package["online"]:
                payable = 0
            for k, per_mw in (("local_m", cap["cash_m"] - cap["fx_m"]),
                              ("fx_m", cap["fx_m"]), ("hours", cap["hours"])):
                if per_mw:
                    payable = min(payable, package[k] / per_mw)
        done = pay(payable, cap, "capital_m")
        if package:
            package["local_m"] = max(0, package["local_m"] - done * (cap["cash_m"] - cap["fx_m"]))
            for k in ("fx_m", "hours"):
                package[k] = max(0, package[k] - done * cap[k])
        order["spent"] += done * cap["cash_m"]
        result["build_mm3"] += done * cap["mm3"]
        order["due"] -= done
        if order["due"] <= 1e-10 and done:
            order["stage"] += 1
            if order["stage"] == len(phases):
                result["completed_mw"] += order["mw"]
                fleet.append(
                    {
                        "kind": kind,
                        "mw": order["mw"],
                        "retire": year + 1 + PROFILE[kind]["life"],
                        **({"package": package} if package else {}),
                        "closure": order["spent"]
                        * PROFILE["closure_share"]
                        / (1 + PROFILE["closure_share"]),
                    }
                )
                return
            order["due"] = phases[order["stage"]] * order["mw"]
        elif not done:
            result["paused_m"] += order["spent"]
        orders.append(order)
        result["pipeline_spent_m"] += order["spent"]
        result["pipeline_mw"] += order["mw"]
        remaining = order["due"] + sum(phases[order["stage"] + 1 :]) * order["mw"]
        result["finish_m"] += remaining * cap["cash_m"]

    for order in state["orders"]:
        advance(order)
    if grid_demand_gwh is not None:
        result["requested_mw"] = 0
    if eligible:
        kind = min(eligible, key=lambda k: quotes[k][3])
        t = PROFILE[kind]
        cap, op, _, _ = quotes[kind]
        if grid_demand_gwh is None:
            q = min(
                [t["start_mw"] * w["parts"]]
                + [left[k] / max(v, op[k]) for k, v in cap.items() if max(v, op[k]) > 0]
            )
        else:
            # National expansion procures the residual MW needed when the
            # new cohort opens. Count live and already ordered capacity once.
            opens = year + len(t["stages"])
            committed = sum(v["mw"] for v in fleet if v["retire"] > opens)
            committed += sum(v["mw"] for v in orders)
            delivered = quotes[kind][2]["supply_gwh"] * w["parts"]
            request = max(0, grid_demand_gwh / delivered - committed)
            if packages is not None:
                provision = sum(supported(pkg, cap, op) for pkg in packages)
                result["unmatched_mw"] = max(0, request - provision)
                request = min(request, provision)
            result["requested_mw"] = request
            # Stage payments, on-site resources and parts still have to clear.
            q = min(
                [request * w["parts"]]
                + [left[k] / (v * t["stages"][0]) for k, v in cap.items() if v]
            )
        if q > 1e-8:
            result["started_mw"] = q
            decisions.append("Start " + kind)
            for pkg in ([None] if packages is None else packages):
                size = min(q, supported(pkg, cap, op)) if pkg else q
                if size > 0:
                    order = dict(kind=kind, mw=size, stage=0, due=size * t["stages"][0], spent=0.)
                    if pkg:
                        order["package"] = pkg.copy()
                    advance(order)
                    q -= size
                if not q:
                    break
        else:
            if grid_demand_gwh is not None and not result["requested_mw"]:
                decisions.append("Existing or committed supply covers demand")
            else:
                decisions.append("Resources prevent new starts")
    if result["paused_m"]:
        decisions.append("Unfinished works paused")
    for plant in fleet:
        cap, op, _, _ = quotes[plant["kind"]]
        q = plant["mw"]
        result["closure_m"] += plant["closure"]
        result["renewal_m"] += q * cap["cash_m"]
        years = plant["retire"] - year - 1
        if years:
            result["next_upkeep_m"] += q * op["cash_m"]
        result["future_upkeep_m"] += years * q * op["cash_m"]
    state.update(fleet=fleet, orders=orders)
    escrow = PROFILE["closure_share"] / (1 + PROFILE["closure_share"])
    result["closure_paid_m"] = result["capital_m"] * escrow
    result["closure_m"] += result["pipeline_spent_m"] * escrow
    energy = sum(
        result[k]
        for k in (
            "supply_gwh",
            "internal_gwh",
            "storage_loss_gwh",
            "curtailed_gwh",
            "line_loss_gwh",
        )
    )
    water = sum(
        result[k] for k in ("consumed_mm3", "reused_mm3", "discharge_mm3", "build_mm3")
    )
    require(
        abs(energy - result["gross_gwh"]) < 1e-7 and abs(water - result["mm3"]) < 1e-7,
        "energy or water imbalance",
    )
    result["decisions"] = decisions
    require(
        result["capital_m"] + result["upkeep_m"] + 1e-8
        >= result["input_m"] + result["hours"] * PROFILE["wage_usd_h"] / 1e6,
        "energy contract wages",
    )
    return result
