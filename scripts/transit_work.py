"""Compare moving a load through Iraq with doing paid work on that same load."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import ceil, floor, fsum

import local_value as supplier
import makers
from iraq.life import attainment, local_value, replay, transit_work
from iraq.life.freedom import capabilities
from iraq.life.security import assess
from national_statements import grid, replace_tables
from render_readme import BLUE, GRID, MUTED, ROOT, TEAL, Figure, table

BASE = "Transit alone"
WALK = "Queue on arrival"
BOOK = "Reserve a bay"
SHARED = "Shared terminal"
SHARED_WALK = "Shared terminal, queue"
RAIL = "Rail contracts alone"
RAIL_WALK = "Rail contracts, queue"
ROAD = "Road contracts alone"
LOW = "10% lower processing fees"
HIGH = "10% higher processing fees"
CHEAP = "15% cheaper external work"
COST = "Double parts cost"
PLANT = "Double equipment cost"
FIT = "Half as many suitable loads"
NONE = "No suitable loads"
ONCE = "No repeat processing"
SEPARATE = "No overlap with transfer"
SLOW = "Slow corridor, transit"
SLOW_BAY = "Slow corridor, shared terminal"
RISK = "Collection loss, transit"
RISK_BAY = "Collection loss, shared terminal"
EMPTY = "No freight, transit"
EMPTY_BAY = "No freight, shared terminal"
MATCH = {SLOW_BAY: SLOW, RISK_BAY: RISK, EMPTY_BAY: EMPTY}
FORECAST = "Build for projected loads"
FORECAST_SHARED = "Projected loads, shared terminal"
RETURNS = "Returning loads only"
EARLY_RETURNS = "Early, returning loads only"
RAIL_RETURNS = "Rail, returning loads only"
RAIL_STRESS = {"Rail · "+k.lower(): k for k in (FIT, ONCE, SLOW_BAY, RISK_BAY, PLANT, CHEAP)}
SINGLE = {"Only "+q["book"]: q["book"] for q in transit_work.terms()["lines"]}
WITHOUT = {"Without "+k: k for k in SINGLE.values()}
DATES = {f"Tender from {i}": i for i in range(2031, 2049)}
CASES = [BASE, WALK, BOOK, SHARED_WALK, SHARED, RAIL_WALK, RAIL, ROAD, FORECAST, FORECAST_SHARED, RETURNS, EARLY_RETURNS, RAIL_RETURNS,
         *RAIL_STRESS, *SINGLE, *WITHOUT, LOW, HIGH, CHEAP,
         COST, PLANT, FIT, NONE, ONCE, SEPARATE, SLOW, SLOW_BAY, RISK, RISK_BAY, EMPTY, EMPTY_BAY, *DATES]


def terms(name, schedule):
    rail_test = name in RAIL_STRESS
    name = RAIL_STRESS.get(name, name)
    t = makers.terms(makers.PILOT)
    p = t["policy"]
    p["local_value"] = local_value.terms()
    p["attainment"] = attainment.terms() | dict(tender=True, adult_uptake=.55, completion=.95)
    p["prosperity"]["joint_bids_m"] = schedule
    freight = p["freight"]
    if name in (SLOW, SLOW_BAY):
        freight.update(on_time=.65, border_hours=48)
    if name in (RISK, RISK_BAY):
        p.update(collection=.97, default_year=2044)
    if name in (EMPTY, EMPTY_BAY):
        for q in freight["lanes"]:
            q["loads"] = 0
    if name in (BASE, SLOW, RISK, EMPTY):
        return t
    s = p["transit_work"] = transit_work.terms()
    s["book_ahead"] = name not in (WALK, SHARED_WALK, RAIL_WALK)
    s["first_load"] = name not in (RETURNS, EARLY_RETURNS, RAIL_RETURNS)
    s["paid_traffic"] = s["first_load"] and name not in (FORECAST, FORECAST_SHARED)
    s["shared_terminal"] = not rail_test and name in (RETURNS, FORECAST_SHARED, SHARED, SHARED_WALK, LOW, HIGH, CHEAP, COST, PLANT,
                                    FIT, NONE, ONCE, SEPARATE, *MATCH, *WITHOUT)
    s["first_bid"] = DATES.get(name, 2027)
    if name in WITHOUT:
        s["lines"] = [q for q in s["lines"] if q["book"] != WITHOUT[name]]
    if name in SINGLE:
        s["lines"] = [q for q in s["lines"] if q["book"] == SINGLE[name]]
    if rail_test or name in (RAIL, RAIL_WALK, RAIL_RETURNS, ROAD):
        modes = {q["book"]: q["mode"] for q in freight["lanes"]}
        s["lines"] = [q for q in s["lines"] if modes[q["book"]] == ("road" if name == ROAD else "rail")]
    for q in s["lines"]:
        q["fee_usd"] *= {LOW: .9, HIGH: 1.1}.get(name, 1)
        if name == CHEAP:
            q["alternative_usd"] *= .85
        if name == COST:
            q["parts_usd"] *= 2
        if name == PLANT:
            q["capital_usd"] *= 2
        if name in (FIT, NONE):
            q["fit"] *= .5 if name == FIT else 0
        if name == ONCE:
            q["renew"] = 0
        if name == SEPARATE:
            q["transfer_h"] = 0
    return t


def trial(name, schedule):
    t = terms(name, schedule)
    r = replay(**t)
    capabilities(r["programme_gateway_lines"], r["programme_gateway_works"])
    checks = list(makers.provision_checks(r))
    score = assess(r)
    orders = r.get("programme_transit_work", [])
    lines = {(q["year"], q["product"]): q for q in r["programme_gateway_lines"]}
    routes = {(q["year"], q["book"]): q for q in r["programme_freight"]}
    for q in orders:
        f = routes[q["year"], q["book"]]
        supply = lines[q["year"], q["offer"]]
        q.update(case=name, mode=f["mode"], journey=f["via"], processed_h=f["expected_hours"]+q["added_h"],
                 freight_paid=f["paid_loads"], skills_gap_bn=supply["skills_gap_bn"],
                 network_gap_bn=supply["network_gap_bn"], other_gap_bn=supply["other_gap_bn"])
    annual = []
    for i, y in enumerate(r["national"][1:]):
        lots = [q for q in orders if q["year"] == y["year"]]
        period = checks[12*i:12*i+12]
        months = r["programme_monthly"][12*i:12*i+12]
        totals = {k: fsum(q[k] for q in lots) for k in
                  ("suitable", "requested", "delivered", "paid", "repeat_paid", "added_load_hours",
                   "buyer_saving_bn", "domestic_parts_bn", "direct_value_bn", *transit_work.FIELDS)}
        annual.append(dict(
            case=name, year=y["year"], **totals,
            freight_loads=fsum(q["paid_loads"] for (year, _), q in routes.items() if year == y["year"]),
            rail_loads=fsum(q["paid_loads"] for (year, _), q in routes.items()
                            if year == y["year"] and q["mode"] == "rail"),
            joint_bn=y["partnership_bn"]-y["partnership_domestic_bn"],
            domestic_investment_bn=y["home_bn"], all_net_export_fx_bn=y["net_export_fx_bn"],
            all_imports_bn=y["imports_bn"], household_bn=y["household_bn"],
            distribution_bn=y["resident_distribution_bn"],
            dividend_bn=fsum(m["dividend_paid_m"] for m in months)/1000,
            basic_gaps=sum(not m["minimum_without_pay"] for m in period),
            wider_gaps=sum(not m["provision_met"] for m in period),
            closing_fx_bn=y["closing_fx_bn"], hdi=y["hdi_programme"],
            purchases_usd=y["annual_household_use_per_resident_usd"]))
    return annual, orders, score["timing_test_passed"]


def compare(jobs):
    # The reference contract book comes from a complete direct-bid national settlement.
    schedule = supplier.trial((supplier.DIRECT, dict(lines=[])))[3]
    with ProcessPoolExecutor(jobs) as pool:
        data = dict(zip(CASES, pool.map(trial, CASES, [schedule]*len(CASES)), strict=True))
    out = {}
    for name, (annual, orders, timing) in data.items():
        base = MATCH.get(RAIL_STRESS.get(name, name), BASE)
        for r, old in zip(annual, data[base][0], strict=True):
            r.update(reference=base)
            for k in ("all_net_export_fx_bn", "all_imports_bn", "household_bn", "distribution_bn",
                      "domestic_investment_bn", "dividend_bn", "joint_bn"):
                r["delta_"+k] = r[k]-old[k]
        totals = {k: fsum(r[k] for r in annual) for k in annual[0] if k not in
                  ("case", "reference", "year", "closing_fx_bn", "hdi", "purchases_usd")}
        def first(k):
            return next((q["year"] for q in annual if q[k] > 1e-10), None)

        out[name] = (dict(case=name, reference=base, **totals, timing=timing, first_rail=first("rail_loads"),
                          first_capital=first("investment_bn"), first_paid=first("paid"),
                          closing_fx_bn=annual[-1]["closing_fx_bn"], purchases_usd=annual[-1]["purchases_usd"],
                          hdi=annual[-1]["hdi"]), annual, orders)
    return out


def chart(annual):
    series = [("delta_all_net_export_fx_bn", TEAL, "Net export earnings"),
              ("delta_household_bn", BLUE, "Household purchases")]
    f = Figure(485, "IRAQ    /    TRANSIT AND PROCESSING    /    2035–2050",
               "When do households gain?",
               "Cumulative change from transit alone in millions of 2024 US dollars. "
               "The pre-booked terminal follows paid rail traffic. Early gains can reverse.")
    f.key(85, 116, series[0][2], TEAL, "line")
    f.key(365, 116, series[1][2], BLUE, "line")
    f.text(912, 116, "Cumulative change, $m", 16, MUTED, 400, "end")
    axis = [r for r in annual if r["year"] >= 2035]
    values = [[1000*fsum(y[key] for y in annual if y["year"] <= r["year"]) for r in axis]
              for key, _, _ in series]
    top = max(50, 50*ceil(max(map(max, values))/50))
    bottom = min(-50, 50*floor(min(map(min, values))/50))
    x = lambda yr: 90+(yr-2035)*730/15
    y = lambda n: 398-246*(n-bottom)/(top-bottom)
    for v in range(bottom, top+1, 50):
        f.line([(90, y(v)), (820, y(v))], GRID if v else MUTED, 1 if v else 1.8)
        f.text(74, y(v)+5, v, 16, MUTED, 400, "end")
    for yr in (2035, 2038, 2041, 2044, 2047, 2050):
        f.text(x(yr), 426, yr, 16, MUTED, 400, "middle")
    for (_, color, _), amounts in zip(series, values, strict=True):
        points = [(x(r["year"]), y(amount)) for r, amount in zip(axis, amounts, strict=True)]
        f.line(points, color, 3.5)
        for a, b in points:
            f.rect(a-3, b-3, 6, 6, color, 3)
        f.text(838, points[-1][1]+6, f"{amounts[-1]:+.1f}", 19, color, 700)
    f.text(32, 464, "All other industries are included. These two changes overlap and should be read separately.",
           16, MUTED)
    return f.svg()


def publish(data):
    def row(k):
        return data[k][0]

    chosen, years, orders = data[SHARED]
    reference = row(BASE)
    rail_year = chosen["first_rail"]
    if any(abs(r["delta_joint_bn"]) > 1e-7 for _, annual, _ in data.values() for r in annual):
        raise ValueError("Matched national cases changed joint public orders")
    for k in (NONE, EMPTY_BAY):
        if any(abs(row(k)[metric]) > 1e-7 for metric in
               ("sold_bn", "investment_bn", "delta_household_bn", "delta_all_net_export_fx_bn")):
            raise ValueError("Processing recorded without eligible loads")
    total = lambda k: 1000*chosen[k]
    resident = chosen["purchases_usd"]-reference["purchases_usd"]
    first = chosen["first_capital"]
    paid = chosen["first_paid"]
    break_year = next(y["year"] for y in years if all(
        fsum(r["delta_household_bn"] for r in years if r["year"] <= z["year"]) > 0
        for z in years if z["year"] >= y["year"]))
    brief = f"""**What could Iraq earn during a stop?** A shipper bringing pump parts through Umm Qasr could book Iraqi assembly and testing alongside the onward transfer. The plant can serve a first-time customer. Equipment orders follow traffic that has already paid.

