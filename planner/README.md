# Plan Iraq on one computer

**What changes for a family when Iraq builds locally, trades more freely or chooses a different way to deliver services?** Explore those decisions together from 2027 to 2050. Each plan starts from Iraqi inputs and settles the national population over 288 months. The new Rust engine builds its own economy. [Compare its assumptions and results with the Python study](#comparison-with-the-national-research-model). Estimates of local reach use all 18 census reporting areas. Individual access, waiting times and life satisfaction remain unverified.

![Iraq’s 18 reporting areas and the six-centre service network in the offline planner](atlas.png)

## Open the application

In the extracted Linux package, open **cylinder-plan** or run `./cylinder-plan`. Keep the adjacent `iraq` folder. A writable folder beside it holds your exports. No database, web server, network connection, login, Python installation or payment account is required to use the planner. RustGIS is optional. The application has its own native map.

For a prebuilt copy, choose a successful [Offline national planner run](https://github.com/modernecotech/cylinder_seal/actions/workflows/planner.yml) and download the Linux x86-64 artifact. Extract both the GitHub zip and the tar.gz inside it. The build requires a compatible Linux desktop with OpenGL. To build from the repository, use the commands below.

1. Select **Hub distance** on the national atlas, choose six centres and select Anbar. Check which centre coordinates its mobile teams. Compare the travel costs and funded services in **Future Iraq**.
2. Change the year and use **Everyday life** to compare essentials, homes and actual purchases. Check December orders and dividends separately in **Digital dinar**.
3. In **Capabilities**, search for *Silica sands*. Follow a link to solar panels or photonics. Inspect the proposed qualifications, imported components and simulated sales. Links identify possibilities. Unverified reserves, skills or customers confer no extra output.
4. In **Optimisation**, change procurement, trade, dividend rules or visitor expansion. Keep uncertainty settings fixed for a matched comparison. Select five-year repayment and inspect borrowing, repayments and arrears in **International**. Use **Economic test** to remove new buyers or loans. A changed test clears any comparisons made on different assumptions.
5. Use **Compare all** to run the full search locally. Select any policy in the results to examine its weakest HDI case. To open the bundled comparison immediately, run `./cylinder-plan desktop --results comparison`.
6. **Export this plan** writes the assumptions, annual economic path, product sales, 288 monthly settlements, annual service accounts, a readable report and a GeoParquet layer in a fresh folder. **Open in RustGIS** also launches a local `rustgis` executable on PATH. If `rustgis-cli` is present it styles and labels a local project first. The exported layer works independently.

## What the default search found

**All 1,048,576 combinations pay the basic order and service debt within the default market assumptions. Every one has between 192 and 216 months of wider provision gaps.** Meeting the national financial test cannot establish that residents received an adequate home or timely treatment. The highest conditional 2050 HDI in this search was 0.9797, below the 0.992 planning test. The strongest worst-case HDI over the 128 service stresses was 0.8730. The search retains 27 alternatives.

The default **991487** plan pays a basic domestic order of 242,350 IQD per resident in December 2050. The separate 3,214,016 IQD dividend depends on the prior year's simulated surplus. The model draws $280.98bn, repays all principal and pays $67.90bn interest across 2027–2050. Its lowest monthly close is zero. The very high projected receipts depend on hypothetical orders, rapid productivity growth and access to credit.

### What if demand or finance fails?

The desktop's **Economic test** and the command `stress` change the same assumptions. Each row below uses plan 991487. A gap means that an order goes unfilled or a scheduled payment goes unpaid. A later recovery leaves that failure in the record.

| Economic test | Months short of basic orders | Months with wider gaps | First debt arrears | 2050 purchases per resident | 2050 conditional HDI |
|---|---:|---:|---|---:|---:|
| As configured | 0 | 192 | None | $60,881 | 0.968 |
| No crude receipts | 0 | 288 | Jun 2027 | $2,220 | 0.561 |
| Half new demand | 0 | 180 | None | $46,250 | 0.975 |
| No new buyers | 0 | 228 | Jan 2046 | $2,220 | 0.867 |
| No equipment credit | 0 | 204 | None | $78,600 | 0.961 |
| Imports cost 50% more | 0 | 204 | None | $50,428 | 0.958 |
| No automation gain | 0 | 276 | None | $23,382 | 0.940 |
| No export receipts | 0 | 288 | Jun 2027 | $2,220 | 0.542 |
| No exports or loans | 283 | 288 | None | $0 | 0.467 |

Without export income, the model can still book emergency loans for essentials even after default. This is an explicit credit assumption. The plan fails the financing test. Removing that credit too exhausts coverage in June 2027. Less export demand can shorten service delays by freeing construction budgets. Deferring equipment borrowing can also raise late household purchases while delaying public provision. Treat these reversals as model behaviour to investigate.

## How the pieces fit

| Stage | Calculation and scope |
|---|---|
| Starting point | Rust packs the repository's national inputs, including demography, site costs, economic opening balances and industry links. SHA-256 digests identify the package. Annual, monthly and product outcomes are generated from those inputs. |
| Production | Each year chooses investment from outstanding bids and projected needs. Only paid bids enter the commissioning queues. Shared networks and specialist labour constrain the 60 catalogue lines, nine visitor routes, six freight lanes, six processing options and 39 follow-on ventures. The general tourism line stays empty to avoid counting trips twice. |
| Services | The selected centres, travel costs, tender price, service priorities and available premises determine funded places. Completions and school participation feed the next year's qualified labour supply. |
| Settlement | Twelve instalments each year account for oil, gross collections, imported inputs, credit, principal, interest, arrears and IQD. Unfunded construction loses capacity until a later bid succeeds. The annual accounts carry the chosen financing terms. |
| Geography | GeoArrow produces point and polygon GeoParquet. A population-weighted greedy search adds the next centre that most reduces mean straight-line distance. Each area goes to its closest selected centre. |
| Relationships | Petgraph links 75 resources, products, skills, markets and proposed ventures. The production calculation uses the industry, network, labour, price, supplier and parent-business records. A resource link alone establishes neither stock nor supply. |
| Search | Rayon runs 8,192 policies under 128 service stresses. Each case recomputes investment, production, orders and 288 monthly settlements. A sweep performs **301,989,888 monthly settlements**. Only summary records are retained for the sweep. Replay reconstructs the full accounts on demand. |

## Comparison with the national research model

The original [monthly research model](https://github.com/modernecotech/cylinder_seal/blob/main/national/SETTLEMENT.md) remains available. The offline planner is an independent, more aggregated formulation. **The two engines do not give interchangeable projections.** The comparison command matches the five policy switches over all 32 configurations and 24 years. It reports the signed differences on twelve measures. It never supplies the planner's inputs.

| Default configuration | Python study | Native planner |
|---|---:|---:|
| Population in 2050 | 71.93m | 71.93m |
| Household purchases in 2050 | $5,464bn | $4,379bn |
| Investment in 2050 | $4,728bn | $597bn |
| GDP in 2050 | $11,157bn | $5,953bn |
| Non-crude receipts in 2050 | $1,516bn | $1,530bn |
| Imports in 2050 | $895bn | $693bn |
| Closing reserves in 2050 | $2,953bn | $7,250bn |
| Conditional HDI in 2050 | 0.9949 | 0.9677 |
| Wider gap months across 2027–2050 | 131 | 192 |

The largest differences concern capital formation and foreign balances. Native projects use forward site orders and commissioning lags, an annual investment budget, a common financing fraction and domestic capacity augmented by the installed technology stock. National household demand, service capacity and prices are aggregated. The basic and wider tests have different definitions between engines. Several rules change together, so these differences cannot be attributed to Rust, a single intervention or greater economic accuracy. Neither result is a forecast.

## Decisions and assumptions

The scenario ID is `policy + 8192 × stress`. The switches below use the low five bits of the policy number. The [workshop and culture study](https://github.com/modernecotech/cylinder_seal/blob/main/national/TRANSIT_WORK.md) supplies the comparison design.

| Bit value | Off | On |
|---:|---|---|
| 1 | Transit alone | Shared-terminal processing |
| 2 | Direct supplier bids | Shared ordering and repair support |
| 4 | Import complete systems | Locally managed AI and robotics |
| 8 | Existing visitor route rules | Expand visitor routes |
| 16 | Mature resident surplus share of 30% | Mature share of 50% |

The next four pairs of policy bits choose 1, 6, 12 or 18 hubs, one to four additional school rotations, one of four assignment priorities and repayment over 12, 5, 10 or 15 years. The default plan **991487** uses all five switches, 18 centres, two rotations, proportional assignment and 12-year equipment terms at 4%. Additional rotations are hypothetical and need qualified staff.

Stress settings vary the price of service bids, adult take-up and available providers independently at four levels each. Two paired assumptions vary course completion and the life expectancy response together. They are sensitivities without assigned probabilities. Use `assumptions` to inspect the grid and `--grid` to substitute your own values. The grid lists experiments and sets no national production or currency ceiling.

* Domestic output, eligible issuance and residents' wallet spending are distinct. The $185 monthly basic order is independent of paid work. A domestic delivery may generate new IQD once. Imported final goods need FX. Optional orders use a share of spare domestic output. Wallet purchases use wages, savings, transition support, voluntary FX sales and the previous year's dividend. Supplier redemption reduces outstanding issue. A conversion creates no second export or production credit.
* Equipment lenders finance an assumed fraction of the invoice only where an FX gap remains after reserving for household orders. Principal starts the following month. Arrears carry forward and suspend new equipment lending. Essential imports have a separate emergency credit assumption. Outstanding principal and unpaid interest reduce final net FX. National capital budgets and operating surplus are scenario calculations. Borrowing offers, employer solvency and government appropriations are unverified.
* The country model uses the full WPP age totals each year. It represents national wage, protection, care and household flows in aggregate. The simulation has no linked individual rights, personal FX accounts, regional inventory, detailed physical bills of materials, lender underwriting or endogenous inflation. A person’s effective access and free time cannot be inferred. Prices are in constant 2024 dollars. Real market trials, site audits, measured outcomes and provider qualifications remain essential.
* Each complete year draws at most twelve times the smallest monthly invoice. Costs use constant 2024 USD equivalents. The source quotes are $80 per health year and $700 per learner year. The default logistics test adds $1m annually per coordinating hub and $0.025 per person-kilometre of return travel, both hypothetical. Local trips within a reporting area are unknown. Unassigned invoices stay visible and cannot fund a second programme.
* The alternatives divide the same contracts proportionally or prioritise health, school-age learners or returning adults. Accredited completions accumulate after demographic attrition. Health gains enter the following year. [HDI methodology and limits](https://github.com/modernecotech/cylinder_seal/blob/main/national/HDI.md) explain the proxy income, comparison with Norway and missing evidence.
* The frontier retains policies that pass all monthly basic-order and FX tests and for which no other passing choice improves at least one objective without worsening another. Objectives include worst and mean HDI, fewer wider gaps, cumulative purchases, minimum closing FX and final reserves less unpaid principal and interest. Comparison rounds at nine decimals, equivalent to one dollar for cash in billions. Each column other than the mean shows its own least favourable value across the 128 stresses. No composite score picks a winner.
* The geography uses 46,118,793 census residents with Halabja included in Sulaymaniyah. The map carries those shares forward for the stated national population. Boundaries come from [geoBoundaries and Wikimedia Commons, IRQ-ADM1-90741666](https://www.geoboundaries.org/api/current/gbOpen/IRQ/ADM1/), CC0 1.0, using the [repository source snapshot](https://github.com/modernecotech/cylinder_seal/blob/main/national/inputs/sources.json). [Area centre and solar sources](https://github.com/modernecotech/cylinder_seal/blob/main/national/atlas/REGISTER.md) describe the observations. Distances omit road detours, schedules and within-area access.

## Run locally

The supplied package includes a comparison, nine economic tests across all 32 configurations and a six-centre export. Commands that write results require a new folder to protect earlier runs. Use `--data` for another portable input directory.

```sh
./cylinder-plan verify
./cylinder-plan trace 'Silica sands' --depth 2
./cylinder-plan search my-search
./cylinder-plan stress my-stresses
./cylinder-plan --grid my-stresses/grid-8.json replay 991487 no-exports-or-loans
./cylinder-plan replay 991423 my-plan
./cylinder-plan sql 'SELECT year, residents_m, household_bn FROM annual WHERE pathway=31 ORDER BY year'
./cylinder-plan sql --results my-search 'SELECT credit, count(*) AS runs, sum(cash_and_basic_pass) AS funded FROM scenarios GROUP BY credit ORDER BY credit'
./cylinder-plan assumptions > assumptions.json
./cylinder-plan --grid assumptions.json search another-search
```

The embedded SQL tables include `demography`, `offers`, `sites`, `essentials`, `supplier_bids`, `areas`, `resources`, `sectors`, `products`, `workshops`, `corridors`, `ventures`, `relationships`, `production`, `annual` and `monthly`. Add `--results` to register `scenarios`. USD-equivalent amounts use suffixes `_m` for millions and `_bn` for billions. IQD trillions are marked `_iqd_tn`. In the search summary `net_fx_bn` is final reserves less outstanding bridge debt. In product records it is the product's net foreign earnings. The SQL tables `annual`, `monthly` and `production` materialise the 32 reference configurations at query time with the specified grid. For a particular ID use `replay`. It exports annual accounts, monthly settlements, service records, construction and production in CSV and Parquet. `grid.json` saves the actual assumptions. To query a custom search, pass its grid with `--grid my-search/grid.json`.

## Build and reproduce the package

From the repository's `planner/` directory use Rust 1.100 and a native desktop toolchain. The separate Cargo workspace keeps payment dependencies out of the planner. First compilation needs the locked crates installed or downloaded. The Rust commands work independently. Distribution assembly uses Python 3.13 to collect dependency notices and independently check search outputs. The final optional command also runs the older Python study.

```sh
cargo build --locked --release
cargo test --locked --release
target/release/cylinder-plan verify
target/release/cylinder-plan pack ../national target/rebuilt
diff -qr iraq target/rebuilt
bash package.sh target/portable
python3 -B compare_reference.py target/research-check --jobs 3
```

The boundary GeoJSON is a maintained input copied during preparation. The other data files are generated. The package check cross-references every scenario ID, every policy, the frontier and detailed replays. The optional comparison writes 9,216 paired values to `comparison.csv`. Run `target/release/cylinder-plan` from this directory to use the tracked package directly.
