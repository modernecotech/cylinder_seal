# Design a national plan

[Open the planner](https://modernecotech.github.io/cylinder_seal/#open-plans) and choose **What would you change in Iraq?** Each case settles the full population from 2027 to 2050. The national accounts cover all 18 reporting areas. They cannot verify individual access, quality or satisfaction.

## International competition

Open [Fashion & beauty](https://modernecotech.github.io/cylinder_seal/#world-standards) after **Reset**. **Run automated factories** uses factory case 22. **Compare 24 choices** varies assumed or pending tests, conventional or automated equipment, 45% or 80% use and foreign price declines of 0%, 1% or 2% per year. Try **Would faster machines or cheaper freight change the result?** for a separate 12-way comparison. Its combined button applies equipment case 6. That study replaces the six designs. The unmodified starting case is included separately in each comparison. Choose a case to reopen it, then visit **Industry & AI → Fashion & beauty** to see its individual products.

Both studies split an existing market. Each run processes all 18 areas and 288 months. The download adds a `world_trials` ledger with bids, hypothetical tests, plant capacity, sales and any documented receipts. Use `world.enabled` under `economy` to activate it in a custom grid. [Read the investment and testing plan](WORLD_STANDARDS.md) and [check every table](WORLD_LEDGER.md).

## Tourism and new industries

[Open Destinations](https://modernecotech.github.io/cylinder_seal/#visitors) for the nine circuits. **Run Build and train** applies higher visitor priority, the original visitor market and room quote, and ten proposals with opening mentors and cost improvements. It preserves unrelated settings. Starting from **Reset** reproduces case 22 in [the annual tables](TOURISM_LEDGER.md). Open [Diaspora & skills](https://modernecotech.github.io/cylinder_seal/#diaspora) to turn mentors and cost improvements on and off independently. A sector’s opening mentors represent potential capacity. Verified trainers and partner fees need separate evidence.

For the whole experiment open [Compare plans](https://modernecotech.github.io/cylinder_seal/#open-plans), choose **Tourism and new industries** and **Compare combinations**. Select a measure to see changes in net visitor FX, collected sales, room capacity or resident provision. The opening case plus 64 combinations vary six assumptions independently. Market access changes the common pool, never the count of distinct customers. Each case uses the complete national settlement.

| Input within the economy | Two values used |
| --- | --- |
| `visitor_priority` | 2% or 6% priority within remaining export funds |
| `portfolio.market_factors` for Tourism & hospitality | Opening buyer budget or 60% more |
| `portfolio.room_cost_change` | Opening quotation or 50% more |
| `portfolio.visitor_rescheduling` | Move none or 25% of eligible peak demand to quieter dates, excluding the marshes and pilgrimage |
| `portfolio.sectors` | No opening mentors or the proposed 1,560 across ten industries |
| `portfolio.offers` | No additional learning or 250–350 basis points of annual cost improvement after market entry |

New offers accept an optional `annual_cost_gain` fraction, default zero. Only the years after the offer’s first market year receive the extra cost change. This is a commercial assumption. A gain cannot create training places, buyers, orders or a commissioned workshop on its own. The other model inputs still determine those results. [Read the delivery plan and limitations](TOURISM.md).

Run these commands in `planner/` with the Rust, Wasm and Node tools described in the [planner guide](README.md).

```sh
cargo build --locked --release
bash web/build.sh
target/release/cylinder-plan explore experiments/horizons.json target/horizons
target/release/cylinder-plan explore target/horizons/experiment.json target/horizons-22 --case 22
node web/tourism-report.mjs
node web/check-experiments.mjs
```

The generator uses the Rust solver compiled to WebAssembly. The check independently replays the cases with the desktop application, compares their results and rejects stale published tables. It never uses the published report as an input to the model.

## Questions to try

**Can people travel without buying a car?** In [public transport](https://modernecotech.github.io/cylinder_seal/#public-transport), keep Iraqi bids enabled and set annual train-km per route-km to zero. Compare operating costs and capacity against the original timetable. Restore the baseline and change only the equipment sourcing. Check how much foreign currency goes into components even when vehicles are assembled in Iraq. [Read both comparisons](PROGRESS.md#public-transport-and-local-manufacturing).

**What would a railway in every city change?** Open [City networks](https://modernecotech.github.io/cylinder_seal/#city-networks) and choose **Try the 139-city plan**. The first proposal is case 29 in the 80-way experiment. **Test a denser timetable and more investment** selects case 79. Enter trip lengths, occupancy, fares, times and comparable injury rates to test the effect on residents. Compare 32 ways to combine track, local operation, computing and material recovery. The separate 80-way experiment varies service and investment with city construction enabled throughout. The [network guide](NETWORKS.md) includes the results, input files and reproduction commands.

**Which imported goods could Iraq make locally?** Open [Import replacement](https://modernecotech.github.io/cylinder_seal/#import-replacement). Use **Finished goods** to test a supplier’s delivered share and foreign costs against the 2024 basket. Use **Rail and car imports** for the cost of providing a different way to travel. These two tests hold the basket fixed. **National trade** settles the whole economy again. Choose **Compare all 32 combinations** to see how bids for household goods, machinery, equipment for services, factory inputs and business inputs interact. [Read the sources and results](IMPORTS.md).

**When can families get more?** In [additional orders](https://modernecotech.github.io/cylinder_seal/#family-orders), enter 100,000 IQD per resident per month and then zero. Check the requested, fulfilled and unmet amounts from 2027 onward. Restore the demand estimate to compare with the original plan.

**How much growth reaches people?** Use **Sharing the surplus** to test six allocations against the starting rule. Compare shared real IQD, total purchases, investment, funding and shortfalls. **International cooperation** separates commercial outreach from reciprocal public services. See the [national progress guide](PROGRESS.md) for the mechanics and results.

**What helps families when water or credit is scarce?** Select **Food, education & national investment**. Cross two choices each for river inflows, the food budget weight, learning services, monthly digital IQD for optional purchases, border delays, equipment financing and investment in automation. The [seven-way experiment](experiments/connected.json) tests 128 combinations and the unchanged starting case. Each of the seven choices can be edited or removed.

With the starting assumptions supplied here, all 128 combinations deliver the basic national order in every month. Shortfalls in wider provision range from 130 to 270 months out of 288. Check which services are missing before selecting a policy. The national basic test cannot establish local access.

**Can a new industry reach customers?** Select **Build a creative industry**. The [creative experiment](experiments/creative.json) adds a digital design industry and an overseas museum licensing offer. Eight cases test the availability of opening mentors alongside separate decisions to provide public theatre and sell exhibition tickets to households. Open case 8 and look under **Propose a new product or service** for the three accounts. Compare case 6 with no opening mentors. Even with the same market opportunity, this new industry cannot deliver if nobody can train the specialists. The scenario assumes the opening mentors are available without drawing down another industry. There is no assumed marketing effect from local attendance.

The licence represents one digital access pass sold overseas. At the proposed $60 price, case 8 requires about 13.14 million paid passes in 2050. The first sales appear in 2035. By 2050 the line reports $788.27 million of receipts and $704.43 million of net FX. Case 6 still incurs costs, with zero sales and a $17.70 million net FX outflow in 2050. These are consequences of a hypothetical $2 billion buyer pool and two different starting workforces. The public evidence register has no verified orders for these passes.

**Could lower construction costs and more local culture improve daily life?** Select **Homes, culture & travel**. Compare combinations of the cost of a serviced home, the weight of cultural activities in public procurement and the potential overseas visitor market. The [editable experiment](experiments/everyday.json) supplies eight combinations plus the starting case.

**Would attracting more visitors be enough?** Select **Tourism demand & investment**. The [visitor experiment](experiments/visitors.json) crosses three buyer budgets and five investment priorities. Each priority is a first claim for visitor routes on the remaining expansion budget after the early factory allocation. Unused funds return to the common ranking. It is possible to win other investment even at zero priority.

Choose **Compare combinations**. The starting row holds all current settings, including any economic stress already applied. Each starting question selects a measure for its chart. Change the measure to see household spending, the common order, housing, HDI, imports, reserves or other outcomes. The chart centres each measure on its starting value. Cases with a shortfall remain visible. A rejected case carries an error.

Select **Open** on a row to recalculate all accounts for those choices. The overview opens with those choices. Return to **Compare plans** to see the selected row and the original comparison. Changing the settings clears the old comparison. **Reset** returns to the original plan. Unsaved proposals will be cleared.

### What changed in the visitor test?

The following rows use the opening plan and vary only the fields shown. Figures use 2024 prices. Each represents an assumption about a possible economy.

| Visitor buyer budget | Visitor priority | 2050 trips | Service exports | All non-crude receipts | Annual purchases per person | Wider gap months over 2027–2050 |
|---|---:|---:|---:|---:|---:|---:|
| 10% of opening assumption | 2% | 23.48m | $891.16bn | $1,532.28bn | $79,438 | 130 |
| Opening assumption | 2% | 30.68m | $879.16bn | $1,514.13bn | $79,629 | 130 |
| Twice opening assumption | 2% | 30.68m | $879.16bn | $1,514.13bn | $79,629 | 130 |
| Opening assumption | 4% | 39.79m | $883.77bn | $1,503.20bn | $79,942 | 130 |

Doubling the hypothetical buyer pool alone leaves the trips unchanged. More investment priority increases trips in this case. It also redirects resources that could have funded other products. Service exports include other industries, and all non-crude receipts already include services. Check the visitor routes, product bids, new capacity, staffing gaps and net FX before interpreting sales. The test does not identify a preferred allocation or establish a forecast.

## Combine your own choices

Select an area and an assumption, then enter values separated by commas. Use fractions for shares and true or false for switches. Add another assumption to cross it with every previous value. Four values for each of three fields give 64 cases plus the starting run. The same policy number can describe different experiments. Keep the input file with the result.

| National question | Controls to vary | Check the consequences |
|---|---|---|
| What can families obtain without work? | Choice allowance, protected budget, housing cost, service orders, earnings replacement | Basic and wider gaps, shortages, household deliveries and unpaid claims |
| What do people want to buy? | Relative weights for the ten household needs, new offers, spending from savings | Category sales, import substitution, optional orders and new tooling |
| Can public services work differently? | Public priorities, sharing facilities, training, care recruitment and new services | Cost, delivery units, energy, materials, paid time and voluntary time |
| Which economic opportunities fit Iraq? | New goods and services, individual buyer pools, tourism, local processing, transit and supplier support | Offers, investment, training, commissioned assets, collected receipts and net FX |
| What happens if a resource runs short? | Power and water, imports, borrowing, population and workforce availability | Equipment bills, foregone output, housing, arrears and remaining reserves |

Use **Additional choices in JSON** to combine the visible controls with structured alternatives such as complete portfolios. Enter the `axes` object described below. The browser preserves these choices when you reopen a comparison. Unused blank controls are ignored.

The controls also expose other numeric and Boolean grid fields. More complex alternatives, including portfolios, arrays and ownership or procurement choices, can be specified in an experiment file. The original 1,048,576 policy tests remain available under **Stress-test the selected economy**. That search holds the new assumptions fixed and tests the established policy and stress combinations. Neither test exhausts the choices a country could make.

## Propose an activity

Open **Propose a new product or service**. Each addition changes the selected national plan and can be removed. Figures supplied here are assumptions. The [customer evidence register](EVIDENCE.md) remains separate.

### Goods and services for Iraqi households

Assign the offer to the household need it serves, a launch year, a constant USD price per unit and a relative interest weight. Within that category, existing choices have weight one. If two new offers have weights one and two, the three shares are one quarter, one quarter and one half. The household model rebalances discretionary preferences across categories as offers open. It keeps the protected order and essential minima separate.

The monthly `household_sales` account attributes optional purchases, local wallet payments and imported alternatives in millions of USD. It reports domestic unit equivalents and the part of existing digital IQD issue associated with optional domestic purchases. These entries are already included in `household_deliveries`. The unit price translates settled spending into units. There is no firm-specific price elasticity or new dedicated plant in this route. Availability and investment respond at the parent category level.

### Public services for residents

Give the service a name, family, unit and per-unit requirements for paid time, voluntary time, power, water, materials, equipment, upkeep, useful life and possible automation. Existing service procurement prices these commitments. For general services each activity starts with equal weight. Family multipliers rebalance this funding. Care retains its needs calculation, and ecology has a separate share of funds after care. New service families use the general allocation and the existing default administrative task unless their family has a specific task mapping.

Read `public_services` to compare orders with actual modelled deliveries, imported content and operating requirements. A service can draw resources away from other purposes. A new name carries no automatic improvement in HDI.

### Commercial goods and services for overseas buyers

Choose an industry to identify the relevant specialist training and infrastructure. Supply a first market year, construction lead time, unit price, competing price, capital per annual unit, direct imported share, hypothetical 2050 market in billions of USD, reachable fraction and renewal fraction. Use distinct incremental markets. The model cannot detect overlapping buyer budgets across arbitrary new business names.

The commercial solver calculates bids and competitive success, purchases capacity, commissions it after construction, and checks staff, infrastructure and dispatch. New businesses use the general commercial support and cost rules, without a bespoke supplier or learning advantage. They can show zero delivery. The new rows appear in production, trade, skills and buyer evidence. An installation whose lead time leaves no delivery year in the simulation has no within-period forward bid.

## Match household choices with local production

Open [Make in Iraq](https://modernecotech.github.io/cylinder_seal/#import-replacement) and choose **Compare 48 choices**. Every combination runs the same expanded city timetable. Test household priority, fleet demand, responses to road travel, later investment and raw input shares. [The annual accounts](LOCAL_LEDGER.md) give the selected comparisons and track costs through 2050. Case numbers are specific to [this experiment](experiments/local.json).

## Save, reproduce and extend

Use **Save experiment** for the inputs or **Save comparison** for the inputs plus results. Loading either file in the browser recalculates it locally. A saved file includes any private evidence in its starting grid. Keep the file private when required.

From the planner directory, run the native Rust commands below. Choose fresh output directories.

```sh
cargo build --locked --release
target/release/cylinder-plan explore experiments/local.json target/local-choices
target/release/cylinder-plan explore target/local-choices/experiment.json target/local-case --case 47
target/release/cylinder-plan explore experiments/sourcing.json target/sourcing
target/release/cylinder-plan explore experiments/connected.json target/connected
target/release/cylinder-plan explore experiments/creative.json target/creative
target/release/cylinder-plan explore experiments/everyday.json target/households
target/release/cylinder-plan explore experiments/visitors.json target/visitors
target/release/cylinder-plan explore target/visitors/experiment.json target/case-9 --case 9
```

The native comparison streams one result per line to `comparison.jsonl` and saves the full `experiment.json`. Replaying a case exports the complete CSV and Parquet accounts and geographic layer. Use `--grid` to supply a different starting grid. The browser and command line use the same Rust selection and settlement functions.

An experiment specifies an optional `plan`, an optional full `grid` and a required `axes` object. Each key is a JSON Pointer into the starting document, such as `/plan`, `/grid/economy/industry/line_bn` or `/grid/economy/population_targets_m/2`. Each value is a list of alternatives. Supply an existing parent object as a whole to test a new map key. Use multiple complete portfolio objects to test coordinated changes as a single decision. Overlapping pointers are rejected. Case zero is the baseline. Subsequent cases follow sorted field names, with the last field varying fastest.

The `grid.economy.portfolio` object accepts these inputs.

| Field | Contents |
|---|---|
| `automation_investment_share` | Fraction of growth capital offered to automation, including zero. This replaces the original 45% allocation and the early minimum in `technology_share`. Actual purchases depend on bids, resources and available finance. Leave it unset to reproduce the study. |
| `household_weights` | Optional end-basket weights by existing household category, relative to the selected shares |
| `service_weights`, `ecology_share` | Relative weights by general service family, and the ecological share after care |
| `market_factors` | Buyer budget multipliers by eligible commercial product, including the parent tourism line |
| `household_offers` | Array with `name`, `category`, `unit`, `price_usd`, `first_year`, `weight` |
| `services` | Array with `id`, `family`, `title`, `unit`, `paid_h`, `volunteer_h`, `power_kwh`, `water_l`, `material_kg`, `capital_usd`, `maintenance_usd`, `life_y`, `automation` |
| `offers` | Array with `name`, `industry`, `service` (Boolean), `first_market_year`, `build_years`, `price_usd`, `rival_usd`, `capital_per_unit_usd`, `imported_share`, `market_bn`, `reach`, `renewal` |
| `sectors` | Additional industry profiles with `name`, existing automation `task`, existing site `network`, `units_per_bn`, `specialists_per_bn` and `opening_mentors`. The training calculation applies the specialist participation share to this opening workforce. Avoid assigning the same workforce twice. |

The number of combinations follows the supplied values. Large comparisons take proportionally more time. The browser keeps all comparison rows in memory. The native command streams results in batches. Both use the 2027–2050 national calendar and existing resource, service and settlement equations. Entirely new processes beyond those equations require corresponding model changes.
