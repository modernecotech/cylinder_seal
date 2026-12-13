"""Regional enterprises, competing supply, shared investment and household outcomes."""

from math import fsum, isclose

from engine.contracts import living
from engine.contracts.places import culture
from inputs.habitat import restore
from inputs.transition import require

from . import Portfolio
from .production import operate
from .work import Work


class Network(Portfolio):
    def __init__(self, lines, policy, owner, settings, shock, worlds):
        super().__init__(lines, policy, owner, settings["automation"], shock)
        self.work = Work(policy, settings, worlds)
        self.habitat = dict(healthy_ha=policy["healthy"], pending_ha=0)
        self.heritage = None
        self.trials = {}

    def validate(self, d):
        require(d.p.get("wallets") == ("national", 0, False), "national savings bands required")
        require(
            not set(self.firms).intersection(d.p["packages"]["reference"]),
            "same activity in two investment budgets",
        )
        require(
            0 < self.policy["earnings_share"] <= 1 and self.policy["seed"] >= 0,
            "invalid task financing",
        )
        keys = list(self.firms)
        for line in self.lines:
            require(
                0 <= line["import_market"] <= 1
                and min(line["haul"], line["elasticity"], line["stewardship"]) >= 0,
                "invalid market assumptions",
            )
            if line["haul"]:
                require(
                    "freight" in keys and keys.index(line["id"]) < keys.index("freight"),
                    "freight needs preceding customer orders",
                )

    def request(self, d, age):
        gwh, water = super().request(d, age)
        task_gwh, task_water = self.work.request(d, age)
        return gwh + task_gwh, water + task_water

    def order(self, d, line, stock, args, rows, trial):
        # Freight has no independent pool of customers. Quote the same price as fallback.
        if line["id"] == "freight":
            customers = self.trials if trial else {r["id"]: r for r in rows}
            units = fsum(c["haul"] * customers[c["id"]]["units"] for c in self.lines if c["haul"])
            line = line | {"contracts": units}
        result = operate(d, line, stock, *args)
        if trial:
            self.trials[line["id"]] = result
        return result

    def markets(self, d):
        by_id = {r["id"]: r for r in self.rows}
        haul = by_id.get("freight")
        coverage = haul["units"] / haul["orders"] if haul and haul["orders"] else 0
        for line, r in zip(self.lines, self.rows, strict=True):
            service = line["id"] == "freight"
            freight = r["units"] * line["haul"] * haul["price"] / 1e6 if haul else 0
            require(freight <= r["supplies"] + 1e-7, "freight exceeds supplies")
            # The remaining supply bill retains its imported share.
            r["local_haul"] = freight * coverage
            r["foreign_haul"] = freight - r["local_haul"]
            change = r["foreign_haul"] - freight * line["imported"]
            r["operating_imports"] += change
            r["imports"] += change
            r["internal"] = r["sales"] if service else 0
            # Compare at the same year's market size and shock, before price/income response.
            response = self.income**0.7 * (line["price"] / r["price"]) ** line["elasticity"]
            contest = r["domestic"] - r["internal"]
            prior = min(contest, contest / response)
            r["new_demand"] = contest - prior
            r["replaced"] = prior * line["import_market"]
            r["displaced_sales"] = prior - r["replaced"]
            r["rival_wages"] = r["displaced_sales"] * self.policy["rival_payroll"]
            r["rival_profit"] = r["displaced_sales"] * self.policy["rival_margin"]
            r["rival_tax"] = r["rival_profit"] * d.p["public_tax"]
            require(
                isclose(
                    r["sales"],
                    fsum(
                        r[k]
                        for k in (
                            "new_demand",
                            "replaced",
                            "displaced_sales",
                            "exports",
                            "internal",
                        )
                    ),
                    abs_tol=1e-7,
                ),
                "market split",
            )
        require(
            isclose(self.total("internal"), self.total("local_haul"), abs_tol=1e-7),
            "internal freight mismatch",
        )

    def total(self, key):
        return fsum(r[key] for r in self.rows)

    def trade(self, d, state, case, plan, power, water, crop):
        age = case["year"] - d.p["start"]
        self.inflow = case["inflow"]
        work = self.work.settle(d, age, plan, power, water)
        self.book = work
        # The task supplier gets the first call after existing public orders.
        fx = work["task_imports"]
        available = plan | dict(
            free_fx=plan["free_fx"] - fx,
            free_allowance=plan["free_allowance"] - fx,
            free_port=plan["free_port"] - fx * self.policy["mass_per_fx"],
        )
        if age:
            self.unused = 0  # one subscription round, then retained earnings only
        totals = super().trade(d, state, case, available, power, water, crop)
        self.markets(d)
        totals.update(work, integrated=True, subscription=totals["paid_in"] + work["seed"])
        totals["power"] += work["task_power"]
        totals["water"] += work["task_water"]
        totals["wages"] += work["support"]
        totals["displaced"] = (
            (work["lost_pay"] + self.total("rival_wages")) * 1e6 / d.p["wage_usd_y"]
        )
        totals["tax"] += work["task_tax"] - self.total("rival_tax")
        totals["investment"] += work["task_capital"]
        totals["imports"] = self.total("imports") + fx - self.total("replaced")
        totals["dividend"] += work["task_return"]
        return totals

    def payouts(self):
        return [
            cash + weight * self.book["task_return"]
            for cash, weight in zip(super().payouts(), self.owner, strict=True)
        ]

    def regions(self, d, areas):
        for area in areas:
            share = area["residents_2024"] / d.a["census"]["people"]
            area["enterprise_m"] = 0
            pay = self.book["support"] * share
            area["incremental_tax_m"] += (self.book["task_tax"] - self.total("rival_tax")) * share
            area["load_change_gwh"] += self.book["task_power"] * share
            area["water_change_mm3"] += self.book["task_water"] * share
            for line, row in zip(self.lines, self.rows, strict=True):
                if line["area"] == area["area"]:
                    area["enterprise_m"] += row["investment"]
                    pay += row["wages"]
                    area["incremental_tax_m"] += row["tax"]
                    area["load_change_gwh"] += row["power"]
                    area["water_change_mm3"] += row["water"]
            area["net_jobs"] += pay * 1e6 / d.p["wage_usd_y"]
            area["household_change_m"] += pay + fsum(self.payouts()) * share

    def outcomes(self, y, groups, state):
        p = self.policy
        by_id = {r["id"]: r for r in self.rows}
        maintenance = by_id.get("tourism", {}).get("stewardship", 0)
        treatment = by_id.get("aggregate", {}).get("stewardship", 0)
        self.heritage = culture(p["culture"], self.heritage, maintenance)
        self.habitat = restore(
            p["habitat_area"],
            self.habitat["healthy_ha"],
            self.habitat["pending_ha"],
            treatment * 1e6 / p["cost_ha"],
            p["annual_loss"],
            p["survival"] * min(1, self.inflow),
        )
        adults = y["working_age"] + y["older"]
        scale = y["population"] / adults
        income = y["income"] * y["population"] / 1e6
        # Only additional care places free time. Replacing existing care leaves coverage intact.
        care = by_id.get("care")
        additional = care["new_demand"] * 1e6 / care["price"] if care else 0
        work = self.book
        weeks = 52 * adults
        paid = y["employment"] * p["hours"]
        living_conditions = living.households(
            dict(
                incomes=[r["income_usd_person"] * scale for r in groups[:3]], dependents=scale - 1
            ),
            income_m=income,
            baseline_m=income,
            worker_cash_m=0,
            owner_cash_m=0,
            ownership=0,
            adult_m=adults / 1e6,
            service=y["access"],
            travel_h=p["travel"],
            price=1,
            basket=p["basket"],
            labour_h=paid - living.PAID * weeks,
            care_h=additional * p["care_hours"],
            automation=work["saved_hours"] / (living.PAID * weeks),
        )
        return dict(
            **work,
            **self.habitat,
            **self.heritage,
            maintenance=maintenance,
            treatment=treatment,
            additional_care=additional,
            subscription=work["seed"] + self.total("paid_in"),
            savings=state["hh_savings"],
            security=living_conditions["essential_pct"] / 100,
            free=living_conditions["free_h"],
            unpaid_care=living_conditions["forced_h"],
            care_gap=living_conditions["care_gap_h"],
            secure_time=living_conditions["secure_h"],
            idle=living_conditions["idle_h"],
            chosen=living.CHOICE * max(0, work["saved_hours"] - work["task_hours"]) / weeks,
            task_return_low=work["task_return"] * self.owner[0],
        )
