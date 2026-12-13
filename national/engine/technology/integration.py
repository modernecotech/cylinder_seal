"""Settle additional contracts through the same people, dated books and dispatch."""

from math import fsum, isfinite

from engine.technology import capability, energy
from engine.contracts.base import settings
from engine.contracts.ledger import account, previous
from engine.contracts.orders import opening
from engine.contracts.settle import settle
from engine.contracts.simulation import inheritance
from inputs.transition import require


def take(left, result):
    for field, used in (
        ("cash_m", result["capital_m"] + result["upkeep_m"]),
        ("fx_m", result["input_m"]),
        *((k, result[k]) for k in ("hours", "gwh", "mm3")),
    ):
        require(
            isfinite(used) and -1e-7 <= used <= left[field] + 1e-6,
            "contract overdraw " + field,
        )
        left[field] = max(0, left[field] - used)


def network(year, result, share):
    """Meter new supply against monthly unmet demand. No credit for spill."""
    months = []
    g = result["supply_gwh"] / 12
    w = result["reused_mm3"] / 12
    for m in year["months"]:
        delivered = min(g, m["unserved_gwh"])
        reused = min(w, m["water_short_mm3"])
        months.append(
            m
            | {
                "served_gwh": m["served_gwh"] + delivered,
                "unserved_gwh": m["unserved_gwh"] - delivered,
                "water_short_mm3": m["water_short_mm3"] - reused,
                "delivered_gwh": delivered,
                "surplus_gwh": g - delivered,
                "reuse_mm3": reused,
                "excess_mm3": w - reused,
            }
        )
    year["months"] = months
    old = year["base"]
    delivered = fsum(m["delivered_gwh"] for m in months)
    reuse = fsum(m["reuse_mm3"] for m in months)
    result.update(
        delivered_gwh=delivered,
        surplus_gwh=result["supply_gwh"] - delivered,
        reuse_applied_mm3=reuse,
    )
    year["base"] = old | {
        "reliability": min(1, old["reliability"] + delivered / old["load"]),
        "water_short": max(0, old["water_short"] - reuse),
    }
    # Only utility-dependent access moves, and only with actual delivery.
    wet = year["wet"]
    year["wet"] = min(1, wet + reuse / sum(m["water_need_mm3"] for m in months))
    year["inherited"] = min(
        1, year["inherited"] + share * (delivered / old["load"] + year["wet"] - wet)
    )


