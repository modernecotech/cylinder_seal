"""Rebuild the national trade and desert development comparisons."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

import gateway
from iraq.life import replay
from iraq.life import crossroads as road, desert
from iraq.life.freedom import capabilities
from iraq.life.security import assess
from national_statements import grid, replace_tables, value
from render_readme import ROOT, table
from supply_response import RATE

BASE = "Open and reliable"
CONTROL = "No new freight orders"
ORIGINAL = "Original logistics pool"
DUTY = "2% household duty"
TIGHT = "No spare carriers"
SLOW = "Slow and uncertain"
PRICE = "Higher handling fee"
CHEAP = "Lower handling fee"
DRY = "Dry methods"
WATER = "Half reclaimed water"
NONE = "No reclaimed water"
DECLINE = "No volunteer hours"
HOLD = "No host release"
NO_RAIL = "No restored rail"
SINGLE = "Single-use equipment"
WIDE = "Twice the offered land"
WEAK = "Half the shipper books"
LATE = "Longer clearance"
EARLY = "Earlier schools and clinics"
LATER = "Later schools and clinics"
ACCESS = "No rail through bookings"
TOOLS = "Earlier social sites and dry methods"
AREA = "Most hectares, half water"
FARM = "Farming first, half water"
CASES = [ORIGINAL, CONTROL, BASE, DUTY, TIGHT, SLOW, LATE, PRICE, CHEAP, NO_RAIL, WEAK,
         SINGLE, DECLINE, HOLD, WATER, NONE, DRY, WIDE, EARLY, LATER, ACCESS, TOOLS, AREA, FARM]


def terms(name):
    t = dict(gateway.social_cases())[gateway.INTEGRATED]
    p = t["policy"]
    p["service_push"]["match_bids"] = True
    if name != ORIGINAL:
        f = p["freight"] = road.terms()
        if name == CONTROL:
            f["lanes"] = []
        if name == ACCESS:
            f["lanes"] = [lane for lane in f["lanes"] if lane["mode"] != "rail"]
        if name == TIGHT:
            f.update(existing_operators=0, road_slots=0)
        if name in (LATE, SLOW):
            f["border_hours"] = 48
        if name == SLOW:
            f["on_time"] = .65
        if name in (PRICE, CHEAP):
            f["fee"] *= 1.25 if name == PRICE else .75
        if name == DUTY:
            p["gateway"]["duty"] = p["open_wallet"]["foreign"]["duty"] = .02
        if name == NO_RAIL:
            p["gateway"]["rail_rehab"] = False
        if name == WEAK:
            for lane in f["lanes"]:
                lane["loads"] /= 2
    if name in (EARLY, LATER, TOOLS):
        p["local_technology"]["social_completion"] = 2040 if name == LATER else 2031
    if name != SINGLE:
        p["service_plan"]["alternatives"].extend(desert.offers())
    if name == DECLINE:
        p["volunteer_hours"] = 0
    return t


def land(name):
    return desert.plan(consent=name != HOLD, scale=2 if name == WIDE else 1, dry=name in (DRY, TOOLS),
                       priority={AREA: "area", FARM: "growing"}.get(name, "proportional"),
                       water={WATER: .5, NONE: 0, DRY: .5, AREA: .5, FARM: .5}.get(name, 1))


def trial(name):
    run = replay(**terms(name))
    return results(name, run)


def results(name, run):
    capabilities(run["programme_gateway_lines"], run["programme_gateway_works"])
    national, _ = gateway.annual(name, run)
    years, routes, sites = [], [], []
    rule = land(name)
    score = assess(run)
    for y, n in zip(run["national"][1:], national, strict=True):
        year = y["year"]

        def current(key):
            return [a for a in run.get(key, []) if a["year"] == year]

        flow = next(r for r in current("trade") if r["product"] == road.LINE)
        assets = {r["id"]: r for r in current("construction")}
        contracts = {r["activity"]: r for r in current("programme_services")}
        plots = desert.allocate(rule, y, assets, contracts, RATE)
        lanes = current("programme_freight")
        routes.extend(dict(case=name, **a) for a in lanes)
        sites.extend(dict(case=name, **a) for a in plots)
        indicators = {k: n[k] for k in (
            "residents_m", "customs_iqd_tn", "customs_unpaid_iqd_tn", "import_choice_bn", "consumer_imports_bn",
            "supplier_deliveries_bn", "imports_bn", "exports_bn", "closing_fx_bn", "purchases_per_person",
            "base_iqd", "dividend_iqd", "housing_gap", "care_pct", "short_months", "provision_gaps",
            "hdi", "restored_km", "investment_bn", "capital_iqd_tn", "capital_fx_bn")}
        indicators.update({k: y[k] for k in ("hdi_income_only", "hdi_care_target", "hdi_half_response",
                                            "learning_provided_h", "cultural_provided_h", "paid_h_per_adult",
                                            "contract_voluntary_h", "life_years", "mean_school_years")})
        amounts = {k: fsum(a[k] for a in plots) for k in
                   ("bid_ha", "before_water_ha", "ha", "reuse_m3", "treatment_m", "service_fx_m",
                    "local_iqd_bn", "paid_h", "voluntary_h", "power_gwh", "service_water_m3")}
        for u in rule["uses"]:
            use = u["id"]
            amounts[use+"_ha"] = fsum(a["ha"] for a in plots if a["use"] == use)
            amounts[use+"_units"] = fsum(a["delivered"] for a in plots if a["use"] == use)
        freight = {"freight_"+k: flow[k] for k in ("demand_bn", "capacity_bn", "investment_bn", "delivered_bn",
                                                     "sold_bn", "repeat_bn", "inputs_bn", "fees_bn", "net_bn")}
        freight["rail_t"] = fsum(a["handled_t"] for a in lanes if a["mode"] == "rail") if name != ORIGINAL else None
        line = next(a for a in current("programme_gateway_lines") if a["product"] == road.LINE)
        freight.update(cargo_access_km=line["network_units"] if name != ORIGINAL else None,
                       specialists=line["qualified"], skills_gap_bn=line["skills_gap_bn"],
                       network_gap_bn=line["network_gap_bn"], other_gap_bn=line["other_gap_bn"],
                       pre_operation_bn=line["requested_bn"], operating_fraction=y["utilisation_limit"],
                       freight_margin_bn=flow["margin_bn"], freight_payroll_bn=flow["payroll_provision_bn"],
                       freight_local_inputs_bn=flow["iraqi_inputs_bn"])
        for k in ("pool", "moved", "handled_t", "paid_loads", "repeat_paid", "on_time_loads"):
            freight[k] = fsum(a[k] for a in lanes) if name != ORIGINAL else None
        indicators.update(open_schools=y["open_schools"], open_clinics=y["open_clinics"],
                          social_capital_bn=fsum(assets[k]["investment_bn"] for k in ("schools", "campuses", "clinics", "beds")),
                          labs=contracts["learning_labs"]["delivered"], music=contracts["culture_music"]["delivered"])
        years.append(dict(case=name, year=year, **indicators, **freight, **amounts))
    last = years[-1]
    totals = {"all_"+k: fsum(a[k] for a in years) for k in (
        "customs_iqd_tn", "freight_investment_bn", "freight_sold_bn", "freight_net_bn", "short_months",
        "provision_gaps", "local_iqd_bn", "service_fx_m", "voluntary_h", "paid_h")}
    first = next((a["year"] for a in years if a["freight_sold_bn"] > 1e-9), None)
    totals["all_freight_margin_bn"] = fsum(a["freight_margin_bn"] for a in years)
    totals["all_freight_payroll_bn"] = fsum(a["freight_payroll_bn"] for a in years)
    totals["social_capital_2035_bn"] = fsum(a["social_capital_bn"] for a in years if a["year"] <= 2035)
    totals["all_customs_assessed_iqd_tn"] = totals["all_customs_iqd_tn"] + last["customs_unpaid_iqd_tn"]
    return dict(last, first_sale=first, timing=score["timing_test_passed"], **totals), years, routes, sites


def compare(jobs):
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(trial, CASES))


def figure(cases):
    """Compare two decisions in their own units, with an accessible text alternative."""
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 525" width="1100" height="525" '
        'role="img" aria-labelledby="title description">',
        '<title id="title">What can Iraq earn and where can it support activity?</title>',
        '<desc id="description">Faster border clearance brings more freight income. '
        'Under water stress dry methods enable more hectares of activity. National scenarios in 2050.</desc>',
        '<rect width="1100" height="525" rx="16" fill="#f6f7f3"/>',
        '<g font-family="DejaVu Sans, sans-serif" fill="#153442">',
    ]

    def label(x, y, msg, size=17, bold=400, color="#153442", align="start"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                     f'text-anchor="{align}" font-weight="{bold}">{msg}</text>')

    label(36, 42, "IRAQ    /    NATIONAL SCENARIOS    /    2050", 15, 700, "#00685d")
    label(36, 83, "Reliable trade and productive use of dry land", 31, 700)
    parts.append('<path d="M36 107H1064 M546 130V428" stroke="#c9d5d1" stroke-width="1.5"/>')
    for left, title, caption, field, factor, rows in (
        (36, "What Iraq keeps in FX", "US$ million after operating imports and selling costs",
         "freight_net_bn", 1000, [(SLOW, "48 hours at border, 65% on time"), (LATE, "48 hours, 94% on time"),
                                 (BASE, "8 hours, 94% on time")]),
        (574, "What can operate on site", "Hectares supported by services, water and facilities",
         "ha", 1, [(WATER, "Half the water offer"), (BASE, "Full water offer"),
                   (DRY, "Half the water, dry solar and habitat methods")]),
    ):
        label(left, 150, title, 23, 700)
        label(left, 177, caption, 15, color="#415c67")
        maximum = max(cases[key][field]*factor for key, _ in rows)
        for i, (key, name) in enumerate(rows):
            y = 220+i*76
            amount = cases[key][field]*factor
            label(left, y, name, 16)
            shade = ("#ad5624", "#45718b", "#00685d")[i]
            parts.append(f'<rect x="{left}" y="{y+12}" width="388" height="21" fill="#e0e8e5"/>'
                         f'<rect x="{left}" y="{y+12}" width="{388*amount/max(maximum,1):.2f}" '
                         f'height="21" fill="{shade}"/>')
            label(left+477, y+30, value(amount, 0), 18, 700, shade, "end")
    parts.append('<rect x="0" y="444" width="1100" height="81" fill="#153442"/>')
    label(36, 477, f'Conditional HDI     {cases[BASE]["hdi"]:.3f} with the 2034 social programme'
          f'     /     {cases[LATER]["hdi"]:.3f} with the 2040 programme', 18, 700, "#ffffff")
    label(36, 504, "The comparison changes the target date for schools, campuses, clinics and beds. "
          "Actual delivery still requires funding.", 15, 400, "#d6e9ec")
    return "\n".join(parts+["</g></svg>", ""])


def publish(data):
    cases = {s["case"]: s for s, *_ in data}
    if list(cases) != CASES or len(data) != len(cases) or any(len(a) != 24 for _, a, *_ in data):
        raise ValueError("Missing national comparisons")
    base, tariff, slow = cases[BASE], cases[DUTY], cases[SLOW]
    routes = next(l for s, _, l, _ in data if s["case"] == BASE)
    sites = next(z for s, _, _, z in data if s["case"] == BASE)
    last = [r for r in routes if r["year"] == 2050]
    annual = [r for s, a, *_ in data for r in a]
    control = cases[CONTROL]
    freight = grid(
        ["Assumed operating conditions", "First paid", "2050 loads", "Receipts, $m", "Net FX, $m",
         "2027–50 plant, $bn", "2027–50 net FX, $bn"],
        [[k, s["first_sale"] or "—", value(s["moved"], 0), value(s["freight_sold_bn"]*1000, 1),
          value(s["freight_net_bn"]*1000, 1), value(s["all_freight_investment_bn"]), value(s["all_freight_net_bn"])]
         for k in (BASE, LATE, SLOW, CHEAP, PRICE, TIGHT, WEAK, ACCESS, NO_RAIL, CONTROL) for s in [cases[k]]])
    lanes = grid(
        ["Proposed load book and route", "Iraq leg", "Through cost, $", "Alternative, $", "Loads", "Returning paid",
         "Iraqi receipts, $m"],
        [[f'**{r["book"]}** · {r["via"]}', r["mode"], value(r["through_cost"], 0), value(r["alternative"], 0),
          value(r["moved"], 0), value(r["repeat_paid"], 0), value(r["receipts_bn"]*1000, 1)] for r in last])
    places = grid(
        ["Proposed hosting area", "Possible specialisms", "Land offered, ha", "Active ha", "Reuse, million m³"],
        [[r["place"], r["focus"], value(r["ha"], 0),
          *(value(fsum(z[k] for z in sites if z["year"] == 2050 and z["place"] == r["place"])/denom, decimals)
            for k, denom, decimals in (("ha", 1, 0), ("reuse_m3", 1e6, 2)))] for r in desert.DATA["sites"]])
    activity = grid(
        ["Activity", "Hectares", "What the operating test supports", "Paid hours, m", "Opt-in hours, m",
         "Local, IQD bn", "FX, $m"],
        [[label, value(base[k+"_ha"], 0), f'{base[k+"_units"]/scale:,.2f} {unit}',
          *(value(fsum(z[field] for z in sites if z["year"] == 2050 and z["use"] == k)/denom)
            for field, denom in (("paid_h", 1e6), ("voluntary_h", 1e6), ("local_iqd_bn", 1), ("service_fx_m", 1)))]
         for k, label, scale, unit in (
             ("ecology", "Native cover", 1e6, "million m² tended"),
             ("solar", "Solar services", 1e6, "GW inspected"),
             ("growing", "Water-efficient growing", 100, "km of drip lines checked"),
             ("workshops", "Industrial workshops", 1e6, "million items repaired"),
             ("culture", "Music and performances", 1e6, "million attendances"),
             ("training", "Practical education", 1e6, "million lab hours"),
             ("depots", "Chilled logistics", 100, "tonne-weeks stored"))])
    environment = grid(
        ["Local conditions", "Supported ha", "Habitat ha", "Growing ha", "Reclaimed m³, m", "Paid hours, m",
         "Opt-in hours, m"],
        [[k, *(value(s[field]/divisor, places) for field, divisor, places in (
            ("ha", 1, 0), ("ecology_ha", 1, 0), ("growing_ha", 1, 0), ("reuse_m3", 1e6, 2),
            ("paid_h", 1e6, 1), ("voluntary_h", 1e6, 1)))]
         for k in (BASE, WIDE, WATER, AREA, FARM, DRY, NONE, HOLD, DECLINE) for s in [cases[k]]])
    social = grid(
        ["National case", "Social investment to 2035, $bn", "2050 purchases/person, $", "Life years",
         "Mean school years", "Learning hours/adult", "Conditional HDI"],
        [[k, value(s["social_capital_2035_bn"], 1), value(s["purchases_per_person"], 0),
          value(s["life_years"]), value(s["mean_school_years"]), value(s["learning_provided_h"]), f'{s["hdi"]:.4f}']
         for k in (CONTROL, BASE, DUTY, EARLY, LATER, DECLINE, SINGLE) for s in [cases[k]]])
    brief = f"""**Give shippers a reason to choose Iraq.** Offer one booking across road, rail and sea, a published price and a delivery guarantee. Six proposed routes connect European, Asian and African suppliers with Iraqi operators. Their modelled 2050 net foreign earnings rise from **${slow['freight_net_bn']*1000:,.0f}m to ${base['freight_net_bn']*1000:,.0f}m** when clearance falls from 48 to eight hours and punctuality rises from 65% to 94%. Iraq earns the service fee. The goods belong to the customer.

