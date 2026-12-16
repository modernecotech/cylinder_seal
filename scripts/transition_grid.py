"""Reproduce the 100 transition settings in the 32886a8 review and trace neighbouring paths."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from render_readme import ROOT, table
from iraq.life import equipped_terms, replay
from iraq.life.security import assess, refinements, standby
from iraq.life.settlement import InputShortfall


def points():
    # The review varies settings together. Count an overlapping point only once.
    cases = [
        (i, j, 20, False) for i in (38, 42, 46, 48, 50, 52, 54, 56, 58, 60) for j in (0, 25, 50, 85)
    ]
    cases += [(52, 85, v, f) for f in (False, True) for v in (20, 22, 25, 30, 35, 40, 50, 70, 90, 100)]
    cases += [(i, j, 20, False) for i in range(40, 45) for j in (25, 45, 50, 55, 75)]
    cases += [(i, 50, v, f) for i in (42, 41) for v in (18, 20, 22, 30, 100) for f in (True, False)]
    yield from dict.fromkeys(cases)


def terms(point):
    i, j, take, slow = point
    t = equipped_terms()
    t["changes"]["invest"] = i
    p = t["policy"]
    p["local_technology"]["public_redeployment"] = 0.5
    p.update(take_up=take / 100, take_up_from=2034, import_fallback=j / 100)
    if slow:
        p["task_profile"] = "extensive"
    return t


def evaluate(entry):
    study, point, legacy = entry
    i, j, take, slow = point
    row = dict(
        study=study,
        investment_pct=i,
        fallback_pct=j,
        take_up_pct=take,
        automation="extensive" if slow else "near",
    )
    try:
        settings = terms(point)
        if legacy:
            settings["policy"]["staffing"] = "legacy"
        run = replay(**settings)
    except InputShortfall as exc:
        return row | {"failure": str(exc)}, [], []
    score = assess(run)
    last = run["national"][-1]
    ms = run["programme_monthly"]
    row.update(
        {
            k: score[k]
            for k in (
                "financial_short_months",
                "goods_short_months",
                "first_missing_goods",
                "short_months",
                "first_short",
                "treasury_arrears_months",
                "late_equipment_months",
                "bridges_repaid",
                "minimum_timing_margin_bn",
                "timing_test_passed",
                "years_with_housing_gap",
                "months_short_farm",
                "months_short_essential_power",
                "years_with_unserved_power",
                "months_short_care",
                "universal_access_verified",
            )
        }
    )
    years = run["national"]
    growth = {
        y["year"]: 100 * (y["annual_real_gdp_bn"] / prior["annual_real_gdp_bn"] - 1)
        for prior, y in zip(years, years[1:])
        if y["year"] >= 2034
    }
    row.update(
        worst_growth_pct=min(growth.values()),
        worst_growth_year=min(growth, key=growth.get),
        contractions=sum(g < 0 for g in growth.values()),
        gdp_2050_bn=last["annual_real_gdp_bn"],
        equipment_draw_bn=fsum(m["bridge_draw_m"] for m in ms) / 1000,
        unfilled_wallet_2027_30_bn=fsum(y["wallet_unfilled_bn"] for y in run["national"][1:5]),
        care_pct=last["care_need_share"] * 100,
        purchases_usd=last["annual_household_use_per_resident_usd"],
        noncrude_exports_bn=last["exports_bn"],
        failure="",
    )
    trace, annual = [], []
    if study == "review" and 40 <= i <= 44 and j == 50 and take == 20 and not slow:
        for y in years[1:]:
            annual.append(
                dict(
                    investment_pct=i,
                    rule="legacy" if legacy else "dispatch",
                    growth_pct=growth.get(y["year"], ""),
                    **{
                        k: y.get(k, "")
                        for k in (
                            "year",
                            "annual_real_gdp_bn",
                            "annual_household_use_per_resident_usd",
                            "exports_bn",
                            "task_requested_h",
                            "task_public_h",
                            "task_work_h",
                            "task_unserved_h",
                            "task_saved_h",
                            "task_support_h",
                            "private_needed_h",
                            "private_available_h",
                            "private_assigned_h",
                            "private_work_share",
                            "staff_home_gap_bn",
                            "staff_export_gap_bn",
                            "task_capital_bn",
                            "task_build_pool_h",
                            "task_setup_h",
                            "network_site_h",
                            "grid_capital_bn",
                            "grid_advance_replacement_mw",
                            "grid_requested_mw",
                            "grid_start_offer_mw",
                            "grid_started_mw",
                            "grid_completed_mw",
                            "grid_retired_mw",
                            "grid_peak_stage_h",
                            "grid_followup_pool_h",
                            "remaining_gap",
                            "care_need_share",
                        )
                    },
                )
            )
        if legacy:
            return row, [], annual
        for m in ms:
            trace.append(
                dict(
                    investment_pct=i,
                    **{
                        k: m[k]
                        for k in (
                            "year",
                            "month",
                            "investment_rate",
                            "other_investment_m",
                            "investment_m",
                            "bridge_draw_m",
                            "opening_fx_m",
                            "service_imports_m",
                            "household_imports_m",
                            "industrial_order_m",
                            "ordinary_filled_m",
                            "unstaffed_capacity_m",
                            "domestic_capacity_m",
                            "basket_pool_m",
                            "staff_capacity",
                            "input_capacity",
                            "maintained_capacity",
                            "basket_ready",
                            "retail_price",
                            "guarantee_due_m",
                            "current_issue_m",
                            "family_issue_m",
                            "exports_m",
                            "private_use_m",
                        )
                    },
                )
            )
    return row, trace, annual


def credit_check():
    """Test whether additional foreign credit can release a shortage of labour."""
    case = terms((42, 50, 20, True))
    records = []
    for offer in (case, standby(case)):
        run = replay(**offer)
        score = assess(run)
        months = run["programme_monthly"]
        first = next((m for m in months if m["guarantee_gap_m"] > 1e-6), None)
        row = dict(
            equipment_line_bn=offer["policy"]["industry"]["line_bn"],
            drawn_bn=fsum(m["bridge_draw_m"] for m in months) / 1000,
            first_short=score["first_short"],
            short_months=score["short_months"],
            minimum_timing_margin_bn=score["minimum_timing_margin_bn"],
            treasury_arrears_months=score["treasury_arrears_months"],
            first_unpaid_month="",
            opening_fx_bn="",
            basic_gap_bn="",
            private_available_h="",
            private_needed_h="",
            private_work_share="",
        )
        if first:
            year = next(y for y in run["national"] if y["year"] == first["year"])
            row.update(
                first_unpaid_month=f"{first['year']}-{first['month']:02}",
                opening_fx_bn=first["opening_fx_m"] / 1000,
                basic_gap_bn=first["guarantee_gap_m"] / 1000,
                private_available_h=year["private_available_h"],
                private_needed_h=year["private_needed_h"],
                private_work_share=year["private_work_share"],
            )
        records.append(row)
    return table(records)


def chart(annual):
    """Compare the central offer of the five neighbours on the same calendar."""
    from math import ceil

    pairs = {
        rule: [
            r
            for r in annual
            if r["rule"] == rule and int(r["investment_pct"]) == 42 and int(r["year"]) >= 2033
        ]
        for rule in ("legacy", "dispatch")
    }
    for path in pairs.values():
        if [int(r["year"]) for r in path] != list(range(2033, 2051)):
            raise ValueError("Incomplete transition chart")

    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 442" role="img" aria-labelledby="title desc">
<title id="title">When only one fifth of private hours are available</title>
<desc id="desc">The earlier model alternates between large contractions and rebounds. Matching hours to installed equipment and planning for grid renewals reduces the swings in GDP and household purchases. These are hypothetical paths.</desc>
<style>text{font:16px system-ui,sans-serif;fill:#193850}.h{font-weight:700;font-size:21px}.m{fill:#476173;font-size:15px}</style>
<rect width="1040" height="442" fill="#f5f9f8" rx="16"/>
<text class="h" x="24" y="36">Iraq · 20% of private hours available from 2034</text>
<path d="M608 30h36" stroke="#9c512e" stroke-width="3" stroke-dasharray="7 4"/>
<text x="652" y="36">Earlier rule</text>
<path d="M785 30h36" stroke="#007264" stroke-width="4"/>
<text x="829" y="36">Revised schedule</text>
<path d="M24 58H1016M520 78V385M24 395H1016" stroke="#c7d6db"/>
<text x="24" y="424" class="m">42% investment offer · 50% import fallback · Faster automation · All values in 2024 US dollars · Illustrative simulation</text>"""
    ]
    for left, title, key, unit in (
        (24, "National GDP", "annual_real_gdp_bn", 1000),
        (544, "Purchases per resident", "annual_household_use_per_resident_usd", 10000),
    ):
        scale = ceil(max(float(r[key]) for path in pairs.values() for r in path) / unit) * unit
        svg.append(f'<text x="{left}" y="96" class="h">{title}</text>')
        x0 = left + 76
        for i in range(5):
            y = 348 - i * 54
            level = scale * i / 4
            label = f"${level / 1000:g}tn" if unit == 1000 else f"${level:,.0f}"
            svg.append(f'<text class="m" text-anchor="end" x="{x0 - 8}" y="{y + 5}">{label}</text>')
            svg.append(f'<path d="M{x0} {y}h391" stroke="#c7d6db"/>')
        for i in (0, 4, 8, 12, 17):
            svg.append(
                f'<text text-anchor="middle" class="m" x="{x0 + 23 * i}" y="375">{2033 + i}</text>'
            )
        for rule, style in (
            ("legacy", 'stroke="#9c512e" stroke-width="3" stroke-dasharray="7 4"'),
            ("dispatch", 'stroke="#007264" stroke-width="4"'),
        ):
            points = " ".join(
                f"{x0 + 23 * i},{348 - 216 * float(row[key]) / scale:.2f}"
                for i, row in enumerate(pairs[rule])
            )
            svg.append(f'<polyline points="{points}" fill="none" stroke-linejoin="round" {style}/>')
    return "\n".join(svg + ["</svg>", ""])


