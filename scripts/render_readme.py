"""Replay the national record experiments and render their CSVs and accessible SVGs."""

import argparse
import csv
from io import StringIO
import json
from math import fsum
from pathlib import Path
import sys
from xml.sax.saxutils import escape

from national_statements import annual_accounts, grid, replace_tables, schedules, value

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "national"))

from iraq.life import SHARED_CASE, compare, shared_terms, replay  # noqa: E402
from iraq.life.publish import OPTIONS, TESTS  # noqa: E402

NAVY, MUTED, GRID = "#102f44", "#415e70", "#cddde1"
TEAL, BLUE, SKY, RUST, GOLD = "#006c63", "#225594", "#95c8e5", "#b34727", "#f2b85e"


def table(rows):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()})
    return out.getvalue()


def financing(key, years):
    def total(key):
        return fsum(y[key + "_bn"] for y in years)

    return dict(
        case=key,
        orders_bn=total("industrial_order"),
        imports_bn=total("industrial_imports"),
        drawn_bn=total("bridge_draw"),
        principal_bn=total("bridge_principal"),
        interest_bn=total("bridge_interest"),
        minimum_fx_bn=min(y["minimum_fx_bn"] for y in years),
        zero_months=sum(y["empty_fx_months"] for y in years),
        unfilled_imports_bn=total("denied"),
        purchases_per_person_usd=years[-1]["annual_household_use_per_resident_usd"],
    )


def supplier_finance(opening):
    """Vary only financing or oil price. Each case retains domestic suppliers."""
    variants = (
        ("sharedCash", "Available FX only", dict(line_bn=0)),
        ("makeShort", "Draw at shortfall", dict(cover_months=0)),
        (SHARED_CASE, "Six months (Shared prosperity)", {}),
        ("makeYear", "Twelve months", dict(cover_months=12)),
        ("makeDear", "Six months, 9% rate", dict(rate=0.09)),
        ("makeOil", "Six months, lower oil price", {}),
        ("makeOilYear", "Twelve months, lower oil price", dict(cover_months=12)),
    )
    rows, data = [], []
    for key, label, changes in variants:
        terms = shared_terms()
        terms["policy"]["industry"].update(changes)
        if key.startswith("makeOil"):
            terms["future"] = "oil-price"
        run = opening if key == SHARED_CASE else replay(**terms)
        r = financing(key, run["national"][1:])
        data.append(r)
        rows.append(
            [
                label,
                value(r["orders_bn"]),
                value(r["drawn_bn"]),
                value(r["interest_bn"]),
                value(r["minimum_fx_bn"]),
                value(r["unfilled_imports_bn"]),
                "$" + value(r["purchases_per_person_usd"], 0),
            ]
        )
    return data, grid(
        [
            "Financing with Iraqi suppliers",
            "Plant paid",
            "Drawn",
            "Interest",
            "Lowest FX",
            "Unfilled imports",
            "2050 purchases per person",
        ],
        rows,
    )


