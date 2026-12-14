"""Distribution contracts on newly commissioned exports and household food lines."""

from collections import Counter
from math import fsum
from .catalogue import DESIGN, N, mix


class ExportPool:
    """Operators assign a share of new export assets to a common fund.

    The pre-existing catalogue, programmes and legacy receipts are excluded.
    Each line absorbs its own costs and the pool nets losses before paying.
    """

    def __init__(self):
        self.live = Counter()
        self.due = 0

    def open(self, trade, flows, rule, share):
        self.share = 0 if rule.tenure == "private" else share
        self.lease = rule.tenure == "lease"
        self.lines = flows
        for key, r in flows.items():
            # Unreplaced wear reduces the existing fleet proportionately.
            # Only the paid queue entering service can extend title.
            capacity = r["capacity_bn"]
            new = r["commissioned_bn"]
            self.live[key] = min(capacity, self.live[key] + new)
            fraction = self.live[key] / capacity if capacity else 0
            capital = self.live[key] * trade.products[key]["capital"]
            operating = r["net_bn"] * fraction
            renewal = capital * 0.05
            payroll = max(0, operating) * 0.25
            levy = max(0, operating - renewal) * rule.export_tax
            margin = operating - renewal - payroll - levy
            r.update(
                operator="catalogue producers",
                tenure=rule.tenure,
                commissioned_cost_bn=new * trade.products[key]["capital"],
                active_cost_bn=capital,
                common_cost_bn=capital * self.share,
                operating_bn=operating,
                upkeep_provision_bn=renewal,
                payroll_provision_bn=payroll,
                levy_provision_bn=levy,
                margin_bn=margin,
                owner_accrual_bn=0,
            )
        self.cost = fsum(v["active_cost_bn"] for v in flows.values())
        self.margin = fsum(v["margin_bn"] for v in flows.values())
        self.rate = rule.payout * self.share
        self.accrued = 0

    def reserve(self, pay, free):
        # No draw on opening wealth, new loans or currency reserves.
        eligible = min(max(0, self.margin) * 1000 / 12, max(0, free))
        self.due = eligible * self.rate
        if self.due:
            pay("earmark common return", "firms", "owner payable", self.due)
        self.accrued += self.due / 1000
        return eligible

    def close(self, coverage):
        positive = fsum(max(0, v["margin_bn"]) for v in self.lines.values())
        for key, v in self.lines.items():
            self.live[key] *= 1 - 0.05 * (1 - coverage)
            v["owner_accrual_bn"] = (
                self.accrued * max(0, v["margin_bn"]) / positive if positive else 0
            )
            v["retained_margin_bn"] = v["margin_bn"] - v["owner_accrual_bn"]


class FoodLines:
    """An illustrative $1 standard food lot with equal accepted quality.

    $1 of installed tools handles $2 of conventional orders per year for ten
    years. Unit cost falls from $1 to $0.90 after guarding against machine
    downtime, extra servicing and replacement. Only delivered lots qualify.
    """

    def __init__(self):
        self.vintages = {}

    def open(self, t):
        shares = DESIGN["shares"]
        self.food = mix(shares["household_start"][0], shares["household_end"][0], t / N) / 100
        self.t = t
        self.vintages.pop(t - 11, None)
        self.capacity = sum(self.vintages.values()) * 2 * 1000 / 12
        self.orders = 0

    def charge(self, home, uptime, rule):
        orders = home * self.food
        self.orders += orders / 1000
        accepted = min(orders, self.capacity * uptime)
        # One dollar of comparable output saves 16 cents in processing
        # and rejects, less six cents of servicing and replacement.
        saving = accepted * 0.10
        return dict(
            food_orders_m=orders,
            automated_m=accepted,
            food_capacity_m=self.capacity,
            food_cost_gain_m=saving,
            food_rebate_m=saving * rule.price_share,
        )

    def invest(self, limit):
        # Fund only a demonstrated application. Retired machines earn no
        # output next year, and idle room cannot create a saving.
        continuing = sum(v for k, v in self.vintages.items() if k > self.t - 10)
        need = max(0, self.orders / 2 - continuing)
        self.vintages[self.t] = min(need, limit) if self.t < N else 0
        return self.vintages[self.t]
