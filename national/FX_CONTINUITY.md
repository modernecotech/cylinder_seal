# Can Iraq keep supplying households when oil receipts end?

[National plan](GATEWAY.md) · [All 48 cases](../docs/data/iraq-fx-continuity-cases.csv) · [Monthly FX ledger](../docs/data/iraq-fx-continuity-months.csv)

**The model can keep the common order funded without new catalogue exports.** Each January Iraq reviews its foreign bills before committing more money to equipment. In the central test with repairs, housing and shared facilities, the basic order clears in all 288 months. The country repays $174.74bn of equipment loans plus $38.18bn of interest. It ends with $36.86bn in FX, enough for **14.2 months** at the 2050 import rate.

**Families give something up.** Through 2049, household purchases total $998bn less than in the unchanged case, a 13.9% reduction. National housing supply catches up, slips back and only stays level with demand from 2048 to 2050. Essential power falls short in 5 months and estimated care needs in 288. Local access, medicine availability and life satisfaction remain unverified.

This is a whole-country simulation using the empty [evidence registers](FIELDWORK.md). It assumes the model's domestic production, access to equipment credit and existing oil and legacy export paths. It assumes no new commissioned grid projects or approved automation trials. The reserve eventually runs out if imports continue without replenishment.

![December foreign reserves and housing shortages under annual review](../docs/images/iraq-fx-continuity.svg)

## What can be decided each January?

The rule has no access to future simulation results. The government can revise the expected oil path, seek better bids or commission cheaper local replacements. Only collected receipts enter the FX account.

1. **Read the last closed year.** Count foreign spending on households, services and operations plus unfilled orders. After the opening oil plateau, add the imported equipment share of plant upkeep at the plan's machinery mix. This prices replacement before any further gains from Iraqi sourcing. It leaves out discretionary expansion.
2. **Estimate exposure.** Hold that bill constant. Run the current oil rate down to zero by 2050. Retire legacy trade on the existing schedule. Deduct the model's 8% oil costs and 28% legacy inputs. Sum the positive yearly gaps and keep one further procurement cycle as a sensitivity to what happens after 2050.
3. **Save progressively.** Start when the planned oil decline starts. Aim to reach the projected balance by the first uncovered year. During a deficit year release that year's allowance monthly. Recalculate the whole schedule every January. The combined case targets as much as $157.74bn but actually holds at most $139.42bn.
4. **Settle actual invoices.** Current supply contracts, household orders, debt service and renewal have priority. Any FX left can count towards the objective before new investments. When Iraqi suppliers save FX, use the saving once, protecting renewals before further expansion. This changes cash available for equipment bids. It creates no extra account, export receipt or digital IQD.

**Does one year of orders suffice?** In a separate run, the objective is simply the previous year's use imports and unmet bids, starting after the first closed year. With the same housing and service priorities this leaves $63.99bn of unfilled orders and stops in January 2050. It does not anticipate the loss of oil receipts or plan for replacement equipment.

| Annual review | Basic misses | Homes short in 2050 | 2050 purchases per person | 2050 imports, $bn | Closing FX, $bn |
| --- | ---: | ---: | ---: | ---: | ---: |
| Usual construction order | 0 | 4,390,194 | $4,906 | 32.19 | 39.07 |
| Homes and shared facilities | 0 | 0 | $4,588 | 31.05 | 36.86 |
| Same priorities, lower population | 0 | 1,798,629 | $5,054 | 38.97 | 36.32 |
| Same priorities, oil disruption | 74 | 4,956,318 | $4,237 | 36.04 | 18.64 |

Each row tests 288 months. A basic miss means a household statement or protected product test failed. Purchases include wages and savings. The lower path changes population from 71.93m to 64.49m in 2050. The oil stress changes only the first year's shipment assumption. Its first basic miss is in **2027-01**. The [domestic supply test](SUPPLY_RESPONSE.md) traces which orders failed and checks whether shifting electricity use and retooling can protect them from day one.

## What pays for the change?

