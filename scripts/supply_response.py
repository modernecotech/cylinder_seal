"""Replay Iraq's domestic supply response against the annual FX review."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum
from pathlib import Path

from fx_continuity import ADAPT_HOMES, ADAPT_SHOCK, report, scenario
from national_statements import grid, replace_tables, value
from render_readme import ROOT, table
from iraq.audit import equal
from iraq.life import replay
from iraq.life.gateway import SHIPMENTS_2026
from iraq.life.resilience import metered_offers
from iraq.life.security import assess, timing_margin

RATE = json.loads((ROOT / "national/inputs/anchors.json").read_bytes())["imf"]["iqd_per_usd"]
TECH = json.loads((ROOT / "national/inputs/technology.json").read_bytes())
SHARES = (0, 2, 5, 10, 25, 50, 75, 100)
SHOCK, NORMAL, LOWER, MATCH = "Disruption", "Standard oil", "Lower population", "Matched credit"


def run(spec, bids=None):
    path, pct, tools, credit = spec
    t = scenario(ADAPT_HOMES if path == NORMAL else ADAPT_SHOCK)
    if path == LOWER:
        t["population"] = "fall1"
    p = t["policy"]
    p.update(flexible_power=pct/100, forward_tools=tools, flexible_orders=bids)
    if credit is not None:
        p["industry"]["line_bn"] = credit
    r = replay(**t)
    months = r["programme_monthly"]
    label = f"{path} {pct}% " + ("forward" if tools else "standard")
    if bids is not None:
        label = "Meter book" + (" with forward tooling" if tools else "")
    s, fx = report(label, "", r["programme_closed_fx"], run=r)
    for key in ("start", "stop"):
        del s[key]
    score = assess(r)
    rows = [u for u in r["uses"] if u["payer"] == "household" and u["year"] > 2026]
    gap = fsum(u["real_shortage_bn"] for u in rows)
    equal("shortage across product and monthly accounts", gap, fsum(m["real_shortage_m"] for m in months)/1000)
    equal("annual tooling", fsum(u.get("forward_tools_bn", 0) for u in rows),
          fsum(y.get("forward_tools_bn", 0) for y in r["national"][1:]))
    if credit is not None:
        equal("matched total equipment draw", s["loans_bn"], credit)
    s.update(path=path, shift_pct=pct if bids is None else None, forward_tools=tools,
             goods_short_months=score["goods_short_months"], real_short_bn=gap,
             missed_lines=" / ".join(sorted({u["category"] for u in rows if u["real_shortage_bn"] > 1e-9})),
             minimum_timing_margin_m=min(map(timing_margin, months)),
             shift_gwh=fsum(m.get("shifted_gwh", 0) for m in months),
             grid_invoice_iqd_bn=fsum(m.get("shift_invoice_m", 0) for m in months)*RATE/1000,
             forward_tools_bn=fsum(u.get("forward_tools_bn", 0) for u in rows),
             housing_short_2049=r["national"][-2]["remaining_gap"],
             household_2050_bn=r["national"][-1]["household_bn"],
             cumulative_home_gap_years=fsum(y["remaining_gap"] for y in r["national"][1:]))
    detail, lines = [], []
    if path == SHOCK and (pct, tools) in ((0, False), (10, True), (75, True)):
        for m, b in zip(months, fx, strict=True):
            if (m["year"], m["month"]) != (b["year"], b["month"]):
                raise ValueError("mismatched national months")
            detail.append(dict(
                case=label, year=b["year"], month=b["month"], residents_m=b["residents_m"],
                shifted_gwh=m.get("shifted_gwh", 0), invoice_iqd_m=m.get("shift_invoice_m", 0)*RATE,
                curtailed_gwh=m["curtailed_gwh"], unserved_gwh=m["unserved_gwh"],
                essential_short_gwh=m["essential_short_gwh"], shifted_capacity_m=m.get("shifted_capacity_m", 0),
                basic_due_m=m["guarantee_due_m"], current_issue_m=m["current_issue_m"],
                retail_price=m["retail_price"], real_shortage_m=m["real_shortage_m"],
                timing_margin_m=timing_margin(m), opening_fx_m=b["opening_m"], exports_m=b["exports_m"],
                draw_m=b["draw_m"], principal_m=b["principal_m"], interest_m=b["interest_m"],
                imports_m=b["imports_m"], closing_fx_m=b["closing_m"],
                homes_short_december=b["homes_short_december"]))
        for u in rows:
            if max(u["real_shortage_bn"], u.get("forward_tools_bn", 0), u.get("released_capacity_bn", 0)) > 1e-9:
                lines.append(dict(case=label, year=u["year"], category=u["category"],
                                  basic_share=u["basic_share"], supply_share=u["supply_share"],
                                  real_shortage_bn=u["real_shortage_bn"],
                                  forward_tools_bn=u.get("forward_tools_bn", 0),
                                  released_capacity_bn=u.get("released_capacity_bn", 0),
                                  next_supply_share=u["next_supply_share"]))
    return s, detail, lines


def compare(jobs):
    base = run((SHOCK, 0, False, None))
    credit = base[0]["loans_bn"]
    specs = [(SHOCK, pct, tools, None) for pct in SHARES for tools in (False, True) if pct or tools]
    specs += [(path, pct, bool(pct), credit if path == MATCH else None)
              for path in (NORMAL, LOWER, MATCH) for pct in (0, 10, 50, 75, 100) if path != MATCH or pct]
    with ProcessPoolExecutor(jobs) as pool:
        return [base, *pool.map(run, specs)]


def chart(cases):
    """Use the same rows for the two outcomes. Each panel starts at zero."""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 660" role="img" '
             'aria-labelledby="title desc">',
             '<title id="title">Household orders and housing under an opening oil shock</title>',
             '<desc id="desc">Bars compare each share of available off-peak supply with and without '
             'forward tooling. Read the table below for exact values.</desc>',
             '<rect width="1100" height="660" fill="#f7f8f5"/>']

    def text(x, y, label, size=17, weight=400, colour="#16394b"):
        parts.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" '
                     f'font-weight="{weight}" fill="{colour}">{label}</text>')

    def bar(x, y, width, height, colour):
        parts.append(f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height}" rx="3" fill="{colour}"/>')

    colours = ("#995024", "#00695d")
    text(32, 44, "Can Iraq fill the common order and close the housing gap?", 28, 700)
    text(32, 79, "Opening oil disruption   /   Iraq, 2027–2050", 18)
    for i, name in enumerate(("Existing tooling", "Forward tooling")):
        bar(615+i*215, 64, 24, 14, colours[i])
        text(650+i*215, 78, name)
    text(32, 130, "Take-up", 18, 700)
    text(160, 130, "Months with missed basic orders", 18, 700)
    text(616, 130, "Homes still needed in 2050", 18, 700)
    for j, pct in enumerate(SHARES):
        y = 164 + 55*j
        bar(32, y-18, 1036, 1, "#d4dedc")
        text(32, y+14, f"{pct}%", 20, 700)
        for i in (0, 1):
            row = cases[SHOCK, pct, bool(i)]
            for x, key in ((160, "basic_misses"), (616, "housing_short_2050")):
                biggest = max(cases[SHOCK, p, t][key] for p in SHARES for t in (False, True))
                width = 320 * row[key] / (biggest or 1)
                bar(x, y-10+21*i, width, 13, colours[i])
                text(x+round(width)+8, y+2+21*i, value(row[key], 0), 16, 700, colours[i])
    text(32, 620, "Take-up is the assumed share of unused off-peak electricity that can serve flexible work.", 17)
    text(32, 644, "The bars measure national totals. They cannot establish access at a particular home.", 17)
    return "\n".join(parts + ["</svg>", ""])


def publish(results):
    rows = [s for s, _, _ in results]
    cases = {(s["path"], s["shift_pct"], s["forward_tools"]): s for s in rows}
    months = [m for _, detail, _ in results for m in detail]
    lines = [u for _, _, changes in results for u in changes]
    base, small, high, full = [cases[SHOCK, p, bool(p)] for p in (0, 10, 75, 100)]
    matched = cases[MATCH, 10, True]
    released = {u["category"]: u["released_capacity_bn"] for u in lines if u["case"] == small["case"]}
    missed = [m for m in months if m["case"] == base["case"] and m["real_shortage_m"] > 1e-6]
    opening = [m for m in missed if m["year"] == 2027]
    later = [m for m in missed if m["year"] > 2027]
    if (len(missed) != base["basic_misses"] or base["unfilled_bn"] > 1e-9 or
            any(r["status"] != "pass" for r in (small, matched, high))):
        raise ValueError("revisit the diagnosis and response comparisons")
    if not all(s["debt_cleared"] and not s["goods_short_months"] for s in rows):
        raise ValueError("review debt and physical delivery results")
    comparison = grid(
        ["Off-peak take-up", "Misses, existing tools", "Misses, forward tools",
         "Homes short, existing", "Homes short, forward", "Forward tools, $bn"],
        [[f"{p}%", a["basic_misses"], b["basic_misses"], value(a["housing_short_2050"], 0),
          value(b["housing_short_2050"], 0), value(b["forward_tools_bn"])]
         for p in SHARES for a, b in [(cases[SHOCK, p, False], cases[SHOCK, p, True])]])
    finance = grid(
        ["Oil disruption", "Grid bill, bn IQD", "Borrowed and repaid, $bn", "Interest, $bn",
         "Closing FX, $bn", "Imports in 2050, $bn", "Homes short in 2050"],
        [[name, value(s["grid_invoice_iqd_bn"], 1), value(s["loans_bn"]), value(s["interest_bn"]),
          value(s["closing_fx_bn"]), value(s["imports_2050_bn"]), value(s["housing_short_2050"], 0)]
         for name, s in (("Unchanged", base), ("10%", small), ("10%, matched draw", matched),
                         ("75%", high), ("75%, matched draw", cases[MATCH, 75, True]), ("100%", full))])
    demand = grid(
        ["Path", "Take-up", "Residents, m", "Total purchases, $bn", "Per person, $", "Misses",
         "Homes short", "Years short"],
        [[path, f"{p}%", value(s["residents_2050_m"]), value(s["household_2050_bn"]),
          value(s["purchases_2050_usd"], 0), s["basic_misses"], value(s["housing_short_2050"], 0),
          s["housing_gap_years"]]
         for path in (NORMAL, SHOCK, LOWER) for p in (0, 10, 75) for s in [cases[path, p, bool(p)]]])
    brief = f"""**Which orders were missed?** The shortfall was in culture, outings, sport and dining. [The domestic supply test](national/SUPPLY_RESPONSE.md) shifts electricity use and redirects paid tooling. It clears all {small['months_closed']} monthly orders in a national replay with the same total borrowing and 10% take-up of unused off-peak power. That assumes flexible work is available. The run still ends {matched['housing_short_2050']/1e6:.2f} million homes short."""
    guide = f"""# Can Iraq protect the first household order during an oil shock?

