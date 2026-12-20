"""Which Iraqi suppliers can win on service with open imports? Replay the national accounts."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from math import fsum

import makers
from iraq.life import attainment, local_value, replay
from iraq.life.security import assess
from national_statements import grid, replace_tables
from render_readme import ROOT, table
from supply_response import RATE

OLD = "Previous tooling allowance"
DIRECT = "Direct offers"
ALL = "All suppliers"
DESK = "Easier ordering only"
PARTS = "Faster repairs only"
HALF = "Half the time gains"
DEAR = "Double service cost"
LOW = "Half service cost"
PRICE = "Invoice prices alone"
CHEAP = "Cheaper foreign offers"
MATCH = "Cheaper foreign, direct"
MACHINES = "Machine suppliers"
DAILY = "Household suppliers"
FIXED = "Same joint orders"
FIXED_TOOLS = "Same orders, precision tools"
FIXED_DRIVES = "Same orders, drives"
FIXED_DAILY = "Same orders, household lines"
REPEAT = "Repeat orders, direct"
REPEAT_ALL = "Repeat orders, all"
COVER = "After FX cover, direct"
COVER_ALL = "After FX cover, all"
COVER_FIXED = "After FX cover, same orders"
RAMP = "More investment, direct"
RAMP_ALL = "More investment, all"
RAMP_FIXED = "More investment, same orders"
SINGLE = {"Only "+k: k for k in local_value.TERMS}


def cases():
    yield OLD, None
    yield DIRECT, dict(lines=[])
    yield ALL, {}
    yield DESK, dict(repair=0)
    yield PARTS, dict(paperwork=0)
    yield HALF, dict(paperwork=.5, repair=.5)
    yield DEAR, dict(fee_factor=2)
    yield LOW, dict(fee_factor=.5)
    yield PRICE, dict(hour_usd=0, downtime=0)
    yield MATCH, dict(lines=[])
    yield CHEAP, {}
    for name, channel in [(MACHINES, "machines"), (DAILY, "household")]:
        yield name, dict(lines=[k.name for k in local_value.LINES if k.order == channel])
    yield REPEAT, dict(lines=[], repeat="always")
    yield REPEAT_ALL, dict(repeat="always")
    yield COVER, dict(lines=[], repeat="covered")
    yield COVER_ALL, dict(repeat="covered")
    yield RAMP, dict(lines=[])
    yield RAMP_ALL, {}
    for name, line in SINGLE.items():
        yield name, dict(lines=[line])


def trial(case, bids=None):
    name, changes = case
    t = makers.terms(makers.PILOT)
    p = t["policy"]
    p["attainment"] = attainment.terms() | dict(tender=True, adult_uptake=.55, completion=.95)
    if name in (CHEAP, MATCH):
        p["competition"]["rival_price"] = .90
    if name in (RAMP, RAMP_ALL, RAMP_FIXED):
        p["later_investment_pct"] = 56
    if bids is not None:
        p["prosperity"]["joint_bids_m"] = bids
    if changes is not None:
        p["local_value"] = local_value.terms() | changes
    r = replay(**t)
    score = assess(r)
    checks = list(makers.provision_checks(r))
    annual = []
    orders = r["programme_domestic_bids"]
    n = len(local_value.TERMS)
    for i, y in enumerate(r["national"][1:]):
        lines = orders[i*n:(i+1)*n]
        for line in lines:
            line["retained_share"] = 1-p["sourcing"]["raw_share"]-p["sourcing"]["advanced_share"]
            if changes is None:
                line.update(local_value.content(line["line"], line["saved_fx_bn"]))
            line.update(case=name, imported_bn=line["filled_bn"]-line["saved_fx_bn"])
        period = checks[12*i:12*(i+1)]
        expired = fsum(max(0, v["booked_bn"]-v["supported_bn"])*v["fee_usd"]/v["lot_usd"] for v in lines
                       if changes is not None)
        totals = {k: fsum(v.get(k, 0) for v in lines) for k in
                  ("requested_bn", "filled_bn", "capital_bn", "imported_bn", "local_inputs_bn",
                   "direct_value_bn", "saved_fx_bn", "supported_bn", "booked_bn", "buyer_benefit_bn")}
        annual.append(dict(
            case=name, year=y["year"], residents_m=y["residents_m"], **totals,
            desk_available_bn=y.get("desk_available_bn", 0), desk_paid_bn=y.get("desk_paid_bn", 0),
            desk_iqd_tn=y.get("desk_paid_bn", 0)*RATE/1000, unused_bn=expired,
            net_benefit_bn=totals["buyer_benefit_bn"]-expired,
            household_bn=y["household_bn"], purchases_usd=y["annual_household_use_per_resident_usd"],
            repeat_hold_bn=fsum(m.get("repeat_hold_m", 0) for m in r["programme_monthly"][12*i:12*i+12])/1000,
            joint_bn=y["partnership_bn"]-y["partnership_domestic_bn"],
            public_local_bn=y["local_public_bn"], capital_imports_bn=y["capital_imports_bn"],
            investment_bn=y["investment_bn"], imports_bn=y["imports_bn"], exports_bn=y["exports_bn"],
            net_export_fx_bn=y["net_export_fx_bn"], closing_fx_bn=y["closing_fx_bn"],
            hdi=y["hdi_programme"], paid_h_per_adult=y["paid_h_per_adult"],
            basic_gaps=sum(not m["minimum_without_pay"] for m in period),
            wider_gaps=sum(not m["provision_met"] for m in period)))
    total = {"total_"+k: fsum(a[k] for a in annual) for k in annual[-1]
             if k.endswith(("_bn", "_gaps", "_tn")) and k != "closing_fx_bn"}
    schedule = tuple(m["partnership_foreign_m"]/p["prosperity"]["foreign_share"] for m in r["programme_monthly"])
    return dict(annual[-1], **total, timing=score["timing_test_passed"],
                verified=score["universal_access_verified"], min_fx_bn=score["minimum_timing_margin_bn"]), annual, orders, schedule


def compare(jobs):
    with ProcessPoolExecutor(jobs) as pool:
        data = list(pool.map(trial, cases()))
        schedules = {a["case"]: schedule for a, _, _, schedule in data}
        changes = dict(cases())
        matched = [(FIXED, {}), (FIXED_TOOLS, changes["Only Precision machine tools"]),
                   (FIXED_DRIVES, changes["Only Electrical drives and cooling"]), (FIXED_DAILY, changes[DAILY]),
                   (RAMP_FIXED, {}), (COVER_FIXED, changes[COVER_ALL])]
        return data + list(pool.map(trial, matched, [schedules[DIRECT]]*4+[schedules[RAMP], schedules[COVER]]))


def calculator(rows):
    data = {}
    for r in rows:
        name = r["line"]
        spec = local_value.TERMS[name]
        if name not in data:
            # Price edits leave the amounts of purchased inputs unchanged.
            lot = spec["lot_usd"]
            data[name] = dict(spec=spec, area=r["area"], years={}, hour=local_value.terms()["hour_usd"],
                              parts=lot*(1-r["retained_share"]),
                              inputs=lot*r["retained_share"]*spec["input_share"])
        data[name]["years"][r["year"]] = [
            round(r[k], 6) for k in ("iraqi_usd", "paperwork_hours", "downtime_days", "filled_bn")]
    source = (ROOT/"scripts/local_value.html").read_text()
    return source.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c"))


def publish(data):
    summaries = {s["case"]: s for s, _, _, _ in data}
    routes = {s["case"]: rows for s, _, rows, _ in data}
    schedules = {s["case"]: schedule for s, _, _, schedule in data}
    base, automatic, plan = (summaries[k] for k in (DIRECT, ALL, FIXED))
    for k, parent in ((FIXED, DIRECT), (COVER_FIXED, COVER), (RAMP_FIXED, RAMP)):
        if any(abs(a-b) > 1e-6 for a, b in zip(schedules[k], schedules[parent], strict=True)):
            raise ValueError("The joint contracts changed in "+k)
    bids = [r for r in routes[FIXED] if r["year"] == 2050]
    tool = next(r for r in bids if r["line"] == "Precision machine tools")
    saving = tool["foreign_total_usd"]-tool["supported_total_usd"]
    benefit = plan["total_direct_value_bn"]-base["total_direct_value_bn"]
    gap = base["purchases_usd"]-plan["purchases_usd"]
    lead = f"""**Make it easy to add value in Iraq.** In a 2050 scenario a factory buying a precision tool could import it for ${tool['foreign_usd']:,.0f} or pay ${tool['iraqi_usd']:,.0f} for an Iraqi one. With one booking, local spares and faster repairs, the Iraqi offer costs **${saving:,.0f} less** after counting the fee and lost production. [Test your own costs](docs/iraq-local-value.html).

