# From a place record to a funded service

[Reader and findings](README.md) · [Evidence guide](REGISTER.md) · [Editable assumptions](assumptions.json) · [Annual engine](engine.py) · [Checks](test_engine.py)

This is a deterministic experiment on one part of Iraq’s investment programme. Results are conditional on the stated coefficients. The register covers selected sectors and places. It cannot establish individual plant feasibility, basin water rights or households’ preferences.

## Five questions about potential

Take the industrial programme in Nineveh under central conditions.

| Question | Evidence or calculation |
|---|---|
| What exists? | The [2024 crop report](PRODUCTION.md) estimates 1,393,738 t of wheat, subject to its geographic exclusions. Existing local store capacity and condition are unknown. |
| What could the new technology handle? | By 2051 purchased units have nameplate capacity for 982,458 t a year. This includes units still awaiting commissioning. |
| What can operate? | The programme can operate 615,891 t of capacity after staffing, power, water and repairs. Packing also needs a harvest. |
| What has buyers or funded provision? | Contracts fund the programme. Routes require positive delivered value, available freight and buyers. The model estimates 47,454 t of avoided losses. Gross grain value does not prove that a store could cover its own capital cost. |
| Which arrangement is preferred? | Specify objectives. The reader compares two choices, while the larger search retains all designs on the selected frontier. Neither is an approval rule. |

## Boundaries and interfaces

For each [future](../society/futures.json), [the national model](../choices/) runs the existing chain case over 300 months. It retains ordinary payments, existing institutions, the four PET businesses, inherited salaries, pensions, trade, debt and city obligations. [Annual summaries](../engine/social/anchors.py) preserve monthly farm water service, other withdrawals, general electricity, people, availability, heat, costs and digital service quality. Twelve backdrops support every design under matched external conditions.

