"""Substitute funded orders into the monthly national accounts and regional incidence."""

from math import fsum

from engine.contracts.base import TERMS
from engine.contracts.living import households
from engine.contracts.orders import plan, ratio
from engine.contracts.places import FIELDS, update
from inputs.transition import require

FLOW = [
    "spend_m",
    "redirected_m",
    "imports_m",
    "displaced_m",
    "tax_m",
    "debt_m",
    "upkeep_m",
    "renewal_m",
    "power_gwh",
    "diverted_gwh",
    "water_mm3",
    "diverted_mm3",
    "worker_h",
    "lost_h",
    "units",
    "contribution_m",
    "capital_m",
    "draw_m",
    "interest_m",
    "loan_service_m",
    "overdue_m",
    "deferred_m",
    "input_m",
    "service_m",
    "training_m",
    "household_imports_m",
    "equipment_fx_m",
    "build_h",
    "seats",
    "lease_m",
    "wage_m",
    "surplus_m",
    "automation_h",
    "retired_m",
    "deposit_m",
    "fund_m",
    "next_upkeep_m",
    "training_h",
    "operating_h",
    "installed",
    "ordered",
    "mw",
    "ordered_mw",
    "solar_gwh",
    "unused_gwh",
    "productive_loss_m",
    "foregone_m",
    "net_use_m",
    "transfer_m",
    "saved_imports_m",
    "lost_earnings_m",
    "service_h",
    "additional_h",
    "unused_care_h",
    "steel_t",
    "cement_t",
    "steel_supplied_t",
    "cement_supplied_t",
    "process_gwh",
    "process_mm3",
    "steel_technical_t",
    "cement_technical_t",
    "steel_available_t",
    "cement_available_t",
    "steel_stock_t",
    "scrapped_t",
    "substituted_t",
    "rejected_t",
] + FIELDS
MEANS = [
    "service_pct",
    "interruption_h",
    "secure_h",
    "free_h",
    "forced_h",
    "paid_h",
    "chosen_care_h",
    "care_gap_h",
    "idle_h",
    "essential_pct",
    "affordable_pct",
    "disposable",
    "service_care_h",
    "travel_h",
    "low_secure_h",
    "carer_secure_h",
    "middle_secure_h",
    "owner_secure_h",
]


def dispatch(env, a, rows, p, state):
    need = water = generated = 0
    by_name = {r["id"]: r for r in env.locations}
    for n, r in rows.items():
        t = TERMS.get(n)
        r["need_gwh"] = r["service_m"] * 0.06 / a["cost"] + r["digital_gwh"]
        r["need_mm3"] = r["service_m"] * 0.012 / a["cost"] + r.get("extra_water", 0)
        if t:
            r["need_gwh"] += t["power"] * r["funded"] * max(1, a["heat"] ** 0.3)
            r["need_mm3"] += t["water"] * r["funded"]
            generated += r["ready_mw"] * by_name[n]["solar_kwh"] / 1000
        need += r["need_gwh"]
        water += r["need_mm3"]
    # At most the firm seasonal share of local feeder production can cover coincident demand.
    existing = max(
        0,
        a["general_gwh"] * p["power_share"]
        - sum(r["process_gwh"] for r in rows.values()),
    )
    fresh = max(
        0,
        a["nonfarm_mm3"] * p["water_share"]
        - sum(r["process_mm3"] for r in rows.values()),
    )
    cleaning = sum(r["ready_mw"] for r in rows.values()) * 0.0001
    ready = ratio(fresh, cleaning)
    supply = generated * ready * p["transfer"]
    dispatch = min(
        ratio(supply + existing, need), ratio(max(0, fresh - cleaning * ready), water)
    )
    total_use = need * dispatch
    diverted = max(0, total_use - supply)
    taken = water * dispatch + cleaning * ready
    require(
        diverted <= existing + 1e-7 and taken <= fresh + 1e-7,
        "national resource overdraw",
    )
    for n, r in rows.items():
        r["units"] = r["funded"] * dispatch
        r["power_gwh"] = r["need_gwh"] * dispatch
        r["solar_gwh"] = r["ready_mw"] * by_name[n]["solar_kwh"] / 1000 * ready
        r["unused_gwh"] = r["solar_gwh"] * (
            1
            - min(
                p["transfer"], total_use / generated / ready if generated * ready else 0
            )
        )
        r["water_mm3"] = r["need_mm3"] * dispatch + r["ready_mw"] * 0.0001 * ready
        r["diverted_gwh"] = r["power_gwh"] * diverted / total_use if total_use else 0
        r["power_gwh"] += r["process_gwh"]
        r["diverted_gwh"] += r["process_gwh"]
        r["water_mm3"] += r["process_mm3"]
        r["diverted_mm3"] = r["water_mm3"]
        if n in TERMS:
            pressure = min(
                1,
                p["pressure"]
                + 0.04 * max(0, 1 - a["inflow"])
                + 0.02 * max(0, a["heat"] - 1)
                + 0.1 * taken / max(1, a["nonfarm_mm3"]),
            )
            site = update(
                n,
                state["sites"].get(n),
                year=a["year"],
                units=r["units"],
                heat=a["heat"],
                irrigation=a["irrigation"],
                inflow=a["inflow"],
                reliability=a["base"]["reliability"],
                rail_open=a["rail_open"],
                cost=a["cost"],
                survival=p["survival"],
                pressure=pressure,
            )
            state["sites"][n] = site
            r.update({k: site[k] for k in FIELDS})
        state["previous_care"][n] = r["care_h"]
    return dispatch