In a whole-country simulation using assumed bids across 15 supplier lines, shared service raises estimated direct Iraqi value added by ${benefit:,.0f}bn over 2027–2050 with the same international public contracts. Annual purchases per resident still finish ${gap:,.0f} lower. [See who benefits and where capacity goes](national/LOCAL_VALUE.md)."""

    headline = grid(
        ["Whole-country case", "Joint contracts $bn", "Direct value $bn", "Imports $bn", "Household use $bn",
         "2050 use per person $", "Wider gap months"],
        [[k, *(f'{summaries[k][f]:,.1f}' for f in ("total_joint_bn", "total_direct_value_bn",
          "total_imports_bn", "total_household_bn")), f'{summaries[k]["purchases_usd"]:,.0f}',
          int(summaries[k]["total_wider_gaps"])]
         for k in (OLD, DIRECT, ALL, FIXED, REPEAT, REPEAT_ALL, COVER, COVER_FIXED, RAMP, RAMP_ALL, RAMP_FIXED)])
    comparisons = grid(
        ["Service offer", "Eligible sales served $bn", "Fees booked $bn", "Expired $bn",
         "Net buyer benefit $bn", "FX timing"],
        [[k, *(f'{s[f]:,.2f}' for f in ("total_supported_bn", "total_desk_paid_bn", "total_unused_bn",
                                        "total_net_benefit_bn")), "Pass" if s["timing"] else "Fail"]
         for k, s in summaries.items() if k in (ALL, DESK, PARTS, HALF, DEAR, LOW, PRICE, MATCH,
                                                CHEAP, FIXED, FIXED_TOOLS, FIXED_DRIVES, FIXED_DAILY)])
    lines = grid(
        ["2050 line", "Import $", "Direct $", "With service $", "Delivered $bn", "Via service $bn",
         "Direct value $bn"],
        [[r["line"], *(f'{r[k]:,.0f}' for k in ("foreign_total_usd", "direct_total_usd", "supported_total_usd")),
          *(f'{r[k]:,.2f}' for k in ("filled_bn", "supported_bn", "direct_value_bn"))]
         for r in sorted(bids, key=lambda r: -r["direct_value_bn"])])
    guide = f"""# Make Iraq the easiest place to finish, maintain and improve a product

