"""Translate annual flows for readers after all real decisions have settled."""

SOURCE_YEAR = 2024
BASE_YEAR = 2026
INFLATION = 0.04  # Illustrative USD price growth, including the two-year bridge.


def factors(year):
    return {
        "constant_2024": 1.0,
        "constant_2026": (1 + INFLATION) ** (BASE_YEAR - SOURCE_YEAR),
        "nominal": (1 + INFLATION) ** (year - SOURCE_YEAR),
    }


# Only flows in the domestic model belong here. FX stocks, unit quantities,
# programme payments and physical-experiment claims have different meanings.
FLOWS = {
    "gdp_bn": "annual_real_gdp_bn",
    "consumption_bn": "annual_real_consumption_bn",
    "household_bn": "household_bn",
    "public_bn": "public_bn",
    "combined_per_resident_usd": "annual_combined_use_per_resident_usd",
    "household_per_resident_usd": "annual_household_use_per_resident_usd",
    "investment_bn": "investment_bn",
    "building_works_bn": "annual_building_works_bn",
    "inventories_bn": "inventory_bn",
    "opening_adjustment_bn": "opening_adjustment_bn",
    "non_crude_exports_bn": "exports_bn",
    "crude_exports_bn": "oil_bn",
    "after_inputs_and_selling_bn": "net_exports_bn",
    "imports_bn": "imports_bn",
    "trade_bn": "trade_bn",
}


def price_table(rows):
    table = []
    for row in rows:
        identifiers = {
            k: row[k]
            for k in ("population_case", "package", "experiment", "year", "first_shortfall")
            if k in row
        }
        for basis, factor in factors(row["year"]).items():
            values = {
                field: None if row[key] is None else row[key] * factor
                for field, key in FLOWS.items()
            }
            table.append(
                identifiers
                | dict(usd_basis=basis, assumed_inflation=INFLATION, factor_from_2024=factor)
                | values
            )
    return table
