# Cylinder Seal national planner

**Development build. Public release is on hold.** This branch runs a native Rust calculation on a desktop and in the browser through WebAssembly. Both start with Iraqi source inputs. Changing a price, credit offer or demand assumption runs the calculation again. Neither target needs Python, a database server or an application server.

The [national research study](../national/README.md) remains the reference. The native calculation still omits parts of that study. The results here are useful for debugging and cannot yet support a policy recommendation.

## National comparison

Plan **991487** uses the shared terminal, local supplier support, locally managed technology, visitor expansion and the higher mature dividend share. Compare these whole-country results before interpreting the million-case search. The last row covers 2027–2050. All other rows refer to 2050. Money is in constant 2024 US dollars except where IQD is specified.

| Measure | National study | Rust development build |
|---|---:|---:|
| Residents | 71.93 million | 71.93 million |
| Household purchases | $5,464bn | $2,902bn |
| Investment | $4,728bn | $3,126bn |
| Non-crude receipts | $1,516bn | $1,249bn |
| Closing foreign reserves | $2,953bn | $4,361bn |
| December dividend per resident | 2,395,530 IQD | 1,569,961 IQD |
| Months with wider gaps in provision | 131 | 288 |

The national check compares twelve measures in each year of all 32 configurations. **2,520 of 9,216 values agree**. For 2027 all 384 agree. Across the full period both solvers give the same population and basic-order gap count in all 768 plan-years. Most projected financial values diverge from 2028. Treat the table above as a diagnostic.

The reference contains 51 ledgers. Three match in full. These are the shared-host task quotes, personal FX records with an empty private register, and the empty unpaid-claims ledger. Another 26 have the expected shape and differing values. The other 22 have missing records or fields. The release check requires a complete match. The generated `target/national-check.md` reports the first differing year and how many complete years agree for each ledger. The check compares 1,147 ledger-years against 51 tables. A different number of rows can reflect missing records or additional proposals, as in the 33 extra venture lines below.

### What the opening year establishes

* The integrated Rust replay calculates all 576 monthly comparisons for 2027 from the catalogue. The January machinery bill is $6,659.12m. Closing FX is $40,584.87m. The industrial credit draw funds equipment and contributes nothing to distributable surplus.
* The twelve dedicated equipment offers total $3,918.93m in paid investment. They release no work in the purchase year. The opening-year comparison also covers all 2,700 fields in the dedicated automation, worker, provision and physical order records.
* The common January order is 208,696 IQD per resident. The separate allowance for eligible care expenses is excluded from this amount. The first resident dividend is reserved in August and paid in September. A paid order alone leaves physical access unverified.

A further 5,715 opening fields agree across housing and other construction, expenditure by category, prices, cultural activities, material exposures, processing plants, attainment and the foreign account. The full monthly comparison still finds 11,601 differences over 2027–2050.

### How do homes become available?

The opening calculation uses the study’s census household size and an assumed shortfall of 2.3 million homes. Its inherited project scenario counts one million additional homes at opening and one million needing work. The split, unit costs and occupancy dates require a project register. Set `inherited_ready_m` and `inherited_unfinished_m` to zero to test complete overlap with existing stock.

The 2027 scenario pays $651.15m to finish 23,678 inherited homes at $27,500 per unit. The 976,322 units still waiting stay outside available stock. The construction account separates the units completed at year end from the capacity available during the year. After finishing, crews move to repairs and new starts. New housing uses a two-year lead initially and tests a one-year $30,000 offer from 2030. The national arithmetic gap first closes in 2032. Access, safety, tenure, location and reliable utilities remain unverified.

### Who pays for processing and public services?

* `opportunities` maps 75 resource entries to potential bills. Exposure alone earns no income. `processors` covers four bids for additional cement, gypsum, steel and nitrogen production. At the study’s five percent expansion, cement and gypsum secure funding in 2029 and the other two in 2031. Production waits three years. Changing `processor_expansion` or `processor_returns` changes the investment test. Rejected lots still use imported parts.
* `processor_invoices` follows 668 paid substitutions. The remaining invoice falls after each accepted delivery. Cumulative net FX saved is $3.91bn after imported parts. The accounts assign the saving to the original invoice month. Firms can reuse it from the next year. Gross displaced imports and the resulting net saving must never be added together.
* `uses` and `activities` allocate existing household and public spending. By default, 30% of ordinary wallet purchases go to outings. Changing `experience_share` reallocates household spending. The 14 activities need available venues, visitor bookings or domestic budgets, and attributed royalties remain within the parent’s receipts. `prices` shows the same expenditure in 2024, 2026 and nominal dollars under the study’s 4% annual price assumption.
* `foreign_account` records the Iraqi and external legs of joint public contracts. A separate run of the same inputs with the five pathways off prices the common bid calendar. This is a modelled offer. The selected path still needs available cash, uncommitted production, six months of import cover and provision for debt, and it cannot finance joint work with a new loan. The reference plan pays an overseas partner in 98 months.
* `attainment` follows paid health services, formal adult study, youth enrolment and measured funding gaps. This scenario reaches a conditional 0.994 HDI against a 0.992 benchmark derived from Norway’s historical series. That result depends on assumed provider participation and life expectancy gains. It does not establish how long people will live, how much they will learn or Norway’s actual 2050 score.