def shared_accounts(opening, baseline):
    rows = []
    display = []
    alternatives = {
        case: replay(changes=TESTS[case][1], **OPTIONS[case])
        for case in ("matchedSaving", "sharedSaving", "higherPayout")
    }
    for i, y in enumerate(opening["national"][1:]):
        year = y["year"]
        actual = y["annual_household_use_per_resident_usd"]
        old = baseline[year]["annual_household_use_per_resident_usd"]
        a = opening["programme_annual"][i]
        paid = a["distribution_usd"]
        comparisons = {}
        for key, run in alternatives.items():
            other = run["national"][i + 1]
            comparisons[key + "_purchases_usd"] = other["annual_household_use_per_resident_usd"]
            comparisons[key + "_distribution_usd"] = run["programme_annual"][i]["distribution_usd"]
            for field in ("annual_real_gdp_bn", "closing_fx_bn", "partnership_bn"):
                comparisons[key + "_" + field] = other.get(field, 0)
        rows.append(
            dict(
                year=year,
                reference_purchases_usd=old,
                purchases_usd=actual,
                distribution_per_resident_usd=paid,
                producer_payment_bn=y["resident_distribution_bn"],
                export_dividend_bn=y["common_dividend_bn"],
                domestic_only_bn=y["partnership_domestic_bn"],
                projects_bn=y["partnership_bn"],
                iraqi_work_bn=y["partnership_local_bn"],
                overseas_bills_bn=y["partnership_foreign_bn"],
                environment_bn=y["environment_bn"],
                science_bn=y["science_bn"],
                technology_bn=y["technology_bn"],
                culture_bn=y["culture_bn"],
                reference_cash_bn=baseline[year]["closing_fx_bn"],
                cash_bn=y["closing_fx_bn"],
                reference_gdp_bn=baseline[year]["annual_real_gdp_bn"],
                gdp_bn=y["annual_real_gdp_bn"],
                unmet_essentials_bn=a["unmet_essentials_m"] / 1000,
                withdrawals_spent_bn=a["savings_spent_m"] / 1000,
                **comparisons,
            )
        )
        display.append(
            [
                year,
                value(old, 0),
                value(comparisons["matchedSaving_purchases_usd"], 0),
                value(actual, 0),
                value(comparisons["higherPayout_purchases_usd"], 0),
                value(paid),
                *(
                    value(y[k + "_bn"])
                    for k in ("environment", "science", "technology", "culture", "closing_fx")
                ),
            ]
        )
    return table(rows), grid(
        [
            "Year",
            "Earlier",
            "Same saving rule",
            "Shared",
            "Higher payment",
            "Cash paid",
            "Environment",
            "Science",
            "Technology",
            "Culture",
            "Foreign cash",
        ],
        display,
    )


def experiments():
    """Keep the compared paths separate. Every series uses one population assumption."""
    growth, finance, cities = [], [], []
    for key in (
        "noTasks",
        "extensiveTasks",
        "autonomy",
        "shortShifts",
        "allTasks",
        "noVolunteers",
        "cashBuild",
        "shortBuild",
        "yearBuild",
        "oilBridge",
        "hybrid",
        "makeBuild",
        SHARED_CASE,
    ):
        run = (
            replay(**shared_terms())
            if key == SHARED_CASE
            else compare(population="fall1", changes=TESTS[key][1], **OPTIONS[key])
        )
        if key == "makeBuild":
            previous = {y["year"]: y for y in run["national"][1:]}
        if key == "hybrid":
            baseline = {y["year"]: y for y in run["national"][1:]}
        if key == SHARED_CASE:
            opening = run
        years = run["national"]
        lines = []
        for i, y in enumerate(years):
            row = dict(
                case=key,
                year=y["year"],
                gdp_bn=y["annual_real_gdp_bn"],
                purchases_per_person_usd=y["annual_household_use_per_resident_usd"],
                non_crude_exports_bn=y["exports_bn"],
            )
            if i:
                row.update(
                    paid_fte_m=run["programme_annual"][i - 1]["employment"] / 1e6,
                    conventional_hours_bn=y["task_work_h"] / 1e9,
                    required_hours_bn=y["required_work_h"] / 1e9,
                    online_gw=y["grid_online_mw"] / 1000,
                    delivered_services_bn=y["contract_cost_bn"],
                )
            else:
                row.update(
                    paid_fte_m="",
                    conventional_hours_bn="",
                    required_hours_bn="",
                    online_gw="",
                    delivered_services_bn="",
                )
            lines.append(row)
        if key != SHARED_CASE and (key.endswith("Build") or key in ("hybrid", "oilBridge")):
            finance.append(financing(key, years[1:]))
        growth.extend(lines)
    # The city comparison retains its own matched no-city run.
    terms = json.loads((ROOT / "national/iraq/life/free_city.json").read_text())
    reference = dict(population="fall1", changes=TESTS["hybrid"][1], **OPTIONS["hybrid"])
    city = terms["policy"]["free_city"]
    if terms != (reference | {"policy": reference["policy"] | {"free_city": city}}):
        raise ValueError("City and no-city national terms must match")
    for name, changes in (
        ("city", {}),
        ("noStorage", dict(storage_mm3=0, storage_cost_m=0)),
        (
            "weakSales",
            dict(
                visitor_usd=city["visitor_usd"] / 4,
                overseas_usd_per_firm=city["overseas_usd_per_firm"] / 4,
            ),
        ),
    ):
        policy = terms["policy"]
        run = compare(**(terms | {"policy": policy | {"free_city": policy["free_city"] | changes}}))
        for i, y in enumerate(run["national"][1:]):
            year = y["year"]
            months = run["programme_free_city"][i * 12 : i * 12 + 12]
            row = dict(
                case=name,
                year=year,
                airport_open=months[-1]["city_open"],
                suspended_months=sum(m["city_suspended"] for m in months),
                home_equivalents=months[-1]["city_units"],
                business_sites=months[-1]["city_sites"],
            )
            row.update(
                {
                    k.removesuffix("_bn") + "_m": v * 1000
                    for k, v in y.items()
                    if k.startswith("city_")
                }
            )
            for k in ("annual_real_gdp", "closing_fx", "household"):
                row["change_" + k + "_m"] = (y[k + "_bn"] - baseline[year][k + "_bn"]) * 1000
            cities.append(row)
    return growth, finance, opening, cities, previous


