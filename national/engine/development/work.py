"""Paid task capacity on a distinct part of the existing private payroll."""

from math import isclose

from engine.technology import tasks
from inputs.transition import require


class Work:
    def __init__(self, policy, settings, worlds):
        self.policy = policy
        self.settings = settings
        self.worlds = worlds
        self.stock = tasks.opening()
        self.at_risk = []
        self.cfg = tasks.profile(settings["tasks"]) if settings["tasks"] else None
        self.cash = policy["seed"] if self.cfg else 0

    def dispatch(self, limits, stock):
        return tasks.step(stock, self.cfg, self.world, limits, self.demand, self.wage)

    def request(self, d, age):
        p = self.policy
        self.wage = d.p["wage_usd_y"] / p["hours"]
        self.world = self.worlds[age] | {"kwh": d.t["grid_usd_kwh"]}
        self.demand = dict.fromkeys(tasks.USES, 0)
        # A fixed tranche of opening residual earnings. Excludes entrants and public payroll.
        self.demand["background"] = d.private_income * p["earnings_share"] * 1e6 / self.wage
        self.power = self.water = 0
        if self.cfg:
            limits = dict(
                cash_m=self.cash,
                fx_m=self.cash,
                hours=self.demand["background"],
                gwh=1e10,
                mm3=1e10,
            )
            # step replaces the vintage lists, leaving the opening lists untouched.
            preview = self.dispatch(limits, self.stock.copy())
            self.power, self.water = preview["gwh"], preview["mm3"]
        return self.power, self.water

    def settle(self, d, age, plan, power, water):
        p = self.policy
        seed = self.cash if age == 0 else 0
        opening = self.cash - seed
        limits = dict(
            cash_m=self.cash,
            fx_m=min(plan["free_fx"], plan["free_allowance"], plan["free_port"] / p["mass_per_fx"]),
            hours=min(self.demand["background"], plan["free_technicians"] * p["hours"]),
            gwh=self.power * power,
            mm3=self.water * water,
        )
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
        cost = result["capital_m"] + result["upkeep_m"]
        support = result["hours"] * self.wage / 1e6
        lost = result["saved_h"] * self.wage / 1e6
        self.at_risk.append(lost)
        claim = tasks.replacement(self.at_risk, p["overlap"], self.settings["replacement"])
        # Only opening reserves can buy equipment. Refill from receipts before distribution.
        self.cash -= cost
        refill = min(lost, max(0, result["renewal_m"] - self.cash))
        disposable = lost - refill
        tax = disposable * d.p["public_tax"]
        protection = min(disposable - tax, claim)
        payout = disposable - tax - protection
        self.cash += refill
        require(
            self.cash >= -1e-7
            and isclose(
                opening + seed + lost, self.cash + cost + protection + tax + payout, abs_tol=1e-7
            ),
            "task cash balance",
        )
        return dict(
            seed=seed,
            task_open=opening,
            task_capital=result["capital_m"],
            task_upkeep=result["upkeep_m"],
            task_cost=cost,
            task_power=result["gwh"],
            task_water=result["mm3"],
            task_imports=result["input_m"],
            support=support,
            task_hours=result["hours"],
            saved_hours=result["saved_h"],
            task_rate=result["saved_h"] / self.demand["background"] if self.cfg else 0,
            lost_pay=lost,
            task_tax=tax,
            protection_due=claim,
            compensation=protection,
            task_return=payout,
            provision=refill,
            task_reserve=self.cash,
        )