### What the common order buys

The replay records every month’s food and clothing invoices in `necessities.csv`. It divides the qualifying domestic amount by the local unit price. An import can help meet the wider household budget, while the domestic quantity check uses only the current domestic order. Recorded quantities leave access at home unknown. Food is measured as a staple mix and clothing as monthly upkeep. These measures do not establish nutritional adequacy or quality.

The calculation covers every resident. Only the additional care entitlement changes the amount per person. For comparison with the national study, four reporting labels split the two entitlements using the national policy shares. The care share comes out of the “other households” share first. Above that share the remaining two labels shrink proportionally. These labels never determine production or eligibility. Each line must reconcile to the full population, quantities and IQD paid.

### How a trip or shipment earns foreign currency

The nine visitor routes replace the general tourism line. The six freight lanes replace the logistics line. Their parent entries stay in the catalogue for traceability, with no separate investment or receipts. Sales proceeds enter the economy once. The foreign account deducts market support, acquisition of new buyers, servicing and payment terms separately from imported inputs. Sales volumes and customer renewals remain assumptions.

* `visitor_routes` divides each paid investment among rooms, transfers, water and waste services, power, site access and training. Construction takes three years. The model reserves 20% of peak capacity for residents and manages bookings in each season separately. The expansion option lets developers propose additional sites in response to demand. Only commissioned capacity serves visitors.
* `freight` compares the price including border time and delays with each rival route. The [makers study](../scripts/makers.py) assumes two hours at the border and 98% on-time delivery. Set `border_hours` and `freight_on_time` to null for catalogue terms, or try 48 hours and 65%. Rail freight requires a cumulative $930m in commissioned rehabilitation work under the [gateway assumption](../national/iraq/life/gateway.py). This is a spending proxy for readiness.
* `transit_work` prices advance booking and only the work time beyond an ordinary transfer. Shared processing bids begin after a paid rail shipment. Each job needs a suitable paid load on its own lane, a competitive price and installed equipment. The operator pays Iraqi suppliers as well as foreign ones. Line-level payroll, upkeep, tax and owner amounts are estimates within existing national accounts. The owner attribution uses the line’s fraction of export receipts and cannot exceed its positive margin. It creates no second payment.

### Can producers fulfil these orders?

The desktop product view links a selected industry to paid training, delivery gaps and prospective overseas buyers. It keeps one verified national result while you browse, refreshing it when the plan or assumptions change.

The development run tracks 120 production lines. The nine itineraries share the tourism qualification and the six routes share the logistics qualification. The two catalogue headings still carry no second sale. That gives 105 product accounts, including 33 ventures beyond the study’s six initial proposals. The opening check covers 1,527 product fields and 1,085 qualification and network fields from the study. The complete ledger comparison flags this difference in scope.

* `gateway_lines` splits requested deliveries into fulfilled orders and losses due to skills, networks or other causes. It shows how much funded plant is in service or still on order, who supplies inputs, how much buyers pay and the net foreign receipts. `production` retains the route detail.
* `gateway_skills` follows specialist demand after operating AI and robots save work. A proposed machine saves no time. The 15 industries share instructors within each industry. The study assumes one supervisor per 100 existing workers and trained specialists, 500 places per operating campus, $3,000 per course and 85% completion. Existing freight operators start with 250 qualifications. New credentials take effect the following year. Courses use producer income after senior claims. Unpaid requests earn no qualification.
* `gateway_works` compares demand from installed and paid future capacity with seven networks. Requirements above the existing target enter the next construction round. An order still needs crews, funds and commissioning. The first $930m of rail work restores 1,047 km of existing track once fully commissioned. The same money cannot also extend the line. Contracted road access covers the first 120,000 freight loads before drawing on shared roads.

