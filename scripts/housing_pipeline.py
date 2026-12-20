"""Rebuild national housing comparisons starting with work already under way."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum
from pathlib import Path

import interim_housing as interim
from iraq.audit import equal
from iraq.life import replay
from iraq.life.catalogue import DESIGN, OPEN, read
from iraq.life.security import assess
from national_statements import grid, replace_tables, value
from render_readme import ROOT, table

housing = interim.housing
DATA = read("housing_pipeline")
ACTIVE = DATA["active_cities"]
PRICE = DESIGN["build"]["price"] * 1000
SCALE = DATA["national_test"]["units"]
BASE = "Already counted"
WORK = "Unfinished"
READY = "Available at opening"
PHASED = "Five releases"
LATE = "Connections delayed"
WAIT = "Completed awaiting handover"
MIXED = "Half ready"
OVERLAP = "Half counted"
SPLIT = "Half counted, quarter ready"
COSTS = (0.25, 0.5, 0.75, 1.0)
SPLITS = {BASE: (1, 0), READY: (0, 1), MIXED: (0, .5), OVERLAP: (.5, 0), SPLIT: (.5, .25),
          WORK: (0, 0), PHASED: (0, 0), LATE: (0, 0), WAIT: (0, 0)}


def programme(name, count, fraction, priority):
    overlap, available = SPLITS[name]
    years = 5 if name == PHASED else 1
    lines = []
    for i in range(years):
        year = OPEN.year + 1 + i
        units = (i+1)*count//years - i*count//years
        lines.append(dict(project=f"National release {year}", units=units, first=year,
                          in_stock=round(units*overlap), available=round(units*available),
                          handover=year + (2 if name == LATE else 0), balance_usd=PRICE*fraction))
    return dict(projects=lines, finish_first=priority)


def terms(pct, mode, draw, rule):
    t = housing.terms(housing.SHOCK, pct, housing.FLAT, draw)
    t["policy"]["housing_plan"]["pipeline"] = rule
    if mode == interim.EMPTY:
        service = dict(register=dict(excluded=[], handovers=[], stays=[]))
    else:
        service = dict(places=None, phased_repairs=True, mutual=True, rent_iqd=interim.RENT)
    t["policy"]["interim_housing"] = service
    return t


def trial(args, register=None):
    pct, mode, name, count, fraction, priority, draw = args
    rule = register if register is not None else programme(name, count, fraction, priority)
    t = terms(pct, mode, draw, rule)
    run = replay(**t)
    label = ("Finish first" if priority else "Repair first") if fraction or register else "No new bill"
    key = f"{pct}% / {mode} / {count} / {name} / {fraction:.0%} / {label}"
    s = housing.report(key, "", run["programme_closed_fx"], run=run)[0]
    del s["start"], s["stop"]
    equal("same equipment credit", s["loans_bn"], draw)
    monthly = run["programme_monthly"]
    order = assess(run)
    items = {a["year"]: a for a in run["construction"] if a["id"] == "homes"}
    annual = []
    for j, y in enumerate(run["national"][1:]):
        a = items[y["year"]]
        span = monthly[j*12:j*12+12]
        inherited = a.get("pipeline_ready", 0)
        annual.append(dict(case=key, year=y["year"], inherited_handed_over=inherited,
                           inherited_unfunded=a.get("pipeline_unfunded", 0),
                           funded_awaiting_handover=a.get("pipeline_waiting", 0),
                           finish_bn=y.get("finishing_bn", 0), finish_local_iqd_bn=y.get("finishing_local_iqd_bn", 0),
                           finish_fx_bn=y.get("finishing_fx_bn", 0), housing_total_bn=y["housing_paid_bn"],
                           new_starts=a["starts"], new_delivered=a["ready"]-inherited,
                           repaired=y["restored_homes"]-run["national"][j]["restored_homes"],
                           retired=y["retired_homes"], closing_stock=y["adequate_homes_stock"],
                           permanent_gap=y["remaining_gap"], interim_unmet=sum(m["interim_unmet"] for m in span),
                           leases_peak=max(m["interim_leases"] for m in span),
                           lease_real_iqd_bn=fsum(m["interim_use_m"] for m in span)*interim.RATE/1000,
                           lease_issue_iqd_bn=fsum(m["interim_issue_m"] for m in span)*interim.RATE/1000,
                           lease_reused_iqd_bn=fsum(m["interim_reused_m"] for m in span)*interim.RATE/1000))
    gross = sum(p["units"] for p in rule["projects"])
    counted = sum(p["in_stock"] for p in rule["projects"])
    available = sum(p["available"] for p in rule["projects"])
    opening = gross-counted-available
    totals = {k: fsum(row[k] for row in annual) for k in
              ("inherited_handed_over", "finish_bn", "finish_fx_bn", "finish_local_iqd_bn", "housing_total_bn",
               "lease_real_iqd_bn", "lease_issue_iqd_bn", "lease_reused_iqd_bn", "interim_unmet", "new_starts")}
    equal("initial projects only once", opening, totals["inherited_handed_over"]
          + annual[-1]["inherited_unfunded"] + annual[-1]["funded_awaiting_handover"])
    last_gap = max((a["year"] for a in annual if a["permanent_gap"] > 1e-6), default=OPEN.year)
    s.update(takeup_pct=pct, accommodation=mode, programme=name, priority=label,
             gross=gross, already_counted=counted, opening_additions=available,
             remaining_price_fraction=fraction if register is None else None, opening_work=opening,
             opening_gap=monthly[0]["interim_gap"], opening_stock=run["national"][0]["adequate_homes_stock"],
             inherited_2027=annual[0]["inherited_handed_over"], gap_2027=annual[0]["permanent_gap"],
             gap_2028=annual[1]["permanent_gap"], repairs_due_2028=annual[1]["repaired"],
             max_leases=max(a["leases_peak"] for a in annual), food_clothing_misses=order["goods_short_months"],
             clear_from=last_gap+1 if last_gap < annual[-1]["year"] else None, **totals)
    return s, annual


def compare(jobs):
    credit = interim.credit()
    cases = []
    for pct in (10, 75):
        for mode in (interim.EMPTY, interim.POOL):
            for name in (BASE, READY, WAIT):
                cases.append((pct, mode, name, SCALE, 0, False, credit))
            for name in (WORK, MIXED, OVERLAP, SPLIT, PHASED, LATE):
                for cost in COSTS if name in (WORK, MIXED) else (.5,):
                    for first in (False, True):
                        cases.append((pct, mode, name, SCALE, cost, first, credit))
            for count in (round(SCALE*1.25), round(SCALE*1.5)):
                for name in (WORK, MIXED):
                    for first in (False, True):
                        cases.append((pct, mode, name, count, .5, first, credit))
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(trial, cases))


def chart(paths):
    """Track the same households and permanent stock over the first seven closes."""
    paints = ("#53657e", "#ab431c", "#156fbb", "#006850")
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 555" role="img" aria-labelledby="title desc">',
        '<title id="title">When do two million homes change the housing gap?</title>',
        '<desc id="desc">Iraq, January 2027 and year-end to 2033. '
        'Compare units already counted, unfinished, half available and fully available. '
        'Remaining construction costs half the opening new-build price in this test.</desc>',
        '<rect width="1120" height="555" fill="#f6f9f7"/>',
    ]

    def text(x, y, words, size=17, weight=400, anchor="start", color="#173a50"):
        parts.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" '
                     f'font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{words}</text>')

    text(40, 48, "When do two million homes change the shortage?", 31, 700)
    text(40, 81, "Iraq   /   Millions of households short of adequate homes   /   Opening and each December", 18)
    for x, label, paint in zip((45, 345, 570, 795),
                               ("Already counted", "All unfinished", "Half available", "All available"),
                               paints, strict=True):
        parts.append(f'<path d="M{x} 122h32" stroke="{paint}" stroke-width="5"/>')
        text(x+41, 128, label, 17, 700, color=paint)
    points = [[s["opening_gap"]] + [a["permanent_gap"] for a in years[:7]] for s, years in paths]
    ceiling = max(1, max(map(max, points))//1e6+1)
    for level in range(int(ceiling)+1):
        y = 449 - 280*level/ceiling
        text(65, y+5, level, anchor="end")
        parts.append(f'<path d="M80 {y}H1068" stroke="#cddbd8"/>')
    for i, label in enumerate(["Jan 2027", *range(2027, 2034)]):
        text(96+i*136, 477, label, anchor="middle")
    for j in (1, 2, 3, 0):
        coords = [(96+i*136, 449 - 280*v/1e6/ceiling) for i, v in enumerate(points[j])]
        values = " ".join(f"{x},{y:.2f}" for x, y in coords)
        dash = 'stroke-dasharray="8 6"' if j == 0 else ''
        parts.append(f'<polyline fill="none" stroke="{paints[j]}" stroke-width="3.5" {dash} points="{values}"/>')
        for x, y in coords:
            parts.append(f'<circle cx="{x}" cy="{y:.2f}" r="4" fill="{paints[j]}"/>')
    text(40, 526, f"Finish first   /   ${PRICE/2:,.0f} remaining per unfinished unit   /   75% off-peak take-up   /   Conditional cases", 17)
    return "\n".join(parts+["</svg>", ""])


def publish(results):
    rows = [s for s, annual in results]
    index = {(s["takeup_pct"], s["accommodation"], s["gross"], s["programme"],
              s["remaining_price_fraction"], s["priority"]): (s, years) for s, years in results}
    if len(index) != len(results) or any(s["months_closed"] != 288 for s in rows):
        raise ValueError("missing or duplicated opening housing cases")

    def pick(name, fraction=.5, first=True, count=SCALE):
        if name in (BASE, READY, WAIT):
            fraction = 0
        order = ("Finish first" if first else "Repair first") if fraction else "No new bill"
        return index[75, interim.POOL, count, name, fraction, order]

    base, work, mixed, ready = paths = [pick(k) for k in (BASE, WORK, MIXED, READY)]
    control, build, half, open_all = [s for s, _ in paths]
    selected = [pick(k) for k in (BASE, OVERLAP, SPLIT, WORK, PHASED, LATE, MIXED, WAIT, READY)]
    flow = grid(
        ["Of the two million", "In opening stock already", "Additional now", "Still to release",
         "January 2027 gap", "December 2027 gap", "December 2028 gap"],
        [[s["programme"], *(value(s[k]/1e6, 2) for k in
          ("already_counted", "opening_additions", "opening_work", "opening_gap", "gap_2027", "gap_2028"))]
         for s, _ in selected])
    quotes = [pick(WORK, f, flag) for f in COSTS for flag in (True, False)]
    costs = grid(
        ["Remaining per home", "First call on funds", "Finished in 2027", "Repairs due in 2028",
         "Domestic, tn IQD", "Imports, $bn", "Temporary leases, tn IQD"],
        [[f'${PRICE*s["remaining_price_fraction"]:,.0f}', s["priority"], value(s["inherited_2027"], 0),
          value(s["repairs_due_2028"], 0), value(s["finish_local_iqd_bn"]/1000), value(s["finish_fx_bn"]),
          value(s["lease_real_iqd_bn"]/1000)] for s, _ in quotes])
    sizes = [pick(k, count=t) for t in (SCALE, round(SCALE*1.25), round(SCALE*1.5)) for k in (WORK, MIXED)]
    scale = grid(["Total, m", "Condition", "Opening gap, m", "2028 gap, m", "Finish cost, $bn",
                  "New starts to 2050, m", "Temporary leases, tn IQD"],
                 [[value(s["gross"]/1e6, 1), s["programme"], value(s["opening_gap"]/1e6),
                   value(s["gap_2028"]/1e6), value(s["finish_bn"]), value(s["new_starts"]/1e6),
                   value(s["lease_real_iqd_bn"]/1000)] for s, _ in sizes])
    calendar = grid(["Year", "Existing units handed over", "Still unfunded", "Local, tn IQD", "FX, $bn",
                     "Repairs delivered", "Fresh starts", "Permanent gap"],
                    [[a["year"], value(a["inherited_handed_over"], 0), value(a["inherited_unfunded"], 0),
                      value(a["finish_local_iqd_bn"]/1000), value(a["finish_fx_bn"]),
                      *(value(a[k], 0) for k in ("repaired", "new_starts", "permanent_gap"))]
                     for a in work[1][:7]])
    years = [a for _, span in selected + quotes + sizes for a in span]
    # Several tables select the same comparison. Keep one dated ledger per case.
    years = list({(a["case"], a["year"]): a for a in years}.values())
    misses = [s for s in rows if s["basic_misses"]]
    census, policy = DATA["census"], DATA["housing_policy"]
    krg, erbil = DATA["kurdistan"], DATA["erbil"]
    capital = DATA["bismayah"]
    gap = next(a for a in mixed[1] if a["year"] == 2047)
    brief = f"""**What about homes Iraq has already built or started?** [The national housing comparison](national/HOUSING_PIPELINE.md) starts with **{SCALE/1e6:.0f} million houses and apartments** and tests larger inventories. If half are additional homes ready to occupy, the opening shortage falls from {control['opening_gap']/1e6:.2f} to **{half['opening_gap']/1e6:.2f} million**. If all are additional and ready it falls to **{open_all['opening_gap']:,}**. The actual split is unknown. Homes already in the baseline count once. Unfinished units compete for crews and funding before new orders.

