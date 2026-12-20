"""Rebuild full national housing paths with material reservations and funded plant orders."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

import housing_pipeline as homes
from iraq.audit import equal
from iraq.life import replay
from iraq.life.catalogue import OPEN, read
from iraq.life.housing_cement import PRICE, PLANT
from national_statements import grid, replace_tables, value
from render_readme import ROOT, table

DATA = read("housing_cement")
LOW, HIGH = DATA["surplus_2025_mt"], DATA["conditional_surplus_2027_mt"]
BASE, HEAVY = DATA["reference_home_t"]
MILLION = 1_000_000
CONTROL = "No material check"


def options():
    yield CONTROL, None
    for offer in (LOW, HIGH):
        for basis in ("utilities", "delivered"):
            for expand in (False, True):
                tag = f"{offer} Mt / {basis} / " + ("expand" if expand else "existing")
                yield tag, dict(net_mt=offer, supply=basis, expand=expand, homes_t=BASE, finishing_t=10, repairs_t=4)
    for offer in (LOW, HIGH):
        yield f"{offer} Mt / utilities / existing / {BASE/2:g}+10 t", dict(
            net_mt=offer, supply="utilities", expand=False, homes_t=BASE/2, finishing_t=10, repairs_t=4)
    for offer, new, finish in ((LOW, BASE/2, 10), (HIGH, BASE/2, 10), (LOW, HEAVY, 20),
                               (0, BASE, 10), (LOW, BASE, 0), (HIGH, BASE, 0)):
        tag = f"{offer} Mt / utilities / expand / {new:g}+{finish} t"
        yield tag, dict(net_mt=offer, supply="utilities", expand=True, homes_t=new, finishing_t=finish, repairs_t=4)


def trial(args):
    pct, name, count, first, tag, rule, draw = args
    priority = "Finish first" if first else "Repair first"
    key = f"{pct}% / {name} / {count} / {priority} / {tag}"
    terms = homes.terms(pct, homes.interim.POOL, draw, homes.programme(name, count, .5, first))
    # Keep the same processor book in the control. A generic cement tender
    # cannot also claim import displacement from these tonnes.
    terms["plants"] = [p for p in terms["plants"] if p["resource"] != "Cement"]
    if rule:
        terms["policy"]["housing_plan"]["cement"] = rule
    run = replay(**terms)
    s = homes.housing.report(key, "", run["programme_closed_fx"], run=run)[0]
    del s["start"], s["stop"]
    equal("matched borrowing", s["loans_bn"], draw)
    monthly = run["programme_monthly"]
    units = {r["year"]: r for r in run["construction"] if r["id"] == "homes"}
    annual = []
    for i, y in enumerate(run["national"][1:]):
        row = units[y["year"]]
        span = monthly[12*i:12*i+12]
        annual.append(dict(case=key, year=y["year"], permanent_gap=y["remaining_gap"],
                           finished=row.get("pipeline_ready", 0), new_starts=row["starts"],
                           repaired=y["restored_homes"]-run["national"][i]["restored_homes"],
                           investment_bn=y["investment_bn"], renewal_paid_bn=y["renewal_paid_bn"],
                           network_paid_bn=y["network_paid_bn"], home_bid_bn=y["home_bid_bn"],
                           housing_paid_bn=y["housing_paid_bn"], housing_fx_bn=y["housing_fx_bn"],
                           housing_local_iqd_bn=y["housing_local_iqd_bn"],
                           lease_months=fsum(m["interim_leases"] for m in span),
                           lease_real_iqd_bn=fsum(m["interim_use_m"] for m in span)*homes.interim.RATE/1000,
                           **{k: v for k, v in y.items() if k.startswith("cement_")}))
    last = max((a["year"] for a in annual if a["permanent_gap"] > 1e-6), default=OPEN.year)
    s.update(takeup_pct=pct, programme=name, units=count, priority=priority, policy=tag, **(rule or {}),
             first_clear=next((a["year"] for a in annual if a["permanent_gap"] <= 1e-6), None),
             clear_from=last+1 if last < annual[-1]["year"] else None,
             opening_gap=monthly[0]["interim_gap"], end_gap=annual[-1]["permanent_gap"])
    for k in ("lease_months", "lease_real_iqd_bn", "housing_paid_bn", "housing_local_iqd_bn", "housing_fx_bn"):
        s[k] = fsum(a[k] for a in annual)
    if rule:
        for k in ("cement_works_bn", "cement_capital_fx_bn", "cement_capital_local_iqd_bn",
                  "cement_running_local_iqd_bn", "cement_parts_fx_bn", "cement_used_t", "cement_existing_t",
                  "cement_new_t", "cement_added_t"):
            s[k] = fsum(a[k] for a in annual)
        new = fsum(a["cement_live_t"]*a["cement_uptime"] for a in annual)
        s.update(peak_bid_t=max(a["cement_demand_t"] for a in annual),
                 short_years=sum(a["cement_gap_t"] > 1e-6 for a in annual),
                 new_use_fraction=s["cement_new_t"]/new if new else None)
    return s, annual


def compare(jobs):
    credit = homes.interim.credit()
    inventory = [(pct, name, homes.SCALE, first) for pct in (75, 10)
                 for name in (homes.MIXED, homes.WORK) for first in (True, False)]
    inventory.extend((75, homes.MIXED, units, True) for units in (2_500_000, 3_000_000))
    inventory.append((75, homes.SPLIT, homes.SCALE, True))
    cases = [(*opening, tag, rule, credit) for opening in inventory for tag, rule in options()]
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(trial, cases))


def chart(years):
    """Show the tonnes required by otherwise affordable work and slack after the peak."""
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="510" viewBox="0 0 1120 510" '
        'role="img" aria-labelledby="title desc">',
        '<title id="title">Cement for Iraqi housing, 2027–2050</title>',
        '<desc id="desc">Stacked bars show dispatched and missing tonnes. The line shows available '
        'supply, including paid expansions after commissioning. Some years have no funded orders.</desc>',
        '<rect width="1120" height="510" rx="14" fill="#f5f8f7"/>',
        '<g font-family="DejaVu Sans, sans-serif" fill="#142d40">',
        '<text x="40" y="47" font-size="27" font-weight="bold">How much cement can reach housing projects?</text>',
        f'<text x="40" y="78" font-size="17">Annual million tonnes   ·   {LOW} Mt offer with utility stress'
        f'   ·   Funded expansion   ·   {BASE} t per new home</text>',
        '<rect x="43" y="104" width="20" height="16" fill="#007365"/>',
        '<text x="74" y="118" font-size="16">Used on housing</text>',
        '<rect x="246" y="104" width="20" height="16" fill="#d88547"/>',
        '<text x="277" y="118" font-size="16">Short of affordable orders</text>',
        '<path d="M548 112h32" stroke="#172d50" stroke-width="3"/>',
        '<text x="592" y="118" font-size="16">Available after utility losses</text>',
    ]
    maximum = max(max(a["cement_demand_t"], a["cement_available_t"]) for a in years)
    top = (int(maximum/(20*MILLION))+1)*20
    scale = 275/(top*MILLION)
    for j in range(5):
        y = 420-j*275/4
        parts.append(f'<path d="M70 {y}h1010" stroke="#c8d8d9"/>'
                     f'<text x="54" y="{y+5}" font-size="15" text-anchor="end">{j*top//4}</text>')
    points = []
    for j, a in enumerate(years):
        x = 91 + 42*j
        y = 420
        for k, color in (("cement_used_t", "#007365"), ("cement_gap_t", "#d88547")):
            height = a[k]*scale
            y -= height
            parts.append(f'<rect x="{x-13}" y="{y:.2f}" width="26" height="{height:.2f}" fill="{color}"/>')
        points.append(f'{x},{420-a["cement_available_t"]*scale:.2f}')
        if j % 2 == 0 or j == len(years)-1:
            parts.append(f'<text x="{x}" y="446" text-anchor="middle" font-size="14">{a["year"]}</text>')
    parts += [f'<polyline points="{" ".join(points)}" fill="none" stroke="#172d50" stroke-width="3"/>',
              '<text x="40" y="486" font-size="16">No bar means no affordable award that year. '
              'A line above a bar means unused supply for housing.</text></g></svg>']
    return "\n".join(parts) + "\n"


def columns(rows):
    """Leave untested material fields blank for the financial controls."""
    fields = dict.fromkeys(k for row in rows for k in row)
    return table([fields | row for row in rows])


def publish(results):
    index = {(s["takeup_pct"], s["programme"], s["units"], s["priority"], s["policy"]): (s, a)
             for s, a in results}
    if len(index) != len(results) or any(s["months_closed"] != 288 for s, _ in results):
        raise ValueError("duplicate or incomplete housing supply case")
    shown = {}

    def pick(offer=LOW, *, basis="utilities", expand=True, new=BASE, finish=10, pct=75,
             programme=homes.MIXED, count=homes.SCALE, first=True):
        rule = dict(net_mt=offer, supply=basis, expand=expand, homes_t=new, finishing_t=finish, repairs_t=4)
        tag = CONTROL if offer is None else next(k for k, v in options() if v == rule)
        row, years = index[pct, programme, count, "Finish first" if first else "Repair first", tag]
        shown[row["case"]] = years
        return row

    def at(s, year):
        return shown[s["case"]][year - OPEN.year - 1]

    light = BASE/2
    base, lean = pick(), pick(new=light)
    finish, repair = pick(HIGH, new=light), pick(HIGH, new=light, first=False)
    paths = [
        ("No cement check", pick(None)), (f"{LOW} Mt only", pick(expand=False)),
        (f"{HIGH} Mt only", pick(HIGH, expand=False)), (f"{LOW} Mt + expansion", base),
        (f"{HIGH} Mt + expansion", pick(HIGH)), (f"{LOW} Mt + expansion, cement already on site for finishing", pick(finish=0)),
        (f"{LOW} Mt + expansion, {light:g} t design", lean),
        (f"{HIGH} Mt only, {light:g} t design", pick(HIGH, expand=False, new=light)),
        (f"{HIGH} Mt + expansion, {light:g} t design", finish),
        (f"{LOW} Mt + expansion, {HEAVY} t new and 20 t finishing", pick(new=HEAVY, finish=20)),
        ("No initial offer, expansion only", pick(0)),
        (f"Full {LOW} Mt and full expansion output", pick(basis="delivered")),
        (f"Full {HIGH} Mt and full expansion output", pick(HIGH, basis="delivered")),
    ]
    outcomes = grid(
        ["Annual supply for housing", "First clear", "Clear through 2050 from", "2050 gap", "Lease months, m",
         "Plant spend, $bn"],
        [[name, s["first_clear"] or "—", s["clear_from"] or "—", value(s["end_gap"], 0),
          value(s["lease_months"]/MILLION, 1), value(s["cement_works_bn"]) if "cement_works_bn" in s else "—"]
         for name, s in paths])
    policy = [(f"{LOW} Mt, {BASE} t", base), (f"{LOW} Mt, {light:g} t", lean),
              (f"{HIGH} Mt, {light:g} t", finish), (f"{HIGH} Mt, {light:g} t, repair first", repair)]
    costs = grid(
        ["Offer and design", "Added Mt/yr", "New output used¹", "Local plant capital, IQD tn",
         "Plant FX, $bn", "Imported running inputs, $bn", "Lease bill, IQD tn"],
        [[label, value(s["cement_added_t"]/MILLION), f'{s["new_use_fraction"]:.1%}',
          value(s["cement_capital_local_iqd_bn"]/1000), value(s["cement_capital_fx_bn"]),
          value(s["cement_parts_fx_bn"]), value(s["lease_real_iqd_bn"]/1000)] for label, s in policy])
    matches = [
        ("1m ready, 1m unfinished", finish), ("Same opening", repair),
        ("2m unfinished", pick(HIGH, new=light, programme=homes.WORK)),
        ("Same opening", pick(HIGH, new=light, programme=homes.WORK, first=False)),
        ("1m counted, 0.5m ready, 0.5m unfinished", pick(HIGH, new=light, programme=homes.SPLIT)),
        ("2.5m, half ready", pick(HIGH, new=light, count=2_500_000)),
        ("3m, half ready", pick(HIGH, new=light, count=3_000_000)),
        ("1m ready, 1m unfinished, 10% off-peak", pick(HIGH, new=light, first=False, pct=10)),
    ]
    ordering = grid(
        ["Opening inventory", "Priority", "Opening gap", "2028 gap", "2029 gap", "Clear through 2050 from",
         "2050 gap", "Lease months, m"],
        [[label, s["priority"], value(s["opening_gap"], 0), value(at(s, 2028)["permanent_gap"], 0),
          value(at(s, 2029)["permanent_gap"], 0), s["clear_from"] or "—", value(s["end_gap"], 0),
          value(s["lease_months"]/MILLION, 1)] for label, s in matches])
    demand = at(base, 2030)
    rows = [s.copy() for s, _ in results]
    for row in rows:
        row["timing_test"] = row.pop("status")
        del row["housing_short_2050"]
    tested = [s for s in rows if "net_mt" in s]
    months = sum(s["months_closed"] for s in rows)
    change = (base["lease_months"]-lean["lease_months"])/MILLION
    brief = f"""**Can Iraq supply the building sites?** [The cement comparison](national/HOUSING_CEMENT.md) follows work from Iraqi plants to housing orders. With one million homes ready and one million unfinished, testing {light:g} instead of {BASE} tonnes per new home reduces modelled plant investment from **${base['cement_works_bn']:.2f}bn to ${lean['cement_works_bn']:.2f}bn** and temporary leasing by **{change:.1f} million household-months**. Both cases start with the same {LOW} million tonne annual offer and allow expansion. The lighter design needs engineering and cost checks. A national surplus still needs contracts and transport to reach each site."""
    guide = f"""# Can Iraqi cement producers supply the housing programme?

