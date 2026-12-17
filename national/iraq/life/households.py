"""Weighted resident wallets. All money here is millions of constant 2024 USD."""

from math import fsum
from inputs.transition import require


class Residents:
    def __init__(self, data, people, groups, prior, policy):
        self.statements = []
        self.groups = [h for h in groups if h["people"]]
        self.people = people
        self.fx = data.fx
        self.policy = policy
        self.choice = policy.choice_iqd
        self.physical_floor = 0
        self.reference = data.p["national"]["annual_basket_usd_resident"]
        # Keep savings by group. Changing population never creates a new deposit.
        self.entitlement = 0
        for h in self.groups:
            care = h["group"] == "Care or disability example"
            h["care_cost_iqd"] = policy.care_cost_iqd if care else 0
            h["spending_usd_person"] += 12 * h["care_cost_iqd"] / self.fx
            h["base_due_iqd"] = policy.monthly_iqd or 0
            h["due_iqd"] = h["base_due_iqd"] + (policy.supplement_iqd if care else 0)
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
                catchup_m=0,
                family_m=0,
                prior_wage_m=0,
                necessities_m=0,
                unmet_essentials_m=0,
                extra_goods_m=0,
                experiences_m=0,
                enterprise_saving_m=0,
                voluntary_saving_m=0,
                rebate_m=0,
            )
        weights = data.p["cohorts"]
        norm = sum(h["people"] * weights[h["group"]][1] for h in self.groups)
        self.rates = [
            (h["people"] / people, h["people"] * weights[h["group"]][1] / norm) for h in self.groups
        ]

    def record_shortfall(self, book, period, missed):
        # Only the residual after the issuer clears actual orders becomes a claim.
        weights = {}
        for h in self.groups:
            key = h["group"]
            weights[key, "base"] = h["base_due_iqd"] * h["people"]
            weights[key, "care"] = (h["due_iqd"] - h["base_due_iqd"]) * h["people"]
        book.settle(period, "guarantee", missed, 0, weights)

    def arrears(self, book, period, catchup, bills, paid, prior):
        credits = book.settle(period, "guarantee", 0, catchup, {})
        for kind in ("salary", "pensions", "transfers"):
            index = int(kind == "salary")
            weights = {
                (h["group"], kind): rate[index]
                for h, rate in zip(self.groups, self.rates, strict=True)
            }
            credits.update(
                book.settle(period, kind, bills[kind] - paid[kind], prior[kind], weights)
            )
        return credits

    def essentials(self, h, share, direct, price):
        # A rebate earned on an optional purchase cannot reduce the common
        # entitlement. The legacy comparisons still net group-specific relief.
        relief = 0 if self.policy.handover is not None else h["bill_relief_usd_person"]
        amount = max(0, (self.reference - relief) * h["people"] / 12e6 - direct * share)
        # Direct services can reduce the residual cost of living, but cannot
        # replace the food or clothing quantities in the common order.
        if self.physical_floor:
            # The existing choice amount already enters the priced order.
            # Only request the unfunded difference, before adding care.
            needed = self.physical_floor - self.choice / (self.fx * price)
            amount = max(amount, needed * h["people"] / 1e6)
        return (amount + h["care_cost_iqd"] * h["people"] / self.fx / 1e6) * price

    def basket(self, direct, price):
        return fsum(self.essentials(h, share, direct, price) + self.choice * h["people"] / self.fx / 1e6
                    for h, (share, _) in zip(self.groups, self.rates, strict=True))

    def orders(self, earned, support, guarantee, dividend, backpay, direct, year, price, booked_share=0, open_cash=0, decline=False):
        self.savings_orders = self.savings_spent = 0
        self.cash_short = 0
        self.open_orders = 0
        requests = []
        for h, (share, wage) in zip(self.groups, self.rates, strict=True):
            key = h["group"]
            old_pay = backpay[key, "salary"]
            prior = backpay[key, "care"] + backpay[key, "base"]
            aid = support * share + backpay[key, "pensions"] + backpay[key, "transfers"]
            due = h["due_iqd"] * h["people"] / self.fx / 1e6
            weight = due / self.entitlement if self.entitlement else 0.0
            credit = weight * guarantee
            h["month_credit_m"] = credit
            h["backpay"] = {
                kind + "_catchup_iqd": backpay[key, kind] * self.fx * 1e6 / h["people"]
                for kind in ("base", "care", "salary", "pensions", "transfers")
            }
            cash = earned * wage + old_pay + aid + dividend * share + credit + prior
            h["month_receipts_m"] = cash
            h["received_m"] += cash
            h["balance_m"] += cash
            h["earnings_m"] += earned * wage + old_pay
            h["legacy_support_m"] += aid + prior
            h["prior_wage_m"] += old_pay
            h["catchup_m"] += prior
            h["guarantee_m"] += credit
            h["dividend_m"] += dividend * share
            # Normal discretionary orders draw on new excess receipts.
            # The withdrawal stress uses only pre-existing savings left
            # after allowing for any ordinary needs beyond current income.
            essentials = self.essentials(h, share, direct, price)
            need = essentials + self.choice * h["people"] / self.fx / 1e6
            # The public and private channels serve the same household.
            # Only the part already matched to domestic supply reduces the
            # ordinary order. No wallet credit enters until delivery.
            wallet_need = need * (1 - booked_share)
            h["wallet_need_m"] = wallet_need
            extra = max(0, cash - wallet_need) * self.policy.spend_surplus
            if open_cash:
                # Only discretionary demand financed by the new distribution
                # can switch. Declining both offers leaves the money on deposit.
                choice = min(extra, open_cash * share * self.policy.spend_surplus)
                self.open_orders += choice
                if decline:
                    extra -= choice
            saving = max(0, cash - wallet_need) - extra
            h["month_essential_m"] = essentials
            h["month_need_m"] = need
            h["month_saving_m"] = saving
            h["voluntary_saving_m"] += saving
            h["enterprise_saving_m"] += saving * self.policy.enterprise_share
            h["pre_issue_short_m"] = max(0, need - h["balance_m"])
            ordinary = min(wallet_need + extra, h["balance_m"])
            opening_free = max(0, h["balance_m"] - max(cash, ordinary))
            draw = (
                opening_free * self.policy.savings_rate if year >= self.policy.savings_from else 0
            )
            self.savings_orders += draw
            h["draw_order_m"] = draw
            requests.append(ordinary + draw)
        if self.policy.monthly_iqd is None:
            # Order the same basket used for the no-earnings test, before
            # discounts on ordinary purchases. Wages never enter this claim.
            self.entitlement = fsum(h["month_need_m"] for h in self.groups)
            for h in self.groups:
                h["due_iqd"] = h["month_need_m"] * self.fx * 1e6 / h["people"]
                h["base_due_iqd"] = max(0, h["due_iqd"] - h["care_cost_iqd"] * price)
        return requests

    def deliver(self, requests, paid, direct, rebate, issue, price, caught, family, benefit=0):
        ratio = min(1, (paid + rebate) / max(1e-12, sum(requests)))
        required = shortage = 0
        for h, request in zip(self.groups, requests, strict=True):
            gross = ratio * request
            relief = rebate * gross / (paid + rebate) if paid + rebate else 0
            h["rebate_m"] += relief / price
            # New issue and the corresponding purchase clear together.
            # Keep its category mix separate from discretionary wallet orders.
            due = h["due_iqd"] * h["people"] / self.fx / 1e6
            release = issue * due / self.entitlement if self.entitlement else 0.0
            h["month_credit_m"] += release
            h["month_receipts_m"] += release
            h["received_m"] += release
            h["guarantee_m"] += release
            # Each old claim keeps its original group and kind. New optional
            # purchases have an equal per-resident share, including children.
            to_iqd = self.fx * 1e6 / h["people"]
            old = 0.0
            for kind in ("base", "care"):
                credit = caught[h["group"], kind]
                h["backpay"][kind + "_catchup_iqd"] += credit * to_iqd
                old += credit
            extra = family * h["people"] / self.people
            h["family_m"] += extra
            h["catchup_m"] += old
            h["legacy_support_m"] += old
            h["month_receipts_m"] += old + extra
            h["received_m"] += old + extra
            delivered = release + old + extra
            h["balance_m"] += delivered
            amount = gross - relief + delivered
            h["purchases_m"] += amount
            h["balance_m"] -= amount
            shortage_after_issue = max(0, h.pop("pre_issue_short_m") - release)
            self.cash_short += shortage_after_issue
            h["unmet_m"] += shortage_after_issue + request - gross
            share = h["people"] / self.people
            h_need = h.pop("month_need_m")
            # The ordinary shopping discount only exists after that purchase.
            # Test the public basket independently in the family strategy.
            need = h_need if self.policy.family_orders is not None else h_need - relief
            essential = h.pop("month_essential_m") - relief
            draw = h.pop("draw_order_m")
            drawn = (gross - relief) * draw / request if request else 0
            self.savings_spent += drawn
            extras = max(0, gross - h.pop("wallet_need_m"))
            experiences = extras * self.policy.experience_share
            h["necessities_m"] += min(essential, amount)
            h["unmet_essentials_m"] += max(0, essential - amount)
            h["extra_goods_m"] += extras - experiences
            h["experiences_m"] += experiences / price
            # Only this month's unconditional payment counts. Even a fully
            # funded wallet cannot certify access to an appointment.
            gap = max(0, need - h["month_credit_m"])
            required += need
            shortage += gap
            h["losses_m"] += gap
            h["months_short"] += int(gap > 1e-8)
            receipts = h.pop("month_receipts_m")
            before, wages, returned, saved = h.pop("tracked")
            self.statements.append(
                dict(
                    group=h["group"],
                    people=h["people"],
                    opening_iqd=(h["balance_m"] + amount - receipts) * to_iqd,
                    **h.pop("backpay"),
                    essential_iqd=essential * to_iqd,
                    unmet_essential_iqd=max(0, essential - amount) * to_iqd,
                    experiences_iqd=experiences * to_iqd,
                    extra_goods_iqd=(extras - experiences) * to_iqd,
                    voluntary_saving_iqd=h.pop("month_saving_m") * to_iqd,
                    entitlement_iqd=h["due_iqd"],
                    guaranteed_iqd=h["month_credit_m"] * to_iqd,
                    issued_iqd=delivered * to_iqd,
                    current_issue_iqd=release * to_iqd,
                    claim_issue_iqd=old * to_iqd,
                    family_iqd=extra * to_iqd,
                    technology_return_iqd=benefit * share * to_iqd,
                    retail_price=price,
                    real_purchase_iqd=amount * to_iqd / price,
                    tracked_open_iqd=before * to_iqd,
                    tracked_wages_iqd=wages * to_iqd,
                    tracked_spent_iqd=returned * to_iqd,
                    tracked_saved_iqd=saved * to_iqd,
                    ordinary_spent_iqd=(gross - relief) * to_iqd,
                    savings_order_iqd=draw * to_iqd,
                    savings_spent_iqd=drawn * to_iqd,
                    other_income_iqd=(receipts - h["month_credit_m"] - extra - old) * to_iqd,
                    spent_iqd=amount * to_iqd,
                    closing_iqd=h["balance_m"] * to_iqd,
                    direct_iqd=direct * share * to_iqd,
                    care_cost_iqd=h["care_cost_iqd"],
                    choice_iqd=self.choice,
                    required_iqd=need * to_iqd,
                    no_earnings_gap_iqd=gap * to_iqd,
                    food_rebate_iqd=relief * to_iqd,
                    unfilled_iqd=(request - gross) * to_iqd,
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
            h["bill_relief_usd_person"] += h["rebate_m"] * scale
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
    if policy.responsive:
        budget = direct + total("required_m") * scale
        factor = total("retail_price") / 12
        for h in weighted:
            h["price_index"] *= factor
            h["basket_usd"] *= factor
            h["real_income_usd"] /= factor
            h["cash_after_basket_usd"] = h["income_usd_person"] - h["basket_usd"]
        y["price_index"] *= factor
        y["real_income"] /= factor
        y["low_basket"] *= factor
        y["low_real"] /= factor
        y["low_margin"] = y["low_cash"] - y["low_basket"]
    y.update(
        offered_jobs=months[-1]["offered_jobs"],
        accepted_jobs=months[-1]["accepted_jobs"],
        payroll_m=total("salary_m") + total("private_earnings_m"),
        salary_arrears_m=months[-1]["salary_arrears_m"],
        guarantee_catchup_m=total("guarantee_catchup_m"),
        unmet_essentials_m=fsum(h["unmet_essentials_m"] for h in weighted),
        experiences_m=fsum(h["experiences_m"] for h in weighted),
        voluntary_saving_m=fsum(h["voluntary_saving_m"] for h in weighted),
        enterprise_saving_m=fsum(h["enterprise_saving_m"] for h in weighted),
        income=sum(h["received_m"] for h in weighted) * 1e6 / people,
        guarantee_due_m=total("guarantee_due_m"),
        guarantee_paid_m=total("guarantee_m"),
        issued_m=total("issued_m"),
        claim_issue_m=total("claim_issue_m"),
        family_retired_m=total("family_retired_m"),
        family_issue_m=total("family_issue_m"),
        family_orders_m=total("family_orders_m"),
        family_iqd=total("family_issue_m") * scale,
        real_family_iqd=fsum(r["family_issue_m"] / r["retail_price"] for r in months) * scale,
        public_retired_m=total("public_retired_m"),
        merchant_retired_m=total("merchant_retired_m"),
        tracked_wages_m=total("tracked_wages_m"),
        tracked_spent_m=total("tracked_spent_m"),
        tracked_saved_m=months[-1]["tracked_saved_m"],
        outside_stock_m=months[-1]["outside_stock_m"],
        retail_index=months[-1]["next_retail_price"],
        inflation=months[-1]["next_retail_price"] / months[0]["retail_price"] - 1,
        ready_fraction=total("ready_fraction") / 12,
        real_credit_iqd=fsum(r["guarantee_m"] / r["retail_price"] for r in months) * scale,
        savings_orders_m=total("savings_orders_m"),
        savings_spent_m=total("savings_spent_m"),
        retired_m=total("retired_m"),
        issue_stock_m=months[-1]["issue_stock_m"],
        treasury_credit_m=total("treasury_credit_m"),
        physical_gap_m=total("physical_gap_m"),
        real_shortage_m=total("real_shortage_m"),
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
        sales_investment_m=total("sales_investment_m"),
        sales_machinery_m=total("sales_machinery_m"),
        deferred_investment_m=total("deferred_investment_m"),
        support_paid_m=total("pensions_m") + total("transfers_m"),
        unpaid_salary_m=total("salary_gap_m"),
        blocked_m=total("blocked_m"),
        guarantee_arrears_m=months[-1]["guarantee_arrears_m"],
    )
