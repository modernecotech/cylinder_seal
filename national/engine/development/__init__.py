"""Optional commercial projects in the same dispatch and monthly national accounts."""

from math import fsum

from engine.geography.register import register
from inputs.transition import require

from .finance import Firm, settle
from .households import allocate
from .production import operate
from .resources import requirements


class Portfolio:
    def __init__(self, lines, policy, owner, automation, shock):
        require(0 <= automation <= 1 and 0 <= shock <= 1, "invalid market or automation")
        require(
            0 <= policy["loan"] <= 1
            and 0 <= policy["retain"] <= 1
            and min(policy["credit"], policy["equity"], policy["buffer"]) >= 0
            and min(policy["term"], policy["rollout"]) > 0,
            "invalid funding",
        )
        require(len({line["id"] for line in lines}) == len(lines), "duplicate activity")
        for line in lines:
            require(
                0 <= line["foreign"] <= 1
                and 0 <= line["imported"] <= 1
                and min(
                    line["normal_cost"], line["input_cost"], line["buyers"], line["places_per_unit"]
                )
                >= 0
                and line["plant"] > 0
                and line["price"] > line["normal_cost"] / 2,
                "invalid activity terms",
            )
        places = {r["id"]: r for r in register()}
        self.lines = [
            line | {"grid_hours_day": places[line["area"]]["grid_hours_day"]} for line in lines
        ]
        self.policy = policy
        self.firms = {line["id"]: Firm() for line in lines}
        self.owner = owner
        self.automation = automation
        self.shock = shock
        self.unused = policy["equity"]
        self.income = 1
        self.loss = 0
        self.history = []
        self.rows = []

    def validate(self, d):
        require(
            not d.p["packages"]["reference"] and "wallets" not in d.p,
            "separate-capital comparison requires the original accounts",
        )

    def order(self, d, line, stock, args, rows, trial):
        return operate(d, line, stock, *args)

    def request(self, d, age, base_jobs=None, pop=None):
        self.auto = self.automation * min(1, age / self.policy["rollout"])
        power = water = 0
        for key, firm in self.firms.items():
            energy, wash = requirements(d.industries[key], self.auto)
            power += firm.stock * energy
            water += firm.stock * wash
        return power, water

    def trade(self, d, state, case, plan, power, water, crop):
        age = case["year"] - d.p["start"]
        outstanding = sum(f.debt for f in self.firms.values())
        credit = min(state["bank_cash"], self.policy["credit"] - outstanding - self.loss)
        fx = min(plan["free_fx"], plan["free_allowance"])
        port = plan["free_port"]
        rows = []
        for line in self.lines:
            key = line["id"]
            firm = self.firms[key]
            recipe = d.industries[key]
            market = self.shock if 2030 <= case["year"] <= 2035 else 1
            args = (self.auto, power, water, crop, self.income, market, age)
            row = self.order(d, line, firm.stock, args, rows, False)
            # Buyers observe current trading conditions. New plant starts next year.
            rate = d.p["credit_rate"]
            trial = self.order(d, line, line["plant"], args, rows, True)
            row["expected_profit"] = (
                trial["sales"]
                - trial["operating"]
                - trial["wear"]
                - rate * line["plant"] * self.policy["loan"]
            )
            equipment = min(fx, port / recipe["mass_t_m"]) / recipe["import_share"]
            limits = {
                "credit": max(0, credit),
                "equity": self.unused,
                "equipment": max(0, equipment),
            }
            book = settle(firm, row, line, self.owner, self.policy, limits, rate, d.p["public_tax"])
            imported = book["investment"] * recipe["import_share"]
            self.unused -= book["paid_in"]
            credit -= book["loan"]
            fx -= imported
            port -= imported * recipe["mass_t_m"]
            self.loss += book["writeoff"]
            rows.append(
                dict(
                    year=case["year"],
                    id=key,
                    **row,
                    **book,
                    imports=imported + row["operating_imports"],
                )
            )
        self.rows = rows
        self.history.extend(rows)
        totals = {
            k: fsum(r[k] for r in rows)
            for k in (
                "power",
                "water",
                "tax",
                "wages",
                "dividend",
                "exports",
                "imports",
                "loan",
                "principal",
                "interest",
                "debt_open",
                "debt",
                "paid_in",
                "investment",
            )
        }
        require(
            self.unused >= -1e-7 and totals["debt"] + self.loss <= self.policy["credit"] + 1e-7,
            "project facility exceeded",
        )
        return totals

    def payouts(self):
        return [fsum(row["payouts"][i] for row in self.rows) for i in range(3)]

    def households(self, d, population, groups):
        allocate(groups, self.payouts())
        # Buyers respond to last year's actual distribution. Lower incomes have more weight.
        cohort = list(d.p["cohorts"].values())[:3]
        weight = sum(w * b for w, b, *_ in cohort)
        base = d.income * 1e6 / d.a["census"]["people"]
        self.income = sum(
            g["income_usd_person"] * weight / (base * b) * propensity
            for g, (_, b, *_), propensity in zip(
                groups[:3], cohort, (0.45, 0.45, 0.10), strict=True
            )
        )
        require(abs(sum(g["people"] for g in groups) - population) < 1e-5, "population gap")
