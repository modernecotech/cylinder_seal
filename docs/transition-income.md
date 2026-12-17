# Can the Iraqi household basket come first?

**The order of payment changes who can afford to live without a job.** In Plan 054 households use wages, transfers and savings to order necessities. The issuer then tries to cover a whole basket again from residual output. In the new comparison, a household can reserve its basic order against local supply and use its wallet for the uncovered part and other purchases. The same basket is available to a resident who declines every paid shift.

In this model both plans already deliver necessities when all household income is counted. The difference is the ability to rely on the public provision alone. The new rule clears the basic entitlement from January 2027 across all ten population paths. In the central population case, families buy more in 2027 and 2028, then less in 2029 and 2030 as factory construction absorbs capacity.

![Coverage without wages and real household purchases during the first four years](diagrams/transition-income.svg)

[Explore household choices offline](iraq-scenarios.html) · [All plans and shocks](data/transition-income.csv) · [Annual accounts](data/transition-income-years.csv) · [Unfunded inputs](data/transition-income-infeasible.csv) · [96 tests of private hours](data/transition-hours.csv) · [Selected assumptions](data/transition-terms.json)

This study tests the **Basket first** reference. For a separate national calculation of displacement, employer insurance, funded care and personal FX, see the [managed handover](../national/HANDOVER.md).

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
3. **Settle oil receipts on collection.** Treasury receives its share of that month's collected oil proceeds without the previous month's delay. This removes the opening public payroll shortfall. It changes cash timing and the closing oil payable. It adds no exports. Actual remittance arrangements would have to support this timing. The table isolates the original comparison without the [new one-month receivable advance](iraq-sustainability.md).
4. **Keep the remaining orders visible.** The [wallet](../national/iraq/life/households.py) can spend 60% of new surplus income under the existing assumptions. The [settlement](../national/iraq/life/settlement.py) protects domestic installation and investment bids during the build. Unfilled wallet orders enter price pressure. Old arrears are served before optional family orders. The optional demand proxy uses growth in ordinary and basic local volume per person since 2027, excluding catch-up and optional purchases.

## How much can households count on?

The national command and both readers start on [Basket first](data/transition-terms.json). In 2050 a resident receives **$1,970 in basic orders** on average, alongside public services. Optional purchases funded at delivery account for **$29,112** and spending from ordinary income and savings for **$49,052**. These components round independently. Only the basic entitlement is guaranteed under the rules. [Annual household and producer accounts](data/iraq-household-sources.csv) separate these flows from deposits and outstanding IQD.

The [review experiments](data/iraq-review-stresses.csv) vary optional orders as a share of the assumed growth in local demand. The columns vary the additional share of savings that households can spend each month from 2034. Each cell shows total annual purchases per resident in 2050 at 2024 prices. All twelve combinations cover the basic entitlement for 288 months. Removing both mechanisms cuts purchases to $41,592 per person, about 48% below the central run.

<!-- begin demand-stress -->

| Optional demand | 0% draw | 1% draw | 2% draw |
| --- | ---: | ---: | ---: |
| 0% | $41,592 | $68,449 | $72,779 |
| 25% | $58,411 | $71,376 | $73,743 |
| 50% | $61,717 | $70,312 | $76,479 |
| 100% | $61,579 | $74,056 | $80,135 |

<!-- end demand-stress -->

### What if producers distribute more retained cash?

Basket First looks at what is ready to deliver after actual sales and unfilled wallet orders. Overdue basic claims take priority. Producers set aside payroll and working loans and check whether foreign currency covers the expected imported share after other commitments. They distribute existing cash the following month. This payment cannot authorise a second issue against a delivery. The [monthly accounts](data/iraq-feedback-monthly.csv) record what determined the amount. The five fixed percentages below replace the output test for comparison.

<!-- begin release-stress -->