| Through 2049, $bn | Equipment loans | Principal paid | Interest | Capital imports | Household purchases |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 174.79 | 174.79 | 38.19 | 978.77 | 7,192.21 |
| Previous orders with homes and sharing | 205.81 | 205.81 | 45.18 | 950.95 | 6,984.08 |
| Annual review with homes and sharing | 174.74 | 174.74 | 38.18 | 885.42 | 6,194.62 |
| Fixed schedule with homes and sharing | 174.74 | 174.74 | 38.18 | 898.78 | 6,076.57 |

The comparison stops at the last year shared with the unchanged case. The same equipment facility can draw more when available cash falls. The model creates no loans for household spending. The fixed schedule below uses hindsight to test how much difference the saving date makes.

## Which bills go unpaid first?

The unchanged case leaves its first ordinary import orders unfilled in **2044-03**. Through December 2049 these gaps total **$141.21bn**. They include discretionary household choices. A missed import order alone does not establish a missed basic entitlement.

The January 2050 check reserves **the whole year's** net production inputs. With no opening FX and no further export receipts, the missing amount is **$718.840m**. That sum covers neither the separate service orders nor ordinary household purchases. The simulation stops before booking a 2050 result.

## If the future shortfalls were known

These backtests use the unchanged run’s later shortfalls to plan savings from 2032. The first spends down the balance by design. The second aims to keep one more cycle available. Housing priority and facility sharing each change one decision against that second row. The last row changes only the population path of the combined plan, from 71.93m to 64.49m residents in 2050.

| Change | Basic misses¹ | Years short of homes | Homes short in 2050 | 2050 purchases per person | Closing FX, $bn |
| --- | ---: | ---: | ---: | ---: | ---: |
| Through 2050 | 0 | 24 | 870,203 | $5,190 | 0.57 |
| Keep another cycle | 0 | 24 | 2,489,918 | $4,577 | 45.95 |
| Prioritise homes | 0 | 15 | 0 | $4,544 | 46.11 |
| Share facilities | 0 | 24 | 2,465,631 | $4,578 | 45.95 |
| Homes and shared facilities | 0 | 15 | 0 | $4,544 | 46.12 |
| Same plan, lower population | 0 | 12 | 0 | $6,742 | 43.59 |

¹ Months out of 288 in which the basic order or its product test fails. Purchases include ordinary income and savings. They are annual 2024 USD equivalents, separate from the unconditional basic order. The [full access test](EVERYDAY.md) remains unverified.

**Repairs and housing** get first call on funded construction from the opening year. This changes the 2050 national shortage from 2,489,918 to 0 homes. **Shared facilities** let eleven services bid for two uses of a setup, including kitchens after class, evening computer access and mobile cinema. The bids include coordination costs. Their staffing and operating terms still need testing.

**Opening oil disruption.** Holding the combined plan fixed and applying the [gateway shipment stress](GATEWAY.md) in 2027 leaves the basic order underpaid in 110 of 276 closed months, starting 2027-01. 2050-01 needs an additional USD 719.287m to cover protected production inputs. A saving rule starting in 2032 cannot repair an opening-year loss. Before relying on this plan, price an opening supply agreement and establish a source of FX and its repayment terms.

The fixed schedule leaves $46.12bn after $44.10bn of 2050 imports. It retains more cash than the annual review and finances fewer household purchases through 2049. Neither result establishes recurring post-oil income.

## How the schedule works