The scenario funds its first specialist courses in 2034. Over 24 years it pays $127.84m in tuition for 42,613 enrolments and 37,841 projected completions. These are training events, so the totals cannot identify distinct workers.

**Adult learning sensitivity.** The native run tests whether a paid adult course can help someone finish an incomplete specialist module. It estimates overlap using the national adult completion share and reapplies the specialist success rate to this subset. The additional 1,620 completions depend on this unverified assumption. The model pays no second tuition invoice. Set `adult_tutorials` to false to use only the direct completion rule. This lowers 2050 non-crude sales from $1,249bn to $1,242bn in the native run. Neither result proves a causal effect.

### Does overseas promotion pay for itself?

The native plan tests 11 partner programmes with 26 hypothetical buyer lists. These are proposals. No confirmed purchase orders have been supplied. The opening 14,446 fields for 2027 match the study, when there are no funded contacts or sales. The first paid overseas campaign in this run starts in 2035 and the first collections arrive in 2036.

| National total for 2027–2050 | Development run |
|---|---:|
| Local work within existing public contracts | 67.93bn IQD |
| Overseas programme costs | $32.03m |
| Combined programme cost at the scenario exchange rate | $84.28m |
| Collected sales attributed to these offers | $31.83m |
| Repeat sales included in those collections | $7.20m |
| Producer margin after operating provisions and owner share | $5.40m |
| Margin less programme cost | −$78.89m |

The participating producers do not recover the programme cost in this run. Revenue attributed to an introduction is already part of export receipts. Its value cannot establish what buyers would have spent without that introduction. Test the same national plan with `fund_outreach` set to false to measure the difference. Existing distribution remains open in that comparison.

* `market_work` itemises seven work purposes per partner per month. Half the domestic programme covers eligible science, technology and cultural work under the study assumptions. It is already paid. Overseas work uses remaining producer cash and FX after other orders. A funded programme waits its specified lag before approaching buyers.
* `buyer_orders` reserves the remaining market after ordinary orders. Alternative routes cannot multiply a buyer budget. The landed offer accounts for delivery, documents, testing, delays and duties. Only verified origin can activate a duty preference. Capacity and staffing determine how much the producer delivers. Returns and non-payment reduce actual receipts. Previous paying customers can renew. Acquisition cannot count them twice.
* `market_attribution` splits the same collected invoice between introducers. `market_plans` compares costs with sales and estimates the margin attributable to those customers after input costs, selling fees, upkeep, a payroll provision, tax and the common share on positive distributable earnings. These are allocations of existing flows. Setting `outreach_reinvestment` changes the share of qualifying margin requested for follow-up campaigns, initially 50%. Delivery and remaining prospects determine whether that request can grow. Every bid still has to clear the monthly funding test.

### Which receipts pay wages?

In January 2027, the model collects $1,075m in non-crude exports. Imported inputs cost $301m and there are no selling fees yet. The employer sells the $774m balance for 1.0062 trillion IQD at 1,300 IQD per dollar. This funds part of the existing private payroll. The exchange has two entries in `transactions`, one in each currency. It leaves the reserve total unchanged and creates no payable household order. Personal FX sales remain separate.

Each month the export account deducts foreign inputs after local sourcing and then deducts selling costs. An uncovered cost is recorded as a shortfall. Firms can exchange at most their positive net receipts and actual private wages. The remainder stays available for other uses. This is an attribution within the national producer account. It cannot identify a particular firm or foreign buyer.

### Household equipment contracts

The study orders an annual maintenance service for five out of every hundred residents. In January 2027 the $40.705m imported service is inside the $5,381.231m paid household import bill. This leaves $5,340.526m for ordinary supplier bids. The payment includes a 40% renewal reserve. Neither the reserve nor the supplier order creates another purchase.

The `equipment` table distinguishes orders, delivered service years, idle places, running costs, renewals and unmet needs. The study's local quote is $100 and its foreign quote starts at $200. Production qualifies from 2031 if the domestic quote beats the foreign one. A tie releases the place. No paid wallet order means no delivery.

**Training assumption.** The study uses a separate technical college programme. The native build estimates available places from commissioned higher education and technical campuses at the [shared laboratory offer](../national/inputs/industries.csv) of 65 places per $1m. It applies the funded service fraction, a ten-year life and a one-year delay. Each place can support 100 contracts. Treating the full campus budget as laboratory capacity is optimistic. In 2050 the native path covers all 3.60 million contracts locally. The study covers only 0.68 million locally. A campus opening cannot establish actual training or production capacity.

### Where the paths separate

