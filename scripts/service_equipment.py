"""Replay the service procurement and automation choices in the national ledger."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum

from render_readme import ROOT, table
from national_statements import grid, reconcile, replace_tables, value
from sustainability import accounts
from iraq.life import equipped_terms, provision_terms, replay, investment_schedule
from iraq.life.security import alternatives, standby
from iraq.life.service_tools import equipment, ROUTINES
from iraq.life.settlement import InputShortfall
from iraq.planning import build

BASE = "Physical provision"
PLAN = "Both changes"


def experiments():
    cases = {BASE: provision_terms()}

    def case(name, **overrides):
        t = equipped_terms()
        t["policy"].update(overrides)
        cases[name] = t
        return t

    case("Routine automation only", local_service_tools=False)
    case("Iraqi suppliers only", routine_tools=False)
    case(PLAN)
    for pct in (25, 50, 75, 100):
        case(f"{pct}% of routine savings as time off", routine_time_off=pct / 100)
    for share in (99, 98, 97, 75, 50, 25, 0):
        t = case(f"{share}% released hours available")
        t["policy"]["local_technology"]["public_redeployment"] = share / 100
    case("No volunteering", volunteer_hours=0)
    case("Slow automation", task_profile="extensive")
    case("Chip disruption", technology_path="chips")
    case("No local designs")["policy"]["local_technology"]["design_share"] = 0
    case("Higher imported content")["policy"]["sourcing"].update(raw_share=0.24, advanced_share=0.10)
    case("No equipment credit")["policy"]["industry"]["line_bn"] = 0
    cases["Invoice standby"] = standby(cases[PLAN])
    delay = case("Four years to open")
    delay["policy"]["industry"]["build_years"] = 4
    cases["Delay with staged care and imports"] = dict(alternatives(delay))[
        "No extra wallet imports / extra care after opening"
    ]
    cases["Delay with staged care, imports and investment"] = dict(alternatives(delay))[
        "Staged investment / extra care after opening"
    ]
    case("Oil exports end in 2031", stop_year=2031)
    return cases


def evaluate(pair):
    name, terms = pair
    try:
        run = replay(**terms)
    except InputShortfall as e:
        return dict(case=name, status="Incomplete", failure=str(e)), [], [], []
    score, years, months = accounts(name, terms, run)
    source = terms["policy"]["sourcing"]
    for i, (row, y) in enumerate(zip(years, run["national"][1:], strict=True)):
        window = run["programme_monthly"][i * 12 : i * 12 + 12]
        row.update(
            contracts_bn=y["contract_cost_bn"],
            service_fx_bn=y["contract_fx_bn"],
            local_iqd_tn=(y["contract_cost_bn"] - y["contract_fx_bn"]) * 1.3,
            delivered_staff_million_h=y["contract_paid_h"] / 1e6,
            equivalent_routine_million_h=y["service_routine_h"] / 1e6,
            iraqi_awards_bn=y["source_service_bn"],
            local_value_bn=y["source_service_saving_bn"],
            service_gwh=y["contract_gwh"],
            service_mm3=y["contract_mm3"],
            time_off_million_h=fsum(m.get("care_time_off_h", 0) for m in window) / 1e6,
            extra_care_routine_million_h=fsum(m.get("extra_care_routine_h", 0) for m in window) / 1e6,
        )
    end = years[-1]
    score.update(
        time_off_million_h=end["time_off_million_h"],
        service_fx_bn=end["service_fx_bn"],
        awards_bn=end["iraqi_awards_bn"],
        fx_2027_50_bn=fsum(y["service_fx_bn"] for y in years),
        routine_million_h=end["equivalent_routine_million_h"],
        purchases_usd=end["purchases_usd"],
        exports_bn=end["noncrude_exports_bn"],
        imports_bn=end["imports_bn"],
        reserve_bn=end["closing_fx_bn"],
    )
    if name != PLAN:
        return score, years, [], []
    if not score["timing_test_passed"]:
        raise ValueError("Unsettled service plan")
    # Reuse the public project accounts so the service breakdown cannot be
    # added as a second investment or use a different FX total.
    annual, _, _ = build(run, policy=terms["policy"], transfer=investment_schedule()["launch_transfer"])
    lines = []
    for r in run["programme_services"]:
        k = r["activity"]
        task, label = equipment(dict(id=k, family=r["family"]))
        made = r["tool_local_m"]
        raw = made * source["raw_share"]
        parts = made * source["advanced_share"]
        lines.append(
            dict(
                year=r["year"],
                activity=k,
                service=r["title"],
                family=r["family"],
                unit=r["unit"],
                equipment=label,
                qualification=task,
                routine_eligible=k in ROUTINES,
                delivered=r["delivered"],
                paid_h=r["paid_h"],
                voluntary_h=r["voluntary_h"],
                machine_h=r["machine_h"],
                additional_routine_h=r["routine_h"],
                gwh=r["power_gwh"],
                water_mm3=r["water_mm3"],
                contract_usd_m=r["cost_m"],
                contract_local_iqd_bn=(r["cost_m"] - r["imports_m"]) * 1.3,
                contract_fx_m=r["imports_m"],
                metered_fee_m=r["automation_m"],
                lease_m=r["lease_m"],
                equipment_bill_m=r["tool_order_m"],
                eligible_bid_m=r["tool_bid_m"],
                iraqi_award_m=made,
                local_equipment_iqd_bn=1.3 * (made - raw - parts),
                raw_fx_m=raw,
                parts_fx_m=parts,
                finished_fx_m=r["tool_order_m"] - made,
                materials_fx_m=r["imports_m"] - (r["tool_order_m"] - made + raw + parts),
            )
        )
    for row, y in zip(years, annual, strict=True):
        yr = row["year"]
        reconcile("Named service FX", yr, row["service_fx_bn"], y["named_services_fx_bn"])
        select = [r for r in lines if r["year"] == yr]
        for k in (
            "raw_fx_m",
            "parts_fx_m",
            "finished_fx_m",
            "materials_fx_m",
            "equipment_bill_m",
            "eligible_bid_m",
            "local_equipment_iqd_bn",
        ):
            row[k] = fsum(r[k] for r in select)
        reconcile(
            "Service imports",
            yr,
            row["service_fx_bn"] * 1000,
            fsum(row[k] for k in ("raw_fx_m", "parts_fx_m", "finished_fx_m", "materials_fx_m")),
        )
    for row, m in zip(months, run["programme_monthly"], strict=True):
        row.update(
            {
                key: m[key]
                for key in """contract_cost_m contract_fx_m contract_material_fx_m
                     contract_paid_h contract_voluntary_h contract_gwh contract_mm3 service_routine_h
                     care_need_h base_care_h extra_care_h care_gap_h extra_care_limit
                     service_tools_m service_tool_bid_m source_service_m source_service_saving_m
                     source_qualified_m source_delivered_m source_saved_m source_spare_m""".split()
            }
        )
    return score, years, months, lines


def publication(cases, runs):
    summary = [s for s, *_ in runs]
    base = runs[0][1]
    _, years, months, lines = next(run for run in runs if run[0]["case"] == PLAN)
    for score, history, _, _ in runs:
        if not history:
            continue
        score["years_care_below_reference"] = sum(
            x["care_pct"] + 1e-7 < y["care_pct"] for x, y in zip(history, base, strict=True)
        )
    shifts = [
        {
            k: r[k]
            for k in (
                "case",
                "year",
                "care_pct",
                "paid_h",
                "delivered_staff_million_h",
                "equivalent_routine_million_h",
                "extra_care_routine_million_h",
                "time_off_million_h",
                "service_fx_bn",
                "purchases_usd",
                "short_months",
                "timing_margin_bn",
            )
        }
        for _, history, _, _ in runs
        for r in history
    ]
    fields = dict.fromkeys((k for s in summary for k in s), "")

    def cell(row, k, d=2):
        return value(row[k], d) if row.get(k) is not None else "—"

    comparison = grid(
        [
            "2050 scenario",
            "Care need met, %",
            "Paid h/adult",
            "Service FX $bn",
            "Iraqi equipment $bn",
            "Purchases per resident $",
        ],
        [
            [
                s["case"],
                cell(s, "care_pct"),
                cell(s, "paid_h", 1),
                cell(s, "service_fx_bn"),
                cell(s, "awards_bn"),
                cell(s, "purchases_usd", 0),
            ]
            for s in summary[:8]
        ],
    )
    choices = grid(
        [
            "Plan",
            "Basket misses",
            "FX margin $bn",
            "2050 care %",
            "Years below prior care",
            "Paid h/adult in 2050",
            "Service FX 2027–50 $bn",
            "Result",
        ],
        [
            [
                s["case"],
                cell(s, "short_months", 0),
                cell(s, "minimum_timing_margin_bn"),
                cell(s, "care_pct"),
                cell(s, "years_care_below_reference", 0),
                cell(s, "paid_h", 1),
                cell(s, "fx_2027_50_bn"),
                s["status"],
            ]
            for s in summary
        ],
    )
    bills = grid(
        [
            "Year",
            "Local IQD tn",
            "Service FX $bn",
            "Iraqi awards $bn",
            "Raw FX $bn",
            "Parts FX $bn",
            "Care %",
            "Paid h/adult",
        ],
        [
            [
                y["year"],
                value(y["local_iqd_tn"]),
                value(y["service_fx_bn"]),
                value(y["iraqi_awards_bn"]),
                value(y["raw_fx_m"] / 1000, 3),
                value(y["parts_fx_m"] / 1000, 3),
                value(y["care_pct"]),
                value(y["paid_h"], 1),
            ]
            for y in years
        ],
    )
    routines = grid(
        [
            "Service",
            "Equipment",
            "Additional routine hours, millions",
            "Iraqi award $m",
            "Remaining FX $m",
        ],
        [
            [
                r["service"],
                r["equipment"],
                value(r["additional_routine_h"] / 1e6, 3),
                value(r["iraqi_award_m"]),
                value(r["contract_fx_m"]),
            ]
            for r in lines
            if r["routine_eligible"] and r["year"] == 2050
        ],
    )
    data = ROOT / "docs/data"
    front = ROOT / "NATIONAL_RECORD.md"
    doc = ROOT / "docs/iraq-service-equipment.md"
    return {
        front: replace_tables(front.read_text(), dict(equipment=comparison)),
        doc: replace_tables(doc.read_text(), dict(bills=bills, choices=choices, routines=routines)),
        data / "iraq-service-equipment-terms.json": json.dumps(cases[PLAN], indent=2, allow_nan=False)
        + "\n",
        data / "iraq-service-equipment-cases.json": json.dumps(cases, indent=2, allow_nan=False) + "\n",
        data / "iraq-service-shifts.csv": table(shifts),
        data / "iraq-service-time-off.json": json.dumps(
            cases["50% of routine savings as time off"], indent=2, allow_nan=False
        )
        + "\n",
        data / "iraq-service-equipment.csv": table([fields | s for s in summary]),
        data / "iraq-service-equipment-years.csv": table(years),
        data / "iraq-service-equipment-months.csv": table(months),
        data / "iraq-service-equipment-orders.csv": table(lines),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    cases = experiments()
    with ProcessPoolExecutor(args.jobs) as pool:
        runs = list(pool.map(evaluate, cases.items()))
    for path, content in publication(cases, runs).items():
        if path.is_file() and path.read_text() == content:
            continue
        if args.check:
            raise SystemExit(f"Stale service equipment results in {path.relative_to(ROOT)}")
        path.write_text(content)
    print(len(cases), "service scenarios checked")


if __name__ == "__main__":
    main()