| Provider | Use here | Boundary |
|---|---|---|
| [OpenSourceRail](https://github.com/modernecotech/OpenSourceRail) | Existing full Baghdad reference, local workshop hours, commissioning and annual capital | Rail capital is removed from redirectable space. The ratio of annual rail load to full reference load scales an assumed accessibility effect. The programme never buys another network. |
| [EcoCollect](https://github.com/modernecotech/EcoCollect) | [Monthly physical balances and PET shade coefficients](../inputs/physical.py) | Shade electricity avoided is a separate potential annual effect. It creates no cash or extra grid entitlement. Material recovery here is a generic compatible pool. |
| [OpenSourceDataCentre](https://github.com/modernecotech/OpenSourceDataCentre) | [Workload model](../inputs/iraq_workload.py) for 1,000 service seats and national AI quality | 0.14725 GWh per unit-year is checked against the shared calculation. The additional centres are illustrative investment units. Actual sites and connections are unverified. |
| [platform-automation](https://github.com/modernecotech/platform-automation) | [Ordered workers, paired cases and Pareto comparisons](../inputs/ensemble.py) | Shared code checks completeness and identity. It supplies no economic rule or probability. |

[Source revisions](../inputs/snapshots.json) cover all four providers. This study earmarks existing spending and part of existing served load and nonfarm water. Additional project debt is explicit. It reports incremental orders, resources, wage flows and service effects without feeding them back into inherited prices, imports, monthly fiscal accounts, other users' service levels or tax receipts. Lost value from displaced legacy projects and users is unresolved. Never add gross spending or services here to existing GDP or to the [society results](../society/). The retained sovereign debt path is conditional on unresolved baseline financing.

## Orders and obligations

[Opportunity rows](opportunities.csv) describe a divisible unit of investment. Prices, owners, output rates, contract lives and delivery rules are scenario assumptions. Each unit has a capital bill, construction hours, import fraction, land and material requirement. Annual operation includes staff hours, water, electricity and payments for upkeep. Some qualitative dependencies, such as resident agreement and product certification, need evidence outside the calculation.

1. The [pathway order](pathways.json) sets eligibility dates and starting weights. [Preparation](project.py) estimates useful scale from population, sector participation, operating establishment counts, wheat, household electricity and water, climate and selected sites. A 1.7 weight favours a different activity in each illustrative [economic cluster](places.csv). Travel distances and rail shares are assumptions. No plant capacity is presumed available for purchases.
2. Redirectable capital is bounded by inherited investment less the railway commitment. The annual programme allowance is $1,150m before an oil multiplier capped at one. The no-order reference leaves that spending in the existing portfolio. A positive `grant_m` assumes an additional committed outside grant. A $1,350m revolving line covers up to 15% of new bills. Its availability is an assumption, with 4% annual interest and principal due after nine years. See [terms](assumptions.json).
3. Pay debt and arrears first. Any unpaid amounts stay in debt and stop new draws. Retire expired units and release their original disposal deposits. Fund current operation and maintenance before new orders. Shortfalls reduce service and leave a recorded maintenance gap. The next bid can favour retiring cohorts. No automatic replacement is guaranteed.
4. Bids for remaining scale compete for finance, local hours, land, imported equipment and material. Orders use common proportional rationing after local limits. Inputs include an assumed annual $520m purchase import entitlement, 120,000 t of outside materials and 350 ha per million residents of project land. No land market is solved. One lower ratio flags possible pressure in the reader. Several constraints can bind. The gap is repeated unfilled bids, not a one-time bill.
5. A 4% retirement deposit is funded at acquisition. Expenditure plus unused funds must equal allocation plus grants plus new borrowing. Principal flows belong in cash, not twice in project cost. Deposits released at expiry pay disposal with no second budget charge. Eligible recovered tonnes equal retired mass times collection (52%), qualification (60%) and process yield (78%). They replace compatible purchases up to demand. Transfers sum to zero. Residuals include unplaced material. Individual resin grades, transport and treatment costs are not independently priced.
6. Units commissioned the next year operate for their specified number of full years, then expire. Condition here is represented by age, paid upkeep and service availability. Deferred work can interrupt operation but irreversible premature wear remains uncalibrated. Estimated closing upkeep is the full annual rate on remaining stock. Closing debt, outstanding deposits and first renewals by year carry beyond the final date. Renewal assumes the same units and closing prices. It is a prospective cost, with no guaranteed funding. The tail illustrates prompt debt settlement, with arrears due first. Later reinvestment, future operating budgets and ecological trajectories remain open.

## From inputs to outcomes

**People.** A survey-based estimate of employed hours uses the assumed 64% age share, employment ratio, reported work calendar and shares in manufacturing, utilities and construction. An assumed 2.2% of those hours is offered to the programme before a participation choice. Scale by national adult growth, add lagged training and willingness to contribute after care relief, and subtract Baghdad railway workshop commitments locally. Existing services get staff before construction. A training place can add up to 360 hours next year and 93% of the acquired capacity persists. A single pool cannot distinguish every occupation, season or caring responsibility. Low female participation is a care-demand proxy and says nothing about individual preferences.

**Water and energy.** [Basin accounting](physical.py) allocates programme water across two upstream groups and their receiving southern reach in shares of 54%, 33% and 13%. This is an assumed flow diagram, with a 30% protected bypass, 28% returns and 5% set aside for grid operations. The 135 million m³ annual programme pool scales with national service and inflow, bounded by existing nonfarm withdrawals. Bypass plus terminal flow and net consumption reconcile. Treatment from last year supplies reuse up to the assumed 48 million m³ effluent source. Salinity, groundwater, species and real canals need separate observations.

[Dispatch](services.py) caps existing power at the lower of 1,650 GWh times national reliability and available general service. Electricity sales and household hours weight local allocations, with 15% available for sharing. New solar requires maintained units and water. Annual sunlight, January conditions and heat determine seasonal supply. Two seasons carry 39% and 61% of loads. Solar is used locally first. Remaining grid use is reported as redirected service. Care, cultural work and stewardship allow partial manual operation when electricity fails. These annual programmes cannot resolve hourly outage duration.

**Food.** Rainfed wheat scales with inflow as a rainfall proxy. Irrigated wheat scales with average monthly farm water service raised to 0.55, then heat reduces the combined harvest. There is no extra irrigation claim on the programme pool. Workshops, maintenance and digital services support packing and route capacity. Up to 35% of packed grain can sell locally. Three freight groups compete within shares of a 1.25m t dispatch allowance. Each route loses volume with distance and cost. Remote sales must cover the assumed $0.09/t-km haul at $210/t before any incremental grain value is recognised. The loss prevented is 11.7% of sales, a hypothesis to test with operators.

**Distribution.** Annual programme income is $4 per paid hour within actual bills plus the local public and worker share of avoided losses net of incremental freight. Other owners' receipts remain separate. The default share is 42% or 85% in shared automation. These amounts do not establish net household income. Care hours use 660 hours per accessible place, adjusted for travel and metro operation. Up to 4% can support next year's participation before willingness. Care relief measures potential capacity. Secure time requires information about household choice and essential needs.

**Nature, culture and access.** Habitat starts at an assumed 58/100. Harm depends on climate, footprint, protection and downstream depletion. Restoration takes effect with a lag and saturates as damaged area shrinks. National habitat weights use synthetic areas of 0.003 ha per resident plus 70,000 ha in each area with a listed wetland. Ramsar extents are never added across overlapping governorates. Cultural condition starts at 64/100 and changes with assumed decay, participation and visitor pressure. Access blends inherited national service, household grid hours, piped water and metro availability. Repair, care, solar, reuse, digital services and shade can close part of the gap. Access and culture use census weights. None of these indices is a measured share of residents, a valuation of nature or an assessment of a person's worth.

## How to run another experiment

Run from `national` with Python 3.13 and [two numerical dependencies](requirements.txt). Select any [area](places.csv). The default displays Baghdad in the combined central case. `--area` changes the local result displayed. Add `--only` to direct all new orders to that place. The national accounts and other places remain present.

```sh
python3 -m pip install -r atlas/requirements.txt
python3 -B -m atlas --path hold --area "Dhi Qar" --only --change '{"starts":{"conserve":2027},"budget_m":40}'
python3 -B -m atlas --path industry --change '{"start":2030,"first":2034,"second":2040,"end":2047,"discount":[0,0.04]}'
python3 -B -m atlas --path combined --change '{"budget_path":{"2031":0,"2034":1600},"technologies":{"food":{"life":9,"power_gwh":0.36}}}' --trace freeze.json
python3 -B -m atlas --design worker-187 --change '{"ownership":0.7,"participation":0.55}' --drivers '{"inflow":[[2027,1],[2030,0.5]]}'
```

A budget path holds the last specified level. National drivers use the parent [driver conventions](../drivers.py). Start, phase ends and closing year can move within the 2027-2051 monthly input coverage. Shorter experiments begin with no new programme assets or project debt. They inherit the national state for their opening year. Use a new filename for each trace.

- The trace carries the resolved plan, dates, terms, external drivers, railway identity and end results. Each year contains cumulative local outcomes, annual transactions, national totals, available and used hours, resource fractions and each project's bids, purchases, installed, operating and retired units. After the horizon, `after` contains each first renewal, settlement, interest and deposit release. Time gaps longer than 100 years use sparse due dates and interval interest.
- Monetary fields ending in `_m` use constant USD million. `_mm3` means million m³, `_t` tonnes, `_h` hours, `_ha` hectares and `_gwh` GWh. Annual entries under `annual` accumulate into the same fields under `local`. Other local outcomes are year-end levels or that year's output. `floor_pct` is the lowest local access over all elapsed years. `min_access_pct` in the search is the minimum national 2051 score across futures.
- `pv_<rate>_m` discounts bills including disposal deposits and current upkeep to the opening year. `tail_<rate>_m` is the next replacement cycle on surviving stock. Loan service is reported separately. Physical and cultural outcomes are never discounted. Additional future operations are excluded.

## Search and reproduction

The [design mapper](design.py) translates each of the [3,072 saved institutional choices](../society/designs.json) into orders. Within each of eight institutional families, design number modulo six rotates among restoration, industry, knowledge, automation, combined and conservation sequences. Each gets 64 designs per family. Rollout adjusts starting dates. Capital mix, ownership, geography, technology and willingness affect delivery. Green investment, care, access, local supply and maintenance affect relative weights. The identifiers alone never count towards the uniqueness test. The two additional public references are no orders and maintenance. Neither enters the five-axis search.

[Campaign code](campaign.py) evaluates 256 designs at a time. It preserves failed cases with a reason, requires every design-future pair and refuses to rank incompletely evaluated designs. The [results](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/atlas/results.parquet) include each run’s final national outcomes and cumulative transactions. Each row key is the source hash in the [receipt](receipt.json) plus design and future. Single replays tolerate a last-place floating-point difference of 0.00001 in the stored units. The fixed sample seed applies to generating designs. Operation is deterministic.

The frontier maximises `min_access_pct`, `mean_food_t`, `mean_habitat_pct` and `mean_culture_pct`, and minimises `max_cost_m`, the worst across futures of the 3% discounted cost plus next renewal. For optional weights each selected axis is oriented and scaled from its sample minimum to maximum. The weighted mean retains tied leaders. Changing the search set can change this scale. See [other distribution and water outcomes](comparison.csv) before interpreting a rank.

```sh
python3 -B -m unittest discover -s atlas -t .
python3 -B -m atlas.evidence --check
python3 -B -m atlas.public --check
python3 -B -m atlas.explore --check
python3 -B -m atlas.contrasts --check
python3 -B -m atlas.campaign --jobs 2 --check
python3 -B -m atlas --design worker-134 --area Nineveh --future compound --verify
python3 -B -m atlas.receipt --check
```

For an intentional release update remove `--check` from the builders, regenerate [the print brief](brief.py) before the receipt and review all prose against the new tables. Printing uses `python3 -B -m atlas.brief`, ReportLab 4.5.1 and the Carlito and Liberation Serif fonts in `/usr/share/fonts/truetype`. These are optional for replay. The receipt binds the PDF bytes but cannot test the narrative. The browser uses frozen results and [the national map](../inputs/) at census-group resolution. No geographic interpolation or parcel precision is implied.