class Figure:
    def __init__(self, height, heading, title, description):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc" font-family="Arial,Helvetica,sans-serif">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
        ]
        self.rect(0, 0, 960, height, "#f7faf9", 16)
        self.rect(32, 27, 24, 5, TEAL)
        self.text(68, 35, heading, 16, TEAL, 700)
        self.text(32, 75, title, 30, NAVY, 700)

    def rect(self, x, y, w, h, color, r=0):
        self.parts.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{color}" rx="{r}"/>'
        )

    def text(self, x, y, s, size=18, color=NAVY, bold=400, align="start"):
        self.parts.append(
            f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" font-weight="{bold}" text-anchor="{align}">{escape(str(s))}</text>'
        )

    def line(self, points, color, width=3, dash="none"):
        pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        self.parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linejoin="round" stroke-linecap="round"/>'
        )

    def key(self, x, y, s, color, style="bar"):
        if style == "bar":
            self.rect(x, y - 14, 17, 14, color, 2)
        else:
            self.line([(x, y - 7), (x + 21, y - 7)], color, 4, "5 5" if style == "dash" else "none")
        self.text(x + 29, y, s, 17)

    def axes(self, years, top, height, maximum, step, labels, bar=False):
        left, right = 80, 920
        span = (right - left) / (len(years) - 1 + int(bar))

        def px(i):
            return left + span * (i + int(bar) / 2)

        def py(v):
            return top + height - v * height / maximum

        for v in range(0, maximum + 1, step):
            self.line([(left, py(v)), (right, py(v))], GRID if v else MUTED, 1)
            self.text(left - 12, py(v) + 6, f"{v:,}", 16, MUTED, 400, "end")
        for i, year in enumerate(years):
            if year in labels:
                self.text(px(i), py(0) + 26, year, 16, MUTED, 400, "middle")
        return px, py

    def svg(self):
        return "\n".join(self.parts + ["</svg>", ""])


