"""Reproduce the national FX continuity comparison from the empty evidence book."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from national_statements import grid, replace_tables, value
from render_readme import ROOT, table
from iraq.life import replay
from iraq.life.fx_continuity import FIRST, LAST, requirements, schedule
from iraq.life.delivery_evidence import terms
from iraq.life.everyday import sharing_offers
from iraq.life.gateway import SHIPMENTS_2026
from iraq.life.security import assess
from iraq.life.settlement import InputShortfall

REFERENCE = "Unchanged"
BRIDGE = "Through 2050"
CARRY = "Keep another cycle"
HOMES = "Prioritise homes"
SHARE = "Share facilities"
BOTH = "Homes and shared facilities"
LOWER = "Same plan, lower population"
SHOCK = "Same plan, oil disruption"
TRAILING = "Previous orders"
TRAIL_HOMES = "Previous orders with homes and sharing"
ADAPT = "Annual review"
ADAPT_HOMES = "Annual review with homes and sharing"
ADAPT_LOWER = "Annual review, lower population"
ADAPT_SHOCK = "Annual review, oil disruption"
VARIANTS = (HOMES, SHARE, BOTH, LOWER, SHOCK)
REVIEWS = (TRAILING, TRAIL_HOMES, ADAPT, ADAPT_HOMES, ADAPT_LOWER, ADAPT_SHOCK)
SOCIAL = (TRAIL_HOMES, ADAPT_HOMES, ADAPT_LOWER, ADAPT_SHOCK)


def total(rows, field):
    return fsum(r[field] for r in rows) / 1000


def report(case, start, months, *, run=None, stop=None):
    """Do not turn a stopped run into a completed year or a pass."""
    complete = run is not None
    score = assess(run) if complete else {}
    last = run["national"][-1] if complete else {}
    common = [m for m in months if m["year"] < LAST]
    full_period = len(common) == 12 * (LAST - FIRST)
    summary = dict(
        case=case, start=start, months_closed=len(months), stop=str(stop) if stop else "",
        status=("pass" if score["timing_test_passed"] else "miss") if complete else "stopped",
        unpaid_invoice_months=sum(m["unpaid_basic_m"] > 1e-6 for m in months),
        basic_misses=score.get("short_months"), first_miss=score.get("first_short"),
        exposed_months=score.get("exposed_months"), late_debt_months=score.get("late_equipment_months"),
        treasury_arrears_months=score.get("treasury_arrears_months"), debt_cleared=score.get("bridges_repaid"),
        peak_target_bn=max((m["target_m"] for m in months), default=0) / 1000,
        peak_fx_bn=max((m["closing_m"] for m in months), default=0) / 1000,
        closing_fx_bn=months[-1]["closing_m"] / 1000 if months else None,
        loans_bn=total(months, "draw_m"), principal_bn=total(months, "principal_m"),
        interest_bn=total(months, "interest_m"), unfilled_bn=total(months, "unfilled_m"),
        capital_to_2049_bn=total(common, "capital_m") if full_period else None,
        household_use_to_2049_bn=total(common, "resident_use_m") if full_period else None,
        residents_2050_m=last.get("residents_m"), imports_2050_bn=total(months[-12:], "imports_m") if complete else None,
        purchases_2050_usd=last.get("annual_household_use_per_resident_usd"),
        housing_short_2050=last.get("remaining_gap"), housing_gap_years=score.get("years_with_housing_gap"),
        power_short_months=score.get("months_short_essential_power"),
        care_short_months=score.get("months_short_care"), access_verified=score.get("universal_access_verified"),
    )
    if complete:
        for y in run["programme_evidence_years"]:
            if y["receipts_bn"] or y["grid_online_mw"] or y["grid_completed_mw"]:
                raise ValueError("unverified capacity or sales in empty-book comparison")
        for i, y in enumerate(run["national"][1:]):
            span = months[12*i:12*i+12]
            if abs(total(span, "resident_use_m") - y["household_bn"]) > 1e-6:
                raise ValueError("annual household purchases do not reconcile")
            if span[-1]["homes_short_december"] != round(y["remaining_gap"]):
                raise ValueError("annual homes do not reconcile")
    return summary, months


def scenario(name, start=None, needs=None):
    t = terms()
    policy = t["policy"]
    if name in REVIEWS:
        policy["continuity_rule"] = "trailing" if name in (TRAILING, TRAIL_HOMES) else "phaseout"
    else:
        policy["continuity_fx_m"] = schedule(needs, start, carry=name != BRIDGE)
    if name in (HOMES, BOTH, LOWER, SHOCK, *SOCIAL):
        policy["gateway"]["shelter_first"] = True
    if name in (SHARE, BOTH, LOWER, SHOCK, *SOCIAL):
        policy["service_plan"]["alternatives"] = sharing_offers(2)
    if name in (LOWER, ADAPT_LOWER):
        t["population"] = "fall1"
    if name in (SHOCK, ADAPT_SHOCK):
        policy["gateway"]["first_oil_factor"] = SHIPMENTS_2026
    return t


def trial(args):
    name, start, needs = args
    t = scenario(name, start, needs)
    if name in REVIEWS:
        # No saving date or stress data from the backtest enters the policy.
        start = ""
    try:
        run = replay(**t)
    except InputShortfall as exc:
        return report(name, start, exc.closed_fx, stop=exc)
    return report(name, start, run["programme_closed_fx"], run=run)


def compare(jobs):
    try:
        replay(**terms())
    except InputShortfall as exc:
        needs = requirements(exc)
        reference = report(REFERENCE, "", exc.closed_fx, stop=exc)
    else:
        raise ValueError("the reference now clears, review the stress definition")
    first_gap = next(m for m in reference[1] if m["unfilled_m"])
    starts = range(FIRST, first_gap["year"] + (first_gap["month"] > 1))
    with ProcessPoolExecutor(jobs) as pool:
        sweep = list(pool.map(trial, ((name, start, needs) for start in starts for name in (BRIDGE, CARRY))))
        # Isolate the saving decision from taking more equipment credit.
        matched = [s["start"] for s, _ in sweep if s["case"] == CARRY and s["status"] == "pass"
                   and s["loans_bn"] <= reference[0]["loans_bn"] + 1e-9
                   and s["interest_bn"] <= reference[0]["interest_bn"] + 1e-9]
        if not matched:
            raise ValueError("no timing pass with unchanged or lower borrowing, revisit comparisons")
        start = max(matched)
        variants = list(pool.map(trial, [(name, start, needs) for name in VARIANTS]
                                 + [(name, None, None) for name in REVIEWS]))
    return [reference, *sweep, *variants], needs, start


def chart(months):
    """Two scales, one time axis. Each point is a December observation."""
    dec = [m for m in months if m["month"] == 12]
    offset = 1010 / len(dec)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 546" role="img" '
             'aria-labelledby="title desc">',
             '<title id="title">Iraq with earlier FX saving, housing priority and shared services</title>',
             '<desc id="desc">December FX rises before falling as oil receipts decline. '
             'The housing shortage returns twice before clearing again. See the linked monthly ledger.</desc>',
             '<rect width="1140" height="546" fill="#f7f8f5"/>']

    def label(x, y, text, size=17, weight=400, anchor="start"):
        parts.append(f'<text x="{x:.1f}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" '
                     f'font-weight="{weight}" text-anchor="{anchor}" fill="#173842">{text}</text>')

    label(32, 43, "How long can earlier savings protect the household budget?", 27, 700)
    label(32, 75, "Annual FX review   /   Housing priority and shared facilities   /   December balances", 18)
    for field, title, scale, step, y, color in (
        ("closing_m", "Foreign currency held  ·  billion 2024 USD", 1000, 50, 275, "#007469"),
        ("homes_short_december", "Homes still needed  ·  millions", 1e6, 1, 462, "#ab4a24"),
    ):
        amounts = [m[field] / scale for m in dec]
        top = (int(max(amounts) // step) + 1) * step
        label(32, y-145, title, 20, 700)
        for tick in range(0, top+1, step):
            level = y - tick * 120 / top
            label(76, level+5, tick, 15, anchor="end")
            parts.append(f'<path d="M90 {level:.2f}h1010" stroke="#cad5d7"/>')
        for i, amount in enumerate(amounts):
            height = 120 * amount / top
            x = 90 + offset * (i + 0.5)
            parts.append(f'<rect x="{x-15:.2f}" y="{y-height:.2f}" width="30" '
                         f'height="{height:.2f}" fill="{color}"/>')
            if field == "homes_short_december" and (i % 3 == 0 or i == len(dec)-1):
                label(x, 491, dec[i]["year"], 16, anchor="middle")
    label(32, 527, "No new catalogue sales or grid awards. National housing totals cannot verify local access.", 16)
    return "\n".join(parts + ["</svg>", ""])


def publish(results, needs, start):
    cases = [row for row, _ in results]
    paired = {row["case"]: (row, months) for row, months in results if row["start"] in ("", start)}
    ref, original = paired[REFERENCE]
    base, _ = paired[CARRY]
    both, selected = paired[BOTH]
    shock, disrupted = paired[SHOCK]
    first = next(m for m in original if m["unfilled_m"])
    misses = [m for m in disrupted if m["unpaid_basic_m"] > 1e-6]
    sweep = [s for s in cases if s["case"] == CARRY]
    years = [s["start"] for s in sweep if s["status"] == "pass"]
    cycle = (needs[2] + fsum(needs[1])) / 1000
    reviewed, live = paired[ADAPT_HOMES]
    review_shock = paired[ADAPT_SHOCK][0]
    previous = paired[TRAIL_HOMES][0]
    lost = ref["household_use_to_2049_bn"] - reviewed["household_use_to_2049_bn"]
    change = 100 * lost / ref["household_use_to_2049_bn"]
    cover = 12 * reviewed["closing_fx_bn"] / reviewed["imports_2050_bn"]
    settled = next(m["year"] for m in reversed(live) if m["homes_short_december"]) + 1
    annual_tests = grid(
        ["Annual review", "Basic misses", "Homes short in 2050", "2050 purchases per person",
         "2050 imports, $bn", "Closing FX, $bn"],
        [[name, row["basic_misses"], value(row["housing_short_2050"], 0),
          "$" + value(row["purchases_2050_usd"], 0), value(row["imports_2050_bn"]), value(row["closing_fx_bn"])]
         for name, row in zip(("Usual construction order", "Homes and shared facilities",
                               "Same priorities, lower population", "Same priorities, oil disruption"),
                              [paired[n][0] for n in (ADAPT, ADAPT_HOMES, ADAPT_LOWER, ADAPT_SHOCK)], strict=True)],
    )
    lower = paired[LOWER][0]
    bracket = [(n, paired[n][0]) for n in (BRIDGE, CARRY, HOMES, SHARE, BOTH, LOWER)]
    outcomes = grid(
        ["Change", "Basic misses¹", "Years short of homes", "Homes short in 2050",
         "2050 purchases per person", "Closing FX, $bn"],
        [[name, row["basic_misses"], row["housing_gap_years"], value(row["housing_short_2050"], 0),
          "$" + value(row["purchases_2050_usd"], 0), value(row["closing_fx_bn"])] for name, row in bracket],
    )
    tradeoff = grid(
        ["Through 2049, $bn", "Equipment loans", "Principal paid", "Interest", "Capital imports", "Household purchases"],
        [[name] + [value(total(months[:len(original)], key)) for key in
                   ("draw_m", "principal_m", "interest_m", "capital_m", "resident_use_m")]
         for name, months in [(REFERENCE, original), (TRAIL_HOMES, paired[TRAIL_HOMES][1]), (ADAPT_HOMES, live), ("Fixed schedule with homes and sharing", selected)]],
    )
    def outcome(s):
        if s["stop"]:
            return "Stopped"
        if s["basic_misses"]:
            return "1 basic miss" if s["basic_misses"] == 1 else f'{s["basic_misses"]} basic misses'
        if s["exposed_months"]:
            return f'{s["exposed_months"]} exposed'
        return s["status"].capitalize()

    decisions = grid(
        ["Start in January", "Through 2050", "Keep another cycle", "Loans², $bn", "Year-end 2050 FX², $bn"],
        [[r["start"], outcome(b), outcome(r), value(r["loans_bn"]), "—" if r["stop"] else value(r["closing_fx_bn"])]
         for b, r in zip([s for s in cases if s["case"] == BRIDGE], sweep, strict=True)],
    )
    annual = []
    for year in range(FIRST, LAST+1):
        span = [m for m in live if m["year"] == year]
        annual.append([year, value(span[0]["opening_m"]/1000)] +
                      [value(total(span, k)) for k in ("exports_m", "draw_m", "principal_m", "interest_m",
                                                       "imports_m", "capital_m")] +
                      [value(span[-1]["closing_m"]/1000), value(total(span, "resident_use_m")),
                       value(span[-1]["homes_short_december"], 0)])
    cash = grid(["Year", "Open", "Exports", "Borrow", "Principal", "Interest", "Imports", "Of which capital",
                 "Close", "Household use", "Homes short"], annual)
    monthly = [dict(case=name, **m)
               for name in (REFERENCE, TRAIL_HOMES, ADAPT_HOMES, ADAPT_SHOCK, BOTH, SHOCK) for m in paired[name][1]]
    brief = f"""**What if export customers arrive late?** The [annual FX review](national/FX_CONTINUITY.md) uses last year's orders, equipment renewal costs and the planned oil decline to decide what Iraq can afford to reinvest. With housing priority and shared facilities, the central stress test covers all {len(live)} basic orders without new catalogue sales. Equipment debt is repaid. Remaining FX covers {cover:.1f} months at the final import rate.