In the shared-terminal scenario, six services add **${total('delta_all_net_export_fx_bn'):,.0f}m in national net export earnings** and **${total('delta_household_bn'):,.0f}m in household purchases** over 2027–2050 against transit alone. That amounts to just **${resident:.2f} more per person in 2050**. Building against projected traffic at the same terminal reduces both totals. [See the six offers, costs and timing tests](national/TRANSIT_WORK.md). All bids are hypothetical."""

    def compare_table(names):
        return grid(["Processing plan", "Equipment", "Receipts", "Buyer saving", "Direct net FX",
                     "Δ national net FX", "Δ household use"],
                    [[k, *(f'{row(k)[key]*1000:,.1f}' for key in
                            ("investment_bn", "sold_bn", "buyer_saving_bn", "net_bn")),
                      *(f'{row(k)[key]*1000:+,.1f}' for key in ("delta_all_net_export_fx_bn", "delta_household_bn"))]
                     for k in names])

    rollout = compare_table([BASE, FORECAST, BOOK, FORECAST_SHARED, RETURNS, SHARED_WALK, SHARED, RAIL, ROAD])
    stress = compare_table([SHARED, FIT, LOW, HIGH, CHEAP, COST, PLANT, SEPARATE, ONCE, SLOW_BAY, RISK_BAY, EMPTY_BAY])
    pricing, line_results = [], []
    for q in transit_work.terms()["lines"]:
        lots = [r for r in orders if r["book"] == q["book"]]
        current = lots[-1]
        queue = next(r for r in data[SHARED_WALK][2] if r["book"] == q["book"])
        pricing.append([q["offer"], f'{q["fit"]:.0%}', f'{queue["cost_usd"]:,.0f}', f'{current["fee_usd"]:,.0f}',
                        f'{current["added_h"]:.0f}', f'{current["cost_usd"]:,.0f}',
                        f'{current["alternative_usd"]:,.0f}', f'{current["saving_usd"]:,.0f}'])
        line_results.append([q["book"], f'{fsum(r["paid"] for r in lots):,.0f}',
                             *(f'{1000*fsum(r[k] for r in lots):,.1f}' for k in
                               ("investment_bn", "sold_bn", "direct_value_bn", "retained_margin_bn"))])
    pricing = grid(["Job per load", "Suitable", "Queue $", "Booked fee $", "Extra hours", "Booked cost $",
                    "Elsewhere $", "Saving $"], pricing)
    line_results = grid(["Freight book", "Paid jobs", "Equipment", "Receipts", "Direct Iraqi value",
                         "Retained margin"], line_results)
    excluded = grid(["Service omitted", "Δ national net FX", "Δ household use", "Equipment avoided"],
                    [[line, f'{row(k)["delta_all_net_export_fx_bn"]*1000:+,.1f}',
                      f'{row(k)["delta_household_bn"]*1000:+,.1f}',
                      f'{total("investment_bn")-1000*row(k)["investment_bn"]:,.1f}']
                     for k, line in WITHOUT.items()])
    pump = [r for r in orders if r["book"] == "South Asian parts"]
    pump_share = fsum(r["sold_bn"] for r in pump)/chosen["sold_bn"]
    pump_terms = pump[0]
    pump_input = next(q for q in transit_work.terms()["lines"] if q["book"] == pump_terms["book"])
    pump_delay = pump_terms["cost_usd"]-pump_terms["fee_usd"]
    timeline = grid(["Year", "Jobs paid", "Repeat", "Equipment", "Receipts", "Inputs FX", "Selling FX",
                     "Δ national net FX", "Δ household use"],
                    [[r["year"], f'{r["paid"]:,.0f}', f'{r["repeat_paid"]:,.0f}',
                      *(f'{1000*r[k]:,.2f}' for k in ("investment_bn", "sold_bn", "inputs_bn", "fees_bn")),
                      *(f'{1000*r[k]:+,.2f}' for k in ("delta_all_net_export_fx_bn", "delta_household_bn"))]
                     for r in years if r["year"] >= first])
    guide = f"""# What can Iraq add to a shipment?

