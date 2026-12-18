# Cylinder Seal national planner

**Development build. Public release is on hold.** This branch runs a native Rust calculation on a desktop and in the browser through WebAssembly. Both start with Iraqi source inputs. Changing a price, credit offer or demand assumption runs the calculation again. Neither target needs Python, a database server or an application server.

The [national research study](../national/README.md) remains the reference. The native calculation still omits parts of that study. The results here are useful for debugging and cannot yet support a policy recommendation.

## National comparison

Plan **991487** uses the shared terminal, local supplier support, locally managed technology, visitor expansion and the higher mature dividend share. Compare these whole-country results before interpreting the million-case search. The last row covers 2027–2050. All other rows refer to 2050. Money is in constant 2024 US dollars except where IQD is specified.

| Measure | National study | Rust development build |
|---|---:|---:|
| Residents | 71.93 million | 71.93 million |
| Household purchases | $5,464bn | $3,104bn |
| Investment | $4,728bn | $994bn |
| Non-crude receipts | $1,516bn | $1,508bn |
| Closing foreign reserves | $2,953bn | $5,888bn |
| December dividend per resident | 2,395,530 IQD | 0 IQD |
| Months with wider gaps in provision | 131 | 228 |

The national check compares twelve measures in each year of all 32 economic configurations. **2,464 of 9,216 values agree**, down from 2,472 before the public accounts and capacity corrections. All 768 population and basic-order gap counts agree. No annual household purchase, GDP, investment, HDI or dividend values match yet. The reference plan has 51 ledgers containing 77,530 records. Of these, 45 have missing fields or records in Rust and four have different values. Two match in full, the 168 task quotes and 288 personal FX records. Those FX records describe national flows with an empty private register.

### Where the paths separate

* **January 2027.** Both versions calculate $12,080.76m in usable domestic capacity, $7,888.47m in current production-backed issue, $5,381.23m in consumer imports and $13,269.70m in household purchases. The first difference in imports is entirely in capital equipment. Rust pays $6,482.82m against the study’s $6,659.12m. This leaves an extra $176.30m in FX. Rust also reserves $619.06m for next month’s dividend where the study reserves zero. Matching payroll and earlier transfers does not settle the question of how much can be distributed.
* **Public accounts.** Given the study’s invoices, taxes, bank flows and eligible outstanding issue, the Rust Treasury reproduces ten monthly measures over 288 months. The integrated run has to generate those inputs itself. Plant capacity committed to installation is no longer available for a second sale in the same month. Public payroll, pensions and transfers now enter household receipts separately. These changes affect later orders and investment.
* **Solvency.** Removing export receipts and loans exhausts the opening $40bn of FX by the end of October 2027. Basic orders first fall short in November and fail in 278 of 288 months. Reopening loans without restoring receipts preserves the basic orders in the calculation but generates external arrears from December 2027.
* **Imported inputs.** The reference charges specific import invoices for consumer purchases, exported production, services, equipment and oil operations. The previous build added 18% foreign content to domestic household orders before adjusting for localisation. That extra assumption is now a separate stress, case 9. It brings 2050 non-crude receipts down from $1,508bn to $76bn, with debt service in arrears. Missing supplier bills of materials make the actual requirement uncertain. Neither endpoint is a forecast.

The native planner still quotes some contracts annually, infers technology sourcing from equipment purchases and consolidates producers and household wallets. Its journal covers only part of the study. Detailed supplier substitution, buyer records, care staffing, physical processes, private registers and the sequencing of investment and settlement remain incomplete. Its prices can fall sharply. Passing the basic order test in all 288 months does not establish local availability, quality or waiting times.

### From the grid to household orders

The 2026 domestic investment remaining after renewal enters 2027 plant at the study’s capital-to-output ratio. The gateway’s assumed 1.015 opening factor applies once. The `utilities` ledger uses monthly Baghdad temperatures from 2023–25 as the national study’s proxy for seasonal demand. It tracks imported power, generation linked to oil volume, losses, essential loads and off-peak work. The unmetered plant calculation uses the annual mean of monthly power and process-water availability. Only a shift that raises that month’s usable capacity adds output. A missed summer load can therefore coexist with a year-round production estimate.

New grid orders respond to projected peak demand. They enter supply only after funding and commissioning two years later. The development calculation uses the opening fleet’s net energy per MW for new stations and estimates extra load from paid investment. The detailed technology, storage, service and construction meters are still incomplete. Water availability is tested each month after environmental releases. Municipal and process demand precede irrigation. Changing `river_inflow`, `cooling_demand` or `flexible_power` reruns these calculations.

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

The desktop and browser check in `web/match-accounts.mjs` compares the 19 replay ledgers field by field, including payment counterparties and units. It checks that the two builds implement the same calculation.

The [reference data](tests/reference/README.md) are confined to tests. The command `node web/check.mjs` writes `target/native-check.json` and two difference files. `target/national-differences.csv` covers twelve annual measures across all configurations. `target/monthly-differences.csv` checks 26 comparable fields from the reference plan over 288 months, including equipment imports and the amount set aside for dividends. The report identifies the first difference for each field. It reports missing fields and mismatched values separately. Running `node web/check.mjs --release` **must fail while any difference remains**. The packaging script checks before creating a distribution, and the planner workflow withholds artifacts. No Pages deployment is enabled.

## Follow a payment or an order

| Question | Where to check |
|---|---|
| What reaches a household? | `household_deliveries` separates ten purchase categories and records physical minima where supplied. Optional preferences cannot remove the protected food or clothing orders. `regional_provision` covers every month and all 18 reporting areas. |
| What creates a dinar? | `monthly` links new issue to qualifying domestic deliveries. Growth in previously settled local orders per person drives further requests. Optional issue cannot feed its own future demand. The wallet draws only on available receipts and opening savings. |
| Who receives public payments? | `treasury` separates oil proceeds, taxes, domestic borrowing, reserves and payments. It tracks unpaid salaries, pensions, transfers, interest and service invoices through later settlement. |
| What does a service require? | `public_services` prices 94 active activities each year, including paid and voluntary time, materials, imported equipment, energy and water. `tasks` compares shared AI bids. A quote alone creates no expenditure. |
| How does money move? | `transactions` records each payer and recipient. USD and IQD are valuations of the same payment. Count it once in its settlement currency. Amounts below the comparison precision of 0.0000001 million USD are omitted from the journal only. |
| What remains available? | `cash_checks` reconciles changes in wallets, FX, issue, bank and insurance balances. It explains how consolidated producer cash differs from investable earnings after provisions, investment, credit, public work, imports and losses. Inspect `unfunded_cash_m` before treating any plan as financed. |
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

The ten economic cases run separately across 32 national configurations. The 8,192 policies each run under 128 service stresses. This gives 1,048,576 separate calculations and 301,989,888 monthly settlements. The search retains summary measures for each combination in Parquet. A replay reconstructs the detailed ledgers from the catalogue and selected settings. The search screens for basic orders, nonnegative FX reserves and no external debt arrears across all stresses. It does not screen out producer cash deficits or Treasury arrears. A policy reaches the frontier if it passes this screen and no other passing alternative improves an objective without worsening another. The objectives use mean and worst HDI, provision gaps, household purchases, minimum cash and final net FX.

In the current development search, 512 frontier policies share 56 distinct combinations of the six reported objectives. Multiple policies can tie. The browser keeps all choices accessible and counts distinct results before display rounding.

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
