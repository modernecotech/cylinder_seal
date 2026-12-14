"""Regional enterprises, competing supply, shared investment and household outcomes."""

from math import fsum, isclose

from engine.contracts import living
from engine.living_costs import basket_price
from engine.contracts.places import culture
from inputs.habitat import restore
from inputs.transition import require

from . import Portfolio
from .acquisition import Acquisition
from .households import income_sources
from .production import operate
from .work import Work


class Network(Portfolio):
    def __init__(self, lines, policy, owner, settings, shock, worlds):
        super().__init__(lines, policy, owner, settings["automation"], shock)
        self.trust = Acquisition(settings, policy)
        self.work = Work(policy, settings, worlds)
        self.habitat = {"healthy_ha": policy["healthy"], "pending_ha": 0}
        self.local = settings.get("local", False)
        self.places = 0
        self.heritage = None
        self.trials = {}
        self.fixed_prices = settings.get("historical_prices", False)

    def validate(self, d):
        self.trust.participants(d)
        require(d.p.get("wallets") == ("national", 0, False), "national savings bands required")
        require(
            not set(self.firms).intersection(d.p["packages"]["reference"]),
            "same activity in two investment budgets",
        )
        require(
            0 < self.policy["earnings_share"] <= 1 and self.policy["seed"] >= 0,
            "invalid task financing",
        )
        if self.local:
            terms = self.policy["software"]
            require(
                self.work.national
                and "digital" in self.firms
                and 0 <= terms["import_share"] <= 1
                and 0 <= terms["input_saving"] <= 1
                and terms["places"] > 0
                and terms["usd_per_place"] >= 0,
                "invalid local supply terms",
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

    def request(self, d, age, base_jobs, pop):
        gwh, water = super().request(d, age)
        task_gwh, task_water = self.work.request(d, age, base_jobs, pop)
        return gwh + task_gwh, water + task_water

    def order(self, d, line, stock, args, rows, trial):
        # Freight has no independent pool of customers. Quote the same price as fallback.
        if line["id"] == "freight":
            customers = self.trials if trial else {r["id"]: r for r in rows}
            units = fsum(c["haul"] * customers[c["id"]]["units"] for c in self.lines if c["haul"])
            line = line | {"contracts": units}
        if line["id"] == "digital" and self.local:
            line = line | {
                "software_m": self.book["software_order"],
                "input_cost": line["input_cost"] * (1 - self.book["input_saving"]),
            }
        result = operate(d, line, stock, *args)
        fill = result["units"] / result["orders"] if result["orders"] else 0
        result["local_software"] = line["software_m"] * fill if "software_m" in line else 0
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
            r["internal"] = r["sales"] if service else r["local_software"]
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
            isclose(
                self.total("internal"),
                self.total("local_haul") + self.total("local_software"),
                abs_tol=1e-7,
            ),
            "internal supplier mismatch",
        )

    def total(self, key):
        return fsum(r[key] for r in self.rows)

    def trade(self, d, state, case, plan, power, water, crop):
        age = case["year"] - d.p["start"]
        self.data = d
        self.inflow = case["inflow"]
        work = self.work.settle(d, age, plan, power, water)
        self.book = work
        # The task supplier gets the first call after existing public orders.
        fx = work["task_imports"]
        # Reserve the entire import fallback until the Iraqi supplier has delivered.
        terms = self.policy["software"]
        work.update(
            college_places=plan["college_places"],
            prior_places=self.places,
            gross_task_imports=fx,
            software_order=0,
            input_saving=0,
        )
        if self.local:
            work["software_order"] = min(
                fx * terms["import_share"], self.places * terms["usd_per_place"] / 1e6
            )
            work["input_saving"] = terms["input_saving"] * min(1, self.places / terms["places"])
        self.places = plan["college_places"]
        available = plan | {
            "free_fx": plan["free_fx"] - fx,
            "free_allowance": plan["free_allowance"] - fx,
            "free_port": plan["free_port"] - fx * self.policy["mass_per_fx"],
        }
        if age:
            self.unused = 0  # one subscription round, then retained earnings only
        if self.trust.route:
            self.owner = self.trust.weights(self.trust.share)
        totals = super().trade(d, state, case, available, power, water, crop)
        self.markets(d)
        work["local_software"] = self.total("local_software")
        if self.local:
            work["task_imports"] -= work["local_software"]
        require(0 <= work["local_software"] <= work["software_order"] <= fx, "unfunded software")
        transfer = self.trust.settle(self.rows, work, totals, age, case, state)
        self.task_owner = (
            self.trust.weights(transfer["licence_share"]) if self.trust.route else self.owner
        )
        work.update(transfer)
        totals.update(
            work,
            members=self.trust.members,
            integrated=True,
            subscription=totals["paid_in"] + work["seed"],
        )
        totals["power"] += work["task_power"]
        totals["water"] += work["task_water"]
        totals["wages"] += work["support"]
        totals["displaced"] = (
            (work["lost_pay"] - work["shorter_pay"] + self.total("rival_wages"))
            * 1e6
            / d.p["wage_usd_y"]
        )
        totals["tax"] += work["task_tax"] - self.total("rival_tax")
        totals["investment"] += work["task_capital"]
        totals["imports"] = self.total("imports") + work["task_imports"] - self.total("replaced")
        totals["dividend"] += work["task_return"]
        return totals

    def payouts(self):
        cash = [
            amount + weight * self.book["task_return"]
            for amount, weight in zip(super().payouts(), self.task_owner, strict=True)
        ]
        cash[-1] -= self.book["levy"]
        return cash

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
        paid = y["employment"] * p["hours"] - work["shorter_h"]
        released = work["saved_hours"] - work["reassigned_h"]
        require(paid >= 0 and released <= living.PAID * weeks, "time exceeds paid work")
        living_conditions = living.households(
            {
                "incomes": [r["income_usd_person"] * scale for r in groups[:3]],
                "dependents": scale - 1,
            },
            income_m=income,
            baseline_m=income,
            worker_cash_m=0,
            owner_cash_m=0,
            ownership=0,
            adult_m=adults / 1e6,
            service=y["access"],
            travel_h=p["travel"],
            price=basket_price(p["basket"], 0 if self.fixed_prices else y["bill_relief"] * 1e6 / adults),
            basket=p["basket"],
            labour_h=paid - living.PAID * weeks,
            care_h=additional * p["care_hours"],
            automation=released / (living.PAID * weeks),
        )
        return dict(
            **work,
            **self.habitat,
            **self.heritage,
            **income_sources(
                self.data, y, groups, work, self.total("wages"), self.total("rival_wages")
            ),
            affordable=living_conditions["affordable_pct"] / 100,
            paid_hours=living_conditions["paid_h"],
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
            chosen=living.CHOICE * max(0, released - work["task_hours"]) / weeks,
            employee_low_usd=work["employee_buy"]
            * self.trust.members[0]
            * 1e6
            / groups[0]["people"],
            task_return_low=work["task_return"] * self.task_owner[0],
        )
