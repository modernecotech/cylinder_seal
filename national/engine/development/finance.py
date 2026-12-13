"""Limited-recourse loans, diminishing plant stock and distributions. USD millions."""

from dataclasses import dataclass
from math import isclose

from inputs.transition import require

from .ownership import claims


@dataclass
class Firm:
    stock: float = 0
    cash: float = 0
    debt: float = 0
    instalment: float = 0
    closed: bool = False

    @property
    def equity(self):
        return self.stock + self.cash - self.debt


def settle(firm, row, line, weights, policy, limits, rate, tax):
    stock, opening, debt, equity = firm.stock, firm.cash, firm.debt, firm.equity
    entry = loan = paid_in = reinvest = principal = dividend = writeoff = impairment = 0
    reason = "closed" if firm.closed else "waiting"
    interest = debt * rate
    profit = row["sales"] - row["operating"] - interest - row["wear"]
    levy = max(0, profit) * tax
    cash = opening + row["sales"] - row["operating"] - interest - levy
    firm.stock -= row["wear"]
    if stock:
        reason = "trading"
        # Opening working cash covers upkeep and interest even in a year with no orders.
        require(cash >= -1e-8, "unfunded operating costs")
        principal = min(debt, firm.instalment, max(0, cash))
        firm.debt -= principal
        cash -= principal
        reserve = policy["buffer"] * stock
        short = principal + 1e-8 < min(debt, firm.instalment)
        if short or (cash + 1e-8 < reserve and profit < 0):
            # Zero plant resale in distress. Apply remaining cash to debt before closure.
            extra = min(cash, firm.debt)
            principal += extra
            cash -= extra
            writeoff = firm.debt - extra
            impairment = firm.stock
            firm.debt = firm.stock = 0
            firm.closed = True
            reason = "closed"
        elif profit > 0:
            room = max(0, cash - reserve)
            wanted = row["wear"]
            if row["orders"] > row["units"] * 1.05:
                wanted += policy["retain"] * (profit - levy)
            reinvest = min(room / (1 + policy["buffer"]), wanted, limits["equipment"])
            firm.stock += reinvest
            cash -= reinvest
            if reinvest + 1e-8 >= row["wear"]:
                dividend = min(
                    (1 - policy["retain"]) * (profit - levy),
                    max(0, cash - policy["buffer"] * firm.stock),
                )
                cash -= dividend
            if reinvest > row["wear"]:
                reason = "expanding"
    elif not firm.closed:
        entry = line["plant"]
        loan = entry * policy["loan"]
        paid_in = entry * (1 + policy["buffer"]) - loan
        checks = {
            "margin": row["expected_profit"] > 0,
            "credit": loan <= limits["credit"],
            "equity": paid_in <= limits["equity"],
            "equipment": entry <= limits["equipment"],
        }
        reason = next((key for key, ok in checks.items() if not ok), "opening")
        if reason == "opening":
            firm.stock = entry
            firm.debt = loan
            firm.instalment = loan / policy["term"]
            cash = paid_in + loan - entry
        else:
            entry = paid_in = loan = 0
    firm.cash = cash
    investment = entry + reinvest
    net = profit - levy - impairment + writeoff
    require(
        isclose(firm.equity, equity + paid_in + net - dividend, abs_tol=1e-7),
        "equity does not roll forward",
    )
    require(min(firm.equity, firm.debt, cash) >= -1e-7, "negative closing balance")
    return dict(
        status=reason,
        stock=stock,
        closing=firm.stock,
        cash=cash,
        equity=firm.equity,
        opening_cash=opening,
        debt_open=debt,
        debt=firm.debt,
        loan=loan,
        principal=principal,
        interest=interest,
        paid_in=paid_in,
        investment=investment,
        reinvest=reinvest,
        profit=profit,
        tax=levy,
        impairment=impairment,
        writeoff=writeoff,
        dividend=dividend,
        **claims(weights, firm.equity, dividend, max(0, -net)),
    )
