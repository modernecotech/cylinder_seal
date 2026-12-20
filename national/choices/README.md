# Who gains when an investment rule changes?

> **Earlier study · 2027–2051.** Follow investment rules into supplier orders, loan repayments and household balances. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

**Who gets the time saved by automation?** [Compare two hypothetical Iraqs](../society/) that reach equal market task output in 2051 with different care arrangements, ownership and hours. The [offline reader](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/society/index.html) shows household gains and losses in English, العربية and کوردیی سۆرانی. The study includes 3,072 designs under twelve common futures.

**[Save the comparison page](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/choices/index.html)** and open it offline in English, العربية or کوردیی سۆرانی. Select one of 15 comparisons to see which assumption changed, who gains or loses, and how the result changes over time. The numbers come from the same national accounts in each language. Translations await local review.

**The workshop could buy the equipment. It could not keep up with repayments.** With opening national reserves at an assumed $22bn and a $22bn procurement floor, a committed foreign loan pays for a $55m order in 2027. The workshop needs no national currency for the imported portion. By 2051 it owes $194.45m in overdue debt. A first purchase and a sustainable business are separate tests.

[60 simulated cases](data/results.csv) · [Changes from named comparisons](data/changes.csv) · [2,850 bids](data/decisions.csv) · [1,500 annual funding records](data/financing.csv) · [700 supplier records](data/chain.csv) · [Three threshold replays](data/hold.csv)

**Scope.** Iraq, 2027–2051. Amounts are undiscounted constant model USD. Financial flows are cumulative unless labelled with a year. Financial columns ending in `_m` are millions of dollars. Balances, arrears and closing debts are stocks. [Observed inputs and coverage](../inputs/sources.json) inform the accounts. The financing offers, behaviour and policy settings are **assumed**. Results are **simulated**. Household survey coverage remains **unresolved**. No case can establish creditworthiness or an appropriate national reserve target.

## Who supplies the foreign currency?

Each case begins with a $55m workshop offer, 38% imported equipment, a $160m owner commitment, a $160m foreign credit line and $50m of separate working cash. The line is undrawn unless the firm selects borrowing and receives an award. All but the last case start with $22bn in national reserves. The table isolates **2027**. A zero first order need not prevent later entry.

| Case | Rule or funding change | Order | Import bill | Source of currency or reason for refusal |
|---|---|---:|---:|---|
| `fx_owner` | $22bn floor, domestic equity | $0 | $0 | Selected reserve policy bars use of opening reserves |
| `fx_loan` | Same floor, 100% foreign borrowing | $55m | $20.90m | Lender funds the imports and the rest converts for local spending |
| `fx_release` | Equity, floor off | $55m | $20.90m | National currency pool |
| `fx_held` | $10m already held in foreign currency within owner equity | $26.32m | $10m | Owner currency exhausted, floor still applies |
| `fx_cap` | Foreign financing with a $10m import allowance | $26.32m | $10m | Lender can pay, selected allowance limits purchases |
| `fx_empty` | No opening currency, equity, floor off | $0 | $0 | Financing unavailable |

The $160m workshop line caps outstanding new credit. Principal repayments reopen room. Under `fx_loan` the firm draws $436.36m over 25 years and uses the entire $160m callable owner commitment to support repayments. Arrears begin in 2038. Capitalised unpaid interest can push the closing balance above the line without supplying cash. No new expansion is allowed while debt is overdue. The model assumes no restructuring or write-off.

The [currency calculation](../engine/currency.py) takes the quoted, drawable share of the purchase and the owner's eligible foreign balances into account before applying shared resource limits. It shares the remaining national currency proportionally across uncovered bills. It records only actual draws after rationing. A dedicated offer cannot fund another firm or an operator's separately financed renewal. A gross import allowance still applies to every source. The floor governs **new capital purchases**. Operating imports, debt service and other external flows can move national balances below it. The ordinary reference has this policy switched off. That is a comparator, not a recommendation.