def money(rows):
    f = Figure(
        487,
        "DOMESTIC ACCOUNT    /    TRILLION NOMINAL IQD",
        "Digital IQD issued, returned and still in circulation",
        "Resident credits and redemptions are annual flows. The year-end balance rises when credits exceed returns and falls when returns exceed new credits.",
    )
    f.key(76, 115, "Issued on delivery", TEAL)
    f.key(310, 115, "Returned to issuer", GOLD)
    f.key(570, 115, "Outstanding at year end", BLUE, "line")
    x, y = f.axes(
        [r["year"] for r in rows], 151, 244, 2000, 500, [*range(2027, 2051, 3), 2050], True
    )
    for i, r in enumerate(rows):
        for offset, field, col in ((-13, "issued", TEAL), (1, "retired", GOLD)):
            top = y(r[field + "_iqd_tn"])
            f.rect(x(i) + offset, top, 12, y(0) - top, col)
    f.line([(x(i), y(r["outstanding_iqd_tn"])) for i, r in enumerate(rows)], BLUE, 4)
    peak = max(rows, key=lambda r: r["outstanding_iqd_tn"])
    f.text(
        904,
        174,
        f"Peak in {peak['year']}   /   {peak['outstanding_iqd_tn']:.1f} tn",
        19,
        BLUE,
        700,
        "end",
    )
    f.text(
        32,
        462,
        "Opening balance + new issue − retirement = closing balance. Savings stay spendable.",
        18,
        MUTED,
    )
    return f.svg()


def credit(rows):
    f = Figure(
        760,
        "FOREIGN CASH ACCOUNT    /    BILLION 2024 USD",
        "From imported machinery to repayment",
        "Six-month credit scenario. Net export receipts compared with capital and other import bills. Draws pay equipment invoices. Debt falls as principal is repaid.",
    )
    f.key(52, 114, "Capital imports", BLUE)
    f.key(275, 114, "Other import bills", SKY)
    f.key(557, 114, "Export receipts after costs", TEAL, "line")
    data = rows[:9]
    years = [r["year"] for r in data]
    x, y = f.axes(years, 141, 172, 240, 60, years, True)
    for i, r in enumerate(data):
        top = y(r["capital_imports_bn"])
        total = y(r["non_export_imports_bn"])
        f.rect(x(i) - 26, top, 52, y(0) - top, BLUE)
        f.rect(x(i) - 26, total, 52, top - total, SKY)
    f.line([(x(i), y(r["net_export_fx_bn"])) for i, r in enumerate(data)], TEAL, 5)
    f.text(
        32,
        379,
        "Foreign costs of making and selling exports are deducted once, before the comparison.",
        17,
        MUTED,
    )
    f.line([(32, 404), (928, 404)], GRID, 1)
    f.key(52, 444, "Loan draws", TEAL)
    f.key(245, 444, "Principal repaid", RUST)
    f.key(482, 444, "Interest paid", GOLD)
    f.key(706, 444, "Debt at year end", NAVY, "line")
    data = rows[:14]
    years = [r["year"] for r in data]
    x, y = f.axes(years, 472, 185, 70, 14, years, True)
    for i, r in enumerate(data):
        draw = y(r["bridge_draw_bn"])
        base = y(r["bridge_principal_bn"])
        cost = y(r["bridge_interest_bn"] + r["bridge_principal_bn"])
        f.rect(x(i) - 19, draw, 18, y(0) - draw, TEAL)
        f.rect(x(i) + 1, base, 18, y(0) - base, RUST)
        f.rect(x(i) + 1, cost, 18, base - cost, GOLD)
    f.line([(x(i), y(r["bridge_debt_bn"])) for i, r in enumerate(data)], NAVY, 4)
    f.text(
        32,
        729,
        "The last draw is in 2031. Interest starts during construction. Principal payments end in 2040.",
        18,
        MUTED,
    )
    return f.svg()


