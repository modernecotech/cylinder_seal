"""Weighted resident wallets. All money here is millions of constant 2024 USD."""

from math import fsum
from inputs.transition import require


class Residents:
    def __init__(self, data, people, groups, prior, policy):
        self.statements = []
        self.groups = [h for h in groups if h["people"]]
        self.people = people
        self.fx = data.fx
        self.choice = policy.choice_iqd
        self.reference = data.p["national"]["annual_basket_usd_resident"]
        # Keep savings by group. Changing population never creates a new deposit.
        self.entitlement = 0
        for h in self.groups:
            care = h["group"] == "Care or disability example"
            h["care_cost_iqd"] = policy.care_cost_iqd if care else 0
            h["spending_usd_person"] += 12 * h["care_cost_iqd"] / self.fx
            h["due_iqd"] = policy.monthly_iqd + (policy.supplement_iqd if care else 0)
            self.entitlement += h["due_iqd"] * h["people"] / self.fx / 1e6
            share = h["people"] / people
            opening = prior.get(h["group"], data.p["household_savings_m"] * share)
            h.update(
                opening_m=opening,
                balance_m=opening,
                received_m=0,
                purchases_m=0,
                guarantee_m=0,
                losses_m=0,
                unmet_m=0,
                months_short=0,
                earnings_m=0,
                dividend_m=0,
                legacy_support_m=0,
            )
        weights = data.p["cohorts"]
        norm = sum(h["people"] * weights[h["group"]][1] for h in self.groups)
        self.rates = [
            (h["people"] / people, h["people"] * weights[h["group"]][1] / norm) for h in self.groups
        ]

    def orders(self, earned, support, guarantee, dividend):
        self.cash_short = 0
        requests = []
        for h, (share, wage) in zip(self.groups, self.rates, strict=True):
            due = h["due_iqd"] * h["people"] / self.fx / 1e6
            credit = due * guarantee / self.entitlement if self.entitlement else 0
            h["month_credit_m"] = credit
            cash = earned * wage + (support + dividend) * share + credit
            h["month_receipts_m"] = cash
            h["received_m"] += cash
            h["balance_m"] += cash
            h["earnings_m"] += earned * wage
            h["legacy_support_m"] += support * share
            h["guarantee_m"] += credit
            h["dividend_m"] += dividend * share
            need = max(0, h["spending_usd_person"]) * h["people"] / 12e6
            self.cash_short += max(0, need - h["balance_m"])
            h["unmet_m"] += max(0, need - h["balance_m"])
            requests.append(min(need, h["balance_m"]))
        return requests

    def deliver(self, requests, paid, direct):
        ratio = min(1, paid / max(1e-12, sum(requests)))
        required = shortage = 0
        for h, request in zip(self.groups, requests, strict=True):
            amount = ratio * request
            h["purchases_m"] += amount
            h["balance_m"] -= amount
            h["unmet_m"] += request - amount
            share = h["people"] / self.people
            cost = self.reference - h["bill_relief_usd_person"]
            need = max(0, cost * h["people"] / 12e6 - direct * share)
            need += (self.choice + h["care_cost_iqd"]) / self.fx * h["people"] / 1e6
            # Only this month's unconditional payment counts. Even a fully
            # funded wallet cannot certify access to an appointment.
            gap = max(0, need - h["month_credit_m"])
            required += need
            shortage += gap
            h["losses_m"] += gap
            h["months_short"] += int(gap > 1e-8)
            to_iqd = self.fx * 1e6 / h["people"]
            receipts = h.pop("month_receipts_m")
            self.statements.append(
                dict(
                    group=h["group"],
                    people=h["people"],
                    opening_iqd=(h["balance_m"] + amount - receipts) * to_iqd,
                    entitlement_iqd=h["due_iqd"],
                    guaranteed_iqd=h["month_credit_m"] * to_iqd,
                    other_income_iqd=(receipts - h["month_credit_m"]) * to_iqd,
                    spent_iqd=amount * to_iqd,
                    closing_iqd=h["balance_m"] * to_iqd,
                    direct_iqd=direct * share * to_iqd,
                    care_cost_iqd=h["care_cost_iqd"],
                    choice_iqd=self.choice,
                    required_iqd=need * to_iqd,
                    no_earnings_gap_iqd=gap * to_iqd,
                    unfilled_iqd=(request - amount) * to_iqd,
                    joint_access=None,
                )
            )
        return required, shortage

    def close(self):
        for h in self.groups:
            scale = 1e6 / h["people"]
            require(
                abs(h["opening_m"] + h["received_m"] - h["purchases_m"] - h["balance_m"]) < 1e-6
                and h["balance_m"] >= -1e-6,
                "resident wallet",
            )
            h.pop("month_credit_m")
            h.update(
                income_usd_person=h["received_m"] * scale,
                actual_usd_person=h["purchases_m"] * scale,
                unmet_usd_person=h["unmet_m"] * scale,
                guaranteed_iqd_month=h["guarantee_m"] * scale * self.fx / 12,
                zero_earnings_gap_iqd_month=h["losses_m"] * scale * self.fx / 12,
                wallet_iqd_person=h["balance_m"] * scale * self.fx,
            )
            # Historical hypothetical gains refer to a different income base.
            for key in (
                "change_usd_person",
                "after_bills_usd_person",
                "care_grant_usd",
                "supported_places",
                "unassisted_gain_usd",
                "work_gain_usd",
                "extra_earnings_usd",
            ):
                h.pop(key, None)
        return {h["group"]: h["balance_m"] for h in self.groups}


