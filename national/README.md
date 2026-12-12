# Iraq national development and economic transition

**What can Iraq afford while keeping services and livelihoods going?** The first national study compares how seven uses of the same annual capital allowance change income, jobs, service access, financing, imports, water and electricity. It starts with a country account and carries the Baghdad city and railway simulation inside it.

Open `results/index.html` in the extracted edition. Select a package, a shock and a year. Select a governorate with the map, keyboard or list. The national comparison holds the shock and year fixed. Expand the 25-year comparison to inspect cumulative effects. The [programme](PROGRAMME.md) defines what further evidence each release needs. The [methods](METHODS.md) explain units, equations and limits.

## How to read the first experiment

This is a reproducible scenario prototype. It has no spending authority. The illustrative ceiling reallocates **$1 billion a year for 2027–51** within a frozen real central spending plan. The same proposed full Baghdad railway is in every case, including continuation. The comparison isolates the additional portfolio decision. It cannot establish whether to build the railway.

The table uses the central case and shows changes from continuation across 25 years. Positive bill relief means households pay less. Job-years count an additional occupied position for one year. Changes in water and power refer to demand. The operator gap is the cash needed before replacement, without an assumed public rescue. Sums are undiscounted, in constant scenario dollars.

| Package | New capital $bn | Extra job-years | Bill relief $bn | Imports Δ $bn | Public financing Δ $bn | Load Δ TWh | Water Δ km³ | Operator gap $bn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Maintenance | 16.92 | 810,741 | 1.76 | −2.42 | −0.47 | −38.19 | 0.03 | 0 |
| Cooling | 16.89 | 687,682 | 1.09 | 0.54 | 0 | −66.46 | 0.04 | 4.80 |
| Food and water | 11.84 | 755,285 | −2.23 | −3.01 | −0.83 | −2.58 | −22.28 | 0 |
| Storage | 15.29 | 599,800 | −0.92 | 7.14 | −2.18 | 0 | 0.04 | 0 |
| People and culture | 8.09 | 770,926 | 0 | 0.58 | −0.42 | 7.75 | 0.05 | 3.22 |
| Mixed | 14.33 | 725,126 | −0.78 | 1.15 | −0.99 | −17.85 | −8.30 | 1.82 |

The mixed case improves water demand, electricity demand and the fraction of power served together in all 25 years. It also raises household bills under the assumed user fees. About $9.07bn remains with existing work and $1.59bn goes to training, overlap and income protection. Inspect the individual losses before treating lower public borrowing as a saving. The fiscal comparison does **not** buy out those losses.

Under the commercial screen the cooling proposals receive no new capital. The assumed fees fail to cover the full operating and replacement cost. A service can still warrant public support, but the support would need funding. Under the oil shock, ordinary capital deferrals cannot protect all existing service payments. Every package needs a wider fiscal response. The grid, service, worker, spending and import paths after a breach describe requirements conditional on filling the gaps.

## Can bills be paid on time?

Version 1.1 adds a **Payment timing** view and a **Lower public oil receipts** scenario. The study now covers seven packages and eleven scenarios. All original comparisons remain available.

