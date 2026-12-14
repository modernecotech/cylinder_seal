"""Paid task capacity on a private tranche or across public and private work."""

from math import fsum, isclose

from engine.geography.register import register
from engine.technology import tasks
from inputs.transition import require


class Work:
    def __init__(self, policy, settings, worlds):
        self.policy = policy
        self.settings = settings
        self.worlds = worlds
        self.national = settings.get("national", False)
        self.scope = scope = policy["scope"]
        if self.national:
            places = register()
            self.public = fsum(r["public_jobs_2021"] for r in places) / fsum(
                r["employed_2021"] for r in places
            )
            require(
                settings["tasks"]
                and all(
                    0 <= scope[k] <= 1
                    for k in ("coverage", "shorter_public", "retention", "cash_floor")
                )
                and min(scope["hour_fee"], scope["public_cap"]) >= 0
                and scope["reserve_cap"] >= policy["seed"],
                "invalid national scope",
            )
            for group, keys in (
                ("private_mix", {"operating", "build", "background"}),
                ("public_mix", {"training", "service"}),
            ):
                mix = scope[group]
                require(
                    set(mix) == keys and min(mix.values()) >= 0 and isclose(fsum(mix.values()), 1),
                    "invalid sector mix",
                )
        self.stock = tasks.opening()
        self.vintages = []
        self.at_risk = []
        self.cfg = tasks.profile(settings["tasks"]) if settings["tasks"] else None
        self.cash = policy["seed"] if self.cfg else 0

    def dispatch(self, limits, stock):
        return tasks.step(stock, self.cfg, self.world, limits, self.demand, self.wage)

    def request(self, d, age, base_jobs, pop):
        p = self.policy
        self.wage = d.p["wage_usd_y"] / p["hours"]
        self.world = self.worlds[age] | {"kwh": d.t["grid_usd_kwh"]}
        self.demand = dict.fromkeys(tasks.USES, 0)
        # A fixed tranche of opening residual earnings. Excludes entrants and public payroll.
        self.demand["background"] = d.private_income * p["earnings_share"] * 1e6 / self.wage
        self.national_hours = base_jobs * p["hours"]
        self.private_pay = d.private_income + d.income * (pop - 1)
        if self.national:
            scope = self.scope
            eligible = self.national_hours * scope["coverage"]
            for key, share in (("public_mix", self.public), ("private_mix", 1 - self.public)):
                for use, weight in scope[key].items():
                    self.demand[use] = eligible * share * weight
        elif not self.cfg:
            self.demand["background"] = 0
        self.eligible = fsum(self.demand.values())
        self.available = self.cash * (1 - self.scope["cash_floor"]) if self.national else self.cash
        self.power = self.water = 0
        if self.cfg:
            limits = {
                "cash_m": self.available,
                "fx_m": self.cash,
                "hours": self.eligible,
                "gwh": 1e10,
                "mm3": 1e10,
            }
            # step replaces the vintage lists, leaving the opening lists untouched.
            preview = self.dispatch(limits, self.stock.copy())
            self.power, self.water = preview["gwh"], preview["mm3"]
        return self.power, self.water

    def settle(self, d, age, plan, power, water):
        p = self.policy
        seed = self.cash if age == 0 else 0
        opening = self.cash - seed
        limits = {
            "cash_m": self.available,
            "fx_m": min(
                plan["free_fx"], plan["free_allowance"], plan["free_port"] / p["mass_per_fx"]
            ),
            "hours": min(self.eligible, plan["free_technicians"] * p["hours"]),
            "gwh": self.power * power,
            "mm3": self.water * water,
        }
        if self.cfg:
            result = self.dispatch(limits, self.stock)
        else:
            result = dict.fromkeys(
                (
                    "capital_m",
                    "upkeep_m",
                    "input_m",
                    "gwh",
                    "mm3",
                    "hours",
                    "saved_h",
                    "renewal_m",
                    "deferred_m",
                ),
                0,
            )
        # These are workloads within existing jobs, not counts of whole occupations.
        mix = {"professional": [], "physical": [], "care": []}
        for key, item in result.get("by_task", {}).items():
            kind = "physical" if tasks.TASKS[key]["drive_kwh"] else "professional"
            mix["care" if key == "care" else kind].append(item["saved_h"])
        saved = {f"{kind}_saved_h": fsum(hours) for kind, hours in mix.items()}
        require(isclose(fsum(saved.values()), result["saved_h"], abs_tol=1e-6), "task hour split")
        # Purchases commission next year. Use the same life as the physical task stock.
        for key, item in result.get("by_task", {}).items():
            life = self.cfg[key]["life"]
            self.vintages.append((age + life, item["capital_m"] / life))
        self.vintages = [(end, wear) for end, wear in self.vintages if end > age]
        equipment = fsum((end - age) * wear for end, wear in self.vintages)
        cost = result["capital_m"] + result["upkeep_m"]
        support = result["hours"] * self.wage / 1e6
        lost = result["saved_h"] * self.wage / 1e6
        private_h = self.eligible
        public_h = public_saved = public_free = fee = shorter_pay = 0
        private_saved = result["saved_h"]
        if self.national:
            s = self.scope
            public_h = fsum(self.demand[k] for k in s["public_mix"])
            private_h -= public_h
            public_saved = fsum(self.demand[k] * result["rates"][k] for k in s["public_mix"])
            private_saved = fsum(self.demand[k] * result["rates"][k] for k in s["private_mix"])
            require(
                isclose(private_saved + public_saved, result["saved_h"], abs_tol=1e-5),
                "institutional task totals",
            )
            public_free = s["shorter_public"] * public_saved
            # Keep people on payroll with shorter weeks. Only covered private cash
            # can be lost. Public duties released for other work earn no extra money.
            exposure = self.private_pay * p["earnings_share"] * s["coverage"]
            shorter_pay = lost = exposure * private_saved / private_h if private_h else 0
            fee = min(
                s["public_cap"],
                s["hour_fee"] * public_saved / 1e6,
                max(0, s["reserve_cap"] - self.cash + cost),
            )
        self.at_risk.append(lost)
        claim = tasks.replacement(self.at_risk, p["overlap"], self.settings["replacement"])
        # Only opening reserves can buy equipment. Refill from receipts before distribution.
        self.cash -= cost
        self.cash += fee
        refill = min(lost, max(0, result["renewal_m"] - self.cash))
        if self.national:
            # Keep a share of remaining savings for expansion, bounded by the next
            # year's purchasing capacity. Public fees are restricted to equipment.
            refill = min(lost, max(0, cost - fee))
            gap = max(0, self.scope["reserve_cap"] - self.cash - refill)
            refill += min(gap, self.scope["retention"] * (lost - refill))
        disposable = lost - refill
        tax = disposable * d.p["public_tax"]
        protection = min(disposable - tax, claim)
        payout = disposable - tax - protection
        self.cash += refill
        require(
            self.cash >= -1e-7
            and isclose(
                opening + seed + lost + fee,
                self.cash + cost + protection + tax + payout,
                abs_tol=1e-7,
            ),
            "task cash balance",
        )
        return dict(
            **saved,
            seed=seed,
            task_open=opening,
            task_capital=result["capital_m"],
            task_book=equipment,
            task_upkeep=result["upkeep_m"],
            task_cost=cost,
            task_power=result["gwh"],
            task_water=result["mm3"],
            task_imports=result["input_m"],
            support=support,
            task_hours=result["hours"],
            saved_hours=result["saved_h"],
            task_rate=result["saved_h"] / self.eligible if self.eligible else 0,
            base_hours=self.national_hours,
            eligible_hours=self.eligible,
            public_hours=public_h,
            private_hours=private_h,
            private_saved_h=private_saved,
            public_saved_h=public_saved,
            public_free_h=public_free,
            reassigned_h=public_saved - public_free,
            national_rate=result["saved_h"] / self.national_hours,
            public_fee=fee,
            shorter_pay=shorter_pay,
            shorter_h=private_saved + public_free if self.national else 0,
            lost_pay=lost,
            task_tax=tax,
            protection_due=claim,
            compensation=protection,
            task_return=payout,
            provision=refill,
            task_reserve=self.cash,
        )
