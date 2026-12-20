# When can Iraqi production support more family income?

[National plan](../NATIONAL_RECORD.md#family-income-from-iraqi-production) · [Annual results](data/iraq-family-income.csv) · [Group statements](data/iraq-family-wallets.csv) · [Equipment by category](data/iraq-family-tooling.csv) · [Monthly settlement](../national/SETTLEMENT.md)

**Historical experiment.** This study's blanket restriction on additional orders ended when all back claims cleared in February 2044. The [current Rust planner](../planner/PROGRESS.md#additional-orders) tests demand from the first month and protects scarce supplies by product. The historical tables below preserve the original experiment.

## What the review found

The national model now connects domestic purchases, investment, exports, foreign loans, payroll, household accounts, public services and production. It can show why a change that raises GDP leaves a family worse off. Its clearest remaining weakness is evidence about the amount and kind of output that suppliers can actually deliver.

The competitive investment case pays for a fixed basket after services. The government can use public surpluses to retire money, but only the older Treasury payment case could pay overdue family claims. In the competitive case, the same **311 trillion IQD** of unmet claims remained through 2050, even as later purchases grew. The basket also stopped expanding when current needs were met. The new **Family income from additional Iraqi deliveries** case tests what happens when suppliers accept both kinds of orders. The historical Shared prosperity case and earlier comparisons remain available.

## What a family receives

![Current, missed and additional orders per four residents at opening retail prices](diagrams/iraq-family-income.svg)

The basic claim covers the modelled living basket after usable services, a choice allowance and eligible care costs. In this case a discount on a separately funded purchase cannot lower the no-earnings test. Employment, profits, savings withdrawals, old claims and discretionary orders are excluded from basic coverage.

- **2027–31.** Current credit falls short in all 60 months. In January 2027 the lower-income group receives about 40,763 IQD per person against 224,746 IQD due. The example cannot establish universal security during the build.
- **2032–42.** Current baskets clear each month. Older claims begin to settle in 2035, but 197.74 trillion IQD remains at the end of 2042. A later payment does not restore care or meals missed earlier.
- **2043–44.** At the end of 2043 the issuer still owes 27.41 trillion IQD. In February 2044 the last historical balance clears and the first extra orders settle. The credit is available to every resident, including children. A care claim stays with the care group.
- **2050.** Average monthly basic credit reaches 286,373 IQD per person and extra orders receive 1,320,771 IQD. Four times the combined average equals 6.43 million IQD, worth 4.95 million at opening prices. Actual costs vary by household size and care needs.

The issuer credits and pays the supplier in the same settlement. The amount is purchasing power for an accepted order. It cannot also be withdrawn, saved or exchanged for dollars. A family can retain its other wallet income. The national model approximates households with four weighted groups. It does not follow individual people as they move between groups.

## Why the first five years are different

The [category accounts](data/iraq-family-tooling.csv) show $217bn of basic purchases that cannot be delivered over 2027–31 at opening prices. Food at home accounts for **$56bn**, housing services and regular repairs for **$49bn**, and domestic transport and travel for **$22bn**. In 2028, only $18.33bn in eligible domestic output is available for $101.89bn of basic orders, even though all spare capacity is ready. By 2031 aggregate supply is sufficient, but some categories still fall short.

Would giving household orders first call on more resources during construction help? The model can defer a share of discretionary expansion until the first plant opens. It protects maintenance and launch contracts. Keeping the same 21% export offer, this changes how much can be delivered now and how quickly later capacity comes online.

| Share available to defer before opening | 2027 unpaid basic orders, tn IQD | Unpaid at end of 2031, tn IQD | Months with a basic shortfall through 2050 | Real purchases per person in 2050, USD |
| --- | ---: | ---: | ---: | ---: |
| 0% | 111.52 | 350.18 | 48 | 29,768 |
| 20% used in the comparison | 108.58 | 311.01 | 60 | 29,474 |
| 100% | 92.60 | 390.72 | 72 | 26,902 |

Deferring all eligible expansion improves the first year but increases unpaid claims by nearly 80 trillion IQD by 2031. Protecting all expansion reduces the number of months with a shortfall but increases the amount families miss. The immediate priority is to test earlier food, repair and transport capacity with specific suppliers, import needs and commissioning dates.

## How the issuer checks a second order

1. The [monthly engine](../national/iraq/life/settlement.py) processes normal wallet purchases, payroll, current public provision, essential imports, bridge debt, capital commitments and current basket deliveries. It processes the remaining funded orders for plant, domestic sourcing and public programmes before allocating residual output.
2. The [issuer](../national/iraq/life/issuance.py) subtracts current deliveries from each of ten local supply categories. It scales the remaining offers down if the staffed and maintained share of final idle plant is smaller. New sales cannot displace those commitments in the same month. An excess of clothing cannot fill a missing food order.
3. Old nominal claims request the current mix. Accepted deliveries release payments in order of age to the original group and kind of claim. No payment can exceed outstanding principal. No new voluntary orders clear while any current or previous basic claim remains unfilled.
4. For extra orders, the demand assumption uses last year's ordinary local purchases per person at opening prices, less the 2027 level, floored at zero. The positive difference divided by twelve sets the monthly order request per person at the model conversion of 1,300 IQD per dollar. The first two years have no growth observation. It excludes direct new issue, imports, exports and projected production. Lower or higher uptake changes the request. Households do not receive a credit for an unsold unit. A higher monthly retail quote reduces what the same request buys.
5. Firms receive the purchase and withhold sales tax. A supplier can return previously circulating IQD up to the smallest of its contracted share of extra receipts after tax, remaining producer cash flow after financing and commitments, and opening non-wallet issue after public retirement and payroll reuse. The selected contract uses the full eligible share. This never removes a household deposit. The ledger treats non-household balances as a pool. Actual eligibility would require evidence of each supplier's holdings and operating commitments.
6. Additional deliveries reduce idle plant, feed subsequent sales and payroll, and affect next month's retail price. Only independent foreign earnings, available foreign balances and recorded finance can settle FX invoices. The audit reconstructs the supply mix, current and overdue claims, household payments, retirement, transactions, GDP and FX balances.

In 2050 families request 1,085.20 trillion IQD in additional purchases. Suppliers fulfil 1,022.16 trillion. Including basic purchases, the issuer creates 1,243.79 trillion IQD and retires 1,185.96 trillion, including 357.26 trillion returned by participating suppliers. Outstanding issue rises from 474.86 to **532.70 trillion IQD**. The highest year-end balance was 1,601.69 trillion in 2042.

Without these additional supplier returns, the 2050 balance reaches **3,510.42 trillion IQD** with the same purchases. The retail index responds to utilisation and unmet funded orders. It finishes 28.7% above its opening level after falling 2.04% in 2050. The model cannot establish inflation risk if those holding the outstanding stock change how quickly they spend it.

## Choosing an investment programme

The [replay](../scripts/family_income.py) keeps the 20% allowance for named domestic tooling. It varies the export investment offer from 18% to 26% in half-point steps. Earlier commitments still apply. The selection maximises the sum of annual real household purchases per person, giving each year the same weight. For this comparison the 2050 result must preserve at least the competitive case's non-crude exports, retire the equipment loan, clear outstanding basic claims and close the modelled housing shortage. Eleven of seventeen offers pass. The 21% offer wins on the selected population path. The thresholds and demand response are explicit planning assumptions. Other priorities can select another path.

| 2050 comparison | Purchases per person, 2024 USD | Non-crude exports, $bn | GDP, $bn | Outstanding IQD, tn |
| --- | ---: | ---: | ---: | ---: |
| Competitive investment with 18% offer | 20,954 | 1,636 | 4,996 | 151 |
| Only the export offer changes to 21% | 21,337 | 1,752 | 5,190 | 92 |
| Family orders with the original 18% offer | 30,780 | 1,469 | 5,342 | 1,178 |
| Family orders at 21% without redirecting equipment | 28,651 | 1,670 | 5,470 | 516 |
| Family orders at 21% with redirected equipment | 29,474 | 1,657 | 5,500 | 533 |
| Only one fifth of private shifts from 2045 | 11,867 | 461 | 2,002 | 2,264 |

The 18% offer allows more purchases at home but misses the export target. So does 20.5%, with $1,632bn of non-crude exports against the $1,636bn target. At 21%, the equipment loan is repaid in 2040 and annual imports reach $1,207bn in 2050. Foreign balances never fall below $15.35bn on this path. The large long-run sales and FX assumptions require independent validation.

### Turning unfilled household orders into investment

At year end the issuer identifies the categories of extra orders that went unfilled in months when all basic claims were covered. Existing plant commitments, domestic supplier contracts and shortages in the basic basket take priority. The model directs remaining paid tooling towards those categories in proportion to their shortfalls, up to the cost of those shortfalls and available capacity. This changes the mix offered the following year. It adds no expenditure, plant or immediate entitlement.

During 2044–49 the [equipment register](data/iraq-family-tooling.csv) records **$474bn** redirected. The largest allocations are $163bn for culture, outings, sport and eating out, $71bn for personal care, childcare and household help, $64bn for other goods, finance and local services, and $58bn for appliances, furniture and home systems. No new equipment is assigned to optional requests in the final year.

At the same export offer, the shortfall on eligible extra orders in 2050 drops from $114.39bn to $37.43bn at opening prices, a **67% reduction**. Annual purchases rise by **$823 per person** while non-crude exports fall by $12.58bn. These are simulated reallocations across ten broad categories. Actual conversion costs, specialist labour and commissioning times would need evidence for each industry.

## Where the proposal is still weak

- **Short supply.** With only a quarter of spare capacity ready, unpaid claims still total 383.44 trillion IQD in 2050. With no ready supply, new issue is zero in every month. Tight capacity can make the basic promise impossible to deliver even when other goods are abundant.
- **Access and labour.** The main family run pays only 87.2% of the 2050 public service target. The reference still uses about 8.38 million paid full-time equivalents. Cutting available private shifts to one fifth in 2045 shows how much production remains exposed. A household coverage score cannot prove access to housing, health care, transport and education together.
- **Demand and prices.** Household uptake, repeat foreign orders, supplier repayments and savings behaviour are assumptions. Without extra savings withdrawals, real 2050 purchases fall to $25,545 per person and outstanding issue rises to 2,167 trillion IQD. The single retail index misses different pressures on rent, food and other items.
- **Next evidence.** Compare actual requested quantities, prices, Iraqi value added, input delivery times, water and power use, staff availability, cancellations, refunds and repeat orders across the same supply lines. Reconcile supplier and wallet balances separately before treating any proposed return as collectible.

## Repository and verification

The operational dashboard and the national experiment have separate data sources. The review found that the dashboard requested inflation from a table without that column, displayed the M2 level as growth and inferred GDP from active wallets. It now uses the latest annual indicators with separate dates, matches December levels a year apart and counts confirmed transaction arrays. Producer, certificate and individual producer queries now use the migrated columns. Missing registry employment is unknown. The live integration test runs against disposable PostgreSQL and Redis services in the prototype workflow.

Run these commands from the repository root.

```sh
python3 -B scripts/family_income.py --check
python3 -B national --jobs 4
python3 -B national --audit
(cd national && python3 -B -m unittest test_family_income test_settlement test_prosperity)
cargo test --locked --workspace
bash scripts/check_bindings.sh
```

The [annual file](data/iraq-family-income.csv) contains 32 paths for 2027–50. Money columns ending in `_tn` are trillions of nominal IQD. The dollar columns ending in `_bn` use billions at 2024 prices, except that producer cash records nominal balances at the fixed conversion. [Wallet statements](data/iraq-family-wallets.csv) use monthly IQD per resident in each group. The identity is opening balance plus other income plus issued IQD less all spending equals closing balance. Total issued IQD already includes the current guarantee, catch-up payments and additional purchases.

The tests check internally consistent hypothetical transactions. There is no connection between these family credits and a real account. The [evidence register](../STATUS.md) distinguishes model checks, prototypes, archived studies and device testing.