The everyday-life figures below retain the earlier baseline for comparison. They give no credit for additional opening projects."""
    guide = f"""# How many homes can Iraq bring into use?

[National plan](../NATIONAL_RECORD.md) · [All {len(rows)} comparisons](../docs/data/iraq-housing-pipeline.csv) · [Annual spending and handovers](../docs/data/iraq-housing-pipeline-annual.csv) · [Inputs and sources](iraq/life/data/housing_pipeline.json)

**Start with two million houses and apartments across Iraq, completed or under construction.** This is a proposed national starting inventory for testing. The cases extend to three million. The evidence below does not establish the precise count, its dates, or the share already included in the opening housing estimate.

**The first decision is which homes can help a family today.** The earlier [construction](HOUSING.md) and [interim accommodation](ACCOMMODATION.md) comparisons carried no unfinished projects into 2027. They used a gap of {control['opening_gap']/1e6:.2f} million adequate homes. That measure includes overcrowding and inadequate dwellings. It cannot tell us how many families need an emergency lease.

![Four housing paths from the same two million gross units](../docs/images/iraq-housing-pipeline.svg)

## What does the national evidence cover?

| Evidence | What it establishes | How to count it |
| --- | --- | --- |
| [Ministry of Planning, final 2024 census]({census['source']}) | {census['dwellings']:,} private dwellings and {census['households']:,} households | A stock count that includes existing buildings. Subtracting the two totals cannot establish vacant or adequate homes. |
| [National housing policy, pp. 32–33]({policy['source']}) | {DATA['approvals']['units']:,} units across approved cities, {policy['private_units']:,} planned in {policy['private_projects']} private projects, and several social housing programmes | Check approvals, work started and handovers separately. The descriptions can overlap. |
| [Ministry spokesman, September 2026]({ACTIVE['source']}) | {ACTIVE['units']:,} homes planned in {ACTIVE['projects']} cities under construction, including about {ACTIVE['public_subset']:,} for government distribution | One programme within the wider inventory. Neither the public share nor {ACTIVE['plots']:,} serviced plots add extra homes. |
| [Bismayah, National Investment Commission]({capital['source']}) and [Sadr City, Baghdad municipality]({DATA['sadr_city']['source']}) | {capital['remaining']:,} homes subject to contract resumption and infrastructure work for a phase of {DATA['sadr_city']['infrastructure_phase']:,} homes respectively | Check restart, utility connections, service acceptance and occupancy by phase. |
| [Kurdistan Region, November 2026]({krg['source']}) and [Erbil market report]({erbil['source']}) | Separate {krg['ministry']:,} and {krg['investment_board']:,} unit schemes. The market report records {erbil['apartments_delivered']:,} apartments and {erbil['villas_delivered']:,} villas delivered in Erbil in 2025. | Check earlier deliveries against the starting stock before giving any additional credit. |
| [Iraqi statistics authority, 2025]({DATA['private_permits']['source']}) | {DATA['private_permits']['permits']:,} private construction and renovation permits | A permit can cover several dwellings, work on an existing home or other buildings. Do not equate permits with new units. |

