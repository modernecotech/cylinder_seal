"""A public programme nested in the existing capital plan. Constant USD million."""

import numpy as np

from atlas.design import instruction
from atlas.physical import ratio, sum_place
from atlas.project import F, acquire, prepare
from engine.geography.register import IDS, configure, register
from atlas.services import operate
from inputs.transition import require
from model import Data
from engine.social.anchors import anchor

LIMITS = [
    "cash",
    "energy",
    "water",
    "skills",
    "demand",
    "imports",
    "materials",
    "land",
    "freight",
    "none",
]


def backdrop(future, drivers=None):
    b = anchor(future, drivers, resources=True)
    d = Data()
    for a in b["years"]:
        rail = d.city[a["year"]]["rail_capital_usd"] / 1e6
        a["rail_open"] = (
            d.city[a["year"]]["rail_annual_grid_gwh"] / d.rail["annual_grid_gwh"]
        )
        a["workshop_h"] = d.city[a["year"]]["rail_local_workshop_hours"]
        a["capital_space"] = d.g["investment"] - rail
        a["rail_capital_m"] = rail
    return b


def budget(p, year):
    return next(
        (
            p["budget_path"][str(y)]
            for y in range(year, p["start"] - 1, -1)
            if str(y) in p["budget_path"]
        ),
        p["budget_m"],
    )


