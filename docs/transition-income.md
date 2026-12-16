# Can the Iraqi household basket come first?

**The order of payment changes who can afford to live without a job.** In Plan 054 households use wages, transfers and savings to order necessities. The issuer then tries to cover a whole basket again from residual output. In the new comparison, a household can reserve its basic order against local supply and use its wallet for the uncovered part and other purchases. The same basket is available to a resident who declines every paid shift.

In this model both plans already deliver necessities when all household income is counted. The difference is the ability to rely on the public provision alone. The new rule clears the basic entitlement from January 2027 across all ten population paths. In the central population case, families buy more in 2027 and 2028, then less in 2029 and 2030 as factory construction absorbs capacity.

![Coverage without wages and real household purchases during the first four years](diagrams/transition-income.svg)

[All plans and shocks](data/transition-income.csv) · [Annual accounts](data/transition-income-years.csv) · [Unfunded inputs](data/transition-income-infeasible.csv) · [96 tests of private hours](data/transition-hours.csv) · [Selected assumptions](data/transition-terms.json)

## Which change closes the gap?

These five runs share the original 48% investment offer, $100bn equipment line and no extra import requests for displaced wallet purchases. A month fails if any current basic claim remains unfilled. Later payments cannot repair a missed month.

| Settlement sequence | Short months out of 288 | Peak unpaid basic claims, trillion IQD | Mean annual purchases per person, 2027–30 |
| --- | ---: | ---: | ---: |
| Plan 054 | 48 | 251.44 | $3,154 |
| Basket first | 2 | 4.15 | $2,512 |
| Add invoice payroll only | 1 | 1.95 | $2,537 |
| Add same-month oil settlement only | 1 | 0.10 | $2,543 |
| Add both | 0 | 0 | $2,545 |

1. **Reserve the household order.** After public commitments, unavailable shifts and a provision for renewal, the [issuer](../national/iraq/life/issuance.py) matches each of ten categories against staffed, maintained local capacity. A shortage in one line cannot be covered by an unrelated surplus. Only the plant needed for matched quantities is withheld. Actual deliveries trigger simultaneous issue and purchase. Unmatched claims stay with the original household group.
2. **Settle private payroll.** The first calculation uses staff already funded and assumes no prospective complementary imports. Its after-tax receipts can support accepted work in the same monthly settlement. In January 2027 the selected plan uses $1.263bn equivalent of domestic receipts this way. It records one sale, one wage payment and one withholding. If no supply qualifies, the invoice funds nothing.
3. **Settle oil receipts on collection.** Treasury receives its share of that month's collected oil proceeds without the previous month's delay. This removes the opening public payroll shortfall. It changes cash timing and the closing oil payable. It adds no exports. Actual remittance arrangements would have to support this timing.
4. **Keep the remaining orders visible.** The [wallet](../national/iraq/life/households.py) can spend 60% of new surplus income under the existing assumptions. The [settlement](../national/iraq/life/settlement.py) protects domestic installation and investment bids during the build. Unfilled wallet orders enter price pressure. Old arrears are served before optional family orders. The optional demand proxy uses growth in ordinary and basic local volume per person since 2027, excluding catch-up and optional purchases.

## How much construction and foreign credit?

The [comparison](../scripts/transition_income.py) varies the investment offer across 48%, 50%, 52% and 55%, the equipment credit facility across $100bn, $150bn and $200bn, and the importable share of displaced ordinary orders across 0%, 60%, 85% and 100%. All 48 budgets cover the basket under the central assumptions. Choices about construction, borrowing and the feasibility of imported substitutes still matter.

| Investment offer | Equipment line | Importable share | 2027–30 unfilled wallet orders | Minimum FX | 2050 GDP | 2050 purchases per person |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 48% | $200bn | 100% | $0 | $25.38bn | $8.74tn | $54,686 |
| 50% | $150bn | 85% | $15.87bn | $25.60bn | $10.04tn | $61,005 |
| 52% | $100bn | 85% | $15.98bn | $0.74bn | $11.36tn | $66,713 |
| **52%** | **$150bn** | **85%** | **$16.14bn** | **$15.82bn** | **$11.52tn** | **$67,939** |
| 52% | $150bn | 100% | $0 | $1.53bn | $11.16tn | $65,283 |
| 55% | $100bn | 60% | $37.22bn | $24.33bn | $13.42tn | $78,434 |
| 55% | $150bn | 85% | $16.52bn | $4.56bn | $13.28tn | $77,236 |