**Make a working product available at the next stop.** A customer sends pump components from India through Umm Qasr towards Türkiye and Europe. The freight operator offers a through booking. An Iraqi workshop offers to assemble the pump, run acceptance tests and include the results with the shipping documents. The customer can take either offer independently.

[National comparison](../NATIONAL_RECORD.md) · [Freight corridors](CROSSROADS.md) · [Domestic supplier costs](LOCAL_VALUE.md) · [Service bids](iraq/life/data/transit_work.csv) · [Cases](../docs/data/iraq-transit-work-cases.csv) · [Annual accounts](../docs/data/iraq-transit-work-annual.csv) · [Load and workshop accounts](../docs/data/iraq-transit-work-orders.csv)

**What the experiment found.** Accepting new customers and sizing workshop equipment from paid traffic beats buying for projected traffic in the shared-terminal case. Together the six services add ${total('delta_all_net_export_fx_bn'):,.1f}m to Iraq's net export earnings and ${total('delta_household_bn'):,.1f}m to household purchases over 2027–2050. Annual purchases rise by only **${resident:.2f} per resident in 2050**. These bids, volumes, service windows and renewals are assumptions. No customer contract or operating site has been verified.

![Cumulative national earnings and household purchases compared with transit alone](../docs/diagrams/iraq-transit-work.svg)

