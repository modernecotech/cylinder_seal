# Which households can actually pay their bills?

> **Earlier study · 2027–2051.** Check which households could pay their bills after transfers or changes in earnings. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

[National study](../README.md) · [Evidence and coverage](EVIDENCE.md) · [Earlier programme comparisons](../synergy/)

[Four-page report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/household/output/pdf/iraq-household.pdf) · [Download the comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/household/index.html) · [All cases](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/household/data/runs.csv) · [Reproduce the study](#reproduce-the-study)

**Two ways of reallocating transfers cut the national shortfall by almost the same amount. Their consequences for individual groups were very different.** In this experiment, preserving the paying group's spending target reduced the amount that could move. A fixed shift gave the lower income group more help, while leaving a substantial share of the higher group's spending unfunded.

Save [index.html](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/household/index.html) and open it in a browser. Choose English, العربية or کوردیی سۆرانی, an investment programme and an economic setting. Figures come from the same records in all three languages. The area breakdown always uses the reference economy. Translations need local review.

The [service funding study](../services/) carries these household balances into a wider budget decision. It tests how employment and fee demand change when proposed public works give way to service purchases. Its 516 matched controls use the conditional transfer rule below.

## Who pays and who gains?

The [reference Local livelihoods case](data/reference.csv) combines childcare, dairy refrigeration, water services, dates, training and solar equipment. Each of 18 census areas contains three synthetic income groups. Assume equal transfers per resident initially. The fixed rule moves 5% of each area's household transfer budget from its higher to its lower income group each month. The conditional rule moves at most that amount. It also limits the shift to the higher group's income above target and the lower group's remaining shortfall after savings.

| Change against the same regional case with no shift, USD millions | Fixed | Conditional |
|---|---:|---:|
| Household payments redirected over 25 years | 10,576.923 | 1,255.926 |
| Lower group unfunded spending | −10,576.862 | −1,255.865 |
| Middle group unfunded spending | +0.171 | +0.171 |
| Higher group unfunded spending | +9,321.031 | +0.035 |
| **All households' unfunded spending** | **−1,255.659** | **−1,255.659** |
| Closing savings balance | −1,255.931 | −1,255.931 |
| Public service contract costs | −0.518 | −0.519 |

Each column gives a separate simulation. Negative changes in unfunded spending mean improvement. The national reductions agree to the nearest thousand dollars. **Both leave roughly $1.10 trillion of cumulative target spending unfunded** over 2027–2051. This amount compares assumed spending with available funds. It cannot establish actual borrowing, household hardship or the cost of ending poverty.

The conditional rule protects current spending at the time of transfer. Earnings and fees can still change later. In the reference case it redirected payments in only Babil, Najaf and Muthanna. The result follows from the assumed within-area distributions. Identifying actual eligible households would require household-level data. [Regional figures](data/areas.csv)

## What changes for firms?

When savings are pooled nationally, a spending shortfall in one place can draw on cash held elsewhere. The [separate accounts](../finance.py) allow no such transfer. In Local livelihoods, moving from three national income groups to 54 separate accounts raises the 25-year shortfall by $6.48bn. Some groups end with savings even while other groups cannot meet their targets.

Only the share of spending funded in a given year influences [consumer demand the following year](../industry.py). In 2027 the regional and conditional cases each support about 2,141 childcare places. In 2028 the conditional case supports about 3,422 compared with 3,420 with no shift. Over 25 years it adds about 275 childcare place-years and 11 job-years. A place-year means one place provided for one year. A paid place does not guarantee employment for a parent.

## What survives stress?

Across **640 matched stress comparisons per transfer rule**, both rules reduce the national gap in every comparison. The median reduction is $1.26bn. The fixed shift increases the higher income group's cumulative shortfall in all 640 comparisons by a median $9.32bn. Under the conditional rule, small later increases occur in 384 comparisons, with a maximum below $41,000. No comparison changes which interventions protect services. Total job-years increase by more than one in 196 cases per rule. [Changes within each setting](data/changes.csv) · [Medians and counts](data/summary.csv)

The 640 comparisons cover five choices in 128 economic settings. The settings vary oil receipts, water inflows, network losses, port capacity, bank funding, technicians and capital costs using the [previous design](../upkeep/README.md). They carry no probabilities. The extra reference setting uses 25% grid losses and the higher port, technician and bank limits. The budget remains $1bn a year within existing public investment. Interventions use the [maintenance reservation rule](../upkeep/) with a $130m cap for public orders and transition support and up to $480m for service contracts. The full Baghdad network remains inside the integrated city account. All monetary totals use undiscounted constant model USD.

## Separate measurement from policy

The [source review](EVIDENCE.md) compares the earlier ministry figures with detailed IHSES-III tables for the same survey round. The [model conversion](../inputs/anchors.json) uses IQD 1,300 per USD. The detailed survey includes imputed rent in spending and asks about it on the income side too. Removing IQD 33,900 from both sides is an assumption. The [coverage check](data/coverage.csv) shows the effect of that choice before running a policy.

| Rule in the [design](design.json) | What changes | Compare with |
|---|---|---|
| `release` | Reuse the earlier survey figures, pool and commitments | [Earlier published cases](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/synergy/data/runs.csv) |
| `one_side` | Use the detailed table figures and deduct imputed rent from spending alone | release |
| `matched` | Deduct the same amount from income too. Assign 40% of central transfers to household cash | one_side |
| `bands` | Give each of three synthetic national income groups its own savings balance | matched |
| `regional` | Keep 54 separate balances across 18 census areas | bands |
| `redirect` | Reallocate 5% of the household transfer component within each area | regional |
| `guarded` | Apply the lower group's unmet need and higher group's surplus limits | regional |
| `tight` | Assign 50% to household cash, reducing the private earnings remainder | regional |

Under the matched proxy, assigning all central salaries, pensions and transfers to household cash would exceed receipts by $10.31bn in the opening year. The experiment rejects that allocation. Even with zero private income the household share of the transfer line cannot exceed **51.27%** under these definitions. The assumed 40% leaves an annual $12.69bn paid to unclassified recipients. This is unresolved coverage. It generates no spendable savings for government. Raising the assumed share to 50% reduces the private earnings remainder from $2.38bn to $0.27bn. Total receipts are held fixed and the change left purchases unchanged in this grid.

### How the monthly accounts close

1. Allocate $3.2bn of opening savings in proportion to baseline income. Weight area income and spending separately using the [survey profiles](ihses.csv) and [census counts](../inputs/governorates.csv). Apply the three synthetic [cohort weights](../inputs/policy.json) within each area. The illustrative care and disability case carries zero population. The higher group is defined relative to its own area.
2. Allocate national income changes and bill effects using the cohort exposure assumptions. The same per-person changes apply across areas within each band. These accounts describe households by residence. The existing workplace and project allocations in `regions.csv` answer a separate question.
3. Add signed transfer changes to receipts. They sum to zero within every area. Each group spends the lesser of its target and available funds. Opening savings plus income equal purchases plus closing savings. Unused receipts stay with that group. No unspecified credit, informal earnings or bank funds enter the accounts.
4. Reconcile the groups to the national ledger and update next year's demand. The model keeps the central transfer line whole. In `transactions.csv`, household transfers and transfers outside household coverage add back to that line. The latter have no assigned household benefit. The private spending bridge and the national statistical discrepancy cannot finance purchases.

The model assumes fixed income-band weights, common population growth, no migration between bands, a fixed transfer budget and no administrative cost. It does not establish what share of transfers reaches actual households. Simulated eligibility would need to be checked against protected entitlements, cash and in-kind payments, household survey microdata, debt and liquid savings before implementation.

## Reproduce the study

Run from `national/` with Python 3.13 and fresh output directories. The numerical model, analysis, browser page and tests require only the standard library.

```sh
python3 -B -m unittest -q
python3 -B -m household.analyse household/data --check
python3 -B -m household.explore --check
python3 -B -m household.case /tmp/iraq-wallet
python3 -B -m household.batch /tmp/iraq-wallet-study --workers 8
python3 -B -m household.analyse /tmp/iraq-wallet-study
diff household/data/receipt.json /tmp/iraq-wallet-study/receipt.json
```

The default [case export](case.py) includes 16,200 records in `wallets.csv`. Each row represents one month, one area and one income band. Use `--cell 530 --rule guarded --shift 0.03 --share 0.4` to test a 3% limit. Use `--help` for programme and budget options. Pooled scenarios have no independent wallets. With a trusted export and the companion repository, [check each posting independently](https://github.com/modernecotech/platform-automation#check-household-spending-and-savings).

Five programmes × eight rules × 129 settings give **5,160 runs**, including 645 earlier controls, 1,548,000 national monthly accounts and 42,376,500 individual account-months across the separate-account rules. Two local batches with nine and eight workers produced identical records. [Input and output hashes](data/receipt.json) · [Balance residuals](data/residuals.json). CI recomputes the comparisons from stored records and replays selected cases. For this edition's report, use ReportLab 4.5.1 and `python3 -B -m household.brief /tmp/iraq-household.pdf`. Review the narrative if inputs change.