The [IMF balance of payments manual, paragraph 6.64](https://data.imf.org/-/media/iData/External-Storage/Documents/73FBCD5B6CDE4D289C60B9B0CAA40622/en/2-bpm6.pdf#page=130) distinguishes monetary authority control and availability when defining reserves. The simulation uses a simplified national currency pool. Dedicated balances are private assets. The model assumes remaining loan proceeds convert locally and enter that pool. It does not establish actual central bank settlement arrangements.

## Can the public grid expand without cancelling other investment?

The [grid financing experiment](INFRASTRUCTURE.md) adds $100m of annual orders for five years outside the reallocation account. All three offers deliver $500m of equipment, need $300m of imported components and leave **$353.12m of equipment unreplaced at expiry**. Mean supplied electricity rises from 70.03% to 70.11% of demand. The operator still needs staff, working credit, maintenance and future replacement cash.

| Payer | Grant | Public loan drawn and repaid | Direct interest | Closing public debt |
|---|---:|---:|---:|---:|
| External donor | $500m | $0 | $0 | $478.50bn |
| Equal grant and loan | $250m | $250m | $33.75m | $478.88bn |
| External lender | $0 | $500m | $67.50m | $479.25bn |

The treasury services the eight-year loans. It may borrow domestically to cover those payments, so a repaid project loan need not restore the original government debt path. `public_debt_total_m` includes outstanding external grid principal alongside domestic sovereign debt. Later maturities appear in `grid_runoff.csv` on individual exports when obligations remain after 2051.

## Who loses when one supplier cannot deliver?

The [PET shade chain](CHAIN.md) links a collection cooperative, a processor, a fabricator and an installer serving market operators. They have separate owners, workers, equipment, working cash and retained earnings. Intermediate orders cancel within the chain. Only end-customer installation and service payments enter final customer sales.

| Assumption | Installed over 25 years | In use in 2051 | Direct job-years | Wages | Residual PET |
|---|---:|---:|---:|---:|---:|
| 80% of incoming PET qualifies | 8.42m m² | 1.84m m² | 8,246 | $71.74m | 5,615 t |
| 40% qualifies | 1.64m m² | 0 | 1,704 | $14.82m | 3,643 t |
| Processor has no initial equity | 0 | 0 | 0 | $0 | 0 |

The lower-quality case leaves **more waste per installed square metre**, about 2.22 kg versus 0.67 kg. Lower total waste reflects lost production. There is no substitute supplier in this test. At 98% grid losses or a 10 km³ annual abstraction ceiling, no new shade is delivered. Baseline municipal and industrial water claims take precedence. Farms may still bear part of the cost of added process water.

**Who gets scarce crews?** In `linked`, the workshop, public mix and additional grid facility draw from the technician pool before new shade orders. Reserving up to 400 skilled positions for shade in `linked_crews` raises usable shade in 2051 from zero to 1.27m m². The shade businesses gain 3,444 job-years and the workshop loses 503. Unreplaced equipment in the public and workshop programme rises from $1.091bn to $1.124bn. The reservation can leave workers idle. The shade firms' own equipment is accounted for in the separate supplier records. Job-years measure paid work, not identified workers moving between employers.

**Who bears late payment risk?** Under a five-year oil shock and $1.7bn of monthly bank inflows, compare zero and full exposure of new public bids and contracts to arrears. Full exposure leaves $596m less in service contracts and about 11,114 fewer national job-years, even as cumulative public capital rises by $450m under the changed order schedule. The `exposed_share` setting changes public offers. The separate `arrears_hold` switch can also stop independent investment.

## Start with ordinary payments

Run from the repository root with Python 3.11 or later. Use a new directory for each export.

```sh
python3 -B national --profile reference
python3 -B national --drivers
python3 -B national --profile retained --paths '{"worker_share":[[2027,0.5]]}' --out workers-retained
python3 -B national --profile development --paths '{"worker_share":[[2027,0.5]]}' --out workers-development
python3 -B national --profile fx_owner --changes '{"foreign_share":1}' --out fx-loan
python3 -B national --profile infra_grant --changes '{"infra_grant_share":0}' --out grid-loan
python3 -B national --profile chain --changes '{"chain_quality":0.4}' --out low-quality
python3 -B national --profile public --condition exposed --changes '{"exposed_share":1}' --out full-exposure
python3 -B national --profile public --changes '{"public_m":6000,"contract_share":0.30}'
python3 -B national --profile coordinated --mix '{"repair":0.6,"solar":0.4}' --paths '{"annual_ceiling_m":[[2031,6000]]}' --changes '{"renewal_first":false}'
python3 -B national --profile retained --condition stress --changes '{"working_cash_m":50}' --out open-orders
python3 -B national --profile retained --condition stress --changes '{"working_cash_m":50,"arrears_hold":true}' --out held-orders
```

The first command preserves the existing obligations and the **full proposed Baghdad railway**, counted once. It assumes ordinary IQD and voluntary payment channels. No new development budget, salary spending cap, local-content fee, cash expiry, digital currency, holding company, oil lockbox, restructuring or dividend is required. Existing government responsibilities are simplified. This reference cannot establish current law, completeness of regional accounts or affordability.

Choose any combination of the [22 public industries](../inputs/industries.csv) with positive shares summing to one. The separate workshop draws only on its specified financing. A [driver path](../inputs/drivers.json) overrides the same named condition. Values interpolate between dated points and persist after the last point. Settings before the first point remain unchanged. The `--drivers` catalogue lists suggested levels and numeric limits separately. You can exceed the suggested levels within each input domain. The summary and `case.json` identify those choices under `outside_guidance`.

**What does a 50% employee share pay?** The two `workers-` examples above use the same share of distributable cash. Under the retained earnings profile, workshop employees receive a simulated $53.66m in total over 25 years. Under the development loan profile, employees receive $0.90m in 2027 and nothing thereafter. The loan changes expansion, so compare operating earnings as well as repayments. These payments supplement wages. Compare `worker_distribution_m` with `distributable_m` in `funding.csv` and follow the payments to households in `transactions.csv`. See [how to change the worker share and test deflation or appreciation](../EXPERIMENTS.md#input-domains-and-worker-payments) and [the cash tests](test_open_inputs.py).

Open `case.json` for assumptions, `applications.csv` for individual bids and `funding.csv` for debt, cash and investment. Follow actual payments in `transactions.csv`, balances in `monthly.csv` and outcomes in `annual.csv`, `firms.csv`, `households.csv` and `regions.csv`. Empty tables are omitted.

## Was the shortfall caused by a rule?

**Low access.** Replay [Maintenance, setting 530](../renewal/) with a $130m programme and the same deposit contract. The access index closed 2038 at 0.49877. The fund entered 2039 with $819m. The 0.50 rule stopped purchases of $234m each year during 2039–41. Lowering only the threshold to 0.47 or switching it off let the operator replace all three cohorts. Access still fell in 2039. Replacing equipment alone did not solve the wider service problem. [Follow the fund year by year](data/hold.csv).

**Government arrears.** Hold oil receipts and sales at 80% in 2030–34 and monthly bank inflows at $1.1bn throughout. Compare the same privately backed workshop with and without a blanket veto when government bills go unpaid.

| Working capital | Bids allowed during arrears | Veto enabled | Difference in workshop capital |
|---|---:|---:|---:|
| Bank working loan | $194.19m | $194.19m | $0 |
| Separate $50m owner commitment | $323.29m | $195.08m | +$128.21m |

The bank ran out of available funds in the first pair. In the second pair, the owner tied up at most $25.86m of the separate commitment. The workshop used $55m of its own renewal fund in 2037 with bidding open. The veto blocked that replacement. These four cases use no term debt. In a **separate** external borrowing comparison, an assumed 2.5 percentage point premium on new loans during arrears reduced workshop investment from $328.10m to $325.33m and raised closing overdue debt from $7.56m to $9.40m.

**Competition for bank funds.** In the bank-funded stress case, imposing a $12bn annual net sovereign borrowing cap freed bank funds for the workshop. Its investment rose to $315.53m, while peak government arrears rose from $107.38bn to $139.26bn. A gain to one firm can coincide with much worse payment delays for others.

## How far does a public allocation go?

The public mix offers 45% to grid work, 30% to solar, 15% to technical colleges and 10% to water. Unused public money remains with inherited spending. Training, protection and overlap have separate costs. The contract share sets aside room for payments, with actual payments conditional on need and delivery.

| Selected case | Public capital | Contracts | Unreplaced at expiry |
|---|---:|---:|---:|
| $1bn a year, up to 48% for contracts | $7.56bn | $6.43bn | $489m |
| $2bn a year, same share | $8.62bn | $7.39bn | $2,705m |
| $1bn, up to 20% for contracts | $10.04bn | $4.28bn | $1,999m |
| $1bn, 48%, $100m annual import limit | $2.78bn | $2.37bn | $124m |
| $1bn, 48%, 0.70 access hold | $5.62bn | $3.54bn | $4,493m |

Doubling the proposed allowance increased the number of bids limited by technicians from 48 to 84 out of 100. Less equipment installed can mean fewer expiries. Compare output and access alongside replacement costs. Mean electricity supplied as a share of demand rose from 70.03% in the ordinary reference to 70.85% with the $1bn public plan. The 2051 service index moved from 0.5544 to 0.5579.

**Does priority help?** The public, reallocation and coordinated profiles reserve capacity for expiring assets first. The ordinary reference makes no such reservation. With the same $1bn public allocation, sharing capacity proportionally lowers the cumulative replacement gap from $488.54m to $409.12m as the timing and mix of later expiries change. In the coordinated case the overall gap falls from $856.65m to $626.12m, yet the workshop's own gap **rises** from $82.16m to $221.68m. Distinguish the distribution of losses from the national total. Compare `proportional` and `combined_proportional` with their named controls.

The `reallocation` case adds the earlier $620m import allowance, $1.2bn project credit limit, $23.5bn sovereign borrowing limit, 0.50 access and 0.75 earnings tests and arrears veto to the same mix. It gives the **same** public capital as `public` in normal conditions. A rule can be present without being decisive. For the earlier packages and original accounting conventions use the [fixed-budget workbench](../STUDIES.md#open-the-original-workbench).

## How does a business grow and who takes the loss?

A motor and pump servicing business can enter, expand, lose work, renew or stop. It competes with the public programme for the same skilled workers, tests, imports, credit, power and water. Workshop capital below excludes purchases from its own replacement fund. It includes any earmarked tax used. Service job-years count annual positions at the workshop. They are neither unique people nor net national jobs.

| Case | Workshop capital | Service job-years | Closing overdue term debt | Unreplaced workshop assets |
|---|---:|---:|---:|---:|
| Equity, withdraw residual cash | $160.00m | 28,392 | $0 | $33.61m |
| Equity, retain residual cash | $316.14m | 48,845 | $0 | $43.22m |
| Also borrow domestically | $312.51m | 49,560 | $10.31m | $37.26m |
| Add development finance | $307.46m | 49,774 | $6.89m | $28.37m |
| Same loans, creditors paid before renewal deposits | $407.84m | 58,306 | $0 | $118.08m |
| Public mix plus development finance and earmarked revenue | $461.57m | 64,427 | $87.35m | $82.16m |

The creditor-first case still owes $1.76m of performing principal at the horizon. The coordinated case directed half of collected programme taxes into a separate account. It used $106.65m from prior years and ended with $53.07m unused. Keeping the revenue in the treasury reduced workshop capital to $305.76m and overdue debt to $5.50m. Public capital rose from $6.35bn to $6.75bn. The workshop and public works compete for crews. **The combined plan leaves both overdue debt and missed replacements.**

### Which assumptions matter?

- With $160m committed, retaining cash adds $156.14m of investment. Removing learning lowers total investment to $266.48m. Holding prices flat lowers it to $265.79m. Holding wages flat raises it to $325.07m. Each change is separate.
- With customer demand at one fifth of the original assumption, turning off the income response changes sales by only about $11,000 over 25 years. This experiment offers little evidence of a large income feedback.
- Assuming network losses fall from 25% to 15% raises investment from $316.14m to $748.03m. The cost of achieving that reduction is absent. A decision about grid work needs an actual costed proposal.
- With no customers, no initial cash, no crews or 98% network losses, initial investment and subsequent workshop sales are zero. At 30% performance the after-tax margin fails even with owner cash available.

## How to challenge the model

[Design and coefficients](design.json) · [Variants and shock paths](tests.json) · [Investment decisions](../industry.py) · [Loan accounts](../engine/capital.py) · [Monthly balances](../finance.py) · [Tests](test_choices.py)

| Kind of rule | How to interpret it |
|---|---|
| Accounting identity | Each purchase needs sources equal to uses. Debt, earmarks, working balances and cash carry forward. Intermediate service sales, loans, wages and taxes cannot each increase final output. |
| Physical relationship | Materials, power, water and labour balance. Capacities, yields and allocation priorities are estimates or hypotheses. Vary them before attributing shortages to physical conditions in Iraq. |
| Verified requirement | Record authority, covered parties, jurisdiction and dates before treating a rule as binding. No new payment or investment restriction is claimed to have official authority. [Institutional source review](../../docs/institutional-choices.md) |
| Policy option | Select budget, contract share, financing sources, exposure to arrears, access and earnings holds, credit and import ceilings or payment priority. Null financial caps impose no extra programme ceiling. A zero financial cap permits no new use of that source. |
| Assumption or software boundary | Scenario years, suggested driver ranges, the public mix, priorities, owner commitments and behaviour are declared choices. Reallocation is limited to inherited investment after the maximum annual rail charge, about $20.69bn under this dataset. Separately funded investment uses its own sources. |

**Investment and earnings.** The annual workshop offer is at most $55m. Prior utilisation limits expansion while equipment remains. A business with no surviving assets can re-enter. Completed orders raise productivity by up to 12%, scaled by previous electricity reliability relative to 75%. Customer spending responds to income per person. The price premium depends on unfilled demand, up to 10%. The wage premium depends on installed capacity, up to 18%. Prices limit orders. The bid screen uses full-utilisation receipts less costs, tax on positive margins, replacement provision and term interest. Actual earnings depend on commissioning, dispatch, maintenance and sales. A positive screen cannot ensure repayment.

**Financing.** An assumed $160m owner commitment can finance purchases and, where agreed, service old loans. The domestic facility finances 35% at 8% with a $120m line. The external development facility adds 25% at 3% with a $160m line. Principal falls due over six years starting the following year. Real domestic balances are divided by one plus inflation. Foreign balances also multiply by one plus currency depreciation. Both rates default to 3% and can take negative values above −100%. These are debt valuation assumptions. They do not model economy-wide inflation or a currency market. Missed interest capitalises once. Overdue debt is a subset of closing debt and stops new expansion. Annual cash flows are spread over 12 months. Settlement within a year, competing firms and lender default recovery need better evidence.

**Decision labels.** Each unfilled order shows one primary reason under the selected allocation sequence. Policy covers imposed holds or allowances. Finance covers cash, lender availability or unpaid claims. Resources cover physical capacity. Economics covers customers, utilisation and margins. Multiple limits can bind together. Test a cause by changing one input and checking actual output. The `against` column identifies the subtraction in [changes.csv](data/changes.csv). Comparisons of complete profiles or shocks can change several inputs simultaneously.

**Unresolved.** The reference closes with $478.54bn of simulated sovereign debt. The household survey difference after modelled savings rises from $16.94bn in 2027 to $30.13bn in 2051. Informal income, coverage, borrowing and asset drawdowns need independent reconciliation. The reference keeps cash purchases within available funds without treating this difference as measured deprivation or imposing a matching GDP loss. The `survey_link` variant restores the earlier demand feedback. Cash priorities, broad income groups and much of the background economy remain assumed. The workshop illustrates one production chain. It cannot identify economy-wide firm entry, occupational mobility or household welfare.

[Observed inputs and coverage](../inputs/sources.json) · [Accounting methods](../METHODS.md) · [Separate payment scenarios](../../docs/payment-scenarios.md) · [Public grants and commercial borrowing](../../crates/cs-analytics/APPRAISAL.md). The [IMF investment and debt study](https://www.imf.org/en/publications/wp/issues/2016/12/31/public-investment-growth-and-debt-sustainability-putting-together-the-pieces-25962) motivates examining delivery, financing and debt together. It supplies no calibration for this workshop.

Rebuild from the `national` directory. The first command checks behaviour and the second recomputes the published tables and [hashes](data/receipt.json) without replacing them.

```sh
python3 -B -m unittest discover -s choices -v
python3 -B -m choices.compare --check
python3 -B -m choices.explore --check
python3 -B -m choices.compare --out my-comparisons
```