[Annual FX review](FX_CONTINUITY.md) · [Housing choices](HOUSING.md) · [All {len(rows)} national cases](../docs/data/iraq-response-cases.csv) · [Monthly accounts](../docs/data/iraq-response-months.csv) · [Product changes](../docs/data/iraq-response-tools.csv)

**Test rescheduling before borrowing more.** In this simulation, households receive the full common order every month when producers move work into 10% of the unused off-peak electricity window and redirect some paid tooling. The result survives a replay with the original total borrowing. Eligibility for the common order stays independent of employment. The equipment, consent and metered use needed for this response have yet to be established.

**Housing remains a separate emergency.** The matched borrowing case ends {value(matched['housing_short_2050'], 0)} homes short. Essential electricity falls short in {matched['power_short_months']} months and estimated care in {matched['care_short_months']}. The simulation cannot establish neighbourhood access, medicine availability or satisfaction with services.

## What failed first?

The starting point is the annual FX review with housing priority and shared facilities. Oil shipments in 2027 fall to {100*SHIPMENTS_2026:.1f}% of the regular path. The run admits no new catalogue receipts, grid projects or technology trials without supporting records. It follows Iraq's full population from January 2027 through December 2050.

The smallest opening FX margin after protected bills is **${base['minimum_timing_margin_m']/1000:.2f}bn**. The model pays every requested import bill. The missing domestic deliveries fall in **{base['missed_lines'].lower()}**. The separate food and clothing checks pass.

