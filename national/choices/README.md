# What stops an investment in Iraq?

**In one maintenance experiment, a procurement rule left $702m of equipment unreplaced. In another, lifting a ban on bids did nothing because a bank had no cash for the workshop.** These are different problems. The first calls for examining the rule. The second calls for identifying a real source of working capital.

[42 simulated cases](data/results.csv) · [Changes from named comparisons](data/changes.csv) · [2,175 decisions](data/decisions.csv) · [1,050 annual financing records](data/financing.csv) · [Three historical replays](data/hold.csv)

**Scope.** Each run covers Iraq over 2027–2051. Dollar amounts are undiscounted constant model USD. Unless stated otherwise, amounts are cumulative. Flows ending in `_m` are millions of dollars, except explicitly labelled physical quantities. Closing debt, overdue amounts and account balances are stocks. All case results are **simulated**. The financing offers, behavioural responses and policy settings are **assumed**. None is a forecast or a recommendation to borrow.

**العربية** في إحدى المحاكاة، منع شرط إداري استبدال معدات بقيمة 702 مليون دولار رغم توافر المال. وفي حالة أخرى، لم يكفِ رفع الحظر لأن المصرف لم يمتلك السيولة اللازمة. هذه نتائج افتراضية تعتمد على شروط التجربة. يبدأ النموذج بالدفع الطوعي بالدينار العراقي.

**کوردیی سۆرانی** لە یەکێک لە تاقیکردنەوەکاندا مەرجێکی کارگێڕی ڕێگری لە گۆڕینی ئامێر بە بەهای ٧٠٢ ملیۆن دۆلار کرد، هەرچەندە پارە بەردەست بوو. لە حاڵەتێکی دیکەدا لابردنی قەدەغەکە بەس نەبوو، چونکە بانک پارەی نەختی پێویستی نەبوو. ئەمانە ئەنجامی مۆدێلن و بە گریمانەکانەوە بەستراون.

Translations await local review.

## Start with ordinary payments

Run from the repository root with Python 3.11 or later. Use a new directory for each export.

```sh
python3 -B national
python3 -B national --profile public --changes '{"public_m":6000,"contract_share":0.30}'
python3 -B national --profile coordinated --mix '{"repair":0.6,"solar":0.4}' --paths '{"annual_ceiling_m":[[2031,6000]]}' --changes '{"renewal_first":false}'
python3 -B national --profile retained --condition stress --changes '{"working_cash_m":50}' --out open-orders
python3 -B national --profile retained --condition stress --changes '{"working_cash_m":50,"arrears_hold":true}' --out held-orders
```

The first command preserves the existing obligations and the **full proposed Baghdad railway**, counted once. It assumes ordinary IQD and voluntary payment channels. No new development budget, salary spending cap, local-content fee, cash expiry, digital currency, holding company, oil lockbox, restructuring or dividend is required. Existing government responsibilities are simplified. This reference cannot establish current law, completeness of regional accounts or affordability.

Choose any combination of the [22 public industries](../inputs/industries.csv) with positive shares summing to one. The separate workshop draws only on its specified financing. A [driver path](../inputs/drivers.json) overrides the same named condition. Values interpolate between dated points and persist after the last point. Settings before the first point remain unchanged. This route reserves `worker_share` for future distribution tests after debt settlement. Use [the original experiment runner](../EXPERIMENTS.md) for earlier worker ownership comparisons.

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

**Does priority help?** The three published profiles with public investment reserve capacity for expiring assets first. The ordinary reference makes no such reservation. With the same $1bn public allocation, sharing capacity proportionally lowers the cumulative replacement gap from $488.54m to $409.12m as the timing and mix of later expiries change. In the coordinated case the overall gap falls from $856.65m to $626.12m, yet the workshop's own gap **rises** from $82.16m to $221.68m. Distinguish the distribution of losses from the national total. Compare `proportional` and `combined_proportional` with their named controls.

