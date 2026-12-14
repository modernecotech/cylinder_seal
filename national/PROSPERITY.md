# How does a productive investment reach residents?

[Run the comparison](README.md) · [Read the monthly accounts](SETTLEMENT.md) · [Trace an independent customer](VENTURES.md#can-the-next-product-keep-trading-on-its-own)

A household can spend more and still depend on wages. The comparison therefore asks two questions. What did households buy from all sources? How much of the cost of living could residents cover with usable services and the current unconditional credit alone?

## Three ways to share the same starting assets

The examples use falling births of 1% a year, 2050 flows in constant 2024 prices and 1,300 IQD per model dollar. Choose a row in the ownership table in `index.html` to change the calculation. Each run starts from the same opening balance sheet. Future investment, demand and receipts respond to the policy.

| 2050 outcome | Producer retention | Resident equity | Public lease |
| --- | ---: | ---: | ---: |
| Annual household purchases per resident | $3,347 | $3,552 | $3,347 |
| Annual export return to residents | $0 | $31.71bn | $0 |
| Annual export rent to Treasury | $0 | $0 | $30.94bn |
| Current credit paid per resident per month | 64,391 IQD | 48,248 IQD | 64,390 IQD |
| Average monthly need after services | 212,787 IQD | 212,591 IQD | 212,787 IQD |
| Share of total living costs covered by services and current credit | 37.24% | 30.44% | 37.24% |

Under equity the variable annual payment averages $492 per resident. The independence test excludes that payment. Under leasing, rent becomes general revenue when received. Surplus receipts can retire outstanding IQD after commitments. The illustrative order budget stays at 100,000 IQD in all three cases. **None delivers the promised standard of living.** In this simulation, households with equity purchase more in total. Their ordinary orders use more capacity, which leaves less output for the [unconditional credit](SETTLEMENT.md). Coverage measures cost. Individual access remains unknown.

In a detailed export, start with `trade.csv`. The [export pool](iraq/life/benefits.py) follows new catalogue capacity from commissioning. Each line reports original cost in service, common share, operating proceeds, payroll, maintenance and tax provisions. The provisions use 25% of positive net receipts for payroll, 5% of capital for upkeep and the scenario levy on positive proceeds after upkeep. These estimates allocate margin within the producer accounts. They create no additional cash expense.

Losses reduce the pool before distribution. The operator sets aside 40% of the common share of the lesser of positive monthly margin and free operating cash. Opening producer cash, advances, reserve draws and foreign reserves cannot fund that return. Follow `owner_due_m` into next month’s `common_dividend_m` or `lease_m` in `programme_monthly.csv`. Positive lines share the accrual in proportion to their margins. An unpaid December accrual carries forward. Programme assets retain their own accounting. The producer case also sets the programme ownership share to zero. These examples cover only a subset of Iraq’s wealth and assume the ownership contracts exist.

## What changes a family’s bill?

The [wallet calculation](iraq/life/households.py) preserves balances by household group. Savings can fund necessities. Ordinary orders precede additional issuer-backed purchases. After necessities and a 20,000 IQD choice allowance, groups offer 60% of new excess receipts for additional purchases. Experiences take 30% of delivered extras. The remaining 40% of excess receipts stays in savings, with 15% of that amount earmarked for enterprise. This earmark creates no new investment or separate account. A denied order leaves money in the wallet. The statements report unmet essentials separately.

The automation example assumes each dollar of installed equipment can process two conventional $1 food lots per year for ten years. Each delivered lot saves 16 cents in processing and losses, costs six extra cents in servicing and replacement, and passes 75% of the net saving to the buyer. Idle equipment earns nothing. In 2050 the equity case cuts food bills by $992m. The comparison without dedicated food equipment has $3,301 of annual purchases per resident. Funding limits, unused capital, other investment and later demand all change, so the full difference cannot be attributed to the discount alone.

## Stress tests to reproduce

From the repository root, run the [regression tests](test_prosperity.py) and the separate [point-of-sale tests](../crates/cs-pos/src/payment.rs).

```sh
(cd national && python3 -B -m unittest test_prosperity)
cargo test --locked -p cs-pos --lib
```

- **Care payments.** In the Treasury comparison with `monthly_iqd` at zero and `supplement_iqd` at 100,000, inspect `programme_claims.csv` by original month, kind and group. The sum of each group’s `care_catchup_iqd` times its population reconciles to Treasury payments after unit conversion. All repayments go to the care group. The earlier diagnostic inferred arrears from combined support and subtracted back wages. Wages now appear in earnings, so use the explicit catch-up fields.
- **Oil stop.** Ending crude exports after 2026 leaves zero Treasury oil receipts. In 2050, about 14,607 paid job equivalents remain out of 12.65 million offers. The model divides payroll by an assumed wage and caps paid equivalents at accepted posts. The annual figure averages those months. Setting `take_up` to zero removes private participation without changing entitlement. Public posts are modelled separately. These counts cannot identify individual workers. The low-payroll case still assumes that half of idle capacity can deliver local orders. It needs sector-specific staffing and input evidence.
- **Strict imports.** In the test, the limestone trial from [the example](iraq/life/example.json) has only a household offer of 1,300, no imported cost and no foreign share. Both policies commission the plant in 2029 and allow production from 2031. Under strict imports it fills about $749m of previously blocked orders over the run. It saves zero foreign currency because the blocked imports would never have been paid. Under transition it replaces about $1.50bn of actual spending. The original review diagnostic still flags that difference. To verify delivery, reconcile requested, imported, delivered and unmet amounts in `programme_input_orders.csv` with `local_order_m`. The screen assigns 1% of a relevant household category to trials and allocates orders across 18 areas by population. These are assumptions about demand, geography and inputs.
- **Expansion.** In the 65% export allocation case, non-crude exports reach $438bn and the housing shortfall is 3.98 million in 2050. Doubling the potential buyers under that allocation yields $292bn and 7.10 million missing homes. Moving to 75% with the larger pool yields $242bn and 8.20 million missing homes. Check investment, domestic capacity and funding together before attributing a result to buyer demand.
- **Synthetic purchase.** This uses a Treasury credit. Production-linked IQD already pays the supplier on delivery. The [test receipt](iraq/life/data/receipt.json) rounds the March 2027 care group’s mean paid credit to millionths of an IQD. The simulated central issuer credits 5,573.174975 IQD. A purchase of three units at 1,500 IQD is submitted twice and queued once. Returning one unit leaves eight in stock, 3,000 IQD for the merchant and 2,573.174975 IQD in the wallet. The prototype checks signed messages and duplicate handling. The test calculates inventory and settlement locally. It provides no evidence of actual issuance, mobile delivery or bank settlement.
