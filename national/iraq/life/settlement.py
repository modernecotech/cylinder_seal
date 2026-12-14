"""One cash and supply account for the Iraq comparison.

The construction and buyer catalogues quote annual capacity in 2024 USD bn.
Only settled monthly orders (USD m, fixed IQD conversion) enter those stocks.
"""

from collections import Counter
from copy import copy
from dataclasses import dataclass
from math import fsum

from finance import treasury
from inputs.transition import require
from .accounts import START_USE, USE_IMPORTS, trajectory
from .catalogue import N, OPEN, check, mix
from .households import Residents, living_test
from .trade import progress
from .ventures import Portfolio

MONTH = 1000 / 12  # annual bn -> monthly million


@dataclass(frozen=True)
class Policy:
    monthly_iqd: int = 100000
    choice_iqd: int = 20000
    imports: str = "transition"
    oil_share: float = 0.95
    remittance_lag: int = 1
    sales_tax: float = 0.15
    export_tax: float = 0.35
    stop_year: int = 2051
    collection: float = 1
    default_year: int = 2027
    staff: float = 1
    care_share: float = 0.05
    care_cost_iqd: int = 25000
    supplement_iqd: int = 0

    def __post_init__(self):
        for field in ("monthly_iqd", "choice_iqd", "care_cost_iqd", "supplement_iqd"):
            check(getattr(self, field), field, 0, 1e9, integer=True)
        for field in ("oil_share", "sales_tax", "export_tax", "collection", "staff"):
            check(getattr(self, field), field, 0, 1)
        check(self.care_share, "care share", 0, 0.5)
        check(self.remittance_lag, "remittance lag", 0, 1, integer=True)
        check(self.default_year, "default year", 2027, 2051, integer=True)
        check(self.stop_year, "stop year", 2027, 2051, integer=True)
        require(self.imports in ("transition", "strict"), "unknown import policy")