The `reallocation` case adds the earlier $620m import allowance, $1.2bn project credit limit, $23.5bn sovereign borrowing limit, 0.50 access and 0.75 earnings tests and arrears veto to the same mix. It gives the **same** public capital as `public` in normal conditions. A rule can be present without being decisive. For the earlier packages and original accounting conventions use the [fixed-budget workbench](../README.md#open-the-original-workbench).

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

[Design and coefficients](design.json) · [Variants and shock paths](tests.json) · [Investment decisions](../industry.py) · [Loan accounts](capital.py) · [Monthly balances](../finance.py) · [Tests](test_choices.py)

| Kind of rule | How to interpret it |
|---|---|
| Accounting identity | Each purchase needs sources equal to uses. Debt, earmarks, working balances and cash carry forward. Intermediate service sales, loans, wages and taxes cannot each increase final output. |
| Physical relationship | Materials, power, water and labour balance. Capacities, yields and allocation priorities are estimates or hypotheses. Vary them before attributing shortages to physical conditions in Iraq. |
| Verified requirement | Record authority, covered parties, jurisdiction and dates before treating a rule as binding. No new payment or investment restriction is claimed to have official authority. [Institutional source review](../../docs/institutional-choices.md) |
| Policy option | Select budget, contract share, financing sources, exposure to arrears, access and earnings holds, credit and import ceilings or payment priority. Null financial caps impose no extra programme ceiling. A zero financial cap permits no new use of that source. |
| Assumption or software boundary | Scenario years, driver ranges, the public mix, priorities, owner commitments and behaviour are declared choices. Reallocation is limited to inherited investment after the maximum annual rail charge, about $20.69bn under this dataset. Separately funded investment uses its own sources. |

**Investment and earnings.** The annual workshop offer is at most $55m. Prior utilisation limits expansion while equipment remains. A business with no surviving assets can re-enter. Completed orders raise productivity by up to 12%, scaled by previous electricity reliability relative to 75%. Customer spending responds to income per person. The price premium depends on unfilled demand, up to 10%. The wage premium depends on installed capacity, up to 18%. Prices limit orders. The bid screen uses full-utilisation receipts less costs, tax on positive margins, replacement provision and term interest. Actual earnings depend on commissioning, dispatch, maintenance and sales. A positive screen cannot ensure repayment.

**Financing.** An assumed $160m owner commitment can finance purchases and, where agreed, service old loans. The domestic facility finances 35% at 8% with a $120m line. The external development facility adds 25% at 3% with a $160m line. Principal falls due over six years starting the following year. Real domestic balances are divided by one plus inflation. Foreign balances also multiply by one plus currency depreciation. Both rates default to 3%. These are debt valuation assumptions. They do not model economy-wide inflation or a currency market. Missed interest capitalises once. Overdue debt is a subset of closing debt and stops new expansion. Annual cash flows are spread over 12 months. Settlement within a year, competing firms and lender default recovery need better evidence.

**Decision labels.** Each unfilled order shows one primary reason under the selected allocation sequence. Policy covers imposed holds or allowances. Finance covers cash, lender availability or unpaid claims. Resources cover physical capacity. Economics covers customers, utilisation and margins. Multiple limits can bind together. Test a cause by changing one input and checking actual output. The `against` column identifies the subtraction in [changes.csv](data/changes.csv). Comparisons of complete profiles or shocks can change several inputs simultaneously.

**Unresolved.** The reference closes with $478.54bn of simulated sovereign debt. The household survey difference after modelled savings rises from $16.94bn in 2027 to $30.13bn in 2051. Informal income, coverage, borrowing and asset drawdowns need independent reconciliation. The reference keeps cash purchases within available funds without treating this difference as measured deprivation or imposing a matching GDP loss. The `survey_link` variant restores the earlier demand feedback. Cash priorities, the reserve floor, broad income groups and much of the background economy remain assumed. The workshop illustrates one production chain. It cannot identify economy-wide firm entry, occupational mobility or household welfare.

[Observed inputs and coverage](../inputs/sources.json) · [Accounting methods](../METHODS.md) · [Separate payment scenarios](../../docs/payment-scenarios.md) · [Public grants and commercial borrowing](../../crates/cs-analytics/APPRAISAL.md). The [IMF investment and debt study](https://www.imf.org/en/publications/wp/issues/2016/12/31/public-investment-growth-and-debt-sustainability-putting-together-the-pieces-25962) motivates examining delivery, financing and debt together. It supplies no calibration for this workshop.

Rebuild from the `national` directory. The first command checks behaviour and the second recomputes the published tables and [hashes](data/receipt.json) without replacing them.

```sh
python3 -B -m unittest -v choices.test_choices
python3 -B -m choices.compare --check
python3 -B -m choices.compare --out my-comparisons
```
