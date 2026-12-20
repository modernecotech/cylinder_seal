"""Rebuild Iraq's housing and household supply comparison under disrupted oil shipments."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from fx_continuity import ADAPT_HOMES, ADAPT_SHOCK, report, scenario
from national_statements import grid, replace_tables, value
from render_readme import ROOT, table
from supply_response import RATE, NORMAL, SHOCK, LOWER
from iraq.audit import equal
from iraq.life import replay
from iraq.life.catalogue import DESIGN
from iraq.life.housing import LEAD
from iraq.life.security import assess
from iraq.life.settlement import InputShortfall

RECOVERY = DESIGN["build"]["recover"] / DESIGN["build"]["gap"]
ORIGINAL = "Original"
AHEAD = "Order ahead"
REPAIR = "Recover retired homes"
REVIEW = "Phased reserve"
PLAN = "All three"
FAST = "30k one year"
FLAT = "30k fixed price"
SLOW = "30k two years"
DEAR = "40k one year"
TAKEUP = (10, 50, 75)
ONE = "One year ahead"
FAST_ONE = "30k one year ahead"
FAST_NOW = "30k due only"
FLAT_ONE = "Fixed one year ahead"
FLAT_NOW = "Fixed due only"
# Extra years of demand, recovery of newly retired stock and the FX review.
PHASES = {
    ORIGINAL: (0, 0, False), AHEAD: (LEAD, 0, False), REPAIR: (0, RECOVERY, False),
    REVIEW: (0, 0, True), "Ahead and repairs": (LEAD, RECOVERY, False),
    "Ahead and reserve": (LEAD, 0, True), "Repairs and reserve": (0, RECOVERY, True),
    ONE: (1, RECOVERY, True), PLAN: (LEAD, RECOVERY, True),
}
# First quote in 2024 USD, construction years, yearly price decline, first award year.
QUOTES = {
    SLOW: (30000, 2, .03, 2030), FAST: (30000, 1, .03, 2030),
    "40k two years": (40000, 2, .03, 2030), DEAR: (40000, 1, .03, 2030),
    FLAT: (30000, 1, 0, 2030), "30k later": (30000, 1, .03, 2035),
    "30k no extra repairs": (30000, 1, .03, 2030),
}
QUOTES.update({FAST_NOW: QUOTES[FAST], FAST_ONE: QUOTES[FAST],
               FLAT_NOW: QUOTES[FLAT], FLAT_ONE: QUOTES[FLAT]})


def terms(path, pct, name, credit):
    t = scenario(ADAPT_HOMES if path == NORMAL else ADAPT_SHOCK)
    if path == LOWER:
        t["population"] = "fall1"
    p = t["policy"]
    if credit is not None:
        p["industry"]["line_bn"] = credit
    quote = None
    if name in QUOTES:
        price, lead, saving, year = QUOTES[name]
        quote = dict(first=year, unit_usd=price, years=lead, annual_saving=saving)
        recovery = 0 if name == "30k no extra repairs" else RECOVERY
        ahead = {FAST_NOW: 0, FAST_ONE: 1, FLAT_NOW: 0, FLAT_ONE: 1}.get(name, LEAD)
        phased = True
    else:
        ahead, recovery, phased = PHASES[name]
    plan = dict(ahead=ahead, recovery=recovery, offer=quote)
    p.update(flexible_power=pct / 100, forward_tools=True, housing_plan=plan,
             continuity_rule="construction" if phased else "phaseout")
    return t


def accounts(r, label):
    assets = {(a["year"], a["id"]): a for a in r["construction"]}
    annual = []
    for prev, y in zip(r["national"][:-1], r["national"][1:], strict=True):
        year = y["year"]
        homes, repairs = (assets[year, k] for k in ("homes", "repairs"))
        row = dict(
            case=label, year=year, residents_m=y["residents_m"], households_m=y["households_m"],
            added_households=(y["households_m"]-prev["households_m"])*1e6,
            opening=prev["adequate_homes_stock"], retired=y["retired_homes"],
            repaired=repairs["ready"], completed=homes["ready"], closing=y["adequate_homes_stock"],
            short=y["remaining_gap"], spare=max(0, y["adequate_homes_stock"]-y["households_m"]*1e6),
            repairs_started=repairs["starts"], repair_due=repairs["due_year"], repair_usd=repairs["price_usd"],
            new_started=homes["starts"], new_due=homes["due_year"], home_usd=homes["price_usd"],
            repairs_bn=repairs["investment_bn"], new_bn=homes["investment_bn"],
            housing_paid_bn=y["housing_paid_bn"], local_iqd_bn=y["housing_local_iqd_bn"],
            housing_fx_bn=y["housing_fx_bn"], other_works_bn=y["programmes_bn"]-y["housing_paid_bn"],
            network_paid_bn=y["network_paid_bn"], network_site_m_hours=y["network_site_h"]/1e6,
            education_bn=fsum(assets[year, k]["investment_bn"] for k in ("schools", "campuses")),
            health_bn=fsum(assets[year, k]["investment_bn"] for k in ("clinics", "beds")),
            order_estimate_bn=y.get("order_estimate_bn"), closing_fx_bn=y["closing_fx_bn"],
            household_use_bn=y["household_bn"], basic_misses=y["basket_short_months"],
        )
        equal("housing payment", row["housing_paid_bn"], row["local_iqd_bn"]/RATE + row["housing_fx_bn"])
        equal("stock roll-forward", row["closing"], row["opening"]-row["retired"]+row["repaired"]+row["completed"])
        annual.append(row)
    return annual


def trial(args):
    path, pct, name, credit = args
    t = terms(path, pct, name, credit)
    policy = t["policy"]
    label = f"{path} {pct}% / {name}"
    try:
        r = replay(**t)
    except InputShortfall as exc:
        score = {}
        s = report(label, "", exc.closed_fx, stop=exc)[0]
        annual = []
    else:
        s = report(label, "", r["programme_closed_fx"], run=r)[0]
        if credit is not None and s["loans_bn"] > credit + 1e-7:
            raise ValueError("unmatched borrowing")
        annual = accounts(r, label)
        score = assess(r)
    del s["start"]
    gaps = [a["year"] for a in annual if a["short"] > 1e-6]
    clear = max(gaps, default=2026) + 1
    plan = policy["housing_plan"]
    quote = plan["offer"] or {}
    s.update(path=path, takeup_pct=pct, policy=name, review=policy["continuity_rule"],
             ahead=plan["ahead"], recovery_share=plan["recovery"], first_quote=quote.get("first"),
             quote_usd=quote.get("unit_usd"), lead_years=quote.get("years", LEAD),
             annual_saving=quote.get("annual_saving", DESIGN["build"]["learning"]/100),
             clear_through_2050=clear if annual and clear <= 2050 else None,
             years_without_network=sum(a["network_paid_bn"] < 1e-8 for a in annual) if annual else None,
             gap_m_home_years=fsum(a["short"] for a in annual)/1e6 if annual else None,
             peak_starts=max((a["new_started"] for a in annual), default=None),
             peak_surplus=max((a["spare"] for a in annual), default=None),
             food_clothing_misses=score.get("goods_short_months"),
             **{k: fsum(a[k] for a in annual) if annual else None for k in (
                 "completed", "repaired", "housing_paid_bn", "housing_fx_bn", "local_iqd_bn", "other_works_bn",
                 "education_bn", "health_bn", "household_use_bn")})
    return s, annual


def compare(jobs):
    disrupted = replay(**scenario(ADAPT_SHOCK))
    credit = fsum(m["draw_m"] for m in disrupted["programme_closed_fx"])/1000
    specs = [(SHOCK, q, name, credit) for q in TAKEUP for name in (*PHASES, *QUOTES)]
    specs += [(path, q, name, None) for path in (NORMAL, LOWER) for q in (10, 75) for name in (ORIGINAL, PLAN, FAST)]
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(trial, specs))


def chart(cases):
    """Compare year-end shortages at two off-peak take-up levels, with a common scale."""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 526" role="img" '
             'aria-labelledby="title desc">',
             '<title id="title">How many adequate homes are missing at each year-end?</title>',
             '<desc id="desc">Iraq, 2027 to 2050 under an oil disruption. Each chart compares '
             'current procurement, earlier orders with repairs and phased reserves, and a fixed '
             'price construction offer. Annual numbers are available in the linked accounts.</desc>',
             '<rect width="1120" height="526" fill="#f7f8f5"/>']

    def label(x, y, text, size=17, weight=400, anchor="start", colour="#16394b"):
        parts.append(f'<text x="{x:.1f}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" '
                     f'font-weight="{weight}" text-anchor="{anchor}" fill="{colour}">{text}</text>')

    def line(x1, x2, y, colour="#cbdad8", width=1):
        parts.append(f'<path d="M{x1} {y}H{x2}" stroke="{colour}" stroke-width="{width}"/>')

    label(34, 46, "When does Iraq have enough homes?", 32, 700)
    label(34, 80, "Missing homes in millions each December   /   Opening oil disruption, matched equipment borrowing", 18)
    colours = ("#a84824", "#315892", "#007365")
    for x, title, colour in zip((36, 248, 655), ("Prior policy", "Earlier orders, repairs and FX review",
                                                "Plus a fixed $30,000 one-year build"), colours, strict=True):
        line(x, x+28, 118, colour, 4)
        label(x+38, 124, title, 17, 700, colour=colour)
    for x, q in ((70, 10), (620, 75)):
        label(x, 177, f"{q}% off-peak take-up", 21, 700)
        for i in range(6):
            line(x, x+444, 415-42*i)
            label(x-13, 421-42*i, i, 15, anchor="end")
        for y in (2027, 2033, 2039, 2045, 2050):
            label(x + (y-2027)*444/23, 444, y, 15, anchor="middle")
        for key, colour in zip((ORIGINAL, PLAN, FLAT), colours, strict=True):
            annual = cases[SHOCK, q, key][1]
            points = " ".join(f'{x+i*444/23:.2f},{415-r["short"]*42/1e6:.2f}' for i, r in enumerate(annual))
            parts.append(f'<polyline fill="none" stroke="{colour}" stroke-width="3.7" '
                         f'stroke-linejoin="round" points="{points}"/>')
    label(34, 491, "A zero gap means enough homes nationally. Local access and quality still need checking.", 18)
    return "\n".join(parts + ["</svg>", ""])


def publish(results):
    rows = [s for s, _ in results]
    cases = {(s["path"], s["takeup_pct"], s["policy"]): (s, annual) for s, annual in results}
    focus = (ORIGINAL, PLAN, FLAT, FAST)
    annual = [a for s, span in results if s["path"] == SHOCK and s["policy"] in focus for a in span]
    if any(s["status"] != "pass" or s["food_clothing_misses"] or not s["debt_cleared"] for s in rows):
        raise ValueError("review rejected or unfinished housing paths before publishing")

    def case(q, name, path=SHOCK):
        return cases[path, q, name][0]

    original, plan, fixed = (case(75, name) for name in (ORIGINAL, PLAN, FLAT))
    for s in rows:
        if s["path"] == SHOCK:
            equal("matched draw", s["loans_bn"], original["loans_bn"])
    series = cases[SHOCK, 75, FLAT][1]
    peak = max(series, key=lambda r: r["new_started"])
    early = next(r for r in series if r["year"] == 2030)
    low = case(10, FLAT)
    labels = {ORIGINAL: "Prior policy", PLAN: "All three changes", FLAT: "Fixed $30k offer",
              FAST: "$30k then falling", ONE: "All three, one year ahead"}
    effects = grid(
        ["Policy at existing prices", "Years short", "Clear through 2050 from", "Missing home-years, m",
         "Peak excess homes, m", "Years without network awards"],
        [[labels.get(name, name), s["housing_gap_years"], s["clear_through_2050"] or "—",
          value(s["gap_m_home_years"]), value(s["peak_surplus"]/1e6), s["years_without_network"]]
         for name in PHASES for s in [case(75, name)]])
    costs = grid(
        ["75% take-up", "Local, tn IQD", "Housing FX, $bn", "Combined, $bn", "Other works, $bn",
         "Education¹", "Health¹", "2050 FX, $bn"],
        [[labels[s["policy"]], value(s["local_iqd_bn"]/1000, 1)] +
         [value(s[k]) for k in ("housing_fx_bn", "housing_paid_bn", "other_works_bn",
                                "education_bn", "health_bn", "closing_fx_bn")]
         for s in (original, plan, fixed, case(75, FAST))])
    names = ((PLAN, "Existing prices and construction times"), (FLAT, "$30k fixed · one year"),
             (FAST, "$30k · one year"), (SLOW, "$30k · two years"), (DEAR, "$40k · one year"),
             ("40k two years", "$40k · two years"), ("30k later", "$30k · one year from 2035"),
             ("30k no extra repairs", "$30k · one year, opening repairs only"))
    offers = grid(
        ["Offer", "10% clear from", "10% homes short in 2050", "50% clear from", "75% clear from"],
        [[label, case(10, k)["clear_through_2050"] or "—", value(case(10, k)["housing_short_2050"], 0),
          case(50, k)["clear_through_2050"] or "—", case(75, k)["clear_through_2050"] or "—"]
         for k, label in names])
    schedule = grid(
        ["Year", "New starts", "Repairs started", "New ready", "Restored", "Retired",
         "Short", "Ahead of need", "Local, tn IQD", "FX, $bn"],
        [[r["year"]] + [value(r[k], 0) for k in ("new_started", "repairs_started", "completed",
                                                 "repaired", "retired", "short", "spare")] +
         [value(r["local_iqd_bn"]/1000), value(r["housing_fx_bn"])] for r in series])
    checks = grid(
        ["Oil and population", "People, m", "Policy", "Years short", "Missing home-years, m",
         "Short in 2050", "Loans, $bn"],
        [[path, value(s["residents_2050_m"]), labels[k], s["housing_gap_years"],
          value(s["gap_m_home_years"]), value(s["housing_short_2050"], 0), value(s["loans_bn"])]
         for path in (NORMAL, SHOCK, LOWER) for k in (ORIGINAL, PLAN, FAST) for s in [case(75, k, path)]])
    brief = f"""**How fast could new orders alone close the gap?** With no opening construction carried over and 75% off-peak take-up under the same oil shock, [earlier orders, repairs and a phased FX review](national/HOUSING.md) cut year-ends with too few homes from {original['housing_gap_years']} to {plan['housing_gap_years']} at existing prices. A hypothetical one-year build at a fixed $30,000 brings that down to {fixed['housing_gap_years']}. At 10% take-up the same offer still leaves {low['housing_short_2050']/1e6:.2f} million homes missing in 2050."""
    guide = f"""# How soon could every household have a home?

