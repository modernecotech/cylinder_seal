"""Monthly counterparty ledger, accruals, debt and external settlement. All money USD million."""

from collections import Counter
from math import fsum

from inputs.transition import require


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

    debt, old, fx, buffer = state["debt"], state["arrears"], state["fx"], state["buffer"]
    # Separate missing central lines from the small assumed KRI own-source supplement.
    local = p["kri_local_revenue_m"] / 12
    oil = g["oil"] * case["oil"] * case["remittance"] / 12
    revenue = (g["revenue"] - g["oil"]) / 12 + oil + f["tax"] / 12
    interest = debt * state["rate"] / 12
    obligations = (g["expense"] - g["interest"]) / 12 + interest
    gap = obligations - revenue
    due = debt * 0.06 / 12
    net = min(p["bank_net_limit_m"] / 12, max(-debt + due, gap + old))
    draw = min(buffer, max(0, gap + old - net))
    unpaid = max(0, gap + old - net - draw)
    state.update(debt=debt + net, arrears=unpaid, buffer=buffer - draw)
    pay("oil receipts", "firms", "central", oil)
    pay("tax", "firms", "central", (g["tax"] + f["tax"]) / 12)
    pay("non-tax", "firms", "central", g["other"] / 12)
    pay("revenue rounding", "firms", "central", (g["revenue"] - g["oil"] - g["tax"] - g["other"]) / 12)
    pay("KRI own income", "firms", "KRI", local)
    pay("refinancing and draw", "banks", "central", due + net)
    pay("principal", "central", "banks", due)
    pay("interest", "central", "banks", interest)
    pay("contingency draw", "contingency", "central", draw)
    for label in ("salary", "pensions", "transfers"):
        pay(label, "central", "households", g[label] / 12)
    pay(
        "expense rounding",
        "central",
        "firms",
        (
            g["expense"]
            - sum(
                g[k] for k in ("salary", "pensions", "transfers", "services", "investment", "interest")
            )
        )
        / 12,
    )
    # The R2 integrated cost already contains rail, host and district. Carve it out once.
    rail = city["rail_capital_usd"] / 12e6
    municipal = city["integrated_public_cash_usd"] / 12e6 - rail
    pay("Baghdad service", "central", "firms", municipal)
    pay("rail capital", "central", "firms", rail)
    ordinary = (g["investment"] - p["annual_ceiling_m"]) / 12 - rail
    delayed = max(0, unpaid - old)
    settled = max(0, old - unpaid)
    # Capital vendors wait first. Report any remaining inability to pay service providers.
    service_gap = max(0, delayed - ordinary)
    services = g["services"] / 12 - municipal
    maintenance = services * p["maintenance_share"]
    require(service_gap <= services, "continuity fails beyond service budget")
    missed_maintenance = max(0, service_gap - (services - maintenance))
    paid_services = max(0, services - maintenance - service_gap)
    pay("maintenance", "central", "firms", maintenance - missed_maintenance)
    for key, weight in [("KRI", d.kri), ("governorates", 1 - d.kri)]:
        transfer = paid_services * weight
        pay(key + " transfer", "central", key, transfer)
        pay(key + " essential services", key, "firms", transfer + (local if key == "KRI" else 0))
    for label in ("training", "overlap", "protection", "capital", "legacy"):
        pay(label, "central", "households" if label == "protection" else "firms", plan[label] / 12)
    pay("other existing capital", "central", "firms", max(0, ordinary - delayed))
    pay("prior arrears", "central", "firms", settled)
    # Working capital is a loan, never a sale. Loan persists until the cohort expires.
    prior = state["loans"]
    advance = plan["capital"] * p["credit_fraction"] / 12
    repayment = state["maturing"] / 12
    state["loans"] = prior + advance - repayment
    credit_interest = prior * p["credit_rate"] / 12
    pay("new credit", "banks", "firms", advance)
    pay("credit repayment", "firms", "banks", repayment)
    pay("credit interest", "firms", "banks", credit_interest)
    wage_delta = (job_delta + ai["wages"]) * p["wage_usd_y"] / 12e6
    earned = (d.private_income + d.income * (pop - 1)) / 12 + wage_delta
    pay("private earnings", "firms", "households", earned)
    pay("employee distribution", "firms", "households", f["worker"] / 12)
    pay("citizen distribution", "firms", "households", f["citizen"] / 12)
    # The household survey and national-accounts boundaries differ. Keep a separate bridge.
    survey = d.spending * pop / 12 - relief / 12
    pay("household purchases", "households", "firms", survey)
    # Survey deficit is an explicit funding requirement. Neither credit nor saving is assumed available.
    hh_gap = max(0, -balances["households"])
    pay("required household financing", "unidentified", "households", hh_gap)
    pay("domestic AI costs", "firms", "digital providers", (ai["cost"] - ai["fx"]) / 12)
    legacy_replaced = (p["annual_ceiling_m"] - plan["legacy"]) * p["legacy_import_share"]
    added_fx = plan["imports"] - legacy_replaced + f["operating_fx"] + ai["fx"]
    food_fx = food_loss * 320 / 1e6 - f["food_saved_t"] * 320 / 12e6
    imports = (bop["goods_imports"] + bop["services_imports"]) * annual + added_fx / 12 + food_fx
    exports = (bop["crude"] * case["oil"] + bop["other"] + bop["services"]) * annual + f[
        "visitor_exports"
    ] / 12
    other = (bop["primary"] + bop["secondary"]) * annual
    pay("export receipts", "external", "firms", exports)
    pay("imports", "firms", "external", imports)
    pay("other international income", "external", "firms", other)
    # Unfinanced FX is reported as required trade credit, never as negative reserves.
    external = state["external_gap"]
    available = fx + exports + other - imports - external
    state.update(fx=max(0, available), external_gap=max(0, -available))
    # Supply-use in constant scenario dollars. Base statistical discrepancy stays explicit.
    base = a["gdp_bn"] * annual
    gross_invest = base * a["investment_share"]
    public = base * a["public_consumption_share"]
    private = base * a["consumption_share"] - public
    base_trade = (
        bop["crude"] + bop["other"] + bop["services"] - bop["goods_imports"] - bop["services_imports"]
    ) * annual
    discrepancy = base - private - public - gross_invest - base_trade
    ai_output = ai["output"] * p["wage_usd_y"] / 12e6
    private += ai_output
    va = (
        base
        + (case["oil"] - 1) * bop["crude"] * annual
        + (f["visitor_exports"] - added_fx) / 12
        - food_fx
        + ai_output
    )
    # No sale, wage, transfer or tax is added again as GDP.
    households = balances["households"]
    stats = {
        "oil_m": oil,
        "revenue_m": revenue,
        "obligations_m": obligations,
        "interest_m": interest,
        "salary_m": g["salary"] / 12,
        "pensions_m": g["pensions"] / 12,
        "transfers_m": g["transfers"] / 12,
        "services_m": paid_services,
        "service_gap_m": service_gap,
        "maintenance_m": maintenance - missed_maintenance,
        "kri_own_m": local,
        "gross_borrowing_m": due + net,
        "principal_m": due,
        "debt_m": state["debt"],
        "arrears_m": unpaid,
        "delayed_m": delayed,
        "arrears_paid_m": settled,
        "contingency_m": state["buffer"],
        "financing_m": gap,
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
        "new_credit_m": advance,
        "repaid_credit_m": repayment,
        "credit_interest_m": credit_interest,
        "household_cash_change_m": households,
        "household_gap_m": hh_gap,
        "firm_cash_change_m": balances["firms"],
        "bank_net_m": balances["banks"],
        "cash_residual": fsum(balances.values()),
        "government_residual": balances["central"],
        "debt_residual": state["debt"] - debt + unpaid - old + draw - gap,
        "credit_residual": state["loans"] - prior - advance + repayment,
        "fx_residual": state["fx"] - fx + imports - exports - other - state["external_gap"] + external,
        "goods_residual": va + imports - private - public - gross_invest - exports - discrepancy,
    }
    return stats, entries