class Settlement:
    def __init__(self, p, policy, proposals, plants, ventures=None):
        self.portfolio = None if ventures is None else Portfolio(ventures)
        self.p, self.policy = p, policy
        self.strict = policy.imports == "strict"
        require(
            not (self.strict and any(x.get("imported") for x in plants)),
            "strict case needs qualified domestic processing inputs",
        )
        self.stream = trajectory(p, proposals, plants, settlement=self)
        self.years = [next(self.stream)]
        self.wallets = {}
        self.oil_due = self.tax_due = self.unpaid = self.venture_tax = 0
        self.arrears = Counter()
        self.firm_cash = self.export_levy = 0
        self.previous_sales = START_USE * 0.69 * MONTH
        self.first_deficit = None

    def open(self, data, state, case, people):
        """Reserve real resources before issuing any new programme order."""
        self.state, self.case, self.people = state, case, people
        d = self.data = copy(data)
        d.p = data.p | {
            "choice": data.p["choice"] | {"sovereign_cap_m": data.p["bank_net_limit_m"]}
        }
        self.t = t = case["year"] - OPEN.year
        p, rule = self.p, self.policy
        # Illustrative, mutually exclusive group, drawn from the middle group.
        d.p["cohorts"] = {k: v.copy() for k, v in data.p["cohorts"].items()}
        d.p["cohorts"]["Other households"][0] -= rule.care_share
        d.p["cohorts"]["Care or disability example"][0] = rule.care_share
        if t == 1:
            state["fx"] = p.fx * 1000
        require(
            abs(state["fx"] / 1000 - self.years[-1][0]["closing_fx_bn"]) < 1e-6,
            "opening foreign balance",
        )
        path = mix(OPEN.oil, p.oil, max(0, (t - p.hold) / (N - p.hold)))
        if p.halt or case["year"] >= rule.stop_year:
            path = 0
        volume = case["oil_volume"] * path / OPEN.oil
        self.oil = OPEN.oil * volume * case["oil_price"]
        self.collection = rule.collection if case["year"] >= rule.default_year else 1
        self.legacy = 0 if self.strict else OPEN.x * (1 - progress(t)) * self.collection
        power = d.p["national"]["oil_linked_power_share"]
        case["supply_factor"] *= (1 - power * (1 - volume)) / (1 - power * (1 - case["oil_volume"]))
        case.update(oil_volume=volume, oil=self.oil / OPEN.oil)
        # Only the unencumbered opening pool backs imported parts. A machine
        # cannot be commissioned on the strength of its own forecast sales.
        room = state["fx"] + (0.92 * self.oil + 0.72 * self.legacy) * 1000
        case["spares_available"] = not self.strict and room >= 3000
        if not case["spares_available"]:
            case["ai"] = 0
            state["equipment"]["capacity"] = 0
        self.ceiling = d.p["annual_ceiling_m"]
        # Protect existing services and household support first. Freeze intake
        # if earlier suppliers remain unpaid. No borrowing to start new assets.
        continuing = sum(d.g[k] for k in ("salary", "pensions", "transfers", "services"))
        available = (
            self.oil * 920 * rule.oil_share
            + 12 * (self.tax_due + self.export_levy)
            + self.venture_tax
            - continuing
        )
        available -= state["debt"] * state["rate"] + state["arrears"]
        # Pay for the same service authorisation that the ledger will settle.
        self.services(self.people / d.a["census"]["people"])
        available -= max(0, self.service * 12 - d.g["services"])
        d.p["annual_ceiling_m"] = min(self.ceiling, max(0, available))
        return d

    def services(self, pop):
        d = self.data
        base = d.g["services"] / 12
        target = base * pop
        rule = d.p["service_rule"]
        addition = min(
            rule["cap"] * (d.g["investment"] - self.ceiling) / 12,
            max(0, target - base) * rule["cover"],
        )
        self.service = base + addition
        self.service_target = target

    def equipment(self, equipment):
        if not self.case["spares_available"]:
            missed = equipment["imported"]
            equipment.update(imported=0, delivered=equipment["domestic"], unmet=missed)
            # An unavailable import earns no saving or household charge.
            equipment["payment_m"] -= missed * equipment["rival_usd"] / 1e6
            rate = self.data.p["national"]["equipment"]["renewal_share"]
            equipment["renewal_m"] = equipment["payment_m"] * rate
            equipment["running_m"] = equipment["payment_m"] * (1 - rate)
            equipment["saved_m"] = (
                equipment["domestic"]
                * (
                    self.data.p["national"]["equipment"]["base_usd"]
                    - self.data.p["national"]["equipment"]["improved_usd"]
                )
                / 1e6
            )
        else:
            equipment["unmet"] = 0

    def settle(self, plan, flows, ai, physics, groups, job_delta):
        self.plan, self.f, self.ai = plan, flows, ai
        self.physics, self.job_delta = physics, job_delta
        self.residents = Residents(self.data, self.people, groups, self.wallets, self.policy)
        self.months = []
        # Resume the planner only when this year's bids and service capacities
        # are known. It calls clear(), then commissions only paid investment.
        self.years.append(next(self.stream))
        self.wallets = self.residents.close()

    def clear(self, plant, trade, flows, supplier):
        """Settle 12 months before advancing any construction or export queue."""
        t, p = self.t, self.p
        # Conditional utilisation screen for producers without metered inputs.
        # The detailed programme has its own dispatch, so do not apply it twice.
        uptime = (
            fsum(
                min(m["served_gwh"] / m["load_gwh"], m["process_water_ratio"]) for m in self.physics
            )
            / 12
        )
        self.plant = plant * MONTH * uptime
        self.supplier = supplier * MONTH
        self.export_upkeep = sum(
            0.05 * trade.products[k]["capital"] * v["capacity_bn"] for k, v in flows.items()
        )
        self.upkeep = (0.07 * (plant + 0.92 * self.oil) + self.export_upkeep) * MONTH
        # Only paid orders qualify for renewal. Uncollected deliveries still
        # consume their inputs and selling costs. Bound the loss by liquid FX.
        cost = sum(
            v["fees_bn"] + v["sold_bn"] * (trade.products[k]["inputs"] + 0.08)
            for k, v in flows.items()
        )
        loss = cost - self.collection * sum(v["sold_bn"] for v in flows.values())
        # A default consumes working cash and FX. Suspend further shipments
        # before spending cash already reserved for existing obligations.
        risk = max(0, min(self.state["fx"], self.firm_cash) - 3000) / 1000
        shipped = 0 if self.strict else min(uptime, risk / loss) if loss > 0 else uptime
        for k, v in flows.items():
            delivered = v["sold_bn"] * shipped
            v["blocked_by_inputs_bn"] = v["sold_bn"] - delivered
            v["fees_bn"] *= shipped
            v["uncollected_bn"] = delivered * (1 - self.collection)
            v["delivered_bn"] = delivered
            v["sold_bn"] = delivered * self.collection
            v["repeat_bn"] = min(v["repeat_bn"], v["sold_bn"])
            v["new_bn"] = v["sold_bn"] - v["repeat_bn"]
            v["inputs_bn"] = delivered * (trade.products[k]["inputs"] + 0.08)
            v["net_bn"] = v["sold_bn"] - v["inputs_bn"] - v["fees_bn"]
            trade.previous[k] = v["sold_bn"]
        self.programme_exports = (self.f["visitor_exports"] + self.f["digital_exports"]) / 12
        self.exports = (self.legacy + fsum(v["sold_bn"] for v in flows.values())) * MONTH
        self.inputs = (0.28 * self.legacy + fsum(v["inputs_bn"] for v in flows.values())) * MONTH
        self.fees = fsum(v["fees_bn"] for v in flows.values()) * MONTH
        self.parent_sales = {k: v["sold_bn"] * MONTH * 1e6 for k, v in flows.items()}
        for month, physics in enumerate(self.physics, 1):
            self.months.append(self.month(month, physics))

        def annual(k):
            return fsum(m[k] for m, _ in self.months) / 1000

        investment = annual("investment_m")
        programme = annual("programme_capital_m")
        development = annual("venture_capital_m")
        additional = annual("venture_exports_m")
        foreign = annual("venture_foreign_m")
        return dict(
            annual_real_gdp_bn=annual("goods_and_services_va_m"),
            annual_real_consumption_bn=annual("private_use_m") + annual("public_use_m"),
            public_bn=annual("public_use_m"),
            inventory_bn=0,
            opening_adjustment_bn=0,
            investment_bn=investment,
            programme_capital_bn=programme,
            upkeep_bn=self.upkeep / MONTH,
            renewal_paid_bn=min(max(0, investment - programme - development), self.upkeep / MONTH),
            protected_use_bn=START_USE
            * self.people
            / (OPEN.pop * 1e6)
            * (1 + p.floorGain / 100) ** t,
            exports_bn=annual("exports_m") - self.oil,
            legacy_bn=self.legacy,
            oil_bn=self.oil,
            programme_exports_bn=self.programme_exports / MONTH,
            inputs_bn=self.inputs / MONTH,
            venture_exports_bn=additional,
            venture_foreign_bn=foreign,
            venture_tax_bn=annual("venture_tax_paid_m"),
            venture_capital_bn=development,
            venture_trial_bn=annual("venture_trial_m"),
            venture_research_bn=annual("venture_research_m"),
            venture_creators_bn=annual("venture_creator_paid_m"),
            fees_bn=self.fees / MONTH + foreign,
            net_exports_bn=(self.exports + self.programme_exports - self.inputs - self.fees) / MONTH
            + additional
            - foreign,
            imports_bn=annual("imports_m"),
            trade_bn=annual("exports_m") - annual("imports_m"),
            capital_imports_bn=annual("capital_imports_m"),
            use_imports_bn=annual("use_imports_m"),
            closing_fx_bn=self.state["fx"] / 1000,
            supplier_bn=supplier,
            replaced_bn=annual("replaced_m"),
            domestic_capacity_bn=self.plant / MONTH,
            utilisation_limit=uptime,
            treasury_oil_bn=annual("oil_m"),
            guarantee_bn=annual("guarantee_m"),
            living_gap_bn=annual("living_gap_m"),
            denied_bn=annual("denied_m"),
            uncollected_bn=sum(v["uncollected_bn"] for v in flows.values()),
        )

    def budget(self, pay, month):
        """Post collected receipts, continuing obligations and a distinct income floor."""
        d, s, rule = self.data, self.state, self.policy
        g, f, plan = d.g, self.f, self.plan
        gross = self.oil * MONTH
        due = gross * 0.92 * rule.oil_share
        receipt = self.oil_due if rule.remittance_lag else due
        pay("reserve oil proceeds", "firms", "oil payable", due)
        pay("oil receipts", "oil payable", "central", receipt)
        self.oil_due += due - receipt
        # Collect tax on net sales after a provision for export plant wear.
        exported = max(0, self.exports - self.inputs - self.fees - self.export_upkeep * MONTH)
        levy = exported * rule.export_tax + f["tax"] / 12
        self.export_levy = levy
        pay("export and programme tax", "firms", "central", levy)
        pay("domestic sales tax", "tax payable", "central", self.tax_due)
        if self.venture_tax:
            pay("venture export tax", "tax payable", "central", self.venture_tax)
        tax = self.tax_due + levy + self.venture_tax
        revenue = receipt + tax
        interest = s["debt"] * s["rate"] / 12
        bills = dict(
            interest=interest,
            services=self.service,
            pensions=g["pensions"] / 12,
            transfers=g["transfers"] / 12,
            salary=g["salary"] / 12,
        )
        committed = {
            k: plan[k] / 12 for k in ("capital", "training", "overlap", "protection", "contract")
        }
        obligations = sum(bills.values()) + sum(committed.values())
        entitlement = self.residents.entitlement
        recurring = max(0, tax - obligations - s["arrears"])
        room = max(0, revenue - obligations - s["arrears"])
        credit = min(room, entitlement)
        # Missed instalments survive as separate claims. Paying an old claim
        # raises wallet cash but cannot retroactively repair a failed month.
        catchup = min(self.unpaid, room - credit)
        self.unpaid += entitlement - credit - catchup
        if entitlement - credit > 1e-7 and self.first_deficit is None:
            self.first_deficit = f"{self.case['year']}-{month:02}"
        cash = treasury(
            d,
            s,
            self.case,
            plan,
            f,
            appropriation=(receipt, revenue, obligations + credit + catchup),
        )
        pay("term funding", "depositors", "banks", cash.bank_in)
        pay("loss provision", "banks", "loss reserve", cash.losses)
        pay("refinancing and draw", "banks", "central", cash.due + cash.net)
        pay("principal", "central", "banks", cash.due)
        pay("contingency draw", "contingency", "central", cash.draw)
        pay("contingency deposit", "central", "contingency", cash.deposit)
        pay("guaranteed IQD", "central", "households", credit)
        pay("prior guarantee", "central", "households", catchup)
        for k, value in committed.items():
            pay(k, "central", "households" if k == "protection" else "firms", value)
        available = sum(bills.values()) + cash.old - cash.unpaid
        require(available >= -1e-6, "unfunded programme commitments")
        paid, prior = {}, {}
        recipients = dict(interest="banks", services="firms")
        for k, bill in bills.items():
            paid[k] = min(bill, max(0, available))
            available -= paid[k]
            pay(k, "central", recipients.get(k, "households"), paid[k])
        for k, bill in bills.items():
            prior[k] = min(max(0, available), self.arrears[k])
            available -= prior[k]
            self.arrears[k] += bill - paid[k] - prior[k]
            pay("prior " + k, "central", recipients.get(k, "households"), prior[k])
        require(abs(sum(self.arrears.values()) - cash.unpaid) < 1e-6, "unpaid commitments")
        pay("new credit", "banks", "firms", cash.advance)
        pay("credit repayment", "firms", "banks", cash.repayment)
        pay("credit interest", "firms", "banks", f["credit_service"] / 12)
        s["loans"] += cash.advance - cash.repayment
        history = sum(prior[k] for k in ("salary", "pensions", "transfers"))
        return cash, dict(
            crude_m=gross,
            oil_cost_m=gross * 0.08,
            oil_due_m=self.oil_due,
            oil_m=receipt,
            oil_allocated_m=due,
            oil_retained_m=gross * 0.92 - due,
            tax_m=tax,
            venture_tax_paid_m=self.venture_tax,
            revenue_m=revenue,
            obligations_m=cash.obligations,
            interest_m=paid["interest"],
            salary_m=paid["salary"],
            salary_gap_m=bills["salary"] - paid["salary"],
            pensions_m=paid["pensions"],
            transfers_m=paid["transfers"],
            service_target_m=self.service_target,
            service_paid_m=paid["services"],
            services_m=paid["services"],
            service_gap_m=self.service - paid["services"],
            service_order_m=self.service - g["services"] / 12,
            cancelled_m=0,
            extra_paid_m=max(0, paid["services"] - g["services"] / 12),
            service_arrears_m=self.arrears["services"],
            old_services_settled_m=prior["services"],
            prior_support_m=history + catchup,
            financing_m=cash.gap,
            guarantee_due_m=entitlement,
            guarantee_m=credit,
            guarantee_gap_m=entitlement - credit,
            recurring_room_m=recurring,
            guarantee_arrears_m=self.unpaid,
            guarantee_catchup_m=catchup,
            debt_m=s["debt"],
            arrears_m=cash.unpaid,
            delayed_m=max(0, cash.unpaid - cash.old),
            arrears_paid_m=sum(prior.values()),
            contingency_m=s["buffer"],
            principal_m=cash.due,
            gross_borrowing_m=cash.due + cash.net,
            credit_m=s["loans"] + d.credit,
            bank_cash_m=s["bank_cash"],
            bank_open_m=cash.bank_open,
            bank_funding_m=cash.bank_in,
            bank_loss_m=cash.losses,
            new_credit_m=cash.advance,
            repaid_credit_m=cash.repayment,
            working_credit_m=s["loans"],
            debt_residual=s["debt"]
            - cash.debt
            + cash.unpaid
            - cash.old
            + cash.draw
            - cash.gap
            - cash.deposit,
            bank_residual=cash.bank_open
            + cash.bank_in
            + cash.repayment
            - cash.losses
            - cash.advance
            - cash.net
            - s["bank_cash"],
        )

    def month(self, month, physics):
        d, s, plan, f, ai = self.data, self.state, self.plan, self.f, self.ai
        rule, p = self.policy, self.p
        ledger, balances = {}, Counter()

        def pay(item, source, target, amount):
            require(item not in ledger and amount >= -1e-7, "invalid payment " + item)
            ledger[item] = (source, target, amount)
            balances[source] -= amount
            balances[target] += amount

        loans = s["loans"]
        opening_wallet = sum(h["balance_m"] for h in self.residents.groups)
        exports = self.oil * MONTH + self.exports + self.programme_exports
        pay("export receipts", "external", "firms", exports)
        cash, r = self.budget(pay, month)
        pay("renewal contributions", "firms", "replacement fund", f["renewal_deposit"] / 12)
        pay("renewal purchases", "replacement fund", "firms", plan["renewal"] / 12)
        pay("reserve deposit", "firms", "operating reserves", f["reserve"] / 12)
        pay("reserve use", "operating reserves", "firms", f["draw"] / 12)
        pay("AI equipment provision", "firms", "host renewal fund", ai["levy"] / 12)
        pay("AI equipment replacement", "host renewal fund", "firms", ai["renewal"] / 12)
        pay(
            "domestic AI costs",
            "firms",
            "digital providers",
            (ai["cost"] - ai["fx"] - ai["levy"]) / 12,
        )
        pay("citizen distribution", "firms", "households", f["citizen"] / 12)
        pay("employee distribution", "firms", "households", f["worker"] / 12)

        # Reserve contracted imports before clearing household and capital bids.
        capital = (plan["capital"] + plan["renewal"] + ai["renewal"]) / 12
        machinery = (plan["imports"] + ai["renewal"]) / 12
        operations = (ai["fx"] + f["operating_fx"]) / 12
        equipment = plan["equipment"]
        equipment_fx = equipment["imported"] * equipment["rival_usd"] / 12e6
        external_cost = r["oil_cost_m"] + self.inputs + self.fees
        protected = external_cost + machinery + operations + equipment_fx
        available = s["fx"] + exports - protected
        # Do not consume later months' input contracts on the first order.
        available -= max(0, protected - exports) * (12 - month)
        require(available >= -1e-6, "unfunded production inputs")
        service_order = r["services_m"] * d.p["service_import_share"]
        service_fx = 0 if self.strict else min(service_order, max(0, available))
        available -= service_fx
        accepted = min(self.service_target, r["services_m"]) * rule.staff
        accepted *= service_fx / service_order if service_order else 1
        direct = (
            accepted
            * physics["essential_ratio"]
            * (1 - physics["water_short_mm3"] / physics["water_need_mm3"])
            * min(d.a["household"]["water_connection"], d.a["household"]["grid_connection"])
        )
        public = (
            r["services_m"]
            + r["salary_m"]
            + (plan["contract"] + plan["training"] + plan["overlap"]) / 12
        )
        # Administration is produced by public staff. Domestic programme work
        # and provider purchases compete with other uses of fitted plant.
        local = self.plant - (capital - machinery) - (public - r["salary_m"] - service_fx)
        require(local >= -1e-6, "insufficient plant for contracted work")
        pay("export costs", "firms", "external", external_cost)
        pay("programme machinery", "firms", "external", machinery)
        pay("provider imports", "firms", "external", operations + equipment_fx + service_fx)
        # Wage offers use prior sales and collected foreign income. The
        # consolidated producer cannot distribute an unsupported wage bill.
        private = max(
            0,
            self.previous_sales * 0.32
            + max(0, self.exports - self.fees - self.inputs) * 0.25
            + (self.job_delta + ai["wages"]) * d.p["wage_usd_y"] / 12e6,
        )
        earned = min(private, max(0, self.firm_cash + balances["firms"]))
        pay("private earnings", "firms", "households", earned)
        support = (
            r["pensions_m"] + r["transfers_m"] + r["prior_support_m"] + plan["protection"] / 12
        )
        creators = self.portfolio.pay_creators(pay) if self.portfolio else 0
        requests = self.residents.orders(
            creators + earned + r["salary_m"] + f["worker"] / 12,
            support,
            r["guarantee_m"],
            f["citizen"] / 12,
        )
        demand = sum(requests)
        # Imported finished needs are bounded by orders, never by an automatic
        # share of surplus FX. Domestic capacity substitutes only where installed.
        scale = 1 - (1 - self.t / N) ** p.early
        replacement = min(self.supplier, max(0, USE_IMPORTS - p.domestic / 100) * demand * scale)
        repair = min(f["substitution"] / 12, max(0, demand * USE_IMPORTS - replacement))
        imported_need = max(equipment_fx, demand * USE_IMPORTS - replacement - repair)
        home = min(max(0, local), max(0, demand - imported_need))
        ordinary = max(0, imported_need - equipment_fx)
        cleared = 0 if self.strict else min(ordinary, max(0, available))
        denied = ordinary - cleared + service_order - service_fx
        missing = equipment["unmet"] * equipment["rival_usd"] / 12e6
        denied += missing
        purchases = min(demand, home + cleared + equipment_fx)
        pay("household purchases", "households", "firms", purchases)
        pay("household imports", "firms", "external", cleared)
        self.previous_sales = home
        self.tax_due = home * rule.sales_tax
        pay("sales tax withheld", "firms", "tax payable", self.tax_due)
        required, gap = self.residents.deliver(requests, purchases, direct)

        # Fund investment from actual retained sales. A domestic purchase
        # moves cash to builders, who return it to the consolidated producer
        # as receipts for construction. The imported share leaves the economy.
        remaining = max(0, local - home)
        kit = mix(0.5, p.kit / 100, scale)
        value = public + purchases + capital + exports - protected - service_fx - cleared
        rate = mix(0.139, p.invest / 100, min(1, self.t / 6))
        wanted = max(0, (rate * value - capital) / (1 - rate * (1 - kit)))
        funds = self.firm_cash + balances["firms"]
        other = max(0, min(wanted, remaining / (1 - kit), (available - cleared) / kit, funds))
        pay("capital order", "firms", "builders", other)
        pay("domestic construction", "builders", "firms", other * (1 - kit))
        pay("machinery imports", "builders", "external", other * kit)
        capital_fx = machinery + kit * other
        denied_kit = max(0, min(wanted, remaining / (1 - kit), funds) * kit - (available - cleared))
        denied += denied_kit
        use_fx = operations + service_fx + equipment_fx + cleared
        imports = use_fx + external_cost + capital_fx
        idle = remaining - other * (1 - kit)
        # Annual customer contracts settle in December. Neither speculative
        # proceeds nor vacant slots can displace existing household orders.
        orders = []
        if self.portfolio and month == 12:
            orders = self.portfolio.season(
                self.case["year"],
                pay,
                idle * 1e6,
                (self.firm_cash + balances["firms"]) * 1e6,
                (cash.fx + exports - imports) * 1e6,
                self.parent_sales,
                self.collection,
                rule.export_tax,
                ai["quality"] if self.case["spares_available"] else 0,
                self.strict,
            )

        def amount(*fields):
            return fsum(row[k + "_usd"] for row in orders for k in fields) / 1e6

        development = amount("development")
        running = amount("trial", "marketing", "production", "maintenance", "research")
        additional = amount("exports")
        foreign = amount("foreign")
        self.venture_tax = amount("tax")
        imports += foreign
        exports += additional
        s["fx"] = max(0, cash.fx + exports - imports)
        closing_wallet = sum(h["balance_m"] for h in self.residents.groups)
        require(
            abs(closing_wallet - opening_wallet - balances["households"]) < 1e-6,
            "wallet cash discrepancy",
        )
        s["hh_savings"] = closing_wallet
        investment = capital + other + development
        va = public + purchases + investment + exports - imports
        r.update(
            foreign_returns_m=0,
            exports_m=exports,
            imports_m=imports,
            reserves_m=s["fx"],
            opening_fx_m=cash.fx,
            fees_m=self.fees + foreign,
            venture_exports_m=additional,
            venture_foreign_m=foreign,
            venture_capital_m=development,
            venture_running_m=running,
            venture_trial_m=amount("trial"),
            venture_research_m=amount("research"),
            venture_creator_paid_m=creators,
            venture_creator_due_m=amount("creator"),
            venture_tax_due_m=self.venture_tax,
            venture_reserve_m=fsum(team.reserve for team in self.portfolio.teams.values()) / 1e6
            if self.portfolio
            else 0,
            imported_inputs_m=self.inputs,
            machinery_m=machinery,
            operating_imports_m=operations,
            equipment_imports_m=equipment_fx,
            capital_imports_m=capital_fx,
            use_imports_m=use_fx,
            household_imports_m=cleared,
            service_imports_m=service_fx,
            other_investment_m=other,
            investment_m=investment,
            programme_capital_m=capital,
            deferred_investment_m=wanted - other,
            denied_m=denied,
            protected_m=protected,
            import_orders_m=imports + denied,
            blocked_m=ordinary + service_order + missing if self.strict else 0,
            substitution_m=repair,
            replaced_m=replacement,
            digital_exports_m=f["digital_exports"] / 12,
            oil_volume=self.case["oil_volume"],
            oil_price=self.case["oil_price"],
            private_use_m=purchases,
            public_use_m=public,
            goods_and_services_va_m=va,
            domestic_capacity_m=self.plant,
            home_delivered_m=home,
            idle_m=idle - running - development,
            actual_purchases_m=purchases,
            unfilled_orders_m=demand - purchases,
            household_gap_m=self.residents.cash_short + demand - purchases,
            unmet_survey_m=self.residents.cash_short,
            savings_m=closing_wallet,
            savings_draw_m=max(0, opening_wallet - closing_wallet),
            household_cash_change_m=balances["households"],
            firm_cash_change_m=balances["firms"],
            required_m=required,
            living_gap_m=gap,
            direct_service_m=direct,
            missed_service_m=self.service_target - direct,
            contract_paid_m=plan["contract"] / 12,
            wage_short_m=private - earned,
            private_earnings_m=earned,
            cash_residual=fsum(balances.values()),
            government_residual=balances["central"],
            credit_residual=s["loans"] - loans - cash.advance + cash.repayment,
            goods_residual=va + imports - purchases - public - investment - exports,
            fx_residual=s["fx"] - cash.fx + imports - exports,
        )
        self.firm_cash += balances["firms"]
        require(self.firm_cash >= -1e-6, "producer liquidity exhausted")
        r["firm_cash_m"] = self.firm_cash
        return r, ledger

    def close(self, y, activities):
        if self.portfolio:
            self.portfolio.observe(activities, y["automation_bn"])
        # A commissioned processor reduces a specific foreign bill. Adjust
        # those invoices before posting. Never create a receipt for a saving.
        if y["local_input_saving_bn"]:
            old = {
                key: fsum(m[key] for m, _ in self.months)
                for key in ("capital_imports_m", "use_imports_m", "imported_inputs_m")
            }
            reductions = {
                "capital_imports_m": (
                    old["capital_imports_m"] - 1000 * y["capital_imports_bn"],
                    "machinery imports",
                ),
                "use_imports_m": (
                    old["use_imports_m"] - 1000 * y["use_imports_bn"],
                    "household imports",
                ),
                "imported_inputs_m": (
                    old["imported_inputs_m"] - 1000 * y["inputs_bn"],
                    "export costs",
                ),
            }
            bases = {
                label: sum(entries[label][2] for _, entries in self.months)
                for _, label in reductions.values()
            }
            released = 0
            for m, entries in self.months:
                saved = 0
                for key, (total, label) in reductions.items():
                    src, dest, amount = entries[label]
                    change = max(0, total) * amount / max(1e-9, bases[label])
                    require(change <= amount + 1e-7, "processor exceeded foreign invoice")
                    m[key] -= change
                    entries[label] = (src, dest, amount - change)
                    if key == "capital_imports_m":
                        m["local_capital_saving_m"] = change
                        src, dest, bill = entries["domestic construction"]
                        entries["domestic construction"] = (src, dest, bill + change)
                    elif key == "use_imports_m":
                        m["household_imports_m"] -= change
                    else:
                        m["protected_m"] -= change
                    saved += change
                returns = saved * y["foreign_returns_bn"] / y["local_input_saving_bn"]
                m["imports_m"] -= saved
                m["import_orders_m"] -= saved
                m["goods_and_services_va_m"] += saved
                m["opening_fx_m"] += released
                released += saved - returns
                m["reserves_m"] += released
                m["firm_cash_m"] += released
                m["foreign_returns_m"] = returns
                m["firm_cash_change_m"] += saved - returns
                entries["foreign returns"] = ("firms", "external", returns)
            self.state["fx"] += released
            self.firm_cash += released
        y.update(
            activity_queue_m=sum(v["capacity_queue_m"] for v in activities.values()),
            activity_unfunded_m=sum(v["unfunded_m"] for v in activities.values()),
        )

    def summary(self, summary, records, groups):
        living_test(
            summary,
            records,
            groups,
            self.policy,
            self.data.fx,
            self.data.p["national"]["annual_basket_usd_resident"],
        )
        summary.update(
            first_deficit=self.first_deficit,
            funded_extra_m=sum(r["extra_paid_m"] for r in records),
            deferred_programme_m=self.ceiling - self.data.p["annual_ceiling_m"],
            unallocated_programme_m=summary["legacy"],
        )