[Household orders and power](SUPPLY_RESPONSE.md) · [All {len(rows)} national cases](../docs/data/iraq-housing-cases.csv) · [Annual housing accounts](../docs/data/iraq-housing-annual.csv)

**These cases isolate new orders after 2026.** See the [national opening inventory](HOUSING_PIPELINE.md) for homes already built or under construction. The model opens with a shortage of 2.30 million adequate homes. A repair takes a year and a conventional new home takes two. Even the faster building test leaves {series[0]['short']/1e6:.2f} million homes missing in December 2027. Families would still need immediate accommodation. The shortage reaches {series[1]['short']/1e6:.2f} million in 2028 in that test.

**First-year decision.** Map unsafe units, accessible vacant homes and emergency accommodation in each district. Offer voluntary leases and urgent repairs without a work requirement. Match a household only to a safe, connected address with an agreed handover date. Exclude any address already counted as adequate, record the cost of utilities and keep the household on the permanent housing list. The [monthly accommodation comparison](ACCOMMODATION.md) tests how many additional places Iraq would need and how providers could be paid. These construction accounts give no credit for unverified placements.

At 75% take-up of unused off-peak electricity under the opening oil disruption, the prior policy reaches enough homes nationally in some years and slips back. Changing procurement and reserve planning keeps the gap closed from **{plan['clear_through_2050']}** at the existing prices. Adding a hypothetical fixed $30,000 one-year build from 2030 moves that to **{fixed['clear_through_2050']}**. At 10% take-up the gap reopens. The model has no verified national offer at this price or pace. The comparisons use the same oil shock, with shipments at 57.6% of their usual path in 2027, and no new documented catalogue buyers.