def living_test(y, months, groups, policy, fx, reference):
    def total(key):
        return fsum(m[key] for m in months)

    people = y["population"]
    size = y["household_size"]
    weighted = [h for h in groups if h["people"]]
    failures = sum(h["people"] for h in weighted if h["months_short"])
    worst = max(weighted, key=lambda h: h["zero_earnings_gap_iqd_month"])
    scale = 1e6 * fx / (12 * people)
    budget = (
        policy.choice_iqd
        + policy.care_share * policy.care_cost_iqd
        + y["price_index"] * reference * fx / 12
    )
    direct = total("direct_service_m") * scale
    cash = (total("required_m") - total("living_gap_m")) * scale
    y.update(
        income=sum(h["received_m"] for h in weighted) * 1e6 / people,
        guarantee_due_m=total("guarantee_due_m"),
        guarantee_paid_m=total("guarantee_m"),
        guarantee_gap_m=total("guarantee_gap_m"),
        living_gap_m=total("living_gap_m"),
        guarantee_iqd=total("guarantee_m") * scale,
        required_iqd=total("required_m") * scale,
        reliable_iqd=min(m["recurring_room_m"] for m in months) * 12 * scale,
        choice_iqd=policy.choice_iqd,
        direct=direct / budget,
        cash=cash / budget,
        covered=min(1, (direct + cash) / budget),
        cash_failed_people=failures,
        cash_failed_households=failures / size,
        access_unknown_people=max(0, people - failures),
        access_unknown_households=max(0, people - failures) / size,
        first_gap_month=next((m["month"] for m in months if m["living_gap_m"] > 1e-7), None),
        worst_cash_group=worst["group"],
        worst_gap_iqd=worst["zero_earnings_gap_iqd_month"],
        oil_receipts_m=total("oil_m"),
        crude_m=total("crude_m"),
        oil_due_m=months[-1]["oil_due_m"],
        oil_cost_m=total("oil_cost_m"),
        tax_m=total("tax_m"),
        unmet_service_m=total("service_gap_m"),
        investment_m=total("investment_m"),
        deferred_investment_m=total("deferred_investment_m"),
        support_paid_m=total("pensions_m") + total("transfers_m"),
        unpaid_salary_m=total("salary_gap_m"),
        blocked_m=total("blocked_m"),
        guarantee_arrears_m=months[-1]["guarantee_arrears_m"],
    )