The first differences across the 48 monthly measures appear in January 2028. Ordinary household orders are $5,179.80m in Rust and $5,179.61m in the study. In the same month Rust puts private earnings at $3,100.93m against $3,098.10m. December’s closing household wallet and January’s opening price agree. The first month with different non-crude collections is January 2030. The earlier earnings gap therefore cannot be explained by differing buyer receipts alone. Programme investment, utility dispatch, staff assignment and working balances carried across the year need further reconciliation. The native planner still consolidates firms and wallets. The detailed buyer and delivery records, construction crew allocations, production routes and private registers remain incomplete.

Removing all export receipts and new foreign borrowing exhausts opening FX in November 2027. Basic orders fail in 278 months. With credit available the same case reports no missed basic orders but incurs debt arrears in December 2027. Keeping crude exports and removing all other buyers instead allows debt repayment while leaving $2.67bn of staffed service inputs unfunded over the period. The financing test rejects this shortfall separately from debt arrears. Case 9 adds an 18% input assumption for domestic household purchases before local sourcing. In this sensitivity the first funded specialist courses move from 2034 to 2035.

| Case 9 | Non-crude receipts | Investment | Closing FX |
|---|---:|---:|---:|
| 2034 | $11.62bn | $62.07bn | $0.00bn |
| 2035 | $11.38bn | $8.30bn | $2.24bn |
| 2038 | $49.66bn | $49.87bn | $2.52bn |
| 2045 | $27.63bn | $0.00bn | $4.36bn |
| 2050 | $12.79bn | $36.22bn | $0.00bn |

Investment falls to effectively zero in 2045. Debt arrears start in February 2049. Some specialist places first go unfunded in 2049 and no new tuition is paid in 2050. Closing FX in 2050 is $2.34m before rounding the table. Domestic producer cash cannot settle an overseas invoice on its own. The run changes import content throughout the period, so the training delay alone cannot explain the subsequent decline.

### From the grid to household orders

The 2026 domestic investment remaining after renewal enters 2027 plant at the study’s capital-to-output ratio. The gateway’s assumed 1.015 opening factor applies once. The `utilities` ledger uses monthly Baghdad temperatures from 2023–25 as the national study’s proxy for seasonal demand. It tracks imported power, generation linked to oil volume, losses, essential loads and off-peak work. The unmetered plant calculation uses the annual mean of monthly power and process-water availability. Only a shift that raises that month’s usable capacity adds output. A missed summer load can therefore coexist with a year-round production estimate.

New grid orders respond to observed peak loads, population, care and machinery demand, and the decline of existing supply. The calculation deducts stations under construction and those expected to remain in operation. `grid_load_per_investment` is now zero by default. It remains an optional stress for extra unmetered demand. The energy source file gives the construction price before the cost of local sourcing, imports and closure. Set `usd_per_kw` to override the source price.