Household purchases through 2049 fall {change:.1f}% against the unchanged evidence case. The national housing shortage stays closed from {settled} through 2050, while power and care gaps remain. An opening oil disruption leaves {review_shock['basic_misses']} months with missed basics."""
    guide = f"""# Can Iraq keep supplying households when oil receipts end?

[National plan](GATEWAY.md) · [All {len(cases)} cases](../docs/data/iraq-fx-continuity-cases.csv) · [Monthly FX ledger](../docs/data/iraq-fx-continuity-months.csv)

**The model can keep the common order funded without new catalogue exports.** Each January Iraq reviews its foreign bills before committing more money to equipment. In the central test with repairs, housing and shared facilities, the basic order clears in all {len(live)} months. The country repays ${reviewed['principal_bn']:.2f}bn of equipment loans plus ${reviewed['interest_bn']:.2f}bn of interest. It ends with ${reviewed['closing_fx_bn']:.2f}bn in FX, enough for **{cover:.1f} months** at the 2050 import rate.

**Families give something up.** Through 2049, household purchases total ${lost:,.0f}bn less than in the unchanged case, a {change:.1f}% reduction. National housing supply catches up, slips back and only stays level with demand from {settled} to 2050. Essential power falls short in {reviewed['power_short_months']} months and estimated care needs in {reviewed['care_short_months']}. Local access, medicine availability and life satisfaction remain unverified.

