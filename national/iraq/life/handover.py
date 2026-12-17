"""Named, weighted contracts inside the national payroll and the same monthly settlement."""

from collections import Counter
import csv
from math import fsum

from inputs.transition import require
from .catalogue import DATA, check


def terms():
    with (DATA / "worker_cohorts.csv").open() as stream:
        panel = list(csv.DictReader(stream))
    for row in panel:
        for k in (
            "age_2027",
            "people",
            "monthly_iqd",
            "hours",
            "plan_year",
            "foreign_wage_usd",
            "remittance_usd",
            "pension_iqd",
            "opening_wages_iqd",
            "contract_right_iqd",
        ):
            row[k] = int(row[k])
        row["convert_share"] = float(row["convert_share"])
    return dict(
        panel=panel,
        taper=1,
        training_months=6,
        learning_pay=0.8,
        transfer_pay=1,
        voluntary_hours=0.5,
        adoption_months=12,
        fx_factor=1,
        share_basis="balanced",
        fx_sales={},
        local={},
        decline_training=False,
    )


def validate(rule):
    require(isinstance(rule, dict) and rule.keys() == terms().keys(), "transition terms")
    for k in ("taper", "learning_pay", "voluntary_hours"):
        check(rule[k], k, 0, 1)
    require(rule["share_basis"] in ("minimum", "balanced", "all"), "additional delivery rule")
    for k in ("training_months", "adoption_months"):
        check(rule[k], k, 1, integer=True)
    for k in ("transfer_pay", "fx_factor"):
        check(rule[k], k)
    require(type(rule["decline_training"]) is bool, "training choice")
    require(isinstance(rule["panel"], list) and rule["panel"], "missing worker panel")
    seen = set()
    fields = terms()["panel"][0].keys()
    for c in rule["panel"]:
        require(isinstance(c, dict) and c.keys() == fields, "worker fields")
        name = c["person"]
        require(
            isinstance(name, str) and name.isidentifier() and name not in seen,
            "duplicate or invalid worker",
        )
        seen.add(name)
        for key in ("region", "group", "sector", "role"):
            require(isinstance(c[key], str) and c[key].strip(), "missing " + key)
        require(c["care"] in ("yes", "no"), "care responsibility")
        require(
            c["contract"] in ("employee", "contract", "self-employed", "enterprise", "none", "foreign"),
            "contract type",
        )
        check(c["people"], "cohort weight", 1, integer=True)
        check(c["age_2027"], "opening age", 0, integer=True)
        check(c["convert_share"], "voluntary conversion", 0, 1)
        for k in (
            "monthly_iqd",
            "hours",
            "foreign_wage_usd",
            "remittance_usd",
            "pension_iqd",
            "opening_wages_iqd",
            "contract_right_iqd",
        ):
            check(c[k], k)
        require(
            c["choice"] in ("none", "voluntary", "shorter", "displaced", "learn", "transfer"),
            "role choice",
        )
        if c["choice"] == "none":
            require(
                c["contract"] in ("none", "foreign")
                and not c["hours"]
                and not c["monthly_iqd"]
                and not c["task"]
                and not c["plan_year"],
                "inactive role",
            )
        else:
            check(c["plan_year"], "notice year", 2027, 2050, integer=True)
            require(
                c["contract"] not in ("none", "foreign")
                and c["task"]
                and c["hours"]
                and c["monthly_iqd"],
                "missing opening job",
            )
            if c["choice"] in ("transfer", "learn"):
                require(c["new_role"], "missing new role")
    require(isinstance(rule["fx_sales"], dict), "FX elections")
    calendar = {f"{y}-{m:02d}" for y in range(2027, 2051) for m in range(1, 13)}
    for date, orders in rule["fx_sales"].items():
        require(
            date in calendar and isinstance(orders, dict) and orders.keys() <= seen,
            "FX election month or person",
        )
        for requested in orders.values():
            check(requested, "FX election")
    require(isinstance(rule["local"], dict), "local service terms")
    for region, values in rule["local"].items():
        require(
            region in {c["region"] for c in rule["panel"]}
            and isinstance(values, dict)
            and values.keys() == {"price", "access", "wait_days", "agreed_days", "quality"},
            "regional evidence",
        )
        require(check(values["price"], "local quote") > 0, "zero price")
        check(values["access"], "service availability", 0, 1)
        for k in ("wait_days", "agreed_days"):
            check(values[k], k)
        require(type(values["quality"]) is bool, "service quality")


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


