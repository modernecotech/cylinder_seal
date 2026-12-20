# Cylinder Seal national planner

**Who this is for**

Analysts and developers who want to change assumptions, inspect settlement or reproduce a national result. The current planner runs the same Rust calculation locally on desktop and in the browser through WebAssembly. Both versions work without Python, a database server or an application server.

**Start here**

- [Run the planner](https://modernecotech.github.io/cylinder_seal/) and [read the public guide](../GUIDE.md) for the six stages of an order, the glossary and the guided tours. **Simple view** and **Full model** use the same accounts.
- [Plan the first five years](https://modernecotech.github.io/cylinder_seal/opening/) and [audit ten financing cases](opening/README.md). Separate signed invoices, possible changes in investment and emergency borrowing.
- [Test basic orders during a disruption](DECISIONS.md#protect-basic-orders) under the same shocks and [check historical water and clinic records](GOVERNMENT.md#check-local-service-and-funding-records).
- [Test sixteen immediate responses](DECISIONS.md) to shortages, compare trade-offs, and inspect the register for dated service orders, household standards, funding and local results. Run `target/release/cylinder-plan decide decisions.json` to reproduce the comparison.
- [Follow the government roadmap](https://modernecotech.github.io/cylinder_seal/#government), [read the source review](GOVERNMENT.md) and [inspect coverage](coverage.csv). The annual schedules cover the [ambitious](delivery-991487.csv) and [reference](delivery-991456.csv) plans. The CSV rounds for display. Save results for underlying precision.
- [Compare choices](#design-a-national-plan), [inspect the national comparison](#national-comparison) or [run the local checks](#run-the-local-checks). The public plan covers Iraq month by month from 2027 through 2050.
- Use **What changed between plans?** to compare the two presets on the same inputs and year. This replays the other policy in a separate WebAssembly instance. If the current policy is custom, both presets run against the edited inputs.
- [Change one assumption](https://modernecotech.github.io/cylinder_seal/#change-one) replays all 288 months after a single change. Public links include only an allowed preset, test key and year. Keep uploaded registers private.

Read [the editorial guide](../EDITORIAL.md) and run the [first-time visitor checks](VISITOR_TEST.md) alongside the offline and publication browser tests.

Read the [visitor strategy and proposed industries](TOURISM.md), [annual accounts](TOURISM_LEDGER.md) and [reproduction guide](EXPERIMENTS.md#tourism-and-new-industries). The opening case stays comparable with previous runs. **Run Build and train** applies a combined programme to your existing plan.

[Fashion & beauty](https://modernecotech.github.io/cylinder_seal/#world-standards) compares six proposals with leading suppliers in the UK market. Inspect the [industrial plan and evidence](WORLD_STANDARDS.md) and [36 choices with annual results](WORLD_LEDGER.md). The proposal is opt-in. The opening plan keeps its two broad markets.

Use **Topics** to search all 36 sections. Switch short lists with the labelled buttons. Select a longer list’s current choice to search by name, or step through it with the arrows. Headcounts and quantities such as visitor trips display as whole numbers. Prices, rates and ratios keep useful precision. The complete JSON download retains source values. The plan and reporting year stay with you as you move through the results. **Assumptions** changes the starting conditions. **Save results** downloads the current accounts and inputs. An ordinary link opens a topic or tour step with the opening inputs on a new device.

The shared Rust engine is the calculation reference for new planner results. The Python [national research study](../national/README.md) supplies the independent historical comparison. Both builds calculate the whole country from inputs, including new policy combinations. The test data stay outside the solver. Agreement tests implementation. It cannot establish the availability of customers, infrastructure or local services.

[Open the infrastructure map](https://modernecotech.github.io/cylinder_seal/#infrastructure) and [read the calculation guide](INFRASTRUCTURE.md). Follow people, industry, society and the environment across all 18 reporting areas. Choose an area for 24 annual readings. Where the model has only national totals, try the separate equal-share comparison.

[Explore Iraq’s city networks](https://modernecotech.github.io/cylinder_seal/#city-networks) and [read the national comparison](NETWORKS.md). Follow construction, rail service, household travel costs, data centres, recycling and automation across industries. The [32 network choices](experiments/networks.json) and [80 service and investment choices](experiments/rail_delivery.json) share the same national accounts.

## National progress and resident benefits

[Explore the national scorecard](https://modernecotech.github.io/cylinder_seal/#national-growth) to compare the selected year with 2027 or the previous year. Switch both sets of headline amounts between per resident and all Iraq. [Trace the basic order](https://modernecotech.github.io/cylinder_seal/#package-detail) alongside direct provision and [test an inflation-linked allowance](https://modernecotech.github.io/cylinder_seal/#change-one?plan=ambitious&case=choice-high&year=2050). [Inspect current needs](https://modernecotech.github.io/cylinder_seal/#current-needs) for housing, water and the services ordered in each year. The cash dividend depends on separate operating surplus. [Change the sharing rule](https://modernecotech.github.io/cylinder_seal/#resident-gains) or [pair public services with another country](https://modernecotech.github.io/cylinder_seal/#international). The [measurement guide](PROGRESS.md) gives all indicators, the distribution and cooperation rules, counterexamples and reproduction commands. Physical access and lived experience need additional evidence.

[Run Make in Iraq](https://modernecotech.github.io/cylinder_seal/#import-replacement). Connect household priority, rail use, trucks, tractors and implements to paid domestic orders and the national FX account. The [local supply plan](LOCAL_SUPPLY.md) explains the 2025 import bill, provisional first half of 2026 and [48 policy alternatives](LOCAL_LEDGER.md). The [fixed-basket tests](IMPORTS.md) cover 45 product families separately.

## Design a national plan

[Open the scenario builder](https://modernecotech.github.io/cylinder_seal/#open-plans). Choose your own assumptions about households, services, food, water, culture, skills, mobility, industry, business, technology, trade, finance and population. Enter several alternatives per assumption to compare every combination. A policy number is only one part of the specification. Each new proposal competes for existing resources. Test a new local business, public service or export and check its sales or deliveries.

The [guide to national experiments](EXPERIMENTS.md) covers the controls, chart and accounts. The [seven-way national experiment](experiments/connected.json), [creative industry experiment](experiments/creative.json), [homes and culture experiment](experiments/everyday.json) and [tourism investment experiment](experiments/visitors.json) are reproducible starting points. The original million-case search varies a defined set of policies and service stresses within whichever economy you build.

## Reading the national views

**Ambitious plan 991487** opens with five expansion policies. **Reference plan 991456** switches those off, preserving the service and credit choices. The interface keeps the proposed resident guarantee separate from estimated spending, assumed overseas demand and documented customer collections. [How to add buyers and power projects](EVIDENCE.md).

The following results hold the opening plan’s policy settings fixed. Each row shows 2050. The lower and higher paths shift the central population anchors by 10% in either direction. The last row requires funded power packages at the central population. It is an evidence stress with an empty project register. Assumed demand remains in all four simulations.

| Plan 991487 sensitivity | Residents | Household purchases | Per resident | Non-crude receipts | Homes missing | Wider gaps |
|---|---:|---:|---:|---:|---:|---:|
| Lower population | 64.74m | $6,340bn | $97,932 | $1,699.16bn | 0 | 0 months |
| Central population | 71.93m | $5,728bn | $79,629 | $1,514.13bn | 0 | 0 months |
| Higher population | 79.12m | $3,211bn | $40,587 | $953.78bn | 0 | 0 months |
| Named power projects required | 71.93m | $202bn | $2,804 | $1.36bn | 6,734,508 | 12 months |

The central path assumes 158.68 GW of operating capacity at new stations by 2050. The power test shows the exposure of these results to construction assumptions. A zero in the evidence register describes the supplied records. It says nothing about how many plants or customers exist in Iraq. Read the [assumptions and limitations](EVIDENCE.md) before interpreting any path.

## National comparison

**Historical replication.** The tables from here to [Run the local checks](#run-the-local-checks) reproduce the independent study. To follow them, set `replicate_study` to `true` and `transit` to `[]` under `economy` in **All national inputs and service assumptions**. This restores the earlier order timing and service catalogue. Plan numbers identify policy switches and can be used with either set of inputs. The [current results](PROGRESS.md) use direct monthly matching and commissioned rail services. The million-case search uses the current inputs by default.

Plan **991487** uses the shared terminal, local supplier support, locally managed technology, visitor expansion and the higher mature dividend share. Compare these whole-country results before interpreting the million-case search. The last row covers 2027–2050. All other rows refer to 2050. Money is in constant 2024 US dollars except where IQD is specified.

| Measure | National study | Rust planner |
|---|---:|---:|
| Residents | 71.93 million | 71.93 million |
| Household purchases | $5,464bn | $5,464bn |
| Investment | $4,728bn | $4,728bn |
| Non-crude receipts | $1,516bn | $1,516bn |
| Closing foreign reserves | $2,953bn | $2,953bn |
| December dividend per resident | 2,395,530 IQD | 2,395,530 IQD |
| Months with wider gaps in provision | 131 | 131 |

The national check compares twelve measures in every year of all 32 configurations. **9,216 of 9,216 values agree**. The wider provision count agrees in 768 of 768 plan-years. On the opening plan, all 13,824 selected monthly values agree across 288 months, including payroll, investment, foreign reserves, issuance, retirement and distribution.

**46 of 51 ledgers match in full.** Another 4 have the expected shape and differing values. One instruction ledger has missing records. This release accepts the five [documented differences](record-differences.csv). The strict comparison still requires all 51 ledgers to match. The generated `target/national-check.md` reports the first differing year for each account. Three matching ledgers are empty in this run. They cover unpaid claims, post-2050 grid repayments and household processor orders.

### How does local operation change the need for paid work?

In [Assumptions](https://modernecotech.github.io/cylinder_seal/#assumptions), select **Reset** and apply the two historical settings above. Change **AI and robotics** to **Import complete systems** and select **Recalculate**. Open **Assumptions** again and change **Private shifts** to **Offer additional voluntary shifts** and recalculate. The second change keeps plan 991483 and changes its workforce assumption. The default machine-tool strategy stays in place throughout.

| 2050 scenario | Private workload staffed | Paid FTE | Household purchases | Non-crude receipts | Care needs served | Months with wider gaps in 2050 |
|---|---:|---:|---:|---:|---:|---:|
| Iraqi operation and support | 100.00% | 13.12m | $5,464bn | $1,516bn | 100.00% | 0 |
| Imported systems | 85.26% | 17.94m | $4,389bn | $1,241bn | 100.00% | 0 |
| Imported systems with voluntary shifts | 100.00% | 20.01m | $5,222bn | $1,468bn | 99.61% | 12 |

All three cases clear the financial basic order in all 288 months. The broader test also checks services and housing. With extra shifts, more people supply private production and fewer paid hours remain for care. The model reports a small care shortage in each month of 2050. These are national scenario totals. They cannot establish local access, personal willingness or actual free time.

The [study’s conventional employment path](../national/model.py) grows inherited jobs by 1.3% a year, subject to participation, and includes changes from projects. The default uses this path for shift availability. With `flexible_shifts` enabled, employers can offer real vacancies to the larger pool of willing participants. A person’s available hours can be used once. The model keeps public commitments and recalculates how much private work the installed machines can complete with the available shifts. Unfilled orders inform the next equipment bid. They generate no receipts or digital IQD.

In the import case, `foreign_system_lot_m` reserves part of the machinery invoice after dedicated Iraqi component contracts. The year-end award also has to fit within payments for finished imports. The reservation and the final invoice refer to the same budget. In the local case, Iraqi control requires funded design work and available suppliers. The technology return in the household statement is part of income already paid. Only the common dividend enters the shared cash amount.

### Which accounts still need work?

| Reference ledger | Study records | Rust records | Missing fields | Difference |
|---|---:|---:|---:|---|
| `trade` | 1,800 | 1,800 | 0 | The study allocates a fraction of a cent of opening capital to logistics. This switches on three commercial support settings in 2028 and 2029. Rust has no funded fleet in those years. |
| `programme_annual` | 24 | 24 | 0 | The study ranks the largest cash gap even when it is below 0.000000001 IQD. Rust leaves the group blank if no month has a material shortfall. |
| `programme_monthly` | 288 | 288 | 0 | Remaining care hours differ by less than 0.000001 hour when subtracting delivered hours from national need. |
| `programme_transactions` | 25,391 | 25,343 | 0 | The opening freight residual produces 24 owner reservations and 24 subsequent distributions in the study. Together these instructions represent less than 0.0001 IQD. |
| `programme_gateway_skills` | 1,728 | 1,728 | 0 | Rounding affects the saved fraction, course fees, enrolments and completions. The largest enrolment difference is below one billionth of a place. |

[Inspect every difference in the national comparison](record-differences.csv). Across 1,578,572 fields on records with matching identities, 105 values differ at the study precision. The other 48 lines in the file are instructions found only in the study. The reservation and later distribution describe the same money, about 0.0000132 IQD. The CSV reports those amounts in millions of IQD. A blank Rust amount means there is no corresponding instruction.

All 25,343 shared instructions agree by month, identity, payer, recipient, currency and amount at the study precision. Both models record 792 processor invoices. The audit retains the original row order and column fingerprints, so a rounding difference can fail a ledger even when the annual measures agree.

Use `instructions.csv` to inspect authorisations, including unused lines. Use `transactions.csv` for actual cash movements. The cash journal separates overseas marketing from other export costs and shows both legs of the exporter’s payroll exchange. The two files describe the same settlement. Adding them would count payments twice.

The transition mutual reserves its assessment when evaluating investment bids. It collects only what firms can pay after payroll, committed costs and protected reserves. The fund can pay claims from that contribution and its opening balance. An unpaid balance carries forward as a claim and prevents a new discretionary dividend. To inspect a shortfall, remove equipment credit and compare `opening_claim_m`, `available_m`, `contribution_m`, `paid_m` and `outstanding_m` in `transition_support.csv`.

The native replay includes two optional financing and sourcing accounts. Both have zero records in the reference run. Tests activate both policies across Iraq, including a case with a higher share of imported inputs and a case with no exports or loans.

* `grid_finance` splits funded grid awards between a grant and an amortising loan. The annual request and both credit lines are in millions of constant 2024 USD. Principal and interest start the year after the draw. `grid_runoff` carries the remaining vintages through the last payment beyond 2050. A new award cannot spend an unused commitment twice. In the no-loans stress, a mixed grant and loan offer loses its required co-financing. A fully grant-funded offer remains eligible.
* `input_plants` describes already funded facilities by material, opening date, life, available lots, accepted yield, returns and costs. `input_orders` reports demand, imports, accepted local deliveries and outstanding orders in all 18 areas. The current tender covers domestic inputs with no further FX bill. A supplier requiring imports or foreign profit payments must wait for a separate funding route. Geographic allocations use population shares and do not verify physical delivery to particular residents.

### What the opening year establishes

The opening trade book compares 72 offers with their rivals using the catalogue, workshop and venture prices. None of the new lines has paid sales in 2026. Construction matches the study through 2050. Consumption matches through 2050. The household statements and resident provision records also agree through 2050. The downloads leave a cell blank when a measure does not apply. For example, only housing sites have a housing pipeline.

* The integrated Rust replay calculates all 576 monthly comparisons for 2027 from the catalogue. The January machinery bill is $6,659.12m. Closing FX is $40,584.87m. The industrial credit draw funds equipment and contributes nothing to distributable surplus.
* The twelve dedicated equipment offers total $3,918.93m in paid investment. They release no work in the purchase year. The opening-year comparison also covers all 2,700 fields in the dedicated automation, worker, provision and physical order records.
* The January basic order is 208,696 IQD per resident. The separate allowance for eligible care expenses is excluded from this amount. The first resident dividend is reserved in August and paid in September. A paid order alone leaves physical access unverified.

A further 5,715 opening fields agree across housing and other construction, expenditure by category, prices, cultural activities, material exposures, processing plants, attainment and the foreign account. The full ledger check covers additional columns beyond the 48 selected monthly measures.

### How to read the annual accounts

Use `programme_annual` to check programme payments, investment, water, services, household coverage and outstanding digital IQD. Its 24 rows each combine 12 monthly settlements. Add annual payments across years, but take balances from the end of the period. For example, the change in outstanding IQD is the year’s issuance less retirement. Construction water is already included in the machinery and grid meter.

The programme statement implements 262 of 262 fields. The monthly statement implements 504 of 504 fields. A year without a material cash gap leaves the worst affected group blank. Local access remains unknown even when every basic payment clears.

For service equipment, the planner matches each month’s Iraqi deliveries to the contracts fulfilled that month. It tracks extra care visits separately because their timing can differ from routine orders. Only the Iraqi share of each award reduces the foreign bill. The service and site records explain the same payment, so adding them together would double count it. Service contracts match the study through 2050. Site allocations match through 2050.

### Can residents afford the basket?

The offline planner shows the balance after the basket for the selected year. In 2027 the lower-income account receives $3,582 per resident and faces a basket priced at $2,172. The difference is $1,411 using unrounded figures. These annual amounts are USD equivalents from the household wallet at that year’s modelled prices. The screen converts them to IQD and divides by twelve for a monthly average. The separate purchasing-power measure divides income by the household price index. Income includes earnings, so this balance cannot establish that a resident could decline paid work.

* `living_gap_m` tests how much of the basic order remains uncovered by current domestic issuance. A later payment against an old claim cannot close a new gap.
* `household_gap_m` adds orders left unfilled at retail prices to any remaining shortfall after opening balances, receipts and current provision. A household can receive its entire basic order and still have an unfilled discretionary order.
* `worst_area` identifies the smallest annual change in household resources from local projects per resident of the 2024 regional register. It cannot identify the poorest area. The national price index and real income use the current population and household bills. Neither measures local waiting times.

### What changes for residents?

The `national_accounts` ledger begins with Iraq’s inherited 2026 expenditure and asset position. It has one row per year through 2050. The forward rows sum paid flows over twelve months and report balances at year end. A completed inherited home enters the available stock once. New housing orders, repairs and completion work share the FX left in the construction budget after programme, industrial, grid and task equipment purchases.

The monthly materials account tracks tonnes of installed equipment, retirements, recovered material and residual waste. Closing stock equals opening stock plus installations less retirements. The existing city’s waste collection and local service costs come from `existing-city.csv`. The annual population check reconciles children, working-age residents and older people to the national total. A population projection alone leaves births, deaths and migration unknown.

The service comparison uses estimated orders filled, commissioned clinics, beds, schools and campuses, water availability, funded public services and household provision. It expresses unlike services in equivalent hours before automation. Paid time and volunteer time are reported separately. Health and school outcomes respond a year later. Mean adult schooling responds after three years. The response rates are assumptions. The figures below refer to plan 991487 in 2050.

| HDI calculation | 2050 |
|---|---:|
| Income alone | 0.776 |
| Half the service gains | 0.815 |
| Service delivery | 0.852 |
| Funded programme | 0.995 |

The first three calculations hold income fixed across the comparison and vary the assumed improvement in life expectancy and schooling. The funded programme uses an additional health and education allocation with assumed attendance, completions and health gains. It supplies the HDI objective used to rank policies. Its result exceeds the 0.992 benchmark. The service delivery calculation falls short. Neither is an observed outcome.

The floor-space comparison uses commissioned factory space and the [investment schedule](../national/iraq/life/front_load.json) assumption of $2,500 annual output per square metre. Set `factory_output_usd_m2` to change the benchmark or zero to omit it. This indicator has no effect on sales or plant awards. The native production engine still needs to reconcile how different product lines share floor space.

### How does automation change a household bill?

The [development policy](iraq/development.json) offers 45% of growth capital for automation and assumes a 6% annual plant improvement opportunity. The model pays for task equipment, food processing and upgrades from the same budget. In 2029, plan 991487 assigns $10.14bn to plant upgrades. This affects subsequent output per hour and the need for private work. The conventional job offers, hours required for the new output, accepted work and insured losses are separate quantities.

In January 2030 the study and the Rust planner both record for plan 991487 a reduction of 1.035 million paid full-time equivalents and $1,672.72m of transition payments. The figures represent national payroll exposure. The register contains no individual worker histories. Changes in the insured loss affect claims independently of the common dividend.

Paid food orders provide the evidence for a processing bid. A dollar of equipment can handle two dollars of ordinary food orders per year for ten years, starting the year after purchase. The model limits accepted output by power and water availability. The study assumes a 16% processing saving, 6% servicing and replacement cost and a household rebate of three quarters of the net gain. A $100 accepted order therefore costs the household $92.50. The rebate lowers the wallet debit. It creates no money, leaves the common entitlement unchanged and cannot be counted as an unmet order. These coefficients require cost and quality evidence.

### How do homes become available?

The opening calculation uses the study’s census household size and an assumed shortfall of 2.3 million homes. Its inherited project scenario counts one million additional homes at opening and one million needing work. The split, unit costs and occupancy dates require a project register. Set `inherited_ready_m` and `inherited_unfinished_m` to zero to test complete overlap with existing stock.

The 2027 scenario pays $651.15m to finish 23,678 inherited homes at $27,500 per unit. The 976,322 units still waiting stay outside available stock. The construction account separates the units completed at year end from the capacity available during the year. After finishing, crews move to repairs and new starts. New housing uses a two-year lead initially and tests a one-year $30,000 offer from 2030. The national arithmetic gap first closes in 2032. Access, safety, tenure, location and reliable utilities remain unverified.

### Who pays for processing and public services?

* `opportunities` maps 75 resource entries to potential bills. Exposure alone earns no income. `processors` covers four bids for additional cement, gypsum, steel and nitrogen production. At the study’s five percent expansion, cement and gypsum secure funding in 2029 and the other two in 2031. Production waits three years. Changing `processor_expansion` or `processor_returns` changes the investment test. Rejected lots still use imported parts.
* `processor_invoices` follows 792 paid substitutions. The remaining invoice falls after each accepted delivery. Cumulative net FX saved is $3.75bn after imported parts. The accounts assign the saving to the original invoice month. Firms can reuse it from the next year. Gross displaced imports and the resulting net saving must never be added together.
* `uses` and `activities` allocate existing household and public spending. By default, 30% of ordinary wallet purchases go to outings. Changing `experience_share` reallocates household spending. The 14 activities need available venues, visitor bookings or domestic budgets, and attributed royalties remain within the parent’s receipts. `prices` shows the same expenditure in 2024, 2026 and nominal dollars under the study’s 4% annual price assumption.
* `foreign_account` records the Iraqi and external legs of joint public contracts. A separate run of the same inputs without the supplier desk and transit workshops prices the common bid calendar. This is a modelled offer. The selected path still needs available cash, uncommitted production, six months of import cover and provision for debt, and it cannot finance joint work with a new loan. Plan 991487 pays an overseas partner in 11 months.
* `attainment` follows paid health services, formal adult study, youth enrolment and measured funding gaps. This scenario reaches a conditional 0.995 HDI against a 0.992 benchmark derived from Norway’s historical series. That result depends on assumed provider participation and life expectancy gains. It does not establish how long people will live, how much they will learn or Norway’s actual 2050 score.

### What the basic order buys

The replay records every month’s food and clothing invoices in `necessities.csv`. It divides the qualifying domestic amount by the local unit price. An import can help meet the wider household budget, while the domestic quantity check uses only the current domestic order. Recorded quantities leave access at home unknown. Food is measured as a staple mix and clothing as monthly upkeep. These measures do not establish nutritional adequacy or quality.

The calculation covers every resident. Regional statements show the model’s service coefficient and the reported access value separately. Without local data the coefficient defaults to one for valuation and reported access stays unknown. Only the additional care entitlement changes the amount per person. For comparison with the national study, four reporting labels split the two entitlements using the national policy shares. The care share comes out of the “other households” share first. Above that share the remaining two labels shrink proportionally. These labels never determine production or eligibility. Each line must reconcile to the full population, quantities and IQD paid.

### How a trip or shipment earns foreign currency

The nine visitor routes replace the general tourism line. The six freight lanes replace the logistics line. Their parent entries stay in the catalogue for traceability, with no separate investment or receipts. Sales proceeds enter the economy once. The foreign account deducts market support, acquisition of new buyers, servicing and payment terms separately from imported inputs. Sales volumes and customer renewals remain assumptions.

* `visitor_routes` divides each paid investment among rooms, transfers, water and waste services, power, site access and training. Construction takes three years. The model reserves 20% of peak capacity for residents and manages bookings in each season separately. The expansion option lets developers propose additional sites in response to demand. Only commissioned capacity serves visitors.
* `freight` compares the price including border time and delays with each rival route. The [makers study](../scripts/makers.py) assumes two hours at the border and 98% on-time delivery. Set `border_hours` and `freight_on_time` to null for catalogue terms, or try 48 hours and 65%. Rail freight requires a cumulative $930m in commissioned rehabilitation work under the [gateway assumption](../national/iraq/life/gateway.py). This is a spending proxy for readiness.
* `transit_work` prices advance booking and only the work time beyond an ordinary transfer. Shared processing bids begin after a paid rail shipment. Each job needs a suitable paid load on its own lane, a competitive price and installed equipment. The operator pays Iraqi suppliers as well as foreign ones. Line-level payroll, upkeep, tax and owner amounts are estimates within existing national accounts. The owner attribution uses the line’s fraction of export receipts and cannot exceed its positive margin. It creates no second payment.

### Can producers fulfil these orders?

The desktop product view links a selected industry to paid training, delivery gaps and prospective overseas buyers. It keeps one verified national result while you browse, refreshing it when the plan or assumptions change.

The reference configuration tracks 87 production lines and 72 product accounts. The nine itineraries share one tourism qualification and the six routes share one logistics qualification. Their catalogue headings carry no second sale. Select **Test all 39 proposals** or set `all_ventures` to true to evaluate 120 lines and 105 product accounts. The opening check covers 1,527 product fields and 1,085 qualification and network fields from the study.

* `gateway_lines` splits requested deliveries into fulfilled orders and losses due to skills, networks or other causes. It shows how much funded plant is in service or still on order, who supplies inputs, how much buyers pay and the net foreign receipts. `production` retains the route detail.
* `gateway_skills` follows specialist demand after operating AI and robots save work. A proposed machine saves no time. The 15 industries share instructors within each industry. The study assumes one supervisor per 20 existing workers and trained specialists, 500 places per operating campus, $3,000 per course and 85% completion. Existing freight operators start with 250 qualifications. Unfilled orders can justify training ahead of installation when a skills shortage remains after accounting for the funded production pipeline. New credentials take effect the following year. Courses use producer income after senior claims. Unpaid requests earn no qualification.
* `gateway_works` compares demand from installed and paid future capacity with seven networks. Requirements above the existing target enter the next construction round. An order still needs crews, funds and commissioning. The first $930m of rail work restores 1,047 km of existing track once fully commissioned. The same money cannot also extend the line. Contracted road access covers the first 120,000 freight loads before drawing on shared roads.

The scenario funds its first specialist courses in 2034. Over 24 years it pays $160.96m in tuition for 53,652 enrolments and 45,604 projected completions. These are training events, so the totals cannot identify distinct workers.

**Adult learning sensitivity.** The reference uses direct specialist completions. Set `adult_tutorials` to true to test a second opportunity for students already funded in both programmes. The model uses the national adult completion share to estimate overlap. The additional 3,220 completions depend on this unverified assumption. The model pays no second tuition invoice. This raises 2050 non-crude sales from $1,516bn to $1,546bn in the native run. Neither result proves a causal effect.

### What has to open first?

* **Public investment** starts with 13 annual applications for installations and services. `applications` shows how bids fare under the available public funds, credit and installation capacity. `project_funding` reconciles annual financing. Look up each operating line in `firms`, its output in `supply` and worn equipment in `retirements`. The 18 annual area accounts in `programme_regions` differ from the monthly access tests in `regional_provision`.
* **Iraqi supplier offers** cover 15 lines. The mix of household orders determines the bills for products and machinery. `domestic_bids` shows the domestic and foreign quotes, available support, orders, deliveries and FX saved. Water pressure reflects requested water after reuse relative to accessible supply. Rationing cannot make a dry site look more competitive.
* **Equipment** has six separate production lines. `machine_tools` records each line’s working capacity, orders, delivery, local tooling, specialist imports, power, water and replacement. The equipment strategy control changes `machines.procurement` between `import`, `assembly` and `managed`. The automated task strategy in the plan number is a separate decision.
* **New ventures** require prior paid work. `maker_sites` allocates commissioned facilities and reclaimed water to eligible sites with consent, counting only newly commissioned grid capacity for solar sites. `makers` follows the first customer, renewals and sales of subsequent products. Switching on additional ventures creates proposals. It cannot establish that a buyer will pay.

### Does overseas promotion pay for itself?

The native plan tests 11 partner programmes with 26 hypothetical buyer lists. These are proposals. No confirmed purchase orders have been supplied. The opening 14,446 fields for 2027 match the study, when there are no funded contacts or sales. The first paid overseas campaign in this run starts in 2033 and the first collections arrive in 2035.

| National total for 2027–2050 | Development run |
|---|---:|
| Local work within existing public contracts | 45.05bn IQD |
| Overseas programme costs | $21.24m |
| Combined programme cost at the scenario exchange rate | $55.89m |
| Collected sales attributed to these offers | $52.72m |
| Repeat sales included in those collections | $23.60m |
| Producer margin after operating provisions and owner share | $2.43m |
| Margin less programme cost | −$53.46m |

The participating producers do not recover the programme cost in this run. Revenue attributed to an introduction is already part of export receipts. Its value cannot establish what buyers would have spent without that introduction. Test the same national plan with `fund_outreach` set to false to measure the difference. Existing distribution remains open in that comparison.

* `market_work` itemises seven work purposes per partner per month. Half the domestic programme covers eligible science, technology and cultural work under the study assumptions. It is already paid. Overseas work uses remaining producer cash and FX after other orders. A funded programme waits its specified lag before approaching buyers.
* `buyer_orders` reserves the remaining market after ordinary orders. Alternative routes cannot multiply a buyer budget. The landed offer accounts for delivery, documents, testing, delays and duties. Only verified origin can activate a duty preference. Capacity and staffing determine how much the producer delivers. Returns and non-payment reduce actual receipts. Previous paying customers can renew. Acquisition cannot count them twice.
* `market_attribution` splits the same collected invoice between introducers. `market_plans` compares costs with sales and estimates the margin attributable to those customers after input costs, selling fees, upkeep, a payroll provision, tax and the common share on positive distributable earnings. These are allocations of existing flows. Setting `outreach_reinvestment` changes the share of qualifying margin requested for follow-up campaigns, initially 50%. Delivery and remaining prospects determine whether that request can grow. Every bid still has to clear the monthly funding test.

### How do export orders become earnings?

The published expansion scenario assumes export service support of 200% of the base rate. Change `export_service_pct` to vary that assumption. Projected orders use each buyer’s own collection and returns terms. An additional collection shock, `collections`, defaults to 1. For example, a value of 0.8 collects 80% of amounts left after the buyer terms. Every dispatched order still needs inputs, even when payment fails. The study adds eight percentage points to each product’s imported input ratio. Change `export_indirect_inputs` to test other requirements. This is a modelling assumption across products.

The general export calculation starts from each catalogue product’s overseas buyer budget for 2050, expressed in constant 2024 dollars. It applies the assumed market growth path back to the bid year. Prior collections can renew. Competing offers draw from the remaining pool. The trade account records the amount contested, reached, bid and won. Outreach can use only demand outside the ordinary approach.

The delivered-cost calculation combines the Iraqi offer, purchased components, freight, energy reliability, water stress, prior local sourcing and the competing price. Repricing at the commissioning year determines whether the model will invest. The study’s competition policy rejects expansion above the rival price while allowing existing capacity to compete for orders. The 2029 run funds $330.01m of logistics capacity. Proposed visitor infrastructure faces the same test against the single tourism budget. None of these scenarios supplies evidence of an actual buyer.

Read `trade` alongside `production` and `buyer_orders`. The 2026 opening rows cover the proposed lines. Existing commodity and legacy export flows settle separately in the national foreign account. Each subsequent year rebuilds commissioned capacity from paid plant orders, depreciation and delivery dates. The product book assigns each route to one parent. It checks receipts, investment and net FX against the corresponding gateway account after accepted processor substitutions. Overseas fees and imported inputs reduce FX retained. Domestic payroll, maintenance, levy and owner provisions affect the producer margin separately.

The 1,800 product-year records include all 71 fields of the reference trade account. `upstream` identifies any required freight or earlier venture. `unbooked_bn` separates orders without a booking from factory space, missing skills and network losses. `work_coverage` measures the available private shifts. `blocked_by_inputs_bn` captures the final dispatch shortfall. The audit reconciles foreign inputs, Iraqi content and local processing savings on delivered orders. This cannot establish financing before dispatch.

Read `net_fx_per_capital` as a marginal bid estimate. It assumes a full operating year of new customers and deducts the imported inputs, distribution, acquisition and applicable renewal cost. Paid invoices and their actual costs determine realised foreign earnings. The model attributes the common share of operating equipment to residents separately from any dividend.

Negotiated orders contribute their invoiced quantities. Other sales use the catalogue unit price when available. For tourism, use `visitor_routes` for physical trips and nights. The pooled figure at the catalogue price is a value equivalent. For freight, use `freight` for loads moved and paid. A pooled fleet can switch corridors before bidding for more vehicles. These bids do not verify future sales.

### Which receipts pay wages?

In January 2027, the model collects $1,075m in non-crude exports. Imported inputs cost $301m and there are no selling fees yet. The employer sells the $774m balance for 1.0062 trillion IQD at 1,300 IQD per dollar. This funds part of the existing private payroll. The exchange has two entries in `transactions`, one in each currency. It leaves the reserve total unchanged and creates no payable household order. Personal FX sales remain separate.

Each month the export account deducts foreign inputs after local sourcing and then deducts selling costs. An uncovered cost is recorded as a shortfall. Firms can exchange at most their positive net receipts and actual private wages. The remainder stays available for other uses. This is an attribution within the national producer account. It cannot identify a particular firm or foreign buyer.

January wage offers use the inherited domestic sales base. The payroll calculation first deducts the cash reserved for imported maintenance contracts. It then records the invoice-backed portion of private earnings separately. The model distinguishes a shortfall against the negotiated wage from unfilled paid hours.

The open wallet reallocates previously issued supplier receipts. The next month’s `wallet_paid_m` is separate from the operating dividend, export owners’ distributions and newly issued IQD. The default `wallet_choice` of `compare` prices both offers over four years, including delivery, waiting and maintenance. Local repair costs fall with measured manufacturing automation and the previous year’s share of equipment supplied in Iraq. At the reference exchange and import prices the local offer wins from 2048. Set `service_pass_through` to zero to remove this advantage, or choose `home`, `foreign`, `split` or `decline` to test a fixed preference. Declined funds stay in savings. The 5% allocation is a scenario setting. The report also follows food-processing savings through the price rebate, provision for replacement, worker contributions, common dividends and public work. They are components of existing payments and cannot be added to national income a second time.

The separate `release_retained_cash` option lets producers distribute earlier earnings when domestic goods remain after funded orders and expected wallet demand. Payroll, protection, debt, replacement reserves and FX cover take priority. The transfer reduces existing producer cash and enters household balances the following month. It creates no new IQD and is recorded separately from the common dividend.

### How does a household balance carry forward?

The national calculation covers all residents. The four reporting labels in `statements` and `households` preserve the study’s breakdown of earnings and support. They are accounting allocations. They cannot identify an individual or prove delivery to that person.

Each month, start with the opening wallet. Follow wages, other receipts, late payments and eligible issues through actual spending, voluntary saving and the closing balance. Only the wage-funded amount traced into purchases can count as returned through this channel. A voluntary sale of private FX with no linked payee remains in a separate national balance. No household receives an invented share of that conversion. The annual statements show unmet essentials and what the common order covers without earnings.

### Household equipment contracts

The study orders an annual maintenance service for five out of every hundred residents. In January 2027 the $40.705m imported service is inside the $5,381.231m paid household import bill. This leaves $5,340.526m for ordinary supplier bids. The payment includes a 40% renewal reserve. Neither the reserve nor the supplier order creates another purchase.

The `equipment` table distinguishes orders, delivered service years, idle places, running costs, renewals and unmet needs. The study's local quote is $100 and its foreign quote starts at $200. Production qualifies from 2031 if the domestic quote beats the foreign one. A tie releases the place. No paid wallet order means no delivery.

**Training assumption.** The equipment account draws its capacity from the technical college programme in `firms`. A place has to be in service before the next year’s household contracts can use it. Each place supports up to 100 contracts under the scenario. Of 3,596,438 contracts in 2050, domestic providers supply 679,335 and imported services cover 2,917,102. Each count is rounded independently. The study also reports about 0.68 million locally. Actual enrolment, qualifications and service quality still need evidence.

### What happens when foreign income falls?

The 48 selected monthly series have 0 differences over 2027–2050. January 2030 imports agree at $7,714.31m, including the first freight dispatch. The independent check also compares the complete monthly account, including the care residual described above.

Removing all export receipts and new foreign borrowing exhausts opening FX in November 2027. Basic orders fail in 278 months. With credit available the same case reports no missed basic orders but incurs debt arrears in December 2027. Keeping crude exports and removing all other buyers instead allows debt repayment while leaving $2.67bn of staffed service inputs unfunded over the period. The financing test rejects this shortfall separately from debt arrears. Case 9 adds an 18% input assumption for domestic household purchases before local sourcing. In this sensitivity the first funded specialist courses move from 2034 to 2035.

| Case 9 | Non-crude receipts | Investment | Closing FX |
|---|---:|---:|---:|
| 2034 | $11.62bn | $27.41bn | $0.00bn |
| 2035 | $11.38bn | $29.37bn | $0.33bn |
| 2038 | $11.14bn | $84.42bn | $0.00bn |
| 2045 | $6.16bn | $4.30bn | $0.00bn |
| 2050 | $1.16bn | $3.44bn | $0.00bn |

Debt arrears start in February 2045. No allocated specialist place awaits funding. Specialist tuition in 2050 totals $0.00m. Closing FX in 2050 is $0.00m at the precision shown. Domestic producer cash cannot settle an overseas invoice on its own. The run changes import content throughout the period, so the training delay alone cannot explain the subsequent decline.

### From the grid to household orders

The 2026 domestic investment remaining after renewal enters 2027 plant at the study’s capital-to-output ratio. The gateway’s assumed 1.015 opening factor applies once. The `utilities` ledger uses monthly Baghdad temperatures from 2023–25 as the national study’s proxy for seasonal demand. It tracks imported power, generation linked to oil volume, losses, essential loads and off-peak work. The unmetered plant calculation uses the annual mean of monthly power and process-water availability. Only a shift that raises that month’s usable capacity adds output. A missed summer load can therefore coexist with a year-round production estimate.

New grid orders respond to observed peak loads, population, service and machine-shop requests, and the decline of existing supply. The next bid includes the previous unmet peak. Only power actually delivered uses the current supply. The calculation deducts stations under construction and those expected to remain in operation. `grid_load_per_investment` is now zero by default. It remains an optional stress for extra unmetered demand. The energy source file gives the construction price before the cost of local sourcing, imports and closure. Set `usd_per_kw` to override the source price.

The `grid_followup_pool_h` field reports the hours left for follow-up work after installation and network site work. It uses the smaller of this year’s and the previous year’s crew pools. A funded order still needs a crew and time to commission.

**When does a station actually deliver power?** The `power_stations` ledger separates the first 45% invoice from the remaining 55%. Existing unpaid stages have priority. Domestic funds, machinery purchases, installation hours, usable power and water must all clear. In 2027, plan 991487 starts 52.62 GW with a $27.79bn first payment, including $14.03bn of imports. The second invoice totals $33.96bn. Only $25.43bn clears during 2028. The remaining work finishes in 2029, so the first new stations supply power in 2030. Nameplate capacity remains distinct from electricity delivered after operating costs, auxiliary loads, storage losses and transmission. Operating life is 15 years. These are assumptions for the national grid route. No site or procurement award is verified.

Equipment draws power from unused generation first. Any further draw reduces power available to ordinary producers. Flexible loads can use the remaining off-peak window. Task and construction water use the available monthly flow after environmental, household, process and farm allocations. A dry month cannot use a later month’s water. The ledger allocates annual power and water bills separately and cannot establish that any particular site has both resources in the same hour. Changing `river_inflow`, `cooling_demand` or `flexible_power` reruns the calculation.

Only installed tooling can qualify a new supplier for import substitution. The study’s tooling share and capital-to-output convention determine how much can qualify. Coordination savings from the supplier bids apply to that part of the installed stock. Neither a desk nor a tooling order supplies products before installation.

## Run the local checks

Use Rust 1.100, a native desktop toolchain, Node.js and Chrome. Set `CHROME` if the executable has a different name. Start in `planner/`. First compilation requires the locked dependencies. Each command that exports results takes a fresh destination.

```sh
rustup target add wasm32-unknown-unknown
cargo fmt --check
cargo fmt --manifest-path web/Cargo.toml --check
cargo build --release --locked
cargo test --release --locked
target/release/cylinder-plan verify
target/release/cylinder-plan pack ../national target/rebuilt
diff -qr iraq target/rebuilt
bash web/build.sh
node web/check.mjs
node web/check-delivery.mjs
node web/match-accounts.mjs
node web/check-experiments.mjs
node web/preview.mjs
npm install --ignore-scripts --no-save --no-audit --no-fund --prefix target/browser-tests playwright-core@1.66.1
node web/test-browser.mjs
```

Open `target/native-preview.html` directly to test a plan. The file embeds the Wasm module, catalogue and boundaries. Change the cost of housing, test investment in tourism or add a new public service and run again. Select the year, choose an area on the map and inspect the monthly accounts. Use **Run 1,048,576 policy tests** to run the search locally. Each background worker handles its own policies. Cancel stops all workers. Open a result to inspect its lowest-HDI stress. Editing the assumptions clears the comparison. The JSON downloads include settings and results. Reset restores the ambitious opening settings. The desktop application runs with `target/release/cylinder-plan` and includes search, local SQL and GeoParquet exports. RustGIS is optional.

To test the full offline session in Chrome, run the native search below first. The local and publication checks also use this browser driver from the ignored test directory.

```sh
node web/test-offline.mjs target/comparison
```

The test opens the local file in a fresh profile with network access disabled. It cancels a running search, restarts it, checks the full list of alternatives against the desktop run and downloads the comparison and one replay. Editing a price must clear the previous alternatives.

The guide check in `web/check-guide.mjs` recalculates requested, supplied and unfilled amounts in the [public example](../GUIDE.md#read-the-money-correctly) from the current scenario. It also checks the common introduction against the [editorial guide](../EDITORIAL.md).

The desktop and browser check in `web/match-accounts.mjs` compares the 75 replay ledgers for each public plan field by field, including payment counterparties and units. It checks that the two builds implement the same calculation.

The [reference data](tests/reference/README.md) are confined to tests. The command `node web/check.mjs` writes a readable comparison in `target/national-check.md`, the inventory in `target/native-check.json` and two difference files. `target/national-differences.csv` covers twelve annual measures across all configurations. `target/monthly-differences.csv` checks 48 comparable fields from plan 991487 over 288 months, including equipment imports and the amount set aside for dividends. The report identifies the first difference for each field. It reports missing fields and mismatched values separately. Use `node web/check.mjs --strict` to require full historical agreement. Use `node web/check.mjs --release` to check the publication decision. Both write the measured differences. The report keeps `strictMatch` and `releaseReady` separate.

For a field-by-field diagnosis, run `node web/compare-records.mjs /path/to/national.json.gz` with the archived reference replay. It verifies the original 51 sets of column hashes before comparing records by date and identifier. `target/record-differences.json` lists missing or additional records, the first mismatch and the largest numeric gap per field. The same command writes the complete list to `target/record-differences.csv`. Compare it with the published copy using `diff -u record-differences.csv target/record-differences.csv`. The release check still uses the original order. The archive is optional for diagnosis and is never an input to the solver.

### Publication checks

The release accepts the [reviewed comparison](tests/release-review.json) for [9c4a730](https://github.com/modernecotech/cylinder_seal/commit/9c4a7305d056ccf0cfb742e6028f3c7f71e55a04). All annual and selected monthly comparisons must still agree. Each of the five differing ledgers must reproduce the reviewed row count and the ordered column fingerprints on both sides at the original precision. The difference list must also match. Any new discrepancy blocks publication. Full agreement passes without an exception. Run `node web/test-release.mjs` to test both decisions.

The [browser workflow](../.github/workflows/runner.yml) can reuse the completed desktop and WebAssembly search for this exact solver, input catalogue and browser code. It rebuilds the application, repeats the national comparison and waits for both the offline and publication pages to display results in Chrome. Their year, population paths, security and supply results, evidence stages and account list must agree at 500 and 1,320 pixels. The publication stops on a mismatch, overflow or browser error. After installing the Chrome test dependency above, reproduce it on a clean checkout with `bash web/build.sh` and `node web/pages.mjs target/new-publication --tested-runtime`. GitHub Pages includes the self-contained planner, notices and the opening programme with its two CSV results, source record and blank package form. The publication checks also replay the ten financing cases and inspect the opening programme at 320, 500 and 1,320 pixels.

The [full workflow](../.github/workflows/planner.yml) checks both builds, regenerates the input pack and compares every search score. It exercises the portable desktop package and the browser search offline. Changes to the solver, inputs or browser runtime take this full publication route. Only `main` deploys to Pages.

GitHub Pages must use [GitHub Actions as its publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) for the deployment job. The app reads the embedded Parquet and geographic data locally, runs Rust in the browser and keeps new assumptions on the device. Open the processing and export sections to see how the year selector changes the food discount and each product’s bids, deliveries and collections.

## Follow a payment or an order

| Question | Where to check |
|---|---|
| Who bought the proposed product? | `household_sales` attributes discretionary domestic and imported purchases to new offers. The amounts are already in the category accounts. |
| What reaches a household? | `household_deliveries` separates ten purchase categories and records physical minima where supplied. Optional preferences cannot remove the protected food or clothing orders. `regional_provision` covers every month and all 18 reporting areas. |
| Which sales have evidence? | `export_evidence` links buyers, routes, delivery and collection records to available capacity. `national_comparisons` repeats the selected policy with different population and power assumptions. |
| Who benefits from automation? | `automation` follows paid equipment for 12 tasks. Its operating life, downtime, errors, review, technical support, power and water determine usable hours. `worker_roles` reports paid work, reassignment and exposed earnings. `resident_provision` separates the equal basic order, targeted support, dividends and elective purchases. |
| Where does the import bill fall? | `sourcing` assigns spare plant and qualified tooling across five uses, retaining imported materials and specialist parts. Maturity uses the previous year’s share of machinery supplied locally, equipment borrowing and missed basic orders. |
| What creates a dinar? | `monthly` links new issue to qualifying domestic deliveries. Growth in previously settled local orders per person drives further requests. Optional issue cannot feed its own future demand. The wallet draws only on available receipts and opening savings. |
| Who receives public payments? | `treasury` separates oil proceeds, taxes, domestic borrowing, reserves and payments. It tracks unpaid salaries, pensions, transfers, interest and service invoices through later settlement. |
| What does a service require? | `public_services` prices 94 active activities each year, including paid and voluntary time, materials, imported equipment, energy and water. `tasks` compares shared AI bids. A quote alone creates no expenditure. |
| How does money move? | `instructions` lists authorisations and `transactions` records settled payments. USD and IQD value the same payment. Count it once in its settlement currency. The cash journal omits amounts below 0.000000001 million USD. |
| What remains available? | `cash_checks` reconciles changes in wallets, FX, issue, bank and insurance balances. Closing producer cash must agree with the sum of the actual journal entries. Unpaid renewal reserves and loan proceeds cannot be distributed. Inspect `unfunded_cash_m` before treating any plan as financed. |
| Who gets a late payment? | `claims` keeps the original due month and reporting shares for unpaid public wages, pensions and transfers. Catch-up payments settle oldest bills first. Missed protected orders are recorded separately after deliveries. Disability and care supplements stay with eligible recipients. The national accounts have no individual claimant register or mechanism yet for fulfilling those missed orders later. |
| Who keeps the proceeds? | `transition_support` follows reserve calls, collections, payments and outstanding claims. The calculation reserves a dividend from net proceeds for the following month. The circulation account tracks existing balances through wages, spending and redemption. |
| What needs foreign currency? | `domestic_account` distinguishes real use from nominal issue. `foreign_account` separates export receipts, operating inputs, consumer imports, imported equipment, borrowing and debt service. `personal_fx` keeps private balances and voluntary conversions separate. |
| Which investments open? | `industrial_funding` follows requested, paid and deferred equipment invoices. Equipment principal starts in the opening year. Emergency draws amortise from the next month. `construction` records later commissioning. `production` covers 60 catalogue lines, nine routes, six freight lanes, six processing options and either six or 39 ventures. |
| How do services change? | `services` tracks annual places, invoices and estimated outcomes. `economic_path` and `settlement` hold annual results and monthly cash flows. The browser calls the annual table `years`. Read the [HDI limitations](../national/HDI.md). |

The native runs include all national population totals over 288 months. No sample population is extrapolated. National totals do not identify individual residents or prove they received services. Private records, banks and payment applications stay disconnected.

## Search and reproduce

```sh
target/release/cylinder-plan explore experiments/connected.json target/connected
target/release/cylinder-plan explore experiments/everyday.json target/households
target/release/cylinder-plan explore experiments/visitors.json target/visitors
target/release/cylinder-plan explore target/visitors/experiment.json target/visit-plan --case 9
target/release/cylinder-plan replay 991487 target/plan
target/release/cylinder-plan stress target/stresses
target/release/cylinder-plan --grid target/stresses/grid-8.json replay 991487 target/no-exports-or-credit
target/release/cylinder-plan search target/comparison
node web/verify-search.mjs target/release/cylinder-plan target/comparison
node web/check-guide.mjs target/comparison
node web/match-search.mjs target/comparison
target/release/cylinder-plan desktop --results target/comparison
target/release/cylinder-plan trace 'Silica sands' --depth 2
target/release/cylinder-plan sql 'SELECT year,residents_m,household_bn FROM annual WHERE pathway=31 ORDER BY year'
target/release/cylinder-plan assumptions > target/settings.json
target/release/cylinder-plan --grid target/settings.json replay 991487 target/changed
```

The ten economic cases run separately across 32 national configurations. The 8,192 policies each run under 128 service stresses. This gives 1,048,576 separate calculations and 301,989,888 monthly settlements. The search retains summary measures for each combination in Parquet. A replay reconstructs the detailed ledgers from the catalogue and selected settings. The search screens for basic orders, nonnegative FX reserves, funded service imports and no external debt arrears across all stresses. It does not screen out producer cash deficits or Treasury arrears. A policy reaches the frontier if it passes this screen and no other passing alternative improves an objective without worsening another. The objectives use mean and worst HDI, provision gaps, household purchases, minimum cash and final net FX.

In the published search, 144 frontier policies share 144 distinct combinations of the six reported objectives. Multiple policies can tie. The browser keeps all choices accessible and counts distinct results before display rounding.

The identifier is `policy + 8192 × stress`. The low five bits of policy select the [workshop study](../national/TRANSIT_WORK.md) alternatives.

| Value | Off | On |
|---:|---|---|
| 1 | Transit alone | Shared-terminal processing |
| 2 | Direct supplier bids | Shared ordering and repair support |
| 4 | Imported complete systems | Locally managed AI and robotics |
| 8 | Existing visitor routes | Expand visitor routes |
| 16 | Mature resident share of 30% | Mature share of 50% |

The next four pairs choose 1, 6, 12 or 18 hubs, one to four additional school rotations, service priority and equipment terms. The default uses 18 centres, two additional rotations, proportional allocation and eight years at 4%. Alternatives use five, ten or fifteen years. The stress dimensions vary bids, adult participation, providers and a paired completion and life expectancy assumption. They carry no assigned probabilities.

Native Arrow and DataFusion operate locally. The browser reads uncompressed Parquet generated from the same checksum-verified source catalogue. The geography uses 46,118,793 census residents with Halabja included in Sulaymaniyah. Area shares follow the national population path. [Boundary data](https://www.geoboundaries.org/api/current/gbOpen/IRQ/ADM1/) come from geoBoundaries and Wikimedia Commons, IRQ-ADM1-90741666, CC0 1.0. [Area centres and solar observations](../national/atlas/REGISTER.md) describe the source inputs. Distances are straight lines between centres and exclude within-area travel.
