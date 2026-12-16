"""Monthly counterparty ledger, accruals, debt and external settlement. All money USD million."""

from collections import Counter
from math import fsum
from types import SimpleNamespace

from inputs.transition import require


def treasury(d, state, case, plan, f, *, appropriation=None, receivable=0, secured_due=0):
    """Advance only treasury and bank stocks. A trial on a copy can price funded shifts before hiring."""
    p, g = d.p, d.g
    debt, old, fx, buffer = state["debt"], state["arrears"], state["fx"], state["buffer"]
    oil = g["oil"] * case["oil"] * case["remittance"] / 12
    revenue = (g["revenue"] - g["oil"]) / 12 + oil + f["tax"] / 12
    facility = plan.get("facility")
    if facility:
        revenue -= facility["tax_saved_m"] / 12
    projects = plan.get("projects", {})
    revenue += projects.get("levy", 0) / 12
    interest = debt * state["rate"] / 12
    obligations = (g["expense"] - g["interest"]) / 12 + interest
    obligations += (projects.get("public_buy", 0) + projects.get("public_fee", 0)) / 12
    if facility:
        # External proceeds pay the extra grid invoice directly. Debt service
        # competes with other obligations for treasury cash and domestic credit.
        obligations += (facility["infra_interest_m"] + facility["infra_paid_m"]) / 12
    if "service_plan" in state:
        approval = state["service_plan"]
        obligations += approval["service_order_m"] - approval["cancelled_m"]
    if appropriation is not None:
        # The integrated case supplies collected receipts and approved purchases.
        # Reuse the same debt, credit, bank liquidity and contingency constraints.
        oil, revenue, obligations = appropriation
    gap = obligations - revenue
    due = debt * 0.06 / 12
    # Bank funding is finite. Existing deposits and wholesale funding are scenario inputs.
    bank_open = state["bank_cash"]
    advance = max(0, plan["purchases"] * p["credit_fraction"] - plan.get("working_tied", 0)) / 12
    repayment = state["maturing"] / 12
    bank_in = p["bank_inflow_m"] + min(60, state["prior_payments"] * 0.05)
    losses = d.credit * p["annual_bank_loss"] / 12 + f["impairment"] / 12
    losses *= 1 - min(0.3, state["prior_finance"] * 0.0004)
    room = bank_open + bank_in + repayment - losses - advance
    require(room >= -1e-7, "insufficient bank funding for approved projects")
    cap = p["choice"]["sovereign_cap_m"] if facility else p["bank_net_limit_m"]
    if facility:
        room += (facility["bank_paid_m"] - facility["bank_new_m"]) / 12
        require(room >= -1e-7, "term loan exceeds available bank funds")
    if "projects" in plan:
        projects = plan["projects"]
        room += (projects["principal"] - projects["loan"]) / 12
        require(room >= -1e-7, "commercial credit exceeds funding")
    # A delayed oil remittance is already a recorded receivable. The bank
    # recovers last month's secured advance when that remittance settles.
    # Only spare bank funds and the newly assigned receivable can bridge
    # a residual shortfall after regular credit and contingency balances.
    require(0 <= secured_due <= min(debt, oil) + 1e-7 and receivable >= 0,
            "unfunded remittance advance")
    liquid = max(0, room + secured_due)
    ordinary = min(liquid if cap is None else cap / 12, liquid,
                   max(secured_due - debt, gap + old + secured_due))
    need = max(0, gap + old + secured_due - ordinary - buffer)
    secured = min(need, receivable, max(0, liquid - ordinary))
    net = ordinary + secured - secured_due
    # A windfall can retire principal early. Save any excess after debt and
    # arrears are cleared, keeping gross borrowing and debt nonnegative.
    due = max(due, -ordinary) + secured_due
    deposit = max(0, net - (gap + old))
    state["bank_cash"] = max(0, room - net)
    draw = min(buffer, max(0, gap + old - net))
    unpaid = max(0, gap + old - net - draw)
    state.update(debt=debt + net, arrears=unpaid, buffer=buffer - draw + deposit)
    return SimpleNamespace(
        deposit=deposit,
        buffer=buffer,
        debt=debt,
        old=old,
        fx=fx,
        oil=oil,
        revenue=revenue,
        interest=interest,
        obligations=obligations,
        gap=gap,
        due=due,
        bank_open=bank_open,
        advance=advance,
        repayment=repayment,
        bank_in=bank_in,
        losses=losses,
        net=net,
        secured=secured,
        draw=draw,
        unpaid=unpaid,
    )