def balances(rows):
    f = Figure(
        744,
        "FOREIGN CASH ACCOUNT    /    YEAR-END BALANCES AT 2024 PRICES",
        "Cash during construction and after repayment",
        "Cash remains positive. Loan principal exceeds cash at the end of each year from 2031 through 2033. The lower chart shows the full period in billions.",
    )
    f.key(60, 116, "Foreign cash", TEAL, "line")
    f.key(299, 116, "Outstanding loan principal", RUST, "dash")
    f.text(927, 116, "Billion USD", 18, MUTED, 400, "end")
    data = rows[:8]
    years = [r["year"] for r in data]
    x, y = f.axes(years, 145, 170, 160, 40, years)
    for key, color, dash in [("closing_fx_bn", TEAL, "none"), ("bridge_debt_bn", RUST, "7 6")]:
        f.line([(x(i), y(r[key])) for i, r in enumerate(data)], color, 5, dash)
    f.text(
        32,
        385,
        "From 2031 to 2033 year-end cash is smaller than outstanding principal.",
        18,
        MUTED,
    )
    f.line([(32, 406), (928, 406)], GRID, 1)
    f.text(32, 449, "Foreign cash through 2050", 24, NAVY, 700)
    f.text(927, 449, "Billion USD", 18, MUTED, 400, "end")
    years = [r["year"] for r in rows]
    x, y = f.axes(years, 477, 165, 1000, 250, years[::3] + [2050], True)
    for i, r in enumerate(rows):
        top = y(r["closing_fx_bn"])
        f.rect(x(i) - 12, top, 24, y(0) - top, TEAL)
    f.text(
        100,
        508,
        f"2050 balance   /   ${rows[-1]['closing_fx_bn']:.2f} billion",
        20,
        NAVY,
        700,
    )
    f.text(
        32,
        713,
        "International projects draw on surplus cash after allowing for imports and equipment debt.",
        18,
        MUTED,
    )
    return f.svg()


def production(rows):
    f = Figure(
        492,
        "PRODUCTIVITY    /    REAL GDP IN BILLION 2024 USD",
        "How much growth depends on automation?",
        "All three paths can expand electricity and industry. The dashed line is a ten percent annual growth comparison, independent of the simulation.",
    )
    lines = [
        ("autonomy", "High automation", TEAL),
        ("extensiveTasks", "Extensive", BLUE),
        ("noTasks", "No task machines", RUST),
    ]
    for x0, (_, key, color) in zip((52, 297, 489), lines, strict=True):
        f.key(x0, 114, key, color, "line")
    f.key(746, 114, "10% reference", MUTED, "dash")
    paths = {key: [r["gdp_bn"] for r in rows if r["case"] == key] for key, _, _ in lines}
    years = [r["year"] for r in rows if r["case"] == lines[0][0]]
    x, y = f.axes(years, 141, 261, 3500, 700, years[::3])
    f.line([(x(i), y(paths[lines[0][0]][0] * 1.10**i)) for i in range(len(years))], MUTED, 3, "6 7")
    for key, label, color in lines:
        f.line([(x(i), y(v)) for i, v in enumerate(paths[key])], color, 4)
    f.text(
        32,
        466,
        "All three paths can add electricity and plant. The 10% reference is a target for comparison.",
        18,
        MUTED,
    )
    return f.svg()


def city(rows):
    r = next(row for row in rows if row["case"] == "city" and row["year"] == 2050)
    f = Figure(
        542,
        "FREE CITY    /    2050    /    MILLION 2024 USD",
        "Where a year of overseas customer spending goes",
        "Foreign visitors and business customers pay the city. It pays Iraqi suppliers, foreign input suppliers and foreign owners. Pay is already included in supplier bills.",
    )
    f.rect(32, 108, 293, 322, NAVY, 12)
    f.text(56, 150, "Overseas customers", 22, "white", 700)
    f.text(56, 212, "$" + f"{r['city_exports_m']:,.0f}m", 54, "white", 700)
    for y, k, label in [(268, "visitors", "Visitors"), (310, "business", "Business clients")]:
        f.text(56, y, label, 18, "#d3e4f3")
        f.text(301, y, "$" + f"{r['city_' + k + '_m']:,.0f}m", 20, "white", 700, "end")
    f.line([(56, 337), (300, 337)], "#7796a6", 1)
    f.text(56, 374, "New property funding", 18, "#d3e4f3")
    f.text(56, 405, "$" + f"{r['city_equity_m']:,.0f}m", 22, "white", 700)
    f.line([(325, 270), (366, 270)], NAVY, 3)
    f.line([(356, 261), (366, 270), (356, 279)], NAVY, 3)
    for top, color, k, label in [
        (108, TEAL, "suppliers", "Iraqi companies"),
        (328, BLUE, "service_imports", "Imported inputs"),
        (384, RUST, "returns", "Foreign owners"),
    ]:
        f.rect(386, top, 542, 46, color, 6)
        f.text(407, top + 30, label, 21, "white", 700)
        f.text(903, top + 30, "$" + f"{r['city_' + k + '_m']:,.0f}m", 22, "white", 700, "end")
    for i, (k, label) in enumerate(
        [
            ("services", "Services"),
            ("produce", "Food and produce"),
            ("upkeep", "Airport and utilities"),
        ]
    ):
        value = r["city_" + k + "_m"]
        y = 192 + i * 47
        f.text(407, y, label)
        f.rect(590, y - 14, 196 * value / r["city_services_m"], 14, "#4caaa0", 2)
        f.text(903, y, "$" + f"{value:,.1f}m", 19, NAVY, 700, "end")
    f.text(
        32,
        479,
        "Estimated Iraqi payroll of $"
        + f"{r['city_payroll_m']:,.1f}m is part of supplier invoices.",
        20,
        NAVY,
        700,
    )
    f.text(
        32,
        515,
        "Foreign owners receive the remaining operating profit after customer-funded costs.",
        18,
        MUTED,
    )
    return f.svg()


