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
        ("ceiling_m", ["capital_m", "training_m", "overlap_m", "protection_m", "legacy_m"]),
    ]:
        require(
            isclose(sum(row[k] for k in total.split()), sum(row[k] for k in parts), abs_tol=1e-6),
            total + " use mismatch",
        )
