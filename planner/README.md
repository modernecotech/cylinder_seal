# Cylinder Seal national planner

**Development build. Public release is on hold.** This branch runs a native Rust calculation on a desktop and in the browser through WebAssembly. Both start with Iraqi source inputs. Changing a price, credit offer or demand assumption runs the calculation again. Neither target needs Python, a database server or an application server.

The [national research study](../national/README.md) remains the reference. The native calculation still omits parts of that study. The results here are useful for debugging and cannot yet support a policy recommendation.

## National comparison

Plan **991487** uses the shared terminal, local supplier support, locally managed technology, visitor expansion and the higher mature dividend share. Compare these whole-country results before interpreting the million-case search. The last row covers 2027–2050. All other rows refer to 2050. Money is in constant 2024 US dollars except where IQD is specified.

| Measure | National study | Rust development build |
|---|---:|---:|
| Residents | 71.93 million | 71.93 million |
| Household purchases | $5,464bn | $3,266bn |
| Investment | $4,728bn | $1,190bn |
| Non-crude receipts | $1,516bn | $1,557bn |
| Closing foreign reserves | $2,953bn | $7,315bn |
| December dividend per resident | 2,395,530 IQD | 0 IQD |
| Months with wider gaps in provision | 131 | 216 |

The national check compares twelve measures in each year of all 32 economic configurations. **2,472 of 9,216 values agree.** The reference plan also has 51 ledgers containing 77,530 records. Of these ledgers, 47 have missing fields or records in Rust, three have different values and one matches. The passing personal FX ledger represents an empty private register with national flows. It establishes no individual entitlement.

The largest work outstanding concerns the order in which production, supplier substitution, government payments, wages, taxes and investment settle. The native planner still quotes some contracts annually, infers technology sourcing from purchased equipment and consolidates producers and household wallets. It lacks the national transaction journal, detailed producer and buyer records, several physical processes and private register handling. The native price path can generate strong deflation. National supply, quality, waiting time and a resident’s actual access are separate questions. Missing local observations remain unverified.

For example, remove all export receipts and loans. The development calculation spends the opening $40bn of FX by the end of May 2027. It first misses basic orders in June. Reopening emergency credit can keep orders funded through debt arrears. Inspect both the failed orders and the unpaid liabilities before drawing a conclusion.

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
node web/preview.mjs
node web/test-browser.mjs
```

Open `target/native-preview.html` directly to test a plan. The file embeds the Wasm module, catalogue and boundaries. Change the imported price multiplier and run again. Select the year, choose an area on the map and inspect the monthly accounts. Use **Run all 1,048,576 plans** to run the search locally. Each background worker handles its own policies. Cancel stops all workers. Open a result to inspect its lowest-HDI stress. Editing the assumptions clears the comparison. The JSON downloads include settings and results. Reset restores the reference settings. The desktop application runs with `target/release/cylinder-plan` and includes search, local SQL and GeoParquet exports. RustGIS is optional.

The [reference data](tests/reference/README.md) are confined to tests. The command `node web/check.mjs` writes `target/native-check.json` and `target/national-differences.csv`. It reports missing fields and mismatched values separately. Running `node web/check.mjs --release` **must fail while any difference remains**. The packaging script checks before creating a distribution, and the planner workflow withholds artifacts. No Pages deployment is enabled.

## Follow a payment or an order

| Question | Where to check |
|---|---|
| What reaches a household? | `household_deliveries` separates ten purchase categories and records physical minima where supplied. Optional preferences cannot remove the protected food or clothing orders. `regional_provision` covers every month and all 18 reporting areas. |
| What creates a dinar? | `monthly` links new issue to qualifying domestic deliveries. Growth in previously settled local orders per person drives further requests. Optional issue cannot feed its own future demand. The wallet draws only on available receipts and opening savings. |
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
node web/match-search.mjs target/comparison
target/release/cylinder-plan desktop --results target/comparison
target/release/cylinder-plan trace 'Silica sands' --depth 2
target/release/cylinder-plan sql 'SELECT year,residents_m,household_bn FROM annual WHERE pathway=31 ORDER BY year'
target/release/cylinder-plan assumptions > target/settings.json
target/release/cylinder-plan --grid target/settings.json replay 991487 target/changed
```

The 8,192 policies each run under 128 service stresses. This gives 1,048,576 separate calculations and 301,989,888 monthly settlements. The search retains summary measures for each combination in Parquet. A replay reconstructs the detailed ledgers from the catalogue and selected settings. A policy reaches the frontier if it passes monthly funding and basic orders in all stresses and no passing alternative improves an objective without worsening another. The objectives use mean and worst HDI, provision gaps, household purchases, minimum cash and final net FX.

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