| Monthly release | 2050 purchases per person | Paid h per adult | Final retail index | Producer cash $bn | Outstanding IQD tn |
| --- | ---: | ---: | ---: | ---: | ---: |
| Feedback | $80,135 | 134.7 | 119.3 | 3,485 | 1,298 |
| 0.0% | $69,021 | 123.7 | 103.6 | 4,748 | 1,096 |
| 0.5% | $74,200 | 128.9 | 108.6 | 4,416 | 1,188 |
| 1.0% | $78,317 | 133.0 | 112.1 | 4,123 | 1,258 |
| 2.0% | $84,254 | 138.8 | 116.8 | 3,616 | 1,358 |
| 4.0% | $90,996 | 144.6 | 122.2 | 2,866 | 1,468 |

<!-- end release-stress -->

The retail index starts at 100, peaks at 139.9 and ends at 119.3 in the central case. Switching off redemption on additional family sales raises outstanding IQD from **1,298 trillion to 9,636 trillion**. Producers retain the difference. Prices, purchases and investment stay unchanged because producer cash already covers the permitted distributions.

With the optional order multiplier at 10%, producers sometimes lack the cash for the full distribution. Removing redemption changes purchases per resident from $73,547 to $71,449 and the final price index from 94.5 to 96.9. [Compare the two low optional demand runs](iraq-scenarios.html). More retained cash does not guarantee more real consumption. Producer accounts remain pooled and the simulation does not establish the solvency of individual firms or long-term price stability.

### Why expand one industry before another?

The [yearly decisions](data/iraq-feedback.csv) show the measured need, funds left after commitments, blocked orders and cost of correcting the tightest constraint. In 2032 extra lab hours would help. By 2039 operating capacity and current demand justify no extra college bid. In 2047 a large freight proposal qualifies but renewal work takes priority and the programme delivers none of the proposed addition. The [programme records](data/iraq-programme-decisions.csv) distinguish requests, available funding, renewals and actual delivery. Use the year slider in the offline reader to follow the same calculation through each scenario that uses feedback.

### Does what people buy change production?

- **Clothing.** Moving its share of the final order mix from 5% to 15% raises 2050 clothing purchases from $213.59bn to $605.87bn. Cumulative targeted tooling rises from $22.80bn to $202.38bn. Comparing the same supplier and year, the largest change in annual supplier capital is $14.20bn. The largest change in sales for one export line in one year is $3.80bn. Those are maximum differences across records. They cannot be added to GDP.
- **Suppliers.** The [input weights](../national/iraq/life/data/competition.json) route qualifying household and equipment orders to local bids. Capital, domestic deliveries and learning affect the [next export comparison](../national/iraq/life/trade.py). The ten categories still aggregate many products. Qualification requires evidence about local yields, costs and materials.
- **Publishing.** At the assumed $100 price, $153.20bn of 2050 sales imply 1.53 billion paid subscription equivalents. Halving the assumed market reduces those sales to $76.56bn. Doubling the price to $200 loses the market under the assumed competitive response. The [export accounts](data/iraq-sector-exports.csv) report new and repeat unit equivalents for priced lines. The model needs evidence of actual buyers, renewal rates and prices by destination.

## How much construction and foreign credit?

All 48 [budgets](data/transition-income.csv) cover the basket on the central population path. They use the new supplier, utility and producer payout rules. The settlement-only comparisons above hold those changes back to isolate the payment sequence.

| Investment offer | Equipment line | Importable share | 2027–30 unfilled ordinary orders | Minimum FX | 2050 GDP | 2050 purchases per person |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 48% | $200bn | 100% | $0.00bn | $26.81bn | $9.93tn | $62,731 |
| 50% | $150bn | 85% | $15.68bn | $26.34bn | $11.53tn | $70,853 |
| 52% | $100bn | 85% | $15.80bn | $0.93bn | $13.12tn | $78,284 |
| 52% | $150bn | 85% | $15.95bn | $18.78bn | $13.34tn | $80,135 |
| 52% | $150bn | 100% | $0.00bn | $1.09bn | $12.85tn | $76,261 |
| 55% | $100bn | 60% | $36.76bn | $25.05bn | $16.05tn | $97,725 |
| 55% | $150bn | 85% | $16.34bn | $4.61bn | $15.80tn | $95,582 |

