"""Compare Iraqi export industries that grow out of transit and desert services."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from math import fsum

import crossroads
import gateway
import housing_pipeline as homes
from iraq.life import makers, replay
from iraq.life.freedom import capabilities
from iraq.life.handover_report import provision_checks
from iraq.life.security import assess
from national_statements import grid, replace_tables
from render_readme import ROOT, table

BASE = "Open routes"
PLAN = "Three generations"
MATCH = "Same plan without new products"
FIRST = "First generation only"
SECOND = "Two generations"
RATES = {f"Resident share {k}%": k/100 for k in (14, 30, 40, 60, 70, 80, 90)}
SLOW = "Two days at the border"
FEES = "Lower freight fee"
WEAK = "Half the bid wins"
RIVAL = "Cheaper competing offers"
PARTS = "Imported parts cost more"
RENEW = "No renewals"
NONE = "No new buyers"
HOLD = "Hosts decline"
WATER = "Half the reclaimed water"
LAND = "Double the land offer"
TIME = "No voluntary shifts"
CLASS = "Train against paid plant only"
SHARE = "Proportional investment"
EXPORT = "More export plant"
EXPORT_MATCH = "More plant without new products"
HOUSING = "Homes already counted"
FLEX = "No off-peak shifts"
DUTY = "Two percent import duty"
LEAVE = "Buyers cannot wait"
PILOT = "Workshops and culture"
PILOT_FARM = "Also farming and training"
PILOTS = {"Pilot · "+k.lower(): k for k in (WEAK, RIVAL, PARTS, RENEW, LEAVE, WATER, LAND, HOLD)}


def pathways():
    by_name = {}
    for line in makers.terms()["lines"]:
        root = by_name.get(line["source"], line["source"])
        by_name[line["offer"]] = root
    return by_name


ROOTS = pathways()
SINGLE = {"Only " + k: k for k in dict.fromkeys(ROOTS.values())}
CASES = [BASE, PLAN, MATCH, FIRST, SECOND, CLASS, SHARE, EXPORT, EXPORT_MATCH, HOUSING, FLEX,
         DUTY, SLOW, FEES, WEAK, RIVAL, PARTS, RENEW, NONE, HOLD, WATER, LAND, TIME, LEAVE, PILOT, PILOT_FARM, *PILOTS, *RATES, *SINGLE]


def terms(case):
    """Run every change through investment, national provision and monthly settlement."""
    t = crossroads.terms(crossroads.BASE)
    if case == BASE:
        return t
    p = t["policy"]
    p["local_technology"]["social_completion"] = 2031
    p["forward_tools"] = True
    p["flexible_power"] = 0 if case == FLEX else .75
    p["gateway"]["train_ahead"] = case != CLASS
    p["service_push"]["match_bids"] = case == SHARE
    if case in (EXPORT, EXPORT_MATCH):
        p["service_push"]["export_pct"] = 25
    p["prosperity"]["mature_share"] = RATES.get(case, .50)
    p["housing_plan"] = dict(
        ahead=homes.housing.LEAD, recovery=homes.housing.RECOVERY,
        offer=dict(first=2030, unit_usd=30000, years=1, annual_saving=0),
        pipeline=homes.programme(homes.BASE if case == HOUSING else homes.MIXED, homes.SCALE, .5, True),
    )
    p["freight"].update(on_time=.98, border_hours=2)
    if case == SLOW:
        p["freight"].update(on_time=.65, border_hours=48)
    if case == FEES:
        p["freight"]["fee"] *= .75
    if case == DUTY:
        p["gateway"]["duty"] = p["open_wallet"]["foreign"]["duty"] = .02
    if case == TIME:
        p["volunteer_hours"] = 0
    if case in (MATCH, EXPORT_MATCH):
        return t
    pilot = case in PILOTS or case in (PILOT, PILOT_FARM)
    case = PILOTS.get(case, case)
    rule = p["makers"] = makers.terms()
    rule.update(wait=case != LEAVE, hosts=case != HOLD, water=.5 if case == WATER else 1, scale=2 if case == LAND else 1)
    stage = {}
    for q in rule["lines"]:
        stage[q["offer"]] = stage.get(q["source"], 0)+1
        if case in (WEAK, NONE):
            q["win"] *= .5 if case == WEAK else 0
        if case == RENEW:
            q["renew"] = 0
        if case == RIVAL:
            q["rival_usd"] *= .85
        if case == PARTS:
            q["parts_usd"] *= 1.5
    if case in (FIRST, SECOND):
        rule["lines"] = [q for q in rule["lines"] if stage[q["offer"]] <= (1 if case == FIRST else 2)]
    if pilot:
        focus = {"workshops", "culture"}
        if case == PILOT_FARM:
            focus.update(("growing", "training"))
        rule["lines"] = [q for q in rule["lines"] if ROOTS[q["offer"]] in focus]
    if case in SINGLE:
        rule["lines"] = [q for q in rule["lines"] if ROOTS[q["offer"]] == SINGLE[case]]
    return t


def trial(case):
    t = terms(case)
    run = replay(**t)
    capabilities(run["programme_gateway_lines"], run["programme_gateway_works"])
    score = assess(run)
    checks = list(provision_checks(run))
    annual, _ = gateway.annual(case, run)
    orders = run.get("programme_makers", [])
    plots = run.get("programme_maker_sites")
    if plots is None:
        # Match the dry design in cases that do not export the follow-on products.
        land = crossroads.desert.plan(dry=case != BASE)
        plots = []
        for y in run["national"][1:]:
            assets = {r["id"]: r for r in run["construction"] if r["year"] == y["year"]}
            services = {r["activity"]: r for r in run["programme_services"] if r["year"] == y["year"]}
            plots.extend(crossroads.desert.allocate(land, y, assets, services, crossroads.RATE))
    years = []
    for i, (n, y) in enumerate(zip(annual, run["national"][1:], strict=True)):
        year = y["year"]
        rows = [r for r in orders if r["year"] == year]
        sites = [r for r in plots if r["year"] == year]
        period = checks[12*i:12*i+12]
        monthly = run["programme_monthly"][12*i:12*i+12]
        freight = next(a for a in run["trade"] if a["year"] == year and a["product"] == crossroads.road.LINE)
        info = {k: n[k] for k in (
            "residents_m", "purchases_per_person", "household_bn", "base_iqd", "dividend_iqd",
            "housing_gap", "short_months", "provision_gaps", "care_pct", "hdi", "capital_iqd_tn",
            "capital_fx_bn", "exports_bn", "net_non_crude_bn", "imports_bn", "trade_bn", "oil_bn",
            "customs_iqd_tn", "consumer_imports_bn", "supplier_deliveries_bn", "closing_fx_bn", "draw_bn",
            "repaid_bn", "interest_bn", "debt_bn", "margin_bn", "skills_gap_bn", "network_gap_bn",
            "new_qualifications", "tuition_iqd_bn", "local_machine_sales_bn", "export_plant_bn")}
        info.update({k: y[k] for k in ("hdi_income_only", "hdi_half_response", "mean_school_years",
                                       "life_years", "paid_h_per_adult", "learning_provided_h",
                                       "cultural_provided_h", "voluntary_h_per_adult")})
        info.update({"missed_"+k: sum(not q[k+"_met"] for q in period)
                     for k in ("care", "power", "water", "services")})
        info.update(missed_housing=sum(q["housing_gap"] > 1e-6 for q in period),
                    rate=monthly[-1]["dividend_rate"],
                    dividends_bn=fsum(q["resident_distribution_m"] for q in monthly)/1000,
                    freight_bn=freight["sold_bn"], freight_net_bn=freight["net_bn"],
                    active=sum(r["paid"] > 0 for r in rows),
                    repeat_bn=fsum(r["repeat_paid"]*r["price_usd"] for r in rows)/1e9)
        info.update({"stage"+str(j)+"_bn": fsum(r["sold_bn"] for r in rows if r["stage"] == j)
                     for j in (1, 2, 3)})
        info.update({"new_"+k: fsum(r[k] for r in rows) for k in makers.FIELDS})
        info.update({"site_"+k: fsum(r[k] for r in sites)
                     for k in ("ha", "reuse_m3", "paid_h", "voluntary_h", "local_iqd_bn", "service_fx_m")})
        years.append(dict(case=case, year=year, **info))
    total = {"all_"+k: fsum(a[k] for a in years) for k in (
        "short_months", "provision_gaps", "missed_housing", "missed_power", "missed_water",
        "missed_care", "missed_services", "new_net_bn", "new_sold_bn", "new_margin_bn",
        "new_investment_bn", "draw_bn", "interest_bn", "repaid_bn", "tuition_iqd_bn")}
    summary = dict(years[-1], **total, timing=score["timing_test_passed"],
                   lowest_fx_bn=score["minimum_timing_margin_bn"], access=score["universal_access_verified"])
    return summary, years, orders if case in (PLAN, PILOT) else []


def compare(jobs):
    with ProcessPoolExecutor(jobs) as pool:
        data = list(pool.map(trial, CASES))
    by_case = {s["case"]: years for s, years, _ in data}
    for case, rows in by_case.items():
        control = EXPORT_MATCH if case in (EXPORT, EXPORT_MATCH) else MATCH
        for row, other in zip(rows, by_case[control], strict=True):
            row["comparison"] = control
            for k in ("exports_bn", "net_non_crude_bn", "purchases_per_person", "closing_fx_bn"):
                row["change_"+k] = row[k]-other[k]
    for summary, years, _ in data:
        summary["comparison"] = years[-1]["comparison"]
        for k in ("change_net_non_crude_bn", "change_purchases_per_person"):
            summary["total_"+k] = fsum(a[k] for a in years)
        summary["change_use_bn"] = fsum(y["household_bn"] - v["household_bn"]
                                         for y, v in zip(years, by_case[years[0]["comparison"]], strict=True))
    for case in (NONE, "Pilot · "+HOLD.lower()):
        for row in by_case[case]:
            if row["new_sold_bn"] or row["new_investment_bn"] or any(
                abs(row["change_"+k]) > 1e-7 for k in ("net_non_crude_bn", "purchases_per_person")
            ):
                raise ValueError("Unfunded introductions changed national cash or household use")
    return data


TITLES = dict(solar="Solar maintenance", growing="Protected farming", culture="Music and performance",
              training="Engineering labs", workshops="Repair workshops", ecology="Habitat restoration",
              depots="Cold storage")


def reader(data, chains):
    """Embed only the yearly measures and the selected plan's product accounts."""
    fields = """purchases_per_person exports_bn net_non_crude_bn new_sold_bn new_net_bn freight_net_bn
              base_iqd dividend_iqd short_months provision_gaps housing_gap hdi imports_bn capital_iqd_tn
              capital_fx_bn draw_bn repaid_bn interest_bn debt_bn site_reuse_m3 site_ha residents_m""".split()
    years = {}
    for s, annual, _ in data:
        years[s["case"]] = [[round(y[k]/1e6 if k == "site_reuse_m3" else y[k], 6) for k in fields]
                            for y in annual]
    paths = {}
    for origin, (series, individual) in chains.items():
        lines = []
        for rows in series:
            q = rows[-1]
            values = [[round(r["paid"], 2), round(r["sold_bn"]*1000, 4), round(r["net_bn"]*1000, 4)]
                      for r in rows]
            lines.append([q["offer"], q["buyer"], q["unit"], values])
        paths[TITLES.get(origin, origin)] = dict(lines=lines, change=individual["total_change_net_non_crude_bn"]*1000)
    payload = dict(years=years, paths=paths, names=dict(plan=PLAN, match=MATCH, pilot=PILOT, first=TITLES["culture"]))
    raw = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return (ROOT/"scripts/makers.html").read_text().replace("__DATA__", raw)


