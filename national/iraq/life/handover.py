"""Iraq-wide settlement of released work, domestic provision and personal FX.

Amounts ending in _m use millions of model dollars unless explicitly IQD.
Paid hours are observed by the engine as full-time equivalents, never headcounts.
"""

from collections import defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import check

LEDGERS = ("worker_roles", "resident_provision", "transition_support", "personal_fx")
REGIONS = "regional_provision"


def terms():
    # WDI 2024 Iraq receipts. The broader series includes personal transfers.
    return dict(
        scope="Iraq",
        share_basis="balanced",
        taper=1,
        training_months=6,
        training_uptake=1,
        transfer_uptake=1,
        transfer_receipts_m=631.8,
        total_receipts_m=696.3,
        fx_factor=1,
        convert_share=0,
        fx_sales_m={},
        initial_worker_rights_m=0,
        local={},
    )


def validate(rule):
    require(
        isinstance(rule, dict) and rule.keys() == terms().keys() and rule["scope"] == "Iraq",
        "transition requires whole-country terms",
    )
    require(rule["share_basis"] in ("minimum", "balanced", "all"), "additional delivery rule")
    for k in ("training_uptake", "transfer_uptake", "convert_share", "taper"):
        check(rule[k], k, 0, 1)
    for k in ("fx_factor", "transfer_receipts_m", "total_receipts_m", "initial_worker_rights_m"):
        check(rule[k], k)
    require(rule["total_receipts_m"] >= rule["transfer_receipts_m"], "overlapping foreign receipts")
    check(rule["training_months"], "training months", 1, integer=True)
    require(isinstance(rule["fx_sales_m"], dict), "voluntary sales")
    calendar = {f"{y}-{m:02d}" for y in range(2027, 2051) for m in range(1, 13)}
    for date, amount in rule["fx_sales_m"].items():
        require(date in calendar, "election month")
        check(amount, "elected FX")
    require(isinstance(rule["local"], dict), "access terms")
    for v in rule["local"].values():
        require(
            isinstance(v, dict)
            and v.keys() == {"price", "access", "wait_days", "agreed_days", "quality"},
            "regional terms",
        )
        require(check(v["price"], "local quote") > 0, "zero price")
        check(v["access"], "usable services", 0, 1)
        for k in ("wait_days", "agreed_days"):
            check(v[k], k)
        require(type(v["quality"]) is bool, "service quality")


def production_share(deliveries, mix, gross, saved, support):
    """Value of whole additional baskets attributed to net time released."""
    whole = min(q / share for q, share in zip(deliveries, mix, strict=True) if share > 0)
    require(0 <= saved <= gross + 1e-5 and support >= 0 and whole >= 0, "invalid productive share")
    released = max(0, saved - support) / gross if gross else 0
    return whole, released, whole * released


def bridge(loss, common, reference, taper):
    """No income test against a spouse, pensions, savings or variable dividends."""
    return max(0, loss - taper * max(0, common - reference))


def exchange(opening, foreign_wage, remittance, share, rate, filled=1, *, elected=None):
    for value in (opening, foreign_wage, remittance):
        check(value, "personal FX")
    require(check(rate, "exchange rate") > 0, "exchange rate")
    requested = (foreign_wage + remittance) * check(share, "election", 0, 1)
    if elected is not None:
        requested = check(elected, "FX sale", 0, opening + foreign_wage + remittance)
    sold = requested * check(filled, "dealer coverage", 0, 1)
    return dict(
        opening_usd=opening,
        foreign_wage_usd=foreign_wage,
        remittance_usd=remittance,
        requested_usd=requested,
        sold_usd=sold,
        rate=rate,
        converted_iqd=sold * rate,
        closing_usd=opening + foreign_wage + remittance - sold,
    )