This is a whole-country simulation using the empty [evidence registers](FIELDWORK.md). It assumes the model's domestic production, access to equipment credit and existing oil and legacy export paths. It assumes no new commissioned grid projects or approved automation trials. The reserve eventually runs out if imports continue without replenishment.

![December foreign reserves and housing shortages under annual review](../docs/images/iraq-fx-continuity.svg)

## What can be decided each January?

The rule has no access to future simulation results. The government can revise the expected oil path, seek better bids or commission cheaper local replacements. Only collected receipts enter the FX account.

1. **Read the last closed year.** Count foreign spending on households, services and operations plus unfilled orders. After the opening oil plateau, add the imported equipment share of plant upkeep at the plan's machinery mix. This prices replacement before any further gains from Iraqi sourcing. It leaves out discretionary expansion.
2. **Estimate exposure.** Hold that bill constant. Run the current oil rate down to zero by 2050. Retire legacy trade on the existing schedule. Deduct the model's 8% oil costs and 28% legacy inputs. Sum the positive yearly gaps and keep one further procurement cycle as a sensitivity to what happens after 2050.
3. **Save progressively.** Start when the planned oil decline starts. Aim to reach the projected balance by the first uncovered year. During a deficit year release that year's allowance monthly. Recalculate the whole schedule every January. The combined case targets as much as ${reviewed['peak_target_bn']:.2f}bn but actually holds at most ${reviewed['peak_fx_bn']:.2f}bn.
4. **Settle actual invoices.** Current supply contracts, household orders, debt service and renewal have priority. Any FX left can count towards the objective before new investments. When Iraqi suppliers save FX, use the saving once, protecting renewals before further expansion. This changes cash available for equipment bids. It creates no extra account, export receipt or digital IQD.

