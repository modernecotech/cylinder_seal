# Can Iraq protect basic living standards throughout the transition?

**The central plan meets its monthly basket promise in the simulation. It does not yet demonstrate sustainable living conditions for everyone.** Families can receive the full basket while a home, care appointment or water connection is unavailable. A plan that misses even one group for one month fails the basic test. A later payment cannot restore that month of security.

[National plan](../README.md) · [74 results](data/iraq-security.csv) · [Annual accounts](data/iraq-security-years.csv) · [Monthly cash flows](data/iraq-security-months.csv) · [Exact cases](data/iraq-security-cases.json)

Of the 74 tests, **30 clear the basket, debt and timing checks**, 18 remain exposed to payment timing, seven leave late or outstanding obligations, 17 miss the basket and two cannot finish. Some financing offers lead to identical outcomes when no extra credit is drawn. The counts describe the cases tested and give no estimate of the likelihood of success. None establishes universal access to the physical services below.

## What counts as success?

The [test](../national/iraq/life/security.py) checks the represented population and every household group in each month from January 2027 through December 2050. Current matched provision must cover the requirement after credited services. Any unmet essential, gap without earnings or missing current credit counts, even if old claims clear later. The central run covers four groups over 288 months. These are representative households. The model cannot establish that each individual in each district obtained each item.

The [two illustrative goods checks](iraq-basic-orders.md) rule out eight cases that would clear on money alone. The CSV separates months short of funding (`financial_short_months`) from months short of goods (`goods_short_months`). The combined measure counts each affected month once. A paid clothing order can buy too little upkeep at that month's price.

1. **Missed** means the household test failed. Basic provision takes precedence over discretionary spending, investment returns and terminal GDP.
2. **Unsettled** means the basket cleared but public bills or equipment payments fell into arrears, or a bridge balance remained at the end. A late payment still counts after it is made.
3. **Exposed** means the accounts settled, but opening FX in at least one month would not have covered protected production inputs, requested public service imports and scheduled equipment principal and interest before new receipts. This extra timing test does not assume all imports must be prepaid. It excludes ordinary shopping and new capital orders and sets no reserve target.
4. **Cleared** means all three checks passed under that case's terms. **Incomplete** means the simulation could not finish. No results are imputed for the missing period.

## When should Iraq borrow more?

<!-- begin funding -->

| Plan or stress | Basket misses | Draws $bn | Interest paid $bn | Lowest FX $bn | Months exposed | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Basket first | 0 | 150.00 | 32.81 | 18.78 | 0 | Cleared |
| No equipment credit | 6 | 0 | 0 | 0 | 30 | Missed |
| Central with standby | 0 | 158.57 | 34.64 | 23.72 | 0 | Cleared |
| Four years to open | 0 | 150.00 | 45.08 | 1.26 | 7 | Exposed |
| Four years with standby | 0 | 187.52 | 56.15 | 6.49 | 0 | Cleared |
| Four years and $10bn | 0 | 150.00 | 45.16 | 0.45 | 20 | Exposed |
| Combined with standby | 0 | 212.50 | 63.75 | 3.94 | 0 | Cleared |

<!-- end funding -->

Basket misses and exposure are months. Draws and interest are cumulative equipment cash flows in billions of US dollars. Lowest FX is the lowest monthly closing balance. “Four years” doubles the installation period. “Combined” also starts with $10bn of usable foreign cash instead of $40bn.

**First find the account that is short.** A late domestic remittance, an equipment invoice in dollars and unavailable local production call for different responses.

### A domestic payment arrives late

With a one-month oil remittance delay and no advance, the Treasury misses $1.943bn equivalent of payroll in January 2027 and all four household groups miss the basket. There is still foreign cash. A domestic bank can lend **2.526 trillion IQD** against an already earned remittance. The draw is limited by the unpaid public bills after ordinary funding and contingency, the new receivable and the bank's available liquidity. The full principal returns in February out of $7.167bn equivalent remitted. Interest costs $2.405m equivalent, included once in Treasury interest. Other borrowing continues, so total Treasury debt falls by only $439m that month.

No advance is needed with same-month settlement. Unproduced oil cannot secure a loan. The bank advance neither creates additional foreign cash nor qualifies as a household sale. The [monthly accounts](data/iraq-security-months.csv) separate the advance from equipment credit and ordinary public debt.

### Machinery must arrive before it earns export receipts

