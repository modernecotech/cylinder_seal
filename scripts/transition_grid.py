"""Reproduce the 100 transition settings in the 32886a8 review and trace neighbouring paths."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from render_readme import ROOT, table
from iraq.life import equipped_terms, replay
from iraq.life.security import assess, refinements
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
    study, point = entry
    i, j, take, slow = point
    row = dict(
        study=study,
        investment_pct=i,
        fallback_pct=j,
        take_up_pct=take,
        automation="extensive" if slow else "near",
    )
    try:
        run = replay(**terms(point))
    except InputShortfall as exc:
        return row | {"failure": str(exc)}, []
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
                "months_short_care",
                "universal_access_verified",
            )
        }
    )
    row.update(
        equipment_draw_bn=fsum(m["bridge_draw_m"] for m in ms) / 1000,
        unfilled_wallet_2027_30_bn=fsum(y["wallet_unfilled_bn"] for y in run["national"][1:5]),
        care_pct=last["care_need_share"] * 100,
        purchases_usd=last["annual_household_use_per_resident_usd"],
        noncrude_exports_bn=last["exports_bn"],
        failure="",
    )
    trace = []
    if study == "review" and 40 <= i <= 44 and j == 50 and take == 20 and not slow:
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
    return row, trace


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
        results = list(pool.map(evaluate, entries))
    fields = dict.fromkeys((k for row, _ in results for k in row), "")
    return {
        "iraq-transition-grid.csv": table([fields | row for row, _ in results]),
        "iraq-transition-months.csv": table([m for _, trace in results for m in trace]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    for file, text in publication(args.jobs).items():
        path = ROOT / "docs/data" / file
        if not args.check:
            path.write_text(text)
        elif path.read_text() != text:
            raise SystemExit(f"Stale transition study in {file}")
    print("Checked 100 review settings, 10 sensitivities and 1,440 monthly observations")
