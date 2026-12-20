"""Compare national machine-building policies with the same residents and opening assets."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum

from national_statements import grid, replace_tables
from render_readme import ROOT, table
from iraq.life import machine_terms, replay
from iraq.life.machine_tools import TOOLS
from iraq.life.handover_report import national_rows
from iraq.life.security import assess
from iraq.life.settlement import InputShortfall
from worker_transition import sustained


def paths():
    for name, adjust in (
        ("Iraqi toolmaking", {}),
        ("Import precision tools", dict(procurement="import")),
        ("Local assembly", dict(procurement="assembly")),
        ("Price ranking alone", dict(priority=False)),
        ("Last orders only", dict(anticipate=False)),
        ("Price ranking and last orders", dict(priority=False, anticipate=False)),
        ("Twice the machining", dict(machining=2)),
        ("Four times the machining", dict(machining=4)),
        ("Four times machining, wider allowance", dict(machining=4, allowance_pct=30)),
        ("Parity required", dict(allowance_pct=0)),
        ("Half the buyers", dict(orders=50)),
        ("No documented orders", dict(documented_orders=[])),
        ("Half private hours from 2035", dict(take_up=0.5, take_up_from=2035)),
        ("No added automation scope", dict(scope_gain=0)),
        ("Imported tools, chip shock", dict(procurement="import", technology_path="chips")),
        ("Assembly, chip shock", dict(procurement="assembly", technology_path="chips")),
        ("Iraqi toolmaking, chip shock", dict(technology_path="chips")),
        ("Wider trade disruption", dict(technology_path="embargo")),
        (
            "Faster, financial rule only",
            dict(
                protect_quantities=False,
                ai={"2027": "extensive", "2032": "near"},
                robotics={"2027": "extensive", "2037": "near"},
            ),
        ),
        (
            "Faster AI and robots",
            dict(
                ai={"2027": "extensive", "2032": "near"}, robotics={"2027": "extensive", "2037": "near"}
            ),
        ),
    ):
        t = machine_terms()
        p = t["policy"]
        for k, v in adjust.items():
            if k == "orders":
                t["changes"][k] = v
            else:
                for group in ("machine_tools", "technology_progress", "local_technology", "competition"):
                    if k in p[group]:
                        p[group][k] = v
                        break
                else:
                    p[k] = v
        yield name, t


def run(pair):
    name, t = pair
    try:
        result = replay(**t)
    except InputShortfall as error:
        return dict(case=name, stop=str(error)), [], []
    months = list(national_rows(result))
    checks = assess(result)
    shops = [dict(case=name, **r) for r in result["programme_machine_tools"]]
    totals = []
    for i, y in enumerate(result["national"][1:]):
        year = y["year"]
        period = months[i * 12 : (i + 1) * 12]
        dec = period[-1]
        lines = [r for r in shops if r["year"] == year]
        tool = next(r for r in lines if r["line"] == TOOLS.name)

        def total(field):
            return fsum(r[field] for r in lines)

        bills = result["programme_monthly"][i * 12 : (i + 1) * 12]
        builders = y["source_machines_orders_bn"]
        local = y["source_machines_bn"]
        components = local - y["source_machine_saving_bn"]
        fx = builders - local + components
        technology = {}
        for family in ("ai", "robotics"):
            tasks = [
                r for r in result["programme_automation"] if r["year"] == year and r["family"] == family
            ]

            def invoices(key):
                return fsum(r[key] for r in tasks)

            technology.update(
                {
                    family + "_equipment_local_iqd_tn": invoices("system_local_m") * dec["rate"] / 1e6,
                    family + "_equipment_fx_bn": invoices("system_fx_m") / 1000,
                    family + "_equipment_parts_bn": invoices("parts_import_m") / 1000,
                    family + "_controlled_orders_bn": invoices("controlled_invoice_m") / 1000,
                    family + "_managed_h": invoices("managed_h"),
                    family + "_installed_h": invoices("installed_h"),
                }
            )
        totals.append(
            dict(
                case=name,
                year=year,
                builder_orders_bn=builders,
                builder_local_bn=local,
                builder_import_bn=builders - local,
                builder_parts_bn=components,
                builder_fx_bn=fx,
                builder_local_iqd_tn=(builders - fx) * dec["rate"] / 1000,
                precision_orders_bn=tool["requested_bn"],
                precision_output_bn=tool["delivered_bn"],
                precision_on_local_bn=tool["made_on_iraqi_tools_bn"],
                shops_orders_bn=total("requested_bn"),
                shops_output_bn=total("delivered_bn"),
                shops_on_local_bn=total("made_on_iraqi_tools_bn"),
                shop_capital_bn=total("capital_bn"),
                shop_available_bn=total("available_bn"),
                shops_retired_bn=total("retired_bn"),
                shops_installed_next_bn=total("installed_next_bn"),
                shop_h=total("tool_h"),
                shop_gwh=total("power_gwh"),
                shop_mm3=total("water_mm3"),
                utility_short_bn=total("utility_short_bn"),
                tools_for_shops_bn=total("tool_orders_bn"),
                local_tools_for_shops_bn=total("tool_local_bn"),
                equipment_local_iqd_tn=(total("hardware_bn") - total("hardware_fx_bn"))
                * dec["rate"]
                / 1000,
                equipment_fx_bn=total("hardware_fx_bn"),
                **technology,
                conditional_hdi=y["hdi_conditional"],
                real_gdp_bn=y["annual_real_gdp_bn"],
                exports_bn=y["exports_bn"],
                imports_bn=y["imports_bn"],
                closing_fx_bn=y["closing_fx_bn"],
                people=dec["people"],
                purchases_each_usd=y["annual_household_use_per_resident_usd"],
                paid_fte=dec["paid_fte"],
                paid_h_per_person=fsum(m["paid_h"] for m in period) / dec["people"],
                care_pct=100 * y["care_need_share"],
                basic_iqd=dec["base_iqd"],
                dividend_iqd=dec["dividend_iqd"],
                missed_basic_months=sum(not m["minimum_without_pay"] for m in period),
                missed_provision_months=sum(not m["provision_met"] for m in period),
                equipment_draw_bn=fsum(m["bridge_draw_m"] for m in bills) / 1000,
                equipment_interest_bn=fsum(m["bridge_interest_m"] for m in bills) / 1000,
                equipment_principal_bn=fsum(m["bridge_principal_m"] for m in bills) / 1000,
            )
        )

    def first(field):
        return next((r["year"] for r in totals if r[field] > 1e-9), "")

    return (
        dict(
            stop="",
            **totals[-1],
            first_local=first("precision_output_bn"),
            first_repeat=first("precision_on_local_bn"),
            all_builder_fx_bn=fsum(r["builder_fx_bn"] for r in totals),
            all_imports_bn=fsum(r["imports_bn"] for r in totals),
            all_equipment_draw_bn=fsum(r["equipment_draw_bn"] for r in totals),
            fx_timing_months=checks["exposed_months"],
            debt_repaid=checks["bridges_repaid"],
            first_gap=checks["first_short"],
            first_missing=checks["first_missing_goods"],
            basic_gaps=sum(r["missed_basic_months"] for r in totals),
            provision_from=sustained(months, lambda m: m["provision_met"]),
        ),
        totals,
        shops,
    )


def compare(cases):
    data = []
    for r in cases:
        if r["stop"]:
            data.append([r["case"], *(["—"] * 6), r["stop"]])
        else:
            data.append(
                [
                    r["case"],
                    f"{r['precision_output_bn']:,.1f}",
                    f"{r['precision_on_local_bn']:,.1f}",
                    f"{r['shops_output_bn']:,.1f}",
                    f"{r['all_builder_fx_bn']:,.1f}",
                    f"{r['purchases_each_usd']:,.0f}",
                    r["basic_gaps"],
                    r["provision_from"] or "Never",
                ]
            )
    return grid(
        [
            "Machine policy",
            "Precision tools, $bn",
            "On Iraqi tools, $bn",
            "Six lines, $bn",
            "Cumulative machinery FX, $bn",
            "Purchases each, $",
            "Basic gaps, months",
            "Provision from",
        ],
        data,
    )


def budget(data):
    return grid(
        [
            "Year",
            "Plant capital, $bn",
            "Tools and drives, IQD tn",
            "Tools and drives, $m FX",
            "Hours, m",
            "Power, GWh",
            "Water, million m³",
            "Precision tools, $bn",
            "On Iraqi tools, $bn",
        ],
        [
            [
                r["year"],
                f"{r['shop_capital_bn']:,.2f}",
                f"{r['equipment_local_iqd_tn']:,.3f}",
                f"{r['equipment_fx_bn'] * 1000:,.1f}",
                f"{r['shop_h'] / 1e6:,.2f}",
                f"{r['shop_gwh']:,.1f}",
                f"{r['shop_mm3']:,.2f}",
                f"{r['precision_output_bn']:,.2f}",
                f"{r['precision_on_local_bn']:,.2f}",
            ]
            for r in data
        ],
    )


def industries(plants):
    checks = {
        "Precision machine tools": "Machine fixtures, replaceable cutting heads and spindles. Demonstrate tolerances after a tool change.",
        "Electrical drives and cooling": "Integrate motors, motor controls and cooling assemblies. Test a replacement drive under load and restore control without remote access.",
        "Pumps and irrigation controls": "Machine housings and seals. Measure water delivered per kWh at a specified head.",
        "Food sorting and packing lines": "Build conveyors, optical grading stations and packing fixtures. Track rejected dates and downtime per shift.",
        "Panel assembly and inverters": "Build test fixtures, frames and controller cabinets. Record yield, service life and warranty costs.",
        "Advanced processor fabrication": "Require evidence of process yield, utilities and buyers before investment. This bid stays above the model's domestic allowance.",
    }
    rows = []
    for r in plants:
        if r["year"] == 2050:
            values = [
                f"{r[k]:,.2f}"
                for k in ("requested_bn", "delivered_bn", "made_on_iraqi_tools_bn", "capital_bn")
            ]
            rows.append([r["line"] + " in " + r["area"], checks[r["line"]], *values])
    return grid(
        [
            "Industry and location",
            "Proposed work and acceptance test",
            "Orders",
            "Iraqi deliveries",
            "Made on Iraqi tools",
            "Plant capital",
        ],
        rows,
    )


def chart(data):
    from render_readme import Figure, BLUE, TEAL, RUST, MUTED
    from math import ceil

    f = Figure(
        495,
        "IRAQ    /    INDUSTRIAL CAPACITY",
        "Who makes Iraq’s precision tools?",
        "Orders, Iraqi deliveries and deliveries made with Iraqi tools. Annual values in billions of 2024 dollars.",
    )
    years = [r["year"] for r in data]
    if years != list(range(2027, 2051)):
        raise ValueError("Incomplete machinery schedule")
    maximum = 20 * ceil(max(r["precision_orders_bn"] for r in data) / 20)
    x, y = f.axes(years, 155, 245, maximum, 20, [2027, 2030, 2035, 2040, 2045, 2050])
    for field, label, colour, left in (
        ("precision_orders_bn", "All orders", RUST, 48),
        ("precision_output_bn", "Made in Iraq", BLUE, 263),
        ("precision_on_local_bn", "Of which made using Iraqi tools", TEAL, 511),
    ):
        f.key(left, 115, label, colour, "line")
        f.line([(x(i), y(r[field])) for i, r in enumerate(data)], colour, 3.5)
    f.text(40, 454, "Annual precision-tool invoices in billions of constant 2024 dollars.", 17, MUTED)
    f.text(
        40,
        478,
        "The green line is part of domestic production. Adding the two would count the same tools twice.",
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
    cases = [dict.fromkeys(results[0][0], "") | r for r, _, _ in results]
    annual = [r for _, data, _ in results for r in data]
    by_name = {r["case"]: r for r in cases}
    featured = [
        by_name[k]
        for k in (
            "Import precision tools",
            "Local assembly",
            "Iraqi toolmaking",
            "Imported tools, chip shock",
            "Iraqi toolmaking, chip shock",
        )
    ]
    base, years, plants = results[0]
    if base["case"] != "Iraqi toolmaking" or base["stop"]:
        raise ValueError("Incomplete machine tool reference")
    targets = {
        "docs/data/iraq-machine-terms.json": json.dumps(machine_terms(), indent=2) + "\n",
        "docs/data/iraq-machine-cases.csv": table(cases),
        "docs/data/iraq-machine-annual.csv": table(annual),
        "docs/data/iraq-machine-plants.csv": table(plants),
        "docs/images/iraq-machine-tools.svg": chart(years),
    }
    for name, sections in (
        ("NATIONAL_RECORD.md", {"machine-tools": compare(featured)}),
        (
            "national/MACHINE_TOOLS.md",
            {
                "machine-tools": compare(cases),
                "machine-budget": budget(years),
                "machine-lines": industries(plants),
            },
        ),
    ):
        targets[name] = replace_tables((ROOT / name).read_text(), sections)
    for name, content in targets.items():
        file = ROOT / name
        if args.check:
            if not file.is_file() or file.read_text() != content:
                raise SystemExit("Stale machine tool accounts in " + name)
        else:
            file.write_text(content)
    print(
        len(cases),
        "national cases,",
        len(annual),
        "completed case-years,",
        len(plants),
        "reference plant-years",
    )


if __name__ == "__main__":
    main()