![Year-end shortages under two different levels of flexible electricity use](../docs/images/iraq-housing.svg)

## What can change before a cheaper offer arrives?

The [prior policy](SUPPLY_RESPONSE.md) already gives repairs first call on the funded civil package and forecasts household formation to the delivery date. It also shifts work into available off-peak electricity and redirects paid tooling. The percentages refer to how much of that electricity can serve flexible work. They describe the wider economy.

1. **Order ahead.** Look one conventional construction cycle beyond delivery. Count expected new households, normal retirements and paid homes already on the way. Quote the largest remaining gap, allowing for retirements while homes await use. Each home can serve a family for many years. The extra forecast runs only through 2050. Existing replacement starts can still finish later.
2. **Recover homes leaving service.** Inspect homes as they fall out of adequate stock. Apply the opening repairable fraction of {RECOVERY:.1%} to those retirements as a sensitivity. Reserve a property once when its repair is funded. It re-enters stock on completion. Opening repair eligibility stays at 1.35 million. The physical condition of later retirements needs inspection.
3. **Phase the FX review.** The prior rule projects the last year's import orders into the future. A high bill can sharply reduce investment, then a low one can release it again. Start with the first closed year. Each January move the forecast towards the latest annual orders by one divided by the ordinary construction lead time, half the difference here. Keep current imports, maintenance, cash checks and debt service due in full. This changes the path of future reserves without issuing FX.