def national_exchange(rule, date, opening, rate, available):
    """Aggregate personal ledger. Keep unsold private FX outside national reserves."""
    factor = rule["fx_factor"] / 12
    transfers = rule["transfer_receipts_m"] * factor
    wages = (rule["total_receipts_m"] - rule["transfer_receipts_m"]) * factor
    args = (opening, wages, transfers, rule["convert_share"], rate)
    election = rule["fx_sales_m"].get(date)
    order = exchange(*args, elected=election)["requested_usd"]
    fx = exchange(*args, min(1, available / order) if order else 1, elected=election)
    return {k if k == "rate" else k + "_m": v for k, v in fx.items()}


class Handover:
    def __init__(self, rule):
        self.rule = rule
        self.work, self.provision, self.support, self.fx, self.regions = [], [], [], [], []
        self.usd = self.owed = self.prior_gain = 0
        self.rights = rule["initial_worker_rights_m"]
        self.exposed = self.lost_pay = 0
        self.students = []
        self.previous = None

    def workforce(self, book, row, ident, earned, jobs):
        """Trace the entire national payroll. Only previously funded work can be lost."""
        prod = book.production
        unit = prod.hours / 12
        contractual, public, private, willing, paid = jobs
        public_paid = paid - min(willing, earned / contractual)
        private_paid = paid - public_paid
        voluntary = min(private, private * book.take_up)
        # Replacement of expected future labour is not an involuntary loss.
        # Exclude withdrawals, unfilled jobs and unpaid payroll. Reopened work
        # goes first to those with a protected claim who choose reassignment.
        prior = self.previous
        released = returned = lost = 0
        opening = self.exposed
        if prior:
            # Public hours still have their own salary appropriation. Only
            # net savings in the private workload can displace private pay.
            replaced = (
                max(0, (prod.gross - prod.public_hours) * prod.private - prod.support) / prod.hours
            )
            released = min(replaced, max(0, min(prior["private_paid_fte"], voluntary) - willing))
            returned = min(
                self.exposed,
                max(0, private_paid - prior["private_accepted_fte"]) * self.rule["transfer_uptake"],
            )
            if opening:
                remaining = (opening - returned) / opening
                self.lost_pay *= remaining
                self.students = [v * remaining for v in self.students]
            if released:
                lost = released * prior["private_pay_m"] / prior["private_paid_fte"] / prior["price"]
        self.exposed += released - returned
        self.lost_pay += lost
        self.students.append(released * self.rule["training_uptake"])
        if len(self.students) > self.rule["training_months"]:
            self.students.pop(0)
        public_retained = max(0, book.offers - private - public)
        result = ident | dict(
            conventional_fte=book.offers,
            public_offered_fte=public,
            public_paid_fte=public_paid,
            public_retained_fte=public_retained,
            private_accepted_fte=willing,
            private_paid_fte=private_paid,
            declined_fte=private - voluntary,
            paid_fte=paid,
            paid_h=paid * unit,
            full_time_month_h=unit,
            price=row["retail_price"],
            work_h=prod.gross / 12,
            saved_h=prod.saved / 12,
            operation_h=prod.support / 12,
            reassigned_h=row["reassigned_h"],
            prior_paid_fte=prior["private_paid_fte"] if prior else 0,
            opening_exposed_fte=opening,
            released_fte=released,
            returning_fte=returned,
            learning_fte=fsum(self.students),
            exposed_fte=self.exposed,
            new_lost_real_m=lost,
            insured_real_m=self.lost_pay,
            private_pay_m=earned,
            public_pay_m=row["salary_m"],
            payroll_m=earned + row["salary_m"],
            salary_arrears_m=row["salary_arrears_m"],
            salary_repaid_m=row["salary_catchup_m"],
            pensions_m=row["pensions_m"],
            pension_arrears_m=book.arrears["pensions"],
            private_pay_gap_m=max(0, willing * contractual - earned),
        )
        self.previous = result
        self.work.append(result)
        return result

    def delivery(self, book, ident, row, statements, dividend):
        unit = book.data.fx * 1e6
        n = book.people
        prod = book.production
        price = row["retail_price"]
        matched, released, growth = production_share(
            book.issuer.additional_batch, book.issuer.basic, prod.gross, prod.saved, prod.support
        )
        shared = {"minimum": 0, "balanced": growth, "all": row["family_issue_m"]}[
            self.rule["share_basis"]
        ]
        elective = row["family_issue_m"] - shared
        row.update(
            whole_additional_m=matched,
            net_hours_share=released,
            shared_delivery_m=shared,
            elective_delivery_m=elective,
        )
        # Remove only the separate, eligible care supplement.
        care = (
            fsum(
                s["people"] * s["current_issue_iqd"] * s["care_cost_iqd"] * price / s["entitlement_iqd"]
                for s in statements
                if s["entitlement_iqd"]
            )
            / unit
        )
        basic = row["current_issue_m"] - care
        base = basic * unit / n
        growth_iqd = shared * unit / n
        direct = fsum(s["people"] * s["direct_iqd"] for s in statements) / n
        need = (
            fsum(s["people"] * (s["required_iqd"] / price - s["care_cost_iqd"]) for s in statements) / n
        )
        areas = book.data.areas
        census = book.data.a["census"]["people"]
        require(
            self.rule["local"].keys() <= {a["area"] for a in areas} | {"Iraq"}, "unknown governorate"
        )
        gap = improvement = 0
        for a in areas:
            name = a["area"]
            loc = self.rule["local"].get(name, self.rule["local"].get("Iraq"))
            on_time = not loc or loc["wait_days"] <= loc["agreed_days"]
            usable = 1 if not loc else loc["access"] * int(on_time and loc["quality"])
            quote = price * (loc["price"] if loc else 1)
            share = a["residents"] / census
            population = n * share
            access = direct * usable
            cost = (need + direct) * quote
            benefit = base + access * quote
            short = max(0, cost - benefit)
            real = (benefit + growth_iqd) / quote
            # Compare to the real provision in force before hours were lost.
            reference = self.reference.get(name, real)
            improvement += share * max(0, real - reference) * quote
            gap += share * short
            self.regions.append(
                dict(
                    year=ident["year"],
                    month=ident["month"],
                    area=name,
                    people=population,
                    census_people=a["residents"],
                    local_price=quote,
                    need_iqd=cost,
                    base_iqd=base,
                    growth_iqd=growth_iqd,
                    common_iqd=base + growth_iqd,
                    service_real_iqd=access,
                    coverage=min(1, benefit / cost),
                    gap_iqd=short,
                    common_coverage=min(1, real * quote / cost),
                    delivered_real_iqd=real,
                    reference_real_iqd=reference,
                    service_access=usable,
                    wait_days=loc["wait_days"] if loc else None,
                    agreed_days=loc["agreed_days"] if loc else None,
                    quality=loc["quality"] if loc else None,
                    local_evidence="scenario" if loc else "unknown",
                )
            )
        return ident | dict(
            base_iqd=base,
            growth_iqd=growth_iqd,
            common_iqd=base + growth_iqd,
            basic_m=basic,
            care_m=care,
            shared_m=shared,
            elective_m=elective,
            catchup_m=row["claim_issue_m"],
            settled_orders_m=row["issued_m"],
            national_price=price,
            service_real_iqd=direct,
            basic_gap_m=gap * n / unit,
            improvement_iqd=improvement,
            distribution_m=dividend,
            gain_dividend_m=self.prior_gain,
        )

    def settle(self, book, month, post, row, earned, dividend, capacity, jobs):
        year = book.case["year"]
        require((year - 2027) * 12 + month == len(self.work) + 1, "transition calendar")
        rate = book.data.fx
        unit = rate * 1e6
        groups = book.residents.groups
        statements = book.residents.statements[-len(groups) :]
        ident = dict(year=year, month=month, people=book.people)
        work = self.workforce(book, row, ident, earned, jobs)
        # The exposed hours carry their preceding national provision benchmark.
        # New losses add entitlement; proportional returns leave the mean unchanged.
        continuing = work["opening_exposed_fte"] - work["returning_fte"]
        self.reference = {}
        if self.regions and self.exposed:
            for area in self.regions[-len(book.data.areas) :]:
                self.reference[area["area"]] = (
                    area["reference_real_iqd"] * continuing
                    + area["delivered_real_iqd"] * work["released_fte"]
                ) / self.exposed
        p = self.delivery(book, ident, row, statements, dividend)
        loss = self.lost_pay * p["national_price"]
        offset = p["improvement_iqd"] * self.exposed / unit
        gap = p["basic_gap_m"] * self.exposed / book.people
        due = min(loss, max(gap, bridge(loss, offset, 0, self.rule["taper"])))
        rights = min(capacity, self.rights)
        paid = min(capacity - rights, self.owed + due)
        account = national_exchange(
            self.rule, f"{year}-{month:02d}", self.usd, rate, capacity - rights - paid
        )
        converted = account["sold_usd_m"]
        self.fx.append(ident | account)
        self.usd = account["closing_usd_m"]
        # Learning is a use of the existing payment, not another payroll.
        training = (
            min(due, max(0, paid - self.owed)) * work["learning_fte"] / self.exposed
            if self.exposed
            else 0
        )
        self.support.append(
            ident
            | dict(
                opening_rights_m=self.rights,
                rights_paid_m=rights,
                rights_outstanding_m=self.rights - rights,
                loss_m=loss,
                offset_m=offset,
                floor_gap_m=gap,
                opening_claim_m=self.owed,
                due_m=due,
                paid_m=paid,
                training_paid_m=training,
                outstanding_m=self.owed + due - paid,
                available_m=capacity,
                taper=self.rule["taper"],
            )
        )
        self.rights -= rights
        self.owed = self.owed + due - paid
        # Use the national wage distribution for employer claims. Personal FX
        # is allocated by existing household population shares when disaggregating.
        for h, s, (population, wage) in zip(groups, statements, book.residents.rates, strict=True):
            amount = (rights + paid) * wage + converted * population
            h["received_m"] += amount
            h["balance_m"] += amount
            s["other_income_iqd"] += amount * unit / h["people"]
            s["closing_iqd"] += amount * unit / h["people"]

        def total(k):
            return fsum(s[k + "_iqd"] * s["people"] for s in statements) / unit

        p.update(
            opening_wallet_m=total("opening"),
            other_income_m=total("other_income"),
            ordinary_spent_m=total("ordinary_spent"),
            closing_wallet_m=total("closing"),
            transition_m=paid,
            conversion_m=converted,
            payroll_m=work["payroll_m"],
        )
        self.provision.append(p)
        post("prior worker rights", "firms", "households", rights)
        post("transition insurance", "firms", "households", paid)
        post("personal FX conversion", "firms", "households", converted)
        post("personal FX acquired", "external", "dealer FX", converted)
        row.update(
            personal_fx_sold_m=converted,
            personal_conversion_m=converted,
            worker_rights_m=rights,
            worker_bridge_m=paid,
            worker_claim_m=self.owed,
            worker_payroll_m=work["payroll_m"],
            gain_dividend_paid_m=self.prior_gain,
        )
        return rights + paid + converted

    def gains(self, row, production, price, dividend, settled, earned, net_export, rate):
        # Attribute only delivered processing savings. The ten per cent
        # margin is already net of servicing and replacement (FoodLines).
        # Hours saved elsewhere are never priced as new money.
        quoted = production["food_cost_gain_m"] * price
        rebate = production["food_rebate_m"] * price
        gain = min(max(0, quoted - rebate), settled)
        remaining = gain

        def match(value):
            nonlocal remaining
            part = min(remaining, value)
            remaining -= part
            return part

        row.update(
            process_saving_m=quoted,
            price_pass_m=rebate,
            net_gain_m=gain,
            gain_replacement_m=match(row["renewal_reserve_m"]),
            gain_workers_m=match(row["worker_bridge_m"]),
            gain_common_m=match(min(dividend, remaining * rate)),
            gain_public_m=match(row["partnership_local_m"]),
            gain_unassigned_m=remaining,
            seller_net_fx_m=net_export,
            export_payroll_exchange_m=min(earned, net_export),
            seller_other_fx_m=max(0, net_export - earned),
        )
        self.prior_gain = row["gain_common_m"]