The national tests include private developments, self-builds and public projects within one gross assumption. None of these source counts is added on top. A reconciled inventory needs addresses or parcel and apartment identifiers, completion and occupancy dates, existing allocations, outstanding payments, local demand and service readiness. Completed homes can already be occupied, be in the wrong location or remain unaffordable. The additional-ready cases assume suitable access without displacement.

## How does the mix change the shortage?

All columns below are in millions of homes. Each case runs the country through 2050. The first three numeric columns sum to two million. The last three measure the shortage after accounting for household growth, retirements and handovers.

{flow}

“Half counted” leaves one million unfinished. “Half ready” puts one million additional homes into use immediately and finishes the balance as money and crews permit. “Five releases” opens equal volumes to finishing work over 2027–31. “Connections delayed” allows spending from 2027 and occupancy from the end of 2029. “Completed awaiting handover” tests fully paid units only released in December 2027.

## What should be funded first?

**Check the remaining bill for each building.** For two million unfinished units the following tests use 25%, 50%, 75% and 100% of the existing ${PRICE:,.0f} new-build assumption. These test prices are independent of physical progress. No contractor quotes establish these balances. The local and FX columns cover finishing alone across 2027–50. Rent covers the separate temporary service. All three columns use constant 2024 prices.

{costs}

**Rents depend on the order of work.** At ${PRICE/4:,.0f} remaining per home, finishing first reduces the real rent bill by {(quotes[1][0]["lease_real_iqd_bn"]-quotes[0][0]["lease_real_iqd_bn"])/1000:.2f} trillion IQD relative to repairing first. At ${PRICE/2:,.0f} remaining, repairing first saves {(quotes[2][0]["lease_real_iqd_bn"]-quotes[3][0]["lease_real_iqd_bn"])/1000:.2f} trillion IQD instead. Compare the actual cost and date of each usable home before deciding what to fund.

