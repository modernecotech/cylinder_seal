# Who benefits from national growth?

[National progress](https://modernecotech.github.io/cylinder_seal/#national-growth) · [Resident income](https://modernecotech.github.io/cylinder_seal/#resident-gains) · [International relations](https://modernecotech.github.io/cylinder_seal/#international)

A country can produce much more while a family’s basic order barely changes. In the opening national simulation, annual output per person grows about 26-fold between 2027 and 2050. The real monthly value of the basic order **falls 3.5%**. Counting direct provision alongside it reduces the decline to **1.2%**. The cash dividend from net operating surplus accounts for the increase in the equal resident share. Without that surplus the cash component can disappear.

These are conditional results from the Rust planner’s ambitious plan 991487. No part of the assessment presumes that all projected customers, qualified workers or installations exist.

## How much reaches a resident without a wage?

Each figure below is a monthly average per resident in IQD at the model’s opening retail prices. The age and work status of a resident have no bearing on the common entitlement. Totals use unrounded amounts.

| Year | Basic order | Variable cash dividend | Basic plus dividend | Additional family orders | Direct services |
|---|---:|---:|---:|---:|---:|
| 2027 | 207,159 | 265 | 207,424 | 0 | 27,971 |
| 2030 | 202,364 | 5,936 | 208,300 | 344 | 27,971 |
| 2035 | 198,783 | 137,151 | 335,934 | 0 | 32,215 |
| 2040 | 198,803 | 194,418 | 393,222 | 245,551 | 32,344 |
| 2045 | 198,878 | 763,455 | 962,334 | 1,148,771 | 32,344 |
| 2050 | 200,000 | 2,022,368 | 2,222,368 | 3,452,084 | 32,344 |

- **The basic domestic order** covers a basket. Direct public provision offsets part of that basket. A fixed nominal choice allowance loses buying power if prices rise. Physical minima protect specified products. Imported fallback, targeted supplements and back payments have separate accounts.
- **The cash dividend** distributes a fraction of eligible surplus equally. The model sets aside funds after existing claims, including renewal needs, worker insurance and training. A reservation in December pays in January. Unpaid senior obligations can prevent a distribution. Each payment transfers existing value.
- **Additional family orders** receive production-backed digital IQD upon eligible domestic delivery. Availability depends on orders, unclaimed supply and the inputs Iraq can finance. They appear separately because their size is uncertain.
- **Direct services** are in-kind provision valued at modelled cost. A payment cannot establish local service quality or access. Household spending can draw on the same receipts, wages, insurance or savings. Adding spending to income double-counts value.

The resident view averages the 12 monthly payments after dividing each by its own retail price index. The existing December account shows nominal amounts for one month. The two displays answer different questions.

## Additional orders

[Try a monthly request](https://modernecotech.github.io/cylinder_seal/#family-orders). Separate the value that residents ask for, what domestic suppliers deliver and the demand still unfilled. Additional orders are voluntary. They carry no guarantee and no debt if declined or unavailable.

| Year | Requested | Delivered and credited | Unfilled |
|---|---:|---:|---:|
| 2027 | 99,344 | 0 | 99,344 |
| 2030 | 107,012 | 344 | 106,667 |
| 2035 | 399,659 | 0 | 399,659 |
| 2040 | 694,809 | 245,551 | 449,258 |
| 2045 | 1,819,474 | 1,148,771 | 670,703 |
| 2050 | 4,416,726 | 3,452,084 | 964,643 |

These are independently rounded monthly averages in opening-price IQD per resident. In plan 991487, commitments use all spare capacity in 2027–29 and 2034–37. January 2030 is the first month with additional deliveries. The [earlier February 2044 result](../docs/iraq-family-income.md) came from a different experiment that blocked all extra deliveries until every old claim cleared.

1. **Request.** The opening plan assumes that residents would request a separate order equal in value to this month's aggregate local wallet bids. That scale is a hypothesis. No individual wage, prior purchase or national growth threshold is required. Enter a direct monthly amount with `additional_request_iqd` to replace the proxy for every resident, including when there is no wallet demand. The non-negative `resident_orders_fraction` multiplies either request. Zero opts out. The annual invitation to suppliers uses an opening estimate. Actual settlement uses that month's demand and retail price.
2. **Deliver.** Reserve the protected quantity of each product and deduct wallet deliveries and local replacements. Match each remaining request against that category's residual supply. If these matches together need more shared staffed capacity than remains after other commitments, share that capacity in proportion to the matches. The cost of necessary imported inputs must also clear in FX. Unused capacity in one line cannot deliver a different product.
3. **Settle.** Credit the delivered amount once. The monthly accounts record nominal `family_orders_m` and `family_issue_m`. The progress account deflates both by each month's retail index. Unfilled requests inform further production and tooling, behind essential shortfalls, even when another product needs imports.
4. **Test the assumption.** On the same national path, annual 2050 purchases per person are $79,629 under the demand proxy, $56,198 with a direct 100,000 IQD monthly request and $54,379 with no additional orders. These include ordinary purchases. This sensitivity is a reason to collect actual, freely chosen orders before relying on projected growth.

## What if Iraq shared surplus earlier?

In the original study 14% goes to residents until a completed year supplies at least half the machinery orders locally, with no new draws and no missed basic orders. The following year uses 50% under the ambitious policy or 30% under the reference policy. This test repeats annually. The opening run first uses 50% in 2033.

The **Apply from first surplus** option replaces this test with any selected fraction of eligible surplus across the economy. It affects the next month’s receipts, wallets, demand and the cash available to producers. The basic entitlement continues under its original supply rules. Select **Use study rule** to restore the earlier policy. The [sharing experiment](experiments/sharing.json) holds the rest of the inputs fixed.

| Resident allocation | 2050 real shared IQD per month | 2050 purchases per person, 2024 USD | Months with wider gaps, 2027–50 | Basic and FX test |
|---|---:|---:|---:|---|
| Original study | 2,222,368 | 79,629 | 130 | Pass |
| 0% | 201,113 | 63,776 | 123 | Pass |
| 14% | 646,126 | 67,246 | 131 | Pass |
| 30% | 1,277,122 | 73,430 | 132 | Pass |
| 50% | 2,175,025 | 77,486 | 131 | Pass |
| 75% | 2,439,635 | 59,565 | 120 | Pass |
| 100% | 155,390 | 1,935 | 288 | Shortfall |

The 75% run raises the real amount shared per resident and reduces months with wider gaps, while overall purchases fall. The 100% run fails the combined test and has no cash dividend in 2050. The solver retains failing cases so readers can investigate. These comparisons establish neither an optimal share nor a funding commitment.

## Why the order changes

[Inspect the arithmetic](https://modernecotech.github.io/cylinder_seal/#package-detail). The opening ambitious plan uses a fixed nominal choice allowance. Each column below shows monthly averages per resident in **2024 IQD**. The physical minimum can raise a small order. Domestic shortfalls reduce the delivered amount. Targeted support and imported fallback stay separate.

| Component | 2027 | 2050 |
| --- | ---: | ---: |
| Basket left after direct provision | 188,696 | 184,323 |
| Choice allowance after inflation | 18,463 | 14,731 |
| Extra needed for minimum quantities | 0 | 947 |
| Unfilled domestic amount to deduct | 0 | 0 |
| Basic order delivered | 207,159 | 200,000 |
| Services supplied directly at cost | 27,971 | 32,344 |
| **Order and direct services together** | **235,130** | **232,344** |

Monthly calculations use full precision. Independently rounded components can differ by one IQD. Direct provision replaces part of the basket. The choice allowance stays at 20,000 nominal IQD and loses buying power. Counting services once leaves a fall of 2,786 IQD. A rising dividend has a different funding source.

[Compare the same plan with price protection](https://modernecotech.github.io/cylinder_seal/#change-one?plan=ambitious&case=choice-high&year=2050). Set `economy.index_choice` to true to multiply the allowance by each month’s retail price index before the minimum quantity test. This changes requests. The solver still checks delivery and funding. Existing inputs default to false.

| Result in the ambitious simulation | Fixed face value | Tracks prices |
| --- | ---: | ---: |
| **Per resident, monthly average in 2050 at 2024 prices** | **IQD** | **IQD** |
| Basic order and direct services | 232,344 | 236,667 |
| Cash dividend | 2,022,368 | 1,975,355 |
| Extra orders filled | 3,452,084 | 3,339,776 |
| **Across Iraq** | | |
| Closing FX reserves in 2050, million 2024 USD | 2,974,777 | 2,892,812 |
| Months short of basics over 2027–2050 | 0 | 0 |
| Months with wider gaps over 2027–2050 | 130 | 129 |

These are two full national recalculations. Differences in closing reserves include all subsequent production, investment and trade responses. They cannot be interpreted as a direct FX cost of the allowance.

## What does national progress measure?

The [Rust calculation](src/progress.rs) compares the displayed year with 2027 in the same scenario. The browser can also compare consecutive years. The scorecard counts **six changes in national living conditions**. Each comparison uses the displayed precision and counts once. It shows how many measures move in each direction, without combining the changes into GDP, HDI or a happiness score.

| What changes | How the planner measures it |
|---|---|
| Basic provision | Monthly basic order plus direct provision at cost per resident, at 2024 prices |
| Shared returns | Real monthly dividend per resident, paid from net surplus |
| Wider provision | Months meeting the national supply, housing, service and staffing tests |
| Housing | Missing adequate homes as a share of homes needed at that year’s population and household size. Fewer is better. |
| Water | Ecological water deficit in million cubic metres. Less is better. |
| Reliability | Months with essential power and required water supplied |

In 2050 **three measures improve** relative to 2027. The housing shortage falls, wider provision improves and the dividend rises. The basic order and direct provision together lose real purchasing power. The water deficit and utility indicators hold steady. Across the transition **130 of 288 months** have a wider gap. The annual totals hide differences between places and cannot establish that a particular person received a service.

[Current needs](https://modernecotech.github.io/cylinder_seal/#current-needs) uses the services actually ordered in each year. In the ambitious run, 87 of 95 lines are filled in 2027 and 99 of 99 in 2050. Four rail services enter in 2035. Compare continuing services in whole physical units per 1,000 residents using each year’s population. A decline may reflect a smaller order even at full delivery. The planner lists new and paused services separately and calculates fulfilment from unrounded amounts. More activity does not prove better outcomes.

The separate activity panel shows health funding, adult course completions, public transport capacity, the mean proportion delivered across ordered arts and heritage activities, inspected marsh restoration and partners with repeat sales. Joint work adds a count of partners with matched units. These rows have a blank `higher_is_better` in the CSV. More activity earns no improvement in the score. Direct evidence of access, quality, satisfaction and freely chosen use of time remains necessary.

## Public transport and local manufacturing

[Explore the network](https://modernecotech.github.io/cylinder_seal/#public-transport). The goal is a reliable, affordable journey without needing to own a car. A shorter journey to the same opportunity or the option to use a nearby service can be just as valuable.

The operating comparison combines electric city buses and rapid bus routes with trams, metro, regional trains and intercity express trains. Plan integrated fares, step-free transfers, safe walking access, coordinated timetables and staffed maintenance. Procure open interfaces, local repair rights, test equipment and repeatable workshop designs. Verify the performance, staffing, parts and whole-life cost of each bid.

### What is funded?

The existing national construction ledger supplies commissioned urban and intercity route-km. No train runs against an order to build track. The first track enters use in 2035 in this case. Each operational network shares its annual timetable among eligible service bids according to their relative weights. A zero weight removes a bid. Earlier availability, more funded track or a denser timetable can expand service. The separate road offers use the existing road network. Operating bids compete for the same public service budget, electricity, staffing and imports as other services.

The [OpenSourceRail Baghdad proposal](https://github.com/modernecotech/OpenSourceRail/blob/a4767abae4f7a244cc1a6f888c437809e6b84c9b/cities/Baghdad/METROPOLITAN-DELIVERY.md) prices six-minute service over an 18-hour day. Its planning figures imply 46.02 million train-km per 350.25 route-km per year, 700 nominal places per metro train and 978.3 GWh per 46.02 million train-km. The model uses these for the initial timetable intensity, metro capacity and traction energy. Applying the timetable intensity nationwide is an editable assumption. The [other operating bids](src/transit.json) are scenario estimates. The Baghdad scheme's project budget and service volume are never added on top of these accounts.

| Year | Commissioned urban and intercity km¹ | Public place-km per resident | Local service bill, billion IQD | Operating imports, $m | Electricity, GWh |
|---|---:|---:|---:|---:|---:|
| 2027 | 0 | 49.8 | 61.75 | 59.78 | 72.94 |
| 2030 | 0 | 49.8 | 65.65 | 63.57 | 77.55 |
| 2035 | 191 | 160.2 | 235.91 | 185.00 | 283.91 |
| 2040 | 5,289 | 187.1 | 449.51 | 134.43 | 368.59 |
| 2050 | 18,500 | 188.0 | 587.14 | 106.26 | 428.23 |

¹ New national programme only. Intercity routes also serve freight. One place-km means one place offered for one kilometre. It may be empty. National capacity does not establish that tracks connect, vehicles are certified, a timetable is workable or that places are offered where residents need them. Route surveys and passenger counts are still needed. The operating comparison assumes the passenger timetable is available after freight commitments.

### How much service does passenger rail add?

The [city programme](NETWORKS.md) extends this national comparison. It assigns funded lines to cities and lets households test fares, journey times, facility trips and safety assumptions.

Hold the infrastructure programme and Iraqi bidding policy fixed. Set `annual_trains_per_route` to zero to remove passenger trains. In 2050 the remaining electric road services offer **61.0 place-km per resident**. Restoring trains brings this to **188.0**. The operating import bill rises from **$33.34 million to $106.26 million**. The first **$72.92 million** of avoided road vehicle and parts imports would cover that year's extra operating FX. This comparison retains track construction in both runs. It cannot establish the return on building a railway.

The [rail and car import test](IMPORTS.md#could-a-railway-replace-the-need-to-buy-a-car) also charges the full construction FX of both rail networks, including the shared freight line. It compares the resulting annual and cumulative foreign costs with reported car purchases. This answers a different question from changing the timetable on an already funded network.

For each corridor, compare a rail network with a credible road alternative serving the same destinations. Count the trips that shift, the household vehicles and parts no longer bought, and the imports needed for replacements and renewal. Record changes in fares, total household costs, journey times, injuries and emissions over the assets’ lives. Test whether people without cars gain access even when total trips fall.

### Would Iraqi equipment reduce imports?

Change only `local_transit_equipment` in the same national plan. Rolling stock and electric bus equipment initially appear on the foreign invoice. Iraqi suppliers can bid as installed technical capability permits. Only awarded work reduces the bill. Its raw materials and advanced component imports remain payable. Domestic award amounts are part of the equipment bill. The local service bill includes staffing and upkeep.

| 2050 measure | Import fleet equipment | Invite Iraqi suppliers |
|---|---:|---:|
| Offered capacity, billion place-km | 13.525 | 13.525 |
| Fleet equipment bill, $m equivalent | 344.04 | 344.04 |
| Iraqi equipment awards within it, $m equivalent | 0 | 286.49 |
| Operating imports, $m | 344.04 | 106.26 |
| Local service bill, billion IQD | 278.02 | 587.14 |
| Annual household purchases per resident, 2024 USD | 79,741 | 79,629 |
| Months missing wider provision over the transition | 130 | 130 |

The annual public transport FX bill falls by **$237.78 million** in 2050. Local purchasing and production requirements rise. The import reduction alone cannot establish an improvement in people's lives. The programme has no automatic saving from private cars, fuel or parts. Establish those changes from actual household purchases, registrations, costs and journeys shifted from road to rail. Compare the same destinations, construction, renewals, service quality, safety and door-to-door times before choosing a corridor.

### How to report access

Provide annual `transit_access` records under the economy settings. Every record needs a unique `area` and `year`, a non-empty `source`, the complete area population in `residents`, distinct resident counts for `frequent_stop`, `essentials_30_min` and `affordable_accessible`, and the counts of `scheduled` and `on_time` departures. Use the same published walking, frequency, fare, reliability, accessibility and destination tests across all areas. Include walking, transfers and waits in the 30-minute test.

The planner divides national resident counts by the supplied population and on-time departures by total scheduled departures. Missing areas leave national results unknown. A zero timetable has no punctuality rate. The sources and coverage need independent verification. These inputs describe reported access and remain separate from the simulated offer. They carry no automatic score or income credit.

## International relations and mutual benefit

Choose **International relations**. The country list includes the six neighbouring states and partners further afield. The 11 existing commercial programmes use their own work budgets, collection histories and producer margins. The Syria and Iran entries start as proposals for environmental cooperation. Users can enter another partner name.

In the opening scenario, the 11 programmes together collect **$5.59m of repeat sales in 2050**. A positive receipt can be very small. Cumulative producer margin after domestic and foreign programme work is **−$52.66m** through 2050. Sales belong to the national accounts already. A repeat receipt in this scenario does not establish an independently confirmed buyer.

The [cooperation experiment](experiments/partners.json) varies commercial outreach separately from joint public services. It pairs proposed river observations in Türkiye and Syria with Iraqi monitoring, reciprocal language practice in Jordan and technical mentoring in Kenya. These are hypothetical offers.

1. Enter the service, dates, Iraqi units requested per year and the other side’s annual offer.
2. Pair at most one Iraqi unit with each partner unit. If several partners compete for the same activity, divide delivered Iraqi capacity proportionally to the matchable requests. Each Iraqi service unit can be paired once.
3. Attribute the corresponding fraction of existing domestic and imported service costs. These are already funded in the national service account. The model has no budget or verification for the partner’s side. Extra travel, equipment or coordination would require their own funded service inputs.
4. Check what each side delivered, what residents gained and whether a problem improved. The model records the paired activity. It gives no automatic gain in income, exports or water availability for signing an agreement.

To expand Iraqi delivery, change the public service programme or propose a new service with its own costs. To test a commercial relationship, inspect the customer and payment evidence separately.

## Reproduce the calculations

From the planner directory, choose fresh output directories.

```sh
cargo build --release --locked
target/release/cylinder-plan replay 991487 target/opening-progress
target/release/cylinder-plan explore experiments/sharing.json target/compare-sharing
target/release/cylinder-plan explore experiments/partners.json target/compare-partners
target/release/cylinder-plan explore experiments/partners.json target/partner-accounts --case 4
```

The desktop CSV and Parquet exports and browser downloads contain three new accounts. `progress` records annual payments and indicator counts, `outcomes` contains the underlying time series, and `partnerships` distinguishes commercial programmes from joint service allocations. The two scenario fields are `grid.economy.resident_dividend_share` (a fraction, or null for the study) and `grid.economy.cooperation` (a list of agreements). After building WebAssembly, run `node web/check-experiments.mjs` to compare desktop and browser results.