## Give the shipper a choice

The customer compares the cost of the same operation in Iraq and elsewhere. Ordinary transport costs appear on both sides. The Iraqi bid includes the job fee and the value of added delay. A booked job pays for coordination and can run during an existing transfer. A walk-in job starts afterwards and may queue. All prices are constant 2024 dollars per load. The suitable share represents how many shipments might need this particular operation.

{pricing}

For the pump job, the customer pays ${pump_input['fee_usd']:,.0f} plus ${pump_input['booking_usd']:,.0f} for booking. Of {pump_input['work_h']:.0f} processing hours, {pump_input['work_h']-pump_terms['added_h']:.0f} overlap with the transfer. The extra time costs the customer ${pump_delay:,.0f}. Total cost is ${pump_terms['cost_usd']:,.0f} against ${pump_terms['alternative_usd']:,.0f} elsewhere. The saving of ${pump_terms['saving_usd']:,.0f} belongs to the customer. The freight bill, processing fee and customer's cargo each have a separate owner.

**What to put in the first tender**

1. **Umm Qasr and Mosul.** Invite pump integrators to provide a parts list, acceptance procedure and destination quote. Offer a bookable test bench, Iraqi fittings and a warranty. Return the equipment to the onward carrier on a timed handover.
2. **Trebil and the western desert.** Invite a food packer and a carrier to price grading and packing while an onward vehicle is prepared. Record spoilage, packaging, cold storage, water, waste, resident access and any additional delay.
3. **Baghdad and the southern road corridor.** Offer device setup in the customer's language, drive calibration or inspection of a cold load. Give local businesses access to the same tools. Price any displaced domestic order before committing the bay.