def run(back, ids, changes=None, *, places=None, detail=False):
    """Return arrays across designs. Each row is independent and deterministic."""
    p = configure(changes)
    people = register() if places is None else places
    designs = [instruction(key, p) for key in ids]
    for d in designs:
        if changes and d["design"] != d["path"]:
            for key, field in (
                ("ownership", "shared"),
                ("automation_access", "tech"),
                ("loan_share", "loan"),
                ("participation", "willing"),
            ):
                if key in changes:
                    d[field] = p[key]
    u, z = prepare(people, designs, p)
    n = len(designs)
    zeros = np.zeros((n, len(people)))
    total_buy = np.zeros((*zeros.shape, len(IDS)))
    stock = total_buy.copy()
    previous = stock.copy()
    debt = zeros.copy()
    paid_reserve = zeros.copy()
    trained = zeros.copy()
    backlog = zeros.copy()
    volunteers = zeros.copy()
    habitat = zeros + p["open_habitat"]
    culture = zeros + p["open_culture"]
    opening = back["years"][0]["adult_m"]
    poorest = np.ones((n, 1)) * 100
    history = []
    arrivals = {}
    restitutions = {}
    maturity = {}
    totals = {}
    pv = np.zeros((n, len(p["discount"])))
    cost_tail = np.zeros_like(pv)
    funds_totals = {}
    active_path = np.array([[bool(x["start"])] for x in designs], dtype=float)
    for a in back["years"]:
        y = a["year"]
        if not p["start"] <= y <= p["end"]:
            continue
        # Draw only inside the inherited space. Larger bids and unavailable funds remain visible.
        proposed = budget(p, y) * active_path
        allocation = np.minimum(proposed, a["capital_space"]) * min(1, a["oil"])
        grant = active_path * p["grant_m"]
        funds = allocation + grant
        start_debt = debt.copy()
        due = maturity.pop(y, zeros)
        interest = debt * p["interest"]
        # Past-due amounts include arrears of interest. Do not add expired principal twice.
        pay_ratio = ratio(funds, sum_place(interest + backlog + due))
        debt_paid = (interest + backlog + due) * pay_ratio
        backlog = (interest + backlog + due) * (1 - pay_ratio)
        debt = np.maximum(0, debt + interest - debt_paid)
        funds = np.maximum(0, funds - sum_place(debt_paid))
        expired = arrivals.pop(y, np.zeros_like(stock))
        stock = np.maximum(0, stock - expired)
        release = restitutions.pop(y, zeros)
        require(np.all(paid_reserve + 1e-8 >= release), "retirement fund")
        paid_reserve = np.maximum(0, paid_reserve - release)
        retired = (expired * u["material_t"]).sum(axis=2)
        recovered = retired * p["recovery"] * p["grade"] * p["process_yield"]
        due_upkeep = (stock * u["upkeep_m"]).sum(axis=2)
        support = ratio(funds, sum_place(due_upkeep))
        keep = due_upkeep * support
        cash = np.maximum(0, funds - sum_place(keep))
        # Paid maintenance and operation precede construction in the same labour pool.
        worker_hours = np.maximum(
            0,
            z["skills"] * z["willing"] * a["adult_m"] / opening
            + trained
            + volunteers
            - z["metro"] * a["workshop_h"],
        )
        labour = (stock * u["staff_h"]).sum(axis=2) * support
        staffed = ratio(worker_hours, labour)
        service = stock * (support * staffed)[:, :, None]
        remaining = np.maximum(0, worker_hours - labour * staffed)
        land = np.maximum(0, z["pop"] * 350 - (stock * u["land_ha"]).sum(axis=2))
        line = np.maximum(0, p["national_line_m"] - sum_place(debt)) * (
            sum_place(backlog) < 1e-7
        )
        # Bids span the proposed budget even if grant payments or debt service fail.
        build = acquire(
            u,
            z,
            p,
            a,
            stock,
            expired,
            remaining,
            proposed + grant,
            cash,
            line,
            land,
            recovered,
        )
        new = build["units"]
        stock += new
        total_buy += new * build["price"]
        # Commission next year. Purchased cohorts remain eligible for life full years.
        for j, life in enumerate(u["life"]):
            end = y + int(life) + 1
            if end not in arrivals:
                arrivals[end] = np.zeros_like(stock)
            arrivals[end][:, :, j] = new[:, :, j]
            restitutions[end] = restitutions.get(end, zeros) + new[:, :, j] * build[
                "price"
            ][:, j] * p["decommission"] / (1 + p["decommission"])
        paid_reserve += build["disposal"]
        # Future retirement releases below use their own original deposit.
        maturity[y + p["term"]] = build["borrow"]
        debt += build["borrow"]
        require(
            np.allclose(
                start_debt + interest + build["borrow"] - debt_paid, debt, atol=1e-7
            ),
            "loan ledger",
        )
        footprint = (stock * u["land_ha"]).sum(axis=2)
        s = operate(z, u, p, a, service, previous, habitat, culture, footprint)
        volunteers = s["care"] * p["redeploy_care"] * z["willing"]
        habitat, culture = s["habitat"], s["culture"]
        trained = 0.93 * trained + s["trained"] * 360 * z["willing"]
        previous = s["active"]
        spend = build["bill"] + keep + debt_paid
        own = sum_place(spend - build["borrow"])
        unused = allocation + grant - own
        require(np.min(unused) >= -1e-6, "cash spent twice")
        require(
            np.allclose(
                sum_place(spend) + unused,
                allocation + grant + sum_place(build["borrow"]),
                atol=1e-7,
            ),
            "programme cash",
        )
        wages = 4.0 * (build["construction"] + labour * staffed) / 1e6
        require(np.all(wages <= keep + build["capex"] + 1e-7), "unfunded wages")
        released = recovered * ratio(
            sum_place(build["materials"]), sum_place(recovered)
        )
        transfer = build["reused"] - released
        require(np.max(np.abs(sum_place(transfer))) < 1e-6, "material transfers")
        for name, value in (
            ("allocated_m", allocation),
            ("unused_m", unused),
            ("grants_m", grant),
            ("unavailable_m", proposed - allocation),
        ):
            funds_totals[name] = funds_totals.get(name, 0) + value[:, 0]
        values = {
            "spend_m": spend,
            "imports_m": build["imports"],
            "water_mm3": s["water"],
            "power_gwh": s["power"],
            "redirected_grid_gwh": s["redirected"],
            "generation_gwh": s["supply"],
            "reused_mm3": s["reuse"],
            "acquired_m": build["capex"],
            "borrowing_m": build["borrow"],
            "upkeep_m": keep,
            "debt_service_m": debt_paid,
            "interest_m": interest,
            "gap_m": np.maximum(0, build["requested"] - build["bill"]),
            "deferred_m": due_upkeep - keep,
            "materials_t": build["materials"],
            "reused_t": build["reused"],
            "retired_t": retired,
            "disposed_t": retired - released,
            "released_t": released,
            "net_transfer_t": transfer,
            "deposits_m": build["disposal"],
            "retirement_paid_m": release,
        }
        for key, v in values.items():
            totals[key] = totals.get(key, 0) + v
        # Physical and cultural conditions remain undiscounted.
        factor = (1 + np.array(p["discount"], float)) ** (y - p["start"])
        pv += sum_place(build["bill"] + keep) / factor
        reach = 100 * s["access"]
        poorest = np.minimum(poorest, reach.min(axis=1, keepdims=True))
        if detail or y == p["end"]:
            site = z["pop"] * 1e6 * p["site_ha_per_person"] + z["site"] * 70000
            area_stats = dict(
                **totals,
                income_m=wages + s["earnings"],
                wage_m=wages,
                shared_m=s["earnings"],
                other_owners_m=s["surplus"] - s["earnings"],
                grain_value_m=s["surplus"],
                food_t=s["food"],
                shade_avoided_gwh=s["shade"] / 1e6,
                time_h=s["care"],
                heritage_visits=s["visits"],
                technician_h=trained,
                active_seats=s["auto"],
                safe_land_ha=s["protected"],
                land_ha=(stock * u["land_ha"]).sum(axis=2),
                harvest_t=s["harvest"] + zeros,
                operating_store_t=s["store"],
                installed_store_t=stock[:, :, F] * u["output"][F],
                packed_t=s["packed"],
                delivered_t=s["sold"],
                routed_t=s["routed"],
                decommission_fund_m=paid_reserve,
                debt_m=debt,
                overdue_m=backlog,
                renewal_m=(stock * build["price"]).sum(axis=2),
                future_upkeep_m=(stock * u["upkeep_m"]).sum(axis=2),
                access_pct=reach,
                habitat_pct=100 * habitat,
                culture_pct=100 * culture,
            )
            nation = {k: sum_place(v)[:, 0] for k, v in area_stats.items()}
            for k in ("access_pct", "culture_pct", "habitat_pct"):
                weights = site / site.sum() if k == "habitat_pct" else z["share"]
                nation[k] = sum_place(area_stats[k] * weights)[:, 0]
            nation.update(
                **funds_totals,
                floor_pct=poorest[:, 0],
                place_gap_pct=np.ptp(reach, axis=1),
                terminal_flow_mm3=s["out"][:, 0],
                baseline_debt_m=zeros[:, 0] + a["debt_m"],
                inherited_debt_m=nation["debt_m"] + a["debt_m"],
            )
            if detail:
                scores = np.stack(
                    [
                        np.minimum(support, build["cash"]) + zeros,
                        s["energy_ratio"],
                        s["water_ratio"],
                        np.minimum(staffed, build["skills"]),
                        s["demand_ratio"],
                        build["currency"] + zeros,
                        build["material"] + zeros,
                        build["land"],
                        s["freight_ratio"],
                        zeros + 0.99999999,
                    ],
                    axis=2,
                )
                history.append(
                    {
                        "year": y,
                        "local": area_stats,
                        "national": nation,
                        "annual": values,
                        "backdrop": a,
                        "purchases": build["units"],
                        "orders": build["bids"],
                        "installed": stock.copy(),
                        "operating": s["active"],
                        "most": total_buy.copy(),
                        "limits": scores,
                        "unused_m": unused,
                        "allocation_m": allocation,
                        "grant_m": grant,
                        "labour_h": worker_hours,
                        "use_h": labour * staffed + build["construction"],
                        "land": land,
                        "retired": expired,
                    }
                )
    # For the closing stock, separately value only the next scheduled renewal per unit.
    for end, cohort in arrivals.items():
        cost_tail += sum_place((cohort * build["price"]).sum(axis=2)) / (
            1 + np.array(p["discount"])
        ) ** (end - p["start"])
    if detail:
        # Illustrate timely settlement after the horizon, with all arrears due first.
        # Maturities retain area and contract vintage. Debt cost is separate from replacement.
        outstanding = debt.copy()
        tail = []
        last = max(max(arrivals), max(maturity))
        milestones = (
            range(p["end"] + 1, last + 1)
            if last - p["end"] <= 100
            else sorted({p["end"] + 1, *arrivals, *maturity})
        )
        prior = p["end"]
        for year in milestones:
            principal = maturity.get(year, zeros) + (
                backlog if prior == p["end"] else 0
            )
            replacement = (
                arrivals.get(year, np.zeros_like(stock)) * build["price"]
            ).sum(axis=2)
            tail.append(
                {
                    "year": year,
                    "interest_m": outstanding * p["interest"] * (year - prior),
                    "settlement_m": principal,
                    "renewal_m": replacement,
                    "deposit_release_m": restitutions.get(year, zeros),
                }
            )
            prior = year
            outstanding = np.maximum(0, outstanding - principal)
        require(np.max(outstanding) < 1e-6, "unsettled closing liability")
        history[-1]["inherited"] = tail
    for i, rate in enumerate(p["discount"]):
        nation[f"pv_{float(rate):g}_m"] = pv[:, i]
        nation[f"tail_{float(rate):g}_m"] = cost_tail[:, i]
    require(
        np.allclose(
            nation["allocated_m"] + nation["grants_m"] + nation["borrowing_m"],
            nation["spend_m"] + nation["unused_m"],
            atol=1e-6,
        ),
        "cumulative sources and uses",
    )
    require(all(np.isfinite(v).all() for v in nation.values()), "non-finite outcomes")
    return nation, history, designs
