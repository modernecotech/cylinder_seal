"""Compare immediate accommodation across complete Iraqi housing paths."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum
from pathlib import Path

import housing_continuity as housing
from iraq.audit import equal
from iraq.life import replay
from iraq.life.catalogue import DESIGN, read
from iraq.life.security import assess, timing_margin
from national_statements import grid, replace_tables, value
from render_readme import ROOT, table

DATA = read("accommodation")
RENT = DATA["rent_iqd_month"]
OPENING = round(DESIGN["build"]["gap"]*1e6)
RATE = housing.RATE
EMPTY, EARLY, HALF, OPEN, FULL, LATE = (
    "Empty register", "Earlier repairs only", "Half opening places", "Opening places",
    "Match need", "Match need without earlier repairs",
)
POOL, POOL_OPEN = "Match need with mutual", "Opening places with mutual"
TESTS = {EARLY: (0, True), HALF: (OPENING//2, True), OPEN: (OPENING, True),
         FULL: (None, True), LATE: (None, False), POOL: (None, True), POOL_OPEN: (OPENING, True)}
MAIN = (75, housing.FLAT)
PRIVATE = "Private register"


def credit():
    r = replay(**housing.scenario(housing.ADAPT_SHOCK))
    return fsum(m["draw_m"] for m in r["programme_closed_fx"])/1000


def trial(args, register=None):
    pct, method, mode, draw = args
    t = housing.terms(housing.SHOCK, pct, method, draw)
    if mode in (EMPTY, PRIVATE):
        if mode == EMPTY:
            register = dict(excluded=[], handovers=[], stays=[])
        rule = dict(register=register)
    else:
        places, early = TESTS[mode]
        rule = dict(places=places, rent_iqd=RENT, phased_repairs=early, mutual=mode in (POOL, POOL_OPEN))
    t["policy"]["interim_housing"] = rule
    r = replay(**t)
    name = f"{pct}% / {method} / {mode}"
    s, _ = housing.report(name, "", r["programme_closed_fx"], run=r)
    equal("matched equipment borrowing", s["loans_bn"], draw)
    del s["start"], s["stop"]
    score = assess(r)
    months = r["programme_monthly"]
    rows = [u for u in r["uses"] if u["payer"] == "household" and u["year"] > 2026]
    short = fsum(u["real_shortage_bn"] for u in rows)
    equal("product gaps", short, fsum(m["real_shortage_m"] for m in months)/1000)
    details = []
    for m in months:
        details.append(dict(
            case=name, year=m["year"], month=m["month"], permanent_gap=m["interim_gap"],
            early_repairs=m["early_repairs"], leases=m["interim_leases"], temporary=m["temporary_stays"],
            unmet=m["interim_unmet"], retail_index=m["retail_price"],
            basic_short_real_m=m["real_shortage_m"], input_cover_m=timing_margin(m),
            service_real_iqd_bn=m["interim_use_m"]*RATE/1000, service_paid_iqd_bn=m["interim_iqd"]/1e9,
            service_issue_iqd_bn=m["interim_issue_m"]*RATE/1000, service_reused_iqd_bn=m["interim_reused_m"]*RATE/1000,
            household_issue_iqd_bn=m["issued_m"]*RATE/1000, total_issue_iqd_bn=m["total_issue_m"]*RATE/1000,
            retired_iqd_bn=m["retired_m"]*RATE/1000, outstanding_iqd_bn=m["issue_stock_m"]*RATE/1000,
            producer_cash_iqd_bn=m["firm_cash_m"]*RATE/1000, closing_fx_bn=m["reserves_m"]/1000))
    def total(k):
        return fsum(m[k] for m in details)
    dates = [f'{m["year"]}-{m["month"]:02d}' for m in details if m["unmet"]]
    peak = max(details, key=lambda m: m["permanent_gap"]-m["early_repairs"])
    s.update(takeup_pct=pct, procurement=method, response=mode,
             food_clothing_misses=score["goods_short_months"], months_without_accommodation=len(dates),
             basic_short_real_m=short*1000, minimum_input_cover_m=min(map(timing_margin, months)),
             missed_lines=" / ".join(sorted({u["category"] for u in rows if u["real_shortage_bn"] > 1e-9})),
             first_uncovered=dates[0] if dates else "", last_uncovered=dates[-1] if dates else "",
             permanent_gap_months=sum(m["permanent_gap"] > 0 for m in details),
             gap_home_months=total("permanent_gap"), early_home_months=total("early_repairs"),
             leased_home_months=total("leases"), temporary_home_months=total("temporary"),
             unmet_home_months=total("unmet"), peak_unmet=max(m["unmet"] for m in details),
             peak_need_after_repairs=peak["permanent_gap"]-peak["early_repairs"],
             peak_date=f'{peak["year"]}-{peak["month"]:02d}',
             service_real_iqd_bn=total("service_real_iqd_bn"), service_issue_iqd_bn=total("service_issue_iqd_bn"),
             service_paid_iqd_bn=total("service_paid_iqd_bn"), service_reused_iqd_bn=total("service_reused_iqd_bn"),
             household_issue_iqd_bn=total("household_issue_iqd_bn"), total_issue_iqd_bn=total("total_issue_iqd_bn"),
             retired_iqd_bn=total("retired_iqd_bn"), outstanding_iqd_bn=details[-1]["outstanding_iqd_bn"],
             supplier_cash_iqd_bn=details[-1]["producer_cash_iqd_bn"])
    equal("one response per household", s["gap_home_months"], s["early_home_months"] + s["leased_home_months"]
          + s["temporary_home_months"] + s["unmet_home_months"])
    equal("settlement", s["service_paid_iqd_bn"], s["service_issue_iqd_bn"] + s["service_reused_iqd_bn"])
    equal("currency stock", s["outstanding_iqd_bn"], s["total_issue_iqd_bn"] - s["retired_iqd_bn"])
    return s, details


def compare(jobs):
    amount = credit()
    cases = [(q, method, mode, amount) for q in (10, 75)
             for method in (housing.ORIGINAL, housing.PLAN, housing.FLAT, housing.FAST)
             for mode in (EMPTY, *TESTS)]
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(trial, cases))


def chart(months):
    """Keep the physical gap visible even when the monthly service bill clears."""
    bars = [m for m in months if m["year"] <= 2033]
    width = 1008 / len(bars)
    peak = max(bars, key=lambda m: m["unmet"])
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 545" role="img" aria-labelledby="title desc">',
        '<title id="title">Where would families stay until homes are ready?</title>',
        '<desc id="desc">Monthly Iraqi housing gap with 2.3 million hypothetical places, '
        'earlier repair handovers and a fixed price building offer. '
        f'The largest remaining gap is {peak["unmet"]:,} in {peak["year"]}-{peak["month"]:02d}.</desc>',
        '<rect width="1120" height="545" fill="#f5f8f6"/>',
    ]

    def text(x, y, content, size=17, weight=400, anchor="start", color="#143649"):
        parts.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" '
                     f'font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{content}</text>')

    text(36, 48, "Where could families stay while Iraq builds?", 32, 700)
    text(36, 82, "Households in millions each month   /   75% off-peak take-up, fixed-price construction from 2030", 18)
    keys = ("leases", "early_repairs", "unmet")
    colours = ("#00695e", "#77c6b9", "#bd461b")
    for x, label, colour in zip((42, 373, 715), ("Temporary leases", "Early repair handovers", "Still need a place"),
                                 colours, strict=True):
        parts.append(f'<rect x="{x}" y="109" width="22" height="16" fill="{colour}"/>')
        text(x+32, 123, label, 18, 700)
    for i in range(4):
        y = 445 - i*90
        text(61, y+6, i, anchor="end")
        parts.append(f'<path d="M73 {y}H1081" stroke="#cddbd8"/>')
    for i, m in enumerate(bars):
        x = 73 + i*width
        y = 445
        for key, colour in zip(keys, colours, strict=True):
            h = 90*m[key]/1e6
            y -= h
            parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{width-.6:.2f}" height="{h:.2f}" fill="{colour}"/>')
        if m["month"] == 1:
            text(x+width*6, 474, m["year"], 18, 700, "middle")
    ref = 445 - 90*OPENING/1e6
    parts.append(f'<path d="M73 {ref}H1081" stroke="#173b51" stroke-width="2" stroke-dasharray="6 5"/>')
    text(1068, ref-12, f"Assumed places available   {OPENING/1e6:.2f}m", 17, 700, "end")
    text(73, 162, f'Peak shortfall   {peak["unmet"]:,} households', 18, 700, color=colours[-1])
    text(36, 519, "The full stack shows the permanent shortage. An occupied lease lasts one month in the ledger.", 18)
    return "\n".join(parts + ["</svg>", ""])


def publish(results):
    rows = [s for s, _ in results]
    cases = {(s["takeup_pct"], s["procurement"], s["response"]): (s, months) for s, months in results}
    if any(s["months_closed"] != 288 or not s["debt_cleared"] for s in rows):
        raise ValueError("review incomplete settlements before publication")
    focus = [cases[*MAIN, mode][0] for mode in (EMPTY, EARLY, HALF, OPEN, LATE, FULL, POOL_OPEN, POOL)]
    empty, early, _, opening, late, full, _, mutual = focus
    selected = [(*MAIN, k) for k in (EMPTY, OPEN, FULL, POOL)] + [(10, housing.FLAT, OPEN)]
    calendar = [m for key in selected for m in cases[key][1]]
    funded = cases[*MAIN, POOL][1]
    weak = cases[10, housing.FLAT, OPEN][0]
    affected = [s for s in rows if s["basic_misses"]]
    low = [s for s in rows if s["takeup_pct"] == 10]
    if (any(s["food_clothing_misses"] for s in rows)
            or any(s["takeup_pct"] != 10 or not s["first_miss"].startswith("2050-") for s in affected)
            or weak["minimum_input_cover_m"] <= 0):
        raise ValueError("review household and FX shortfalls before publication")
    equal("same provider bills", full["service_paid_iqd_bn"], mutual["service_paid_iqd_bn"])
    outcomes = []
    for pct in (10, 75):
        for method in (housing.ORIGINAL, housing.PLAN, housing.FLAT, housing.FAST):
            group = [cases[pct, method, mode][0] for mode in (EMPTY, *TESTS)]
            outcomes.append([f"{pct}% / {method}", sum(s["basic_misses"] > 0 for s in group),
                             sum(s["housing_short_2050"] > 0 for s in group),
                             sum(s["exposed_months"] > 0 for s in group)])
    risks = grid(["Take-up and construction", "Miss basic orders", "Still short of homes in 2050",
                  "Exposed before FX collection"], outcomes)
    comparison = grid(
        ["Accommodation policy", "Months with a gap", "Uncovered household-months, m",
         "Real cost", "Nominal paid", "Reused", "New IQD"],
        [[s["response"], s["months_without_accommodation"], value(s["unmet_home_months"]/1e6),
          *(value(s["service_" + k + "_iqd_bn"]/1000) for k in ("real", "paid", "reused", "issue"))]
         for s in focus])
    timeline = []
    for year in range(2027, 2051):
        span = [m for m in funded if m["year"] == year]
        if not any(m["permanent_gap"] for m in span):
            continue
        timeline.append([year, value(span[-1]["permanent_gap"], 0),
                         value(max(m["leases"] for m in span), 0),
                         value(fsum(m["early_repairs"] for m in span)/1e6),
                         *(value(fsum(m["service_" + k + "_iqd_bn"] for m in span)/1000)
                           for k in ("real", "reused", "issue"))])
    schedule = grid(["Year", "Permanent gap in December", "Peak leases", "Early repair months, m",
                     "Real cost", "Reused", "New IQD"], timeline)
    contrast = grid(
        ["10% off-peak take-up", "Missed basic orders, months", "First miss", "Missing deliveries, $m",
         "Permanent gap in 2050", "Closing FX, $bn"],
        [[s["response"], s["basic_misses"], s["first_miss"] or "—", value(s["basic_short_real_m"]),
          value(s["housing_short_2050"], 0), value(s["closing_fx_bn"])]
         for s in low if s["procurement"] == housing.FLAT and s["response"] in (EMPTY, OPEN, FULL, POOL_OPEN, POOL)])
    brief = f"""**How large is the temporary gap in that control case?** With {OPENING/1e6:.2f} million temporary places and earlier repairs, the fixed-price case above needs another **{opening['peak_unmet']:,} places** at its peak. [Compare monthly housing needs and digital IQD funding](national/ACCOMMODATION.md). The public register contains no verified placements."""
    guide = f"""# Where can families stay while Iraq builds?