The lease comparison assumes all required placements can be found, earlier occupancy of funded repairs and the [producer mutual](ACCOMMODATION.md). It prices the remaining gap each month. The empty-register comparison in the download pays for zero undocumented stays. Neither establishes the actual demand for relocation.

### Where does the money go each year?

Assume the entire two million still need work, the remaining price is ${PRICE/2:,.0f}, and finishing has first call on the housing allocation. The outstanding construction bill totals **${build['finish_bn']:.2f}bn equivalent**, including **{build['finish_local_iqd_bn']/1000:.2f} trillion IQD** for domestic work and **${build['finish_fx_bn']:.2f}bn** in imported inputs. Only unpaid work enters investment. The local and foreign portions use each year's realised capital import share. The model does not know each contractor's actual financing mix.

{calendar}

This programme uses the existing national construction budget and installers. Separate historical developer deposits and escrow balances are unknown. Awarding work from this budget assumes Iraq coordinates the remaining private and public investment. The same crews and funds cannot also be used for repairs, new dwellings or other facilities. The inputs assume a 2027 oil disruption, matched equipment borrowing of ${build['loans_bn']:.2f}bn, population reaching {build['residents_2050_m']:.2f} million by 2050 and a proposed one-year $30,000 bid for new homes from 2030. Tables above and below use 75% take-up of flexible electricity and finishing first unless labelled otherwise.

