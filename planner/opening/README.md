# Iraq’s first five years · Working instructions

**[Read the programme and financing tests](https://modernecotech.github.io/cylinder_seal/opening/)** · [Full roadmap through 2050](../GOVERNMENT.md) · [Funding cases](cases.csv) · [Monthly cash test](liquidity.csv) · [Source record](records.json) · [Blank package register](packages.csv)

This is a proposed method for turning the national simulation into decisions on public services, household security and investment. The [published programme](index.html) sets priorities and dates. This file describes how ministries, governorates and reviewers could replace the assumed amounts with actual work orders. No new public appropriation or authorised change to currency, benefits or wages is documented here.

Use [national decisions](../DECISIONS.md) to test responses to shortages and reconcile local project bills. The opening study below keeps its original case names. Its `oil_no_loans` case corresponds to `combined` in the decision comparison.

## The first budget submission

Submit two schedules for every district. The first maintains essential services and identifies each uncovered need under existing, confirmed funding. The second lists work that can start when named funding, staff, equipment or connections become available. Never assume that an unpriced service costs zero. Record urgent cases for immediate assistance even when the budget return is incomplete.

| Return due | Proposed accountable office | Deliverable and costing basis |
| --- | --- | --- |
| Day 1, update daily | Governorate service desk, Health, Trade and Labour | For each essential item, find required usable units less available stock and confirmed incoming supply. Price the uncovered units at delivered cost, with emergency logistics and temporary accommodation separate. Include access for residents without paid work or devices. |
| Day 14, update weekly | Finance and Central Bank, within their respective responsibilities | Reconcile cash, restricted deposits, outstanding commitments, arrears, debt maturities and signed draw conditions by currency and settlement date. Include an alternative for every late receipt. |
| Day 30, update monthly | Planning, local statistics offices and asset owners | Reconcile occupied and unfinished homes, clinic rosters, school places, utility outage logs and actual service demand. Calculate fieldwork cost from visits, hours, pay rates, travel and inspection equipment. Record staff time reassigned from other services. |
| Day 60, refresh on bid expiry | Procuring authority and independent engineer | Price the remaining bill of quantities for each site, then its operation through replacement. Separate the cost of doing nothing, repair, shared infrastructure and a new build. Include access, safety and environmental obligations in every alternative. |
| Day 100, update quarterly | Budget authority, contracting office and independent audit | Publish proposed award, signed funding, alternatives, reasons, unresolved needs, objections and remedy date. Identify the operator and source of recurrent pay, consumables and spare parts. Record actual service after acceptance. |

For the first submission, publish the cost of protecting existing provision separately from the **incremental** cost of expanding it. Reconcile current payroll and continuing contracts before adding new staff or facilities. A budget amendment needs a named source and a dated draw. Report the consequences of any proposed transfer for the original beneficiaries.

### How to choose the next package

1. Protect safety, essentials and accrued rights. If the cheapest offer cannot deliver in time, pay for the least costly workable interim solution and record the longer correction separately.
2. For comparable solutions, publish cost per additional resident who can obtain the service, time to first use, annual maintenance, foreign currency needed before first use, net lifetime imports, staffing and environmental effects. Use the same service standard and operating life. Publish both absolute numbers and the distribution across places. Reject a false saving that moves expense to households.
3. Where options conflict, show what each gains and gives up. If a design delivers at least the same quality and reach sooner, with lower costs and no worse resource use, explain any decision to prefer the alternative. Otherwise let the accountable office publish its choice and review date. Avoid a universal score with arbitrary weights.
4. Present the first binding shortage. Compare repairing the bottleneck, changing the design, moving a crew, buying inputs or borrowing. Recheck other sites after any reassignment. Accelerate ready work when capacity is available. Protect support while a new supplier qualifies.

### How to fill the package register

Use a private copy of [packages.csv](packages.csv), one row per package, site and calendar month through the final debt payment, maintenance cycle and replacement decision. Keep one output unit and nominated funding allocation per package. Split lots sharing an input, and allocate each shared invoice once. Do not place household identities, account details or private contracts in the public repository.

- Use stable IDs and the actual district and reporting area. Record the responsible buyer and future operator separately. Date fields use YYYY-MM-DD and month uses YYYY-MM. Cite the public award or decision, its date and any conditions. Record the stage as proposed, tendered, signed, accepted, operating, delayed or closed. Verify funding independently of stage.
- Price a domestic bill in nominal IQD and an external bill in nominal USD. For a third currency, retain the original amount, market quote, fees and settlement date in the supporting ledger. Monthly fields count the amounts due or becoming available in that month. Include local financing charges in local running costs with separate supporting detail. Count the imported share of a supplier invoice once.
- For **each currency**, carry forward restricted opening cash for that package. Add confirmed, usable receipts once. Subtract capital and operating payments plus any separately recorded debt service. A negative balance requires a documented remedy before an award relies on those payments. Reconcile all packages sharing a source to the same facility statement. Separate undrawn authority, cash received, invoices, accepted work, amounts paid and arrears in the supporting accounts.
- Report accepted units only after the specified inspection. Record people served and voluntary refusals separately. Publish incomplete evidence, missing capacity and a correction owner with a review date. Use blanks for unknowns and zero only for an established zero. Check whether a benefit already enters the opening inventory before updating the model.
- Keep the bid register outside the simulator. For comparison with [annual model results](../delivery-991487.csv), first reconcile the boundaries of public and private finance, deflate to 2024 prices using documented indices, align calendar years and remove duplicate contracts. The [national reporting form](https://modernecotech.github.io/cylinder_seal/#government) accepts comparable national observations. It does not validate project bids.

## Two different financing questions

The [CBI quarterly series](https://cbi.iq/static/uploads/up/file-179429824938570.xlsx) gives crude oil exports at the export border in nominal USD millions. Cells W10 and X10 sum to 43,321.8 for January–June 2025. Cells AB10 and AC10 sum to 23,363.4 in the corresponding period in 2026. The latter match B11 and H11 in the [preliminary workbook](https://cbi.iq/static/uploads/up/file-179628158473936.xlsx). These are two publications by the same institution. Use the unrounded ratio. Neither publication determines the future path.

**Invoices fixed.** [liquidity.csv](liquidity.csv) starts from each simulated month-end balance. To remove equipment finance, subtract cumulative equipment draws and add back cumulative related interest and principal. No emergency draws occur in the underlying opening year. For the temporary stress, deduct the cumulative lost portion of January–June crude receipts only. July–December receipts resume at the original rate. The deepest month-end shortfall gives a minimum amount to replace or defer on these dates. Real suppliers may demand earlier payment.

**Investment can change.** [cases.csv](cases.csv) contains ten complete national replays of plan 991487. All cases run from January 2027 to December 2050. The lower-oil stress scales the oil volume input for the entire existing path by the first-half nominal export value ratio. This is intentionally severe and includes physical and fiscal effects. It offers no prediction of the duration or composition of the disruption. Equipment credit funds investment. Emergency credit covers the foreign input gap on the basic order. Availability in the simulation says nothing about actual underwriting or solvency.

| Case ID | Changes to the published ambition |
| --- | --- |
| ambition | Original assumptions |
| no_equipment | Remove equipment credit |
| oil | Lower oil, keep both credit mechanisms |
| oil_equipment | Lower oil, remove emergency credit |
| oil_essential | Lower oil, remove equipment credit |
| oil_no_loans | Lower oil, remove both |
| housing | Credit neither assumed inherited batch of homes |
| power | Require documented projects for new power stations |
| combined | Lower oil, remove equipment credit, combine housing and power checks |
| combined_no_loans | Combined case with emergency credit also removed |

The project check uses the public register as provided. Missing records cannot establish that no plant exists. The remaining economic inputs, including future demand and learning, retain their scenario assumptions. Results are whole-country totals in million 2024 USD or billion 2024 IQD. Stocks marked December are closing balances. Overdue debt service includes unpaid principal already within the outstanding loan. Never add those columns. Borrowing, repayments and investment are annual flows. Months of missed basic and wider provision overlap. Never sum those counts.

## Reproduce and update

From the planner directory, run `bash web/build.sh`, `node web/check-delivery.mjs` and `node web/check-opening.mjs`. The checker replays the Rust solver in WebAssembly. It checks the starting plan against the 24 published rows, reconciles 13 balances in each of 2,880 national months and verifies the debt arithmetic, annual files and generated parts of the public page. No private registers or network calls are required.

To recheck the original spreadsheets, download both files linked above. Run `node web/check-opening.mjs --workbooks /path/to/quarterly.xlsx /path/to/preliminary.xlsx` with Node 24 and unzip. It verifies both file hashes and the six source cells. If a publication changes, inspect revisions and row labels before changing [records.json](records.json). The fiscal and infrastructure figures are manual transcriptions from the linked primary sources. The checker tests their arithmetic. Review the source pages and the narrative separately.

After an intentional change, run `node web/check-opening.mjs --write` and review the CSV and HTML differences. The release process tests the page and downloads offline in Chrome. Public reports include only the blank package form.
