"""Replay the Iraq-wide handover and its sensitivities."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from national_statements import grid, replace_tables
from render_readme import ROOT, table
from iraq.life import default_terms, handover_terms, replay, shared_terms
from iraq.life.handover_report import reader, national_rows
from iraq.life.security import assess
from iraq.life.settlement import InputShortfall


def cases():
    for label, change in (
        ("Managed handover", {}),
        ("Include dividend in taper", dict(count_dividend=True)),
        ("Legacy birth path", dict(population="fall1")),
        ("Census endpoint", dict(population="iraq2050")),
        (
            "Declining population stress",
            dict(population="fall1", birthChange=-6, deathChange=5, migration=-300),
        ),
        ("Documented buyers only", dict(documented_orders=[])),
        ("Gradual installation", dict(task_profile="modest")),
        ("Extensive automation", dict(task_profile="extensive")),
        ("No reserve", dict(reserve_cycles=0)),
        ("Two reserve cycles", dict(reserve_cycles=2)),
        ("No voluntary transfers", dict(transfer_uptake=0)),
        ("Half taper", dict(taper=0.5)),
        ("Quarter taper", dict(taper=0.25)),
        ("Half buyer pool", dict(orders=50)),
        ("Lower foreign collections", dict(collection=0.85, fx_factor=0.5)),
        ("Chip shortage", dict(technology_path="chips")),
        ("No optional family deliveries", dict(family_orders=0)),
        (
            "Higher local prices",
            dict(
                local=dict(Nineveh=dict(price=1.25, access=1, wait_days=3, agreed_days=7, quality=True))
            ),
        ),
        (
            "Delayed care",
            dict(local=dict(Anbar=dict(price=1, access=1, wait_days=30, agreed_days=7, quality=True))),
        ),
        ("Missed food order", dict(basket_stock={"2035-06": {"Food and eating at home": 0}})),
        ("Half assessment collected", dict(collection_rate=0.5)),
        ("No assessment collected", dict(collection_rate=0)),
        ("80 percent wage replacement", dict(replacement_rate=0.8)),
        (
            "Higher prices nationwide",
            dict(local=dict(Iraq=dict(price=1.25, access=1, wait_days=3, agreed_days=7, quality=True))),
        ),
        ("No new buyers", dict(orders=0)),
        ("No pay-protected care transfers", dict(paid_transfers=False)),
        ("Half transfer uptake", dict(transfer_uptake=0.5)),
        ("Half care recruitment uptake", dict(recruitment=0.5)),
        ("No care recruitment", dict(recruitment=0)),
        ("No mentor capacity for care", dict(mentor_share=0)),
        ("Longer care preparation", dict(mentor_hours=160)),
        ("Flat monthly water schedule", dict(seasonal_water=False)),
        ("No priority for unconnected homes", dict(targeted_upgrades=0)),
        ("Original equipment facility", dict(original_credit=True)),
        ("Filed receipts only", dict(employer_returns=[])),
        ("Rostered shifts only", dict(rosters={})),
        ("Filed receipts and rostered shifts", dict(employer_returns=[], rosters={})),
        ("All three registers empty", dict(employer_returns=[], rosters={}, documented_orders=[])),
    ):
        terms = handover_terms()
        policy = terms["policy"]
        for k, v in change.items():
            if k == "original_credit":
                policy["industry"]["line_bn"] = handover_terms(expand=False)["policy"]["industry"][
                    "line_bn"
                ]
                continue
            if k == "recruitment":
                policy["care_staffing"]["take_up"] = v
                continue
            target = (
                terms
                if k == "population"
                else policy["handover"]
                if k in policy["handover"] or k == "employer_returns"
                else policy["care_staffing"]
                if k in policy["care_staffing"] or k == "rosters"
                else terms["changes"]
                if k in ("orders", "birthChange", "deathChange", "migration")
                else policy
            )
            target[k] = v
        yield label, terms
    yield "Prior handover", handover_terms(expand=False)


def period(r):
    return f"{r['year']}-{r['month']:02d}"


def sustained(rows, qualifies):
    """First month of the final continuous successful run, including December 2050."""
    last = max((i for i, r in enumerate(rows) if not qualifies(r)), default=-1)
    return period(rows[last + 1]) if last + 1 < len(rows) else ""


def scenario(pair):
    label, terms = pair
    try:
        run = replay(**terms)
    except InputShortfall as error:
        return dict(case=label, stop=str(error)), [], [], []
    rows = list(national_rows(run))
    months = run["programme_monthly"]
    local = run["programme_regional_provision"]

    def total(key):
        return fsum(r[key] for r in rows)

    end = run["national"][-1]
    claims = [r for r in rows if r["due_m"] > 1e-6]
    security = assess(run)
    summary = dict(
        case=label,
        stop="",
        opening_people=rows[0]["people"],
        end_people=rows[-1]["people"],
        annual_purchases_per_person=end["annual_household_use_per_resident_usd"],
        annual_purchases_bn=end["annual_household_use_per_resident_usd"] * rows[-1]["people"] / 1e9,
        end_net_hours_share=rows[-1]["net_hours_share"],
        resident_months=total("people"),
        short_months=security["short_months"],
        local_short_months=sum(not r["financial_coverage"] for r in rows),
        short_resident_months=total("short_people"),
        care_pct=end["care_need_share"] * 100,
        financial_from=sustained(rows, lambda r: r["financial_coverage"]),
        minimum_without_pay_from=sustained(rows, lambda r: r["minimum_without_pay"]),
        care_from=sustained(rows, lambda r: r["care_met"]),
        provision_from=sustained(rows, lambda r: r["provision_met"]),
        provision_short_months=sum(not r["provision_met"] for r in rows),
        independent_from=sustained(
            rows,
            lambda r: r["provision_met"] and max(r["due_m"], r["paid_m"], r["outstanding_m"]) < 1e-6,
        ),
        without_wage_protection_from=sustained(
            rows,
            lambda r: r["provision_met"]
            and max(r["due_m"], r["paid_m"], r["outstanding_m"], r.get("care_premium_m", 0)) < 1e-6,
        ),
        extra_care_payroll_m=fsum(r.get("care_hire_pay_m", 0) for r in rows),
        premium_m=fsum(r.get("care_premium_m", 0) for r in rows),
        end_care_posts_fte=rows[-1].get("care_posts_fte", 0),
        end_care_transfers_fte=rows[-1].get("care_transfer_fte", 0),
        end_premium_m=rows[-1].get("care_premium_m", 0),
        fx_timing_months=security["exposed_months"],
        payroll_m=total("payroll_m"),
        support_m=total("paid_m"),
        contributions_m=total("contribution_m"),
        closing_reserve_m=rows[-1]["closing_reserve_m"],
        peak_unpaid_m=max(r["outstanding_m"] for r in rows),
        training_cost_m=total("training_cost_m"),
        training_completions=total("completed"),
        linked_resident_months=total("linked_residents"),
        dividend_paid_m=total("dividend_m"),
        end_common_m=rows[-1]["common_m"],
        peak_protected_fte=max(r["exposed_fte"] for r in rows),
        last_due=period(claims[-1]) if claims else "",
        end_due_m=rows[-1]["due_m"],
        end_outstanding_m=rows[-1]["outstanding_m"],
        end_paid_fte=rows[-1]["paid_fte"],
        base_iqd=rows[-1]["base_iqd"],
        dividend_iqd=rows[-1]["dividend_iqd"],
        common_iqd=rows[-1]["common_iqd"],
        foreign_wages_m=total("foreign_wage_usd_m"),
        transfers_m=total("remittance_usd_m"),
        converted_m=total("sold_usd_m"),
        held_m=rows[-1]["closing_usd_m"],
        reserves_bn=end["closing_fx_bn"],
        exports_bn=end["exports_bn"],
        physical_access="unverified",
    )
    annual = []
    areas = []
    for y in run["national"][1:]:
        year = y["year"]
        block = [m for m in months if m["year"] == year]
        people = [r for r in rows if r["year"] == year]
        dec = people[-1]
        fields = """whole_additional dividend_paid net_productive dividend_reserved elective_delivery worker_payroll worker_bridge worker_rights personal_conversion process_saving price_pass
        net_gain gain_replacement gain_workers gain_public gain_common gain_dividend_paid gain_unassigned
        private_earnings seller_collected seller_inputs seller_fees seller_shortfall seller_net_fx export_payroll_exchange export_payroll_iqd seller_other_fx
        exports imports foreign_returns net_financing bridge_draw bridge_principal bridge_interest"""
        annual.append(
            dict(
                case=label,
                year=year,
                people=dec["people"],
                paid_fte=dec["paid_fte"],
                protected_fte=dec["exposed_fte"],
                net_hours_share=dec["net_hours_share"],
                basic_iqd=dec["base_iqd"],
                dividend_iqd=dec["dividend_iqd"],
                common_iqd=dec["common_iqd"],
                children=dec["children"],
                working_age=dec["working_age"],
                older=dec["older"],
                households_m=dec["households_m"],
                mean_household_iqd=dec["mean_household_iqd"],
                opening_reserve_m=people[0]["opening_reserve_m"],
                closing_reserve_m=dec["closing_reserve_m"],
                unpaid_m=dec["outstanding_m"],
                held_fx_m=dec["closing_usd_m"],
                opening_fx_m=block[0]["opening_fx_m"],
                closing_fx_m=block[-1]["reserves_m"],
                care_pct=y["care_need_share"] * 100,
                care_posts_fte=dec.get("care_posts_fte", 0),
                care_transfer_fte=dec.get("care_transfer_fte", 0),
                housing_gap=y["remaining_gap"],
                months_minimum_without_pay=sum(r["minimum_without_pay"] for r in people),
                months_provided=sum(r["provision_met"] for r in people),
                months_water_met=sum(r["water_met"] for r in people),
                months_power_met=sum(r["power_met"] for r in people),
                months_care_met=sum(r["care_met"] for r in people),
                **{
                    k: fsum(m[k] for m in block) if k in block[0] else ""
                    for k in "extra_care_m extra_care_fx_m care_need_h care_gap_h care_hire_h care_training_h care_hire_pay_m care_premium_m care_grid_gwh".split()
                },
                **{
                    k: fsum(r[k] for r in people)
                    for k in (
                        "paid_h",
                        "replaced_m",
                        "saved_h",
                        "reassigned_h",
                        "public_pay_m",
                        "training_cost_m",
                        "completed",
                        "contribution_m",
                        "assessment_m",
                        "due_m",
                        "child_common_m",
                        "working_age_common_m",
                        "older_common_m",
                        "common_m",
                        "foreign_wage_usd_m",
                        "remittance_usd_m",
                        "basic_m",
                        "care_m",
                        "distribution_m",
                    )
                },
                **{k + "_m": fsum(m[k + "_m"] for m in block) for k in fields.split()},
            )
        )
        if label == "Managed handover":
            for a in sorted({r["area"] for r in local}):
                records = [r for r in local if r["area"] == a and r["year"] == year]
                areas.append(
                    dict(
                        area=a,
                        year=year,
                        people=records[-1]["people"],
                        common_iqd=dec["common_iqd"],
                        annual_common_m=fsum(
                            r["common_iqd"] * r["people"] / rfx
                            for r, rfx in zip(records, [p["rate"] * 1e6 for p in people], strict=True)
                        ),
                        worst_coverage_pct=min(r["coverage"] for r in records) * 100,
                        short_months=sum(not r["financial_coverage"] for r in records),
                        physical_access="unverified",
                    )
                )
    return summary, annual, areas, rows if label == "Managed handover" else []


def comparison_tables(managed):
    """Keep the published case labels, outcomes and credit schedules on the same terms."""
    outcomes, loans = [], []
    for name, terms in (
        ("Basket first", default_terms()),
        ("Managed handover", handover_terms()),
        ("Shared prosperity", shared_terms()),
    ):
        run = managed if name == "Managed handover" else replay(**terms)
        years = run["national"][1:]
        if [y["year"] for y in years] != list(range(2027, 2051)):
            raise ValueError(f"Incomplete national comparison for {name}")
        end = years[-1]
        industry = terms["policy"]["industry"]
        outcomes.append(
            [
                name,
                f"{end['residents_m']:.2f}",
                f"{end['annual_household_use_per_resident_usd']:,.0f}",
                f"{end['exports_bn']:,.2f}",
                f"{100 * end['care_need_share']:.2f}%",
            ]
        )
        payments = [y["year"] for y in years if y["bridge_principal_bn"] > 1e-8]
        loans.append(
            [
                name,
                f"{industry['line_bn']:g}",
                industry["cover_months"],
                *(
                    f"{fsum(y[key] for y in years):,.2f}"
                    for key in ("bridge_draw_bn", "bridge_principal_bn", "bridge_interest_bn")
                ),
                f"{end['bridge_debt_bn']:,.2f}",
                max(payments, default="—"),
            ]
        )
    return (
        grid(
            [
                "2050 scenario",
                "Residents, m",
                "Purchases per resident, $",
                "Non-crude exports, $bn",
                "Care need met",
            ],
            outcomes,
        ),
        grid(
            [
                "Case",
                "Facility, $bn",
                "Cover, months",
                "Drawn, $bn",
                "Principal paid, $bn",
                "Interest paid, $bn",
                "Debt left, $bn",
                "Last principal payment",
            ],
            loans,
        ),
    )


def handover_tables(results):
    """Use each year's flows and December stocks from the national replay."""
    summary, annual, _, _ = results[0]
    if summary["case"] != "Managed handover":
        raise ValueError("Managed handover must be the opening case")
    milestones = grid(
        [
            "Year",
            "Residents, m",
            "Care met",
            "Homes short",
            "Paid work, m FTE",
            "New care pay, $bn",
            "Of which pay protection, $bn",
            "Insurance paid, $bn",
            "Basic IQD each",
            "Dividend IQD each",
        ],
        [
            [
                r["year"],
                f"{r['people'] / 1e6:.2f}",
                f"{r['care_pct']:.2f}%",
                f"{r['housing_gap']:,.0f}",
                f"{r['paid_fte'] / 1e6:.2f}",
                f"{r['care_hire_pay_m'] / 1000:.2f}",
                f"{r['care_premium_m'] / 1000:.2f}",
                f"{r['worker_bridge_m'] / 1000:.2f}",
                f"{r['basic_iqd']:,.0f}",
                f"{r['dividend_iqd']:,.0f}",
            ]
            for r in annual
            if r["year"] in (2027, 2030, 2035, 2037, 2038, 2040, 2045, 2048, 2050)
        ],
    )
    comparisons = {r["case"]: r for r, *_ in results}
    rows = []
    for label in (
        "Prior handover",
        "Managed handover",
        "Include dividend in taper",
        "80 percent wage replacement",
        "Half transfer uptake",
        "No pay-protected care transfers",
        "No voluntary transfers",
    ):
        r = comparisons[label]
        if r["stop"]:
            raise ValueError(f"Cannot publish a complete insurance comparison for {label}")
        rows.append([label, *(f"{r[k] / 1000:,.2f}" for k in ("support_m", "end_due_m", "premium_m"))])
    payments = grid(
        [
            "Full-country rule",
            "2027–50 insurance payments, $bn equivalent",
            "December 2050 due, $bn",
            "Cumulative care pay premiums, $bn",
        ],
        rows,
    )
    return milestones, payments