## If the total is higher

{scale}

The half-ready two-million path costs **{half['lease_real_iqd_bn']/1000:.2f} trillion IQD** in temporary leases, compared with **{control['lease_real_iqd_bn']/1000:.2f} trillion IQD** if all two million are already counted. Both values are conditional on obtaining all requested places.

**Keep renewing the stock.** In the half-ready two-million case the year-end shortage first clears in {next(a['year'] for a in mixed[1] if a['permanent_gap'] < 1e-6)}, then returns in 2047. No fresh homes were delivered that year, {gap['repaired']:,.0f} repairs came through and {gap['retired']:,.0f} dwellings retired. With new households the shortage reached {gap['permanent_gap']:,.0f}. It clears through the end of the model from {half['clear_from']}. A year with enough homes nationally cannot prove ongoing access in each district.

The {len(rows)} runs include both 10% and 75% off-peak take-up. {len(misses)} of them miss at least one basic order, including {sum(s['takeup_pct']==75 for s in misses)} at the higher take-up. The CSV records food and clothing checks, borrowing, repayment, FX and housing separately.

## How to replace the national assumption with project records

Use `python3 -B scripts/housing_pipeline.py --register /private/projects.json`. This runs the full 75% national path with an empty temporary placement register and prints only aggregate results. Keep source identities and ownership records outside the repository. The JSON object takes `finish_first` (true or false) and `projects` (a list). Provide one row per distinct project phase.