**Give host communities a choice.** Six proposed desert areas combine solar servicing, workshops, cold stores, water-efficient farming, habitat recovery, practical science and outdoor performances. Participation is voluntary. An early school and clinic programme matters more for the modelled Human Development Index than freight growth alone. [Explore the {len(data)} countrywide comparisons, costs and trade-offs](national/CROSSROADS.md). These bids are hypothetical."""
    guide = f"""# Iraq as a trading partner across three continents

[National plan](../NATIONAL_RECORD.md) · [Scenario comparisons](../docs/data/iraq-crossroads-cases.csv) · [Annual accounts](../docs/data/iraq-crossroads-annual.csv) · [Shipments](../docs/data/iraq-crossroads-routes.csv) · [Desert locations](../docs/data/iraq-crossroads-sites.csv)

**What would bring a customer back to Iraq, and what would a resident gain?** Imagine a refrigerated truck bringing produce south from Türkiye. Its operator books an inspection window, a repair slot and a return load. An Iraqi workshop services the refrigeration unit. A nearby college trains technicians on the same equipment. A local cooperative uses spare cold storage after harvest. Each transaction has a different customer, cost and test of success.

The proposal covers Iraq's full population in {len(cases)} national simulations from 2027 through 2050. The freight offers, additional access rights, desert parcels, water allocations and outcomes are assumptions. **No shipper contract, site consent or spare water entitlement is established by this exercise.** The [documented national case](GATEWAY.md#what-can-iraq-finance) remains the place to check what the evidence supports.