The highlighted case keeps average early household purchases within 1% of Plan 054 and retains at least its minimum month-end FX of $14.67bn on the central population path. The 55% offer with a 60% importable share buys more in 2050 but cuts early purchases to $2,864 a person and takes 128 paid hours per adult in 2050. These comparisons impose no operating floor. The 50% case retains considerably more foreign cash. The 48% case with complete import substitution for displaced purchases assumes even local services can find foreign alternatives, an optimistic upper bound. No shares here come from measured import eligibility.

In the highlighted case, the country orders $567.75bn of investment in 2027–30 against $513.08bn in Plan 054. Ordinary household orders total $260.88bn after removing the matched basket. About $16.14bn, or 6.2%, remain unfilled. The $91.45bn in extra import requests are bids. Actual consumer imports increase by $39.83bn from Plan 054. Domestic production, actual orders and available foreign currency all affect the difference.

The industrial line finances imported machinery only. It costs 4% a year with eight-year principal schedules and two years for commissioning. The comparison draws and repays $150bn, with $32.82bn of interest. The last principal payment falls in 2040. All household purchases and investment amounts below use constant 2024 dollars. Loan and reserve amounts are in billions of US dollars.

| Year | Basic IQD per person per month at opening prices | Purchases per person | Investment, $bn | Loan draws | Principal | Interest | Closing debt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 208,891 | $3,225 | 103.34 | 52.70 | 0.00 | 0.97 | 52.70 |
| 2028 | 206,392 | $3,034 | 117.87 | 45.10 | 0.00 | 3.02 | 97.80 |
| 2029 | 205,094 | $3,066 | 162.67 | 29.76 | 6.59 | 4.09 | 120.97 |
| 2030 | 204,801 | $3,185 | 183.87 | 13.83 | 12.22 | 4.73 | 122.58 |
| 2031 | 204,790 | $3,331 | 229.10 | 8.61 | 15.94 | 4.88 | 115.24 |
| 2032 | 204,843 | $3,715 | 253.51 | 0.00 | 17.67 | 4.29 | 97.57 |
| 2033 | 204,893 | $3,720 | 314.43 | 0.00 | 18.75 | 3.56 | 78.82 |
| 2034 | 204,930 | $5,244 | 364.33 | 0.00 | 18.75 | 2.81 | 60.07 |
| 2035 | 204,996 | $5,452 | 418.26 | 0.00 | 18.75 | 2.06 | 41.32 |
| 2036 | 205,034 | $5,876 | 492.99 | 0.00 | 18.75 | 1.31 | 22.57 |
| 2037 | 205,086 | $7,498 | 577.06 | 0.00 | 12.16 | 0.68 | 10.41 |
| 2038 | 205,227 | $9,502 | 678.09 | 0.00 | 6.53 | 0.30 | 3.88 |
| 2039 | 205,517 | $11,271 | 796.11 | 0.00 | 2.81 | 0.10 | 1.08 |
| 2040 | 205,934 | $13,190 | 936.10 | 0.00 | 1.08 | 0.02 | 0.00 |

## When can private hours fall?

The [timing tests](data/transition-hours.csv) try each start year from 2027 through 2050. The percentage applies to available conventional private hours before automation. It does not prescribe how many people work. The [task model](../national/iraq/life/productivity.py) still subtracts work saved by installed equipment and adds support work. Lower availability can have no effect when machines have already reduced the required hours below that level. Public work and volunteering are separate.

