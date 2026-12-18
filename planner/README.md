# Plan Iraq on one computer

**What changes for a family when Iraq builds locally, trades more freely or chooses a different way to deliver services?** Explore those decisions together from 2027 to 2050. Each run covers the national population and reconciles its accounts. Estimates of local reach use all 18 census reporting areas. Individual access, waiting times and life satisfaction remain unverified.

![Iraq’s 18 reporting areas and the six-centre service network in the offline planner](atlas.png)

## Open the application

In the extracted Linux package, open **cylinder-plan** or run `./cylinder-plan`. Keep the adjacent `iraq` folder. A writable folder beside it holds your exports. No database, web server, network connection, login, Python installation or payment account is required to use the planner. RustGIS is optional. The application has its own native map.

For a prebuilt copy, choose a successful [Offline national planner run](https://github.com/modernecotech/cylinder_seal/actions/workflows/planner.yml) and download the Linux x86-64 artifact. Extract both the GitHub zip and the tar.gz inside it. The build requires a compatible Linux desktop with OpenGL. To build from the repository, use the commands below.

1. Select **Hub distance** on the national atlas, choose six centres and select Anbar. Check which centre coordinates its mobile teams. Compare the travel costs and funded services in **Future Iraq**.
2. Change the year and use **Everyday life** to compare essentials, homes and actual purchases. Check December orders and dividends separately in **Digital dinar**.
3. In **Capabilities**, search for *Silica sands*. Follow a link to solar panels or photonics. Inspect the proposed qualifications, imported components and simulated sales. Links identify possibilities. Unverified reserves, skills or customers confer no extra output.
4. In **Optimisation**, change procurement, trade, dividend rules or visitor expansion. Keep uncertainty settings fixed for a matched comparison. Select five-year repayment and inspect the cash shortfall in **International**.
5. Use **Compare all** to run the full search locally. Select any policy in the results to examine its weakest HDI case. To open the bundled comparison immediately, run `./cylinder-plan desktop --results comparison`.
6. **Export this plan** writes the assumptions, annual economic path, product sales, 288 monthly settlements, annual service accounts, a readable report and a GeoParquet layer in a fresh folder. **Open in RustGIS** also launches a local `rustgis` executable on PATH. If `rustgis-cli` is present it styles and labels a local project first. The exported layer works independently.

## What the default search found

**Every path covers the basic order. All have 131 or 132 months of wider gaps** involving housing, water, power, care or public services. Of 1,048,576 combinations, 589,824 also kept closing FX nonnegative every month. Only 11,232 cleared both those tests and the conditional 0.992 HDI planning threshold in 2050. The strongest worst-case HDI across the stress grid was about 0.887. Meeting the target under favourable assumptions leaves a large gap under weaker delivery.

| Equipment repayment | Economic paths clearing monthly FX | Lowest monthly closing reserves across paths, USD bn |
|---|---:|---:|
| Original schedule | 32 of 32 | 3.79 |
| 5 years at 4% | 0 of 32 | −64.45 |
| 10 years at 4% | 8 of 32 | −2.59 |
| 15 years at 4% | 32 of 32 | 24.60 |

The alternatives keep imports, credit draws, national output and customer payments fixed. Each draw repays equal principal starting the following month with monthly interest on the opening balance. A negative close identifies the financing gap if Iraq attempted those purchases. Later months remain visible for diagnosis. Outstanding principal is deducted from ending reserves in the comparison. Longer loans also incur interest. These tests provide no lender commitments or interest rate forecasts.

## How the pieces fit

| Stage | Calculation and scope |
|---|---|
| National economy | The existing [monthly solver](https://github.com/modernecotech/cylinder_seal/blob/main/national/SETTLEMENT.md) runs all 32 combinations of five decisions. Each run settles the whole country for 288 months. The package includes the audited paths, 768 annual accounts and 52,992 product-year records. |
| Local data | Rust packs Arrow tables into compressed Parquet. SHA-256 digests identify the data. The package includes coordinates, census weights, solar observations, the resource and product register, corridor and workshop bids and follow-on ventures. |
| Relationships | Petgraph loads the typed links in `relationships.parquet`. The 75 resources, 60 catalogue products and proposed follow-on lines link to capabilities, networks, qualifications and possible buyers. A link is a hypothesis until tested against the accounts. |
| Geography | GeoArrow produces point and polygon GeoParquet. The application triangulates the local map once. A population-weighted greedy search adds the next centre that most reduces mean straight-line distance, then assigns each area to its closest selected centre. |
| Native replay | Rust independently checks monthly FX, principal, IQD issuance and retirement, the annual totals and the original health and education calculations. Monthly exports include oil. The annual `exports_bn` column excludes it. |
| Search | Rayon evaluates 8,192 whole-country policies under 128 common stresses. The engine reuses the matching economic path and repayment schedule. It recomputes annual funded services, completed schooling, accumulated health exposure and HDI for each combination. DataFusion runs local read-only SQL over the tables. |

**The 1,048,576 results share 32 fully settled economies.** A new macroeconomic rule or change in the underlying investment, production, household or import responses requires regenerating those paths with Python. The Rust service tests spend within existing monthly contracts. They neither mint additional dinars nor change the original procurement and production schedules. The independent financing test does not feed a shortfall back into household demand. The full economic solver remains the reference for any proposed policy change.

## Decisions and assumptions

The scenario ID is `policy + 8192 × stress`. The switches below use the low five bits of the policy number. Each depends on the same [workshop and culture plan](https://github.com/modernecotech/cylinder_seal/blob/main/national/TRANSIT_WORK.md) with common tender funding.

| Bit value | Off | On |
|---:|---|---|
| 1 | Transit alone | Shared-terminal processing |
| 2 | Direct supplier bids | Shared ordering and repair support |
| 4 | Import complete systems | Locally managed AI and robotics |
| 8 | Existing visitor route rules | Expand visitor routes |
| 16 | Mature resident surplus share of 30% | Mature share of 50% |

The next four pairs of policy bits choose 1, 6, 12 or 18 hubs, one to four additional school rotations, one of four assignment priorities and one of the four financing options above. The default plan **991487** uses all five switches, 18 centres, two rotations, proportional assignment and original payment terms. Additional rotations are hypothetical and need qualified staff.

Stress settings vary the price of service bids, adult take-up and available providers independently at four levels each. Two paired assumptions vary course completion and the life expectancy response together. They are sensitivities without assigned probabilities. Use `assumptions` to inspect the grid and `--grid` to substitute your own values. The grid lists experiments and sets no national production or currency ceiling.

* Each complete year draws at most twelve times the smallest monthly invoice. Costs use constant 2024 USD equivalents. The source quotes are $80 per health year and $700 per learner year. The default logistics test adds $1m annually per coordinating hub and $0.025 per person-kilometre of return travel, both hypothetical. Local trips within a reporting area are unknown. Unassigned invoices stay visible and cannot fund a second programme.
* The alternatives divide the same contracts proportionally or prioritise health, school-age learners or returning adults. Accredited completions accumulate after demographic attrition. Health gains enter the following year. [HDI methodology and limits](https://github.com/modernecotech/cylinder_seal/blob/main/national/HDI.md) explain the proxy income, comparison with Norway and missing evidence.
* The frontier retains policies that pass all monthly basic-order and FX tests and for which no other passing choice improves at least one objective without worsening another. Objectives include worst and mean HDI, fewer wider gaps, cumulative purchases, minimum closing FX and final reserves less equipment principal. Comparison rounds at nine decimals, equivalent to one dollar for cash in billions. The default frontier has 160 entries. No composite score picks a winner.
* The geography uses 46,118,793 census residents with Halabja included in Sulaymaniyah. The map carries those shares forward for the stated national population. Boundaries come from [geoBoundaries and Wikimedia Commons, IRQ-ADM1-90741666](https://www.geoboundaries.org/api/current/gbOpen/IRQ/ADM1/), CC0 1.0, using the [repository source snapshot](https://github.com/modernecotech/cylinder_seal/blob/main/national/inputs/sources.json). [Area centre and solar sources](https://github.com/modernecotech/cylinder_seal/blob/main/national/atlas/REGISTER.md) describe the observations. Distances omit road detours, schedules and within-area access.

## Run locally

The supplied package includes a comparison and a six-centre export. Commands that write results require a new folder to protect earlier runs. Use `--data` for another portable input directory.

```sh
./cylinder-plan verify
./cylinder-plan trace 'Silica sands' --depth 2
./cylinder-plan search my-search
./cylinder-plan replay 991423 my-plan
./cylinder-plan sql 'SELECT year, residents_m, household_bn FROM annual WHERE pathway=31 ORDER BY year'
./cylinder-plan sql --results my-search 'SELECT credit, count(*) AS runs, sum(cash_and_basic_pass) AS funded FROM scenarios GROUP BY credit ORDER BY credit'
./cylinder-plan assumptions > assumptions.json
./cylinder-plan --grid assumptions.json search another-search
```

The embedded SQL tables are `areas`, `resources`, `sectors`, `products`, `workshops`, `corridors`, `ventures`, `relationships`, `production`, `annual` and `monthly`. Add `--results` to register `scenarios`. USD-equivalent amounts use suffixes `_m` for millions and `_bn` for billions. IQD trillions are marked `_iqd_tn`. In the search summary `net_fx_bn` is final reserves less outstanding bridge debt. In product records it is the product's net foreign earnings. The original annual accounts retain their original credit terms. Use `settlement.csv` for changes to repayments.

## Build and reproduce the package

From the repository's `planner/` directory use Rust 1.100 and a native desktop toolchain. The separate Cargo workspace keeps payment dependencies out of the planner. First compilation needs the locked crates installed or downloaded. The following checks use Python 3.13 only for authoring and verification.

```sh
cargo build --locked --release
cargo test --locked
target/release/cylinder-plan verify
python3 -B prepare.py target/source --jobs 3
target/release/cylinder-plan pack target/source target/rebuilt
diff -qr iraq target/rebuilt
bash package.sh target/portable
```

The boundary GeoJSON is a maintained input copied during preparation. The other data files are generated. The build checks the two matched freight paths against the published accounts. The package check cross-references every scenario ID, every policy, the frontier and five complete replays. Run `target/release/cylinder-plan` from this directory to use the tracked package directly.
