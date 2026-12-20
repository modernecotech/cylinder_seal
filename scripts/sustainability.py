"""Reprice protection in the national settlement. No independent growth forecast."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum

from render_readme import ROOT, table
from national_statements import grid, replace_tables, value
from iraq.life import PATHS, replay, transition_terms
from iraq.life.security import alternatives, assess, standby, timing_margin
from iraq.life.settlement import InputShortfall


def experiments():
    cases = {}

    def case(name, *, credit=None, controls=None, **policy):
        terms = transition_terms()
        terms["changes"].update(controls or {})
        terms["policy"].update(policy)
        terms["policy"]["industry"].update(credit or {})
        cases[name] = terms
        return terms

    base = case("Basket first")
    case("No equipment credit", credit=dict(line_bn=0))
    case("Delayed receipt without advance", remittance_lag=1, receipt_bridge=False)
    case("Delayed receipt with advance", remittance_lag=1)
    case("Interest at 9%", credit=dict(rate=0.09))
    case("No funded payroll netting", invoice_payroll=False)
    case("No ready supply", ready_share=0)
    case("One quarter ready", ready_share=0.25)
    case("Slow automation", task_profile="extensive")
    case("20% private hours from 2027", take_up=0.2)
    case("20% private hours from 2034", take_up=0.2, take_up_from=2034)
    case("Same hours with slow automation", take_up=0.2, take_up_from=2034, task_profile="extensive")
    case("Chip disruption", technology_path="chips")
    case("No volunteer hours", volunteer_hours=0)
    case("No optional issue or extra savings", savings_rate=0, family_orders=0)
    case("Oil ends in 2031", stop_year=2031)
    exit_case = case("Oil ends in 2035", stop_year=2035)
    tight = case("Opening FX of $10bn", controls=dict(fx=10))
    delay = case("Four years to open", credit=dict(build_years=4))
    joint = case("Four years and $10bn", credit=dict(build_years=4), controls=dict(fx=10))
    trade = case("Trade shock", controls=dict(reaction=10, orders=60, ai=40))
    trade["policy"]["sourcing"].update(raw_share=0.24, advanced_share=0.1)
    for label, terms in (
        ("Central", base),
        ("Opening FX", tight),
        ("Four years", delay),
        ("Combined", joint),
        ("Oil 2031", cases["Oil ends in 2031"]),
        ("Oil 2035", exit_case),
        ("Trade", trade),
    ):
        cases[label + " with standby"] = standby(terms)
    for name, terms in (
        ("Trade", trade),
        ("Oil 2035", exit_case),
        ("Oil 2031", cases["Oil ends in 2031"]),
        ("Fewer hours and slow automation", cases["Same hours with slow automation"]),
        ("Four years", delay),
    ):
        for label, option in alternatives(terms):
            if (name in ("Trade", "Four years") and label == "Staging alone") or (
                name != "Four years" and label in ("No extra wallet imports", "Staged investment")
            ):
                cases[name + " / " + label] = option
    # Reuse the actual financing choices for compounded shocks. The comparison
    # includes declined offers as well as the first one the planner would take.
    for label, original in (("Delay", delay), ("Delay and low FX", joint), ("Trade", trade)):
        terms = original | {
            "policy": original["policy"] | {"industry": original["policy"]["industry"] | {"rate": 0.09}}
        }
        for offer, option in alternatives(terms):
            cases[f"{label} at 9% / {offer}"] = option
    for pct in (60, 80, 100):
        t = case("Full care need / " + str(pct) + "% budget")
        t["policy"]["service_plan"].update(care_target=1, care_share=pct / 100)
    for path in PATHS:
        if path != base["population"]:
            case("Population / " + path)["population"] = path
    return cases


def evaluate(pair):
    name, terms = pair
    try:
        run = replay(**terms)
    except InputShortfall as exc:
        return dict(case=name, status="Incomplete", failure=str(exc)), [], []
    return accounts(name, terms, run)


def accounts(name, terms, run):
    """Apply the same household and bridge tests to a completed national replay."""
    score = assess(run)
    status = ("Exposed" if score["settled"] else "Unsettled") if score["covered"] else "Missed"
    if score["timing_test_passed"]:
        status = "Cleared"
    years = []
    monthly = []
    for i, (y, a) in enumerate(zip(run["national"][1:], run["programme_annual"], strict=True)):
        ms = run["programme_monthly"][i * 12 : i * 12 + 12]
        yr = y["year"]

        def bn(k):
            return fsum(m.get(k + "_m", 0) for m in ms) / 1000

        for m in ms:
            fx = (
                m["opening_fx_m"]
                + m["exports_m"]
                - m["imports_m"]
                + m["bridge_draw_m"]
                - m["bridge_interest_m"]
                - m["bridge_principal_m"]
                - m["foreign_returns_m"]
            )
            if abs(fx - m["reserves_m"]) > 1e-6:
                raise ValueError(f"Unexplained FX flow in {name} {yr}-{m['month']}")
            monthly.append(
                dict(
                    case=name,
                    year=yr,
                    month=m["month"],
                    basket_due_m=m["guarantee_due_m"],
                    current_issue_m=m["current_issue_m"],
                    gap_m=m["guarantee_gap_m"],
                    arrears_m=m["guarantee_arrears_m"],
                    secured_draw_m=m.get("receipt_draw_m", 0),
                    secured_repaid_m=m.get("receipt_repaid_m", 0),
                    secured_interest_m=m.get("receipt_interest_m", 0),
                    treasury_debt_m=m["debt_m"],
                    treasury_borrowed_m=m["gross_borrowing_m"],
                    treasury_principal_m=m["principal_m"],
                    treasury_interest_m=m["interest_m"],
                    treasury_revenue_m=m["revenue_m"],
                    treasury_obligations_m=m["obligations_m"],
                    treasury_arrears_m=m["arrears_m"],
                    public_retired_m=m["public_retired_m"],
                    contingency_m=m["contingency_m"],
                    oil_receivable_m=m["oil_due_m"],
                    treasury_net_borrowing_m=m["gross_borrowing_m"] - m["principal_m"],
                    bank_cash_m=m["bank_cash_m"],
                    oil_remitted_m=m["oil_m"],
                    salary_gap_m=m["salary_gap_m"],
                    opening_fx_m=m["opening_fx_m"],
                    exports_m=m["exports_m"],
                    imports_m=m["imports_m"],
                    foreign_returns_m=m["foreign_returns_m"],
                    protected_inputs_m=m["protected_m"],
                    service_input_bid_m=m["contract_bid_fx_m"],
                    scheduled_principal_m=m["bridge_scheduled_m"],
                    interest_due_m=m["bridge_interest_due_m"],
                    timing_margin_m=timing_margin(m),
                    imported_equipment_m=m["industrial_imports_m"],
                    draw_m=m["bridge_draw_m"],
                    interest_m=m["bridge_interest_m"],
                    principal_m=m["bridge_principal_m"],
                    equipment_debt_m=m["bridge_debt_m"],
                    late_interest_m=m["bridge_interest_arrears_m"],
                    late_principal_m=m["bridge_principal_arrears_m"],
                    closing_fx_m=m["reserves_m"],
                )
            )
        years.append(
            dict(
                case=name,
                year=yr,
                short_months=y["basket_short_months"],
                access_unknown_people=a["access_unknown_people"],
                cash_failed_people=a["cash_failed_people"],
                gdp_bn=y["annual_real_gdp_bn"],
                purchases_usd=y["annual_household_use_per_resident_usd"],
                unfilled_wallet_bn=y["wallet_unfilled_bn"],
                opening_fx_bn=ms[0]["opening_fx_m"] / 1000,
                exports_bn=bn("exports"),
                foreign_returns_bn=bn("foreign_returns"),
                lower_fx_bn=y["minimum_fx_bn"],
                closing_fx_bn=y["closing_fx_bn"],
                imports_bn=y["imports_bn"],
                timing_margin_bn=min(map(timing_margin, ms)) / 1000,
                net_export_fx_bn=y["net_export_fx_bn"],
                draw_bn=bn("bridge_draw"),
                principal_bn=bn("bridge_principal"),
                interest_bn=bn("bridge_interest"),
                debt_bn=y["bridge_debt_bn"],
                treasury_debt_bn=ms[-1]["debt_m"] / 1000,
                treasury_borrowed_bn=bn("gross_borrowing"),
                treasury_principal_bn=bn("principal"),
                treasury_interest_bn=bn("interest"),
                treasury_revenue_bn=bn("revenue"),
                treasury_obligations_bn=bn("obligations"),
                treasury_arrears_bn=ms[-1]["arrears_m"] / 1000,
                public_retired_bn=bn("public_retired"),
                contingency_bn=ms[-1]["contingency_m"] / 1000,
                receipt_draw_bn=bn("receipt_draw"),
                receipt_repaid_bn=bn("receipt_repaid"),
                basic_issue_bn=bn("current_issue"),
                issue_stock_iqd_tn=y["issue_stock_bn"] * 1.3,
                producer_cash_bn=y["producer_cash_bn"],
                savings_bn=y["resident_savings_bn"],
                housing_gap=y["remaining_gap"],
                care_hours=y["care_provided_h"],
                care_need_h=y["care_need_h"],
                care_pct=100 * y["care_need_share"],
                learning_h=y["learning_provided_h"],
                culture_h=y["cultural_provided_h"],
                paid_h=y["paid_h_per_adult"],
                voluntary_h=y["voluntary_h_per_adult"],
                hdi=y["hdi_care_target"],
                unserved_gwh=a["unserved_gwh"],
                water_short_mm3=a["water_short"],
                machines_local_bn=y["source_machines_bn"],
                machine_orders_bn=y["source_machines_orders_bn"],
                automation_hours=y["task_saved_h"],
                noncrude_exports_bn=y["exports_bn"],
                service_exports_bn=y["service_exports_bn"],
            )
        )
    end = years[-1]

    def total(k):
        return fsum(r[k] for r in years)

    out = dict(
        case=name,
        status=status,
        failure="",
        **score,
        line_bn=terms["policy"]["industry"]["line_bn"],
        draws_bn=total("draw_bn"),
        principal_bn=total("principal_bn"),
        interest_bn=total("interest_bn"),
        peak_debt_bn=max(m["equipment_debt_m"] for m in monthly) / 1000,
        final_debt_bn=end["debt_bn"],
        minimum_fx_bn=min(y["lower_fx_bn"] for y in years),
        early_unfilled_bn=fsum(y["unfilled_wallet_bn"] for y in years[:4]),
        peak_missing_homes=max(y["housing_gap"] for y in years),
        homes_2050=end["housing_gap"],
        purchase_2050_usd=end["purchases_usd"],
        gdp_2050_bn=end["gdp_bn"],
        care_pct=end["care_pct"],
        learning_h=end["learning_h"],
        paid_h=end["paid_h"],
        conditional_hdi=end["hdi"],
    )
    return out, years, monthly


def results(cases, jobs):
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(evaluate, cases.items()))


def publication(cases, runs):
    summary = [s for s, _, _ in runs]
    full = {s["case"]: s for s in summary}
    fields = dict.fromkeys((k for s in summary for k in s), "")
    years = [r for _, annual, _ in runs for r in annual]
    months = [
        m
        for s, _, monthly in runs
        if s["case"]
        in (
            "Basket first",
            "Delayed receipt with advance",
            "Delayed receipt without advance",
            "No equipment credit",
            "Four years to open",
            "Four years with standby",
            "Four years and $10bn",
            "Combined with standby",
            "Trade shock",
            "Trade / Staged investment",
            "Oil ends in 2035",
            "Oil 2035 / No extra wallet imports",
            "Delay at 9% / As proposed",
            "Delay at 9% / Invoice standby",
            "Delay at 9% / Staging alone",
            "Delay at 9% / Invoice standby + staging",
        )
        for m in monthly
    ]
    base = full["Basket first"]
    if not base["timing_test_passed"]:
        raise ValueError("The published plan failed household provision or repayment")

    def cash(c):
        return [
            c["case"],
            c["short_months"],
            *[value(c[k]) for k in ("draws_bn", "interest_bn", "minimum_fx_bn")],
            c["exposed_months"],
            c["status"],
        ]

    def comparison(names):
        return grid(
            [
                "Plan or stress",
                "Basket misses",
                "Draws $bn",
                "Interest paid $bn",
                "Lowest FX $bn",
                "Months exposed",
                "Result",
            ],
            [cash(full[n]) for n in names],
        )

    primary = comparison(
        [
            "Basket first",
            "No equipment credit",
            "Central with standby",
            "Four years to open",
            "Four years with standby",
            "Four years and $10bn",
            "Combined with standby",
        ]
    )
    combined = comparison(
        [
            "Delay at 9% / As proposed",
            "Delay at 9% / Invoice standby",
            "Delay at 9% / Staging alone",
            "Delay at 9% / Invoice standby + staging",
            "Delay and low FX at 9% / Invoice standby + staging",
            "Trade at 9% / Invoice standby",
            "Trade at 9% / Staged investment",
        ]
    )
    overviews = grid(
        [
            "Year",
            "Homes missing",
            "Care need met",
            "Learning hours",
            "Paid hours",
            "Water short, million m³",
            "Power short, GWh",
            "Local share of machine orders",
        ],
        [
            [
                y["year"],
                value(y["housing_gap"], 0),
                value(y["care_pct"], 1) + "%",
                value(y["learning_h"], 1),
                value(y["paid_h"], 1),
                value(y["water_short_mm3"], 0),
                value(y["unserved_gwh"], 0),
                value(100 * y["machines_local_bn"] / y["machine_orders_bn"], 1) + "%"
                if y["machine_orders_bn"]
                else "—",
            ]
            for y in runs[0][1]
            if y["year"] in (2027, 2031, 2035, 2040, 2050)
        ],
    )
    statuses = grid(
        [
            "Scenario",
            "Result",
            "Short months",
            "Late public bills¹",
            "Late equipment payments¹",
            "Exposed months",
            "Unfilled orders 2027–30 $bn",
            "2050 purchases $/person",
        ],
        [
            [
                s["case"],
                s["status"],
                *(
                    ["—"] * 6
                    if s["failure"]
                    else [
                        s["short_months"],
                        s["treasury_arrears_months"],
                        s["late_equipment_months"],
                        s["exposed_months"],
                        value(s["early_unfilled_bn"]),
                        value(s["purchase_2050_usd"], 0),
                    ]
                ),
            ]
            for s in summary
        ],
    )
    care = grid(
        [
            "Care order and budget share",
            "Care h",
            "Need met",
            "Learning h",
            "Culture h",
            "Paid work h",
            "HDI proxy",
        ],
        [
            [
                n,
                value(y["care_hours"]),
                value(y["care_pct"], 2) + "%",
                value(y["learning_h"]),
                value(y["culture_h"]),
                value(y["paid_h"], 1),
                value(y["hdi"], 4),
            ]
            for s, annual, _ in runs
            if (n := s["case"]) == "Basket first" or n.startswith("Full care")
            for y in [annual[-1]]
        ],
    )
    accounts = grid(
        [
            "Year",
            "Central draws",
            "Principal",
            "Interest",
            "Balance",
            "Delayed build draws",
            "Principal",
            "Interest",
            "Balance",
        ],
        [
            [
                a["year"],
                *[
                    value(v[k])
                    for v in (a, b)
                    for k in ("draw_bn", "principal_bn", "interest_bn", "debt_bn")
                ],
            ]
            for a, b in zip(
                runs[0][1],
                next(ys for s, ys, _ in runs if s["case"] == "Four years with standby"),
                strict=True,
            )
            if a["debt_bn"] + b["debt_bn"] + a["principal_bn"] + b["principal_bn"] > 1e-6
        ],
    )
    treasury = grid(
        [
            "Year",
            "Collected",
            "Gross loans",
            "Principal",
            "Interest",
            "IQD retired",
            "Closing public debt",
            "FX loan service / exports",
        ],
        [
            [
                y["year"],
                *[
                    value(y[k])
                    for k in (
                        "treasury_revenue_bn",
                        "treasury_borrowed_bn",
                        "treasury_principal_bn",
                        "treasury_interest_bn",
                        "public_retired_bn",
                        "treasury_debt_bn",
                    )
                ],
                value(100 * (y["principal_bn"] + y["interest_bn"]) / y["exports_bn"]) + "%"
                if y["exports_bn"]
                else "—",
            ]
            for y in runs[0][1]
            if y["year"] <= 2036 or y["year"] in (2040, 2050)
        ],
    )
    page = ROOT / "NATIONAL_RECORD.md"
    doc = ROOT / "docs/iraq-sustainability.md"
    data = ROOT / "docs/data"
    return {
        page: replace_tables(page.read_text(), {"security-check": primary}),
        doc: replace_tables(
            doc.read_text(),
            dict(
                funding=primary,
                compound=combined,
                development=overviews,
                care=care,
                stress=statuses,
                repayments=accounts,
                treasury=treasury,
            ),
        ),
        data / "iraq-security.csv": table([fields | row for row in summary]),
        data / "iraq-security-years.csv": table(years),
        data / "iraq-security-months.csv": table(months),
        data / "iraq-security-cases.json": json.dumps(cases, indent=2, allow_nan=False) + "\n",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    cases = experiments()
    runs = results(cases, args.jobs)
    for path, content in publication(cases, runs).items():
        if path.is_file() and content == path.read_text():
            continue
        if args.check:
            raise SystemExit(f"Stale protection review in {path.relative_to(ROOT)}")
        path.write_text(content)
    for name in ("Cleared", "Exposed", "Unsettled", "Missed", "Incomplete"):
        print(name, sum(s["status"] == name for s, _, _ in runs))


if __name__ == "__main__":
    main()
