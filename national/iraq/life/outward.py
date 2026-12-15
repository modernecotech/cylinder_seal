"""Iraqi equity stakes abroad, bought from free cash at December close.

Flows here use USD millions. A stake is a financial asset at cost. Only cash
remitted to Iraq is available for spending. Neither entry is Iraqi production.
"""

from math import fsum

from inputs.transition import require
from .catalogue import check


def validate(rule):
    if rule is None:
        return
    fields = {"share", "cover_months", "lag_years", "net_yield"}
    require(isinstance(rule, dict) and rule.keys() == fields, "invalid outward investment terms")
    check(rule["share"], "overseas allocation", 0, 1)
    check(rule["cover_months"], "foreign cash cover", 1, 36)
    check(rule["lag_years"], "years before remittance", 1, 24, integer=True)
    check(rule["net_yield"], "cash yield after overseas costs", 0, 1)


def income(rule, year, history):
    """Never pay a return on this year's orders or uncommitted future projects."""
    mature = fsum(
        y.get("outward_purchase_bn", 0)
        for y, *_ in history
        if y["year"] + rule["lag_years"] <= year
    )
    return mature * 1000 * rule["net_yield"]


def close(book, y):
    """Only invest after domestic procurement, resident payments and loan service."""
    rule = book.policy.outward
    previous = book.years[-1][0]
    months = [m for m, _ in book.months]
    last, ledger = book.months[-1]
    floor = max(last["partnership_floor_m"], y["imports_bn"] * 1000 * rule["cover_months"] / 12)
    # A full year without industrial debt or unmet protected purchases.
    clear = all(
        m[field] <= 1e-6
        for m in months
        for field in (
            "bridge_open_m", "bridge_draw_m", "bridge_interest_arrears_m",
            "bridge_principal_arrears_m", "essential_gap_m", "real_shortage_m", "living_gap_m",
        )
    )
    ready = (
        clear
        and y["industrial_pipeline_bn"] <= 1e-9
        and any(prior.get("industrial_opened_bn", 0) > 0 for prior, *_ in book.years)
        and y["renewal_paid_bn"] + 1e-9 >= y["upkeep_bn"]
        and 0 < y["source_machines_orders_bn"] <= 2 * y["source_machines_bn"]
    )
    # Do not depend on newly received remittances to finance another stake.
    income_m = last["outward_income_m"]
    cash_room = min(
        previous.get("producer_cash_bn", 0) * 1000, book.firm_cash - income_m
    ) - y["upkeep_bn"] * 1000
    fx_room = book.state["fx"] - income_m - floor
    capacity = min(y["export_stock_bn"], y["repeat_sales_bn"]) * 1000 * rule["share"]
    paid = max(0, min(capacity, cash_room, fx_room)) if ready else 0
    ledger["equity investment abroad"] = ("firms", "external", paid)
    last["outward_purchase_m"] = paid
    last["firm_cash_change_m"] -= paid
    last["firm_cash_m"] -= paid
    last["reserves_m"] -= paid
    book.firm_cash -= paid
    book.state["fx"] -= paid
    y.update(
        closing_fx_bn=book.state["fx"] / 1000,
        outward_purchase_bn=paid / 1000,
        outward_income_bn=income_m / 1000,
        outward_stock_bn=previous.get("outward_stock_bn", 0) + paid / 1000,
        outward_floor_bn=floor / 1000,
        outward_ready=int(ready),
    )