class Handover:
    def __init__(self, rule):
        self.rule = rule
        self.people = rule["panel"]
        self.state = {
            c["person"]: dict(
                usd=0,
                iqd=0,
                owed=0,
                unpaid=0,
                pension=0,
                first=None,
                prior=None,
                notice=None,
                wage_right=c["opening_wages_iqd"],
                contract_right=c["contract_right_iqd"],
            )
            for c in self.people
        }
        self.work, self.provision, self.support, self.fx = [], [], [], []
        self.dates = set()

    def work_month(self, book, c, state, period, remaining):
        rule = self.rule
        choice = c["choice"]
        pay = c["monthly_iqd"]
        scheduled = c["hours"]
        task = book.production.service["by_task"].get(c["task"])
        require(task is not None or choice == "none", "unknown task")
        potential = 0
        if task:
            potential = task["saved_h"] / max(1, task["gross_h"])
            if book.case["year"] >= c["plan_year"] and state["notice"] is None:
                # Publish intentions first. No paid contract changes this month.
                state["notice"] = period
        ready = state["notice"] is not None and period > state["notice"]
        voluntary = choice == "voluntary" and ready
        if choice == "learn" and rule["decline_training"]:
            choice = "displaced"
        # Dedicated lines can replace a whole shift only if the actual task
        # fleet has saved that many hours. Shared workflows shorten each shift.
        shift = 0
        if ready and not voluntary and potential > 0:
            fraction = potential if choice == "shorter" else 1
            first_available = state.setdefault("first_available", period)
            progress = min(1, (period - first_available + 1) / rule["adoption_months"])
            shift = min(scheduled * fraction * progress, max(0, remaining[c["task"]]) / c["people"])
            remaining[c["task"]] -= shift * c["people"]
        if shift and state["first"] is None:
            state["first"] = period
            state["reference"] = state["prior"]
        elapsed = period - state["first"] if state["first"] is not None else 0
        studying = choice == "learn" and elapsed < rule["training_months"]
        learning = shift if studying else 0
        transfer = 0
        if choice == "transfer" or (choice == "learn" and not studying):
            transfer = min(shift, max(0, remaining["technical"]) / c["people"])
            remaining["technical"] -= transfer * c["people"]
        chosen = scheduled * (rule["voluntary_hours"] if voluntary else 1)
        hours = chosen - shift
        wage = pay / scheduled if scheduled else 0
        training = learning * wage * rule["learning_pay"]
        new = transfer * wage * rule["transfer_pay"]
        earned = hours * wage + new + training
        loss = max(0, chosen * wage - earned) if shift else 0
        status = (
            "outside domestic payroll"
            if not scheduled
            else "voluntary reduction"
            if voluntary
            else "paid learning"
            if learning
            else "new role"
            if transfer
            else "displaced"
            if shift and not hours
            else "reduced hours"
            if shift
            else "notice"
            if state["notice"]
            else "existing role"
        )
        return dict(
            status=status,
            notice_month=state["notice"],
            first_change=state["first"],
            expected_release_h=scheduled
            if c["choice"] in ("learn", "transfer", "displaced")
            else scheduled * potential,
            realised_task_share=potential,
            opening_hours=scheduled,
            chosen_h=chosen,
            original_h=hours,
            released_h=shift,
            training_h=learning,
            transfer_h=transfer,
            paid_h=hours + learning + transfer,
            opening_real_iqd=pay,
            learning_real_iqd=training,
            new_role_real_iqd=new,
            contracted_real_iqd=earned,
            loss_real_iqd=loss,
        )

    def settle(self, book, month, post, row, earned, dividend, capacity):
        """Close after delivery. Transfers enter next month's opening wallet."""
        year = book.case["year"]
        date = (year, month)
        require(date not in self.dates, "repeated handover settlement")
        self.dates.add(date)
        period = (year - 2027) * 12 + month
        fx = book.data.fx
        unit = fx * 1e6
        price = row["retail_price"]
        groups = book.residents.groups
        statements = book.residents.statements[-len(groups) :]
        inputs = {
            h["group"]: (h, s, w)
            for h, s, (_, w) in zip(groups, statements, book.residents.rates, strict=True)
        }
        remaining = {k: r["saved_h"] / 12 for k, r in book.production.service["by_task"].items()}
        remaining["technical"] = book.production.support / 12
        prod = book.production
        matched, released, growth = production_share(
            book.issuer.additional_batch, book.issuer.basic, prod.gross, prod.saved, prod.support
        )
        basis = self.rule["share_basis"]
        shared = {"minimum": 0, "balanced": growth, "all": row["family_issue_m"]}[basis]
        row.update(
            whole_additional_m=matched,
            net_hours_share=released,
            shared_delivery_m=shared,
            elective_delivery_m=row["family_issue_m"] - shared,
        )
        growth_iqd = shared * unit / book.people
        private = Counter()
        pensions = Counter()
        weights = Counter()
        pending = []
        for c in self.people:
            name = c["person"]
            state = self.state[name]
            key = c["group"]
            require(
                key in inputs and c["region"] in {a["area"] for a in book.data.areas},
                "unknown worker location or group",
            )
            _, s, _ = inputs[key]
            count = c["people"]
            weights[key] += count
            require(weights[key] <= s["people"], "worker sample exceeds household group")
            ident = dict(
                year=year, month=month, person=name, people=count, region=c["region"], group=key
            )
            work = self.work_month(book, c, state, period, remaining)
            # Pay named contracts from their own group's existing payroll,
            # leaving the rest with workers outside the example panel.
            wage = work["contracted_real_iqd"] * price
            private[key] += (wage + state["unpaid"]) * count / unit
            pensions[key] += (c["pension_iqd"] + state["pension"]) * count / unit
            loc = self.rule["local"].get(c["region"])
            on_time = not loc or loc["wait_days"] <= loc["agreed_days"]
            usable = 1 if not loc else loc["access"] * int(on_time and loc["quality"])
            quote = price * (loc["price"] if loc else 1)
            # Existing disability costs remain a supplement. The base and
            # optional local delivery are the same per person in all groups.
            paid = s["current_issue_iqd"]
            care = (
                paid * s["care_cost_iqd"] * price / s["entitlement_iqd"] if s["entitlement_iqd"] else 0
            )
            direct = s["direct_iqd"]
            local = direct * usable
            need = (s["required_iqd"] / price + direct) * quote
            base = paid - care
            benefit = paid + local * quote
            extra = s["family_iqd"]
            covered = min(1, benefit / need)
            # This partitions the already delivered order. An optional
            # purchase, a price rise or an unfilled offer cannot lift the floor.
            common = (benefit + growth_iqd) / quote
            reference = state.get("reference", common)
            gap = max(0, need - benefit - work["contracted_real_iqd"] * price)
            loss = work["loss_real_iqd"] * price
            due = max(
                min(gap, loss), bridge(loss, common * quote, reference * quote, self.rule["taper"])
            )
            state["prior"] = common
            provision = dict(
                base_iqd=base,
                growth_iqd=growth_iqd,
                common_iqd=base + growth_iqd,
                care_iqd=care,
                optional_iqd=extra - growth_iqd,
                service_real_iqd=local,
                national_price=price,
                local_price=quote,
                need_iqd=need,
                covered_share=covered,
                common_coverage=min(1, (benefit + growth_iqd) / need),
                service_access=usable,
                missed_iqd=max(0, s["entitlement_iqd"] - paid),
                gap_iqd=max(0, need - benefit),
                local_evidence="assumed" if loc else "unknown",
                wait_days=loc["wait_days"] if loc else None,
                agreed_days=loc["agreed_days"] if loc else None,
                quality=loc["quality"] if loc else None,
                reference_real_iqd=reference,
                delivered_real_iqd=common,
            )
            pending.append((c, state, ident, work, provision, due))
        # Preserve old claims even in a cash shock. Settle current payroll
        # pro rata when the private wage envelope itself becomes constrained.
        wages = {k: min(1, earned * inputs[k][2] / v) if v else 1 for k, v in private.items()}
        claims = bridge_bill = exchange_bill = 0
        elections = self.rule["fx_sales"].get(f"{year}-{month:02d}", {})
        factor = self.rule["fx_factor"]

        def sale(c, state, fill=1):
            return exchange(
                state["usd"],
                c["foreign_wage_usd"] * factor,
                c["remittance_usd"] * factor,
                c["convert_share"],
                fx,
                fill,
                elected=elections.get(c["person"]),
            )

        for c, state, ident, work, p, due in pending:
            n = c["people"] / unit
            claims += n * (state["wage_right"] + state["contract_right"])
            bridge_bill += n * (state["owed"] + due)
            exchange_bill += c["people"] * sale(c, state)["requested_usd"] / 1e6

        def fill(bill):
            nonlocal capacity
            released = min(bill, capacity)
            capacity -= released
            return released / bill if bill else 1

        rights_rate = fill(claims)
        support_rate = fill(bridge_bill)
        conversion_rate = fill(exchange_bill)
        receipts = Counter()
        salary = Counter()
        for c, state, ident, work, p, due in pending:
            k = c["group"]
            h, s, _ = inputs[k]
            count = c["people"]
            earned_due = work["contracted_real_iqd"] * price + state["unpaid"]
            paid = earned_due * wages[k]
            old_wage = state["wage_right"] * rights_rate
            contract = state["contract_right"] * rights_rate
            retirement = state["pension"] + c["pension_iqd"]
            funding = (
                row["pensions_m"] * h["people"] / book.people
                + s["pensions_catchup_iqd"] * h["people"] / unit
            )
            pension = retirement * min(1, funding / pensions[k]) if pensions[k] else 0
            account = sale(c, state, conversion_rate)
            supplement = (due + state["owed"]) * support_rate
            added = old_wage + contract + supplement + account["converted_iqd"]
            receipts[k] += added * count / unit
            salary[k] += paid * count / unit
            equal = dividend * unit / book.people
            # Matched IQD clears against the delivery immediately. Ordinary
            # spending uses the group's observed draw on available cash.
            cash = state["iqd"] + paid + pension + equal
            wallet = s["opening_iqd"] + s["other_income_iqd"]
            spent = cash * min(1, s["ordinary_spent_iqd"] / wallet) if wallet else 0
            closing = cash - spent + added
            self.work.append(
                ident
                | dict(
                    age=c["age_2027"] + year - 2027,
                    sector=c["sector"],
                    task=c["task"],
                    role=c["role"],
                    care=c["care"],
                    choice=c["choice"],
                    contract=c["contract"],
                    new_role=c["new_role"],
                    domestic_earned_iqd=paid,
                    prior_unpaid_iqd=state["unpaid"],
                    unpaid_iqd=earned_due - paid,
                )
                | work
            )
            self.provision.append(
                ident
                | p
                | dict(
                    opening_iqd=state["iqd"],
                    domestic_earned_iqd=paid,
                    gain_dividend_iqd=getattr(self, "prior_gain", 0) * unit / book.people,
                    transition_iqd=supplement,
                    converted_iqd=account["converted_iqd"],
                    pension_iqd=pension,
                    rights_iqd=old_wage + contract,
                    distribution_iqd=equal,
                    ordinary_spent_iqd=spent,
                    settled_orders_iqd=p["common_iqd"] + p["care_iqd"] + p["optional_iqd"],
                    closing_iqd=closing,
                )
            )
            self.support.append(
                ident
                | dict(
                    due_iqd=due,
                    opening_claim_iqd=state["owed"],
                    paid_iqd=supplement,
                    outstanding_iqd=state["owed"] + due - supplement,
                    opening_wages_iqd=state["wage_right"],
                    wage_right_paid_iqd=old_wage,
                    opening_contract_iqd=state["contract_right"],
                    contract_paid_iqd=contract,
                    prior_pension_iqd=state["pension"],
                    pension_due_iqd=retirement,
                    pension_paid_iqd=pension,
                    pension_unpaid_iqd=retirement - pension,
                    taper=self.rule["taper"],
                )
            )
            self.fx.append(ident | account)
            state.update(
                usd=account["closing_usd"],
                iqd=closing,
                owed=state["owed"] + due - supplement,
                unpaid=earned_due - paid,
                pension=retirement - pension,
                wage_right=state["wage_right"] - old_wage,
                contract_right=state["contract_right"] - contract,
            )
        for k, (h, s, _) in inputs.items():
            amount = receipts[k]
            h["received_m"] += amount
            h["balance_m"] += amount
            s["other_income_iqd"] += amount * unit / h["people"]
            s["closing_iqd"] += amount * unit / h["people"]
        converted = exchange_bill * conversion_rate
        post("prior worker rights", "firms", "households", claims * rights_rate)
        post("transition insurance", "firms", "households", bridge_bill * support_rate)
        post("personal FX conversion", "firms", "households", converted)
        post("personal FX acquired", "external", "dealer FX", converted)
        row.update(
            personal_fx_sold_m=converted,
            personal_conversion_m=converted,
            worker_rights_m=claims * rights_rate,
            worker_bridge_m=bridge_bill * support_rate,
            worker_claim_m=bridge_bill * (1 - support_rate),
            worker_payroll_m=fsum(salary.values()),
        )
        row["gain_dividend_paid_m"] = getattr(self, "prior_gain", 0)
        return fsum(receipts.values())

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