| Technology path | Available private hours | First start year with all baskets covered | Lowest FX in that run | Purchases per person in 2050 | Paid hours per adult in 2050 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Faster | 80% | 2029 | $15.82bn | $67,939 | 113.7 |
| Faster | 50% | 2030 | $15.82bn | $67,939 | 113.7 |
| Faster | 20% | 2031 | $1.45bn | $51,954 | 91.9 |
| Faster, also retaining Plan 054’s minimum FX | 20% | 2034 | $15.82bn | $54,511 | 91.9 |
| Slower | 20% | 2039 | $18.66bn | $8,780 | 125.5 |

These are conditional results. With 20% of private hours available from the start, even the faster path misses 287 months. The slower path clears every month with a 2039 change but misses seven months with a 2048 change. Four of the 96 timing tests run out of FX for protected inputs. The simulation records these as failed runs and leaves their final outcomes blank.

A practical decision would require observed equipment uptime, trained support staff, paid import bills and deliveries by category. A calendar year alone cannot establish that a reduction in hours is safe. The more informative comparison for a society seeking less paid work is the [2034 trial](data/transition-hours-2034.json). It delivers more purchases in 2050 than Plan 054, at $54,511 versus $53,234, while paid hours per adult fall from 97.6 to 91.9. The selected construction case without the reduction instead needs 113.7 paid hours.

The independent replay of the 2034 trial gives $9.09tn of real GDP, a conditional HDI of 0.8566 and 39.9 hours of voluntary public work per adult in 2050. The guaranteed basket clears in all 1,152 group-month statements. Outstanding new currency reaches 848 trillion IQD. The FX loan schedule is unchanged. These outcomes depend on the technology path. The timing tests vary private hours available to the system. They cannot predict individual preferences or indicate how work is shared among adults.

## What remains uncertain?

- **Foreign currency.** The $15.82bn minimum varies from $8.21bn to $25.80bn across the ten population paths. Removing the loan line leaves nine short months. A four-year build leaves only $0.47bn at the low point. A one-year build raises early purchases to $3,216 per resident, conditional on faster commissioning.
- **Distribution and access.** In 2050 the selected case delivers about 210,704 IQD per person per month in basic credit and 2,992,744 IQD in optional orders at opening prices. Removing optional orders leaves the whole basket covered and cuts total annual purchases to $25,990 per person. Ten broad categories and weighted household groups cannot establish access to every local clinic, home or product.
- **Money and prices.** Outstanding newly issued IQD rises from 779 trillion in Plan 054 to 1,073 trillion in the selected case by 2050. The retail index peaks at 140.2 against 136.4 with an opening value of 100. The model still uses an illustrative price response and a fixed accounting conversion. Neither the currency stock nor a balanced ledger proves price stability. Eliminating the assumed extra withdrawals from savings lowers 2050 purchases to $30,770.
- **Social outcomes.** The full-care-target HDI proxy moves from 0.8553 to 0.8566. Public care supplies about 16.9% of estimated need in each run. The index cannot measure happiness. The high output figures rely on rapid automation and continued sales. Slower automation alone reduces 2050 purchases to $22,776.
- **Feasibility.** The main comparison includes 48 budgets, Plan 054, four changes to settlement and 18 stress cases. Two of these 71 runs stop in January 2050 for lack of protected inputs. Their [funding gaps](data/transition-income-infeasible.csv) remain visible alongside the 69 complete records. The timing comparison repeats some scenarios to make each series complete.

## Reproduce the results

Run these commands from the repository root.

```sh
python3 -B national --economy --terms docs/data/transition-terms.json --out /tmp/iraq-basket
python3 -B national --economy --terms docs/data/transition-hours-2034.json --out /tmp/iraq-hours
python3 -B scripts/transition_income.py --check --jobs 4
(cd national && python3 -B -m unittest test_transition_income)
python3 -B national --jobs 4
python3 -B national --audit
```

Open `national/output/iraq/index.html` and select **Basket first**. Both readers retain Plan 054 as the opening comparison and the national command retains Shared prosperity as the reference. The [monthly accounts](../national/SETTLEMENT.md) describe the allocation sequence. Check `settlements.csv` for the reserved and delivered amounts, `household_orders.csv` for the ten categories and `domestic.csv` for annual stocks and flows.
