"""Reconcile private employer returns against the national mutual's monthly call."""

from collections import Counter, defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import check
from .register import CALENDAR, fields, reference


class EmployerReturns:
    """Only supplied, settled receipts fund claims in this replay.

    Each call already includes unpaid worker claims. Short collections are
    explained once on that call, never carried as a second worker liability.
    """

    def __init__(self, rule):
        self.documented = "employer_returns" in rule
        self.history = []
        self.months = defaultdict(dict)
        entries = rule.get("employer_returns", [])
        require(isinstance(entries, list), "employer returns must be an array")
        used = {r["source"] for person in rule["register"] for r in person["months"]}

        for d in rule.get("appeal_decisions", []):
            used.update((d["decision_ref"], d["correction_ref"]))

        def unique(ref):
            require(reference(ref) not in used, "duplicate employer evidence")
            used.add(ref)

        for row in entries:
            fields(
                row,
                "month employer statement payroll_iqd liquid_iqd assessed_iqd paid_iqd receipt follow_up",
            )
            month, firm = reference(row["month"]), reference(row["employer"])
            require(
                month in CALENDAR and firm not in self.months[month],
                "duplicate or invalid employer month",
            )
            unique(row["statement"])
            for key in ("payroll_iqd", "liquid_iqd", "assessed_iqd", "paid_iqd"):
                check(row[key], key)
            paid = row["paid_iqd"]
            require(
                paid <= min(row["liquid_iqd"], row["assessed_iqd"]),
                "unfunded or excess employer receipt",
            )
            if paid:
                unique(row["receipt"])
            else:
                require(row["receipt"] is None, "receipt without payment")
            if paid < row["assessed_iqd"]:
                unique(row["follow_up"])
            else:
                require(row["follow_up"] is None, "no collection gap")
            self.months[month][firm] = row

    def collect(self, month, call, available, payroll, pending, unit):
        """Check the complete national envelope, even with a partial filing book."""
        firms = self.months.get(month, {})
        linked = Counter()
        for r in pending:
            linked[r["employer"]] += r["earnings_iqd"]
        for employer, r in firms.items():
            require(
                linked[employer] <= r["payroll_iqd"],
                "linked earnings exceed employer payroll",
            )
            capacity = min(r["assessed_iqd"], r["liquid_iqd"])
            self.history.append(
                dict(
                    **r,
                    liquidity_gap_iqd=r["assessed_iqd"] - capacity,
                    collection_gap_iqd=capacity - r["paid_iqd"],
                )
            )

        def total(field):
            return fsum(r[field] for r in firms.values()) / unit

        reported = total("payroll_iqd")
        liquid = total("liquid_iqd")
        assigned = total("assessed_iqd")
        capacity = fsum(min(r["assessed_iqd"], r["liquid_iqd"]) for r in firms.values()) / unit
        collected = total("paid_iqd")
        outside = fsum(pay for firm, pay in linked.items() if firm not in firms) / unit
        require(
            reported + outside <= payroll + 0.01 / unit,
            "employer payroll exceeds national payroll",
        )
        require(
            liquid <= available + 0.01 / unit and collected <= available,
            "employer liquidity exceeds national cash",
        )
        require(
            assigned <= call + 0.01 / unit and collected <= call,
            "employer bills exceed national call",
        )
        return dict(
            employer_filings=len(firms),
            filed_payroll_m=reported,
            filed_liquid_m=liquid,
            unassigned_m=max(0, call - assigned),
            liquidity_gap_m=assigned - capacity,
            collection_gap_m=capacity - collected,
            receipt_m=collected,
        )