The first five years request $250bn of industrial orders. The assumed imported share of 85% gives $212.5bn of potentially eligible invoices. A standby offer can finance up to those invoices, subject to actual delivery, available terms and the existing import-cover rule. Only the amount drawn earns interest. The central offer is $150bn at 4% annually with eight years of principal payments starting at commissioning. Both offers are assumptions. No lender has agreed to them in this exercise.

<!-- begin repayments -->

| Year | Central draws | Principal | Interest | Balance | Delayed build draws | Principal | Interest | Balance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 52.70 | 0 | 0.97 | 52.70 | 52.70 | 0 | 0.97 | 52.70 |
| 2028 | 46.65 | 0 | 3.05 | 99.35 | 46.65 | 0 | 3.05 | 99.35 |
| 2029 | 28.38 | 6.59 | 4.13 | 121.14 | 49.72 | 0 | 4.87 | 149.07 |
| 2030 | 14.08 | 12.42 | 4.74 | 122.80 | 24.32 | 0 | 6.34 | 173.39 |
| 2031 | 8.19 | 15.97 | 4.88 | 115.03 | 14.13 | 6.59 | 6.96 | 180.93 |
| 2032 | 0 | 17.73 | 4.28 | 97.30 | 0 | 12.42 | 7.01 | 168.51 |
| 2033 | 0 | 18.75 | 3.55 | 78.55 | 0 | 18.63 | 6.40 | 149.88 |
| 2034 | 0 | 18.75 | 2.80 | 59.80 | 0 | 21.67 | 5.60 | 128.21 |
| 2035 | 0 | 18.75 | 2.05 | 41.05 | 0 | 23.44 | 4.70 | 104.77 |
| 2036 | 0 | 18.75 | 1.30 | 22.30 | 0 | 23.44 | 3.76 | 81.33 |
| 2037 | 0 | 12.16 | 0.67 | 10.14 | 0 | 23.44 | 2.82 | 57.89 |
| 2038 | 0 | 6.33 | 0.29 | 3.81 | 0 | 23.44 | 1.89 | 34.45 |
| 2039 | 0 | 2.78 | 0.10 | 1.02 | 0 | 16.85 | 1.07 | 17.59 |
| 2040 | 0 | 1.02 | 0.02 | 0 | 0 | 11.02 | 0.50 | 6.57 |
| 2041 | 0 | 0 | 0 | 0 | 0 | 4.81 | 0.17 | 1.77 |
| 2042 | 0 | 0 | 0 | 0 | 0 | 1.77 | 0.04 | 0 |

<!-- end repayments -->

All entries are $bn. Each block shows annual draws, principal paid, interest paid and closing principal. The delayed build uses the standby offer. Balances reconcile before rounding.

- **Central case.** Keep the original offer. Equipment debt peaks at $125.55bn. The lowest opening margin is $15.50bn in January 2035. The expanded facility adds $1.83bn interest without preventing a single additional missed month.
- **Longer construction.** Raising cumulative draws by $37.52bn costs $11.06bn more in interest than the four-year build on ordinary terms. It removes seven months of timing exposure. With just $10bn at opening, the combined case uses the whole standby and has only $209m of margin at its weakest point.
- **Cost of funding.** At 9%, the central schedule costs $73.79bn of interest, leaving only $0.86bn of minimum timing margin. Test binding quotes, fees, currency risk, rollover and the existing debt calendar before committing orders. The equipment schedule ends, but ordinary public debt still stands at $130.23bn equivalent in 2050.

Staging the investment offer at 48% with ordinary credit also clears the four-year case. It costs $45.02bn in equipment interest and leaves $1.41bn of minimum timing margin. Simulated 2050 purchases per person fall to $58,917 compared with $73,322 under the expanded credit offer. This is a financing alternative if lenders cannot extend the line.

### What happens when construction delays coincide with expensive credit?

The first four cases keep the same household import policy, start with $40bn and allow four years for construction. Staging lowers the investment offer from 52% to 48%. The low FX case starts with $10bn. The final two cases instead apply the trade shock below with normal construction timing.

<!-- begin compound -->

