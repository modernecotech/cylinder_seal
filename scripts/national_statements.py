"""Assemble the Shared prosperity ledgers for the front page. Monetary inputs are unrounded."""

from math import fsum, isclose


def reconcile(label, period, observed, expected):
    if not isclose(observed, expected, rel_tol=1e-11, abs_tol=1e-7):
        raise ValueError(f"{label} in {period}: {observed} != {expected}")


def check_months(foreign, domestic):
    """Reconcile consecutive months independently of the annual national summary."""
    last_cash = foreign[0]["opening_fx_m"]
    debt = stock = 0
    for i, (m, home) in enumerate(zip(foreign, domestic, strict=True)):
        period = 2027 + i // 12, i % 12 + 1
        for entry in (m, home):
            if (entry["year"], entry["month"]) != period:
                raise ValueError(f"Expected month {period} in both statements")
        reconcile("Opening FX", period, m["opening_fx_m"], last_cash)
        reconcile("Opening debt", period, m["bridge_open_m"], debt)
        debt += m["bridge_draw_m"] - m["bridge_principal_m"]
        reconcile("Loan principal", period, m["bridge_debt_m"], debt)
        earnings = (
            m["crude_m"]
            + m["other_exports_m"]
            - m["oil_cost_m"]
            - m["imported_inputs_m"]
            - m["fees_m"]
        )
        reconcile("Export proceeds", period, m["net_export_fx_m"], earnings)
        bills = fsum(m[k + "_imports_m"] for k in ("consumer", "service", "operating", "capital"))
        last_cash += (
            earnings
            - bills
            + m["bridge_draw_m"]
            - m["bridge_interest_m"]
            - m["bridge_principal_m"]
            - m["foreign_returns_m"]
            + m.get("outward_income_m", 0)
            - m.get("outward_purchase_m", 0)
        )
        reconcile("Closing FX", period, m["reserves_m"], last_cash)
        stock += home["issued_nominal_iqd_m"] - home["retired_nominal_iqd_m"]
        reconcile("IQD outstanding", period, home["outstanding_nominal_iqd_m"], stock)
    if len(foreign) != 24 * 12:
        raise ValueError("Missing months in national statements")


