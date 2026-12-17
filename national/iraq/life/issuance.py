"""Public digital IQD issuance for additional domestic deliveries.

Internal units are millions of constant 2024 USD, just like the settlement
ledger. The transaction writer also records IQD. There is no conversion of
issuer liabilities into the external settlement account.
"""

from math import fsum, isfinite

from .catalogue import DESIGN, N, mix


def order_shares(t, target=None):
    shares = DESIGN["shares"]
    return [
        mix(a, b, t / N) / 100
        for a, b in zip(shares["household_start"], target or shares["household_end"], strict=True)
    ]


class Issuer:
    def __init__(self):
        self.stock = 0.0
        self.period = 0
        self.batches = []
        self.reserved_mix = None
        self.stocked = {}
        self.expanded = 0
        self.supply = [v / 100 for v in DESIGN["shares"]["household_start"]]

    def open_year(self, t, order_mix, *, protected=False):
        if (t - 1) * 12 != self.period:
            raise ValueError("Unexpected issuer year")
        self.year = t
        self.stocked = {}
        # Households place orders before the delivery decision. Installed supply
        # has its own mix, so a change in tastes need not be met immediately.
        self.wants = order_shares(t, order_mix)
        # Changing preferences affects wallet and optional family orders. The
        # protected claim and its arrears retain the reference schedule.
        self.reserved_mix = order_shares(t) if protected else None
        self.current_real = [0.0] * len(self.basic)
        self.settled = [0.0] * len(self.wants)
        self.family_short = [0.0] * len(self.wants)
        self.supplement = [0.0] * len(self.wants)
        self.real = [0.0] * len(self.wants)
        self.ordered = [0.0] * len(self.wants)
        self.short = [0.0] * len(self.wants)
        self.real_short = [0.0] * len(self.wants)

    @property
    def basic(self):
        return self.reserved_mix if self.reserved_mix is not None else self.wants

    def quote(self, due, capacity, readiness, price):
        """Price only matching lines in the available pool."""
        if readiness <= 0 or capacity <= 0:
            return 0.0
        amount = fsum(
            min(due * w, capacity * readiness * price * s, self.stocked.get(i, float("inf")) * price)
            for i, (w, s) in enumerate(zip(self.basic, self.supply, strict=True))
        )
        return min(due, amount)

    def clear(self, month, policy, pay, row, spare, ordinary):
        # One aggregated delivery batch per month. A retry cannot create
        # another credit even with a fresh transaction writer.
        if not 1 <= month <= 12 or (self.year - 1) * 12 + month != self.period + 1:
            raise ValueError("Duplicate or out-of-order issue batch")
        if not 0 <= row["retired_m"] <= self.stock:
            raise ValueError("Retirement exceeds the opening stock")
        # Only sales additional to regular household orders, funded investment
        # and public deliveries qualify. The share is an explicit scenario proxy
        # for items deliverable locally with inputs already available this month.
        active = policy.issue_mode == "production"
        orders = row["guarantee_due_m"] if active else 0.0
        price = row["retail_price"]
        fraction = row["ready_fraction"]
        if not isfinite(price) or price <= 0 or not 0 <= fraction <= 1:
            raise ValueError("Invalid delivery quote or readiness")
        ready = max(0.0, spare) * fraction if active else 0.0
        # The initial pool is offered by category before ordinary purchases.
        # Only matched lines were held back from other uses.
        matching = max(ready, row.get("basket_pool_m", 0) * row.get("basket_ready", 0))
        offers = []
        # Compare quantities at the same quote. Price changes affect how much
        # the order buys. They cannot turn an unsold unit into a delivery.
        for i, (weight, supply) in enumerate(zip(self.basic, self.supply, strict=True)):
            wanted = orders * weight
            offer = min(wanted, matching * supply * price, self.stocked.get(i, float("inf")) * price)
            self.ordered[i] += wanted / 1000
            self.short[i] += (wanted - offer) / 1000
            self.real_short[i] += (wanted - offer) / (1000 * price)
            self.settled[i] += offer / 1000
            self.real[i] += offer / (1000 * price)
            self.current_real[i] += offer / (1000 * price)
            offers.append(offer)
        self.current = offers
        if row.get("basket_first"):
            self.batches.append(offers)
        issue = fsum(offers)
        opening = self.stock
        returned = row["retired_m"]
        # Credit and purchase are simultaneous in the monthly model. An
        # unsuccessful or imported order cannot release a free-standing credit.
        pay("digital IQD issue", "IQD issuer", "households", issue)
        pay("additional local deliveries", "households", "firms", issue)
        self.stock = opening - returned + issue
        self.period += 1
        row.update(
            issue_open_m=opening,
            issue_stock_m=self.stock,
            production_mode=int(active),
            ready_local_m=ready,
            issued_m=issue,
            current_issue_m=issue,
            claim_issue_m=0.0,
            family_orders_m=0.0,
            family_issue_m=0.0,
            further_issue_m=0.0,
            family_sales_tax_m=0.0,
            additional_local_m=issue / price,
            ordinary_local_m=ordinary,
            physical_gap_m=max(0.0, orders - issue),
            real_shortage_m=max(0.0, orders - issue) / price,
        )
        return issue

    def expand(self, month, pay, row, idle, prior, orders):
        """Clear residual Iraqi orders once, after supply contracts and capital bills.

        Use the existing category quotes. An old claim is nominal and stays with
        its original creditor. Unfilled optional orders never become arrears.
        """
        if (self.year - 1) * 12 + month != self.period or self.expanded == self.period:
            raise ValueError("Duplicate or out-of-order family batch")
        if not row["production_mode"] or not all(isfinite(x) and x >= 0 for x in (prior, orders)):
            raise ValueError("Invalid family order")
        self.expanded = self.period
        price = row["retail_price"]
        # Remove later commitments before offering a category again. Neither
        # aggregate spare capacity nor a surplus of a different good qualifies.
        ready = row["ready_local_m"] * price
        residual = [
            max(0, min(ready * share, self.stocked.get(i, float("inf")) * price) - used)
            for i, (share, used) in enumerate(zip(self.supply, self.current, strict=True))
        ]
        available = max(0, idle) * row["ready_fraction"] * price
        if row.get("basket_first"):
            available = min(available, max(0, ready - row["current_issue_m"]))
        scale = min(1, available / max(1e-12, fsum(residual)))
        room = [cap * scale for cap in residual]
        # Priority goes to the current basket, then the oldest claims. Only
        # matching lines can clear. Families may decline all new orders.
        claims = [min(w * prior, cap) for w, cap in zip(self.basic, room, strict=True)]
        catchup = min(prior, fsum(claims))
        extra = []
        for i, weight in enumerate(self.wants):
            amount = min(weight * orders, max(0, room[i] - claims[i]))
            if prior - catchup > 1e-7 or row["physical_gap_m"] > 1e-7:
                amount = 0
            else:
                self.family_short[i] += (weight * orders - amount) / (1000 * price)
            extra.append(amount)
            accepted = (claims[i] + amount) / 1000
            self.supplement[i] += accepted
            self.ordered[i] += accepted
            self.settled[i] += accepted
            self.real[i] += accepted / price
        # Keep the individual additional sales for the worker handover.
        # They have already passed the supplier, stock and prior-claim tests.
        self.additional_batch = tuple(extra)
        family = fsum(extra)
        total = catchup + family
        pay("additional family issue", "IQD issuer", "households", total)
        pay("additional family purchases", "households", "firms", total)
        self.stock += total
        row.update(
            claim_issue_m=catchup, guarantee_catchup_m=catchup,
            family_orders_m=orders, family_issue_m=family, further_issue_m=total,
            issued_m=row["current_issue_m"] + total, issue_stock_m=self.stock,
            additional_local_m=row["additional_local_m"] + total / price,
        )
        return total

    def close_year(self, tooling, capacity, uses, *, adapt=False):
        # Only paid, uncommitted tooling can adapt the mix for next year.
        # This redistributes existing capability. It never creates more plant.
        gap = fsum(self.real_short)
        allocated = min(max(0, tooling), gap, capacity)
        # Allocate the residual only after protected shortages, paid plants
        # and named supplier orders. Nothing opens beyond the study horizon.
        requests = fsum(self.family_short)
        flexible = 0.0
        if adapt and self.year < N and requests > 1e-9:
            flexible = max(0, min(tooling - allocated, capacity - allocated, requests))
        fraction = allocated / capacity if capacity > 0 else 0
        categories = [r for r in uses if r["payer"] == "household"]
        for i, (row, need) in enumerate(zip(categories, self.real_short, strict=True)):
            share = need / gap if gap else 0.0
            old = self.supply[i]
            extra = flexible * self.family_short[i] / requests if flexible else 0
            self.supply[i] = mix(old, share, fraction)
            if flexible:
                self.supply[i] += (extra - old * flexible) / capacity
            row.update(
                order_share=self.wants[i],
                basic_share=self.basic[i],
                basic_delivery_bn=self.current_real[i],
                further_issue_bn=self.supplement[i],
                supply_share=old,
                family_short_bn=self.family_short[i],
                family_tooling_bn=extra,
                targeted_tooling_bn=allocated * share + extra,
                next_supply_share=self.supply[i],
            )
        if abs(fsum(self.supply) - 1) > 1e-9:
            raise ValueError("Unbalanced domestic capacity shares")