[Opening homes](HOUSING_PIPELINE.md) · [Sources and assumptions](iraq/life/data/housing_cement.json) · [All {len(rows)} national paths](../docs/data/iraq-housing-cement.csv) · [Annual accounts for the {len(shown)} paths below](../docs/data/iraq-housing-cement-annual.csv)

**Before paying for a new kiln, check what is already on the building site, what existing producers can deliver and how much material the design needs.** Iraq starts this test with two million completed or unfinished units. The main comparison assumes one million are additional homes already available and one million still require work. The actual split and overlap with occupied housing remain unknown.

In the {LOW} million tonne case, a design that halves cement per new dwelling at the same installed price cuts modelled investment in additional plants by **${base['cement_works_bn']-lean['cement_works_bn']:.2f}bn**. It also reduces the temporary housing bill by **{(base['lease_real_iqd_bn']-lean['lease_real_iqd_bn'])/1000:.2f} trillion IQD** over 2027–50. There is a trade-off. The last shortfall occurs a year later with the lighter design. This comparison tests the value of engineering work. A safe, durable design at that price still needs evidence.

## Start with Iraq's existing production

| Evidence | How it enters the national accounts |
| --- | --- |
| [USGS, 2024 Iraq production table]({DATA['production']}) reports {DATA['output_2024_t']/MILLION:g} million tonnes of hydraulic cement. | Annual production already serves customers. No automatic credit for that whole flow. |
| [Iraqi cement producers, October 2025]({DATA['industry']}) estimated at least {LOW} million tonnes of surplus for 2025 and projected {HIGH} million in 2027 if works under construction opened. | Test each as a separate annual offer after other customers. Never add the offers together or add them to historical output. Neither is guaranteed to housing. |
| [Basra governorate article]({DATA['housing']}) quotes {BASE}–{HEAVY} tonnes per home of 100–125 m². | A rough reference. Compare {BASE} with a proposed {light:g} tonne alternative at the same home price. The heavier case also changes finishing requirements. |