| Plan or stress | Basket misses | Draws $bn | Interest paid $bn | Lowest FX $bn | Months exposed | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Delay at 9% / As proposed | 0 | 150.00 | 101.59 | 0.45 | 15 | Exposed |
| Delay at 9% / Invoice standby | 0 | 204.99 | 138.44 | 3.94 | 1 | Exposed |
| Delay at 9% / Staging alone | 0 | 150.00 | 101.32 | 1.41 | 15 | Exposed |
| Delay at 9% / Invoice standby + staging | 0 | 193.59 | 130.36 | 6.47 | 0 | Cleared |
| Delay and low FX at 9% / Invoice standby + staging | 0 | 212.50 | 143.44 | 1.17 | 14 | Exposed |
| Trade at 9% / Invoice standby | 0 | 179.26 | 88.79 | 0 | 67 | Unsettled |
| Trade at 9% / Staged investment | 0 | 0 | 0 | 28.71 | 0 | Cleared |

<!-- end compound -->

At 9%, extra credit alone leaves a $430m opening FX shortfall in the worst month if bills precede receipts. Combining standby credit with staging leaves a **$1.95bn positive margin**. This combination draws $11.41bn less and pays $8.08bn less interest than standby alone. It leaves $21.49bn in unfilled ordinary orders over 2027–30. Annual purchases in 2050 fall from $69,123 per resident with standby alone to $58,042. The basket still clears every month in both cases.

With only $10bn at opening, even the combined offer leaves 14 exposed months. Under the separate trade shock, the expanded loan at 9% causes **33 months with overdue equipment payments**. Staging and removing extra imports for displaced wallet orders clears that case but increases unfilled ordinary orders in 2027–30 from $15.93bn to $64.78bn. Negotiate repayment dates against construction and cash receipts. Check lost household purchases before agreeing to defer orders.

### What does the Treasury still owe?

<!-- begin treasury -->

| Year | Collected | Gross loans | Principal | Interest | IQD retired | Closing public debt | FX loan service / exports |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 103.18 | 8.55 | 7.81 | 1.93 | 5.83 | 130.23 | 0.87% |
| 2028 | 106.81 | 7.81 | 7.81 | 1.93 | 6.99 | 130.23 | 2.74% |
| 2029 | 113.65 | 7.81 | 7.81 | 1.93 | 13.57 | 130.23 | 9.65% |
| 2030 | 119.21 | 7.81 | 7.81 | 1.93 | 18.85 | 130.23 | 15.46% |
| 2031 | 116.97 | 7.81 | 7.81 | 1.93 | 16.25 | 130.23 | 19.70% |
| 2032 | 116.63 | 7.81 | 7.81 | 1.93 | 15.47 | 130.23 | 21.86% |
| 2033 | 114.67 | 7.81 | 7.81 | 1.93 | 13.07 | 130.23 | 21.51% |
| 2034 | 125.36 | 7.81 | 7.81 | 1.93 | 23.27 | 130.23 | 19.89% |
| 2035 | 129.00 | 7.81 | 7.81 | 1.93 | 26.47 | 130.23 | 17.07% |
| 2036 | 139.70 | 7.81 | 7.81 | 1.93 | 36.70 | 130.23 | 12.00% |
| 2040 | 271.53 | 7.81 | 7.81 | 1.93 | 167.76 | 130.23 | 0.24% |
| 2050 | 1,399.83 | 7.81 | 7.81 | 1.93 | 1,295.00 | 130.23 | 0% |

<!-- end treasury -->

The central Treasury columns are billions of nominal model dollars at the fixed conversion. Gross loans include refinanced maturities. Interest is already included in current bills. Public retirement is a use of collected cash that extinguishes digital IQD. The last column compares separate foreign equipment principal and interest paid with gross exports, including oil. Imported inputs and other bills still need to be covered from those receipts.

Across 2027–50 the Treasury borrows $188.27bn equivalent gross, pays $187.53bn of principal and incurs $46.41bn interest. After the initial deficit, it refinances about $7.81bn each year. The settlement uses available fiscal surpluses to retire circulating digital IQD before repaying extra public principal. It assumes continued access to domestic refinancing. A future lender review needs to stress bank funding and maturity renewal as well as external rates.