def procurement():
    """Match automation planning and credit. Change only the indicated supplier terms."""
    rows = []
    for key in (
        "planBuild",
        "makeBuild",
        "planCash",
        "makeCash",
        "noLearning",
        "costlyInputs",
        "largerMarket",
    ):
        scenario = key if key in TESTS else "makeBuild"
        kwargs = OPTIONS[scenario].copy()
        inputs = TESTS[scenario][1].copy()
        if key == "largerMarket":
            inputs.update(orders=200)
        if key in ("noLearning", "costlyInputs"):
            policy = kwargs["policy"]
            stress = (
                dict(elasticity=0)
                if key == "noLearning"
                else dict(raw_share=0.25, advanced_share=0.15)
            )
            kwargs["policy"] = policy | dict(sourcing=policy["sourcing"] | stress)
        run = compare(population="fall1", changes=inputs, **kwargs)
        for y in run["national"][1:]:
            gross = y.get("source_machines_orders_bn", 0)
            row = dict(
                case=key,
                year=y["year"],
                gdp_bn=y["annual_real_gdp_bn"],
                purchases_per_person_usd=y["annual_household_use_per_resident_usd"],
                exports_bn=y["exports_bn"],
                imports_bn=y["imports_bn"],
                overseas_costs_bn=y["fees_bn"],
                capital_imports_bn=y["capital_imports_bn"],
                local_investment_bn=y["local_investment_bn"],
                loan_draw_bn=y["bridge_draw_bn"],
                minimum_fx_bn=y["minimum_fx_bn"],
                iraqi_machinery_pct=y["source_machines_bn"] * 100 / gross if gross else 0,
            )
            for k in (
                "machines_orders",
                "machines",
                "factory_orders",
                "factory",
                "household_orders",
                "household",
                "business_orders",
                "business",
                "delivered",
                "raw",
                "advanced",
                "saved",
                "spare",
                "qualified",
            ):
                row[k + "_bn"] = y.get("source_" + k + "_bn", "")
            if gross:
                row["other_imports_bn"] = (
                    y["imports_bn"] - row["raw_bn"] - row["advanced_bn"] - y["fees_bn"]
                )
            else:
                row["other_imports_bn"] = y["imports_bn"] - y["fees_bn"]
            rows.append(row)
    return rows