| Field | Meaning |
| --- | --- |
| `project` | Unique stable phase identifier. Reconcile addresses and overlapping notices before import. |
| `units` | Gross houses and apartments in the phase. Exclude plots and proposals. |
| `in_stock` | Units already included in the opening adequate stock. |
| `available` | Additional, usable and accessible units ready at opening. Mutually exclusive with `in_stock`. |
| `first`, `handover` | Earliest year funds can be committed and earliest year completed units can enter service. |
| `balance_usd` | Remaining 2024 USD equivalent per outstanding unit through connection and handover. Zero requires all work already financed and complete. |

The [opening ledger](iraq/life/housing_pipeline.py) subtracts counted and available homes before calculating remaining work. It schedules fully paid releases directly. New payments go by earliest access date, lower remaining price and phase identifier within the chosen award priority. Partial payments fund unit equivalents. Pending bids do not house people. Work paid at a December close enters that year's final stock after that month's temporary service. The next January sees the smaller gap. New orders account for pending handovers so the same need is not ordered twice.

The [audit](iraq/audit.py) checks stock, delivery dates, financing and outstanding units. The case download covers all paths and the annual file covers the {len(years)//24} distinct table cases. Monetary `_bn` fields use billion 2024 USD equivalents unless marked IQD. Lease issue and reuse fields are nominal IQD. Run `python3 -B scripts/housing_pipeline.py --check` to reproduce the publication or omit `--check` to refresh it.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT/"NATIONAL_RECORD.md").read_text(), {"housing-pipeline": brief}),
        "national/HOUSING_PIPELINE.md": guide,
        "docs/data/iraq-housing-pipeline.csv": table(rows),
        "docs/data/iraq-housing-pipeline-annual.csv": table(years),
        "docs/images/iraq-housing-pipeline.svg": chart(paths),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--register", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.register:
        register = json.loads(args.register.read_bytes())
        from iraq.life.housing_pipeline import validate
        validate(register)
        count = sum(p["units"] for p in register["projects"])
        case = (75, interim.EMPTY, "Private register", count, 0, register["finish_first"], interim.credit())
        print(json.dumps(trial(case, register)[0], indent=2))
    else:
        results = compare(args.jobs)
        for path, contents in publish(results).items():
            file = ROOT/path
            if args.check:
                if not file.is_file() or file.read_text() != contents:
                    raise SystemExit("Stale opening housing study in " + path)
            else:
                file.write_text(contents)
        print(len(results), "national paths,", sum(s["months_closed"] for s, _ in results), "closed months")
