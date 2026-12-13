"""Replace displaced uses. Close government, external, goods, power and household stocks."""

from inputs.transition import require


def previous(env):
    return {
        "debt": env.open_debt,
        "arrears": 0.0,
        "deposits": env.open_buffer,
        "foreign": env.open_fx,
        "base_fx": env.open_fx,
        "programme_debt": 0.0,
        "fund": 0.0,
    }


def account(a, n, state, prior, *, trace):
    year = a["year"]
    base = a["base"]
    # Equal service through the year. Variable settlement follows the dates at which
    # inherited capital invoices could be paid, with trade receivables shown separately.
    current = n["upkeep_m"] + n["training_m"] + n["service_m"] + n["retired_m"]
    cap = n["capital_m"] - n["redirected_m"]
    private = min(n["net_use_m"], n["contribution_m"]) + n["household_imports_m"]
    delta = cap + current + private - n["imports_m"]
    tax = n["tax_m"]
    revenue = base["revenue"] + tax
    cash_change = tax + n["redirected_m"] + n["draw_m"] - n["spend_m"]
    external_change = n["draw_m"] - n["loan_service_m"] - n["imports_m"]
    loan_change = n["draw_m"] + n["interest_m"] - n["loan_service_m"]
    deposit_change = n["deposit_m"] - n["retired_m"]
    require(
        abs(prior["programme_debt"] + loan_change - n["debt_m"]) < 1e-6,
        "loan settlement",
    )
    require(
        abs(prior["fund"] + deposit_change - n["fund_m"]) < 1e-6, "disposal settlement"
    )
    prior.update(programme_debt=n["debt_m"], fund=n["fund_m"])
    opening = state["treasury"]
    state["treasury"] += cash_change
    state["external"] += external_change
    end_fx = base["reserves"] - base["external_gap"] + state["external"]
    total_debt = base["debt"] + n["debt_m"]
    n.update(
        va_m=base["va"] + delta,
        change_va_m=delta,
        total_debt_m=total_debt,
        revenue_m=revenue,
        national_imports_m=base["fx"] + n["imports_m"],
        reserves_m=max(0, end_fx),
        external_gap_m=max(0, -end_fx),
        old_arrears_m=base["arrears"],
        programme_arrears_m=max(0, -state["treasury"]),
        treasury_m=max(0, state["treasury"]),
        programme_savings_m=n["contribution_m"] - private,
        household_purchases_m=base["actual_spending"] + private,
        lost_consumption_m=n["household_imports_m"] - private,
        reference_access_pct=100 * a["inherited"],
        budget_room_m=a["headroom"],
        household_income_m=a["base_m"] + n["contribution_m"],
        salaries_m=sum(m["salary_m"] for m in a["months"]),
        pensions_m=sum(m["pensions_m"] for m in a["months"]),
    )
    require(
        n["household_purchases_m"] >= 0 and n["programme_savings_m"] >= -1e-7,
        "infeasible household ledger",
    )
    n["purchase_change_m"] = private
    n["domestic_purchase_loss_m"] = n["lost_consumption_m"]
    n["fiscal_gap_m"] = n["programme_arrears_m"]
    # A protection deposit is a transfer to an independent escrow, not
    # production. Its subsequent payments do not reduce ordinary firm income.
    release = n.get("bridge_paid_m", 0) + n.get("bridge_return_m", 0)
    escrow = n.get("bridge_deposit_m", 0) - release
    firm = delta - n["contribution_m"] - tax + release
    n["firm_change_m"] = firm
    n["firm_cash_change_m"] = sum(m["firm_cash_change_m"] for m in a["months"]) + firm
    require(
        abs(
            cash_change
            + deposit_change
            + escrow
            + n["programme_savings_m"]
            + firm
            - external_change
        )
        < 1e-6,
        "counterparty mismatch",
    )
    log = []
    # Transactions for a particular plan enter the same dated books as the inherited amounts.
    receivable = 0.0
    for i, (m, released) in enumerate(zip(a["months"], a["releases"], strict=True)):
        f = released / a["headroom"] if a["headroom"] > 1e-7 else 1 / 12
        elapsed = (i + 1) / 12
        paid = (
            sum(a["releases"][: i + 1]) / a["headroom"]
            if a["headroom"] > 1e-7
            else elapsed
        )
        redirected = n["redirected_m"] * f
        require(redirected <= released + 1e-6, "double-used capital")
        debt = m["debt_m"] + n["debt_m"] - loan_change * (1 - paid)
        pot = opening + cash_change * paid
        fiscal = max(0, pot)
        arrears = m["arrears_m"] + max(0, -pot)
        deposit = m["contingency_m"] + fiscal
        amount = m["obligations_m"] + f * (
            n["spend_m"] - n["loan_service_m"] + n["interest_m"] - n["redirected_m"]
        )
        received = m["revenue_m"] + tax * f
        gap = (
            received
            + debt
            - prior["debt"]
            + arrears
            - prior["arrears"]
            - amount
            - deposit
            + prior["deposits"]
        )
        fx = (
            m["reserves_m"]
            - m["fx_gap_m"]
            + state["external"]
            - external_change * (1 - paid)
        )
        net_fx = fx - prior["foreign"]
        # The base external account includes transfers and existing four-firm capital flows.
        other = (
            m["reserves_m"]
            - m["fx_gap_m"]
            - prior["base_fx"]
            - m["exports_m"]
            + m["imports_m"]
        )
        imports = m["imports_m"] + n["imports_m"] * f
        bop = (
            m["exports_m"]
            + other
            - imports
            + (n["draw_m"] - n["loan_service_m"]) * f
            - net_fx
        )
        investment = m["investment_m"] + cap * f
        consumption = m["private_use_m"] + private * f
        public = m["public_use_m"] + current * f
        va = m["goods_and_services_va_m"] + delta * f
        goods = (
            va
            - consumption
            - investment
            - public
            - m["exports_m"]
            + imports
            - m["statistical_m"]
        )
        prior.update(
            debt=debt,
            arrears=arrears,
            deposits=deposit,
            foreign=fx,
            base_fx=m["reserves_m"] - m["fx_gap_m"],
        )
        grid = m["served_gwh"] - n["diverted_gwh"] / 12
        stranded = m["unserved_gwh"] + n["diverted_gwh"] / 12
        other_water = m["withdrawn_mm3"] - n["diverted_mm3"] / 12
        energy = (
            grid
            + n["power_gwh"] / 12
            + n["unused_gwh"] / 12
            - m["served_gwh"]
            - n["solar_gwh"] / 12
        )
        require(
            max(abs(gap), abs(bop), abs(goods), abs(energy)) < 1e-6,
            "unbalanced national ledger",
        )
        require(
            grid >= -1e-6
            and other_water + 1e-6 >= m["farm_mm3"] - m["reused_mm3"]
            and imports >= 0,
            "resource floor",
        )
        receivable += (1 / 12 - f) * (n["upkeep_m"] + n["service_m"])
        require(receivable < 1e-6, "unfunded supplier advance")
        if trace:
            log.append(
                {
                    "year": year,
                    "month": i + 1,
                    "collateral_m": released,
                    "redirected_m": redirected,
                    "revenue_m": received,
                    "obligations_m": amount,
                    "draw_m": n["draw_m"] * f,
                    "service_payment_m": n["loan_service_m"] * f,
                    "debt_m": debt,
                    "arrears_m": arrears,
                    "deposits_m": deposit,
                    "fx_m": max(0, fx),
                    "external_gap_m": max(0, -fx),
                    "imports_m": imports,
                    "exports_m": m["exports_m"],
                    "other_external_m": other,
                    "firm_cash_change_m": m["firm_cash_change_m"] + firm * f,
                    "firm_change_m": firm * f,
                    "retirement_cash_m": deposit_change * f,
                    **(
                        {"escrow_change_m": escrow * f}
                        if "bridge_deposit_m" in n
                        else {}
                    ),
                    "treasury_change_m": cash_change * f,
                    "household_change_m": n["contribution_m"] * f,
                    "household_purchases_m": m["actual_purchases_m"] + private * f,
                    "household_savings_m": n["programme_savings_m"] * f,
                    "supplier_receivable_m": receivable,
                    "public_m": public,
                    "private_m": consumption,
                    "investment_m": investment,
                    "statistical_m": m["statistical_m"],
                    "va_m": va,
                    "existing_served_gwh": grid,
                    "interrupted_gwh": stranded,
                    "pilot_and_service_gwh": n["power_gwh"] / 12,
                    "new_generation_gwh": n["solar_gwh"] / 12,
                    "curtailed_new_gwh": n["unused_gwh"] / 12,
                    "existing_water_mm3": other_water,
                    "pilot_and_service_mm3": n["water_mm3"] / 12,
                    "total_withdrawal_mm3": m["withdrawn_mm3"],
                    "rail_gwh": m["rail_gwh"],
                    "pressure_m": max(abs(gap), abs(bop), abs(goods)),
                }
            )
    require(
        abs(receivable) < 1e-6 and abs(prior["foreign"] - end_fx) < 1e-5,
        "unsettled month",
    )
    return log