**Give the customer one accountable supplier.** A food processor should be able to order a packing line, book installation, check availability of replacement drives and obtain a repair commitment in one transaction. A small Iraqi builder should be able to rent test equipment, call off imported controls and quote for the job without having to build a laboratory or a distribution business first.

[Try the offline bid calculator](../docs/iraq-local-value.html) · [All {len(data)} national runs](../docs/data/iraq-local-value-cases.csv) · [Annual accounts](../docs/data/iraq-local-value-annual.csv) · [Three complete supplier books](../docs/data/iraq-local-value-bids.csv) · [Assumed service quotes](iraq/life/data/local_value.csv)

## What would make the deal work?

In the 2050 **same joint orders** case, a foreign precision tool costs ${tool['foreign_usd']:,.0f} delivered. Add paperwork and expected downtime and its economic cost reaches **${tool['foreign_total_usd']:,.0f}**. The Iraqi workshop quotes ${tool['iraqi_usd']:,.0f}. Arranging everything separately brings that to ${tool['direct_total_usd']:,.0f}.

A shared service reduces the Iraqi buyer's paperwork from 60 to {tool['paperwork_hours']:.1f} hours and expected lost use from 12 to {tool['downtime_days']:.1f} days. The full cost falls to **${tool['supported_total_usd']:,.0f}**, including a ${tool['fee_usd']:,.0f} service bill. At $10 per paperwork hour and $1,100 per lost production day, the workshop could quote up to **${tool['break_even_usd']:,.0f}** before the import becomes cheaper. It still has to cover its own costs. Use a lower downtime value if the buyer has a spare machine.