**Does one year of orders suffice?** In a separate run, the objective is simply the previous year's use imports and unmet bids, starting after the first closed year. With the same housing and service priorities this leaves ${previous['unfilled_bn']:.2f}bn of unfilled orders and stops in January 2050. It does not anticipate the loss of oil receipts or plan for replacement equipment.

{annual_tests}

Each row tests 288 months. A basic miss means a household statement or protected product test failed. Purchases include wages and savings. The lower path changes population from {reviewed['residents_2050_m']:.2f}m to {paired[ADAPT_LOWER][0]['residents_2050_m']:.2f}m in 2050. The oil stress changes only the first year's shipment assumption. Its first basic miss is in **{review_shock['first_miss']}**. The [domestic supply test](SUPPLY_RESPONSE.md) traces which orders failed and checks whether shifting electricity use and retooling can protect them from day one.

## What pays for the change?

{tradeoff}

The comparison stops at the last year shared with the unchanged case. The same equipment facility can draw more when available cash falls. The model creates no loans for household spending. The fixed schedule below uses hindsight to test how much difference the saving date makes.

## Which bills go unpaid first?

The unchanged case leaves its first ordinary import orders unfilled in **{first['year']}-{first['month']:02d}**. Through December 2049 these gaps total **${ref['unfilled_bn']:,.2f}bn**. They include discretionary household choices. A missed import order alone does not establish a missed basic entitlement.