![National comparisons of freight earnings, land use and human development](../docs/images/iraq-crossroads.svg)

## One booking across several borders

| Connection | What Iraq could offer | First counterparties to approach |
| --- | --- | --- |
| Europe and Türkiye ↔ Gulf | Scheduled sealed road service, overnight repairs, refrigerated loads and empty-container returns | Turkish and Kuwaiti hauliers, Iraqi dispatchers, grocery chains and equipment dealers |
| India and East Asia ↔ Türkiye and Europe | Ship to Umm Qasr, transfer to rail or road, assemble, test and service equipment in Iraq | Indian engineering exporters, Asian component makers, Iraqi workshops and European distributors |
| Jordan and Egypt ↔ Gulf | Book the Aqaba crossing and a through truck slot together. Consolidate smaller food shipments in Anbar | Ferry operators, Egyptian food suppliers, Jordanian carriers and Gulf retailers |
| East Africa ↔ Gulf and Türkiye | Bid for specific commodities where a Gulf feeder and Iraqi transfer beat a direct sailing | Kenyan exporters, maritime forwarders and food processors |
| Iraq ↔ neighbouring markets | Give Iraqi producers access to outbound slots at published prices. Pair date ingredients with packaging, cold chains and inspection services | Farmer groups, Iraqi manufacturers, accredited laboratories and overseas buyers |

