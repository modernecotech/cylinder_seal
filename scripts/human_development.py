"""Rebuild the Iraqi technology register, guardrail comparisons and conditional HDI."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from national_statements import annual_accounts, grid, replace_tables, value
from render_readme import BLUE, GRID, MUTED, ROOT, RUST, TEAL, Figure, table
from iraq.life import development_terms, family_terms, replay
from iraq.life.human import IRAQ, HDI_GOAL

ACTIVE = "Iraqi technology and services"
BASE = "Earlier family plan"
SLOW = "Slower automation"


def cases():
    yield BASE, family_terms()
    yield ACTIVE, development_terms()
    for name, change in (
        (SLOW, {"task_profile": "extensive"}),
        ("Four-year rollout", {"ramp_years": 4}),
        ("Immediate rollout", {"ramp_years": 1}),
        ("Half of equipment gap tendered", {"order_fraction": 0.5}),
        ("Quarter of equipment gap tendered", {"order_fraction": 0.25}),
        ("No design contracts", {"design_share": 0}),
        ("1% of Iraqi technology work for design", {"design_share": 0.01}),
        ("5% of Iraqi technology work for design", {"design_share": 0.05}),
        ("No extension of eligible work", {"scope_gain": 0}),
        ("No public redeployment", {"public_redeployment": 0}),
        ("Half of freed public hours offered", {"public_redeployment": 0.5}),
        ("All freed public hours offered", {"public_redeployment": 1}),
        ("Quarter orders and full service offer", {"order_fraction": 0.25, "public_redeployment": 1}),
        ("No paid cover for volunteers", {"paid_cover": 0}),
        ("No volunteer shifts", {"volunteer_hours": 0}),
        ("Later social construction", {"social_completion": None}),
        ("67% foreign share of joint work", {"foreign_share": 0.67}),
        ("No additional supplier payout", {"resident_return": 0}),
        ("Existing investment settings", {"invest": 42, "eff": 4, "robot": 15}),
        ("Lower investment offer", {"invest": 42}),
        ("Higher investment offer", {"invest": 50}),
        ("4% modernisation potential", {"eff": 4}),
        ("8% modernisation potential", {"eff": 8}),
        ("25% automation offer", {"robot": 25}),
        ("65% automation offer", {"robot": 65}),
        ("No domestic price allowance", {"allowance_pct": 0}),
        ("No supplier redemption", {"family_return": 0}),
        ("No additional savings withdrawals", {"savings_rate": 0}),
        ("Quarter of spare capacity ready", {"ready_share": 0.25}),
        ("One fifth of private shifts from 2045", {"take_up_from": 2045, "take_up": 0.2}),
        ("Chips and software shock", {"technology_path": "chips"}),
        ("Shock without local control", {"technology_path": "chips", "design_share": 0}),
        ("Shock with fixed scope", {"technology_path": "chips", "scope_gain": 0}),
        ("Oil exports end in 2035", {"stop_year": 2035}),
    ):
        terms = development_terms()
        p = terms["policy"]
        for key, new in change.items():
            for target in (terms["changes"], p["local_technology"], p["prosperity"], p["competition"], p):
                if key in target or target is p:
                    target[key] = new
                    break
        yield name, terms


def calculate(pair):
    name, terms = pair
    run = replay(**terms)
    rows = []
    keys = """annual_real_gdp_bn exports_bn imports_bn minimum_fx_bn closing_fx_bn bridge_debt_bn
        annual_household_use_per_resident_usd remaining_gap investment_bn automation_bn retrofit_bn
        open_schools open_campuses open_clinics open_beds schools_investment_bn campuses_investment_bn
        clinics_investment_bn beds_investment_bn service_reassigned_h learning_delivery care_delivery
        health_index education_index income_index life_years expected_school_years mean_school_years
        gni_ppp_proxy hdi_income_only hdi_half_response hdi_conditional hdi_goal
        task_work_h required_work_h task_saved_h task_support_h task_setup_h task_gwh
        task_capital_bn ai_capital_bn robotics_capital_bn equipment_iraqi_bn equipment_fx_bn
        task_service_bn task_service_fx_bn repair_local_bn technology_return_bn
        managed_ai_h managed_robot_h installed_task_h local_module_bn design_contracts_bn
        qualification_stock_bn managed_share local_order_share eligible_share
        partnership_local_bn partnership_foreign_bn""".split()
    for i, (y, a, home) in enumerate(zip(
        run["national"][1:], run["programme_annual"], annual_accounts(run), strict=True
    )):
        bills = run["programme_monthly"][i*12:(i+1)*12]
        rows.append(dict(
            scenario=name, year=y["year"], population=a["population"],
            **{k: y.get(k) for k in keys},
            equipment_local_tn_iqd=y["equipment_iraqi_bn"] * 1.3,
            service_local_tn_iqd=(y["task_service_bn"] - y["task_service_fx_bn"]) * 1.3,
            service_target_funded=a["service_funded"], paid_fte=a["employment"],
            guarantee_iqd=a["guarantee_iqd"], extra_iqd=a["family_iqd"],
            real_monthly_four_iqd=4 * (a["real_credit_iqd"] + a["real_family_iqd"]),
            outstanding_iqd_tn=home["outstanding_iqd_tn"],
            short_months=sum(m["guarantee_gap_m"] > 1e-7 for m in bills),
            arrears_tn=a["guarantee_arrears_m"] * 0.0013,
            retail_index=a["retail_index"], inflation=a["inflation"],
        ))
    return name, rows, run["programme_automation"] if name == ACTIVE else []


def chart(rows):
    f = Figure(490, "HUMAN DEVELOPMENT    /    IRAQ    /    2027–2050",
               "How much can income growth achieve on its own?",
               "The dashed line is the 2050 planning goal in the improving Norway test. Income alone cannot reach it "
               "with Iraq’s opening health and education indicators. The other lines assume outcomes.")
    f.key(60, 116, "Income alone", RUST, "line")
    f.key(286, 116, "Half social response", BLUE, "line")
    f.key(560, 116, "Full assumed response", TEAL, "line")
    def x(i):
        return 93 + i * 737 / (len(rows)-1)
    def y(score):
        return 397 - (score - 0.68) * 825
    for v in (0.68, 0.76, 0.84, 0.92, HDI_GOAL):
        goal = v == HDI_GOAL
        f.line([(x(0), y(v)), (x(23), y(v))], MUTED if goal else GRID, 1.5, "6 5" if goal else "none")
        f.text(76, y(v)+5, f"{v:.3f}", 16, MUTED, 400, "end")
    for i, r in enumerate(rows):
        if r["year"] in (2027, 2030, 2035, 2040, 2045, 2050):
            f.text(x(i), 425, r["year"], 16, MUTED, 400, "middle")
    for k, color in (("hdi_conditional", TEAL), ("hdi_half_response", BLUE), ("hdi_income_only", RUST)):
        f.line([(x(i), y(row[k])) for i, row in enumerate(rows)], color, 3)
        f.text(845, y(rows[-1][k])+6, f"{rows[-1][k]:.3f}", 19, color, 700)
    f.text(32, 469, f"UNDP Iraq {IRAQ['year']} HDI {IRAQ['hdi']:.3f}. Subsequent values test assumptions about service outcomes.", 16, MUTED)
    return f.svg()


def budgets(rows):
    headers = ["Year", "Iraqi equipment, tn IQD", "Equipment FX, $bn", "Support FX, $bn",
               "Iraqi design, $bn", "Schools, campuses, clinics and beds, $bn",
               "Capacity managed in Iraq", "Conditional HDI"]
    selected = []
    for r in rows:
        if r["year"] in (2027, 2030, 2032, 2035, 2040, 2045, 2050):
            social = fsum(r[k + "_investment_bn"] for k in ("schools", "campuses", "clinics", "beds"))
            selected.append([
                r["year"], f'{r["equipment_local_tn_iqd"]:.2f}', f'{r["equipment_fx_bn"]:.2f}',
                f'{r["task_service_fx_bn"]:.2f}', f'{r["design_contracts_bn"]:.2f}', f'{social:.2f}',
                f'{r["managed_share"]:.1%}', f'{r["hdi_conditional"]:.3f}',
            ])
    return grid(headers, selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(calculate, cases()))
    paths = {name: rows for name, rows, _ in results}
    summary = []
    for name, rows in paths.items():
        y = rows[-1]
        summary.append(dict(
            scenario=name, hdi_conditional=y["hdi_conditional"], hdi_half=y["hdi_half_response"],
            income_only=y["hdi_income_only"], first_year_at_goal=next(
                (v["year"] for v in rows if v["hdi_conditional"] >= HDI_GOAL), None),
            purchases_usd=y["annual_household_use_per_resident_usd"], gdp_bn=y["annual_real_gdp_bn"],
            exports_bn=y["exports_bn"], paid_fte_m=y["paid_fte"]/1e6,
            care_pct=y["care_delivery"] * 100, learning_pct=y["learning_delivery"] * 100,
            short_months=sum(v["short_months"] for v in rows), peak_year_end_arrears_tn=max(v["arrears_tn"] for v in rows),
            closing_arrears_tn=y["arrears_tn"], outstanding_iqd_tn=y["outstanding_iqd_tn"],
            missing_homes=y["remaining_gap"], loan_bn=y["bridge_debt_bn"],
            min_fx_bn=min(v["minimum_fx_bn"] for v in rows),
            lifetime_task_bn=fsum(v["task_capital_bn"] for v in rows),
            lifetime_support_fx_bn=fsum(v["task_service_fx_bn"] for v in rows),
            lifetime_equipment_fx_bn=fsum(v["equipment_fx_bn"] for v in rows),
        ))
    columns = ["2050 sensitivity", "Conditional HDI", "Purchases per person $", "Paid work, m FTE",
               "Care delivered %", "GDP $bn", "Exports excluding crude $bn"]
    choices = {BASE, ACTIVE, SLOW, "Four-year rollout", "Immediate rollout",
               "Half of equipment gap tendered", "Quarter of equipment gap tendered", "Existing investment settings", "No public redeployment",
               "No extension of eligible work", "Chips and software shock", "Higher investment offer"}
    comparison = grid(columns, [[r["scenario"], value(r["hdi_conditional"], 3), value(r["purchases_usd"], 0),
                                 value(r["paid_fte_m"]), value(r["care_pct"], 1), value(r["gdp_bn"], 0),
                                 value(r["exports_bn"], 0)] for r in summary if r["scenario"] in choices])
    readme = ROOT / "NATIONAL_RECORD.md"
    review = ROOT / "docs/iraq-human-development.md"
    outputs = {
        review: replace_tables(review.read_text(), {"annual-technology": budgets(paths[ACTIVE])}),
        ROOT / "docs/data/iraq-human-development.csv": table([r for _, rows, _ in results for r in rows]),
        ROOT / "docs/data/iraq-guardrails.csv": table(summary),
        ROOT / "docs/data/iraq-technology.csv": table([r for _, _, tasks in results for r in tasks]),
        ROOT / "docs/diagrams/iraq-human-development.svg": chart(paths[ACTIVE]),
        readme: replace_tables(readme.read_text(), {"human-development": comparison}),
    }
    for path, data in outputs.items():
        if path.exists() and path.read_text() == data:
            continue
        if args.check:
            raise SystemExit(f"Stale comparison in {path.relative_to(ROOT)}")
        path.write_text(data)
    print(f"{len(paths)} paths, {sum(map(len, paths.values()))} years and 12 task families")


if __name__ == "__main__":
    main()