LEDGERS = ("worker_roles", "resident_provision", "transition_support", "personal_fx")


def audit(result, rule, rate):
    """Rebuild individual claims, wallet changes and posted amounts independently."""
    from iraq.audit import equal
    from .necessities import LINES

    panel = {c["person"]: c for c in rule["panel"]}
    last = {}
    by_month = {}
    for rows in zip(*(result[k] for k in LEDGERS), strict=True):
        w, p, s, f = rows
        person = w["person"]
        key = (w["year"], w["month"])
        require(
            person in panel
            and all(
                all(r[k] == w[k] for k in ("person", "year", "month", "people", "group", "region"))
                for r in rows
            ),
            "mismatched transition ledgers",
        )
        c = panel[person]
        require(all(w[k] == c[k] for k in ("group", "region", "people")), "changed cohort weights")
        bucket = by_month.setdefault(key, {})
        require(person not in bucket, "duplicate worker month")
        bucket[person] = rows
    statements = {(s["year"], s["month"], s["group"]): s for s in result["statements"]}
    require(len(statements) == len(result["statements"]), "duplicate household statement")
    population_by_month = Counter()
    for (y, m, _), s in statements.items():
        population_by_month[y, m] += s["people"]
    goods = Counter()
    seen = set()
    for r in result["necessities"]:
        identity = (r["year"], r["month"], r["group"])
        item = (*identity, r["category"])
        require(
            identity in statements and item not in seen and r["category"] in LINES,
            "invalid physical order",
        )
        seen.add(item)
        equal("missing physical units", r["short_units"], max(0, r["required_units"] - r["local_units"]))
        goods[identity] += int(r["short_units"] > 1e-6)
    require(len(seen) == len(statements) * len(LINES), "missing protected goods")
    prior_gain = 0
    require(len(by_month) == len(result["monthly"]) == 288, "transition calendar")
    for i, m in enumerate(result["monthly"]):
        require((m["year"], m["month"]) == (2027 + i // 12, 1 + i % 12), "worker calendar")
        key = (m["year"], m["month"])
        people = by_month.get(key, {})
        require(people.keys() == panel.keys(), "missing person month")

        def total(index, k):
            return fsum(rows[index][k] * rows[0]["people"] for rows in people.values()) / 1e6

        equal(
            "seller receipts",
            m["seller_collected_m"] - m["seller_inputs_m"] - m["seller_fees_m"],
            m["seller_net_fx_m"] - m["seller_shortfall_m"],
        )
        equal(
            "export payroll conversion", m["export_payroll_iqd_m"], m["export_payroll_exchange_m"] * rate
        )
        equal("transition support posting", total(2, "paid_iqd") / rate, m["worker_bridge_m"])
        equal(
            "earlier rights",
            (total(2, "wage_right_paid_iqd") + total(2, "contract_paid_iqd")) / rate,
            m["worker_rights_m"],
        )
        equal("personal cash sale", total(3, "sold_usd"), m["personal_conversion_m"])
        equal("dealer receipt", total(3, "sold_usd"), m["personal_fx_sold_m"])
        equal("sample payroll", total(0, "domestic_earned_iqd") / rate, m["worker_payroll_m"])
        require(
            m["worker_payroll_m"] <= m["private_earnings_m"] + 1e-6
            and m["worker_cash_m"] <= m["worker_liquidity_m"] + 1e-6,
            "unfunded worker payment",
        )
        equal(
            "funded transfers",
            m["worker_cash_m"],
            m["worker_bridge_m"] + m["worker_rights_m"] + m["personal_conversion_m"],
        )
        equal(
            "export split", m["seller_net_fx_m"], m["export_payroll_exchange_m"] + m["seller_other_fx_m"]
        )
        equal(
            "gain split",
            m["net_gain_m"],
            sum(
                m["gain_" + k + "_m"]
                for k in ("common", "workers", "public", "replacement", "unassigned")
            ),
        )
        equal("prior common payout", m["gain_dividend_paid_m"], prior_gain)
        prior_gain = m["gain_common_m"]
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
            "partition of deliveries",
            m["family_issue_m"],
            m["shared_delivery_m"] + m["elective_delivery_m"],
        )
        expected_share = {
            "minimum": 0,
            "balanced": m["whole_additional_m"] * m["net_hours_share"],
            "all": m["family_issue_m"],
        }[rule["share_basis"]]
        equal("allocation rule", m["shared_delivery_m"], expected_share)
        require(
            0 <= m["net_hours_share"] <= 1
            and 0 <= m["whole_additional_m"] <= m["family_issue_m"] + 1e-5,
            "unsupported production share",
        )
        common = next(iter(people.values()))[1]
        population = population_by_month[key]
        equal(
            "growth per resident",
            common["growth_iqd"] * population / (rate * 1e6),
            m["shared_delivery_m"],
        )
        equal(
            "gain per resident",
            common["gain_dividend_iqd"] * population / (rate * 1e6),
            m["gain_dividend_paid_m"],
        )
        for person, (w, p, s, f) in people.items():
            c = panel[person]
            prior = last.get(person)
            identity = (*key, w["group"])
            require(identity in statements, "missing household statement")
            statement = statements[identity]
            equal("current basket", p["base_iqd"] + p["care_iqd"], statement["current_issue_iqd"])
            equal("common share", p["common_iqd"], p["base_iqd"] + p["growth_iqd"])
            equal("additional orders", p["optional_iqd"] + p["growth_iqd"], statement["family_iqd"])
            require(min(p["growth_iqd"], p["optional_iqd"]) >= -1e-5, "overspent additional delivery")
            equal("pension posted", p["pension_iqd"], s["pension_paid_iqd"])
            equal("personal exchange rate", f["rate"], rate)
            election = rule["fx_sales"].get("%d-%02d" % key, {}).get(person)
            expected = exchange(
                f["opening_usd"],
                c["foreign_wage_usd"] * rule["fx_factor"],
                c["remittance_usd"] * rule["fx_factor"],
                c["convert_share"],
                rate,
                elected=election,
            )
            for field in ("foreign_wage_usd", "remittance_usd", "requested_usd"):
                equal("personal receipt or election", f[field], expected[field])
            equal("opening IQD", p["opening_iqd"], prior[1]["closing_iqd"] if prior else 0)
            equal("opening personal FX", f["opening_usd"], prior[3]["closing_usd"] if prior else 0)
            equal("carry support", s["opening_claim_iqd"], prior[2]["outstanding_iqd"] if prior else 0)
            equal("carry payroll", w["prior_unpaid_iqd"], prior[0]["unpaid_iqd"] if prior else 0)
            equal(
                "carry pension", s["prior_pension_iqd"], prior[2]["pension_unpaid_iqd"] if prior else 0
            )
            equal("pension entitlement", s["pension_due_iqd"], s["prior_pension_iqd"] + c["pension_iqd"])
            equal("pension credit", s["pension_due_iqd"], p["pension_iqd"] + s["pension_unpaid_iqd"])
            for field, credit in (
                ("opening_wages_iqd", "wage_right_paid_iqd"),
                ("opening_contract_iqd", "contract_paid_iqd"),
            ):
                opening = c[
                    "opening_wages_iqd" if field == "opening_wages_iqd" else "contract_right_iqd"
                ]
                equal(
                    "rights survive", s[field], prior[2][field] - prior[2][credit] if prior else opening
                )
            equal("prior rights", p["rights_iqd"], s["wage_right_paid_iqd"] + s["contract_paid_iqd"])
            equal("balance of time", w["chosen_h"], w["original_h"] + w["released_h"])
            equal("paid hours", w["paid_h"], w["original_h"] + w["training_h"] + w["transfer_h"])
            if w["released_h"]:
                require(
                    w["notice_month"] < w["first_change"] and w["realised_task_share"] > 0,
                    "displacement before notice or operation",
                )
            equal(
                "unpaid wage",
                w["contracted_real_iqd"] * p["national_price"] + w["prior_unpaid_iqd"],
                w["domestic_earned_iqd"] + w["unpaid_iqd"],
            )
            equal("paid wage", w["domestic_earned_iqd"], p["domestic_earned_iqd"])
            equal("one conversion", f["sold_usd"] * rate, p["converted_iqd"])
            equal("FX credited", p["converted_iqd"], f["converted_iqd"])
            equal(
                "resident USD",
                f["closing_usd"],
                f["opening_usd"] + f["foreign_wage_usd"] + f["remittance_usd"] - f["sold_usd"],
            )
            require(
                -1e-7 <= f["sold_usd"] <= f["requested_usd"] + 1e-7 and f["closing_usd"] >= -1e-7,
                "invalid FX draw",
            )
            require(
                min(
                    p["closing_iqd"],
                    s["outstanding_iqd"],
                    s["pension_unpaid_iqd"],
                    w["unpaid_iqd"],
                    p["transition_iqd"],
                    p["ordinary_spent_iqd"],
                    p["distribution_iqd"] - p["gain_dividend_iqd"],
                )
                >= -1e-5,
                "invalid resident funds",
            )
            equal("transition credit", p["transition_iqd"], s["paid_iqd"])
            equal("taper terms", s["taper"], rule["taper"])
            equal("national price", p["national_price"], m["retail_price"])
            protected = p["base_iqd"] + p["care_iqd"] + p["service_real_iqd"] * p["local_price"]
            equal("physical budget gap", p["gap_iqd"], max(0, p["need_iqd"] - protected))
            equal("basic cover", p["covered_share"], min(1, protected / p["need_iqd"]))
            equal(
                "usable share", p["delivered_real_iqd"], (protected + p["growth_iqd"]) / p["local_price"]
            )
            if w["first_change"] is not None:
                reference = (
                    prior[1]["reference_real_iqd"]
                    if prior[0]["first_change"]
                    else prior[1]["delivered_real_iqd"]
                )
                equal("pre-change standard", p["reference_real_iqd"], reference)
            saved = max(0, p["delivered_real_iqd"] - p["reference_real_iqd"]) * p["local_price"]
            loss = w["loss_real_iqd"] * p["national_price"]
            floor = max(0, p["gap_iqd"] - w["contracted_real_iqd"] * p["national_price"])
            equal("expected bridge", s["due_iqd"], min(loss, max(floor, loss - saved * rule["taper"])))
            equal(
                "carry unpaid bridge",
                s["opening_claim_iqd"] + s["due_iqd"],
                s["paid_iqd"] + s["outstanding_iqd"],
            )
            require(
                -1e-6 <= s["due_iqd"] <= w["loss_real_iqd"] * p["national_price"] + 1e-6,
                "invalid bridge",
            )
            for k in (
                "base_iqd",
                "growth_iqd",
                "common_iqd",
                "optional_iqd",
                "distribution_iqd",
                "gain_dividend_iqd",
            ):
                equal("equal share", p[k], common[k])
            equal(
                "delivered IQD",
                p["settled_orders_iqd"],
                p["common_iqd"] + p["care_iqd"] + p["optional_iqd"],
            )
            equal(
                "individual wallet",
                p["closing_iqd"] + p["ordinary_spent_iqd"],
                sum(
                    p[k + "_iqd"]
                    for k in (
                        "opening",
                        "domestic_earned",
                        "transition",
                        "converted",
                        "pension",
                        "rights",
                        "distribution",
                    )
                ),
            )
            p["missing_goods"] = goods[identity]
            p["financial_coverage"] = (
                p["covered_share"] >= 1 - 1e-9 and p["missed_iqd"] < 1e-5 and not p["missing_goods"]
            )
            p["physical_access"] = "short" if not p["financial_coverage"] else "unverified"
            last[person] = (w, p, s, f)
