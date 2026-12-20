# Iraq's investment choices under stress

> **Earlier study · 2027–2051.** Read how the same investments perform under changes in revenue, water and demand. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

[National study guide](../README.md) · This comparison varies the environment around single portfolios. The [renewal study](../renewal/) carries 128 of its settings into a test of operator funding.

[Four-page report (PDF)](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/sweep/output/pdf/iraq-transition.pdf) · [10,240 run records (CSV)](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/sweep/data/runs.csv) · [Portfolio summary](data/summary.csv) · [Reproduction instructions](#reproduce-the-study)

**No portfolio cleared every funding test.** Every intervention had at least one year of inadequate replacement deposits. All simulations, including Continuation, left some household spending unfunded. A portfolio could still improve individual services. Maintenance delivered the greatest bill relief in every setting, Food & water cut water demand the most in every setting, and Storage led on electricity service in 960 of 1,024 settings.

This local study applied the [reviewed national model](https://github.com/modernecotech/cylinder_seal/tree/3a380315c11d8647e8dafa638322aa21c145dd33/national) to ten packages under all 1,024 combinations of ten two-level inputs. Each run covers 2027-2051 under **Renewal first**, which gives due replacements priority over new capacity. The packages share the same $1bn annual allowance within existing public investment. Continuation keeps the allocation in inherited work. The same Baghdad rail case appears once throughout.

These are deterministic simulations. **A count of settings measures coverage of this design. It gives no probability of a future event.** Financial totals use undiscounted constant model USD. The 320 earlier combinations are included in the 10,240, each reproduced exactly.

## What happens to public obligations?

The clearest division was between the oil and bank funding assumptions. Each row covers 256 settings and ten portfolios. Oil denotes crude sales and public oil receipts in 2030-34 relative to reference. Funding is the monthly bank inflow before programme effects. Arrears count runs with unpaid government bills at a year-end. Service gaps count runs in which service providers missed payments. The three dollar columns give medians of individual runs. [Funding table](data/funding.csv)

| Oil | Bank inflow/month | Arrears | Service gaps | Peak arrears | 2051 arrears | 2051 public debt |
|---|---:|---:|---:|---:|---:|---:|
| 80% | $1.1bn | 2,560 | 2,560 | $107.3bn | $107.3bn | $471.0bn |
| 80% | $1.8bn | 2,560 | 0 | $42.1bn | $0 | $601.6bn |
| 100% | $1.1bn | 2,512 | 0 | $3.6bn | $3.6bn | $470.7bn |
| 100% | $1.8bn | 0 | 0 | $0 | $0 | $478.5bn |

Under the oil shock, arrears began in 2030 in all 5,120 runs. Higher bank funding protected service payments and cleared arrears by 2051 while raising debt. With lower inflows the model exhausted ordinary capital payment deferrals and left service invoices unpaid. **Reading recorded debt alone would favour the cases with the most unpaid bills.**

At reference oil receipts and lower bank funding, the first year-end arrears occurred in 2050 or 2051. Only 48 runs in this group avoided them. All 48 used Enabling systems with 18% grid losses. The model lets operating payment services increase bank inflows and credit assessment reduce losses. These effects require evidence from lenders.

For a matched example, filter [runs.csv](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/sweep/data/runs.csv) to Enabling systems in cells **553 and 681**. Raising only grid losses from 18% to 32% changes peak arrears from zero to $833m. Cell 553 still leaves $1.35bn of retirements unreplaced and $3.47bn in cumulative shortfalls on annual replacement deposits. These measures overlap and should be read separately.

## What improved, and at whose expense?

The table gives medians of 1,024 outcomes per portfolio. Changes use Continuation in the **same** setting. Job-years sum annual differences in positions. One job sustained for ten years contributes ten job-years. Positive relief means lower household bills after fees. Water is cumulative demand in million cubic metres. Power is the change in mean annual demand served in percentage points. Unreplaced shows the value of assets that expired without replacement. Column medians can come from different settings. [Ranges and medians](data/summary.csv) · [Counts of leading results](data/leaders.csv)

| Portfolio | Extra job-years | Bill relief $m | Imports change $m | Water change Mm³ | Power change pp | Unreplaced $m |
|---|---:|---:|---:|---:|---:|---:|
| Continuation | 0 | 0.0 | 0 | 0 | 0.000 | 0.0 |
| Maintenance | 253,108 | 470.5 | -1,495 | 9 | 0.111 | 1,571.1 |
| Cooling | 85,754 | 89.5 | -1,223 | 6 | 0.052 | 1,177.5 |
| Food & water | 241,881 | -649.3 | -1,402 | -6,340 | -0.008 | 887.6 |
| Enabling systems | 90,479 | -0.2 | 426 | 6 | 0.182 | 772.2 |
| Storage | 42,355 | 124.8 | 2,599 | 8 | 0.426 | 581.4 |
| People & culture | 155,363 | -0.6 | -953 | 11 | -0.022 | 1,096.3 |
| Local livelihoods | 172,594 | -454.3 | -751 | -2,365 | 0.018 | 828.2 |
| Trade and reuse | 154,897 | 189.0 | -48 | 20 | 0.057 | 977.0 |
| Mixed | 137,268 | -181.7 | -127 | -2,683 | 0.145 | 936.0 |

- **Jobs and bills.** Maintenance, Cooling and Trade and reuse improved both cumulative job-years and household bills in all 1,024 settings. Maintenance led on job-years in 590 settings, followed by Food & water in 372, Trade and reuse in 52 and People & culture in 10. A cumulative gain can fade. Maintenance employment was below Continuation in 2051 in 96 settings.
- **Water and affordability.** Food & water lowered demand but increased bills in every setting. Water savings have public value. Test a funded tariff or targeted support against the actual fees families can pay.
- **Electricity and foreign currency.** Storage improved electricity service throughout, with a median $2.60bn increase in cumulative imports. In 188 settings it lost job-years relative to Continuation. Test reliable delivered service against the same spending on grid improvements.
- **Value outside the accounts.** Household bills and job-years omit benefits such as time outdoors, heritage preservation and the quality of care. This analysis assigns no composite welfare score.

## What the first warning hides

The main model displays one warning per run in a fixed order. The last column below checks each problem independently. Counts overlap. [Warning counts by portfolio](data/warnings.csv)

| Issue | First warning | Present anywhere |
|---|---:|---:|
| Unpaid ordinary services | 2,560 | 2,560 |
| Public arrears or external funding gap | 5,072 | 7,632 |
| Essential electricity below the annual threshold | 0 | 0 |
| Operator cash shortfall | 34 | 4,770 |
| Renewal shortfall | 2,318 | 9,216 |
| All proposals held | 0 | 0 |
| Unfunded household spending | 256 | 10,240 |

All 9,216 intervention runs had inadequate deposits at some point and 9,194 also left some expired assets unreplaced. All portfolios had priority electricity for essential uses above the tested threshold. The share of **total** demand served averaged only 58.9% to 77.5% across runs. No external funding gap occurred within these selected ranges.

Peak annual unmet household spending ranged from $29.74bn to $30.75bn after simulated savings draws. The survey-based spending target exceeds modelled income. Informal income, household transfers, savings and survey coverage still need reconciliation. These figures cannot establish actual household deprivation or borrowing.

## Which factors interact?

For each driver the study averages the change from low to high across 512 otherwise identical pairs per package. For a pair of drivers the interaction is how much the first effect changes when the second rises, averaged over 256 matched sets. Effects depend on the endpoint choices. [All 8,250 numerical effects](data/effects.csv) · [Pair counts and medians for selected policy changes](data/paired.csv)

- **Oil and transport.** Raising the programme's import handling limit from 4,500 to 85,000 tonnes per year increased Mixed's extra job-years by 41,564 on average under the oil shock and 110,175 at reference sales. The 68,611 difference is the interaction. Higher logistics capacity had less value when suppliers could not be paid.
- **Replacement and expansion.** Raising the contract reservation from 30% to 48% reduced Mixed's extra job-years in 418 pairs, raised them in 30 and left 64 unchanged. On average, public capital fell $633m, the value due for replacement fell $409m and the unreplaced amount fell $201m. A smaller renewal bill partly reflects fewer installations.
- **Skills and operating costs.** Increasing technician availability from 18,000 to 31,500 raised Mixed's extra job-years in 432 pairs, with 80 unchanged. Average extra job-years rose 57,776 while household bills rose $66.5m relative to Continuation. The cost of creating this additional workforce is outside the comparison.
- **AI and work.** Raising AI eligibility from 32% to 85% increased Mixed's average active user count by 130,263 and cumulative AI spending by $736m on average. The change in its job-year advantage over Continuation averaged just 32. Both policies face the change in eligibility, employer adoption rules and power constraints. This is a relative portfolio comparison and cannot estimate economy-wide job displacement from AI.

## What to test before committing funds

1. Price a maintenance pilot with enforceable replacement deposits and actual workshop availability. Check whether the bill reductions survive verified prices, downtime and replacement costs.
2. Compare water and storage contracts with explicit affordability funding and import commitments. Include the opportunity cost of diverting the same capital from inherited work.
3. Validate payment-system and bank-loss assumptions with lender records. Reconcile household income and expenditure before presenting simulated savings as affordability gains. No tested package establishes national fiscal sustainability.

## Reproduce the study

The [design](design.json) specifies levels and inclusive windows. The five original drivers are oil, water inflow, network losses, cooling demand and programme import capacity. The additional five are bank funding, technicians, capital cost, AI eligibility and the share reserved for contracts. These are assumed operating conditions. Achieving better conditions may require separate, costed investment. See [model methods](../METHODS.md), [source register](../inputs/sources.json), [industry assumptions](../inputs/industries.csv) and [driver units](../inputs/drivers.json).

Run from the national directory with Python 3.13. The numerical study uses only the standard library. Choose a new directory for a full run.

```sh
python3 -B -m unittest -q
python3 -B -m sweep.analyse sweep/data --check
python3 -B -m sweep.batch my-grid --workers 4
python3 -B -m sweep.analyse my-grid
diff sweep/data/receipt.json my-grid/receipt.json
```

Two full local runs, with seven and five workers and different Python hash seeds, produced byte-identical run records and residuals. This checks reproducibility. Accuracy still depends on external evidence.

The local batch ran each package for 300 months, totalling 256,000 simulated years and 3,072,000 monthly accounts. It kept the per-run summaries and [maximum absolute residuals](data/residuals.json) after checking each month. The [receipt](data/receipt.json) records hashes of the model, settings and tables. The [earlier 320 records](../published/cells.csv) are the slice with $1,800m monthly bank inflow, 31,500 technicians, capital cost factor 1, AI eligibility 32% and contract reservation 48%. Match on conditions and package because the larger design renumbers cells.

CI recalculates the tables and signed contrasts from all stored records, checks completeness and balances, matches the earlier slice and replays two opposite settings through the full model. The complete local batch is separate from the routine CI build. To typeset this edition's reviewed narrative and graphics with ReportLab 4.5.1, run `python3 -B -m sweep.brief report.pdf`. Revisit the written interpretation if assumptions or results change.