- January and February 2027 account for **${fsum(m['real_shortage_m'] for m in opening):.2f}m** in missing deliveries. Equipment ordered at year-end arrives too late to help.
- Another **{len(later)} months** fail from {later[0]['year']}-{later[0]['month']:02d} as the planned mix changes. Missing deliveries total **${base['real_short_bn']:.2f}bn** at constant prices over the whole period. Each month's shortfall counts even if a later payment clears the claim.

## Two decisions inside the existing budgets

1. **Open a voluntary off-peak window.** Ask workshops and services which tasks can move, such as timed cooling, laundry or computing. Leave essential peak demand, battery charging and existing machine loads in place. Use only the remaining curtailed electricity, uncommitted supply and ordinary unmet load in that month. Water and staffing still limit usable output. The 10% case moves {small['shift_gwh']/288:.1f} GWh a month on average. The model assumes {TECH['offpeak_gwh_y']:,} GWh a year before prior uses. It adds no generators.
2. **Order tools for the changing mix.** At year-end calculate the highest monthly basic order divided by the ready domestic supply at that month's price. Apply that pressure to each category's larger share in the current and final published orders. These endpoints cover the intervening linear schedule. Move capability from categories above that requirement to gaps in proportion to need. Use only general tooling money left after awarded projects, supplier contracts and existing order responses. The 10% case redirects **${small['forward_tools_bn']:.2f}bn** in 2030 to leisure and dining services and to personal care, childcare and household help. It changes the mix from 2031 and reduces future general plant and supplier growth. The conversion assumes one dollar of tooling can redirect one dollar of annual capacity. Test that assumption with actual bids.

**What could be displaced?** The 10% run releases capacity valued at ${released['Food and eating at home']:.2f}bn from food at home and ${released['Housing services and regular repairs']:.2f}bn from housing services and repairs, among other lines. These are changes to the future production mix. The basic orders stay intact. A kitchen, a repair shop and a childcare centre require different equipment and skills. Verify each proposed conversion and its effect on local food access and maintenance queues before moving the money.