**What is left to buy?** An additional usable home enters opening stock once. A prepaid handover gets no new bill. An unfinished unit has an assumed ${homes.PRICE/2:,.0f} balance and needs 10 tonnes, or zero where cement is already on site. A repair uses 4 tonnes. These are unverified remaining quantities. The test allows {HEAVY} tonnes for new work and 20 for finishing together as a high-use sensitivity. Building type, floor area, shared foundations and progress matter. A percentage of the cost paid cannot establish the tonnes remaining.

## When are homes ready?

This is a separate [national construction stress](HOUSING.md) with a 2027 oil disruption, no newly documented export orders, ${base['loans_bn']:.2f}bn in matched equipment borrowing and {base['residents_2050_m']:.2f} million residents in 2050. The bid for new serviced homes from 2030 assumes $30,000 and one year to handover. The first table prioritises finishing before repairs, then new starts, with 75% take-up of voluntary off-peak electricity use. All material cases use {BASE} t per new home unless labelled. Mt means million tonnes.

{outcomes}

Each gap counts adequate homes missing at December close. **First clear** is the first zero. **Clear through 2050 from** requires every later December to stay clear. A dash means the milestone was never reached or the cost was outside the control. One million lease months could mean 100,000 households for ten months. Here the [accommodation model](ACCOMMODATION.md) assumes a mutual can pay for a suitable lease for every household still waiting after early repairs. The totals measure what such provision would require. Occupancy, affordability, consent and local access need verification.