1. Replay the unchanged economy. Record each monthly unfilled household, service and equipment order. A failed final January provides the net input shortfall.
2. Estimate one procurement cycle at **$43.45bn**. Add that shortfall to the prior year's ordinary household and service imports plus unfilled orders. Equipment already paid through protected inputs stays out of the second sum. Repeat the previous year's monthly pattern for those orders. This deliberately assumes unchanged demand in the planning calculation.
3. Add the observed pre-2050 gaps once. The two peak balance objectives are **$184.66bn** and **$228.11bn**. Raise the objective evenly up to the month before the first gap. Release each planned amount when its bill falls due. January already protects later input contracts, so the schedule releases that portion together.
4. Rerun the entire economy. Current bills, household orders, scheduled loan payments and equipment renewal take precedence. Reserve only cash available before new investment. When Iraqi sourcing saves FX, preserve any remaining objective after renewals before expanding again. Actual balances may fall short or exceed the plan. The reserve is part of the existing FX balance. It never enters income, exports or digital IQD issuance.
5. Recheck the resulting deliveries, prices, working capital and credit. Production, applications for credit and demand can all change. The schedule uses hindsight from the first simulation. A live decision would need dated tenders, declining-oil scenarios and regular updates using observed orders.

## When to start

The table tests every January before the first gap. The extra-cycle rule passes the basic, arrears, debt and opening-cash checks in 6 starts. **2032** is the latest passing start with no increase in cumulative equipment borrowing or interest over the unchanged case. It serves as a common comparison date. A different oil path changes the result.

| Start in January | Through 2050 | Keep another cycle | Loans², $bn | Year-end 2050 FX², $bn |
| --- | ---: | ---: | ---: | ---: |
| 2027 | Pass | Pass | 212.50 | 43.59 |
| 2028 | Pass | Pass | 205.95 | 43.59 |
| 2029 | Pass | Pass | 193.40 | 43.59 |
| 2030 | Pass | Pass | 183.83 | 44.80 |
| 2031 | Pass | Pass | 175.00 | 45.57 |
| 2032 | Pass | Pass | 174.79 | 45.95 |
| 2033 | 8 exposed | 8 exposed | 174.79 | 46.23 |
| 2034 | 14 exposed | 14 exposed | 174.79 | 46.69 |
| 2035 | 27 exposed | 27 exposed | 174.79 | 47.29 |
| 2036 | 34 exposed | 24 basic misses | 174.79 | 44.64 |
| 2037 | 35 exposed | 35 exposed | 174.79 | 46.22 |
| 2038 | 1 basic miss | 35 exposed | 174.79 | 46.37 |
| 2039 | 1 basic miss | 35 exposed | 174.79 | 46.64 |
| 2040 | 1 basic miss | 35 exposed | 174.79 | 20.35 |
| 2041 | 11 basic misses | 11 basic misses | 174.79 | 0 |
| 2042 | Stopped | Stopped | 174.79 | — |
| 2043 | Stopped | Stopped | 174.79 | — |
| 2044 | Stopped | Stopped | 174.79 | — |

² Loans and closing balances refer to the extra-cycle rule. Exposed months have insufficient opening cash for protected inputs, requested public service inputs and scheduled equipment debt before that month's receipts. A basic miss takes precedence in this display. The CSV reports both measures. A stopped case leaves unavailable results blank.

## Annual accounts for the annual review with homes and shared facilities

All money in billion constant 2024 USD. Imports include capital. Household use includes domestic purchases. Only the FX cost of imports enters the foreign cash reconciliation. Closing FX equals opening cash plus exports and draws less principal, interest and imports in this case. Figures round independently.