def audit(result, rule, rate):
    """Reconcile all people, contracted hours, orders, payroll and FX each month."""
    from iraq.audit import equal
    from .necessities import LINES
    from model import table

    areas = {a["area"]: a["residents"] for a in table("governorates")}
    census = sum(areas.values())
    population = {a["year"]: a["population"] for a in result["annual"]}
    monthly = result["monthly"]
    require(len(monthly) == 288 and len(population) == 24, "national transition calendar")

    def index(name, field):
        indexed = defaultdict(dict)
        for r in result[name]:
            key = (r["year"], r["month"])
            require(r[field] not in indexed[key], "duplicate " + name)
            indexed[key][r[field]] = r
        require(len(indexed) == len(monthly), "incomplete " + name)
        return indexed

    areas_by_month = index(REGIONS, "area")
    households = index("statements", "group")
    goods = {}
    for line in result["necessities"]:
        key = (line["year"], line["month"], line["group"], line["category"])
        require(key not in goods and line["category"] in LINES, "duplicate or unknown protected good")
        equal("short units", line["short_units"], max(0, line["required_units"] - line["local_units"]))
        goods[key] = line
    require(len(goods) == len(result["statements"]) * len(LINES), "missing basic order")
    prior_gain = prior_usd = prior_claim = prior_exposed = prior_loss = 0
    rights = rule["initial_worker_rights_m"]
    unit = 1e6 * rate
    for j, (m, w, p, s, f) in enumerate(zip(monthly, *(result[k] for k in LEDGERS), strict=True)):
        key = (2027 + j // 12, 1 + j % 12)
        n = population[key[0]]
        for r in (m, w, p, s, f):
            require((r["year"], r["month"]) == key, "national transition calendar")
            if r is not m:
                equal("whole population", r["people"], n)
        groups = households[key]
        equal("all household statements", fsum(r["people"] for r in groups.values()), n)

        def total(k):
            return fsum(r[k + "_iqd"] * r["people"] for r in groups.values()) / unit

        missing = 0
        for group, h in groups.items():
            care = h["care_cost_iqd"] * m["retail_price"]
            paid = h["current_issue_iqd"]
            equal(
                "same basic amount",
                p["base_iqd"],
                paid * (1 - care / h["entitlement_iqd"]) if h["entitlement_iqd"] else 0,
            )
            equal("same additional order", h["family_iqd"], (p["shared_m"] + p["elective_m"]) * unit / n)
            for k in LINES:
                line = goods.get((*key, group, k))
                require(line is not None, "missing basic order")
                equal("all orders", line["people"], h["people"])
                missing += int(line["short_units"] > 1e-6)
        equal("current orders", p["basic_m"] + p["care_m"], m["current_issue_m"])
        equal("additional orders", p["shared_m"] + p["elective_m"], m["family_issue_m"])
        equal("prior orders", p["catchup_m"], m["claim_issue_m"])
        equal("all issued", p["settled_orders_m"], total("issued"))
        equal("issue booked once", p["settled_orders_m"], m["issued_m"])
        equal("universal order", p["common_iqd"], p["base_iqd"] + p["growth_iqd"])
        equal("per capita growth", p["growth_iqd"] * n / unit, p["shared_m"])
        equal("total universal order", p["common_iqd"] * n / unit, p["basic_m"] + p["shared_m"])
        equal(
            "national wallet",
            p["closing_wallet_m"] + p["ordinary_spent_m"],
            p["opening_wallet_m"] + p["other_income_m"],
        )
        equal("all wallets", p["closing_wallet_m"], total("closing"))
        equal("all cash income", p["other_income_m"], total("other_income"))
        equal("all purchases", p["ordinary_spent_m"], total("ordinary_spent"))
        equal("common investment gain", p["gain_dividend_m"], prior_gain)
        equal("paid resident return", m["gain_dividend_paid_m"], prior_gain)
        prior_gain = m["gain_common_m"]
        equal(
            "gain split",
            m["net_gain_m"],
            fsum(
                m["gain_" + k + "_m"]
                for k in ("replacement", "workers", "public", "common", "unassigned")
            ),
        )
        require(
            min(
                m["worker_bridge_m"] - m["gain_workers_m"],
                m["partnership_local_m"] - m["gain_public_m"],
                m["resident_due_m"] - m["retained_release_m"] - prior_gain,
                m["process_saving_m"] - m["price_pass_m"] - m["net_gain_m"],
                m["private_earnings_m"] - m["export_payroll_exchange_m"],
            )
            >= -1e-6,
            "double assignment of gains",
        )
        equal(
            "net time released",
            m["net_hours_share"],
            max(0, w["saved_h"] - w["operation_h"]) / w["work_h"] if w["work_h"] else 0,
        )
        expected = {
            "minimum": 0,
            "balanced": m["whole_additional_m"] * m["net_hours_share"],
            "all": m["family_issue_m"],
        }
        equal("growth rule", p["shared_m"], expected[rule["share_basis"]])
        require(-1e-6 <= m["whole_additional_m"] <= m["family_issue_m"] + 1e-6, "unmatched orders")
        regional = areas_by_month[key]
        require(regional.keys() == areas.keys(), "missing governorate")
        equal("all governorates", fsum(a["people"] for a in regional.values()), n)
        failed = 0
        for name, a in regional.items():
            equal("territorial population", a["people"], n * areas[name] / census)
            equal("same regional share", a["common_iqd"], p["common_iqd"])
            benefit = p["base_iqd"] + a["service_real_iqd"] * a["local_price"]
            equal("local gap", a["gap_iqd"], max(0, a["need_iqd"] - benefit))
            a["financial_coverage"] = a["gap_iqd"] < 1e-5 and m["physical_gap_m"] < 1e-6 and not missing
            a["physical_access"] = "unverified" if a["financial_coverage"] else "short"
            if not a["financial_coverage"]:
                failed += a["people"]
        equal(
            "all local shortfalls",
            p["basic_gap_m"],
            fsum(a["gap_iqd"] * a["people"] for a in regional.values()) / unit,
        )
        p.update(
            missing_goods=missing,
            short_people=failed,
            financial_coverage=failed == 0,
            worst_coverage=min(a["coverage"] for a in regional.values()),
            physical_access="short" if failed else "unverified",
        )
        equal("public pay", w["public_pay_m"], m["salary_m"])
        equal("private pay", w["private_pay_m"], m["private_earnings_m"])
        equal("whole payroll", m["worker_payroll_m"], m["salary_m"] + m["private_earnings_m"])
        equal("payroll posted", w["payroll_m"], m["worker_payroll_m"])
        equal("household payroll", p["payroll_m"], w["payroll_m"])
        equal("paid FTE", w["paid_fte"], m["paid_jobs"])
        equal(
            "hours", w["paid_h"], (w["public_paid_fte"] + w["private_paid_fte"]) * w["full_time_month_h"]
        )
        equal("preserved salary", w["salary_arrears_m"], m["salary_arrears_m"])
        equal("pensions", w["pensions_m"], m["pensions_m"])
        equal("prior work", w["opening_exposed_fte"], prior_exposed)
        equal("protected work", w["exposed_fte"], prior_exposed + w["released_fte"] - w["returning_fte"])
        require(
            w["released_fte"] <= w["prior_paid_fte"] + 1e-6
            and w["released_fte"] * w["full_time_month_h"]
            <= max(0, w["saved_h"] - w["operation_h"]) + 1e-5,
            "unbacked displacement",
        )
        retained = 1 - w["returning_fte"] / prior_exposed if prior_exposed else 0
        equal("insured earnings", w["insured_real_m"], prior_loss * retained + w["new_lost_real_m"])
        prior_exposed, prior_loss = w["exposed_fte"], w["insured_real_m"]
        require(0 <= w["learning_fte"] <= w["exposed_fte"] + 1e-6, "training outside lost hours")
        equal(
            "private hours before release",
            w["prior_paid_fte"],
            result["worker_roles"][j - 1]["private_paid_fte"] if j else 0,
        )
        if w["released_fte"]:
            prior = result["worker_roles"][j - 1]
            equal(
                "prior earnings released",
                w["new_lost_real_m"],
                w["released_fte"] * prior["private_pay_m"] / prior["private_paid_fte"] / prior["price"],
            )
        equal("national offset", s["offset_m"], prior_exposed * p["improvement_iqd"] / unit)
        equal("national floor", s["floor_gap_m"], prior_exposed * p["basic_gap_m"] / n)
        equal("indexed loss", s["loss_m"], prior_loss * m["retail_price"])
        equal(
            "taper",
            s["due_m"],
            min(s["loss_m"], max(s["floor_gap_m"], s["loss_m"] - rule["taper"] * s["offset_m"])),
        )
        equal("available employer cash", s["available_m"], m["worker_liquidity_m"])
        equal("prior rights priority", s["rights_paid_m"], min(rights, s["available_m"]))
        equal(
            "protection priority",
            s["paid_m"],
            min(prior_claim + s["due_m"], s["available_m"] - s["rights_paid_m"]),
        )
        equal("prior support", s["opening_claim_m"], prior_claim)
        equal("paid protection", p["transition_m"], m["worker_bridge_m"])
        equal("carried support", prior_claim + s["due_m"], s["paid_m"] + s["outstanding_m"])
        equal("preserved claims", s["opening_rights_m"], rights)
        equal("contract balance", rights - s["rights_paid_m"], s["rights_outstanding_m"])
        equal("rights posting", m["worker_rights_m"], s["rights_paid_m"])
        equal("worker payment", s["paid_m"], m["worker_bridge_m"])
        equal("carried worker debt", s["outstanding_m"], m["worker_claim_m"])
        prior_claim, rights = s["outstanding_m"], s["rights_outstanding_m"]
        equal("funded transfers", m["worker_cash_m"], s["paid_m"] + s["rights_paid_m"] + f["sold_usd_m"])
        require(
            m["worker_cash_m"] <= m["worker_liquidity_m"] + 1e-6
            and -1e-6 <= s["training_paid_m"] <= s["paid_m"] + 1e-6,
            "unfunded protection",
        )
        equal("prior private FX", f["opening_usd_m"], prior_usd)
        expected = national_exchange(
            rule, "%d-%02d" % key, prior_usd, rate, s["available_m"] - s["paid_m"] - s["rights_paid_m"]
        )
        for k, v in expected.items():
            equal("private FX " + k, f[k], v)
        prior_usd = f["closing_usd_m"]
        equal("dealer FX", m["personal_fx_sold_m"], f["sold_usd_m"])
        equal("personal cash sale", m["personal_conversion_m"], f["sold_usd_m"])
        equal("single conversion", p["conversion_m"] * rate, f["converted_iqd_m"])
        equal(
            "seller receipts",
            m["seller_collected_m"] - m["seller_inputs_m"] - m["seller_fees_m"],
            m["seller_net_fx_m"] - m["seller_shortfall_m"],
        )
        equal(
            "export split", m["seller_net_fx_m"], m["export_payroll_exchange_m"] + m["seller_other_fx_m"]
        )
        equal(
            "export payroll conversion", m["export_payroll_iqd_m"], m["export_payroll_exchange_m"] * rate
        )