The selected 52% offer with a $150bn line and 85% import eligibility keeps early purchases within 1% of Plan 054 and retains more minimum FX. The model orders $570.38bn of investment in 2027–30 versus $513.08bn under Plan 054. Of $261.56bn in ordinary wallet orders, $15.95bn remain unfilled. The $90.40bn in additional import requests increase actual consumer imports by $38.06bn compared with Plan 054. The 85% assumption requires evidence of suitable foreign substitutes, particularly for services.

The equipment line finances machinery at 4% a year with eight-year principal schedules and two years for commissioning. The model draws and repays $150bn and pays $32.81bn of interest. The last principal payment is in 2040. Basic credit uses opening retail prices. Investment and purchases use constant 2024 prices. All debt and foreign cash columns are US$bn. The lowest FX is the minimum monthly closing balance in that year.

| Year | Basic IQD per month | Purchases $ per person | Investment $bn | Draws | Principal | Interest | Debt at year end | Lowest FX |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 208,891 | 3,225 | 103.34 | 52.70 | 0.00 | 0.97 | 52.70 | 41.12 |
| 2028 | 206,386 | 3,035 | 119.61 | 46.65 | 0.00 | 3.05 | 99.35 | 54.66 |
| 2029 | 205,102 | 3,075 | 162.54 | 28.38 | 6.59 | 4.13 | 121.14 | 37.73 |
| 2030 | 204,817 | 3,193 | 184.89 | 14.08 | 12.42 | 4.74 | 122.80 | 25.55 |
| 2031 | 204,866 | 3,336 | 229.67 | 8.19 | 15.97 | 4.88 | 115.03 | 22.09 |
| 2032 | 204,778 | 3,704 | 254.01 | 0.00 | 17.73 | 4.28 | 97.30 | 23.97 |
| 2033 | 204,629 | 3,688 | 315.35 | 0.00 | 18.75 | 3.55 | 78.55 | 35.51 |
| 2034 | 204,502 | 5,240 | 364.71 | 0.00 | 18.75 | 2.80 | 59.80 | 18.78 |
| 2035 | 204,580 | 5,449 | 418.87 | 0.00 | 18.75 | 2.05 | 41.05 | 21.08 |
| 2036 | 204,631 | 5,835 | 495.17 | 0.00 | 18.75 | 1.30 | 22.30 | 34.16 |
| 2037 | 204,710 | 7,429 | 580.06 | 0.00 | 12.16 | 0.67 | 10.14 | 96.30 |
| 2038 | 204,915 | 9,438 | 684.80 | 0.00 | 6.33 | 0.29 | 3.81 | 202.39 |
| 2039 | 205,242 | 11,378 | 812.70 | 0.00 | 2.78 | 0.10 | 1.02 | 352.18 |
| 2040 | 205,648 | 13,561 | 966.10 | 0.00 | 1.02 | 0.02 | 0.00 | 544.96 |
| 2041 | 206,098 | 16,095 | 1,147.76 | 0.00 | 0.00 | 0.00 | 0.00 | 784.23 |
| 2042 | 206,589 | 19,046 | 1,361.01 | 0.00 | 0.00 | 0.00 | 0.00 | 1,074.59 |
| 2043 | 207,118 | 22,559 | 1,611.91 | 0.00 | 0.00 | 0.00 | 0.00 | 1,420.01 |
| 2044 | 207,740 | 27,030 | 1,918.81 | 0.00 | 0.00 | 0.00 | 0.00 | 1,830.11 |
| 2045 | 208,491 | 32,421 | 2,282.21 | 0.00 | 0.00 | 0.00 | 0.00 | 2,323.63 |
| 2046 | 209,211 | 38,865 | 2,711.48 | 0.00 | 0.00 | 0.00 | 0.00 | 2,914.68 |
| 2047 | 209,951 | 46,502 | 3,216.94 | 0.00 | 0.00 | 0.00 | 0.00 | 3,615.79 |
| 2048 | 210,833 | 55,769 | 3,826.95 | 0.00 | 0.00 | 0.00 | 0.00 | 4,443.78 |
| 2049 | 212,011 | 66,806 | 4,544.47 | 0.00 | 0.00 | 0.00 | 0.00 | 5,417.52 |
| 2050 | 213,421 | 80,135 | 5,368.31 | 0.00 | 0.00 | 0.00 | 0.00 | 6,555.24 |