def annual_accounts(run):
    foreign = run["programme_foreign_account"]
    domestic = run["programme_domestic_account"]
    check_months(foreign, domestic)
    years = run["national"]
    rows = []
    for i, (y, a) in enumerate(zip(years[1:], run["programme_annual"], strict=True)):
        months = slice(12 * i, 12 * (i + 1))
        fx, home = foreign[months], domestic[months]

        def amount(key):
            return fsum(m[key] for m in home) / 1e6

        def dollars(key):
            return fsum(m[key + "_m"] for m in fx) / 1000

        row = dict(
            year=y["year"],
            monthly_iqd=a["guarantee_iqd"],
            monthly_real_iqd=a["real_credit_iqd"],
            covered_pct=100 * a["covered"],
            local_household_real_iqd_tn=amount("local_household_real_iqd_m"),
            issued_iqd_tn=amount("issued_nominal_iqd_m"),
            retired_iqd_tn=amount("retired_nominal_iqd_m"),
            outstanding_iqd_tn=home[-1]["outstanding_nominal_iqd_m"] / 1e6,
        )
        for k in """opening_fx net_export_fx consumer_imports service_imports operating_imports capital_imports
                    industrial_order industrial_opened industrial_imports bridge_draw bridge_interest bridge_principal
                    bridge_debt foreign_returns closing_fx minimum_fx industrial_requested industrial_deferred
                    industrial_pipeline bridge_unused bridge_scheduled bridge_interest_due bridge_interest_arrears
                    bridge_principal_arrears net_reserves imports local_investment local_household local_public
                    domestic_value annual_real_gdp service_exports""".split():
            row[k + "_bn"] = y[k + "_bn"]
        row["non_export_imports_bn"] = fsum(
            row[k + "_imports_bn"] for k in ("consumer", "service", "operating", "capital")
        )
        row.update(
            crude_bn=dollars("crude"),
            other_exports_bn=dollars("other_exports"),
            oil_cost_bn=dollars("oil_cost"),
            export_inputs_bn=dollars("imported_inputs"),
            selling_costs_bn=dollars("fees"),
            export_costs_bn=dollars("oil_cost") + dollars("imported_inputs") + dollars("fees"),
            opening_debt_bn=fx[0]["bridge_open_m"] / 1000,
            debt_service_bn=y["bridge_interest_bn"] + y["bridge_principal_bn"],
            own_equipment_fx_bn=y["industrial_imports_bn"] - y["bridge_draw_bn"],
            installation_bn=y["industrial_order_bn"] - y["industrial_imports_bn"],
            trade_balance_bn=y["net_export_fx_bn"] - row["non_export_imports_bn"],
            change_fx_bn=y["closing_fx_bn"] - y["opening_fx_bn"],
            growth_pct=100 * (y["annual_real_gdp_bn"] / years[i]["annual_real_gdp_bn"] - 1),
            purchases_per_person_usd=y["annual_household_use_per_resident_usd"],
            paid_fte_m=a["employment"] / 1e6,
            earlier_claims_bn=a["guarantee_arrears_m"] / 1000,
            common_dividend_bn=a["common_dividend_m"] / 1000,
        )
        year = row["year"]
        if "outward_purchase_bn" in y:
            for key in ("outward_purchase", "outward_income"):
                row[key + "_bn"] = y[key + "_bn"]
                reconcile(key, year, row[key + "_bn"], dollars(key))
        reconcile(
            "Gross FX uses",
            year,
            row["imports_bn"],
            row["export_costs_bn"] + row["non_export_imports_bn"],
        )
        reconcile(
            "GDP",
            year,
            row["annual_real_gdp_bn"],
            row["domestic_value_bn"] + row["net_export_fx_bn"],
        )
        reconcile(
            "Annual FX change",
            year,
            row["change_fx_bn"],
            row["trade_balance_bn"]
            + row["bridge_draw_bn"]
            - row["debt_service_bn"]
            - row["foreign_returns_bn"]
            + row.get("outward_income_bn", 0)
            - row.get("outward_purchase_bn", 0),
        )
        reconcile("Closing cash", year, row["closing_fx_bn"], fx[-1]["reserves_m"] / 1000)
        reconcile("Closing debt", year, row["bridge_debt_bn"], fx[-1]["bridge_debt_m"] / 1000)
        for key in (
            "bridge_draw",
            "bridge_interest",
            "bridge_principal",
            "industrial_imports",
            "net_export_fx",
        ):
            reconcile(key, year, row[key + "_bn"], dollars(key))
        rows.append(row)
    return rows


def grid(headers, rows):
    """Each header has one corresponding value. Reject accidental column drift."""
    lines = [headers, ["---"] + ["---:"] * (len(headers) - 1)]
    for row in rows:
        if len(headers) != len(row):
            raise ValueError(f"Invalid table row {row}")
        lines.append(row)
    return "\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines)


def value(v, places=2):
    return f"{v:,.{places}f}" if abs(v) >= 0.5 * 10**-places else "0"