[Permanent housing](HOUSING.md) · [All {len(rows)} national cases](../docs/data/iraq-interim-cases.csv) · [Monthly accounts for five cases](../docs/data/iraq-interim-months.csv) · [Inputs and sources](iraq/life/data/accommodation.json)

**These comparisons exclude housing already under construction.** The [national inventory tests](HOUSING_PIPELINE.md) include existing projects and completed units. Iraq opens this comparison {OPENING:,} adequate homes short. That planning estimate includes inadequate housing. It cannot tell us how many families lack any shelter or want to move. The [national housing policy, pp. 32 and 40–41]({DATA['national_policy']}#page=41) describes the deficit and gaps in vacancy and condition records. The public evidence run therefore counts **zero confirmed placements**. The model leaves {empty['unmet_home_months']/1e6:.2f} million household-months without a recorded solution under the construction terms below.

**The first bottleneck is availability.** Suppose Iraq could secure {OPENING/1e6:.2f} million additional, connected homes immediately and bring forward occupancy of paid repairs. The requirement still peaks at **{opening['peak_need_after_repairs']:,} places in {opening['peak_date']}**. The temporary supply falls short in {opening['months_without_accommodation']} months through {opening['last_uncovered']}. A fixed lease programme sized to opening need misses {opening['unmet_home_months']/1e6:.2f} million household-months.

![How the monthly shortage divides into leased homes, earlier repairs and families still waiting](../docs/images/iraq-interim.svg)

## What to do first

1. **Ask each household.** Record the district, safety risk, accessibility, space, school and transport needs and preferred remedy. Offer repair in place where safe. Declining a move or paid work leaves the permanent claim and common order intact.
2. **Find additional places.** Districts can invite voluntary offers of vacant homes and short stays. Cross-check the adequate stock, ordinary leases, tourist bookings, permanent allocations and works pipeline. Verify occupancy rights, safe connections and funded operating costs. Keep disputed addresses out until reviewed.
3. **Pay for occupancy.** Match one household to one inspected unit each month. A private invoice needs a fresh receipt and consent. End payment on departure or permanent handover. Give families a way to report poor conditions and contest a refusal.
4. **Bring repairs forward.** Inspect completed work as it becomes usable. Record the first safe move-in and its permanent allocation. Preserve the original repair invoice. Where district offers run short, publish the missing places and request new bids with priced connections, materials, installers and a delivery date.

## How much would it cost?

The [International Trade Centre report, p. 22]({DATA['url']}) gives an average rent of **{RENT:,} IQD a month** in the BEIT survey. {DATA['scope']} At this rate the opening requirement costs **{funded[0]['service_real_iqd_bn']:,.2f} billion IQD for January 2027**. Actual rent, adaptations, moving, administration, utility connections and emergency provision need local quotes.

These are full-country replays through 2050. The main comparison assumes 75% take-up of unused off-peak power, an opening oil shipment disruption, forward tooling, earlier construction orders, repair of some retired units and a phased FX review. It tests a hypothetical fixed **$30,000 serviced home with a one-year build from 2030**. The population reaches {mutual['residents_2050_m']:.2f} million. Each replay draws and repays ${mutual['loans_bn']:.2f}bn in equipment credit. Housing leases draw no additional FX. The assumptions include spare connections and operating inputs. They cannot justify taking capacity away from existing residents or visitors.

**All money in the next two tables is trillion IQD.** Real costs use constant 2024 prices. Nominal invoices track the national retail index in the trial, a proxy for changes in rent. Nominal payments equal reused balances plus new IQD before rounding. One household served for two months counts twice in the duration columns.

{comparison}

“Opening places” assumes {OPENING:,} available units, and “Half opening places” assumes {OPENING//2:,}. “Match need” calculates the number of offers required every month, with no assumed ceiling. No inventory establishes that supply. The empty register and repairs-only cases incur no additional rent. Earlier occupancy alone brings forward {early['early_home_months']/1e6:.2f} million household-months of access. With enough leases, earlier repairs reduce the real service bill by **{(late['service_real_iqd_bn']-full['service_real_iqd_bn'])/1000:.2f} trillion IQD** across the two replays. Financing and later construction can respond, so their permanent shortages can differ.

### If a producer mutual helps pay every eligible invoice

{schedule}

From December {timeline[-1][0]} the model has enough permanent housing nationally through 2050 in this case. The temporary programme winds down as homes arrive. The model still records essential power shortfalls in {mutual['power_short_months']} months and care shortfalls in {mutual['care_short_months']}. A national total cannot establish suitable local access.

- **Direct issue** pays the domestic provider for the occupied service through a public clearing account. The household retains its common order. No new IQD is issued for an empty unit, an unfilled application or an already purchased repair.
- **Producer mutual** assumes firms agree to contribute available opening balances. The calculation protects current deficits, worker claims, payroll, loan reserves, equipment principal, renewal and prior distributions. It also checks old circulating IQD after tracked savings, wages, redemptions and wallet allocations. Overdue senior claims suspend contributions. New IQD covers the remaining service invoice. A contribution transfers money between firms and housing providers without retiring it. This is a national liquidity test. Firm-level consent and collectability are unknown.
- **One service, one payment.** Under matched need and earlier repairs the mutual reduces gross additional issuance from {full['service_issue_iqd_bn']/1000:.2f} to {mutual['service_issue_iqd_bn']/1000:.2f} trillion IQD. Both paths pay {mutual['service_paid_iqd_bn']/1000:.2f} trillion nominally. Closing national liabilities include household issues and retirements too. The respective balances are {full['outstanding_iqd_bn']/1000:,.2f} and {mutual['outstanding_iqd_bn']/1000:,.2f} trillion IQD. These runs do not establish monetary sustainability.

## What else could go wrong?

The {len(rows)} paths cross four construction policies, two rates of voluntary electricity shifting and eight accommodation policies. All repay equipment debt. **{len(affected)} of {len(rows)} miss at least one basic order**, all at 10% electricity take-up. Across those runs {sum(s['basic_misses'] for s in rows)} monthly tests fail in 2050. Food and clothing pass throughout. The missed products include recreation, appliances, furniture, digital access, local services and household support. The download gives the categories, real value missing and lowest opening FX margin for each case.

**Each row counts failures among eight accommodation policies.** “All three” combines earlier orders, repairs and phased reserves at existing construction prices. Both $30,000 offers add a one-year build. “30k one year” also assumes a 3% annual price decline, which needs supplier evidence. Exposure means opening FX would fall short if all protected inputs and scheduled loan service had to be paid before current receipts.

{risks}

### What changes under the same fixed-price offer?

{contrast}

At low take-up, {OPENING/1e6:.2f} million leases and earlier repairs leave **${weak['basic_short_real_m']:.2f}m** of {weak['missed_lines'].lower()} orders unmet in {weak['first_miss']}, even with positive opening FX cover. Changing the funding source alone does not resolve that physical shortage. Earlier housing payments affect supplier balances, national spending and subsequent supply decisions. Rerun the whole plan after a change. A larger programme need not produce a proportionally larger shortage.

## Settlement and evidence rules

The national construction ledger reports annual handovers in December. January to November use the last closed shortage. December applies completed construction, repairs, retirements and household growth before matching. Whole households are rounded to the nearest unit. The earlier-repair sensitivity allows a cumulative one twelfth of this year's funded repair completions per month through November. This tests an even inspection schedule. The actual register requires an accepted occupancy record for each month. No temporary placement changes title, brings a new build forward or removes a household from the permanent queue.

The [settlement](iraq/life/accommodation.py) records the occupied service as additional public domestic use. It supplies no generic factory capacity, household cash or foreign currency. The [audit](iraq/audit.py) reconciles the dated need, paid repairs, public use, clearing account, producer cash and issuer liability. In the downloads `_iqd_bn` is billion IQD. Other monetary `_bn` and `_m` fields are billion and million constant 2024 USD equivalents. `status` is the basic order and payment timing test. Check `unmet_home_months`, `housing_short_2050` and `access_verified` separately.

### Run privately with documented placements

Run `python3 -B scripts/interim_housing.py --register /private/placements.json` outside any public build. It replays the whole country with the fixed-price construction terms, prints aggregate results only and leaves the published files untouched. It uses the recorded nominal domestic invoice and direct issuance. There is no hypothetical fill or mutual contribution in this mode.

| Required JSON list | Required fields in each record |
| --- | --- |
| `excluded` | Stable pseudonymous unit identifiers already used or unavailable, supplied as strings |
| `handovers` | `year`, `month`, `unit` and `household` for permanent allocations |
| `stays` | `year`, `month`, `unit`, `household`, `district`, globally unique `receipt`, `kind`, integer `iqd` and six confirmations |

Each stay requires `verified`, `consent`, `safe`, `utilities`, `additional` and `unmet` to be true. Use `lease` or `temporary` with a positive monthly invoice. A `repair` must have zero invoice and match the same unit and household at that December's handover. Distinct early repairs cannot exceed the funded completions. Identifiers ignore case and extra spaces. Keep the crosswalk, source invoices, eligibility checks and consent records private. The simulator checks internal consistency. Only local verification can establish occupancy, consent and list completeness.

Run `python3 -B scripts/interim_housing.py --check` to verify all public outputs or omit `--check` to rebuild. The monthly file covers four 75% fixed-price paths (empty register, opening places, matched need and matched need with the mutual) plus the 10% opening-places stress. The case file covers every path.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT / "NATIONAL_RECORD.md").read_text(), {"interim-housing": brief}),
        "national/ACCOMMODATION.md": guide,
        "docs/data/iraq-interim-cases.csv": table(rows),
        "docs/data/iraq-interim-months.csv": table(calendar),
        "docs/images/iraq-interim.svg": chart(cases[*MAIN, OPEN][1]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--register", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.register:
        summary, _ = trial((*MAIN, PRIVATE, credit()), json.loads(args.register.read_bytes()))
        print(json.dumps(summary, indent=2))
    else:
        results = compare(args.jobs)
        for path, contents in publish(results).items():
            file = ROOT / path
            if args.check:
                if not file.is_file() or file.read_text() != contents:
                    raise SystemExit("Stale interim housing comparison in " + path)
            else:
                file.write_text(contents)
        print(len(results), "national paths,", sum(s["months_closed"] for s, _ in results), "closed months")