Obtain the cargo owner's consent and verify access, inspection, customs, processing and destination requirements before offering any service. The experiment assumes no new tariff preference or origin benefit. Local assembly, measured quality and shorter delivery are the proposed advantages. The [separate follow-on industry test](MAKERS.md) concerns later contracts such as new equipment or software.

## When to build

All comparison tables below use **millions of constant 2024 dollars** over the full period, except job counts. Direct net FX deducts operating imports and foreign selling costs. The last two columns compare full national accounts with the matching economy carrying the freight alone. Capital is shown separately.

{rollout}

The early cases invite tenders as routes open. The shared-terminal cases coordinate all service tenders after the first year of paid rail traffic, **{rail_year}** here. Equipment receives its first funding in {first}. Paid work starts in {paid}. This tests the timing of a coordinated offer. No separate terminal building or cost saving from sharing a site is assumed. The rail-only and road-only cases concern processing. The country still offers both transport modes.

The **projected loads** cases fund bids on the forward shipper book. In the paid-traffic cases, buyers remain free to order on their first trip, but investment uses recent collections by route and expected demand for the service. The returning-only comparisons remove first-trip sales and use projected returning traffic. A prospective customer, an occupied workshop and a paid order are distinct events.

In the early pre-booked case, the model starts investing in {row(BOOK)['first_capital']}. The freight programme then has no paid movements in 2033 and 2034. In the shared-terminal case, cumulative household purchases remain ahead from **{break_year}** through 2050. Some years still show losses. The [case file](../docs/data/iraq-transit-work-cases.csv) also tests each route separately and every first tender year from 2031 to 2048. The timing of the gains depends on competing capital orders. A calendar date alone is a weak reason to invest.

## Who receives the money?

{line_results}

The shared-terminal case processes {chosen['paid']:,.0f} paid loads, including {chosen['repeat_paid']:,.0f} repeat jobs. The six workshops collect ${total('sold_bn'):,.2f}m. The operating accounts deduct ${total('inputs_bn'):,.2f}m in foreign inputs and ${total('fees_bn'):,.2f}m in selling and support costs. That leaves ${total('net_bn'):,.2f}m in direct net FX. Of that sum ${total('domestic_parts_bn'):,.2f}m belongs to domestic input production after its imported components. The model attributes the remaining **${total('direct_value_bn'):,.2f}m** to the workshops.