def accounts(d, state, case, city, plan, f, ai, pop, job_delta, relief, month, food_loss):
    a = d.a["imf"]
    p = d.p
    g = d.g
    bop = a["bop_bn"]
    annual = 1000 / 12
    entries = {}
    balances = Counter()

    def pay(label, payer, payee, amount):
        require(label not in entries and amount >= -1e-7, "invalid posting " + label)
        entries[label] = (payer, payee, amount)
        balances[payer] -= amount
        balances[payee] += amount

    local = p["kri_local_revenue_m"] / 12
    cash = treasury(d, state, case, plan, f)
    pay("term funding", "depositors", "banks", cash.bank_in)
    pay("loss provision", "banks", "loss reserve", cash.losses)
    pay("oil receipts", "firms", "central", cash.oil)
    chain = plan.get("chain", {})
    pay("tax", "firms", "central", (g["tax"] + f["tax"] - chain.get("tax_m", 0)) / 12)
    pay("non-tax", "firms", "central", g["other"] / 12)
    pay(
        "revenue rounding",
        "firms",
        "central",
        (g["revenue"] - g["oil"] - g["tax"] - g["other"]) / 12,
    )
    pay("KRI own income", "firms", "KRI", local)
    pay("refinancing and draw", "banks", "central", cash.due + cash.net)
    pay("principal", "central", "banks", cash.due)
    pay("interest", "central", "banks", cash.interest)
    pay("contingency draw", "contingency", "central", cash.draw)
    if cash.deposit:
        pay("contingency deposit", "central", "contingency", cash.deposit)
    for label in ("salary", "pensions", "transfers"):
        amount = g[label] / 12
        if label == "transfers" and p.get("transfer_cash_share", 1) < 1:
            outside = amount * (1 - p["transfer_cash_share"])
            pay(
                "transfers outside household coverage",
                "central",
                "unclassified recipients",
                outside,
            )
            amount -= outside
        pay(label, "central", "households", amount)
    pay(
        "expense rounding",
        "central",
        "firms",
        (
            g["expense"]
            - sum(
                g[k]
                for k in ("salary", "pensions", "transfers", "services", "investment", "interest")
            )
        )
        / 12,
    )
    # The R2 integrated cost already contains rail, host and district. Carve it out once.
    rail = city["rail_capital_usd"] / 12e6
    renewal = city.get("rail_renewal_usd", 0) / 12e6 if not d.historical else 0
    municipal = city["integrated_public_cash_usd"] / 12e6 - rail - renewal
    pay("Baghdad service", "central", "firms", municipal)
    pay("rail capital", "central", "firms", rail)
    if renewal:
        pay("rail renewal", "central", "firms", renewal)
    ordinary = (g["investment"] - p["annual_ceiling_m"]) / 12 - rail - renewal
    approvals = state.get("service_plan")
    if approvals:
        ordinary -= approvals["cancelled_m"]
    delayed = max(0, cash.unpaid - cash.old)
    settled = max(0, cash.old - cash.unpaid)
    # Capital vendors wait first. Report any remaining inability to pay service providers.
    service_gap = max(0, delayed - ordinary)
    services = g["services"] / 12 - municipal
    if approvals:
        services += approvals["service_order_m"]
    maintenance = services * p["maintenance_share"]
    # If even core services exhaust cash, report the unpayable balance explicitly.
    core_gap = max(0, service_gap - services)
    service_gap = min(service_gap, services)
    if core_gap:
        raise ValueError(
            f"unpayable protected obligations in {case['year']}-{month:02d}, USD {core_gap:.3f}m beyond the supported stress range"
        )
    missed_maintenance = max(0, service_gap - (services - maintenance))
    paid_services = max(0, services - maintenance - service_gap)
    pay("maintenance", "central", "firms", maintenance - missed_maintenance)
    for key, weight in [("KRI", d.kri), ("governorates", 1 - d.kri)]:
        transfer = paid_services * weight
        pay(key + " transfer", "central", key, transfer)
        pay(key + " essential services", key, "firms", transfer + (local if key == "KRI" else 0))
    for label in ("training", "overlap", "protection", "capital", "legacy"):
        pay(label, "central", "households" if label == "protection" else "firms", plan[label] / 12)
    # Contract instalments are appropriated monthly. Blocked payments clear in December.
    instalment = plan["contract"] / 12
    escrow = instalment if month in state["blocked"] else 0
    release = f["held"] if month == 12 else 0
    pay("paid service contracts", "central", "firms", instalment - escrow)
    pay("contract hold", "central", "supplier escrow", escrow)
    pay("delayed settlement", "supplier escrow", "firms", release)
    pay("renewal contributions", "firms", "replacement fund", f["renewal_deposit"] / 12)
    pay("renewal purchases", "replacement fund", "firms", plan["renewal"] / 12)
    pay("reserve deposit", "firms", "operating reserves", (f["reserve"] - f["held"]) / 12 + release)
    pay("reserve use", "operating reserves", "firms", f["draw"] / 12)
    pay("other existing capital", "central", "firms", max(0, ordinary - delayed))
    pay("prior arrears", "central", "firms", settled)
    # Working capital is a loan, never a sale. Loan persists until the cohort expires.
    prior = state["loans"]
    state["loans"] = prior + cash.advance - cash.repayment
    credit_interest = f["credit_service"] / 12
    pay("new credit", "banks", "firms", cash.advance)
    pay("credit repayment", "firms", "banks", cash.repayment)
    pay("credit interest", "firms", "banks", credit_interest)
    facility = plan.get("facility")
    funded_fx = 0
    if facility:
        from engine.capital import payments
        from engine.link import post

        funded_fx = payments(facility, pay) + post(plan, pay)
    projects = plan.get("projects")
    if projects:
        # All firms consolidate here. Domestic sales are within existing demand.
        if projects.get("integrated"):
            # Convert liquid savings once at launch. Equity purchases are not current income.
            if month == 1:
                pay("plant subscriptions", "household reserves", "firms", projects["paid_in"])
                pay("task capital", "household reserves", "task reserve", projects["seed"])
            pay("equipment funding", "task reserve", "firms", projects["task_cost"] / 12)
            pay("retained task receipts", "firms", "task reserve", projects["provision"] / 12)
            pay("temporary protection", "firms", "households", projects["compensation"] / 12)
            pay("task distributions", "firms", "households", projects["task_return"] / 12)
            if projects.get("public_fee"):
                pay("public task service", "central", "task reserve", projects["public_fee"] / 12)
            if projects.get("purchase"):
                pay("investor levy", "households", "central", projects["levy"] / 12)
                pay("resident equity", "central", "household reserves", projects["public_buy"] / 12)
                pay("employee equity", "households", "household reserves", projects["employee_buy"] / 12)
        else:
            pay("plant subscriptions", "owner capital", "firms", projects["paid_in"] / 12)
        pay("plant lending", "banks", "firms", projects["loan"] / 12)
        pay("plant principal", "firms", "banks", projects["principal"] / 12)
        pay("plant interest", "firms", "banks", projects["interest"] / 12)
        pay("plant distributions", "firms", "households",
            (projects["dividend"] - projects.get("task_return", 0)) / 12)
    wage_delta = (job_delta + ai["wages"]) * p["wage_usd_y"] / 12e6
    earned = (d.private_income + d.income * (pop - 1)) / 12 + wage_delta
    earned += plan.get("wage_premium", 0) / 12
    earned -= (projects or {}).get("shorter_pay", 0) / 12
    other_earnings = earned - chain.get("wages_m", 0) / 12
    require(
        other_earnings >= -1e-7,
        "modelled income cannot support fixed public transfers and contracted wages",
    )
    pay("private earnings", "firms", "households", other_earnings)
    shop_worker = facility.get("worker_distribution_m", 0) if facility else 0
    pay("employee distribution", "firms", "households", (f["worker"] - shop_worker) / 12)
    pay("citizen distribution", "firms", "households", f["citizen"] / 12)
    # The household survey and national-accounts boundaries differ. Keep a separate bridge.
    survey = d.spending * pop / 12 - relief / 12
    # Spending cannot be financed by an unnamed counterparty.
    detail = {}
    if "wallets" in state:
        gap_before, saving, hh_gap, deposit, closing, moved = state["wallets"].settle(
            month, balances["households"], survey, projects
        )
        sale = (projects or {}).get("purchase", 0) / 12
        require(abs(state["hh_savings"] - saving + deposit + sale - closing) < 1e-6, "household reserves")
        state["hh_savings"] = closing
        pay("household savings deposit", "households", "household reserves", deposit)
        detail = {"savings_deposit_m": deposit, "redirected_m": moved, "cash_target_m": survey}
    else:
        gap_before = max(0, survey - balances["households"])
        saving = min(gap_before, state["hh_savings"])
        state["hh_savings"] -= saving
        hh_gap = gap_before - saving
    pay("prior household savings", "household reserves", "households", saving)
    pay("household purchases", "households", "firms", survey - hh_gap)
    pay(
        "domestic AI costs", "firms", "digital providers", (ai["cost"] - ai["fx"] - ai["levy"]) / 12
    )
    pay("AI equipment provision", "firms", "host renewal fund", ai["levy"] / 12)
    pay(
        "AI equipment replacement", "host renewal fund", "firms", ai["renewal"] if month == 1 else 0
    )
    legacy_replaced = (p["annual_ceiling_m"] - plan["legacy"]) * p["legacy_import_share"]
    if not d.historical:
        legacy_replaced += (rail + renewal) * 12 * p["legacy_import_share"]
    added_fx = plan["imports"] - legacy_replaced + f["operating_fx"] + ai["fx"]
    added_fx += city.get("rail_imports_usd", 0) / 1e6
    if projects:
        added_fx += projects["imports"]
    if approvals:
        # Imports for cancelled tenders are avoided. Only current paid additions require imports.
        extra_paid = max(0, approvals["service_order_m"] - service_gap)
        service_fx = (
            extra_paid * p["service_import_share"]
            - approvals["cancelled_m"] * p["legacy_import_share"]
        )
        added_fx += 12 * service_fx
        old_services = state.get("service_arrears", 0)
        cleared = min(old_services, settled)
        state["service_arrears"] = old_services + service_gap - cleared
        require(-1e-6 <= state["service_arrears"] <= cash.unpaid + 1e-6, "service arrears")
        detail.update(
            approvals,
            service_paid_m=g["services"] / 12 + approvals["service_order_m"] - service_gap,
            extra_paid_m=extra_paid,
            service_fx_change_m=service_fx,
            old_services_settled_m=cleared,
            service_arrears_m=state["service_arrears"],
        )
    food_fx = food_loss * 320 / 1e6 - f["food_saved_t"] * 320 / 12e6
    if "national" in p:
        equipment = plan["equipment"]
        added_fx -= f["substitution"] + equipment["saved_m"]
    imports = (
        (ai["renewal"] if month == 1 else 0)
        + (bop["goods_imports"] + bop["services_imports"]) * annual
        + added_fx / 12
        + food_fx
    )
    exports = (bop["crude"] * case["oil"] + bop["other"] + bop["services"]) * annual + f[
        "visitor_exports"
    ] / 12
    if projects:
        exports += projects["exports"] / 12
    other = (bop["primary"] + bop["secondary"]) * annual
    denied = 0
    if "national" in p:
        # Protect already ordered plant, its spares, computing, extra food and
        # service inputs. Only ordinary final imports can be turned away here.
        exports += f["digital_exports"] / 12
        available_fx = cash.fx + exports + other + funded_fx
        protected = (
            (plan["imports"] + f["operating_fx"] + ai["fx"] + city["rail_imports_usd"]/1e6) / 12
            + (ai["renewal"] if month == 1 else 0) + max(0, food_fx)
            + detail["service_paid_m"] * p["service_import_share"]
            + equipment["payment_m"] / 12
        )
        require(protected <= min(available_fx, imports) + 1e-6,
                f"unfunded protected imports in {case['year']}-{month:02d}")
        denied = max(0, imports - available_fx)
        detail.update(import_orders_m=imports, denied_m=denied, protected_m=protected,
                      substitution_m=f["substitution"]/12, digital_exports_m=f["digital_exports"]/12,
                      oil_price=case["oil_price"], oil_volume=case["oil_volume"])
        imports -= denied
    pay("export receipts", "external", "firms", exports)
    pay("imports", "firms", "external", imports)
    pay("other international income", "external", "firms", other)
    # Unfinanced FX is reported as required trade credit, never as negative reserves.
    external = state["external_gap"]
    available = cash.fx + exports + other - imports - external + funded_fx
    state.update(fx=max(0, available), external_gap=max(0, -available))
    # Supply-use in constant scenario dollars. Base statistical discrepancy stays explicit.
    base = a["gdp_bn"] * annual
    gross_invest = base * a["investment_share"]
    public = base * a["public_consumption_share"]
    private = base * a["consumption_share"] - public
    base_trade = (
        bop["crude"]
        + bop["other"]
        + bop["services"]
        - bop["goods_imports"]
        - bop["services_imports"]
    ) * annual
    discrepancy = base - private - public - gross_invest - base_trade
    ai_output = ai["output"] * p["wage_usd_y"] / 12e6
    # Actual household demand and delayed public work lower contemporaneous use.
    if facility and not p["choice"]["survey_feedback"]:
        # Do not infer a macro demand shock from differences in survey coverage.
        hh_gap_in_output = 0
    else:
        hh_gap_in_output = hh_gap
    contraction = hh_gap_in_output + delayed - settled
    private += ai_output - hh_gap_in_output
    gross_invest -= delayed - settled
    va = (
        base
        + (case["oil"] - 1) * bop["crude"] * annual
        + (f["visitor_exports"] - added_fx) / 12
        - food_fx
        + ai_output
        - contraction
        - (ai["renewal"] if month == 1 else 0)
    )
    if approvals:
        # Existing cash convention: late delivery enters use on settlement, never backfills
        # missed current service. Clear old service bills before old capital bills.
        current = approvals["service_order_m"] - service_gap + cleared
        reduction = approvals["cancelled_m"] - approvals["service_order_m"]
        public += current
        gross_invest -= current + reduction
        va -= reduction
    if "national" in p:
        # A rejected final import removes equal amounts from supply and use.
        private -= denied + equipment["saved_m"] / 12
        require(private >= 0, "rationing exceeds ordinary private demand")
        va += (f["digital_exports"] - equipment["saved_m"]) / 12
    if facility:
        # Additional capital is final investment. Sales of servicing to firms are intermediate.
        additions = (
            plan["enterprise"] + plan["renewal"] + plan["extra_grid"] + chain.get("capital_m", 0)
        ) / 12
        gross_invest += additions
        va += additions
    if projects:
        # The administration service is a current purchase. Equity changes hands
        # without creating any new plant or output.
        public += projects.get("public_fee", 0) / 12
        va += projects.get("public_fee", 0) / 12
        gross_invest += projects["investment"] / 12
        va += (projects["investment"] + projects["exports"]) / 12
    # No sale, wage, transfer or tax is added again as GDP.
    households = balances["households"]
    stats = {
        "oil_m": cash.oil,
        "revenue_m": cash.revenue,
        "obligations_m": cash.obligations,
        "interest_m": cash.interest,
        "salary_m": g["salary"] / 12,
        "pensions_m": g["pensions"] / 12,
        "transfers_m": g["transfers"] / 12,
        "services_m": paid_services,
        "service_gap_m": service_gap,
        "maintenance_m": maintenance - missed_maintenance,
        "kri_own_m": local,
        "gross_borrowing_m": cash.due + cash.net,
        "principal_m": cash.due,
        "debt_m": state["debt"],
        "arrears_m": cash.unpaid,
        "delayed_m": delayed,
        "arrears_paid_m": settled,
        "contingency_m": state["buffer"],
        "financing_m": cash.gap,
        "fx_gap_m": state["external_gap"],
        "reserves_m": state["fx"],
        "imports_m": imports,
        "exports_m": exports,
        "goods_and_services_va_m": va,
        "private_use_m": private,
        "public_use_m": public,
        "investment_m": gross_invest,
        "consumption_bridge_m": private - survey,
        "statistical_m": discrepancy,
        "credit_m": state["loans"] + d.credit,
        "working_credit_m": state["loans"],
        "new_credit_m": cash.advance,
        "repaid_credit_m": cash.repayment,
        "credit_interest_m": credit_interest,
        "household_cash_change_m": households,
        "household_gap_m": hh_gap,
        "firm_cash_change_m": balances["firms"],
        "bank_net_m": balances["banks"],
        "bank_open_m": cash.bank_open,
        "bank_funding_m": cash.bank_in,
        "bank_loss_m": cash.losses,
        "bank_cash_m": state["bank_cash"],
        "bank_residual": cash.bank_open
        + cash.bank_in
        + cash.repayment
        - cash.losses
        - cash.advance
        - cash.net
        - state["bank_cash"],
        "unmet_survey_m": gap_before,
        "savings_draw_m": saving,
        "savings_m": state["hh_savings"],
        "actual_purchases_m": survey - hh_gap,
        "contract_paid_m": instalment - escrow + release,
        "contract_held_m": escrow,
        "supplier_receivable_m": state["receivable"] + escrow - release,
        "cash_residual": fsum(balances.values()),
        "government_residual": balances["central"],
        "debt_residual": state["debt"]
        - cash.debt
        + cash.unpaid
        - cash.old
        + cash.draw
        - cash.gap
        - cash.deposit,
        "credit_residual": state["loans"] - prior - cash.advance + cash.repayment,
        "fx_residual": state["fx"]
        - cash.fx
        + imports
        - exports
        - other
        - state["external_gap"]
        + external,
        "goods_residual": va + imports - private - public - gross_invest - exports - discrepancy,
    }
    if facility:
        stats["bank_residual"] += (facility["bank_paid_m"] - facility["bank_new_m"]) / 12
        stats["fx_residual"] -= funded_fx
        for lender in ("bank", "foreign"):
            opening = facility[lender + "_opening_m"]
            change = facility[lender + "_closing_m"] - opening
            stats[lender + "_term_m"] = opening + month * change / 12
        stats["credit_m"] += stats["bank_term_m"]
        stats.update(
            project_fx_m=funded_fx,
            grid_principal_m=facility["infra_paid_m"] / 12,
            grid_interest_m=facility["infra_interest_m"] / 12,
            grid_debt_m=facility["infra_opening_m"]
            + (facility["infra_closing_m"] - facility["infra_opening_m"]) * month / 12,
            additional_grid_m=plan["extra_grid"] / 12,
            project_currency_close_m=facility["held_open_m"]
            + (facility["held_close_m"] - facility["held_open_m"]) * month / 12,
            national_capital_fx_m=facility["national_fx_m"] / 12,
            direct_capital_fx_m=facility["direct_fx_m"] / 12,
            owner_capital_fx_m=facility["held_used_m"] / 12,
            chain_wages_m=chain.get("wages_m", 0) / 12,
            chain_capital_m=chain.get("capital_m", 0) / 12,
            enterprise_m=plan["enterprise"] / 12,
            enterprise_loans_m=(facility["bank_new_m"] + facility["foreign_new_m"]) / 12,
        )
    if projects:
        stats["bank_residual"] += (projects["principal"] - projects["loan"]) / 12
        stats["credit_m"] += projects["debt_open"] + (
            projects["debt"] - projects["debt_open"]
        ) * month / 12
    stats.update(detail)
    state["receivable"] = stats["supplier_receivable_m"]
    require(
        abs(stats["bank_residual"]) < 1e-6 and state["receivable"] >= -1e-6, "financing mismatch"
    )
    return stats, entries