| Who needs it | What to offer in Iraq | Evidence before expanding |
| --- | --- | --- |
| Small workshop | Open drawings where licensed, metrology, shared robotics, bookable machine time and consolidated parts orders | Hourly hire price, setup time, yield, rejected pieces and full cost including finance |
| Farm or food business | A single collection window, cooling, grading, packing, lab report and replacement lot | Spoilage, water use, saleable kilos, collection time and repeat orders |
| Household or school | Installed appliances, garment alterations, Arabic and Kurdish support, spare parts and returns through a nearby counter | Working days, total price, resolution time, accessibility and refunds |
| Overseas manufacturer | Bring components through a [freight terminal](CROSSROADS.md), commission Iraqi integration, test, maintain and ship onward | Compare a through shipment with a signed processing order after added dwell, testing, insurance and destination clearance |
| Iraqi creator or software firm | Localise the product, provide updates and sell support through the same distribution network | Paid renewals, service hours, licensing costs, ownership and remittances |

**How to start.** Publish comparable delivered quotes, stock status and repair dates. Let buyers bundle a service or buy directly. Let competing providers book the same equipment and freight slots. Pay against acceptance, record warranty claims and offer a route to dispute missed commitments. Keep the import route open. A carrier earns its freight fee and a workshop earns its own invoice. Passing cargo through Iraq adds no claim on the cargo value. Obtain product-specific evidence before claiming any origin advantage.

**What could a desert freight hub earn?** Give the same customer three timed offers for a refrigerated load. The first covers transit alone. The second adds Iraqi inspection and repair of the cooling unit during the scheduled stop. The third includes a locally rebuilt drive with a returnable spare. Quote any additional delay, part imports, testing, warranty and onward transport. The second and third offers must justify the extra cost through avoided losses or service income. Share the repair bay with nearby farms, quote the forgone farm booking and check power, water and resident access before adding another bay.

The simulation tests ordering and expected lost use on domestic supplier invoices. The operating arrangements above are proposals. Overseas processing would need an additional buyer and contract. No extra export credit is claimed here.

## What changes for residents?

Each row covers the same national population from 2027 through 2050. Values are totals in constant 2024 dollars except for annual purchases per resident in 2050 and the count of months with wider shortfalls. The **direct value** column covers just the 15 named Iraqi suppliers. Imports and household purchases cover the entire economy.

{headline}

1. **Compare direct offers with all suppliers.** The old [health and education case](HDI.md) allows investment within a price premium and does not retest existing lines. Both new cases let buyers choose each year on total cost. Opening the service frees FX for other uses. The existing partnership rule expands public contracts involving foreign partners from ${base['total_joint_bn']:,.1f}bn to ${automatic['total_joint_bn']:,.1f}bn. This absorbs domestic capacity too. Those public projects may have social value, which this comparison cannot establish.
2. **Hold those public orders fixed.** Replay the direct case's actual monthly joint order book, still subject to funding and delivery. The same orders clear in both runs. Direct value rises by ${benefit:,.1f}bn, national imports fall by ${base['total_imports_bn']-plan['total_imports_bn']:,.1f}bn and investment rises by ${plan['total_investment_bn']-base['total_investment_bn']:,.1f}bn. Households purchase ${base['total_household_bn']-plan['total_household_bn']:,.1f}bn less over the whole period. Their annual gap in 2050 narrows from ${base['purchases_usd']-automatic['purchases_usd']:,.0f} to ${gap:,.0f} per person. Saving FX alone cannot fill a household order.
3. **Give repeat family orders first use of available production.** Set aside up to the previous month's actual additional domestic deliveries, current family demand and remaining capacity, whichever is smallest, before optional import replacement. Products must still match. Starting immediately reduces wider shortfalls by {int(automatic['total_wider_gaps']-summaries[REPEAT_ALL]['total_wider_gaps'])} months but weakens later production. The FX variant waits until opening reserves clear the existing six months of bills and bridge debt. Compare it against its own direct run.
4. **Expand productive investment as well.** A sensitivity raises the investment offer after the first six years from 52% to 56%. Compare the last two rows to the direct row at 56%. That direct run has no joint orders to carry forward. The stronger household outcome relative to 52% depends on the changed investment policy. These tests do not identify an optimum.

In the matched case, national supply covers the basic order in {288-int(plan['total_basic_gaps'])} months. The wider test includes housing, care, electricity, water and other services. Conditional HDI reaches {plan['hdi']:.4f}, compared with {base['hdi']:.4f} for direct offers. The assumed health and schooling response drives both scores. Individual access remains unverified. Household use measures purchases. Income and happiness require separate measures.

## Which service earns its cost?

{comparisons}

Easier ordering alone yields too little benefit to cover unused bookings. Faster restoration of use matters much more under these assumptions. **Start with a paid precision-tool trial.** Ask for a real service calendar, hourly rates, repeat purchases, rejected parts and a performance guarantee. Compare the same work against imported equipment and an unaided local bid. This choice follows inspection of the scenarios and needs independent validation.