- **Historical test.** Across the [Central Bank of Iraq bulletins](https://cbi.iq/page/142), the federal deficit increased from IQD 9.753 trillion in 2024 to IQD 17.043 trillion in 2025. Repeating the prior year's monthly pattern produced an average monthly financing error of IQD 4.95 trillion in absolute terms. Dividing the same annual totals evenly produced IQD 2.51 trillion. Neither rule anticipated the annual change.
- **Payment dates.** Select Mixed, Central, 2035. With the 2025 receipt pattern and even investment instalments, unpaid bills peak at $860 million in May and clear by December. Using the 2025 pattern for both receipts and ordinary investment avoids the shortfall at the same annual cost. The test fixes borrowing dates and preserves the railway and portfolio allocations.
- **Persistent shortfall.** Select Lower public oil receipts. All seven packages accumulate arrears when treasury oil receipts fall 13.47% below baseline for five years while crude exports hold steady. In Mixed, year-end unpaid bills reach $9.65bn in 2034. They clear in 2036. New portfolio investment resumes in 2037. The duration, financing limits and protection of existing obligations are scenario choices.

The [replay method](METHODS.md#federal-budget-replay-and-payment-dates) explains the scope of federal accounts, changes in domestic debt, signed revisions and the optional source-file check. The historical values are in nominal dinars. Only timing shares and the scale of the receipts shock enter the separate dollar experiments.

## Reproduce or challenge a result

Python 3.11+ and the standard library suffice. Run in this directory. Use a fresh output name for each study.

```sh
python3 -B -m unittest -v
python3 -B run.py my-study
python3 -B run.py --verify my-study
```

To reproduce the packaged edition, verify `results`, build a second directory with the same interpreter, then compare the receipts with `diff results/receipt.json my-study/receipt.json`. Input and output SHA-256 hashes, row counts and maximum balance errors are recorded. The receipt detects changed files against that record. It is neither a signature nor independent validation.

Change the weights in [policy.json](inputs/policy.json) in a copy, keeping continuation first and each funded package at 100%. Set a different common ceiling, technology path or adverse assumptions. [Industry inputs](inputs/industries.csv) hold prices, customers and requirements. The [source register](inputs/sources.json) gives scope and dates. Core runs use checked local copies, with no calls to external services. With all sibling checkouts available, `python3 -B sync_inputs.py` checks them against the pinned snapshots. Only use `--refresh` to intentionally import reviewed changes from the companion projects, then rerun the tests and review output differences.

## Find the evidence

| Output in the generated directory | What to inspect |
|---|---|
| baseline.csv, historical.csv | Opening accounts, boundary differences, persistence errors and Baghdad station comparison |
| fiscal-history.csv, fiscal-checks.csv | Monthly federal flows, debt changes, 2025 errors and annual publication differences in IQD millions |
| liquidity.csv, payment-timing.csv | Annual and monthly payment tests in USD millions, including temporary delays and unpaid balances |
| comparison.csv, annual.csv | Full-period changes and annual national indicators by package and scenario |
| monthly.csv, transactions.csv | 300 months per case, physical balances, counterparties, closing debt and shortfalls |
| regions.csv, households.csv | Area allocations, synthetic household groups, work incentives and ownership |
| applications.csv, firms.csv | Annual requests, binding constraints, capital stock, fees, costs, cash and provision for replacement |
| tasks.csv | Occupation-level task time, review, rework and lost junior roles |
| cooling.csv, storage.csv | Building and climate comparisons, pathway costs, service type and qualification assumptions |

The interactive reader is in English. Independent Arabic and Kurdish review, local surveys and external validation remain open. The previously released city reader retains its own languages, controls and scope.

## Download or check a repository build

Select a successful [main workflow](https://github.com/modernecotech/cylinder_seal/actions/workflows/ci.yml?query=branch%3Amain) and download the **Iraq-National-Transition** artifact while retained. Extract the whole folder before opening `results/index.html`. If the artifact has expired, build from the same commit with Python 3.13 using the commands above.

The [snapshot manifest](inputs/snapshots.json) records four companion commits and both upstream and local hashes. The optional sibling check reads the committed files, verifies working copies and runs the reviewed OpenSourceRail exporter. It rejects any mismatch between the railway source and EcoCollect's R2 network. The standalone study checks its own snapshot hashes, then matches the phased capital and energy quantities against that network. Keep the twelve-year case separate from the Airport service experiment.

The OpenSourceDataCentre calculator and platform-automation checks carry the [Apache 2.0 licence](Apache-2.0.txt). The example tariff and workload profile are attributed to [OpenSourceDataCentre](https://github.com/modernecotech/OpenSourceDataCentre/blob/05eb0eefd3229a198e62c45b32e2d651fee95673/LICENSE.md) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [source register](inputs/sources.json) identifies the EcoCollect study, OpenSourceRail planning figures, weather observations, map and statistical sources.