class Contracts:
    """The planner observes this year and the stock carried from past decisions only."""

    def __init__(self, env, policy):
        self.p = policy
        self.first = policy["programme_first"]
        self.tools = capability.opening()
        self.fleet = energy.opening()
        self.locations = env.locations
        self.wage = env.wage
        self.bids = []
        self.last_gap = 0.0

    def __call__(self, cash, fx, hours, rows):
        p, a, w = self.p, self.a, self.w
        # A capped share of national idle hours can be hired by technical suppliers.
        left = {
            "cash_m": max(0, cash),
            "fx_m": max(0, fx),
            "hours": max(0, hours),
            "gwh": a["general_gwh"] * p["power_share"],
            "mm3": a["nonfarm_mm3"] * p["water_share"],
        }
        skills = self.tools["capabilities"]
        autonomy = p["autonomy"] * min(skills["power"], skills["controls"])
        # For the responsive plan only, reserve more of the same envelope for
        # unavailable equipment after a shortfall. Never spend an anticipated saving.
        extra = (
            min(p["power_m"] * 0.25, p["technology_m"] * self.last_gap)
            if p["strategy"] == "adaptive" and p["energy"] == "flexible"
            else 0
        )
        power = energy.step(
            self.fleet,
            w,
            p
            | {
                "autonomy": autonomy,
                "power_m": p["power_m"] - extra,
                "hurdle": p["energy_hurdle"],
            },
            left
            | {
                "hours": min(left["hours"], p["grid_hours"]),
                "gwh": min(left["gwh"], p["grid_gwh"]),
                "mm3": min(left["mm3"], p["grid_mm3"]),
            },
        )
        take(left, power)
        network(a, power, p["interruption"])
        utility = power["delivered_gwh"]
        average = (
            fsum(
                (power[k + "_usd_kwh"] or w["kwh"]) * power[k + "_gwh"]
                for k in ("firm", "grid")
            )
            / power["supply_gwh"]
            if power["supply_gwh"]
            else w["kwh"]
        )
        # A pro-rata tariff on the served pool. The generating contract is paid even if curtailed.
        rate = (
            w["kwh"]
            + (average - w["kwh"]) * utility / sum(m["served_gwh"] for m in a["months"])
            if utility
            else w["kwh"]
        )
        tech = capability.step(
            self.tools,
            w | {"kwh": rate},
            p,
            left
            | {
                "cash_m": min(left["cash_m"], p["technology_m"] + extra),
                "hours": min(left["hours"], p["equipment_hours"]),
                "gwh": min(left["gwh"], p["equipment_gwh"]),
                "mm3": min(left["mm3"], p["equipment_mm3"]),
            },
        )
        take(left, tech)
        self.last_gap = 1 - tech["service"]
        self.bids.append(
            {
                "equipment": tech,
                "power": power,
                "shift_m": extra,
                "tariff": rate,
                "local_power_share": autonomy,
            }
        )
        # Simulated equipment supports the dependent fraction of local operations.
        ratios = tech["by_product"]
        for n, needs in {
            "Baghdad": ("shade", "compute"),
            "Nineveh": ("machinery", "storage"),
            "Dhi Qar": ("pumps", "machinery"),
        }.items():
            rows[n]["funded"] *= 1 - p["exposure"] * (1 - min(ratios[k] for k in needs))
        self.core["efficiency"] *= 1 - p["dependent"] * self.last_gap
        self.core["automation"] *= ratios["compute"]
        # Allocate costs by population in the absence of site evidence. No extra
        # operating import coefficient on these already itemised purchases.
        deposit = tech["deposit_m"] + power["closure_paid_m"]
        residual = (
            fsum(
                b["capital_m"]
                + b["upkeep_m"]
                - b["input_m"]
                - b["hours"] * self.wage / 1e6
                for b in (tech, power)
            )
            - deposit
        )
        require(residual >= -1e-6, "supplier has no disposal funding")
        for r in self.locations:
            row = rows[r["id"]]
            # Prepaid closure has a cash counterparty. Move it out of fixed
            # investment until actual disposal falls due, also on unfinished builds.
            row["equipment_margin_m"] = max(0, residual) * p["margin"] * r["share"]
            row["capital_m"] += r["share"] * (
                tech["capital_m"] + power["capital_m"] - deposit
            )
            row["deposit_m"] += r["share"] * deposit
            row["contract_fund_m"] = r["share"] * (
                tech["disposal_fund_m"] + power["closure_m"]
            )
            row["retired_m"] += r["share"] * (tech["disposal_m"] + power["retired_m"])
            for k, source in [
                ("upkeep_m", "upkeep_m"),
                ("contract_operations_m", "upkeep_m"),
                ("input_m", "input_m"),
                ("operating_h", "hours"),
                ("process_gwh", "gwh"),
                ("process_mm3", "mm3"),
                ("renewal_m", "renewal_m"),
                ("next_upkeep_m", "next_upkeep_m"),
                ("deferred_m", "deferred_m"),
            ]:
                row[k] += r["share"] * (tech[source] + power[source])
        return left["cash_m"], left["fx_m"], left["hours"]