| Year | Open | Exports | Borrow | Principal | Interest | Imports | Of which capital | Close | Household use | Homes short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 40.00 | 112.03 | 52.70 | 0 | 0.97 | 148.26 | 74.43 | 55.51 | 154.42 | 2,621,731 |
| 2028 | 55.51 | 111.92 | 45.74 | 0 | 3.00 | 153.39 | 84.75 | 56.78 | 149.75 | 2,333,364 |
| 2029 | 56.78 | 111.80 | 42.27 | 6.59 | 4.45 | 155.62 | 98.19 | 44.18 | 152.03 | 1,940,628 |
| 2030 | 44.18 | 111.68 | 11.82 | 12.31 | 5.22 | 119.64 | 84.25 | 30.52 | 165.86 | 2,227,366 |
| 2031 | 30.52 | 106.49 | 22.21 | 17.59 | 5.39 | 120.84 | 88.10 | 15.39 | 166.68 | 1,954,718 |
| 2032 | 15.39 | 101.30 | 0 | 19.07 | 5.18 | 64.12 | 42.61 | 28.32 | 172.54 | 1,537,689 |
| 2033 | 28.32 | 96.10 | 0 | 21.84 | 4.37 | 75.18 | 55.15 | 23.03 | 175.66 | 976,512 |
| 2034 | 23.03 | 90.91 | 0 | 21.84 | 3.49 | 58.82 | 28.11 | 29.79 | 275.66 | 557,233 |
| 2035 | 29.79 | 85.72 | 0 | 21.84 | 2.62 | 30.74 | 10.43 | 60.30 | 282.90 | 0 |
| 2036 | 60.30 | 80.25 | 0 | 21.84 | 1.75 | 62.27 | 32.54 | 54.70 | 271.16 | 0 |
| 2037 | 54.70 | 74.79 | 0 | 15.25 | 0.99 | 30.78 | 10.54 | 82.47 | 343.12 | 441,396 |
| 2038 | 82.47 | 69.32 | 0 | 9.54 | 0.49 | 61.44 | 37.92 | 80.33 | 286.61 | 313,880 |
| 2039 | 80.33 | 63.85 | 0 | 4.25 | 0.20 | 28.74 | 10.56 | 110.99 | 352.85 | 780,601 |
| 2040 | 110.99 | 58.39 | 0 | 2.78 | 0.06 | 67.80 | 44.52 | 98.74 | 291.09 | 151,519 |
| 2041 | 98.74 | 52.66 | 0 | 0 | 0 | 26.23 | 10.52 | 125.17 | 353.24 | 636,087 |
| 2042 | 125.17 | 46.93 | 0 | 0 | 0 | 55.40 | 36.86 | 116.70 | 297.83 | 0 |
| 2043 | 116.70 | 41.20 | 0 | 0 | 0 | 24.93 | 10.98 | 132.97 | 364.77 | 516,594 |
| 2044 | 132.97 | 35.48 | 0 | 0 | 0 | 32.10 | 18.17 | 136.35 | 322.02 | 0 |
| 2045 | 136.35 | 29.75 | 0 | 0 | 0 | 27.39 | 15.75 | 138.71 | 330.16 | 550,739 |
| 2046 | 138.71 | 23.80 | 0 | 0 | 0 | 38.50 | 26.66 | 124.01 | 309.90 | 380,236 |
| 2047 | 124.01 | 17.85 | 0 | 0 | 0 | 26.69 | 16.46 | 115.16 | 339.45 | 282,162 |
| 2048 | 115.16 | 11.90 | 0 | 0 | 0 | 32.23 | 23.30 | 94.83 | 317.23 | 0 |
| 2049 | 94.83 | 5.95 | 0 | 0 | 0 | 32.87 | 24.61 | 67.91 | 319.69 | 0 |
| 2050 | 67.91 | 0 | 0 | 0 | 0 | 31.05 | 23.25 | 36.86 | 329.98 | 0 |

## Reproduce and inspect

Run `python3 -B scripts/fx_continuity.py --check` at the repository root. Omit `--check` to rebuild the two CSVs, chart and this guide. The [schedule](iraq/life/fx_continuity.py) feeds the [monthly settlement](iraq/life/settlement.py) and [local sourcing](iraq/life/sourcing.py). The [audit](iraq/audit.py) reconstructs what remained for equipment before borrowing.

The monthly download contains the unchanged case, previous orders with shared facilities and housing priority, and the central and disrupted versions of both the annual review and fixed schedule with the same priorities. Amounts ending in `_m` are millions of constant 2024 USD, except residents in millions of people. The target, cash set aside before expansion, and opening and closing FX are stocks. Other receipts and other financing are net entries. Protected, household, service and capital figures describe overlapping parts of the import account. Use total imports once. Basic issuance and household use refer to domestic provision. The unpaid basic amount tests the invoice alone. The full coverage test also checks household statements and goods after a completed run.