def pathways_report(data):
    history = defaultdict(list)
    for s, _, orders in data:
        if s["case"] != PLAN:
            continue
        for row in orders:
            history[row["offer"]].append(row)
    return {origin: ([history[q] for q in ROOTS if ROOTS[q] == origin], summary)
            for summary, _, _ in data if (origin := SINGLE.get(summary["case"]))}


def publish(data):
    cases = {s["case"]: s for s, _, _ in data}
    years = {s["case"]: rows for s, rows, _ in data}
    orders = [dict(case=s["case"], **r) for s, _, entries in data for r in entries]
    chains = pathways_report(data)
    plan, base, match, pilot = (cases[k] for k in (PLAN, BASE, MATCH, PILOT))
    stages = []
    for source, (series, individual) in chains.items():
        stages.append([TITLES.get(source, source), *(rows[-1]["offer"] for rows in series),
                       f'{fsum(rows[-1]["sold_bn"] for rows in series)*1000:,.2f}',
                       f'{individual["total_change_net_non_crude_bn"]:+,.2f}',
                       f'{individual["change_use_bn"]:+,.2f}'])
    branches = grid(["Starting work", "First sale", "Next business", "Third business", "2050 $m in full plan",
                     "Alone Δ net FX $bn", "Alone Δ household use $bn"], stages)

    def outcomes(labels):
        return grid(["National case", "Basic gaps", "Wider gaps", "2050 purchases per person $",
                     "December dividend IQD", "HDI", "Non-crude $bn", "New lines $bn"],
                    [[name, int(s["all_short_months"]), int(s["all_provision_gaps"]),
                      f'{s["purchases_per_person"]:,.0f}', f'{s["dividend_iqd"]:,.0f}', f'{s["hdi"]:.4f}',
                      f'{s["exports_bn"]:,.2f}', f'{s["new_sold_bn"]:,.3f}']
                     for name in labels for s in [cases[name]]])

    def changes(labels):
        return grid(["Launch", "New investment $bn", "Receipts $bn", "Direct net FX $bn",
                     "Δ national net FX $bn", "Δ household use $bn"],
                    [[name, f'{s["all_new_investment_bn"]:,.2f}', f'{s["all_new_sold_bn"]:,.2f}',
                      f'{s["all_new_net_bn"]:,.2f}', f'{s["total_change_net_non_crude_bn"]:+,.2f}',
                      f'{s["change_use_bn"]:+,.2f}'] for name in labels for s in [cases[name]]])

    milestones = grid(["Year", "Products paid", "New sales $bn", "Repeat $bn", "Capital IQD tn",
                       "Capital FX $bn", "Credit $bn", "Principal $bn", "Interest $bn", "Debt left $bn"],
                      [[s["year"], s["active"], *(f'{s[k]:,.2f}' for k in (
                          "new_sold_bn", "repeat_bn", "capital_iqd_tn", "capital_fx_bn", "draw_bn",
                          "repaid_bn", "interest_bn", "debt_bn"))] for s in years[PLAN]
                       if s["year"] <= 2033 or s["year"] in (2035, 2040, 2045, 2050)])
    pilot_ledger = grid(["Year", "New lines paid", "Plant $m", "Sales $m", "Repeat $m", "Imported inputs $m",
                         "Selling $m", "Direct net FX $m", "Δ national net FX $m", "Δ use per person $"],
                        [[q["year"], q["active"], *(f'{q[k]*1000:,.2f}' for k in (
                            "new_investment_bn", "new_sold_bn", "repeat_bn", "new_inputs_bn", "new_fees_bn",
                            "new_net_bn", "change_net_non_crude_bn")), f'{q["change_purchases_per_person"]:+,.2f}']
                         for q in years[PILOT] if q["new_investment_bn"] or q["active"]])
    pilot_tests = sum(cases[k]["total_change_net_non_crude_bn"] > 0 and cases[k]["change_use_bn"] > 0
                      for k in PILOTS)
    start = next(s["year"] for s in years[PLAN] if s["active"])
    maturity = next(s["year"] for s in years[PLAN] if s["rate"] == .5)
    brief = f"""**What can Iraq sell after the shipment leaves?** A workshop can rebuild electric drives, sell test benches and then certify parts. A festival can license productions, music for games and touring exhibitions. [Follow 39 proposals through three generations](national/MAKERS.md) or [download the interactive comparison](docs/iraq-makers.html).

In {len(cases)} whole-country simulations, the workshop and culture pilot adds **${pilot['total_change_net_non_crude_bn']:.2f}bn in net foreign earnings** and **${pilot['change_use_bn']:.2f}bn in household purchases** over 2027–2050 against the same plan without new products. Launching all 39 reduces both despite ${plan['all_new_sold_bn']:.2f}bn of sales. These results depend on assumed orders. The full plan covers the basic order in all 288 months and misses wider needs in {plan['all_provision_gaps']:.0f}."""

    guide = f"""# Iraq can turn practical work into new industries

**Start by testing two ideas in parallel.** Invite Iraqi repair shops to rebuild electric drives for overseas buyers. Invite musicians and festival organisers to license a production abroad. Both projects could create a second and third business. Both give residents something useful at home even if foreign sales disappoint.

[Download the offline explorer](../docs/iraq-makers.html) · [All {len(data)} cases](../docs/data/iraq-makers-cases.csv) · [Year by year](../docs/data/iraq-makers-annual.csv) · [Full product ledger](../docs/data/iraq-makers-orders.csv) · [Offer assumptions](iraq/life/data/makers.csv)

**This is a national experiment.** Every path covers the whole Iraqi population, rising to {plan['residents_m']:.2f} million under the same WPP path. No buyer list, accepted trial, host agreement, housing inventory, clinical outcome or export order is verified here. Keep the [documented case](GATEWAY.md#what-can-iraq-finance) separate when making financing decisions. All monetary amounts are constant 2024 USD equivalents unless labelled IQD.

## Which investment leaves households better off?

The **same plan without new products** keeps freight, desert services, housing, training, automation, public infrastructure, import policy, distribution rules and all existing export products. The differences below include displaced activity elsewhere. Each row sums 2027–2050 without discounting. Direct net FX deducts imported operating inputs and selling costs. The national change measures net non-crude earnings across the whole economy. Purchases measure actual modelled household use across the population. Each measure answers a separate question.

{changes([PILOT, PILOT_FARM, FIRST, SECOND, PLAN])}

The six-product workshop and culture pilot uses **${pilot['all_new_investment_bn']:.2f}bn** of new plant and equipment. The model finds **${pilot['total_change_net_non_crude_bn']:.2f}bn** of additional net foreign earnings and **${pilot['change_use_bn']:.2f}bn** of additional household purchases, about **${years[PILOT][-1]['change_purchases_per_person']:.2f} per resident in 2050**. Conditional HDI barely changes against the matched case. The size of the national gain is modest. We selected the pilot after looking at individual results, so it needs an independent trial.

Opening all 39 opportunities together earns ${plan['all_new_net_bn']:.2f}bn directly after operating FX costs. Yet national net foreign earnings fall by ${abs(plan['total_change_net_non_crude_bn']):.2f}bn on the same basis and households purchase ${abs(plan['change_use_bn']):.2f}bn less over the period. Competing bids draw on the same investment, specialists, imports and equipment. The model can pay to install a line whose early buyers have left by the time it opens. Measure what those resources would otherwise deliver before expanding a bid.

### What the pilot costs each year

The workshop and culture paths start with existing domestic services. The table begins with the first funded export equipment or collected sale. Sales include renewals. Plant includes domestic and imported capital. Direct net FX excludes the cost of plant. The last two columns include changes outside the six products. Negative early years are part of the decision.

{pilot_ledger}

## What would make a pilot worth expanding?

{changes([PILOT, *PILOTS])}

Both national measures rise in **{pilot_tests} of {len(PILOTS)}** pilot sensitivities. These are deliberate tests, with no probabilities attached. Each changes one input against the pilot. Rival prices fall 15%, imported parts cost 50% more, or bid wins halve. The no-renewal case also removes waiting because both use the same assumed annual retention. Buyers who cannot wait can still renew paid orders. Host refusal leaves the underlying public work available elsewhere. No export plant is bought for a withdrawn offer.

| Proposed sequence | What Iraq builds or does | Decision for residents and operators |
| --- | --- | --- |
| 2027–2028 | Invite workshop, technical college and artist proposals. Offer published through-freight prices, shared customs appointments, insurance quotes and repair booking. | Record the alternative route, unpaid work, cost of delays, household access and voluntary host approval. Keep existing grazing, heritage and water rights visible. |
| 2029–2031 | Open bookable tool libraries, test benches and evening stages where premises and service budgets are available. Train technicians and sound engineers. | Buy only installed capacity with a maintenance plan. Protect local repair waiting times and affordable performances. Publish operator, creator and public ownership terms. |
| 2032–2035 | Seek independent paid trials for rebuilt drives and touring rights. Offer a warranty, independent inspection and a rights register with royalties. | Obtain importer quotes, actual receipts, defect and return rates, accepted work, delivery time, water, electricity and consent before expanding. |
| 2036–2040 | Let competing Iraqi firms sell test benches to other repair shops and music licences to games publishers. | Match each collection to a distinct invoice, disclose foreign commissions and compare household outcomes with the next use of the money. |
| 2041–2050 | Test independent parts certification, travelling exhibitions, control systems, robot maintenance and overseas teaching. | Renew capacity only where repeat customers, replacement costs, local access and measurable gains justify it. Release unused equipment for other offers. |

These are invitations to compete. The first new product collections arrive in {start} under the full plan. A calendar entry never creates a sale. Residents can accept paid work, study, volunteer or decline. Their basic entitlement is independent of those choices. The project does not operate bank accounts, establish ownership agreements or authorise public expenditure.

## Thirteen ways to build a business from an existing activity

The first six paths start with [international freight](CROSSROADS.md). The next seven start with delivered work at proposed desert sites. The 2050 column adds all three products in the full plan. The final two columns run **one path at a time** against the same national plan without new products and accumulate 24 years. Interactions prevent adding those columns across rows.

{branches}

**Make Iraq easy to trade through and attractive to buy from.** Offer one publicly priced itinerary with a backup crossing, cold storage, repairs, testing, destination documentation and a named counterparty for damage. Use a through-booking desk at Umm Qasr for sea and rail, a northern connection for European machinery and western road links for Egyptian and Levantine distributors. Test East African feeder services and return loads with Gulf partners. A foreign shipper can also invite competing Iraqi firms to assemble and service a product. Verify substantial processing, origin, certification and access with destination authorities before quoting any preferential rate. The calculation earns only Iraqi service fees and separate product receipts. It grants no right to re-label cargo.

The full plan assumes zero ordinary duty in the existing [Open Iraq](GATEWAY.md) accounts. It tests two hours at the border and 98% punctuality against 48 hours and 65%, a 25% fee cut and a separate 2% duty case. Implementation costs of faster clearance and overseas agreements still need bids. The matched wallet test covers a limited share of household purchases. Local deliveries back eligible digital IQD. Local maintenance, product quality, availability and lifetime cost affect competition. The simulation establishes no legal entitlement to tariff preferences or restrictions on imported products.

## What changes for residents?

The following are end-of-2050 results except for the first two counts. Those count failed months out of 288. Wider gaps include any failed basic order, housing, water, essential power, care or other public service. Multiple gaps in a month count once.

{outcomes([BASE, PLAN, MATCH, PILOT, CLASS, SHARE, EXPORT, EXPORT_MATCH, HOUSING, FLEX, TIME, DUTY, SLOW, FEES])}

The open routes case reproduces the earlier [trade and desert study](CROSSROADS.md). **Several policies change together** between that case and the full plan. The large rise in purchases cannot be attributed to the 39 new products. The matched comparison isolates their combined effect.

* **Homes and services.** Bring school and clinic scheduling forward from 2034 to 2031. Test two years of housing demand ahead, repairable retirements at {homes.housing.RECOVERY:.1%}, and a one-year $30,000 serviced home bid from 2030. Of {homes.SCALE/1e6:.0f} million proposed units, half are additional homes ready at opening and half need completion at half the standard price. Give finishing priority. Test full overlap with existing stock separately. The [housing register study](HOUSING_PIPELINE.md) explains why the split matters.
* **Tools, power and skills.** Plan production tools in advance and test voluntary scheduling into 75% of the [unused off-peak power window](SUPPLY_RESPONSE.md). Train for funded plant and, where skills blocked deliveries, the smaller of last year's skill shortfall and demand beyond committed plant. Seats, mentors, paid tuition and completed courses still govern qualifications. In 2050 the full economy misses ${plan['skills_gap_bn']:,.1f}bn of potential dispatches at the skills check, before other constraints. That measures exposure to an assumption about skills and demand.
* **Investment.** Use the national ranking by net foreign earnings per unit of capital, with existing manufacturing, visitor and service priorities. Test allocation proportional to qualified bids separately. The larger plant offer raises the export investment share from 15% to 25% where the existing early push does not already offer more. It lifts 2050 exports and leaves residents with lower average purchases. Compare it with the matching larger offer without new products.
* **People and land.** Dry solar cleaning and passive habitat care reduce additional water demand by assumption. The full plan places work on {plan['site_ha']:,.0f} hectares in 2050 and needs {plan['site_reuse_m3']/1e6:.2f} million m³ of reclaimed water beyond service use. It locates {plan['site_paid_h']/1e6:.2f} million paid and {plan['site_voluntary_h']/1e6:.2f} million voluntary hours inside existing national contracts. Shared laboratories, shaded venues and tools remain available to local people. A workshop repair, a concert visit or a water check can open a sales discussion. None establishes a crop yield, an extra customer or an ecological recovery.

In the full plan, the basic December order reaches **{plan['base_iqd']:,.0f} IQD per resident** and the separate equal dividend reaches **{plan['dividend_iqd']:,.0f} IQD**. Basic provision clears every month. There are {plan['all_missed_housing']:.0f} months with a housing gap, {plan['all_missed_care']:.0f} with a care gap and {plan['all_missed_services']:.0f} with service shortfalls. Those counts overlap. Local access, freely chosen time and happiness remain unverified. A national HDI of {plan['hdi']:.4f} assumes the full modelled health and education response. Half that response gives {plan['hdi_half_response']:.4f} and the income proxy alone gives {plan['hdi_income_only']:.4f}.

### How much surplus should residents share?

{outcomes(["Resident share 14%", "Resident share 30%", "Resident share 40%", PLAN, "Resident share 60%", "Resident share 70%", "Resident share 80%", "Resident share 90%"])}

The full plan tests a 50% share of eligible surplus, starting at 14%. The existing [distribution rule](iraq/life/prosperity.py) reassesses the share annually. It switches in {maturity} when the previous year has Iraqi production for at least half the machinery orders, no new bridge draw and no essential gap. The rate can revert. Workers' claims, renewal reserves, tuition and other prior obligations come first. No paid hours test applies to a resident. These rates compare choices. The higher rates can improve early provision while reducing later productive investment. At 90% the financing test fails and the basic order misses {cases["Resident share 90%"]['all_short_months']:.0f} months. A smaller dividend or more export plant is never assumed automatically preferable.

## Who pays for the expansion?

{milestones}

Product counts, new-line sales and repeat sales cover the 39 offers. Repeat receipts are included in sales. The capital and financing columns cover all Iraq. The full plan draws ${plan['all_draw_bn']:,.2f}bn of equipment credit, pays ${plan['all_interest_bn']:,.2f}bn interest and repays ${plan['all_repaid_bn']:,.2f}bn principal under the scenario's sales assumptions. Domestic payments cannot settle foreign invoices. National net non-crude FX is before capital imports, other national uses, finance and debt service. Check the [annual accounts](../docs/data/iraq-makers-annual.csv) for imports, oil, debt and reserves.

## How a lead enters the accounts

1. Count only growth beyond each route's prior peak of punctual paid loads. This conservative proxy prevents churn from giving credit twice. Actual shipper identities remain unknown. For sites count the previous year's delivered service units within commissioned facilities, water budgets and host consent. Repeated public work can introduce different buyers by assumption.
2. Divide the prior work by the proposed units per bid, apply the assumed win fraction and multiply by contract size. Reject the bid if the Iraqi price exceeds its competing quote. Fractional bids and units are expected national quantities. Domestic service users and freight customers owe no second payment.
3. Prioritise renewals from collected units. Let undelivered first orders wait at the annual renewal probability, tested against no waiting. Delivered but unpaid goods leave the queue. Only first collections can introduce the next line in the following year. No generated lead is a documented buyer.
4. Compete for the existing national capital pool. Forecast from the current book, commission paid plant after its lead time and apply factory space, skills, connectivity, import permission, work availability and settlement. A forecast can be wrong. The current catalogue assumes one distinct prospective buyer market per offer, without verified cross-market customer identities.
5. Reconcile annual physical units, first and repeat receipts, domestic inputs, payroll, imported parts, operating costs, selling fees, owner claims and margin to each line in the national trade ledger. The parts quotes enter the existing national input and domestic sourcing rules. The accounts never add the same revenue to national exports a second time.

Run `python3 -B scripts/makers.py --check`. Omit `--check` to regenerate the reader, guide and data. The [generator](../scripts/makers.py) runs {len(data)*288:,} monthly settlements. The [commercial model](iraq/life/makers.py) is optional. Existing national paths keep their original settings. The cases file gives 2050 values and cumulative `all_` totals. Differences use the named `comparison` case. Money uses `_bn` for billions except where IQD trillions or billions are labelled. The product ledger records the three-generation and workshop and culture pilot cases separately.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT/"NATIONAL_RECORD.md").read_text(), {"makers": brief}),
        "national/MAKERS.md": guide,
        "docs/iraq-makers.html": reader(data, chains),
        "docs/data/iraq-makers-cases.csv": table([s for s, _, _ in data]),
        "docs/data/iraq-makers-annual.csv": table([a for _, years, _ in data for a in years]),
        "docs/data/iraq-makers-orders.csv": table(orders),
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
                raise SystemExit("Stale national product comparison in " + path)
        else:
            file.write_text(content)
    print(len(data), "national plans,", len(data)*288, "monthly settlements")