![Cement requested, used and available for housing by year](../docs/images/iraq-housing-cement.svg)

By 2030, awards that already have money and crews request **{demand['cement_demand_t']/MILLION:.2f} Mt** in the plotted case. Available supply is **{demand['cement_available_t']/MILLION:.2f} Mt**. Rejected bids can return in later years. Adding annual shortfalls would count some work repeatedly. The blue line can exceed the bars when annual supply outlasts the backlog or there is no funded order.

The utility stress multiplies capacity by the annual mean of the lower monthly electricity and process-water service fractions used in the national model. This is a stress on availability, with no kiln-specific metering. The two full-delivery cases assume suppliers can meet their offers including new production without a further reduction. The annual figures do not model storage, individual haul routes, imports of finished cement or competition for those tonnes from additional non-housing projects.

## Which work should come first?

The next comparison uses the conditional {HIGH} Mt offer, expansion, utility stress and the {light:g} t design. All opening projects are additional except where marked counted. The 10% case changes only off-peak take-up against the corresponding 75% repair-first case.

{ordering}

With half ready, repairs first leaves more homes missing in 2028. It catches up in 2029. Both sequences first clear in {repair['first_clear']}. The difference later comes from the timing of funded work. In the finish-first path the model awards no housing work in 2044–46. In 2046 renewal absorbs the entire ${at(finish,2046)['investment_bn']:.2f}bn investment budget. In the repair-first path ${at(repair,2046)['investment_bn']:.2f}bn of investment covers ${at(repair,2046)['renewal_paid_bn']:.2f}bn for renewal and ${at(repair,2046)['housing_paid_bn']:.2f}bn in housing awards alongside other work. The 2047 gaps are {at(finish,2047)['permanent_gap']:,.0f} and {at(repair,2047)['permanent_gap']:,.0f} respectively. More material alone cannot create an award when construction funds or crews are committed elsewhere. These results depend on the rest of the national economy and do not establish a universally preferred sequence.