def schedules(rows):
    def annual(headers, keys, data=rows):
        return grid(
            ["Year", *headers],
            [[r["year"], *(value(r[k + "_bn"]) for k in keys.split())] for r in data],
        )

    milestones = [r for r in rows if r["year"] in (2027, 2031, 2040, 2050)]
    highlights = [
        ("Real GDP, $bn", "annual_real_gdp_bn", 0, "", ""),
        ("Annual household purchases per resident", "purchases_per_person_usd", 0, "$", ""),
        ("Monthly credit per resident, IQD", "monthly_iqd", 0, "", ""),
        ("Living costs covered without wages or dividends", "covered_pct", 2, "", "%"),
        ("Investment supplied in Iraq, $bn", "local_investment_bn", 0, "", ""),
        ("Non-crude exports, $bn", "other_exports_bn", 0, "", ""),
        ("Year-end foreign cash, $bn", "closing_fx_bn", 2, "", ""),
        ("Year-end equipment loans outstanding, $bn", "bridge_debt_bn", 2, "", ""),
    ]
    return {
        "milestones": grid(
            ["Measure", *(r["year"] for r in milestones)],
            [
                [label, *(prefix + value(r[key], digits) + suffix for r in milestones)]
                for label, key, digits, prefix, suffix in highlights
            ],
        ),
        "paired": grid(
            [
                "Same year in both accounts",
                "Monthly IQD per resident",
                "Local household purchases, trillion IQD at 2024 prices",
                "Net export FX, $bn",
                "New FX loans, $bn",
            ],
            [
                [
                    r["year"],
                    value(r["monthly_iqd"], 0),
                    value(r["local_household_real_iqd_tn"], 1),
                    value(r["net_export_fx_bn"]),
                    value(r["bridge_draw_bn"]),
                ]
                for r in rows
                if r["year"] in (2027, 2031, 2033, 2040, 2050)
            ],
        ),
        "fx": annual(
            [
                "Opening FX",
                "+ Net receipts",
                "+ Draws",
                "− Domestic import bills",
                "− Interest",
                "− Principal",
                "Closing FX",
            ],
            "opening_fx net_export_fx bridge_draw non_export_imports bridge_interest bridge_principal closing_fx",
        ),
        "loans": annual(
            [
                "Opening debt",
                "Draws",
                "Interest",
                "Principal",
                "Total paid",
                "Closing debt",
                "Cash less debt",
            ],
            "opening_debt bridge_draw bridge_interest bridge_principal debt_service bridge_debt net_reserves",
            [r for r in rows if r["opening_debt_bn"] > 1e-7 or r["bridge_draw_bn"] > 1e-7],
        ),
        "plant": annual(
            [
                "Requested",
                "Paid",
                "Imported kit",
                "Own FX",
                "Borrowed FX",
                "Iraqi installation",
                "Opened",
                "In construction",
            ],
            "industrial_requested industrial_order industrial_imports own_equipment_fx bridge_draw installation industrial_opened industrial_pipeline",
            [
                r
                for r in rows
                if r["industrial_requested_bn"]
                or r["industrial_opened_bn"]
                or r["industrial_pipeline_bn"]
            ],
        ),
        "exports": annual(
            [
                "Crude",
                "Other exports",
                "Oil costs",
                "Inputs for exports",
                "Selling costs",
                "Net receipts",
                "Trade balance",
            ],
            "crude other_exports oil_cost export_inputs selling_costs net_export_fx trade_balance",
        ),
        "imports": annual(
            [
                "Households",
                "Services",
                "Operations",
                "Capital",
                "Domestic bills",
                "Export costs",
                "All imports",
            ],
            "consumer_imports service_imports operating_imports capital_imports non_export_imports export_costs imports",
        ),
        "iqd": grid(
            [
                "Year",
                "Monthly IQD",
                "At 2024 prices",
                "Local purchases¹",
                "Issued",
                "Retired",
                "Outstanding",
                "Costs covered²",
            ],
            [
                [
                    r["year"],
                    value(r["monthly_iqd"], 0),
                    value(r["monthly_real_iqd"], 0),
                    value(r["local_household_real_iqd_tn"], 1),
                    value(r["issued_iqd_tn"], 1),
                    value(r["retired_iqd_tn"], 1),
                    value(r["outstanding_iqd_tn"], 1),
                    value(r["covered_pct"]) + "%",
                ]
                for r in rows
            ],
        ),
        "output": grid(
            [
                "Year",
                "Domestic value",
                "Net export FX",
                "Real GDP",
                "Growth",
                "Local investment",
                "Purchases per person",
                "Paid work, m FTE",
            ],
            [
                [
                    r["year"],
                    value(r["domestic_value_bn"]),
                    value(r["net_export_fx_bn"]),
                    value(r["annual_real_gdp_bn"]),
                    value(r["growth_pct"]) + "%",
                    value(r["local_investment_bn"]),
                    "$" + value(r["purchases_per_person_usd"], 0),
                    value(r["paid_fte_m"]),
                ]
                for r in rows
            ],
        ),
    }


def replace_tables(markdown, tables):
    for key, text in tables.items():
        start = f"<!-- begin {key} -->"
        end = f"<!-- end {key} -->"
        if markdown.count(start) != 1 or markdown.count(end) != 1:
            raise ValueError(f"Expected one pair of markers for {key}")
        left, rest = markdown.split(start)
        _, right = rest.split(end)
        markdown = f"{left}{start}\n\n{text}\n\n{end}{right}"
    return markdown