## When can private hours fall?

The [96 timing tests](data/transition-hours.csv) reduce available conventional private hours before automation, with each possible start date from 2027 through 2050. The [task model](../national/iraq/life/productivity.py) subtracts work saved by equipment and adds support work. Availability can fall without changing production if enough hours remain. Public work and volunteering are separate. The [paired transition study](iraq-basic-orders.md#why-nearby-investment-plans-diverge) adds service equipment and tests how a large grid replacement affects other construction. Its staffing and care assumptions differ from this table.

| Technology | Private hours available | Start year | Minimum FX | 2050 purchases per person | 2050 paid hours per adult |
| --- | ---: | ---: | ---: | ---: | ---: |
| Faster | 80% | 2029 | $18.78bn | $80,135 | 134.7 |
| Faster | 50% | 2029 | $9.19bn | $78,230 | 133.0 |
| Faster | 20% | 2030 | $8.15bn | $53,900 | 92.9 |
| Faster | 20% | 2034 | $18.78bn | $55,119 | 92.8 |
| Slower | 20% | 2038 | $21.88bn | $8,892 | 120.6 |

With faster automation the first tested start date that covers all months using 20% of the conventional private hours is 2030. Foreign cash falls to $8.15bn. Waiting until [2034](data/transition-hours-2034.json) raises that minimum to $18.78bn. Starting in 2027 leaves 288 short months. Six of the 96 timing trials cannot finance protected imports. These trials test aggregate labour availability. They cannot determine whether a specific person can freely decline work.

## What remains uncertain?

- **Access.** The housing deficit peaks at 3.37 million homes in 2031. Public care delivers 17.2% of estimated need in 2050. The HDI proxy is 0.8579 against a care target of 18% of estimated need. Actual access needs local records of appointments, travel, attendance, housing conditions and time use.
- **Trade.** A slower automation path reduces annual purchases to $27,379 per person. The combined trade shock leaves less than $1m of foreign reserves in 48 months even though the basket clears. A balanced annual account can hide these shortages.
- **Timing and finance.** Removing equipment credit causes six short months. Without the [receivable advance](iraq-sustainability.md), a one-month oil delay causes one short month. Removing invoice payroll also costs one. A four-year build leaves only $1.26bn at the lowest point.
- **Missing outcomes.** The financing and settlement comparison completes 69 of 71 runs. When only a quarter of spare output is ready, firms need $229m equivalent in domestic cash in May 2027. With four fifths of private shifts available from 2027, protected imports lack $332m of FX in January 2050. The [shortfalls](data/transition-income-infeasible.csv) use separate accounts. The [38 review scenarios](data/iraq-review-stresses.csv) include the original 31 experiments, five fixed payout rates and two additional tests of redemption at low demand.

## Reproduce the results

Run these commands from the repository root.

```sh
python3 -B national --economy --terms docs/data/transition-terms.json --out /tmp/iraq-basket
python3 -B national --economy --terms docs/data/transition-hours-2034.json --out /tmp/iraq-hours
python3 -B scripts/transition_income.py --check --jobs 4
python3 -B scripts/review_stresses.py --check --jobs 4
python3 -B scripts/sector_guide.py --check
(cd national && python3 -B -m unittest test_transition_income)
python3 -B national --jobs 4
python3 -B national --audit
```

Open `national/output/iraq/index.html` with the adjacent `parts/` directory. Select Plan 054 or Shared prosperity for an earlier comparison. The [monthly accounts](../national/SETTLEMENT.md) describe the allocation sequence. Check `settlements.csv` for the reserved and delivered amounts, `household_orders.csv` for the ten categories and `domestic.csv` for annual stocks and flows.