def sourcing_chart(rows):
    reference = [r for r in rows if r["case"] == "planBuild"]
    local = [r for r in rows if r["case"] == "makeBuild"]
    years = [r["year"] for r in local]
    ticks = [*years[::3], years[-1]]
    f = Figure(
        738,
        "IRAQI SUPPLIERS    /    SAME INDUSTRIAL CREDIT AND AUTOMATION PLANNING",
        "How much machinery can Iraq make at home?",
        "The share of ordinary machinery orders filled in Iraq passes half in 2033. Remaining imports include raw materials, advanced components, overseas selling costs and other purchases.",
    )
    f.key(66, 116, "Machinery supplied by Iraqi firms", TEAL, "line")
    f.key(492, 116, "Iraqi value after imported inputs", BLUE, "dash")
    x, y = f.axes(years, 145, 170, 100, 25, ticks)
    ratio = local[-1]["saved_bn"] / local[-1]["delivered_bn"]
    for scale, color, dash in [(1, TEAL, "none"), (ratio, BLUE, "7 6")]:
        f.line(
            [(x(i), y(r["iraqi_machinery_pct"] * scale)) for i, r in enumerate(local)],
            color,
            4,
            dash,
        )
    f.text(
        32,
        382,
        "Percent of ordinary machinery orders by value. The initial foreign supply contracts are separate.",
        17,
        MUTED,
    )
    f.line([(32, 403), (928, 403)], GRID, 1)
    f.text(32, 446, "Annual imports across the whole economy", 24, NAVY, 700)
    f.text(926, 446, "Billion 2024 USD", 18, MUTED, 400, "end")
    f.key(66, 489, "Raw materials", TEAL)
    f.key(246, 489, "Specialist parts", GOLD)
    f.key(428, 489, "Selling costs", BLUE)
    f.key(594, 489, "Other", SKY)
    f.key(710, 489, "Import comparison", RUST, "dash")
    x, y = f.axes(years, 520, 165, 1600, 400, ticks, True)
    for i, r in enumerate(local):
        total = 0
        for name, color in (
            ("raw", TEAL),
            ("advanced", GOLD),
            ("overseas_costs", BLUE),
            ("other_imports", SKY),
        ):
            value = r[name + "_bn"]
            f.rect(x(i) - 13, y(total + value), 26, max(0, y(total) - y(total + value)), color)
            total += value
    f.line([(x(i), y(r["imports_bn"])) for i, r in enumerate(reference)], RUST, 4, "7 5")
    return f.svg()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="check the committed figures against fresh runs"
    )
    args = parser.parse_args()
    growth, finance, opening, cities, previous = experiments()
    shared, journey = shared_accounts(opening, previous)
    series = annual_accounts(opening)
    scenarios, sensitivity = supplier_finance(opening)
    finance.extend(scenarios)
    readme = ROOT / "NATIONAL_RECORD.md"
    tables = schedules(series) | {"financing": sensitivity, "shared": journey}
    markdown = replace_tables(readme.read_text(), tables)
    sourcing = procurement()
    outputs = {
        "data/iraq-shared-prosperity.csv": shared,
        "data/iraq-sourcing.csv": table(sourcing),
        "data/iraq-fx-monthly.csv": table(opening["programme_foreign_account"]),
        "data/iraq-domestic-monthly.csv": table(opening["programme_domestic_account"]),
        "diagrams/iraq-balances.svg": balances(series),
        "diagrams/iraq-sourcing.svg": sourcing_chart(sourcing),
        "data/iraq-growth.csv": table(growth),
        "data/iraq-credit.csv": table(finance),
        "data/iraq-domestic-and-fx.csv": table(series),
        "data/iraq-free-city.csv": table(cities),
        "diagrams/iraq-growth.svg": production(growth),
        "diagrams/iraq-iqd.svg": money(series),
        "diagrams/iraq-credit.svg": credit(series),
        "diagrams/iraq-free-city.svg": city(cities),
    }
    for name, data in outputs.items():
        path = ROOT / "docs" / name
        if args.check:
            if path.read_text() != data:
                raise SystemExit("Stale figure or data in " + name)
        else:
            path.write_text(data)
    if readme.read_text() != markdown:
        if args.check:
            raise SystemExit("Stale national tables in NATIONAL_RECORD.md")
        readme.write_text(markdown)
    print(
        "Verified" if args.check else "Wrote",
        len(outputs),
        "files and",
        len(tables),
        "national record tables",
    )


if __name__ == "__main__":
    main()