![Missed orders and homes short at eight levels of flexible electricity use](../docs/images/iraq-supply-response.svg)

{comparison}

The percentages are tests of participation, with no prescribed target. At 10%, rescheduling alone leaves {cases[SHOCK, 10, False]['basic_misses']} misses. Forward tooling alone leaves {cases[SHOCK, 0, True]['basic_misses']}. At 50%, rescheduling alone already clears the orders and leaves fewer homes short than adding forward tooling. Keep the option to leave the general investment budget intact.

## What it costs

{finance}

All response rows here include forward tooling. The grid bills and equipment loan flows cover all 24 years. Producers pay grid operators from existing IQD at the [assumed grid price](inputs/technology.json) of ${TECH['grid_usd_kwh']}/kWh and [accounting rate](inputs/anchors.json) of {RATE:,} IQD per dollar. No new IQD is issued for shifting work. Issuance still requires eligible deliveries. The bill excludes any new metering, shift premium or connection work. Those need local quotes. The budget keeps the original tooling import split pending supplier bills.

The ordinary credit rule allows borrowing to change with investment. For the matched comparison alone, the equipment line equals the amount drawn in the disrupted reference run. Each path recalculates repayments, interest and actual deliveries. Every listed path repays the principal. Balances remaining in 2050 give no assurance of later FX receipts.

## Keep the household consequences visible

{demand}

Purchases, population and homes refer to 2050. Missed months and years with a housing shortage cover the entire run. The 0% rows retain existing tooling. The other rows include forward tooling. The lower path changes only the population assumption under disrupted oil to the existing annual 1% birth decline case.

At 75% take-up under disruption, housing is short in **{high['housing_gap_years']} years**, including {value(high['housing_short_2049'], 0)} homes in 2049, before the gap closes in 2050. At 100% the closing gap returns, even though the sum of year-end shortages falls from {high['cumulative_home_gap_years']/1e6:.2f} to {full['cumulative_home_gap_years']/1e6:.2f} million home-years. The timing of construction matters. A single closing balance cannot tell families how long they waited.

## Check the offer before commissioning

Obtain the operator's agreement, optional working arrangements, feeder readings and proof that a task otherwise unmet at peak was completed off peak. Confirm quality, delivery time, staffing, water, safety and the effect on neighbours. A national energy balance cannot show whether a particular workshop is connected or whether the same service can move in time.

Run `python3 -B scripts/supply_response.py --meter-book /private/path.json` with a private JSON list. Use one record per meter-month with `meter`, `year`, `month`, unique `offer_ref` and `reading_ref`, `consent` and `verified` set to true, and nonnegative `approved_kwh`, `baseline_kwh`, `measured_kwh` and `displaced_kwh`. Check references externally. Eligible work is the smallest of approved volume, displaced demand and the positive increase over baseline. The national dispatch checks still apply. Missing months receive zero. The command prints aggregate results with and without forward tooling and writes no files. No meter records are supplied with this study.

Rebuild with `python3 -B scripts/supply_response.py` or verify with `--check`. The [scheduling rules](iraq/life/resilience.py) feed [monthly settlement](iraq/life/settlement.py). The [audit](iraq/audit.py) checks energy, plant capability, tool budgets and payments. The monthly ledger shows the disrupted reference and the 10% and 75% responses under ordinary credit. The product ledger lists shortages and categories gaining or releasing capacity in those runs. Money columns ending in `_m` or `_bn` use millions or billions of 2024 USD equivalent unless marked IQD. Residents are millions of people. The real shortfall removes retail price changes. Capacity is potential supply and purchases record actual use.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT / "NATIONAL_RECORD.md").read_text(), {"supply-response": brief}),
        "national/SUPPLY_RESPONSE.md": guide,
        "docs/data/iraq-response-cases.csv": table(rows),
        "docs/data/iraq-response-months.csv": table(months),
        "docs/data/iraq-response-tools.csv": table(lines),
        "docs/images/iraq-supply-response.svg": chart(cases),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--meter-book", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.meter_book:
        offers = metered_offers(json.loads(args.meter_book.read_bytes()))
        for forward in (False, True):
            summary, _, _ = run((SHOCK, 0, forward, None), offers)
            print(json.dumps(summary, allow_nan=False))
    else:
        results = compare(args.jobs)
        for path, contents in publish(results).items():
            file = ROOT / path
            if args.check:
                if not file.is_file() or file.read_text() != contents:
                    raise SystemExit("Stale national supply comparison in " + path)
            else:
                file.write_text(contents)
        print(len(results), "national paths,", sum(s["months_closed"] for s, _, _ in results), "closed months")