The supported volume includes only won orders that would otherwise have lost on cost. The buyer benefit estimates avoided time and quote costs against the import, less the fee for each completed service and the cost of expired reservations. It is an economic comparison. It creates no cash, GDP, export or new IQD. The one-component tests pay the full quoted fee, the half-gain test halves both time improvements, and the cheaper rival test lowers the existing domestic and export comparison price by 10%. The FX timing test can fail even when a customer benefits.

Reservations in the matched case cost **${plan['total_desk_paid_bn']:,.2f}bn** or **{plan['total_desk_iqd_tn']:,.2f} trillion IQD** at {RATE:,} IQD per dollar. Of this, ${plan['total_unused_bn']:,.2f}bn expires unused and ${plan['desk_paid_bn']:,.2f}bn buys 2051 coverage beyond the test period. The latter earns no service result through 2050. Domestic technology contracts already paid in the national settlement fund these bookings after the separate health, education and engineering allocations. Reassignment displaces other technology work whose return is unknown. A provider must demonstrate it can deliver at the bid price.

## Where the work stays

{lines}

The three quote columns show full economic cost per reference order at the central time valuation. Deliveries use national constant-price invoice volumes. A cheaper quote cannot guarantee an award. Orders need operating plant, paid tools, power, water, service capacity and available Iraqi production. Some customers value speed differently, and direct winners receive priority over service slots.

The matched suppliers deliver **${plan['total_filled_bn']:,.1f}bn** over the full period. Deduct ${plan['total_imported_bn']:,.1f}bn in imported parts and materials, then ${plan['total_local_inputs_bn']:,.1f}bn in domestic purchases from other firms. The residual **${plan['total_direct_value_bn']:,.1f}bn** estimates direct gross value added including labour and capital costs. The existing sourcing bill assumes 12% raw imports and 5% specialist imports. Domestic input shares are line-specific assumptions on the balance. Indirect imported content, firm margins and who ultimately owns the returns require supplier accounts. Adding this residual to GDP would count the same production twice.

## Reproduce the decision

The [bid calculation](iraq/life/local_value.py) applies the existing delivered price ratio once. Add buyer paperwork and lost use separately. Operating digital links reduce paperwork. Operating road and rail links reduce the local wait. The scenario integrates a uniform range of time values from zero to twice the reference across the entire order book. This is an unverified demand assumption. The point at which one offer becomes cheaper determines the share that switches, with no fixed domestic premium. Direct winners are removed before counting additional orders.

Each year the [supplier ledger](iraq/life/competition.py) sizes new tooling against eligible orders. The existing machine forecast and installation rules still apply. Contracts buy next year's monthly service slots only against available funds and next year's installed supply. Unused slots expire. Buyers compare again before ordering. The unfilled portion stays on the original import invoice subject to FX availability. Delivery can improve future sourcing and export competitiveness. Neither the service fee nor a repeat sale authorises another issue of digital IQD.

Run `python3 -B scripts/local_value.py --check` to replay {len(data)} whole-country paths, {len(data)*288:,} monthly settlements and {len(data)*360:,} supplier decisions. Omit `--check` to regenerate this guide, the calculator, national record section and ledgers. The bid file contains direct, all-supplier and matched runs. The annual and case files cover every sensitivity, including each line by itself. The calculator changes the selected transaction only. Its price and time assumptions have no independent buyer or supplier verification.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT/"NATIONAL_RECORD.md").read_text(), {"local-value": lead}),
        "national/LOCAL_VALUE.md": guide,
        "docs/iraq-local-value.html": calculator(routes[FIXED]),
        "docs/data/iraq-local-value-cases.csv": table(list(summaries.values())),
        "docs/data/iraq-local-value-annual.csv": table([r for _, years, _, _ in data for r in years]),
        "docs/data/iraq-local-value-bids.csv": table([r for k in (DIRECT, ALL, FIXED) for r in routes[k]]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = compare(args.jobs)
    for path, content in publish(data).items():
        file = ROOT/path
        if args.check:
            if not file.is_file() or file.read_text() != content:
                raise SystemExit("Stale supplier comparison in " + path)
        else:
            file.write_text(content)
    print(len(data), "national comparisons,", len(data)*288, "monthly settlements")
