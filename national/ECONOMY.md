# Domestic life, production and trade through 2050

**What can residents use, what can Iraq produce and what will the next generation inherit?** Start with households and the services, goods and experiences they could enjoy. Follow the investment, materials, labour and foreign purchases required. Keep the rights to those gains visible.

[Run the comparison](README.md) and [read the settlement assumptions](SETTLEMENT.md). The opening case uses a 1% annual decline in births and digital IQD issuance on additional Iraqi deliveries. It favours [Iraqi machinery suppliers](SOURCING.md) and uses early foreign credit for launch equipment. The [managed handover](HANDOVER.md) uses dated population anchors and a separate care and payroll policy. See [the cross-scenario comparison](../NATIONAL_RECORD.md#which-national-scenario-am-i-reading) before combining results. The earlier population examples remain reproducible through the independent annual function `trajectory`. Its investment, income and foreign spending conventions differ from today's national comparison.

## Reading the dollars

The [compact comparison](PROSPERITY.md) shows 2024 prices. In the full reader, **Life & production** opens in constant 2026 US dollars. The inputs and calculations retain their supplied 2024 prices. The 4% annual price change is an illustration for comparison, including the two years from 2024 to 2026. This reporting conversion is separate from the [monthly simulation of retail prices](SETTLEMENT.md#how-prices-and-circulation-change). Only the latter changes the purchasing power of an IQD balance. Real household use and GDP remove retail price changes before aggregation.

| Display | Calculation from a 2024 dollar value | Appropriate use |
| --- | --- | --- |
| 2024 dollars | Keep the amount unchanged | Reproduce a supplied number |
| 2026 dollars | Multiply by 1.04², or 1.0816, once for every year shown | Compare real purchasing power across time and plans |
| Each year’s dollars | Multiply by 1.04 raised to the number of years since 2024 | Illustrate the payment at that year’s prices |

A $100 purchase at 2026 prices would cost about $256.33 in 2050 money after 24 years of 4% inflation. For cumulative payments we convert each year before adding. We compute real growth from quantities valued at the same prices. Switching displays leaves quantities, decisions, shortages and ownership unchanged. The integrated monthly accounts use the original price basis at 1,300 IQD per dollar. The physical experiment uses bundles, time and currency units.

The [price calculations](iraq/life/prices.py) produce `prices.csv` and the three price views printed by `--economy`. The detailed source tables, reader download and dashboard retain 2024 dollars. Compare the same year and experiment when reconciling them. The [review and next study](../docs/next-national-study.md) explains why the two growth assumptions matter.

## Earlier annual study for comparison

These figures come from the original independent annual planning function. They are historical comparisons. The live monthly simulation clears ordinary purchases and additional orders settled through the issuer.

| Question | Compare | What the illustration shows in 2050 |
| --- | --- | --- |
| Can population alone determine housing need? | Investment ambition with 3.5 and 4.5 residents per household | Both reach 64.49 million residents. Cumulative completions change from 13.27 to 8.87 million. Restorations are separate. |
| Does finishing a project secure its benefits? | Service demand and shared factories at full and 70% operating capacity, with births falling 1% a year | About 17,649 schools are built in both cases. Combined household and public use falls from $40,150 to $37,066 per resident when fewer facilities can operate. |
| Does greater export success improve current domestic use? | Investment ambition with export investment shares of 35% and 45%, same 1% decline | Receipts beyond crude after imported production inputs and selling costs rise from $1,596bn to $1,830bn. Combined use falls from $41,228 to $36,320 per resident. |

These are consequences of assumed costs, demand and allocation rules in constant 2026 USD. Different assumptions can reverse a comparison. Per-person use measures an average flow of final consumption. It cannot show who gets a home, what a child learns, what people can afford on their income, or how much free time anyone gains.

## Reproduce and vary a case

```sh
python3 -B national --population fall1 --year 2035
python3 -B national --economy --terms national/iraq/life/example.json --out national/output/trial
python3 -B national --population recent --plan production --rights limited --ownership 0.7 --automation 0.5
```

Use a new directory for each export. The first command and both readers use [Basket first](../docs/transition-income.md). Specify `--terms national/iraq/life/prosperity.json` for Shared prosperity. To repeat the reader's opening case, use **Download selected terms** and pass the downloaded file to `--economy --terms`. The [example](iraq/life/example.json) also adds a hypothetical control equipment market and a limestone processor. The final command changes the monthly programme for the same demographic path. CLI values override matching top-level settings.

* `population` selects a named path. `package` selects build, capped, core, launch, steady or pressure. See [the settings and ranges](iraq/life/data/design.json). Package values override build assumptions. A population path overrides the demographic defaults. Use `changes` for final overrides. Switches use 0 or 1. The GDP ambition is a reference and never enters the balance calculation.
* `proposals` and `plants` are lists of independent offers and facilities. All cost and supply entries in the example are invented to exercise accounting. Remove either list to isolate its effects.
* `plan`, `future`, `rights`, `ownership` and `automation` apply to the same population and budget. The [single-case CLI reference](iraq/life/prosperity.json) uses integrated investment, reference conditions, limited service expansion, full resident ownership of programme assets and 90% task eligibility. Explicit terms replace this case. When an explicit file omits automation, the earlier 32% setting applies. The annual oil path and price or volume shocks feed each monthly ledger. Use `policy` for the [income, budget and import rules](SETTLEMENT.md). The old `recycle`, `stockRate` and `publicShare` controls apply only to the independent planner.
* With `--out`, inspect `terms.json`, `national.csv`, `construction.csv`, `trade.csv`, `uses.csv`, `activities.csv`, `opportunities.csv`, any `processors.csv` and the `programme_*.csv` accounts. Each path starts afresh.

## From residents to productive capacity

1. **Population.** Start with the supplied synthetic 2026 opening of 47.816 million. Flow paths compound the supplied 2024 proxies of 1,018,946 births and 149,066 deaths, adding net migration annually. The starting assumption for death counts is growth of 2.5% a year. Migration is in thousands per year in settings and people in output. No intervening 2025 observation is inferred. The 2023–24 change in registered births is one stress case. A birth count and a fertility rate measure different things.
2. **Households.** Average size moves from the supplied census ratio towards the selected endpoint. Households equal residents divided by size. New housing aims at a 4% margin over households, subject to cost, delivery lags and a construction ramp. Retirements reduce adequate stock. A restoration can recover one home. An upgrade improves an existing one. The opening deficit of 2.3 million and the recovery limit of 1.35 million are inputs.
3. **Ages and services.** The [demographic functions](iraq/life/catalogue.py) start with the [programme age mix](inputs/anchors.json), move broad groups forward and allocate deaths by relative weights. Migrants enter working age. Endpoint paths interpolate totals geometrically and rescale a proxy age mix without reporting births or deaths. In the service sensitivity, sizes for 2050 are relative to the medium comparison. Schools use the 2033–44 birth cohorts in flow cases. Care uses older residents, campuses use working ages, utilities and food halls use households, and several local services and venues use total residents. These rules anticipate the chosen path. They omit detailed survival, enrolment, catchments and staffing by occupation.
4. **Delivery.** [Construction](iraq/life/data/construction.json) separates 18 kinds of works from 14 activity sites. Prices, lead times, annual operating needs and output gains are assumptions. Starts consume capital immediately. Completed assets enter service on delivery. The 70% test limits the output contribution of new non-housing works, available industrial floor and venue places. It leaves completed counts visible. The implied operating gap is a cost estimate. There is no detailed staffing or operating payroll settlement in the annual accounts.
5. **Domestic life.** The [use accounts](iraq/life/domestic.py) divide ordinary spending into ten household and five public categories. Additional local orders meet a separate supply mix before settlement. Unfilled requests direct part of the next year’s capacity toward missing products when tooling has been paid for. The [activity catalogue](iraq/life/data/activities.json) needs an audience, funded spending and operational sites. Domestic spending stays inside household and public use. Visitors draw on tourism receipts. Earlier participation influences overseas rights within the parent product's sales. These flows cannot be added again to national totals.
6. **Industry.** In the shared-space test, factory products compete pro rata for annual throughput of $2,500 at source prices ($2,704 in 2026 dollars) per operational square metre of delivered industrial space. This is a deliberately adjustable stress assumption. Zero disables the test. Lost orders affect returning sales, foreign receipts and later investment. Other constraints such as industry-specific machinery, local suppliers, energy and water remain incomplete.

Use roughly **60–67 million** for the main 2050 sensitivity range. The supplied earlier medium endpoint of 73.77 million, net departures and flat population test the edges. None is a mandated target or a calibrated probability. Holding output fixed isolates the denominator. Rerunning the economy also changes what gets built.

## External earnings and local inputs

The [market calculation](iraq/life/trade.py) tests [60 initial lines](iraq/life/data/products.json) against reachable demand, relative costs, support, buyer retention and paid capacity. The register retains eligibility gates. An additional market requires a distinct product and destination, discovery, qualification, cost and demand terms. The year is a planned entry date that early qualification can advance. A new physical offer uses shared space by default. Orders still compete for investment. The open case has no national goal or sales cap. Only the explicit capped comparison uses reference allocations.

The [75-entry atlas](iraq/life/data/Iraq_Resource_Atlas.csv) lists possibilities. Each [assumed connection](iraq/life/data/links.json) leads to an investment, domestic or export customer. Each year the reader orders individual customer bills by size and shows candidate inputs. Exposure is an upper bound on spending across a whole category. It gives no estimate of eligible tonnage, processing yield or economic viability. Several entries share the same bill. The baseline credits zero savings from these specific routes. General supplier investment can still lower the model's assumed import intensity.

A [processor trial](iraq/life/resources.py) needs qualification, available lots after reserves, annual capacity, yield, capital, lead time, life and costs for imported inputs, local work and upkeep. Offer prices are USD per finished lot. Costs are per incoming lot. A simple screen compares current annual operating savings over the asset life with capital cost. The programme buys eligible plants in submitted order from the same tooling budget. It reassesses replacement at expiry. This is a rule to test, with no discount rate or guarantee of future demand.

Domestic customers receive priority. Within that group the higher delivered saving comes first. One incoming lot and one customer bill can each be used only once. Avoided purchases reduce imports after imported processing inputs. At unchanged final prices the difference adds domestic value. Foreign owners receive their specified share of operating savings. Only retained foreign currency carries forward. No raw export, new sale or household dividend is implied. Environmental reserves, supply quality, supplier costs and rights still need field evidence.

## Accounting boundaries

The [annual balance](iraq/life/accounts.py) constrains use and investment by domestic capacity, import intensity, foreign receipts and available currency. Renewal comes first within investment. Equipment, qualification, export capacity, tooling and buildings compete for remaining funds. Supplier capacity takes time to lower import requirements. The first failure of renewal or protected consumption is recorded permanently. Later values are conditional arithmetic. In particular, stopping crude receipts immediately causes a 2027 shortfall. The model supplies no automatic rescue.

* GDP equals household and public use, investment, inventory change, the opening reconciliation and exports including crude, less all imports. Construction is inside fixed investment. The opening reconciliation applies only in 2026.
* Remaining export receipts exclude crude and deduct imported production inputs and international selling costs. They precede capital purchases, financing and distributions to foreign owners. The annual foreign currency balance deducts all imports and trial remittances.
* [Monthly settlement](SETTLEMENT.md) uses one population, age mix, Treasury and foreign balance through 2050. The original 2027–2051 programme study and [100-person work experiment](PURPOSE.md) remain independent.

## Sources and verification

The supplied [strategy](../archive/2026-12-14/Iraq_2050_National_Strategy.md), [life and economy prototype](../archive/2026-12-14/Iraq_2050_Life_and_Economy.html) and [population prototype](../archive/2026-12-14/Iraq_2050_Population.html) are preserved. The population prototype supplies the working calculations, products, activities and controls. The two original CSV files are kept with the [inputs](iraq/life/data/). The source ZIP was unavailable. Agreement with these files verifies reproduction only.

Run `python3 -B -m unittest test_life` from `national/`. [Tests](test_life.py) compare the [250 supplied rows](iraq/life/data/Iraq_Population_Scenarios.csv) to reported precision and check conservation, delays, operating constraints, zero buyers, additional markets, replacement, duplicate claims and matched populations. The full report writes `domestic.csv` with 22,750 annual observations including openings, `prices.csv` with 68,250 price comparisons, `matched.csv` with 21,840 annual programme summaries, `settlements.csv` with 262,080 months, `household_orders.csv` with 218,400 annual category records, `ventures.csv` with 2,880 [venture seasons](VENTURES.md) and `national.json` with the ten transition paths for the [optional dashboard](../API_REFERENCE.md).

The annual calculation still aggregates most domestic producers. A complete national production network would need physical input quantities, competing uses, measured productivity and substitution, regional infrastructure, labour skills, prices, emissions and household-level access. Neither the spending shares nor the market estimates establish an optimal national programme.
