"""Classify the selected constraint separately from physical use and actual cash."""

from inputs.transition import require


def explain(
    row,
    enterprise,
    public,
    expiry,
    fund,
    outside,
    power,
    risk,
    access,
    wage,
    rule,
    limits,
    cash,
):
    private = row["id"] == "workshop"
    wanted = (enterprise.proposed if private else public) + min(fund, expiry)
    reason = row["limit"]
    if reason == "selected procurement hold":
        reason = (
            "access threshold"
            if access
            else "income threshold"
            if wage
            else "arrears veto"
        )
        kind = "policy"
    elif power == 0:
        kind, reason = "resources", "workshop power"
    elif reason == "prior financing gap":
        kind, reason = "finance", "unpaid external claims"
    elif reason == "qualification":
        kind = "resources"
    elif reason in ("customer demand", "qualified road demand", "renewal shortfall"):
        kind = "economics"
    elif reason in ("fx", "reserve floor"):
        kind = "policy"
        reason = "import allocation" if reason == "fx" else reason
    elif reason in ("available currency", "owner working cash"):
        kind = "finance"
    elif reason == "credit":
        kind = "policy" if limits["credit"] < cash else "finance"
        reason = "credit ceiling" if kind == "policy" else "bank cash"
    elif reason not in ("request", "prior performance or continuity floor"):
        kind = "resources"
    elif private and enterprise.reason != "entry":
        reason = enterprise.reason
        kind = (
            "economics"
            if reason in ("customer demand", "negative workshop margin")
            else "finance"
        )
        if reason == "bank project funds" and enterprise.credit_bound:
            kind, reason = "policy", "credit ceiling"
    elif private and row["request_m"] < enterprise.proposed * power - 1e-6:
        kind, reason = "economics", "prior utilisation"
    elif power < 1 - 1e-7:
        kind, reason = "resources", "workshop power"
    elif row["id"] == "grid" and row["grid_offer_m"] + 1e-6 < rule["infra_m"]:
        kind, reason = "finance", "grid commitment exhausted"
    elif not private and risk < 1:
        kind, reason = "finance", "payment risk"
    elif row["delivered_m"] + 1e-6 < wanted:
        kind, reason = "finance", "supplier liquidity"
    else:
        kind, reason = "met", "order filled"
    short = max(0, wanted - row["delivered_m"])
    if short < 1e-6:
        kind, reason = "met", "order filled"
    require(
        kind in ("policy", "resources", "finance", "economics", "met"),
        "unclassified decision",
    )
    row.update(
        private_m=outside,
        proposed_m=wanted,
        unfilled_m=short,
        cause=kind,
        detail=reason,
        opening_renewal_m=fund,
        expiring_m=expiry,
        expected_unit_margin=enterprise.margin if private else 0,
        access_veto=int(access),
        wage_veto=int(wage),
        payment_exposure=1 - risk if not private else 0,
    )
