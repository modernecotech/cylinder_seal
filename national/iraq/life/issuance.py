"""Public digital IQD issuance for additional domestic deliveries.

Internal units are millions of constant 2024 USD, just like the settlement
ledger. The transaction writer also records IQD. There is no conversion of
issuer liabilities into the external settlement account.
"""

from math import fsum

from .catalogue import DESIGN, N, mix


class Issuer:
    def __init__(self):
        self.stock = 0.0
        self.period = 0
        self.supply = [v / 100 for v in DESIGN["shares"]["household_start"]]

    def open_year(self, t, order_mix):
        if (t - 1) * 12 != self.period:
            raise ValueError("Unexpected issuer year")
        self.year = t
        # Households place orders before the delivery decision. Installed supply
        # has its own mix, so a change in tastes need not be met immediately.
        shares = DESIGN["shares"]
        self.wants = [
            mix(a, b, t / N) / 100
            for a, b in zip(
                shares["household_start"], order_mix or shares["household_end"], strict=True
            )
        ]
        self.settled = [0.0] * len(self.wants)
        self.real = [0.0] * len(self.wants)
        self.ordered = [0.0] * len(self.wants)
        self.short = [0.0] * len(self.wants)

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
        price = row.get("retail_price", 1)
        fraction = row.get(
            "ready_fraction", policy.ready_share if policy.ready_share is not None else 0.5
        )
        ready = max(0.0, spare) * fraction if active else 0.0
        offers = []
        for i, (weight, supply) in enumerate(zip(self.wants, self.supply, strict=True)):
            wanted = orders * weight
            offer = min(wanted, ready * supply)
            self.ordered[i] += wanted / 1000
            self.short[i] += (wanted - offer) / 1000
            offers.append(offer)
        matched = fsum(offers)
        opening = self.stock
        returned = row["retired_m"]
        # An adjustable liquidity assumption, not a measured money multiplier.
        # Count each ordinary local sale once. A new issue cannot raise its own limit.
        months = row.get("ceiling_months", policy.stock_months)
        capped = active and months is not None and months >= 0
        limit = row.get("turnover_base_m", ordinary) * months if capped else 0.0
        issue = min(matched, max(0.0, limit - (opening - returned))) if capped else matched
        scale = issue / matched if matched else 0.0
        for i, offer in enumerate(offers):
            self.settled[i] += offer * scale / 1000
            self.real[i] += offer * scale / (1000 * price)
        # Credit and purchase are simultaneous in the monthly model. An
        # unsuccessful or imported order cannot release a free-standing credit.
        pay("digital IQD issue", "IQD issuer", "households", issue)
        pay("additional local deliveries", "households", "firms", issue)
        self.stock = opening - returned + issue
        self.period += 1
        row.update(
            issue_open_m=opening,
            issue_stock_m=self.stock,
            issue_limit_m=limit,
            limit_active=int(capped),
            production_mode=int(active),
            ready_local_m=ready,
            matched_local_m=matched,
            issued_m=issue,
            additional_local_m=issue / price,
            ordinary_local_m=ordinary,
            physical_gap_m=max(0.0, orders - matched),
            circulation_gap_m=max(0.0, matched - issue),
        )
        return issue

    def close_year(self, tooling, capacity, uses):
        # Only paid, uncommitted tooling can adapt the mix for next year.
        # This redistributes existing capability. It never creates more plant.
        gap = fsum(self.short)
        allocated = min(max(0, tooling), gap, capacity)
        fraction = allocated / capacity if capacity > 0 else 0
        categories = [r for r in uses if r["payer"] == "household"]
        for i, (row, need) in enumerate(zip(categories, self.short, strict=True)):
            share = need / gap if gap else 0.0
            old = self.supply[i]
            self.supply[i] = mix(old, share, fraction)
            row.update(
                supply_share=old,
                targeted_tooling_bn=allocated * share,
                next_supply_share=self.supply[i],
            )
        if abs(fsum(self.supply) - 1) > 1e-9:
            raise ValueError("Unbalanced domestic capacity shares")