The January 2050 check reserves **the whole year's** net production inputs. With no opening FX and no further export receipts, the missing amount is **${needs[2]:,.3f}m**. That sum covers neither the separate service orders nor ordinary household purchases. The simulation stops before booking a 2050 result.

## If the future shortfalls were known

These backtests use the unchanged run’s later shortfalls to plan savings from {start}. The first spends down the balance by design. The second aims to keep one more cycle available. Housing priority and facility sharing each change one decision against that second row. The last row changes only the population path of the combined plan, from {both['residents_2050_m']:.2f}m to {lower['residents_2050_m']:.2f}m residents in 2050.

{outcomes}

¹ Months out of 288 in which the basic order or its product test fails. Purchases include ordinary income and savings. They are annual 2024 USD equivalents, separate from the unconditional basic order. The [full access test](EVERYDAY.md) remains unverified.

**Repairs and housing** get first call on funded construction from the opening year. This changes the 2050 national shortage from {base['housing_short_2050']:,.0f} to {paired[HOMES][0]['housing_short_2050']:,.0f} homes. **Shared facilities** let eleven services bid for two uses of a setup, including kitchens after class, evening computer access and mobile cinema. The bids include coordination costs. Their staffing and operating terms still need testing.

**Opening oil disruption.** Holding the combined plan fixed and applying the [gateway shipment stress](GATEWAY.md) in 2027 leaves the basic order underpaid in {len(misses)} of {len(disrupted)} closed months, starting {misses[0]['year']}-{misses[0]['month']:02d}. {shock['stop']}. A saving rule starting in {start} cannot repair an opening-year loss. Before relying on this plan, price an opening supply agreement and establish a source of FX and its repayment terms.

The fixed schedule leaves ${both['closing_fx_bn']:.2f}bn after ${both['imports_2050_bn']:.2f}bn of 2050 imports. It retains more cash than the annual review and finances fewer household purchases through 2049. Neither result establishes recurring post-oil income.