The [IMF's 2025 Iraq staff report](https://meetings.imf.org/en/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf) reports about $100.3bn in gross reserves at end-2024. That historical stock does not establish how much the Treasury could use. The $40bn opening trade balance here is a scenario assumption. Gross reserves, public revenue and a multi-year lending commitment have different owners and maturities.

## How balanced is the development plan?

<!-- begin development -->

| Year | Homes missing | Care need met | Learning hours | Paid hours | Water short, million m³ | Power short, GWh | Local share of machine orders |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 2,590,883 | 15.7% | 3.8 | 492.4 | 998 | 49,032 | 0% |
| 2031 | 3,373,427 | 16.5% | 4.0 | 148.2 | 1,090 | 10,820 | 54.9% |
| 2035 | 2,084,277 | 16.8% | 4.1 | 85.8 | 909 | 789 | 83.6% |
| 2040 | 0 | 17.1% | 4.1 | 79.3 | 466 | 637 | 89.3% |
| 2050 | 0 | 17.2% | 4.2 | 134.7 | 379 | 239 | 88.6% |

<!-- end development -->

The central housing shortfall lasts through 2038. All 72 completed runs show a water shortfall in all 24 years. Even the best case has at least 19 years with some unserved electricity. These are system-wide deficits. The accounts cannot identify the particular homes affected or show which people lacked several services together. In 2027 the central run records joint access as unknown for all 48.67 million residents. See the [regional provision estimates](data/iraq-regional-provision.csv).

Hours are annual averages per adult. Care, learning and culture measure equivalent service time at the original contact hours. Local machine sourcing compares the value supplied locally with orders. It does not establish the domestic content of components, control of software or the ability to repair equipment during an import interruption.

### Care, learning and time

<!-- begin care -->

| Care order and budget share | Care h | Need met | Learning h | Culture h | Paid work h | HDI proxy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Basket first | 57.31 | 17.22% | 4.21 | 6.70 | 134.7 | 0.8579 |
| Full care need / 60% budget | 57.31 | 17.22% | 4.21 | 6.70 | 134.7 | 0.8385 |
| Full care need / 80% budget | 77.40 | 23.25% | 2.26 | 3.44 | 136.6 | 0.8401 |
| Full care need / 100% budget | 91.54 | 27.50% | 0 | 0 | 136.8 | 0.7834 |

<!-- end care -->

The 2050 central programme targets 18% of the estimated 332.86 hours of care needed per adult. It delivers 57.31 hours. The other cases request the entire estimated need and vary care's share of the service budget. The HDI proxy responds to that denominator as well as to delivery. Changing the target can change the reported index even without a comparable change in lives. Unmeasured family or private care might meet some of the remaining need.

Moving all service funding to care still meets less than three tenths of estimated need and eliminates funded learning and culture in this account. Preserve access to those services and cost additional local clinics, accessible transport, home support, staff and supplies separately. Measure visits completed, unmet hours by need and waiting time. A paid hour saved by automation can become a care hour only if people choose and are able to provide it.

### Decisions by phase

| Period | Priority for the next investment decision | Evidence to require |
| --- | --- | --- |
| 2027–30 | Secure food, utilities, essential inputs and income settlement. Arrange receivable finance before the first payroll and price alternative equipment schedules before ordering. | Monthly household deliveries, bank liquidity, actual supplier quotes, commissioning dates and repayment capacity under delay. |
| 2031–35 | Bring forward serviced housing and water connections where the housing gap peaks. Maintain farming water, grid reliability, freight, domestic spares and training alongside plant construction. | Occupied homes, dependable water by catchment, unserved electricity, crop losses, machine uptime and trained maintenance crews by district. |
| 2036–42 | Repay equipment credit and expand export lines against repeat orders. Protect care, education, recreation and voluntary time as paid hours fall. | Net collected FX after imported inputs, customer retention, care hours, school attendance and actual time-use surveys. |
| 2043–50 | Replace ageing equipment and verify the resilience of domestic robotics, energy and water systems. Check who can use the accumulated income. | Replacement costs, local component and software rights, household prices and access by income, disability, location and age. |

The model still reports water and electricity shortages in 2050. The [material catalogue](../national/ECONOMY.md) gives potential routes, with no verified supply credited from the 75 entries. Validate geology, water withdrawals, emissions, waste and maintenance costs before treating those routes as available. The phase priorities above are recommendations requiring costed bids.

### Commercial and monetary risk

The central path reaches $13.34tn annual real GDP and $2.62tn of non-crude exports by 2050, including $1.89tn of services. This scale depends on the assumed foreign customers, prices and productivity. Verify tourism arrivals and bed nights, repeat service contracts, licence renewals and net export receipts before using these sales to underwrite borrowing.

Closing foreign cash reaches $7.72tn. Producers hold $3.49tn equivalent and residents have $4.85tn equivalent in savings. Outstanding production-linked issuance is about 1,298 trillion IQD. These stocks cannot be added together as free public money. Reconcile who owns the claims, what can be converted and how prices and supply respond when savings are spent. Of $80,135 in annual purchases per resident, only about $1,970 is basic provision in constant prices. The [household demand experiments](transition-income.md) show how much discretionary spending depends on assumptions.

## Where do the bridges fail?

<!-- begin stress -->

| Scenario | Result | Short months | Late public bills¹ | Late equipment payments¹ | Exposed months | Unfilled orders 2027–30 $bn | 2050 purchases $/person |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Basket first | Cleared | 0 | 0 | 0 | 0 | 15.95 | 80,135 |
| No equipment credit | Missed | 6 | 0 | 0 | 30 | 19.95 | 69,203 |
| Delayed receipt without advance | Missed | 1 | 1 | 0 | 0 | 16.42 | 79,694 |
| Delayed receipt with advance | Cleared | 0 | 0 | 0 | 0 | 15.95 | 80,135 |
| Interest at 9% | Cleared | 0 | 0 | 0 | 0 | 15.93 | 78,435 |
| No funded payroll netting | Missed | 1 | 0 | 0 | 0 | 15.96 | 79,759 |
| No ready supply | Missed | 288 | 0 | 0 | 0 | 0 | 23,083 |
| One quarter ready | Incomplete | — | — | — | — | — | — |
| Slow automation | Cleared | 0 | 0 | 0 | 0 | 15.92 | 16,991 |
| 20% private hours from 2027 | Missed | 287 | 189 | 0 | 58 | 31.11 | 43 |
| 20% private hours from 2034 | Cleared | 0 | 0 | 0 | 0 | 15.95 | 56,906 |
| Same hours with slow automation | Missed | 74 | 77 | 4 | 70 | 15.92 | 3,813 |
| Chip disruption | Cleared | 0 | 0 | 0 | 0 | 15.95 | 49,499 |
| No volunteer hours | Cleared | 0 | 0 | 0 | 0 | 16.20 | 80,111 |
| No optional issue or extra savings | Cleared | 0 | 0 | 0 | 0 | 15.95 | 41,592 |
| Oil ends in 2031 | Incomplete | — | — | — | — | — | — |
| Oil ends in 2035 | Unsettled | 0 | 22 | 11 | 14 | 15.95 | 74,972 |
| Opening FX of $10bn | Exposed | 0 | 0 | 0 | 2 | 16.12 | 77,395 |
| Four years to open | Exposed | 0 | 0 | 0 | 7 | 22.41 | 70,109 |
| Four years and $10bn | Exposed | 0 | 0 | 0 | 20 | 23.20 | 66,869 |
| Trade shock | Exposed | 0 | 0 | 0 | 59 | 15.95 | 56,615 |
| Central with standby | Cleared | 0 | 0 | 0 | 0 | 15.95 | 80,129 |
| Opening FX with standby | Cleared | 0 | 0 | 0 | 0 | 16.16 | 80,180 |
| Four years with standby | Cleared | 0 | 0 | 0 | 0 | 22.53 | 73,322 |
| Combined with standby | Cleared | 0 | 0 | 0 | 0 | 22.62 | 71,831 |
| Oil 2031 with standby | Missed | 59 | 213 | 240 | 230 | 15.95 | 920 |
| Oil 2035 with standby | Unsettled | 0 | 22 | 6 | 10 | 15.95 | 74,996 |
| Trade with standby | Exposed | 0 | 0 | 0 | 64 | 15.95 | 56,004 |
| Trade / Staging alone | Exposed | 0 | 0 | 0 | 42 | 15.42 | 50,249 |
| Trade / No extra wallet imports | Exposed | 0 | 0 | 0 | 24 | 64.86 | 69,898 |
| Trade / Staged investment | Cleared | 0 | 0 | 0 | 0 | 64.78 | 55,256 |
| Oil 2035 / No extra wallet imports | Cleared | 0 | 0 | 0 | 0 | 64.86 | 73,492 |
| Oil 2035 / Staged investment | Unsettled | 0 | 1 | 0 | 0 | 64.78 | 57,072 |
| Oil 2031 / No extra wallet imports | Unsettled | 0 | 110 | 56 | 32 | 64.86 | 47,632 |
| Oil 2031 / Staged investment | Unsettled | 0 | 108 | 48 | 29 | 64.78 | 43,837 |
| Fewer hours and slow automation / No extra wallet imports | Missed | 13 | 50 | 0 | 5 | 64.80 | 5,513 |
| Fewer hours and slow automation / Staged investment | Missed | 14 | 61 | 0 | 0 | 64.78 | 5,264 |
| Four years / Staging alone | Cleared | 0 | 0 | 0 | 0 | 21.47 | 58,917 |
| Delay at 9% / As proposed | Exposed | 0 | 0 | 0 | 15 | 22.39 | 65,624 |
| Delay at 9% / Invoice standby | Exposed | 0 | 0 | 0 | 1 | 22.47 | 69,123 |
| Delay at 9% / Staging alone | Exposed | 0 | 0 | 0 | 15 | 21.36 | 55,366 |
| Delay at 9% / Invoice standby + staging | Cleared | 0 | 0 | 0 | 0 | 21.49 | 58,042 |
| Delay at 9% / No extra wallet imports | Missed | 11 | 0 | 0 | 0 | 82.44 | 75,536 |
| Delay at 9% / Invoice standby + no extra wallet imports | Missed | 11 | 0 | 0 | 0 | 82.44 | 75,536 |
| Delay at 9% / Staged investment | Missed | 5 | 0 | 0 | 0 | 78.39 | 59,518 |
| Delay at 9% / Invoice standby + staged investment | Missed | 5 | 0 | 0 | 0 | 78.39 | 59,518 |
| Delay and low FX at 9% / As proposed | Exposed | 0 | 0 | 0 | 35 | 23.84 | 61,350 |
| Delay and low FX at 9% / Invoice standby | Exposed | 0 | 0 | 0 | 26 | 22.52 | 65,896 |
| Delay and low FX at 9% / Staging alone | Exposed | 0 | 0 | 0 | 33 | 22.49 | 52,375 |
| Delay and low FX at 9% / Invoice standby + staging | Exposed | 0 | 0 | 0 | 14 | 21.55 | 55,712 |
| Delay and low FX at 9% / No extra wallet imports | Missed | 11 | 0 | 0 | 0 | 83.66 | 76,134 |
| Delay and low FX at 9% / Invoice standby + no extra wallet imports | Missed | 11 | 0 | 0 | 0 | 83.66 | 76,134 |
| Delay and low FX at 9% / Staged investment | Missed | 6 | 0 | 0 | 0 | 78.98 | 60,263 |
| Delay and low FX at 9% / Invoice standby + staged investment | Missed | 6 | 0 | 0 | 0 | 78.98 | 60,263 |
| Trade at 9% / As proposed | Exposed | 0 | 0 | 0 | 59 | 15.93 | 53,458 |
| Trade at 9% / Invoice standby | Unsettled | 0 | 0 | 33 | 67 | 15.93 | 50,596 |
| Trade at 9% / Staging alone | Exposed | 0 | 0 | 0 | 51 | 15.42 | 47,098 |
| Trade at 9% / Invoice standby + staging | Unsettled | 0 | 0 | 19 | 51 | 15.42 | 45,784 |
| Trade at 9% / No extra wallet imports | Exposed | 0 | 0 | 0 | 24 | 64.86 | 69,898 |
| Trade at 9% / Invoice standby + no extra wallet imports | Exposed | 0 | 0 | 0 | 24 | 64.86 | 69,898 |
| Trade at 9% / Staged investment | Cleared | 0 | 0 | 0 | 0 | 64.78 | 55,256 |
| Trade at 9% / Invoice standby + staged investment | Cleared | 0 | 0 | 0 | 0 | 64.78 | 55,256 |
| Full care need / 60% budget | Cleared | 0 | 0 | 0 | 0 | 15.95 | 80,135 |
| Full care need / 80% budget | Cleared | 0 | 0 | 0 | 0 | 15.99 | 80,121 |
| Full care need / 100% budget | Cleared | 0 | 0 | 0 | 0 | 16.03 | 80,119 |
| Population / medium | Cleared | 0 | 0 | 0 | 0 | 16.08 | 69,249 |
| Population / constant | Cleared | 0 | 0 | 0 | 0 | 16.01 | 76,501 |
| Population / fall2 | Cleared | 0 | 0 | 0 | 0 | 15.89 | 83,551 |
| Population / recent | Cleared | 0 | 0 | 0 | 0 | 15.85 | 85,806 |
| Population / departures | Cleared | 0 | 0 | 0 | 0 | 15.48 | 87,381 |
| Population / flat | Cleared | 0 | 0 | 0 | 0 | 13.13 | 112,674 |
| Population / smaller | Cleared | 0 | 0 | 0 | 0 | 15.95 | 79,122 |
| Population / larger | Cleared | 0 | 0 | 0 | 0 | 15.95 | 81,049 |
| Population / schools | Cleared | 0 | 0 | 0 | 0 | 15.93 | 80,459 |

<!-- end stress -->

¹ Counts of months with arrears, including arrears subsequently cleared. Unfilled orders are ordinary household wallet demand, separate from the basic entitlement. “Staging alone” and “Invoice standby + staging” retain the extra imports and lower the investment offer to 48%. “Staged investment” combines that change with removing the extra imports. A dash identifies a run without a complete outcome. These cases are selected tests, not probabilities.

- **Trade.** The shock combines 60% potential orders, a 10% rival price response, the AI control at 40 and raw and advanced import shares of 24% and 10%. Larger credit increases exposure from 59 to 64 months. Removing extra imports that replace displaced wallet purchases and returning the investment offer from 52% to 48% clears the timing test. Ordinary unfilled orders rise from $15.95bn to $64.78bn during 2027–30. Publish that sacrifice alongside the protected basket.
- **Oil.** Ending oil exports in 2035 leaves 22 months with public arrears and 11 with late equipment payments despite an intact basket. Removing extra wallet imports clears this case. Ending oil exports in 2031 leaves a $354.58m protected input shortfall in January 2050 on ordinary terms. The larger facility still misses 59 months. Removing the extra wallet imports protects the basket but leaves overdue obligations. Secure substitute receipts or reduce imported requirements before committing to that exit.
- **Physical readiness.** With no ready supply the basket fails throughout. With a quarter ready, producer cash falls $228.99m equivalent short in May 2027. When private hours fall to 20% from 2034, rapid automation protects provision but slower automation misses 74 months. Removing extra wallet imports reduces those misses to 12 but still fails the household test. Verify delivered capacity before relying on lower paid hours. Voluntary participation remains a right.
- **Population.** The central package passes under all ten supplied demographic paths. That exercise varies population separately from the other stresses. Household group averages can hide local shortages and unequal access.

## Reproduce or challenge this plan

Run from the repository root, using a fresh output directory.

```sh
python3 -B national --economy --terms docs/data/transition-terms.json --protect-basics --out /tmp/iraq-protected
python3 -B scripts/sustainability.py --check --jobs 4
(cd national && python3 -B -m unittest test_security)
```

Without an explicit terms file, `--economy --protect-basics` starts with [physical provision and Iraqi service equipment](iraq-service-equipment.md). The 74 comparisons here retain the original Basket first inputs. The physical plan also tests delaying additional care until the first financed plant opens if earlier offers fail. Its monthly delivery report shows what households may still lack after payments clear.

The ordinary Basket first replay reports the checks for the requested terms. With `--protect-basics`, the planner reruns the proposal, standard equipment credit if reduced, and standby credit against eligible invoices. It tries each available credit offer again with staged investment before testing the same combinations without extra imports for displaced wallet orders. This prioritises keeping household options available. If those offers fail, it [tests the construction catalogue and nearby investment settings](iraq-basic-orders.md#why-nearby-investment-plans-diverge), including a partial import fallback. It accepts the first offer meeting the funding, quantity and timing tests. It never lowers the basket. The comparison uses the full simulated future and a finite set of offers. It cannot find a global minimum loan or respond to surprises without updated terms and a fresh replay.

If none passes, inspect `security.json` and the attempted offers. A run with missed basics, late bills or unrepaid bridges exits unsuccessfully even if it can write diagnostic accounts. Timing exposure alone remains visible as a warning. A physical or financial interruption can prevent a complete replay. To repeat a stress, save the named object from [the case file](data/iraq-security-cases.json) and pass it with `--terms`.

The annual file covers completed runs. The monthly extract covers 16 selected cases. Currency fields ending in `_m` use millions and `_bn` billions of model dollars. Domestic cash, credit and bill series use nominal equivalents at 1,300 IQD per dollar. Real production and household purchases use 2024 prices. Machine and care shares use delivered amounts. The [settlement rules](../national/SETTLEMENT.md) explain the conversion, priorities and limitations.