{effects}

All rows above use 75% take-up. A missing home-year is one unit of shortage at one December count. It cannot identify how long a particular family waited. The one-year planning option reaches the same sustained closing date as the two-year option here with **{value(case(75, ONE)['peak_surplus'], 0)}** homes ahead of need at the peak, compared with **{value(plan['peak_surplus'], 0)}**. Holding empty capacity has a cost. Check location and likely occupancy before starting a site.

## What would an Iraqi building system have to achieve?

Use the [Iraqi architecture proposal](iraq/life/data/ventures.json) to invite competing bids for locally made components, shaded courtyards, insulated walls, shared service ducts and replaceable fittings. Test robotic cutting and factory inspection against site assembly. Require an installed price including land preparation, transport, utility connections, equipment, training, defects and warranty. Compare measured indoor heat, water use, privacy, accessibility and maintenance with resident participation. Keep occupied homes in service during upgrades wherever safe.

The reference starts at $55,000 in 2027 and assumes 3% annual cost improvement. Alternative quotes start in 2030 unless indicated. The $30,000 and $40,000 bids are tests of what procurement would have to achieve. The fixed offer stays at $30,000 in constant 2024 prices. The other new offers assume a 3% annual price decline after the first award. Orders already paid keep their original price and handover date. Site hours still scale with civil spending. A lower bid therefore assumes fewer hours per home, which requires a production trial. All three policy changes apply unless indicated.