## Who pays for expansion?

{costs}

¹ Housing use of additional plants divided by their available output after commissioning and utility losses through 2050. Other buyers could use spare capacity, but there is no sale credited here. This ratio can be low even if one peak year is short. Test smaller lots, phased contracts and other paying customers before ordering a permanent expansion.

1. The [allocator](iraq/life/housing_cement.py) checks the annual orders that can already afford crews and funding. It reserves cement once in the chosen priority, following the individual project balances in handover and price order. Existing producers supply the first tonnes. Only the portion with material receives an award.
2. If expansion is enabled, the extra annual capacity requested equals demand less the existing offer, operating additions and work already ordered, floored at zero. Power losses alone cannot trigger duplicate kilns. New works can spend only funds released by blocked bids and use the same installation hours. Other work can use the balance. The study makes no new plant commitments due beyond 2050.
3. The [gateway processor proposal](iraq/life/gateway.py) assumes ${PRICE:,.2f} per annual tonne of finished capacity, {PLANT['yield_fraction']:.0%} yield, {PLANT['lead']} years to operation and {PLANT['life']} years of life. These are scalable planning assumptions. Actual bids need discrete plant sizes, quarry rights, fuel, electricity, water, emissions, crews and delivery dates.
4. Plant investment and housing are separate shares of the paid construction account. Both use its realised import share. Each tonne of feed for additional output attributes ${PLANT['imported']} of foreign inputs and ${PLANT['local']+PLANT['repair']} equivalent of local operation and repair **within** the housing invoice. Do not add these costs again. No second import saving, money issue or export receipt arises. The generic cement import-replacement tender is excluded from every case here, including the control. Earlier studies retain their original processor book.