## How the schedule works

1. Replay the unchanged economy. Record each monthly unfilled household, service and equipment order. A failed final January provides the net input shortfall.
2. Estimate one procurement cycle at **${cycle:.2f}bn**. Add that shortfall to the prior year's ordinary household and service imports plus unfilled orders. Equipment already paid through protected inputs stays out of the second sum. Repeat the previous year's monthly pattern for those orders. This deliberately assumes unchanged demand in the planning calculation.
3. Add the observed pre-2050 gaps once. The two peak balance objectives are **${paired[BRIDGE][0]['peak_target_bn']:.2f}bn** and **${base['peak_target_bn']:.2f}bn**. Raise the objective evenly up to the month before the first gap. Release each planned amount when its bill falls due. January already protects later input contracts, so the schedule releases that portion together.
4. Rerun the entire economy. Current bills, household orders, scheduled loan payments and equipment renewal take precedence. Reserve only cash available before new investment. When Iraqi sourcing saves FX, preserve any remaining objective after renewals before expanding again. Actual balances may fall short or exceed the plan. The reserve is part of the existing FX balance. It never enters income, exports or digital IQD issuance.
5. Recheck the resulting deliveries, prices, working capital and credit. Production, applications for credit and demand can all change. The schedule uses hindsight from the first simulation. A live decision would need dated tenders, declining-oil scenarios and regular updates using observed orders.

## When to start

The table tests every January before the first gap. The extra-cycle rule passes the basic, arrears, debt and opening-cash checks in {len(years)} starts. **{start}** is the latest passing start with no increase in cumulative equipment borrowing or interest over the unchanged case. It serves as a common comparison date. A different oil path changes the result.

{decisions}

² Loans and closing balances refer to the extra-cycle rule. Exposed months have insufficient opening cash for protected inputs, requested public service inputs and scheduled equipment debt before that month's receipts. A basic miss takes precedence in this display. The CSV reports both measures. A stopped case leaves unavailable results blank.

## Annual accounts for the annual review with homes and shared facilities

All money in billion constant 2024 USD. Imports include capital. Household use includes domestic purchases. Only the FX cost of imports enters the foreign cash reconciliation. Closing FX equals opening cash plus exports and draws less principal, interest and imports in this case. Figures round independently.

{cash}

## Reproduce and inspect

Run `python3 -B scripts/fx_continuity.py --check` at the repository root. Omit `--check` to rebuild the two CSVs, chart and this guide. The [schedule](iraq/life/fx_continuity.py) feeds the [monthly settlement](iraq/life/settlement.py) and [local sourcing](iraq/life/sourcing.py). The [audit](iraq/audit.py) reconstructs what remained for equipment before borrowing.

The monthly download contains the unchanged case, previous orders with shared facilities and housing priority, and the central and disrupted versions of both the annual review and fixed schedule with the same priorities. Amounts ending in `_m` are millions of constant 2024 USD, except residents in millions of people. The target, cash set aside before expansion, and opening and closing FX are stocks. Other receipts and other financing are net entries. Protected, household, service and capital figures describe overlapping parts of the import account. Use total imports once. Basic issuance and household use refer to domestic provision. The unpaid basic amount tests the invoice alone. The full coverage test also checks household statements and goods after a completed run.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT / "NATIONAL_RECORD.md").read_text(), {"fx-continuity": brief}),
        "national/FX_CONTINUITY.md": guide,
        "docs/data/iraq-fx-continuity-cases.csv": table(cases),
        "docs/data/iraq-fx-continuity-months.csv": table(monthly),
        "docs/images/iraq-fx-continuity.svg": chart(live),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    results, needs, start = compare(args.jobs)
    for path, contents in publish(results, needs, start).items():
        file = ROOT / path
        if args.check:
            if not file.is_file() or file.read_text() != contents:
                raise SystemExit("Stale FX continuity comparison in " + path)
        else:
            file.write_text(contents)
    print(len(results), "national paths,", sum(len(m) for _, m in results), "closed months")
