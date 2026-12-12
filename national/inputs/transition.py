"""Portable v1 balance and provenance checks for the national study (stdlib only)."""

from math import isclose, isfinite

CONTRACT = "iraq.transition/1"
RESIDUALS = (
    "cash",
    "government",
    "debt",
    "credit",
    "fx",
    "goods",
    "energy",
    "water",
    "materials",
    "workers",
    "population",
    "budget",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_inputs(sources, *profiles):
    for key, entry in sources.items():
        require(
            len(entry) == 5 and all(entry) and entry[2] in ("observed", "estimated", "assumed"),
            f"bad source {key}",
        )
    for p in profiles:
        require(p["contract"] == CONTRACT, "incompatible national profile")


def check(row):
    for k, v in row.items():
        if isinstance(v, (float, int)):
            require(isfinite(v), f"non-finite {k}")
    for key in RESIDUALS:
        require(abs(row[key + "_residual"]) < 1e-5, f"{key} imbalance in {row['year']}-{row['month']}")
    for k in (
        "reserves_m",
        "debt_m",
        "credit_m",
        "arrears_m",
        "employment",
        "unserved_gwh",
        "storage_loss_gwh",
        "water_short_mm3",
        "spill_mm3",
        "legacy_m",
        "stocks_t",
        "residual_waste_t",
    ):
        require(row[k] >= -1e-6, f"negative {k}")
    for total, parts in [
        ("load_gwh", ["served_gwh", "unserved_gwh"]),
        (
            "generation_gwh solar_gwh power_imports_gwh",
            ["network_loss_gwh", "storage_loss_gwh", "served_gwh", "curtailed_gwh"],
        ),
        ("water_need_mm3", ["water_short_mm3", "withdrawn_mm3", "reused_mm3"]),
        ("ceiling_m", ["capital_m", "training_m", "overlap_m", "protection_m", "legacy_m", "contract_m"]),
    ]:
        require(
            isclose(sum(row[k] for k in total.split()), sum(row.get(k, 0) if k == "contract_m" else row[k] for k in parts), abs_tol=1e-6),
            total + " use mismatch",
        )


def check_operator(row):
    """Reject service without resources or a real payer, even if the public ledger balances."""
    for k in ("activity", "resource_limit", "fee", "contract", "draw", "cash_cost",
              "tax", "renewal_deposit", "reserve", "worker", "citizen", "retained_profit",
              "opening_fund", "renewal_paid", "closing_fund", "opening_reserve", "closing_reserve"):
        require(isfinite(row[k]) and row[k] >= -1e-7, "invalid operator " + k)
    require(row["activity"] <= row["resource_limit"] + 1e-7 <= 1.000001, "unpowered output")
    require(row["draw"] <= row["opening_reserve"] + 1e-7, "reserve overdraft")
    require(row["renewal_paid"] <= row["opening_fund"] + 1e-7, "premature renewal")
    require(abs(row["opening_fund"] + row["renewal_deposit"] - row["renewal_paid"]
                - row["closing_fund"]) < 1e-6, "renewal balance")
    require(abs(row["opening_reserve"] + row["reserve"] - row["draw"]
                - row["closing_reserve"]) < 1e-6, "reserve balance")
    receipts = row["fee"] + row["contract"] + row["draw"]
    uses = sum(row[k] for k in ("cash_cost","tax","renewal_deposit","reserve",
                                "worker","citizen","retained_profit"))
    require(abs(receipts-uses) < 1e-6, "unfunded operator")
    if row["contract"] + row["draw"] > 1e-7:
        require(row["worker"]+row["citizen"] < 1e-7, "distribution from support")


def check_shortage(normal, outage):
    """Paired diagnostic with only network loss changed, on an active case."""
    for k in ("reliability", "ai_users", "employment", "nonfarm_sales", "access"):
        require(0 <= outage[k] < normal[k], "unresponsive to outage: " + k)