{offers}

“Clear from” means the first December with continuous coverage to 2050. A dash means homes are still missing at the end. At 10% take-up the one-year $30,000 offer closes the gap with continuing cost declines and falls short when the price stays fixed. At 75% take-up, the fixed offer with no extra advance orders clears continuously only from {case(75, FLAT_NOW)['clear_through_2050']}. One year of extra orders moves that to {case(75, FLAT_ONE)['clear_through_2050']}. Two years move it to {fixed['clear_through_2050']}. The value of building ahead depends on the bid and the timing of funds.

## Where the money goes

{costs}

¹ Education and health are parts of other works in billions of dollars. They cover school and campus buildings, clinics and beds. Staffing and the ability to obtain an appointment are separate questions. Other works also include transport, utilities, industrial sites and upgrades to occupied homes.

All amounts cover 2027–2050 except the closing FX balance. Each row in this table draws and repays **${original['loans_bn']:.2f}bn** of equipment credit, matched to the earlier disruption test. The fixed offer pays **${fixed['interest_bn']:.2f}bn** of interest. This borrowing belongs to the whole economy.

Housing uses paid expansion funds. Remove programme, industrial and city bills and identify the remaining investment in the monthly accounts. Subtract task equipment and grid construction with their own import invoices. Allocate the remaining pool's observed import share to paid housing, net of Iraqi sourcing. Convert the local balance at {RATE:,} IQD per dollar. This is an allocation within existing accounts. Supplier invoices would be needed to identify the exact housing FX bill. No additional borrowing, FX income or digital IQD issuance enters through this breakdown.

