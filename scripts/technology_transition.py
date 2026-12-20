"""Rebuild the national AI and robotics paths with shared household and FX accounts."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum, ceil

from national_statements import grid, replace_tables
from render_readme import ROOT, Figure, BLUE, TEAL, RUST, MUTED, table
from iraq.life import technology_terms, replay
from iraq.life.handover_report import national_rows
from iraq.life.security import assess, timing_margin
from iraq.life.settlement import InputShortfall
from iraq.life.service_tools import ROUTINES
from worker_transition import sustained


def paths():
    for label, procurement, changes in (
        ("Iraqi management", "managed", {}),
        ("Imported AI and robots", "import_systems", {}),
        ("Iraqi assembly", "assembly", {}),
        ("Managed, unchanged task scope", "managed", dict(scope_gain=0)),
        ("Managed, half the scope gain", "managed", dict(scope_gain=0.5)),
        ("Managed, no support learning", "managed", dict(learning=0)),
        ("Managed, eight-year tenders", "managed", dict(ramp_years=8)),
        (
            "Opening technology held fixed",
            "managed",
            dict(ai={"2027": "modest"}, robotics={"2027": "modest"}),
        ),
        ("AI advances alone", "managed", dict(robotics={"2027": "modest"})),
        ("Robotics advances alone", "managed", dict(ai={"2027": "modest"})),
        (
            "Faster AI and robotics",
            "managed",
            dict(
                ai={"2027": "extensive", "2032": "near"}, robotics={"2027": "extensive", "2037": "near"}
            ),
        ),
        ("Half of remaining routines", "managed", dict(routine_upgrade=0.5)),
        ("All remaining routines", "managed", dict(routine_upgrade=1)),
        ("No new care shifts", "managed", dict(rosters={})),
        ("More routines without new care shifts", "managed", dict(rosters={}, routine_upgrade=0.5)),
        ("Half buyer pool", "managed", dict(orders=50)),
        ("No documented buyers", "managed", dict(documented_orders=[])),
        ("Imported systems, chip shock", "import_systems", dict(technology_path="chips")),
        ("Assembly, chip shock", "assembly", dict(technology_path="chips")),
        ("Managed, chip shock", "managed", dict(technology_path="chips")),
        ("Managed, chip shock and unchanged scope", "managed", dict(technology_path="chips", scope_gain=0)),
        ("Managed, trade disruption", "managed", dict(technology_path="embargo")),
        ("All machine bids imported", "import_all", {}),
        ("Half private hours offered from 2035", "managed", dict(take_up=0.5, take_up_from=2035)),
        (
            "Half hours and more routine tools",
            "managed",
            dict(take_up=0.5, take_up_from=2035, routine_upgrade=0.5),
        ),
        ("Borrow only at shortfall", "managed", dict(cover_months=0)),
        ("Twelve months of import cover", "managed", dict(cover_months=12)),
        ("Two years of import cover", "managed", dict(cover_months=24)),
    ):
        t = technology_terms()
        p = t["policy"]
        progress = p["technology_progress"]
        progress["procurement"] = procurement
        for k, v in changes.items():
            if k in progress:
                progress[k] = v
            elif k in p["local_technology"]:
                p["local_technology"][k] = v
            elif k == "rosters":
                p["care_staffing"][k] = v
            elif k == "cover_months":
                p["industry"][k] = v
            elif k == "orders":
                t["changes"][k] = v
            else:
                p[k] = v
        yield label, t


def run(pair):
    label, terms = pair
    try:
        result = replay(**terms)
    except InputShortfall as error:
        return dict(case=label, stop=str(error)), []
    checks = assess(result)
    months = list(national_rows(result))
    rows = []
    for y in result["national"][1:]:
        year = y["year"]
        block = months[(year - 2027) * 12 : (year - 2026) * 12]
        dec = block[-1]
        machines = [r for r in result["programme_automation"] if r["year"] == year]
        services = [r for r in result["programme_services"] if r["year"] == year]
        rate = dec["rate"] / 1e6  # millions of model USD to trillions of IQD

        def total(key):
            return fsum(r[key] for r in block)

        invoices = result["programme_monthly"][(year - 2027) * 12 : (year - 2026) * 12]

        def total_fx(key):
            return fsum(m[key] for m in invoices) / 1000

        row = dict(
            case=label,
            year=year,
            equipment_draw_bn=total_fx("bridge_draw_m"),
            equipment_interest_bn=total_fx("bridge_interest_m"),
            equipment_principal_bn=total_fx("bridge_principal_m"),
            timing_exposure_months=sum(timing_margin(m) < -1e-6 for m in invoices),
            worst_opening_fx_margin_bn=min(map(timing_margin, invoices)) / 1000,
            people=dec["people"],
            real_gdp_bn=y["annual_real_gdp_bn"],
            purchases_each_usd=y["annual_household_use_per_resident_usd"],
            exports_bn=y["exports_bn"],
            reserves_bn=y["closing_fx_bn"],
            all_builder_machine_fx_bn=y["source_machines_orders_bn"] - y["source_machine_saving_bn"],
            capital_fx_bn=y["equipment_fx_bn"],
            service_fx_bn=y["task_service_fx_bn"],
            capital_local_iqd_tn=y["equipment_iraqi_bn"] * 1000 * rate,
            service_local_iqd_tn=(y["task_service_bn"] - y["task_service_fx_bn"]) * 1000 * rate,
            design_iqd_tn=y["design_contracts_bn"] * 1000 * rate,
            managed_pct=100 * y["managed_share"],
            eligible_pct=100 * y["eligible_share"],
            grid_capital_bn=y["grid_capital_bn"],
            grid_completed_mw=y["grid_completed_mw"],
            task_and_grid_water_mm3=y["task_water_mm3"],
            task_power_gwh=y["task_gwh"],
            task_and_grid_support_h=y["task_support_h"],
            task_hours_saved_pct=100 * dec["net_hours_share"],
            conditional_hdi=y["hdi_conditional"],
            paid_fte=dec["paid_fte"],
            paid_h=total("paid_h"),
            paid_h_per_person=total("paid_h") / dec["people"],
            care_posts_fte=dec["care_posts_fte"],
            care_pct=100 * y["care_need_share"],
            care_gap_h=total("care_gap_h"),
            service_machine_h=fsum(r["machine_h"] for r in services if r["activity"] in ROUTINES),
            service_tool_fx_bn=y["service_tools_bn"] - y["source_service_saving_bn"],
            missed_basic_months=sum(not r["minimum_without_pay"] for r in block),
            missed_care_months=sum(not r["care_met"] for r in block),
            missed_provision_months=sum(not r["provision_met"] for r in block),
            base_iqd=dec["base_iqd"],
            dividend_iqd=dec["dividend_iqd"],
            bridge_iqd_tn=total("paid_m") * rate,
            care_premium_iqd_tn=total("care_premium_m") * rate,
            unpaid_iqd_tn=dec["outstanding_m"] * rate,
        )
        for kind in ("ai", "robotics"):
            subset = [r for r in machines if r["family"] == kind]
            for field in (
                "local_invoice_m",
                "controlled_invoice_m",
                "finished_import_m",
                "parts_import_m",
                "system_fx_m",
                "service_fx_m",
                "managed_h",
                "installed_h",
                "orders_h",
                "retired_h",
                "attempt_h",
                "review_h",
                "error_h",
                "saved_h",
                "gwh",
            ):
                row[kind + "_" + field] = fsum(r[field] for r in subset)
            row[kind + "_local_iqd_tn"] = fsum(r["system_local_m"] for r in subset) * rate
        rows.append(row)
    return dict(
        case=label,
        stop="",
        **{k: v for k, v in rows[-1].items() if k != "case"},
        short_months=sum(r["missed_basic_months"] for r in rows),
        provision_from=sustained(months, lambda m: m["provision_met"]),
        fx_timing_months=checks["exposed_months"],
        worst_timing_month=checks["worst_timing_month"],
        minimum_timing_margin_bn=checks["minimum_timing_margin_bn"],
        total_equipment_draw_bn=fsum(r["equipment_draw_bn"] for r in rows),
        total_equipment_principal_bn=fsum(r["equipment_principal_bn"] for r in rows),
        total_equipment_interest_bn=fsum(r["equipment_interest_bn"] for r in rows),
        equipment_repaid=checks["bridges_repaid"],
        care_short_months=sum(r["missed_care_months"] for r in rows),
        equipment_and_service_fx_bn=fsum(r["capital_fx_bn"] + r["service_fx_bn"] for r in rows),
        all_machine_fx_bn=fsum(r["all_builder_machine_fx_bn"] for r in rows),
        bridge_and_premiums_iqd_tn=fsum(r["bridge_iqd_tn"] + r["care_premium_iqd_tn"] for r in rows),
    ), rows


def comparison(cases):
    rows = []
    for r in cases:
        if r["stop"]:
            rows.append([r["case"], "—", "—", "—", "—", "—", "—", "—", r["stop"]])
        else:
            rows.append(
                [
                    r["case"],
                    f"{r['equipment_and_service_fx_bn']:,.1f}",
                    f"{r['paid_fte'] / 1e6:.2f}",
                    f"{r['care_posts_fte'] / 1e6:.2f}",
                    f"{r['purchases_each_usd']:,.0f}",
                    f"{r['dividend_iqd']:,.0f}",
                    r["short_months"],
                    r["fx_timing_months"],
                    r["provision_from"] or "Never",
                ]
            )
    return grid(
        [
            "Technology case",
            "System FX, $bn",
            "Paid FTE, m",
            "Extra care FTE, m",
            "Purchases each, $",
            "Dividend IQD",
            "Basic gaps, months",
            "FX timing, months",
            "Continuous provision from",
        ],
        rows,
    )


def budgets(data):
    rows = []
    for r in data:
        if r["case"] != "Iraqi management":
            continue
        rows.append(
            [
                r["year"],
                f"{r['ai_local_iqd_tn']:.3f}",
                f"{r['ai_system_fx_m']:,.1f}",
                f"{r['robotics_local_iqd_tn']:.3f}",
                f"{r['robotics_system_fx_m']:,.1f}",
                f"{r['ai_parts_import_m'] + r['robotics_parts_import_m']:,.1f}",
                f"{r['service_local_iqd_tn']:.3f}",
                f"{r['service_fx_bn'] * 1000:,.1f}",
                f"{r['managed_pct']:.1f}%",
                f"{r['paid_h_per_person']:,.0f}",
                r["missed_care_months"],
            ]
        )
    return grid(
        [
            "Year",
            "AI IQD tn",
            "AI $m",
            "Robots IQD tn",
            "Robots $m",
            "Of which parts $m",
            "Upkeep IQD tn",
            "Upkeep $m",
            "Managed",
            "Hours each",
            "Care gaps, months",
        ],
        rows,
    )


def graphic(data):
    f = Figure(
        484,
        "IRAQ    /    NATIONAL TECHNOLOGY TRANSITION",
        "How many hours of paid work remain?",
        "Annual paid hours per resident. The denominator includes everyone, including children.",
    )
    names = ("Iraqi assembly", "Iraqi management", "Half of remaining routines")
    series = [[r["paid_h_per_person"] for r in data if r["case"] == name] for name in names]
    if any(len(s) != 24 for s in series):
        raise ValueError("Incomplete work comparison")
    maximum = 100 * ceil(max(map(max, series)) / 100)
    years = range(2027, 2051)
    x, y = f.axes(years, 148, 236, maximum, 100, [2027, 2030, 2035, 2040, 2045, 2050])
    for i, (name, color, values) in enumerate(zip(names, (RUST, BLUE, TEAL), series, strict=True)):
        f.key((50, 305, 587)[i], 117, name, color, "line")
        f.line([(x(j), y(v)) for j, v in enumerate(values)], color, 3.5)
    f.text(
        38, 447, "Annual hours per resident, including children and people outside paid work.", 17, MUTED
    )
    f.text(
        38,
        469,
        "The third case adds equipment for routine service work to the Iraqi management case.",
        16,
        MUTED,
    )
    return f.svg()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(run, paths()))
    outcomes = [dict.fromkeys(results[0][0], "") | summary for summary, _ in results]
    annual = [r for _, rows in results for r in rows]
    targets = {
        "docs/data/iraq-technology-transition.csv": table(annual),
        "docs/data/iraq-technology-cases.csv": table(outcomes),
        "docs/data/iraq-technology-terms.json": json.dumps(technology_terms(), indent=2) + "\n",
        "docs/images/iraq-technology-work.svg": graphic(annual),
    }
    by_case = {r["case"]: r for r in outcomes}
    featured = [
        by_case[name]
        for name in (
            "Imported AI and robots",
            "Iraqi assembly",
            "Managed, unchanged task scope",
            "Iraqi management",
            "Half of remaining routines",
        )
    ]
    for name, sections in (
        ("NATIONAL_RECORD.md", {"technology-paths": comparison(featured)}),
        (
            "national/TECHNOLOGY.md",
            {"technology-paths": comparison(outcomes), "technology-budgets": budgets(annual)},
        ),
    ):
        targets[name] = replace_tables((ROOT / name).read_text(), sections)
    for name, content in targets.items():
        path = ROOT / name
        if args.check:
            if not path.is_file() or path.read_text() != content:
                raise SystemExit(f"Stale technology comparison in {name}")
        else:
            path.write_text(content)
    print(len(outcomes), "national paths,", len(annual), "completed case-years")


if __name__ == "__main__":
    main()