## What would justify investment?

Request a dated list of projects and remaining quantities by phase, including paid material on site. Match each order to a producer's dispatch records net of existing contracts, a haulage price, utilities and an accepted handover. Compare bids on equivalent safety, lifetime, comfort, cooling needs, accessibility and maintenance. Include steel, aggregate, utilities and replacement materials before claiming the lower-cement design saves resources overall.

Across **{months:,} monthly settlements**, {sum(s['timing_test']=='pass' for s in rows)} of {len(rows)} paths pass the financial timing test. Only **{sum(bool(s['clear_from']) for s in tested)} of {len(tested)}** with explicit material checks finish 2050 without a national housing shortage. The remaining {len(rows)-len(tested)} paths are financial controls. No case verifies universal physical access. This study leaves the standard national scenarios unchanged.

Run `python3 -B scripts/housing_cement.py --check` to reconstruct the tables, graphic and accounts. Omit `--check` to refresh them. The [audit](iraq/audit.py) reconstructs dispatch, priority, outstanding projects, working plants, commissioning and both currencies. In the downloads, `_bn` denotes billions in constant 2024 USD equivalents unless marked IQD. `_t` denotes metric tonnes, or tonnes per year for plant capacity. Blank material fields in controls mean untested. `lease_months` counts household-months. `end_gap` is the 2050 closing shortage.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT/"NATIONAL_RECORD.md").read_text(), {"housing-cement": brief}),
        "national/HOUSING_CEMENT.md": guide,
        "docs/data/iraq-housing-cement.csv": columns(rows),
        "docs/data/iraq-housing-cement-annual.csv": columns([r for annual in shown.values() for r in annual]),
        "docs/images/iraq-housing-cement.svg": chart(shown[base["case"]]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    results = compare(args.jobs)
    for path, contents in publish(results).items():
        file = ROOT/path
        if args.check:
            if not file.is_file() or file.read_text() != contents:
                raise SystemExit("Stale housing material comparison in " + path)
        else:
            file.write_text(contents)
    print(len(results), "national paths,", sum(s["months_closed"] for s, _ in results), "closed months")