## Annual starts and deliveries under the fixed offer

At 75% take-up this path needs **{value(early['new_started'], 0)} new starts in 2030** and peaks at **{value(peak['new_started'], 0)} in {peak['year']}**. Each requires a serviced site, materials, trained crews and a verified handover. The simulation checks capital and national installer hours. It assumes that suitable sites and factories can supply every funded order. Retired units leave adequate stock before a possible repair. The two payment columns cover starts, while homes become usable only at delivery.

{schedule}

## Would the result travel to other cases?

{checks}

The standard oil and lower-population runs use the ordinary credit rule. The latter keeps disrupted oil shipments and applies the existing annual 1% birth decline path. The disrupted central runs hold borrowing to the same total. Compare policies within a path. A lower population can also reduce domestic demand and investment. The model cannot infer a housing gain from population alone.

**All {len(rows)} replays settle the common household order in all 288 months.** The food and clothing checks pass. In the 75% fixed-price run essential power falls short in {fixed['power_short_months']} months and estimated care needs in {fixed['care_short_months']}. A national stock balance cannot establish tenure, neighbourhood access, safety or satisfaction.

## Reproduce the comparison

Run `python3 -B scripts/housing_continuity.py --check` at the repository root. Omit `--check` to regenerate the guide, chart, national record entry and CSVs. The annual download covers the four budget cases at all three electricity take-up levels. Each row records the paid price, due year, starts, completions and funding. The case download covers every replay. Values ending in `_bn` are billion 2024 USD equivalent unless marked IQD. The [housing rules](iraq/life/housing.py), [FX review](iraq/life/fx_continuity.py), [construction ledger](iraq/life/domestic.py) and [audit](iraq/audit.py) run inside the national simulation.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT / "NATIONAL_RECORD.md").read_text(), {"housing": brief}),
        "national/HOUSING.md": guide,
        "docs/data/iraq-housing-cases.csv": table(rows),
        "docs/data/iraq-housing-annual.csv": table(annual),
        "docs/images/iraq-housing.svg": chart(cases),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    results = compare(args.jobs)
    for path, contents in publish(results).items():
        file = ROOT / path
        if args.check:
            if not file.is_file() or file.read_text() != contents:
                raise SystemExit("Stale housing comparison in " + path)
        else:
            file.write_text(contents)
    print(len(results), "national paths,", sum(s["months_closed"] for s, _ in results), "closed months")
