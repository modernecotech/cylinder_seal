# How does a productive investment reach residents?

[Run the comparison](README.md) · [Read the monthly accounts](SETTLEMENT.md) · [Trace an independent customer](VENTURES.md#can-the-next-product-keep-trading-on-its-own)

A household can spend more and still depend on wages. The comparison therefore asks two questions. What did households buy from all sources? How much of the cost of living could residents cover with usable services and the current unconditional credit alone?

## How the staged case works

The [national comparison](../NATIONAL_RECORD.md#how-higher-payments-reach-iraqi-businesses) keeps [Shared prosperity](iraq/life/prosperity.json) as the 14% reference. The [staged case](iraq/life/resident_demand.json) changes how firms share surplus, how residents use part of their leisure budget and when firms can buy stakes abroad. The percentages, timing and markets are assumptions for testing. The model has no estimate of an optimal payment rate or measured household response to a change in income.

Run from the repository root. The first command needs a new output directory. The second checks the [annual data](../docs/data/iraq-resident-demand.csv) and three national record tables against nine fresh settlements.

```sh
python3 -B national --economy --terms national/iraq/life/resident_demand.json --out national/output/resident-demand
python3 -B scripts/resident_demand.py --check
```

### From operating cash to a repeat customer

1. Each January [the payment rule](iraq/life/prosperity.py) uses the previous calendar year’s ordinary machinery orders. If orders were positive, at least half their value was supplied in Iraq, no new industrial loan was drawn and essential import demand was met, the rate is 35%. Otherwise it is 14%. Existing equipment debt can still be in repayment.
2. Each month the firm reserves that share of positive operating cash left after the owner’s accrual. The next month every resident receives the same amount per person. January payments therefore use December’s accrual. In `programme_monthly.csv` follow `free_operating_m`, `owner_due_m`, `resident_due_m` and the following month’s `resident_distribution_m`. The common export dividend is a separate claim.
3. [Household orders](iraq/life/households.py) use 60% of new receipts above essentials and the choice allowance, plus eligible withdrawals of up to 2% of earlier savings each month from 2034. Only filled purchases enter real consumption. The model sets aside 30% of discretionary deliveries for experiences. Compare the last two rows of the table in the national record to see the effect of withdrawals with all three changes active.
4. [Local activities](iraq/life/domestic.py) can receive repeat orders worth up to 1% of the experience budget. Household payments across the 14 activities stay within 30% of the broader leisure category. The repeat budget is apportioned by each eligible activity’s participation weight times its full ticket price. One funded first use can support at most one additional visit. Account subscriptions and game purchases are excluded. First visits and reserved visitor slots have priority. Only the first resident use receives 25% public support.
5. In `activities.csv`, `repeat_requests_bn` less `repeat_bookings_bn` is the value of repeat orders that lack space. Unfilled requests create no receipt. A fulfilled repeat replaces another use of the same budget and contributes to subsequent audience and licence demand. No ticket sale adds a second copy of consumption. Aggregate domestic purchases equal real household purchases less consumer imports. The model cannot identify the domestic content of every individual service.

### From repeat exports to foreign holdings

[Overseas investment](iraq/life/outward.py) uses cash at December close. In `national.csv`, `outward_ready` indicates that domestic operating conditions permit considering a purchase. The following cash tests can still reduce the purchase to zero.

* At least one industrial construction cohort must have opened in an earlier year, with no unfinished launch orders left. Current maintenance must be paid and Iraq must supply at least half of positive ordinary machinery orders.
* All twelve months must be clear of opening equipment debt, fresh draws, interest or principal arrears, essential import gaps, unfilled real production orders and gaps in the living-cost test.
* The annual purchase ceiling is 1% of the smaller of commissioned export capital and repeat export sales. Deduct one year of current upkeep from the smaller of last December’s producer cash and this December’s cash before new earnings from abroad. Also retain the larger of six months of this year’s gross imports and the December foreign cash reserve required for public programmes. Exclude new overseas income from both cash tests. The purchase is the smallest of the ceiling, available producer cash and available foreign cash, with a minimum of zero.
* Each acquisition moves cash from firms to overseas sellers and reduces foreign reserves once. Record a financial asset at cost. Each December, a stake at least two years old pays a hypothetical 6% of cost after local expenses and taxes. Remittances enter producer cash and the foreign account as income. The zero-return case applies the same rules with no receipts. Both cases exclude sales of holdings, valuation changes, defaults and borrowing for acquisitions.

Use `programme_foreign_account.csv` to follow `outward_purchase_m` and `outward_income_m`. Net financing already deducts purchases. Closing foreign cash equals opening cash plus the trade balance and net financing, plus investment income received, less returns sent to foreign owners. Use `outward_stock_bn` for cumulative acquisition cost. The [independent checks](iraq/audit.py) rebuild the timing, cash ceilings and mature investment base. Dollar flow columns ending in `_m` and `_bn` use millions and billions respectively. Physical visits ending in `_m` count millions of visits.

## Three ways to share the same starting assets

The examples use falling births of 1% a year, 2050 purchases at 2024 prices, current IQD amounts and 1,300 IQD per model dollar. Choose a row in the ownership table in `index.html` to change the calculation. Each run starts from the same opening balance sheet. Future investment, demand and receipts respond to the policy.

| 2050 outcome | Producer retention | Resident equity | Public lease |
| --- | ---: | ---: | ---: |
| Annual household purchases per resident | $3,214 | $3,339 | $3,214 |
| Annual export return to residents | $0 | $31.23bn | $0 |
| Annual export rent to Treasury | $0 | $0 | $31.50bn |
| Current credit paid per resident per month | 100,000 IQD | 100,000 IQD | 100,000 IQD |
| Average monthly need after services | 255,742 IQD | 273,135 IQD | 255,742 IQD |
| Share of total living costs covered by services and current credit | 44.26% | 41.67% | 44.26% |

Under equity the variable annual payment averages $484 per resident. The independence test excludes that payment. Residents buy more from all sources in this case, but higher modelled retail prices reduce the purchasing power of the same 100,000 IQD. Under leasing, rent becomes general revenue. The Treasury retires more IQD, yet the monthly credit is the same under all three arrangements.

**What if households order the full cost of living?** With resident equity and `{"policy":{"monthly_iqd":null}}`, the model uses each group’s basket, care and choice allowance after usable services. In 2050 the average credit buys 126,265 IQD at opening prices and covers 63.88% of costs together with services. Coverage measures cost. Individual access remains unknown.

In a detailed export, start with `trade.csv`. The [export pool](iraq/life/benefits.py) follows new catalogue capacity from commissioning. Each line reports original cost in service, common share, operating proceeds, payroll, maintenance and tax provisions. The provisions use 25% of positive net receipts for payroll, 5% of capital for upkeep and the scenario levy on positive proceeds after upkeep. These estimates allocate margin within the producer accounts. They create no additional cash expense.

Losses reduce the pool before distribution. The operator sets aside 40% of the common share of the lesser of positive monthly margin and free operating cash. Opening producer cash, advances, reserve draws and foreign reserves cannot fund that return. Follow `owner_due_m` into next month’s `common_dividend_m` or `lease_m` in `programme_monthly.csv`. Positive lines share the accrual in proportion to their margins. An unpaid December accrual carries forward. Programme assets retain their own accounting. The producer case also sets the programme ownership share to zero. These examples cover only a subset of Iraq’s wealth and assume the ownership contracts exist.

## What if more investment stays at home?

[Run the investment comparison](README.md#compare-investment-with-living-costs). It holds orders to the living-cost rule and uses the existing range of 10% to 75% for the share of expansion funds available to export producers. Each row below compares a different allocation from the start of the simulation. The population path has births falling 1% annually. The 35% reference stays unchanged.

| 2050 result | 20% | 23% | 35% |
| --- | ---: | ---: | ---: |
| Living costs covered | 100% | 100% | 63.88% |
| Annual real purchases per resident | $4,417 | $4,488 | $3,800 |
| Non-crude exports | $253.15bn | $287.06bn | $430.80bn |
| Trade balance | $76.11bn | $100.66bn | $179.71bn |
| Outstanding IQD, trillions | 2,703.21 | 2,431.54 | 1,187.26 |
| Coverage when households spend savings | 99.94% | 94.26% | 45.07% |
| Coverage with a quarter of spare capacity available | 43.25% | 39.02% | 22.56% |
| Coverage under both pressures | 39.23% | 33.54% | 17.28% |

At 20%, each of the four groups covers its remaining monthly bill in 2048–2050. Modelled discounts on ordinary purchases lower those bills. In 2048 roughly 4.92 billion IQD of orders before discounts still go unfilled. All current orders clear in 2049 and 2050. The accumulated unpaid claims of earlier years still total 1,508.85 trillion IQD, separate from outstanding currency. To reproduce the illustration use `{"changes":{"exportFund":20},"policy":{"monthly_iqd":null}}`.

Under the supplied conditions all 14 settings from 10% through 23% deliver every current order in 2050. With the savings withdrawal test only settings through 18% deliver all orders, though 19% covers all monthly bills after discounts. Neither tight-supply run achieves full coverage at any allocation. The test checks each group and month before rounding. These results establish no optimal allocation. They depend on aggregate plant, assumed customer demand, price responses, and the future spending of balances held outside household wallets. Individual access and outcomes after 2050 remain unknown.

## Supplying households and winning repeat orders

Can domestic capacity and foreign earnings both grow while households cover their costs without employment? The combined plan tests one investment mix chosen after comparing alternatives. It uses the same opening assets, buyer pool, aggregate investment rule and productivity assumptions as the fixed shares above. Actual spending responds to sales. The 100,000 IQD illustration remains the initial dashboard view.

| 2050 at opening prices | Costs covered | Purchases per resident | Domestic capacity | Non-crude exports | After foreign costs | Repeat sales |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 35% for exports | 63.88% | $3,800 | $469bn | $431bn | $272bn | $343bn |
| 20% for exports | 100% | $4,417 | $503bn | $253bn | $165bn | $206bn |
| Rank the 20% by expected net foreign earnings | 100% | $4,553 | $522bn | $303bn | $203bn | $239bn |
| Respond to shortages and change the works schedule | 100% | $4,668 | $562bn | $367bn | $240bn | $273bn |
| Also import more machinery | 100% | $4,880 | $541bn | $405bn | $262bn | $308bn |
| Also pay for more after-sales support | 100% | $4,974 | $552bn | $443bn | $287bn | $367bn |

These rows use the 1% annual fall in births. Purchases include all income sources. Coverage excludes wages, savings, dividends and catch-up payments. Domestic capacity is annual plant output adjusted for utilities. The export figures after costs deduct imported production inputs and selling costs. Repeat sales are the portion of named markets already served. The investment steps interact, so each change is conditional on the preceding choices.

**When do households benefit?** In the combined plan every group can cover its bill every month from 2042, including ordinary purchase discounts. Some orders before discounts still go unfilled in 2042, 2044 and 2047. All current orders clear in 2048–2050. The monthly credit averages 264,925 IQD in 2050. Outstanding issued money reaches 2,725.6 trillion IQD and earlier unpaid claims total another 1,019.4 trillion IQD. A cleared current bill leaves those liabilities intact.

**What does the transition cost?** By 2042 the combined plan has added about 2,450 school buildings, against 4,543 at 20% and 3,515 at 35%. By 2050 it has added 15,316, against 15,207 and 13,503. All three end with zero modelled housing shortage. Summing the annual housing gaps including the opening gives 27.63 million home-years, against 27.90 and 31.37 million. The combined plan earns less from non-crude exports over the full period than the 35% path. Its 2050 trade surplus is $116bn against $180bn. Higher final sales alone give an incomplete picture.

| Pressure on the combined plan | 2050 cost coverage | Non-crude exports | After foreign costs |
| --- | ---: | ---: | ---: |
| Spend 2% of available savings monthly from 2040 | 100% | $399bn | $261bn |
| Only a quarter of spare supply can deliver | 58.74% | $342bn | $228bn |
| Both pressures | 51.94% | $355bn | $236bn |
| Foreign competitors cut prices by 10% | 100% | $394bn | $258bn |
| All paid market support loses its effect on buyers | 99.57% | $114bn | $65bn |

In the last case firms still incur costs and foreign reserves run out. These sensitivities expose dependence on physical delivery and customer retention. The study covers four groups and ends in 2050. It cannot establish individual access, the feasibility of the assumed industries or the long-run stability of money balances.

Select **Explore the combined plan** and **Download selected terms** in the [reader](README.md#reproduce-a-path). The [allocation rules](SETTLEMENT.md#how-are-new-investments-chosen) describe what each control does.

## What changes a family’s bill?

The [wallet calculation](iraq/life/households.py) preserves balances by household group. Savings can fund necessities. Ordinary orders precede additional issuer-backed purchases. After necessities and a 20,000 IQD choice allowance, groups offer 60% of new excess receipts for additional purchases. Experiences take 30% of delivered extras. The remaining 40% of excess receipts stays in savings, with 15% of that amount earmarked for enterprise. This earmark creates no new investment or separate account. A denied order leaves money in the wallet. The statements report unmet essentials separately.

The automation example assumes each dollar of installed equipment can process two conventional $1 food lots per year for ten years. Each delivered lot saves 16 cents in processing and losses, costs six extra cents in servicing and replacement, and passes 75% of the net saving to the buyer. Idle equipment earns nothing. In 2050 the equity case cuts food bills by $831m. The comparison without dedicated food equipment has $3,175 of annual purchases per resident. Funding limits, unused capital, other investment and later demand all change, so the full difference cannot be attributed to the discount alone.

## Stress tests to reproduce

From the repository root, run the [regression tests](test_prosperity.py) and the separate [point-of-sale tests](../crates/cs-pos/src/payment.rs).

```sh
(cd national && python3 -B -m unittest test_prosperity)
cargo test --locked -p cs-pos --lib
```

- **Care payments.** In the Treasury comparison with `monthly_iqd` at zero and `supplement_iqd` at 100,000, inspect `programme_claims.csv` by original month, kind and group. The sum of each group’s `care_catchup_iqd` times its population reconciles to Treasury payments after unit conversion. All repayments go to the care group. The earlier diagnostic inferred arrears from combined support and subtracted back wages. Wages now appear in earnings, so use the explicit catch-up fields.
- **Oil stop.** Ending crude exports after 2026 leaves zero Treasury oil receipts. In 2050, about 416,390 paid job equivalents remain out of 12.65 million offers. The model divides payroll by an assumed wage and caps paid equivalents at accepted posts. The annual figure averages those months. Setting `take_up` to zero removes private participation without changing entitlement. Public posts are modelled separately. These counts cannot identify individual workers. The low-payroll case now limits the share of capacity available to the issuer. It still needs sector-specific staffing and input evidence.
- **Strict imports.** In the test, the limestone trial from [the example](iraq/life/example.json) has only a household offer of 1,300, no imported cost and no foreign share. Both policies commission the plant in 2029 and allow production from 2031. Under strict imports it fills about $542m of previously blocked orders over the run. It saves zero foreign currency because the blocked imports would never have been paid. Under transition it replaces about $1.50bn of actual spending. The original review diagnostic still flags that difference. To verify delivery, reconcile requested, imported, delivered and unmet amounts in `programme_input_orders.csv` with `local_order_m`. The screen assigns 1% of a relevant household category to trials and allocates orders across 18 areas by population. These are assumptions about demand, geography and inputs.
- **Expansion.** In the 65% export allocation case, non-crude exports reach $534bn and the housing shortfall is 2.62 million in 2050. Doubling the potential buyers under that allocation yields $458bn and 5.40 million missing homes. Moving to 75% with the larger pool yields $382bn and 7.33 million missing homes. Check investment, domestic capacity and funding together before attributing a result to buyer demand.
- **Synthetic purchase.** This uses a Treasury credit. Production-linked IQD already pays the supplier on delivery. The [test receipt](iraq/life/data/receipt.json) rounds the March 2027 care group’s mean paid credit to millionths of an IQD. The simulated central issuer credits 5,573.174975 IQD. A purchase of three units at 1,500 IQD is submitted twice and queued once. Returning one unit leaves eight in stock, 3,000 IQD for the merchant and 2,573.174975 IQD in the wallet. The prototype checks signed messages and duplicate handling. The test calculates inventory and settlement locally. It provides no evidence of actual issuance, mobile delivery or bank settlement.