The [IRU records an actual Türkiye–Kuwait road movement through Iraq](https://www.iru.org/news-resources/newsroom/new-turkiye-kuwait-land-trade-corridor-iraq-now-operational). [Arab Bridge Maritime](https://www.abmaritime.com.jo/about/?lang=en) describes the Aqaba–Nuweiba connection. Neither establishes service times, licences or regular demand for the longer routes below.

The [World Bank rail programme](https://www.worldbank.org/en/news/press-release/2025/06/25/iraq-new-us-930-million-project-to-extend-and-modernize-railways-promote-regional-connectivity-and-boost-growth) concerns the existing Umm Qasr–Mosul line. Its 2037 projections include 6.3 million tonnes of domestic freight and 1.1 million of imports and exports. We reserve those markets outside the proposed through business. The tested rail traffic alone reaches **{base['rail_t']/1e6:.2f} million tonnes in 2050**. It would require separately contracted train paths, terminals, onward road transfers, border rights and sufficient capacity for passenger service. Reopening the line cannot demonstrate spare capacity. The no-through-bookings case keeps the railway and removes those buyers.

### Free movement and domestic security

1. **Transit and re-export.** Propose duty suspension for sealed movements under customs control, with pre-arrival filing, a guarantee, risk-based inspection and documented exit. Publish queue times, prices, claims and release records. Build on [Iraq's customs digitisation](https://unctad.org/news/iraq-trade-and-government-revenue-gets-boost-digital-customs).
2. **Domestic sale.** Compare zero ordinary duty with 2% on the model's household imports. Keep safety, product licensing, valuation, sanctions screening and fraud controls. Seek reciprocal market access product by product. This exercise cannot price a comprehensive tariff repeal or establish treaty compliance.
3. **Iraqi assembly.** Partner with manufacturers on real design, transformation, testing, warranties and repair. Obtain a destination ruling before promising origin preferences. A new label or a transit stamp confers no assumed advantage. The logistics line books no assembly revenue.
4. **Resident security.** The common order still has first claim on qualifying domestic essentials. Additional issue follows eligible Iraqi delivery once. Residents can use ordinary earnings and open-wallet balances to choose imports. Prioritise reliability, local servicing, quality and shared returns. Test any origin-linked purchasing rule against applicable agreements before adoption.

The 2% case collects **{tariff['all_customs_iqd_tn']:.2f} trillion IQD** during 2027–50. Another {tariff['customs_unpaid_iqd_tn']:.2f} trillion is due after December 2050. The zero-duty case collects none. Annual purchases per person in 2050 are ${base['purchases_per_person']:,.0f} at zero versus ${tariff['purchases_per_person']:,.0f} at 2%. Named Iraqi supplier deliveries are ${base['supplier_deliveries_bn']:.1f}bn versus ${tariff['supplier_deliveries_bn']:.1f}bn. Both tests use the same through-traffic terms. **The Treasury still needs a replacement revenue plan.** An operator's foreign earnings do not automatically replace public customs receipts.

## What would shippers pay for?

{lanes}

These are 2050 load equivalents with the same $1,250 Iraqi handling and transport fee. Through cost includes the rest of the trip and the customer's time. Only the fee on a collected load earns Iraqi FX. Neither the cargo value nor the foreign part of the journey is an Iraqi sale.

{freight}

The middle columns show 2050. Net FX deducts imported operating inputs and commercial fees. The two right-hand columns span the full period. Plant investment includes local costs as well as imports and excludes the common rail, road and digital networks. All money uses constant 2024 prices.

- The open case assumes eight hours at the border and 94% punctuality. Holding punctuality fixed and adding 40 hours isolates the cost of delay. The slower case also lowers punctuality to 65%. Halving the shipper books tests weak demand. The two price tests change the fee by 25% each way and hold capital per annual slot constant. These are service conditions to price in a tender. The net FX difference is the most the faster service could absorb in extra foreign operating cost before its advantage disappears.
- With conditional access to existing operators the first collections occur in **{base['first_sale']}**, compared with **{cases[TIGHT]['first_sale']}** when the programme has to train specialists and wait for new road capacity. Sales fall to zero again in 2033–36. The national export settlement suspends shipments when the wider portfolio lacks operating cover after protected obligations. Review working capital and secure customer advances before promising continuous schedules.
- The open case receives ${base['all_freight_sold_bn']:.2f}bn cumulatively. The national line reserves ${base['all_freight_payroll_bn']:.2f}bn for payroll and records ${base['all_freight_margin_bn']:.2f}bn of producer margin under the existing ownership rules. Those allocations are inside its accounts. They cannot also be paid out as new public income.
- The older generic logistics pool would generate ${cases[ORIGINAL]['freight_sold_bn']:.2f}bn of 2050 receipts in this national configuration. The six narrower bids generate ${base['freight_sold_bn']:.2f}bn. They replace that pool entirely in this comparison. To add a market, require distinct customers, observed payloads, a rival quote and paid trials. The [input register](iraq/life/data/crossroads.json) makes the scale assumption visible.

## Productive desert regions by invitation

Treat grazing, seasonal movement, groundwater recharge, archaeological landscapes and biodiversity as existing uses. Local councils, pastoral communities and residents can reject or revise parcels. Survey tenure, heritage, hazardous ground, safe access and environmental constraints before tendering. A host agreement should specify benefit sharing, local procurement, grievance rights, restoration deposits, public access and an exit process.

{places}

The land figures are proposed envelopes after exclusions. The six areas do not represent the entire Iraqi desert. No extrapolation from their populations enters the national accounts. [FAO describes pastoral livelihoods in Muthanna and land restoration in southern Iraq](https://www.fao.org/neareast/news/stories/details/reviving-iraq-rangelands-and-marshlands--practical-steps-toward-sustainable-land-management/en). [TotalEnergies describes a proposed 1 GW on roughly 2,200 hectares in Basra](https://totalenergies.com/company/projects/gas/ggip-multi-energy-project-Irak). We use that footprint to examine possible siting without adding its capacity to the grid twice.

### What residents could do in 2050

{activity}

The figures describe a possible location for public contracts already funded nationwide. The IQD and FX columns cover operating services only. Construction, electricity generation and the host sites' capital costs remain inside the national investment accounts. Solar inspections are a maintenance workload. Drip-line checks establish no crop yield. Attendances can include repeat visits. No extra GDP, food supply, electricity, export earnings or HDI credit comes from moving an activity on a map.

**Offer a choice of paid work, learning, stewardship or no involvement.** Fund transport, shade, childcare, protective equipment and insurance in each operator's bid. Pay skilled and safety-critical shifts. Use voluntary time for activities people choose, with no loss of digital IQD, housing or services for declining. Mechanise dangerous lifting, dust removal and inspection. Invite Iraqi firms to supply robots, controls and replacement parts. Open laboratories and cultural venues in cooler hours to residents as well as travellers.

### Where water changes the plan

{environment}

The [site register](iraq/life/data/desert.json) offers {base['bid_ha']:,.0f} ha. Half is proposed for native cover. Each use must fit its share of actual operating facilities and delivered public contracts. A factory floor shared between workshops and depots counts once. Water for site operations requires a local reclaimed supply after prior commitments and national sanitation capacity, tested at 500,000 m³ per operating district and $0.45/m³ within its funded operating allowance. Existing service water is recorded separately. No pumping from new aquifers or diversion from household allocations is assumed.

With half the reclaimed supply, using water on the lowest-volume uses first supports {cases[AREA]['ha']:,.0f} ha in total but only {cases[AREA]['growing_ha']:,.0f} for growing. Reserving water for cultivation first supports {cases[FARM]['growing_ha']:,.0f} growing ha and {cases[FARM]['ha']:,.0f} ha overall. Both options stay within each host's approved uses and water allocation. The other cases share shortages proportionally. Choose priorities with residents and pastoral users before inviting bids.

Under half the water offer, testing dry panel cleaning and passive habitat protection increases the area supported from **{cases[WATER]['ha']:,.0f} to {cases[DRY]['ha']:,.0f} ha**. This test removes additional site irrigation and washing for those two uses only. Require measured dust losses, native plant survival, soil salinity and utility bills before adoption. More offered land alone can spread the same assets and water more thinly. Each year's figure describes potential use that year, never cumulative hectares restored.

## Does the plan improve human development?

{social}

The national model uses [UNDP's three dimensions](https://hdr.undp.org/data-center/human-development-index) and a [conditional response to services](iraq/life/human.py). HDI in the open case is {base['hdi_income_only']:.3f} with only the income proxy, {base['hdi_half_response']:.3f} at half the assumed health and education response and {base['hdi']:.3f} at full response. The income index saturates at the UNDP goalpost. Freight raises foreign earnings while the no-orders case actually permits ${control['purchases_per_person']-base['purchases_per_person']:,.0f} more in purchases per resident in 2050 under this investment allocation.

**Keep schools, campuses, clinics and beds in the first construction programme.** Moving the 2034 target to 2040 raises purchases in this run but lowers years of schooling and conditional HDI. Advancing it to 2031 produces no further gain here. A target cannot release money and installers. The voluntary-hours test applies nationally. Paid cover remains available. Tool sharing compares two booked uses of seven equipment types with the existing setups, including coordination costs.

The basic financial order clears in {len(data)*288-sum(v['all_short_months'] for v in cases.values()):,.0f} of {len(data)*288:,} simulated months. The broader national provision test still misses **{base['all_provision_gaps']:.0f} months** in the open case. Measure household access, travel times, heat exposure, availability of medicines, attendance, learning, health, free time and reported life satisfaction independently. No observed happiness or universal local access result is available.

## A sequence for public decisions

| Period | Practical work | Evidence before the next commitment |
| --- | --- | --- |
| 2027–29 | Publish door-to-door tariffs and live queue times. Match northbound and southbound loads. Register host decisions, water rights and equipment. Start mobile labs and evening performances using existing spaces. | Operator bids, voluntary enrolment, baseline resident journey times, parcel exclusions and metered reuse capacity |
| 2030–34 | Trial through bookings and temperature logging. Pair repair workshops with technical colleges and open-access stages. Secure domestic rail service before accepting international bookings. | Paid manifests, border dwell distribution, spoilage, claims, net FX, repeat orders and access for residents |
| 2035–40 | Extend proven links to inland hubs and partners across the Red Sea and Indian Ocean. Commission reuse networks and dry maintenance where practical. | Confirmed train and ferry slots, treatment costs, groundwater monitoring, grazing continuity and service outcomes |
| 2041–50 | Offer Iraqi logistics software, repairs and fabrication abroad. Reinvest realised returns in locally chosen public services and maintain the sites. | Compare retained earnings, resident dividends, school and clinic outcomes and environmental recovery against the no-expansion case |

## Reproduce and challenge the result

Run `python3 -B scripts/crossroads.py --check`. Omit `--check` to refresh the guide, chart and tables. The [generator](../scripts/crossroads.py) starts with the integrated Open Iraq social case and allocates the export fund across qualified bids. The matched comparisons share the WPP population, reaching {base['residents_m']:.2f} million. Existing published scenarios keep their original rules.

The [freight model](iraq/life/crossroads.py) prices 36 hours of delay on late loads. A competitive route renews the punctual share of last year's paid loads. Its remaining potential market converts in proportion to the fractional saving over the rival times punctuality. Assumed prospect lists grow 3.5% a year. Each additional annual slot costs $3,600 in the proposal. The open case starts with 250 qualified specialists and road access for 120,000 annual loads reserved after existing users. Additional work needs shared feeder roads, skills and installed equipment. Opening operators have no free export plant. The model prices $245 of line inputs per load plus the national operating allowance before domestic sourcing. All projected rail through-slots and foreign permissions need separate verification. Neither the clearance upgrade nor the legal changes have independently priced implementation budgets.

The [siting calculation](iraq/life/desert.py) runs after national settlement. Hosting, water and land changes reallocate potential locations only. They leave national services elsewhere when local requirements fail. Changes to equipment offers, staffing, trade and social investment rerun the national economy. The cases file holds 2050 results, cumulative `all_` columns and social investment through 2035. The annual file covers every case. Route and site files detail the open case. `_bn` and `_m` are billion and million USD equivalents unless a currency or physical unit is specified. IQD trillions use `_iqd_tn`.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT/"NATIONAL_RECORD.md").read_text(), {"crossroads": brief}),
        "national/CROSSROADS.md": guide,
        "docs/data/iraq-crossroads-cases.csv": table([s for s, *_ in data]),
        "docs/data/iraq-crossroads-annual.csv": table(annual),
        "docs/data/iraq-crossroads-routes.csv": table(routes),
        "docs/data/iraq-crossroads-sites.csv": table(sites),
        "docs/images/iraq-crossroads.svg": figure(cases),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    results = compare(args.jobs)
    for path, content in publish(results).items():
        file = ROOT/path
        if args.check:
            if not file.is_file() or file.read_text() != content:
                raise SystemExit("Stale trade and desert comparison in " + path)
        else:
            file.write_text(content)
    print(len(results), "full national comparisons,", len(results)*288, "monthly settlements")