| Workshop account | $m |
| --- | ---: |
| Payroll provision | {total('payroll_provision_bn'):,.2f} |
| Maintenance and replacement provision | {total('upkeep_provision_bn'):,.2f} |
| Levy provision | {total('levy_provision_bn'):,.2f} |
| Existing ownership claims | {total('owner_accrual_bn'):,.2f} |
| Margin retained by the operators | {total('retained_margin_bn'):,.2f} |

The retained margin alone falls short of the ${total('investment_bn'):,.2f}m in new equipment. Capital comes from the existing national investment programme. Check who finances the plant and receives the ownership claims before concluding that a workshop can recover its costs. The operating provisions are model allocations. Verify the cost of coordination, labour, insurance, power, land, financing and warranty claims with a complete supplier bid.

Other producers compete for investment, specialists and operating infrastructure. Their combined net export earnings change by ${total('delta_all_net_export_fx_bn')-total('net_bn'):+,.1f}m. Total national imports change by ${total('delta_all_imports_bn'):+,.1f}m and closing reserves by ${1000*(chosen['closing_fx_bn']-reference['closing_fx_bn']):+,.1f}m. Import spending overlaps the input deduction. Subtracting all imports from net export earnings would deduct some costs twice.

Common dividends actually paid change by ${total('delta_dividend_bn'):+,.1f}m across the country. Household purchases include spending from those dividends. Export income does not issue additional digital IQD. Basic orders clear in {288-int(chosen['basic_gaps'])} months, while wider needs have gaps in {int(chosen['wider_gaps'])} months, the same as transit alone. Conditional HDI rounds to {chosen['hdi']:.4f} in both paths. The national results leave individual access unverified.

### Annual accounts from the first equipment order

{timeline}

## Which services matter most?

Pump assembly accounts for **{pump_share:.1%} of receipts**. Each row removes one service from the shared-terminal programme while the freight continues. The two change columns compare the five remaining services with transit alone. Equipment avoided compares them with all six services.

{excluded}

Equipment orders and production elsewhere change when a line leaves. For example, removing electronics setup costs relatively little in receipts compared with removing pump assembly, yet it has a larger effect on household purchases. These national effects cannot be added across rows.

## What could reverse the gain?

{stress}

With no repeat service contracts, both national measures turn negative even though the workshops earn foreign currency. Doubling equipment cost produces a similar warning. Test purchasing commitments and paid return visits before committing more capital. A booking fee alone cannot rescue an expensive or unreliable operation.

The price tests change only the base processing fee. Removing overlap keeps the booking and its fee. The slow corridor tests 48 hours of border time and 65% punctuality against two hours and 98%. The collection shock pays 97% of export invoices from 2044. Those two cases and the empty freight book each have their own transit-only comparison. The remaining stresses change the workshops while retaining the original freight terms.

## How to reproduce it

The [national engine](iraq/life/transit_work.py) attaches at most one operation to each eligible load in its route book. The share of non-renewing prospects buying the service equals the fractional cost saving against the alternative when positive. Prior paid work can renew only on returning loads that still compete. The engine matches both groups to freight collections, installed capacity, trained specialists, site connections, factory access, input permission, labour and export collections. Booked sales costs can survive a cancelled shipment. The eight percentage points of additional trade inputs follow the existing export convention. Domestic suppliers can replace part of that invoice.

All cases use [the same public contract schedule](LOCAL_VALUE.md) and whole-country population. The [generator](../scripts/transit_work.py) first replays the direct domestic offer to recover the monthly schedule. It then runs {len(data)} national paths covering {len(data)*288:,} monthly settlements. Run `python3 -B scripts/transit_work.py --check` to verify these results. Omit `--check` to publish the guide, chart, national record and CSVs. The detailed job file covers the early and shared-terminal booked cases, with the shared queue and projected-volume comparisons. The annual and case files cover every run.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT/"NATIONAL_RECORD.md").read_text(), {"transit-work": brief}),
        "national/TRANSIT_WORK.md": guide,
        "docs/diagrams/iraq-transit-work.svg": chart(years),
        "docs/data/iraq-transit-work-cases.csv": table([s for s, _, _ in data.values()]),
        "docs/data/iraq-transit-work-annual.csv": table([r for _, annual, _ in data.values() for r in annual]),
        "docs/data/iraq-transit-work-orders.csv": table(
            [r for name in (BOOK, SHARED_WALK, FORECAST_SHARED, SHARED) for r in data[name][2]]),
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
                raise SystemExit("Stale transit processing results in "+path)
        else:
            file.write_text(content)
    print(len(data), "national paths,", len(data)*288, "monthly settlements plus the contract reference")
