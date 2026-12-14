"""Optional distribution experiment. Reconcile cells to the single national household ledger."""

import csv
import json
from collections import Counter
from copy import copy
from math import fsum

from engine import NATIONAL
from inputs.transition import require

ROOT = NATIONAL / "household"
DESIGN = json.loads((ROOT / "design.json").read_bytes())
GROUPS = ("Lower income", "Other households", "Higher income")
RULES = DESIGN["rules"]


def coverage(d, basis, share):
    """Receipt and expenditure boundaries in IQD/person/month and flows in USD millions/year."""
    require(basis in ("original", "spending", "both", "gross") and 0 <= share <= 1, "invalid coverage")
    h = d.a["household"]
    rent = DESIGN["imputed_rent_iqd_person_month"]
    if basis == "original":
        income, target = h["monthly_income_iqd_person"], h["monthly_spending_iqd_person"]
    else:
        income = DESIGN["market_income_iqd_person_month"] - (rent if basis == "both" else 0)
        target = DESIGN["market_spending_iqd_person_month"] - (rent if basis != "gross" else 0)
    scale = d.a["census"]["people"] * 12 / d.fx / 1e6
    room = income * scale - d.g["salary"] - d.g["pensions"]
    return {
        "basis": basis,
        "share": share,
        "income_iqd": income,
        "target_iqd": target,
        "difference_iqd": target - income,
        "max_share": min(1, room / d.g["transfers"]),
        "outside_m": (1 - share) * d.g["transfers"],
        "residual_private_m": room - share * d.g["transfers"],
    }


def configure(base, rule, *, shift=None, share=None):
    require(rule in RULES, "unknown household rule")
    basis, cash, scope, fraction, protected = RULES[rule]
    if share is not None:
        require(basis == "both" and type(share) in (float, int), "share requires matched coverage")
        cash = share
    if shift is not None:
        require(
            rule in ("redirect", "guarded") and type(shift) in (float, int),
            "shift requires a transfer rule",
        )
        fraction = shift
    require(0 <= fraction <= base.p["cohorts"][GROUPS[-1]][0], "shift exceeds higher group entitlement")
    if basis == "original":
        return base
    d = copy(base)
    info = coverage(base, basis, cash)
    require(info["residual_private_m"] >= 0, "assigned public cash exceeds reported receipts")
    h = d.a["household"] | {
        "monthly_income_iqd_person": info["income_iqd"],
        "monthly_spending_iqd_person": info["target_iqd"],
    }
    d.a = d.a | {"household": h}
    d.income = info["income_iqd"] * 12 / d.fx * d.a["census"]["people"] / 1e6
    d.spending = info["target_iqd"] * 12 / d.fx * d.a["census"]["people"] / 1e6
    d.private_income = info["residual_private_m"]
    d.p = d.p | {"transfer_cash_share": cash}
    if scope != "pooled":
        d.p["wallets"] = (scope, fraction, protected)
    return d


def geography(d, scope):
    if scope == "national":
        return [("Iraq", 1, 1, 1)]
    require(scope == "area", "unknown geography")
    weights = {r["area"]: r["residents"] / d.a["census"]["people"] for r in d.areas}
    with (ROOT / "ihses.csv").open() as f:
        raw = list(csv.DictReader(f))
    require(
        len(raw) == len(weights) == 18 and set(weights) == {r["area"] for r in raw}, "survey crosswalk"
    )
    estimates = [
        (r["area"], weights[r["area"]], int(r["income_iqd_month"]), int(r["spending_iqd_month"]))
        for r in raw
    ]
    inc = fsum(p * i for _, p, i, _ in estimates)
    cost = fsum(p * t for _, p, _, t in estimates)
    require(all(min(p, i, t) > 0 for _, p, i, t in estimates), "missing regional data")
    return [(a, p, i / inc, t / cost) for a, p, i, t in estimates]