def simulate(env, p, *, trace=False, transition=None):
    contracts = Contracts(env, p)
    core = settings(
        "linked",
        {
            k: p[k]
            for k in (
                "ownership",
                "budget_m",
                "service_m",
                "power_share",
                "water_share",
            )
        },
    )
    if transition is not None:
        core = transition.core
    state = opening()
    prior = previous(env)
    annual = []
    transactions = []
    local = []
    for base, w in zip(env.years, env.observations, strict=True):
        contracts.w = w
        a = contracts.a = base.copy()
        contracts.core = core.copy()
        rows, n, groups = settle(
            env,
            a,
            contracts.core,
            state,
            groups=trace,
            programme=contracts,
            transition=transition,
        )
        months = account(a, n, state, prior, trace=trace)
        bid = contracts.bids[-1]
        tech, power = bid["equipment"], bid["power"]
        if trace:
            for place, values in rows.items():
                local.append(
                    dict(year=w["year"], area=place, groups=groups[place], **values)
                )
            for m, src, old in zip(months, a["months"], base["months"], strict=True):
                m.update(
                    incumbent_served_gwh=old["served_gwh"],
                    incumbent_short_mm3=old["water_short_mm3"],
                    power_added_gwh=power["supply_gwh"] / 12,
                    spill_gwh=src["surplus_gwh"],
                    water_short_mm3=src["water_short_mm3"] + n["diverted_mm3"] / 12,
                    reuse_mm3=src["reuse_mm3"],
                    excess_mm3=src["excess_mm3"],
                )
                transactions.append(m)
        n.update(
            year=w["year"],
            world=w,
            oil_m=sum(m["oil_m"] for m in a["months"]),
            water_short_mm3=a["base"]["water_short"] + n["diverted_mm3"],
            equipment_margin_m=fsum(r["equipment_margin_m"] for r in rows.values()),
            original_access_pct=100 * base["inherited"],
            unmet_gwh=sum(m["unserved_gwh"] for m in a["months"]) + n["diverted_gwh"],
            tech_m=sum(b["capital_m"] + b["upkeep_m"] for b in (tech, power)),
            tech_gwh=tech["gwh"] + power["gwh"],
            tech_mm3=tech["mm3"] + power["mm3"],
            tech_hours=tech["hours"] + power["hours"],
            tech_fx_m=tech["input_m"] + power["input_m"],
            compute_pct=100 * tech["by_product"]["compute"],
            delivery_pct=100 * tech["service"],
            shift_m=bid["shift_m"],
            tariff=bid["tariff"],
            decisions=power["decisions"] + tech["decisions"],
        )
        for k in (
            "research_m",
            "trials",
            "failed",
            "options",
            "lab_h",
            "lab_used_h",
            "failed_m",
            "inventory_m",
            "routes",
            "capabilities",
            "viable",
            "by_product",
            "engineering",
        ):
            n[k] = tech[k]
        for k in (
            "supply_gwh",
            "delivered_gwh",
            "reused_mm3",
            "firm_mw",
            "grid_mw",
            "offline_mw",
            "finish_m",
            "paused_m",
            "retired_mw",
            "reuse_applied_mm3",
            "surplus_gwh",
        ):
            n[k] = power[k]
        require(
            n["tech_m"] <= n["spend_m"] + 1e-6
            and n["tech_fx_m"] <= n["input_m"] + 1e-6
            and n["tech_hours"]
            <= n["worker_h"]
            + (n["automation_h"] if transition is not None else 0)
            + 1e-5,
            "contract missing from accounts",
        )
        require(
            n["diverted_gwh"] <= a["general_gwh"] * p["power_share"] + 1e-6
            and n["diverted_mm3"] <= a["nonfarm_mm3"] * p["water_share"] + 1e-6,
            "unfunded resource use",
        )
        if transition is not None:
            transition.finish(n, tech, bid, trace, months)
        annual.append(n)
    out = {"annual": annual, "policy": p, "future": env.future, "rail_id": env.rail_id}
    if trace:
        tail = inheritance(state, core, a)
        out.update(
            areas=local,
            months=transactions,
            bids=contracts.bids,
            after={
                "pilots": tail,
                "energy": contracts.fleet,
                "machines": contracts.tools["installed"],
            },
        )
    return out
