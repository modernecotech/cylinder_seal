"""Additional public grid capital, in constant model USD millions.

A grant or external loan is drawn only for a delivered purchase. The treasury
services each loan from the following year. Each line is a lifetime commitment.
"""

from copy import copy
from math import fsum, isclose, isfinite

from inputs.transition import require


def _amount(value):
    return type(value) in (float, int) and isfinite(value) and value >= 0


class Infrastructure:
    def __init__(self, rule):
        self.request = rule["infra_m"]
        self.share = rule["infra_grant_share"]
        self.grant = rule["infra_grant_line_m"]
        self.loan = rule["infra_loan_line_m"]
        self.rate = rule["infra_rate"]
        self.years = rule["infra_years"]
        inflation, depreciation = rule["inflation"], rule["depreciation"]
        require(
            all(
                _amount(x)
                for x in (
                    self.request,
                    self.share,
                    self.grant,
                    self.loan,
                    self.rate,
                )
            )
            and all(
                type(x) in (int, float) and isfinite(x) and x > -1
                for x in (inflation, depreciation)
            )
            and self.share <= 1,
            "invalid infrastructure financing",
        )
        require(
            type(self.years) is int and self.years > 0,
            "invalid infrastructure maturity",
        )
        self.factor = (1 + depreciation) / (1 + inflation)
        self.last = None
        # Each pair stores opening real principal and remaining annual instalments.
        self.vintages = []

    def quote(self, year):
        """Maximum eligible purchase at the specified grant/loan split before rationing."""
        require(
            type(year) is int and (self.last is None or year == self.last + 1),
            "infrastructure finance requires consecutive years",
        )
        amount = self.request
        if self.share > 0:
            amount = min(amount, self.grant / self.share)
        if self.share < 1:
            amount = min(amount, self.loan / (1 - self.share))
        return amount

    def settle(self, year, spent_m):
        """Draw against awarded capital and service prior vintages, including idle years."""
        limit = self.quote(year)
        require(
            _amount(spent_m)
            and (spent_m <= limit or isclose(spent_m, limit, rel_tol=1e-12)),
            "unfunded infrastructure purchase",
        )
        grant = spent_m * self.share
        new = spent_m - grant
        opening = fsum(balance for balance, _ in self.vintages)
        revalued = [(amount * self.factor, years) for amount, years in self.vintages]
        change = opening * (self.factor - 1)
        interest = fsum(balance * self.rate for balance, _ in revalued)
        paid = fsum(balance / years for balance, years in revalued)
        remaining = [
            (balance - balance / years, years - 1)
            for balance, years in revalued
            if years > 1
        ]
        if new:
            remaining.append((new, self.years))
        closing = fsum(balance for balance, _ in remaining)
        require(
            isfinite(interest)
            and isfinite(closing)
            and isclose(opening + change + new - paid, closing, abs_tol=1e-7),
            "infrastructure loan stock",
        )
        self.grant = max(0, self.grant - grant)
        self.loan = max(0, self.loan - new)
        self.last = year
        self.vintages = remaining
        return {
            "infra_available_m": limit,
            "infra_capital_m": spent_m,
            "infra_grant_m": grant,
            "infra_new_m": new,
            "infra_opening_m": opening,
            "infra_revaluation_m": change,
            "infra_paid_m": paid,
            "infra_interest_m": interest,
            "infra_closing_m": closing,
            "infra_unused_grant_m": self.grant,
            "infra_unused_loan_m": self.loan,
        }

    def runoff(self):
        """Contractual payments after the last year, without new bids or ledger changes."""
        # settle() constructs a fresh vintage list, leaving the original intact.
        future = copy(self)
        future.request = 0
        rows = []
        while future.vintages:
            year = future.last + 1
            rows.append({"year": year, **future.settle(year, 0)})
        return rows
