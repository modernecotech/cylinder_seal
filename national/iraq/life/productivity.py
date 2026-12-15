"""Fund the existing technology and grid contracts in the monthly economy.

Cash and FX in USD millions, energy in GWh, water in million cubic metres.
Opening capacity serves current orders. At close the same service is replayed
with the actual residual investment budget to commit next year's equipment.
"""

from copy import deepcopy
from functools import lru_cache
import json
from math import fsum, isclose

from engine import NATIONAL
from engine.technology import tasks
from inputs.transition import require


@lru_cache
def terms():
    def read(path):
        return json.loads((NATIONAL / path).read_bytes())

    return (
        read("development/network.json")["policy"],
        read("adaptive/worlds.json"),
        read("adaptive/plans.json")["defaults"],
    )


def check_same(a, b, label):
    require(isclose(a, b, rel_tol=1e-10, abs_tol=1e-6), label)


def dispatch(row, amount):
    """Run flexible loads on surplus power first, then on unreserved supply."""
    extra = min(amount, max(0, row["curtailed_gwh"]))
    row["curtailed_gwh"] -= extra
    for k in ("load_gwh", "served_gwh", "production_gwh"):
        row[k] += extra
    row["reserved_gwh"] += amount
    return extra


class Production:
    def __init__(self, rule):
        from engine.technology import energy

        self.config = tasks.profile(rule.task_profile)
        self.tasks = tasks.opening()
        self.grid = energy.opening()
        self.policy, worlds, self.power = terms()
        self.hours = self.policy["hours"]
        self.world = worlds["defaults"]
        self.events = worlds["events"][rule.technology_path]
        self.records = []
        self.hour_yield = 1

    def grid_order(self, state, limits, build):
        from engine.technology import energy

        if not build:
            self.operating_limits = limits
        policy = self.power | dict(energy="grid" if build else "none", power_m=limits["cash_m"])
        return energy.step(
            state,
            self.world,
            policy,
            limits,
            grid_demand_gwh=self.demand_gwh if build else None,
            operating_limits=self.operating_limits if build else None,
        )

    def operate(self, book):
        d, year = book.data, book.case["year"]
        self.world = self.world | self.events.get(str(year), {}) | dict(year=year)
        self.wage = d.p["wage_usd_y"] / self.hours
        if book.t == 1:
            self.opening_output_per_hour = book.years[0][0]["annual_real_gdp_bn"] / (
                book.offers * self.hours
            )
        # Size the workload from observed production, not a GDP target. Paid
        # modernisation reduces conventional hours per unit before task savings.
        self.gross = max(
            book.offers * self.hours,
            book.years[-1][0]["annual_real_gdp_bn"]
            / (self.opening_output_per_hour * self.hour_yield),
        )

        scope = self.policy["scope"]
        # Apply the national workload mix to actual offers. A separate AI
        # seat programme is switched off so it cannot save the same hour.
        public = min(self.gross, d.g["salary"] * 1e6 / self.wage)
        self.demand = {
            k: w * hours * book.eligibility
            for key, hours in (("public_mix", public), ("private_mix", self.gross - public))
            for k, w in scope[key].items()
        }
        self.available = max(0, book.offers * self.hours - public) * book.take_up
        self.private_scale = (self.gross - public) / max(1, book.offers * self.hours - public)
        self.gwh = [max(0, r["served_gwh"] - r["reserved_gwh"]) for r in book.physics]
        self.water = [
            max(0, min(r["spill_mm3"], d.t["abstraction_cap_km3"] * 1000 / 12 - r["withdrawn_mm3"]))
            for r in book.physics
        ]
        cash = max(0, book.firm_cash)
        # Crude and legacy collections settle in equal monthly instalments.
        # Match their net cash against monthly operating invoices, never against
        # future factory sales or an undrawn loan commitment.
        fx = (
            book.state["fx"] + (0.92 * book.oil + 0.72 * book.legacy) * 1000
            if book.case["spares_available"]
            else 0
        )
        grid = self.grid_order(
            deepcopy(self.grid),
            dict(cash_m=cash, fx_m=fx, hours=self.available, gwh=0, mm3=fsum(self.water)),
            False,
        )
        self.supply = grid
        # Net supply is measured after the grid model's own use and losses.
        for i, r in enumerate(book.physics):
            new = grid["supply_gwh"] / 12
            used = min(new, r["unserved_gwh"])
            r["solar_gwh"] += new
            r["curtailed_gwh"] += new - used
            r["served_gwh"] += used
            r["unserved_gwh"] -= used
            self.gwh[i] += used + max(0, r["curtailed_gwh"])
        limits = dict(
            cash_m=max(0, cash - grid["upkeep_m"]),
            fx_m=max(0, fx - grid["input_m"]),
            hours=max(0, self.available - grid["hours"]),
            gwh=fsum(self.gwh),
            mm3=max(0, fsum(self.water) - grid["mm3"]),
        )
        bills = {}
        self.service = tasks.step(
            self.tasks.copy(),
            self.config,
            self.world,
            limits,
            self.demand,
            self.wage,
            payments=bills,
        )
        self.ops = bills["operation"]
        self.cost = grid["upkeep_m"] + self.ops["cash_m"]
        self.imports = grid["input_m"] + self.ops["fx_m"]
        self.support = grid["hours"] + self.ops["hours"]
        self.saved = self.service["saved_h"]

        # Use-specific rates retain supervision, errors and hands-on work.
        def saved_rate(group):
            return (
                fsum(w * self.service["rates"][k] for k, w in scope[group].items())
                * book.eligibility
            )

        self.public = saved_rate("public_mix")
        self.private = saved_rate("private_mix")
        self.relief = self.private - self.support / max(1, self.gross - public)
        self.required_ratio = self.private_scale * (1 - self.relief)
        self.work_cover = min(1, book.take_up / max(1e-9, self.required_ratio))
        # Installation is a subset of construction work already offered and
        # paid. Unavailable technicians delay orders, never today's service.
        self.build_hours = (
            (self.gross - public)
            * scope["private_mix"]["build"]
            * self.work_cover
            * (1 - self.service["rates"]["build"] * book.eligibility)
        )
        self.operating = self.service["rates"]["operating"] * book.eligibility
        self.background = self.service["rates"]["background"] * book.eligibility
        self.operating = max(0, self.operating - self.support / max(1, self.gross - public))
        self.background = max(0, self.background - self.support / max(1, self.gross - public))
        self.task_energy = self.ops["gwh"]
        available_gwh = fsum(self.gwh)
        for i, r in enumerate(book.physics):
            energy = self.task_energy * self.gwh[i] / available_gwh if available_gwh else 0
            r["task_gwh"] = energy
            r["task_surplus_gwh"] = dispatch(r, energy)
            self.gwh[i] -= energy
        # Size the grid for the highest monthly shortfall at commissioning.
        # Local population growth is known to the case. No future sales are assumed.
        from .catalogue import N, residents
        from engine.technology import energy

        opens = min(N, book.t + len(energy.PROFILE["grid"]["stages"]))
        growth = residents(book.p, opens)["residents_m"] / (book.people / 1e6)
        self.demand_gwh = 12 * max(
            0,
            max(
                (r["load_gwh"] - r["task_surplus_gwh"]) * growth
                + r["task_gwh"]
                - (r["served_gwh"] + r["curtailed_gwh"] - grid["supply_gwh"] / 12)
                for r in book.physics
            ),
        )

    def invest(self, book, y, limit, expansion, fx, local):
        # Only part of the builders' already paid order can be assigned.
        # Do not respend either the imported or the domestic component.
        if book.strict or not book.case["spares_available"]:
            limit = expansion = 0
        ops = self.ops
        # Allocate equipment first. The pro rata task allocator is linear in
        # the order fraction, including installation and substitute hardware.
        left = min(self.build_hours, max(0, self.available - self.support))

        # At year end the just-settled volume is known. Size next year's
        # orders against it without changing operation or this year's work.
        scale = 1
        if book.policy.plan_equipment:
            volume = y["annual_real_gdp_bn"] / (self.opening_output_per_hour * self.hour_yield)
            scale = max(1, volume / self.gross)
            y["task_order_scale"] = scale

        def order(stock, cap):
            bills = {}
            limits = ops | dict(
                cash_m=ops["cash_m"] + cap, fx_m=ops["fx_m"] + fx, hours=ops["hours"] + left
            )
            result = tasks.step(
                stock,
                self.config,
                self.world,
                limits,
                self.demand,
                self.wage,
                payments=bills,
                order_scale=scale,
            )
            return result, bills["investment"]

        _, quote = order(self.tasks.copy(), limit)
        domestic = quote["cash_m"] - quote["fx_m"]
        cap = quote["cash_m"] * min(1, local / domestic) if domestic else quote["cash_m"]
        work, bill = order(self.tasks, cap)
        check_same(work["saved_h"], self.saved, "new machines changed past work")
        check_same(work["upkeep_m"], ops["cash_m"], "changed service bill")
        check_same(work["input_m"] - bill["fx_m"], ops["fx_m"], "changed service imports")
        grid = self.supply
        # Grid stages have the same import fraction for each MW.
        from engine.technology import energy

        unit = energy._quote("grid", self.world, self.power["autonomy"])[0]
        share = unit["fx_m"] / unit["cash_m"]
        grid_limit = max(
            0,
            min(expansion - bill["cash_m"], (local - bill["cash_m"] + bill["fx_m"]) / (1 - share)),
        )
        limits = dict(
            cash_m=grid["upkeep_m"] + grid_limit,
            fx_m=grid["input_m"] + max(0, fx - bill["fx_m"]),
            hours=grid["hours"] + max(0, left - bill["hours"]),
            gwh=fsum(self.gwh),
            mm3=max(grid["mm3"], fsum(self.water) - ops["mm3"]),
        )
        build = self.grid_order(self.grid, limits, True)
        for key in ("supply_gwh", "upkeep_m"):
            check_same(grid[key], build[key], "changed grid service")
        spent = build["capital_m"] + work["capital_m"]
        foreign = build["input_m"] - grid["input_m"] + bill["fx_m"]
        require(
            spent <= expansion + 1e-6 and foreign <= fx + 1e-6 and spent - foreign <= local + 1e-6,
            "investment overspent",
        )
        setup = bill["hours"] + build["hours"] - grid["hours"]
        water = ops["mm3"] + build["mm3"]
        for i, (r, (m, _)) in enumerate(zip(book.physics, book.months, strict=True)):
            build_energy = build["gwh"] * self.gwh[i] / fsum(self.gwh) if fsum(self.gwh) else 0
            dispatch(r, build_energy)
            extra = water * self.water[i] / fsum(self.water) if fsum(self.water) else 0
            r["withdrawn_mm3"] += extra
            r["consumed_mm3"] += extra
            r["spill_mm3"] -= extra
            r["water_need_mm3"] += extra
            m.update(
                task_grid_gwh=grid["supply_gwh"] / 12,
                task_build_gwh=build_energy,
                task_water_mm3=extra,
            )
            require(
                r["reserved_gwh"] <= r["served_gwh"] + 1e-6 and r["spill_mm3"] >= -1e-6,
                "technology resources",
            )
        for k, r in work["by_task"].items():
            self.records.append(dict(year=y["year"], task=k, **r))
        y.update(
            task_capital_bn=work["capital_m"] / 1000,
            grid_capital_bn=build["capital_m"] / 1000,
            task_grid_imports_bn=foreign / 1000,
            task_grid_upkeep_bn=self.cost / 1000,
            task_grid_service_fx_bn=self.imports / 1000,
            task_grid_gwh=grid["supply_gwh"],
            task_gwh=self.task_energy,
            task_build_gwh=build["gwh"],
            task_water_mm3=water,
            grid_online_mw=build["grid_mw"],
            grid_completed_mw=build["completed_mw"],
            grid_demand_gwh=self.demand_gwh,
            grid_requested_mw=build["requested_mw"],
            grid_pipeline_mw=build["pipeline_mw"],
            grid_started_mw=build["started_mw"],
            grid_retired_mw=build["retired_mw"],
            task_service_rate=self.service["rates"]["service"] * book.eligibility,
            task_private_rate=self.private,
            task_public_rate=self.public,
            task_work_h=self.gross,
            task_eligible_h=work["gross_h"],
            task_saved_h=self.saved,
            task_support_h=self.support,
            task_setup_h=setup,
            task_build_pool_h=self.build_hours,
            required_work_h=self.gross - self.saved + self.support,
        )
        return work["capital_m"] / 1000