def evidence_tables(results):
    by_case = {r["case"]: r for r, *_ in results}
    months = results[0][3]
    work = grid(
        [
            "Managed handover",
            "Task hours saved",
            "Paid hours, m",
            "Paid work, m FTE",
            "Including extra care, m FTE",
            "Paid hours per resident",
        ],
        [
            [
                period(m),
                f"{m['net_hours_share']:.1%}",
                f"{m['paid_h'] / 1e6:,.0f}",
                f"{m['paid_fte'] / 1e6:.2f}",
                f"{m['care_posts_fte'] / 1e6:.2f}",
                f"{m['paid_h'] / m['people']:.1f}",
            ]
            for m in (months[0], min(months, key=lambda x: x["paid_h"]), months[-1])
        ],
    )
    population = []
    for label, title in (
        ("Managed handover", "UN medium anchors"),
        ("Census endpoint", "Iraq medium endpoint"),
        ("Legacy birth path", "Births falling 1% annually"),
        ("Declining population stress", "Decline stress"),
    ):
        r = by_case[label]
        if r["stop"]:
            raise ValueError(f"Incomplete population sensitivity for {label}")
        population.append(
            [
                title,
                f"{r['end_people'] / 1e6:.2f}",
                f"{r['annual_purchases_bn']:,.0f}",
                f"{r['annual_purchases_per_person']:,.0f}",
                f"{r['end_paid_fte'] / 1e6:.2f}",
                f"{r['end_care_posts_fte'] / 1e6:.2f}",
                r["provision_from"] or "Never",
            ]
        )
    demographics = grid(
        [
            "2050 population path",
            "Residents, m",
            "Purchases, $bn",
            "Purchases per resident, $",
            "Paid work, m FTE",
            "Extra care, m FTE",
            "Continuous provision from",
        ],
        population,
    )
    evidence = []
    for label, title in (
        ("Managed handover", "Managed assumptions"),
        ("Filed receipts only", "Empty employer returns"),
        ("Rostered shifts only", "Empty additional care rosters"),
        ("Documented buyers only", "Empty catalogue order book"),
        ("Filed receipts and rostered shifts", "Empty returns and care rosters"),
        ("All three registers empty", "All three empty"),
    ):
        r = by_case[label]
        if r["stop"]:
            evidence.append([title, "—", "—", "—", "—", "—", r["stop"]])
        else:
            evidence.append(
                [
                    title,
                    f"{r['contributions_m'] / 1e3:,.2f}",
                    f"{r['support_m'] / 1e3:,.2f}",
                    f"{r['end_outstanding_m'] / 1e3:,.2f}",
                    f"{r['care_pct']:.1f}%",
                    f"{r['dividend_iqd']:,.0f}",
                    r["provision_from"] or "Never",
                ]
            )
    risks = grid(
        [
            "Managed handover test",
            "Fund receipts, $bn",
            "Insurance paid, $bn",
            "Unpaid at close, $bn",
            "2050 care met",
            "Closing dividend, IQD each",
            "Continuous provision from or reason for stop",
        ],
        evidence,
    )
    return work, demographics, risks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(scenario, cases()))
    if not results[0][3]:
        raise SystemExit("National handover incomplete: " + results[0][0]["stop"])
    for stem, rows in (
        ("cases", [dict.fromkeys(results[0][0], "") | r[0] for r in results]),
        ("annual", [a for r in results for a in r[1]]),
        ("regions", results[0][2]),
        ("monthly", results[0][3]),
    ):
        file = ROOT / "docs/data" / f"iraq-worker-{stem}.csv"
        body = table(rows)
        if args.check:
            if not file.exists() or file.read_text() != body:
                raise SystemExit("Stale national table " + stem)
        else:
            file.write_text(body)
        print(file.name, len(rows))
    managed = replay(**handover_terms())
    outcomes, loans = comparison_tables(managed)
    milestones, payments = handover_tables(results)
    work, demographics, risks = evidence_tables(results)
    for name, tables in (
        ("NATIONAL_RECORD.md", {"national-cases": outcomes, "handover-years": milestones, "paid-work": work}),
        ("national/FOREIGN_EXCHANGE.md", {"case-credit": loans}),
        (
            "national/HANDOVER.md",
            {"insurance": payments, "population-paths": demographics, "evidence": risks},
        ),
    ):
        path = ROOT / name
        old = path.read_text()
        updated = replace_tables(old, tables)
        if old != updated:
            if args.check:
                raise SystemExit("Stale national comparison in " + name)
            path.write_text(updated)
    page = ROOT / "docs/iraq-worker-transition.html"
    body = reader(managed)
    if args.check:
        if not page.exists() or page.read_text() != body:
            raise SystemExit("Stale national reader")
    else:
        page.write_text(body)
    print(page.name)


if __name__ == "__main__":
    main()