def settle(env, a, p, state, *, groups=False, programme=None, transition=None):
    rows, limit = plan(env, a, p, state, programme)
    if transition is not None:
        transition.order(env, a, p, state, rows, limit, programme)
    served = dispatch(env, a, rows, p, state)
    net = sum(r["spend_m"] - r["draw_m"] for r in rows.values())
    # Last year's programme tax receipts offset redirection. Prior losses have first call.
    cancelled = max(0, min(limit, net - state["treasury"]))
    require(net <= limit + 1e-6, "redirection exceeds released capital")
    old_productivity = state["forgone"] * p["legacy_yield"]
    for place in env.locations:
        n = place["id"]
        r = rows[n]
        w = place["share"]
        r["productive_loss_m"] = (
            old_productivity * w
            + r["diverted_gwh"] * p["energy_loss_m"]
            + r["diverted_mm3"] * p["water_loss_m"]
        )
        r["service_h"] = r["service_m"] * 0.55e6 / env.wage / a["cost"]
        if transition is None:
            r["automation_h"] = min(
                r["service_h"] * 0.3,
                r["seats"] * 480 * served * env.host["availability"],
            )
        else:
            r["automation_h"] = transition.released(r)
        r["worker_h"] = (
            r["training_h"]
            + r["build_h"]
            + r["operating_h"]
            + r["service_h"]
            - r["automation_h"]
        )
        r["wage_m"] = r["worker_h"] * env.wage / 1e6
        r["surplus_m"] = (
            max(0, r["automation_h"] * env.wage / 1e6 - r["lease_m"])
            + r["food_value_m"]
            + r["equipment_margin_m"]
        )
        require(
            r["wage_m"] + r["input_m"] + r["surplus_m"] - r["food_value_m"]
            <= r["spend_m"] - r["deposit_m"] - r["loan_service_m"] + 1e-6,
            "contract cannot cover wages",
        )
    # A cancelled order also reduces the tax base. If revenue falls, cancel only
    # enough additional settled capital to cover the shortfall within the same budget.
    withholding = p["withholding"]
    before_cut = fsum(
        r["wage_m"] + r["surplus_m"] - 0.35 * r["productive_loss_m"]
        for r in rows.values()
    )
    retention = 1 - withholding * env.legacy_h * env.wage / 1e6
    require(retention > 0, "non-positive fiscal yield")
    required = (net - state["treasury"] - withholding * before_cut) / retention
    cancelled = max(cancelled, min(limit, required))
    state["forgone"] = 0.9 * state["forgone"] + cancelled * (1 - env.old_fx)
    if transition is not None:
        transition.allocate(env, a, rows, cancelled, served)
    group_records = {}
    for place in env.locations:
        n = place["id"]
        r = rows[n]
        w = place["share"]
        r["redirected_m"] = cancelled * w
        r["transfer_m"] = r["spend_m"] - r["draw_m"] - net * w
        r["foregone_m"] = r["redirected_m"] * (1 - env.old_fx)
        r["displaced_m"] = r["foregone_m"] + r["productive_loss_m"]
        r["net_use_m"] = -r["productive_loss_m"]
        # Only additional food replaces a purchase from abroad. Haul is an intermediate cost.
        r["saved_imports_m"] = r["food_value_m"] + r["haul_m"]
        r["imports_m"] = (
            r["input_m"] - r["redirected_m"] * env.old_fx - r["saved_imports_m"]
        )
        r["lost_h"] = (
            r["redirected_m"] * env.legacy_h
            + r["productive_loss_m"] * 0.35e6 / env.wage
        )
        r["additional_h"] = r["worker_h"] - r["lost_h"]
        r["lost_earnings_m"] = r["lost_h"] * env.wage / 1e6
        gross = r["wage_m"] - r["lost_earnings_m"] + r["surplus_m"]
        r["tax_m"] = gross * p["withholding"]
        r["contribution_m"] = gross - r["tax_m"]
        keep = 1 - p["withholding"]
        heads = a["adult_m"] * w
        base = a["base_m"] * place["earnings"] * w
        # Service contracts have explicit throughput. Stop credit at full local demand.
        coverage = (
            r["service_m"]
            * served
            * p["efficiency"]
            / a["cost"]
            / (a["service_cost"] * w)
        )
        local_load = a["base"]["load"] * w
        avg = a["base"]["reliability"]
        local_grid = avg + 0.4 * avg * (1 - avg) * (place["grid"] - 1)
        grid = max(0, min(1, local_grid - r["diverted_gwh"] / local_load))
        r["interruption_h"] = 8760 * (1 - grid)
        # Lost legacy investments leave fewer accessible services next year.
        service = max(
            0,
            min(
                1,
                a["inherited"]
                + coverage * min(a["wet"], 0.5 + 0.5 * grid)
                - r["productive_loss_m"] / (a["service_cost"] * w) * 0.24,
            ),
        )
        r["service_pct"] = 100 * service
        travel = max(
            0, 1.8 + place["road_km"] * 0.0009 - r["travel_saved_h"] / (heads * 52e6)
        )
        price = (
            1
            if p["prices"] == "fixed"
            else 1 + 0.25 * (1 - grid) + 0.10 * max(0, a["cost"] - 1)
        )
        settle_people = households
        if transition is not None:
            transition.region(place, r)
            settle_people = transition.households
        hh = settle_people(
            a,
            income_m=base + r["contribution_m"],
            baseline_m=base,
            labour_h=r["additional_h"],
            care_h=r["care_h"],
            service=service,
            adult_m=heads,
            basket=p["basket"],
            ownership=p["ownership"],
            travel_h=travel,
            price=price,
            worker_cash_m=(r["wage_m"] - r["lost_earnings_m"]) * keep,
            owner_cash_m=r["surplus_m"] * keep,
            automation=r["automation_h"] / (heads * 52e6 * 14),
        )
        for k in MEANS:
            if k in hh:
                r[k] = hh[k]
        for line in hh["groups"]:
            k = "carer" if line["id"] == "care" else line["id"]
            r[k + "_secure_h"] = line["secure_h"]
        if groups:
            group_records[n] = hh["groups"]
        r["unused_care_h"] = max(0, r["care_h"] - r["service_care_h"] * heads * 52e6)
    # A portion of newly affordable purchases uses external suppliers, after contracted imports.
    budget = max(
        0,
        a["fx_room"]
        + state["external"]
        + sum(
            r["draw_m"] - r["loan_service_m"] - r["imports_m"] for r in rows.values()
        ),
    )
    private = min(
        sum(r["net_use_m"] for r in rows.values()),
        sum(r["contribution_m"] for r in rows.values()),
    )
    demand = sum(max(0, r["contribution_m"]) for r in rows.values())
    extra = min(
        budget,
        p["marginal_imports"]
        * max(0, sum(r["contribution_m"] for r in rows.values()) - private),
    )
    for r in rows.values():
        r["household_imports_m"] = (
            extra * max(0, r["contribution_m"]) / demand if demand else 0
        )
        r["imports_m"] += r["household_imports_m"]
    totals = {k: fsum(r[k] for r in rows.values()) for k in FLOW}
    for k in ("cement", "steel"):
        require(
            abs(totals[k + "_supplied_t"] - totals[k + "_t"]) < 1e-6,
            "unmatched material delivery",
        )
    require(
        totals["steel_t"]
        <= totals["steel_available_t"] + totals["substituted_t"] + 1e-6
        and totals["cement_t"] <= totals["cement_available_t"] + 1e-6,
        "unqualified inputs",
    )
    totals.update(
        {k: fsum(rows[r["id"]][k] * r["share"] for r in env.locations) for k in MEANS}
    )
    require(
        abs(
            totals["disposable"] * a["adult_m"] - a["base_m"] - totals["contribution_m"]
        )
        < 1e-6,
        "income reconciliation",
    )
    require(
        abs(totals["transfer_m"]) < 1e-6
        and abs(
            totals["solar_gwh"]
            + totals["diverted_gwh"]
            - totals["unused_gwh"]
            - totals["power_gwh"]
        )
        < 1e-6,
        "interregional settlement",
    )
    if transition is not None:
        transition.aggregate(env, rows, totals)
    return rows, totals, group_records
