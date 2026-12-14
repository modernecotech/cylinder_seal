"""Monthly household retail prices and a memorandum account for circulating IQD.

A tag is an allocation convention for fungible dinars. It never adds a second
payment to the financial ledger. Only a payment back to the issuer retires IQD.
"""

from collections import deque
from math import exp, fsum, log

from inputs.transition import require


class Circulation:
    def __init__(self):
        self.tagged = {}
        self.price = 1.0
        self.sales = deque(maxlen=12)
        self.maintenance = 1.0

    @property
    def saved(self):
        return fsum(self.tagged.values())

    def trace(self, policy, row, pay, residents, requests, payroll, sales, local, stock):
        # A share of actual private wages can draw on previous outside balances.
        # Do not spend opening savings or this month's new issue twice.
        opening = self.saved
        outside = max(0, stock - opening - row["public_retired_m"])
        wages = min(outside, payroll * policy.payroll_share) if policy.responsive else 0.0
        respent = 0.0
        total = fsum(requests)
        for h, (_, weight), request in zip(
            residents.groups, residents.rates, requests, strict=True
        ):
            key = h["group"]
            before = self.tagged.get(key, 0.0)
            received = wages * weight
            held = before + received
            # Use the same pro-rata allocation as ordinary household deliveries.
            spent = request * sales / max(1e-12, total)
            share = min(1.0, held / h["balance_m"]) if h["balance_m"] else 0
            returned = min(held, share * spent)
            self.tagged[key] = held - returned
            require(self.tagged[key] <= h["balance_m"] - spent + 1e-6, "tag exceeds wallet")
            respent += returned
            h["tracked"] = (before, received, returned, self.tagged[key])
        # A contracted part of returning local receipts goes back to the issuer.
        # The supplier pays out of the sale, after reserving the ordinary tax.
        local_return = respent * min(1, local / sales) if sales else 0
        redeemed = local_return * (1 - policy.sales_tax) * policy.return_share
        pay("redeem circulating IQD", "firms", "IQD issuer", redeemed)
        row.update(
            tracked_open_m=opening,
            tracked_wages_m=wages,
            tracked_spent_m=respent,
            tracked_saved_m=self.saved,
            local_return_m=local_return,
            merchant_retired_m=redeemed,
            retired_m=row["public_retired_m"] + redeemed,
        )

    def availability(self, rule, workers, posts, orders, imported, substituted):
        # Power and water were already applied to installed plant. Test only
        # complementary inputs here. Essential imported inputs cannot be
        # replaced by the same unpaid orders they would enable.
        staffing = min(1.0, workers / posts) if posts else 0.0
        supplied = min(1.0, (imported + substituted) / orders) if orders else 1.0
        inputs = 1 - rule.input_dependency * (1 - supplied)
        if rule.responsive:
            ready = min(staffing, inputs, self.maintenance)
        else:
            ready = 0.5
        if rule.ready_share is not None:
            ready = min(ready, rule.ready_share) if rule.responsive else rule.ready_share
        return dict(
            staff_capacity=staffing,
            input_capacity=inputs,
            maintained_capacity=self.maintenance,
            ready_fraction=ready,
        )

    def ceiling(self, rule, ordinary):
        # The initial observation is the current ordinary sale. Subsequently
        # use completed months only. New issue cannot lift its own ceiling.
        mean = fsum(self.sales) / len(self.sales) if self.sales else ordinary
        self.sales.append(ordinary)
        if rule.stock_months is not None:
            return ordinary, rule.stock_months
        return mean, rule.turnover_months if rule.responsive else None

    def close(self, row, rule, orders, delivered):
        # Retail quotes for NEXT month respond to funded orders only. An
        # unfilled entitlement is not a bid backed by money already in hand.
        rationed = max(0, orders - delivered) / orders if orders > 0 else 0
        utilisation = 1 - row["idle_m"] / max(1e-9, row["domestic_capacity_m"])
        pressure = max(0, utilisation - rule.normal_use) + rationed
        slack = max(0, rule.normal_use - utilisation)
        adjustment = rule.price_response * (pressure - slack)
        price = self.price
        if rule.responsive:
            # The base price is the cost floor. Prices can fall back when
            # demand abates. Limit one month's movement to avoid runaway steps.
            step = min(0.04, max(-0.04, adjustment - rule.price_reversion * log(price)))
            self.price = max(1, price * exp(step))
        row.update(
            retail_price=price,
            next_retail_price=self.price,
            ordinary_orders_m=orders,
            ordinary_filled_m=delivered,
            rationed_share=rationed,
            capacity_use=utilisation,
            responsive=int(rule.responsive),
            normal_use=rule.normal_use,
            price_response=rule.price_response,
            price_reversion=rule.price_reversion,
            payroll_share=rule.payroll_share,
            return_share=rule.return_share,
            sales_tax_rate=rule.sales_tax,
            outside_stock_m=row["issue_stock_m"] - self.saved,
        )
        require(row["outside_stock_m"] >= -1e-6, "negative circulating stock")