**When does a station actually deliver power?** The `power_stations` ledger separates the first 45% invoice from the remaining 55%. Existing unpaid stages have priority. Domestic funds, machinery purchases, installation hours, usable power and water must all clear. The 2027 reference plan starts 52.62 GW with a $27.79bn first payment, including $14.03bn of imports. The second invoice totals $33.96bn. Only $24.69bn clears during 2028. The remaining work finishes in 2029, so the first new stations supply power in 2030. Nameplate capacity remains distinct from electricity delivered after operating costs, auxiliary loads, storage losses and transmission. Operating life is 15 years. These are assumptions for the national grid route. No site or procurement award is verified.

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
node web/match-accounts.mjs
node web/preview.mjs
node web/test-browser.mjs
```

Open `target/native-preview.html` directly to test a plan. The file embeds the Wasm module, catalogue and boundaries. Change the imported price multiplier and run again. Select the year, choose an area on the map and inspect the monthly accounts. Use **Run all 1,048,576 plans** to run the search locally. Each background worker handles its own policies. Cancel stops all workers. Open a result to inspect its lowest-HDI stress. Editing the assumptions clears the comparison. The JSON downloads include settings and results. Reset restores the reference settings. The desktop application runs with `target/release/cylinder-plan` and includes search, local SQL and GeoParquet exports. RustGIS is optional.

To test the full offline session in Chrome, run the native search below first. Install the optional browser driver into the ignored test directory. The driver is used only by this test.

```sh
npm install --ignore-scripts --no-save --no-audit --no-fund --prefix target/browser-tests playwright-core@1.66.1
node web/test-offline.mjs target/comparison
```

The test opens the local file in a fresh profile with network access disabled. It cancels a running search, restarts it, checks the full list of alternatives against the desktop run and downloads the comparison and one replay. Editing a price must clear the previous alternatives.

The desktop and browser check in `web/match-accounts.mjs` compares the 44 replay ledgers field by field, including payment counterparties and units. It checks that the two builds implement the same calculation.

The [reference data](tests/reference/README.md) are confined to tests. The command `node web/check.mjs` writes a readable comparison in `target/national-check.md`, the inventory in `target/native-check.json` and two difference files. `target/national-differences.csv` covers twelve annual measures across all configurations. `target/monthly-differences.csv` checks 48 comparable fields from the reference plan over 288 months, including equipment imports and the amount set aside for dividends. The report identifies the first difference for each field. It reports missing fields and mismatched values separately. Running `node web/check.mjs --release` **must fail while any difference remains**. The packaging script checks before creating a distribution, and the planner workflow withholds artifacts. No Pages deployment is enabled.

## Follow a payment or an order

| Question | Where to check |
|---|---|
| What reaches a household? | `household_deliveries` separates ten purchase categories and records physical minima where supplied. Optional preferences cannot remove the protected food or clothing orders. `regional_provision` covers every month and all 18 reporting areas. |
| Who benefits from automation? | `automation` follows paid equipment for 12 tasks. Its operating life, downtime, errors, review, technical support, power and water determine usable hours. `worker_roles` reports paid work, reassignment and exposed earnings. `resident_provision` separates the equal basic order, targeted support, dividends and elective purchases. |
| Where does the import bill fall? | `sourcing` assigns spare plant and qualified tooling across five uses, retaining imported materials and specialist parts. Maturity uses the previous year’s share of machinery supplied locally, equipment borrowing and missed basic orders. |
| What creates a dinar? | `monthly` links new issue to qualifying domestic deliveries. Growth in previously settled local orders per person drives further requests. Optional issue cannot feed its own future demand. The wallet draws only on available receipts and opening savings. |
| Who receives public payments? | `treasury` separates oil proceeds, taxes, domestic borrowing, reserves and payments. It tracks unpaid salaries, pensions, transfers, interest and service invoices through later settlement. |
| What does a service require? | `public_services` prices 94 active activities each year, including paid and voluntary time, materials, imported equipment, energy and water. `tasks` compares shared AI bids. A quote alone creates no expenditure. |
| How does money move? | `transactions` records each payer and recipient. USD and IQD are valuations of the same payment. Count it once in its settlement currency. Amounts below the comparison precision of 0.0000001 million USD are omitted from the journal only. |
| What remains available? | `cash_checks` reconciles changes in wallets, FX, issue, bank and insurance balances. Closing producer cash must agree with the sum of the actual journal entries. Unpaid renewal reserves and loan proceeds cannot be distributed. Inspect `unfunded_cash_m` before treating any plan as financed. |
| Who gets a late payment? | `claims` keeps the original due month and reporting shares for unpaid public wages, pensions and transfers. Catch-up payments settle oldest bills first. Missed protected orders are recorded separately after deliveries. Disability and care supplements stay with eligible recipients. The national accounts have no individual claimant register or mechanism yet for fulfilling those missed orders later. |
| Who keeps the proceeds? | `transition_support` follows reserve calls, collections, payments and outstanding claims. The calculation reserves a dividend from net proceeds for the following month. The circulation account tracks existing balances through wages, spending and redemption. |
| What needs foreign currency? | `domestic_account` distinguishes real use from nominal issue. `foreign_account` separates export receipts, operating inputs, consumer imports, imported equipment, borrowing and debt service. `personal_fx` keeps private balances and voluntary conversions separate. |
| Which investments open? | `industrial_funding` follows requested, paid and deferred equipment invoices. Equipment principal starts in the opening year. Emergency draws amortise from the next month. `construction` records later commissioning. `production` covers 60 catalogue lines, nine routes, six freight lanes, six processing options and 39 ventures. |
| How do services change? | `services` tracks annual places, invoices and estimated outcomes. `economic_path` and `settlement` hold annual results and monthly cash flows. The browser calls the annual table `years`. Read the [HDI limitations](../national/HDI.md). |

The native runs include all national population totals over 288 months. No sample population is extrapolated. National totals do not identify individual residents or prove they received services. Private records, banks and payment applications stay disconnected.

## Search and reproduce

```sh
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

In the current development search, 224 frontier policies share 224 distinct combinations of the six reported objectives. Multiple policies can tie. The browser keeps all choices accessible and counts distinct results before display rounding.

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