class Wallets:
    def __init__(self, d, output):
        scope, self.shift, self.guarded = d.p["wallets"]
        self.areas = geography(d, scope)
        self.output = output
        self.balances = {}
        self.public = d.g["transfers"] * d.p["transfer_cash_share"] / 12

    def prepare(self, d, year, groups, pop):
        """Separate a national change from each cohort's baseline income and target."""
        self.year = year
        self.rows = {r["group"]: r for r in groups if r["people"] > 0}
        require(tuple(self.rows) == GROUPS, "cohort order")
        self.profile = []
        self.sums = Counter()
        for area, p, inc, cost in self.areas:
            for group, r in self.rows.items():
                n = r["people"] * p
                change = r["change_usd_person"]
                relief = r["bill_relief_usd_person"]
                base = (r["income_usd_person"] - change) * inc
                income = (base + change) * n / 12e6
                target = ((r["spending_usd_person"] + relief) * cost - relief) * n / 12e6
                require(min(income, target) > 0, "negative household allocation")
                key = (area, group)
                if year == 2027:
                    self.balances[key] = d.p["household_savings_m"] * base * n / (d.income * pop * 1e6)
                self.profile.append((key, n, income, target, p))

    def subscribe(self, amount, resident_seed=0):
        """The negotiated licence replaces part of the founders' opening subscription."""
        require(self.year == 2027 and 0 <= resident_seed <= amount, "invalid subscription")
        people = fsum(r["people"] for r in self.rows.values())
        for group, row in self.rows.items():
            key = ("Iraq", group)
            cost = resident_seed * row["people"] / people
            if group == GROUPS[-1]:
                cost += amount - resident_seed
            require(key in self.balances and cost <= self.balances[key],
                    "subscription exceeds opening household reserves")
            self.balances[key] -= cost

    def settle(self, month, receipts, survey, trade=None):
        """Buy shares from wages after income is earned. Sellers receive capital, not pay."""
        seller = (trade or {}).get("purchase", 0) / 12
        employee = (trade or {}).get("employee_buy", 0) / 12
        if seller:
            require(len(self.profile) == 3 and (0 <= employee <= seller), "invalid equity transfer")
        gap = draw = deposit = unmet = redirect = 0.0
        for j in range(0, len(self.profile), 3):
            low, _, high = self.profile[j : j + 3]
            move = self.public * self.shift * low[4]
            if self.guarded:
                move = min(
                    move, max(0, high[2] - high[3]), max(0, low[3] - low[2] - self.balances[low[0]])
                )
            redirect += move
            for (key, n, ordinary, target, _), delta in zip(
                self.profile[j : j + 3], (move, 0, -move), strict=True
            ):
                opening = self.balances[key]
                income = ordinary + delta
                require(income >= 0, "insufficient income for redirection")
                contribution = employee * trade["members"][GROUPS.index(key[1])] if employee else 0
                proceeds = seller if key[1] == GROUPS[-1] else 0
                spendable = income - contribution
                require(spendable >= 0, "employee purchase exceeds receipts")
                need = max(0, target - spendable)
                used = min(need, opening)
                saved = max(0, spendable - target)
                short = need - used
                closing = opening - used + saved + proceeds
                self.balances[key] = closing
                area, group = key
                self.sums[group, "gap"] += short
                self.sums[group, "redirect"] += delta
                self.output.append(
                    {
                        "year": self.year,
                        "month": month,
                        "area": area,
                        "group": group,
                        "people": n,
                        "opening_m": opening,
                        **({"equity_buy_m": contribution, "sale_proceeds_m": proceeds}
                           if seller else {}),
                        "receipts_m": ordinary,
                        "redirect_m": delta,
                        "income_m": income,
                        "target_m": target,
                        "draw_m": used,
                        "deposit_m": saved,
                        "spent_m": target - short,
                        "gap_m": short,
                        "closing_m": closing,
                    }
                )
                gap += short
                draw += used
                deposit += saved
                unmet += need
        closing = fsum(self.balances.values())
        require(abs(survey - gap + deposit - draw - receipts) < 1e-6, "household ledger mismatch")
        require(abs(fsum(r[3] for r in self.profile) - survey) < 1e-6, "survey mismatch")
        return unmet, draw, gap, deposit, closing, redirect

    def finish(self):
        for group, r in self.rows.items():
            delta = self.sums[group, "redirect"] * 1e6 / r["people"]
            r["redirect_usd_person"] = delta
            for k in ("income_usd_person", "change_usd_person", "after_bills_usd_person"):
                r[k] += delta
            r["unmet_usd_person"] = self.sums[group, "gap"] * 1e6 / r["people"]
            r["actual_usd_person"] = r["spending_usd_person"] - r["unmet_usd_person"]