def publication(jobs):
    entries = [("review", p) for p in points()]
    # Repeat the planner's intermediate import offer with different staffing and automation.
    candidate = next(
        t
        for _, t in refinements(terms((52, 85, 20, False)))
        if 0 < t["policy"]["import_fallback"] < 0.85
    )
    rate = candidate["changes"]["invest"]
    fallback = 100 * candidate["policy"]["import_fallback"]
    entries.extend(
        ("sensitivity", (rate, fallback, take, slow))
        for take in (18, 20, 22, 30, 100)
        for slow in (False, True)
    )
    with ProcessPoolExecutor(jobs) as pool:
        results = list(pool.map(evaluate, ((s, p, old) for s, p in entries for old in (False, True))))
    rows = []
    for (current, _, _), (old, _, _) in zip(results[::2], results[1::2], strict=True):
        rows.append(
            current
            | {
                "legacy_" + k: v
                for k, v in old.items()
                if k not in ("study", "investment_pct", "fallback_pct", "take_up_pct", "automation")
            }
        )
    fields = dict.fromkeys((k for row in rows for k in row), "")
    annual = [y for _, _, trace in results for y in trace]
    return {
        "diagrams/iraq-transition-work.svg": chart(annual),
        "data/iraq-transition-credit.csv": credit_check(),
        "data/iraq-transition-grid.csv": table([fields | row for row in rows]),
        "data/iraq-transition-months.csv": table([m for _, trace, _ in results for m in trace]),
        "data/iraq-transition-work.csv": table(annual),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    for file, text in publication(args.jobs).items():
        path = ROOT / "docs" / file
        if not args.check:
            path.write_text(text)
        elif path.read_text() != text:
            raise SystemExit(f"Stale transition study in {file}")
    print("Compared two staffing rules across 100 review settings and 10 sensitivities")
