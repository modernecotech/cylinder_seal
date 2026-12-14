# A national month in Iraq

**Iraq can create digital IQD when Iraqi producers deliver additional goods and services to residents.** This is the default national model. It asks whether producers can fill the orders, how much of the cost of living the new money covers and what happens to the money after the sale. Eligibility is independent of employment. Owner returns, public procurement and export contracts have distinct accounts.

The [settlement](iraq/life/settlement.py) and [resident accounts](iraq/life/households.py) are illustrative. They have no connection to real accounts. All monetary assumptions below are scenario inputs. Production, imports and GDP use 2024 prices. Wallets, firm receipts, Treasury payments and issuer balances use nominal amounts. Annual planning tables report billions of model dollars and monthly accounts report millions. One model dollar equals 1,300 IQD, the [opening conversion](inputs/anchors.json). The fixed conversion treats mixed-year programme inputs as 2024 equivalents for this exercise. It is an assumption about relative prices. The reader’s separate 4% conversion changes only the display of dollar values. The monthly retail price mechanism below changes what households actually receive.

## How an order becomes purchasing power

Consider 1,000 meals at a reference price of 5,000 IQD. Ordinary purchases have already funded 400 of the 1,000 meals. Residents request the remaining 600. The kitchen can deliver 450 more with the inputs it has. The issuer credits 2.25 million IQD across resident wallets, which pay the supplier the same amount. The other 150 orders remain unfilled. The issuer records 2.25 million IQD outstanding. The supplier can use that money again. A resale, a higher menu price or the purchase of ingredients cannot create a second credit for that meal.

The [issuer](iraq/life/issuance.py) operates inside every monthly clearing. The example explains the intended unit of proof. At present the national model approximates deliveries in constant-price values across ten categories. It lacks individual receipts and unit-level supplier records.

| Record | What changes |
| --- | --- |
| Household | Receives the issue in proportion to its claim and spends it on the matched order. Its previous cash is preserved. |
| Supplier | Receives one sale. The additional sale enters the next month’s wage and tax calculations. |
| Issuer | Records the new liability and subtracts only observed retirement. No loan or repayment obligation is assigned to residents. |
| Treasury | Continues ordinary appropriations. Surplus after current bills and prior public arrears can retire opening issuer liabilities. It cannot retire more than is outstanding. |
| National output | Counts the additional delivery once as household consumption and reduces unused production room by the same value. |
| External account | Receives no dollars from issuing dinars. Foreign contracts still need foreign receipts or available reserves. |

### What the model can and cannot establish

- The monthly allowance of 100,000 IQD per resident is an illustrative order budget. It can be varied. It sets neither a target for national income nor a ceiling on ordinary consumption or exports. Everyone is assumed to request the whole allowance. New money is issued on redemption, so a missed order creates an unmet claim. No unspent new balance is assumed. Existing wallet savings remain available.
- Ordinary orders, public services and funded investment take priority. The share of remaining capacity available for extra orders is the lowest of paid positions divided by offers, input availability and the previous year’s maintenance coverage. The first year starts fully maintained. The input proxy assumes 30% dependence on household imports, reduced proportionately by actual imports and domestic substitutes. It is a national proxy for missing inputs, not a bill of materials. Power and water already constrain the plant. A lower `ready_share` can impose a further ceiling.
- Order shares follow the requested household mix. Supply starts from the opening mix, independent of later requests. Each category can deliver at most the lesser of its own orders and available supply. Paid tooling can shift next year’s mix towards shortages. The fraction moved is the smallest of the shortage and unused-for-specific-plants tooling budgets divided by production capacity, capped at one. The move preserves total capacity. These are aggregated scenarios. They do not establish domestic content, appliance specifications, service quality or physical availability in a particular town.
- The issuer carries **opening outstanding + new issue − retirement = closing outstanding**. Spending transfers the money to a supplier. It does not destroy it. Unpaid historical claims remain recorded separately. A late delivery cannot restore last month’s missed service. The main rule does not automatically pay old claims.
- The default ceiling uses six times average monthly ordinary local sales at reference prices over the preceding twelve months, or the available history. The first month uses its own ordinary sales only. Retirement frees room before matching new orders. When the ceiling falls below the outstanding balance, new issue pauses and existing balances remain valid. `turnover_months: null` removes the ceiling. A numeric `stock_months` overrides it using the current ordinary sale. These are uncalibrated policy tests.
- The model records the outstanding digital IQD created by this mechanism. Bank lending, legacy cash, stocks of savings and foreign balances have different definitions. Adding them together would double count positions.

## How prices and circulation change

The [circulation account](iraq/life/circulation.py) carries the retail price, balances by household group, turnover and maintenance across years. These rules are hypotheses that can be changed in the terms file.

1. The Treasury can retire only opening issue outside household wallets, up to current receipts left after bills and prior arrears. That payment reduces Treasury funds. New loans and foreign reserves cannot fund it.
2. By assumption, earlier issue funds up to 25% of actual private payroll, capped by what remains outside wallets. This attributes part of an existing posting to previously issued IQD. It creates no new wages or deposits. Households spend that money in proportion to its share of available cash. Each group carries the rest into its next opening balance.
3. Suppliers return 25% of this repeat spending on local deliveries after the normal sales tax. The ledger charges the supplier, credits the issuer and reduces investable firm cash. An ordinary sale alone never retires money. Today's newly issued payment cannot be redeemed again in this step.
4. For each category, match the face amount requested against eligible spare supply valued at opening prices. Limit the result by the remaining room under the ceiling. A price increase alone cannot raise that category’s issuance limit. The supplier receives the face amount. Delivered volume at reference prices equals payment divided by the retail index. Only this volume enters consumption, plant use and GDP. The same conversion applies to ordinary purchases. Imported goods still require foreign settlement.
5. At month end, the model updates the next retail quote. It uses the fraction of funded ordinary orders left unfilled and the fraction of plant in use. Unfunded entitlement requests exert no direct price pressure. Let `P` be the current index, starting at 1. The monthly change in log price is `0.08 × (utilisation − 0.90 + unfilled fraction) − 0.025 × log(P)`, limited to ±0.04. The new index is at least 1. The floor and return toward the opening cost are assumptions. They constrain inflation mechanically. Reported annual inflation compares the following January’s quote with the current January’s. Annual real credit averages the twelve separately deflated payments.

Set `payroll_share`, `return_share`, `input_dependency`, `normal_use`, `price_response`, `price_reversion` and the two ceiling controls to test alternatives. The model uses one household retail index. It has no independently estimated price elasticities, regional inflation, exchange-rate response or full input inventory. It cannot establish stable purchasing power from a simulated price path.

In `settlements.csv` reconcile `tracked_open_m + tracked_wages_m − tracked_spent_m = tracked_saved_m` and `tracked_saved_m + outside_stock_m = issue_stock_m`. Savings are part of the liability. The model groups firms, government, banks and other non-household holders together. The attribution assumes fungibility. Only recorded payments to the issuer reduce its liability. Compare `actual_purchases_m` with `private_use_m × retail_price`. In `uses.csv`, `real_delivery_bn` records the physical value that corresponds to `issued_for_delivery_bn`.

### What to verify before treating this as a workable monetary system

Track local offers by region, units, reference price, imported content, quality, delivery date and prior payment. Verify independent acceptance and reverse refunded sales. Distinguish capacity from realised production. Show whether residents actually want the extra order, retain a balance, replace a previous purchase or switch suppliers. Match deficits to the affected category and direct investment to durable unmet needs.

A monetary authority in the model would then need to observe supplier cash use, repeat spending, savings withdrawals, price changes and demand for imports. Compare returning public earnings, retiring tax receipts and expanding supply against the same resource constraints. Protect the resident’s underlying entitlement when an order fails. Record an appeal and a remedy. None of these scenarios establishes price stability or authority to issue real currency.

## What one month settles

1. **Open the stocks.** Carry outstanding digital IQD, foreign currency, public debt, unpaid bills, bank liquidity, oil and tax payables, firm cash and resident balances forward. Start with the selected trade buffer ($40bn by default), no pending oil remittance and the existing programme’s debt and credit stocks. The 2026 opening is a reference year. The first new payment is due in January 2027. Each household group retains its own savings even as weights change.
2. **Sell and collect.** Apply the oil path, price and volume factors once. Crude sales enter the foreign account on collection. Export costs take 8%. Set aside 95% of the remaining cash for the Treasury, payable next month. The producer keeps the rest. Thus December 2049 sales can produce a January 2050 Treasury receipt even when all 2050 sales are zero. A 2027 stop generates no remittances. Use `remittance_lag: 0` in the policy object for immediate payment. Only changes in physical oil volume affect linked power.
3. **Fund existing commitments.** The scenario withholds 15% of local household sales for next month. It collects 35% of positive non-oil export proceeds after imported inputs, sales costs and the export upkeep provision, plus the programme’s own tax. These replace the independent study's baseline tax and other receipts. They are hypothetical turnover and export levies, with no claim to describe Iraq’s tax code. Existing pensions, transfers, salaries, service contracts and interest remain due. The programme bid cap uses expected net oil proceeds and the last observed taxes after these commitments and prior arrears. Only accepted orders and their training, overlap, protection and service contracts are charged. Unused programme authority remains unspent. The reference investment amount caps service expansion. It is not a second source of funding.
4. **Separate fiscal and monetary decisions.** Under the main rule the Treasury uses any eligible surplus for retirement. Under the earlier `treasury` rule the residual funds current credits and then overdue claims, with no new issue. The [Treasury function](finance.py) still bounds public borrowing. After programme contracts the priority is interest, services, pensions, transfers and salaries, followed by old bills. The [claims ledger](iraq/life/claims.py) records the original due month, group, category and amount. The Treasury comparison pays each category’s oldest bills first. Back wages remain earnings and care payments stay with eligible groups.
5. **Match orders.** The [existing programme](ENGINE.md) dispatches power and water and applies labour, training, replacement and equipment constraints. For producers without metering, average monthly electricity fulfilment capped by process-water availability limits domestic and export throughput. Customers compete for commissioned factory space. Uncollected export deliveries use inputs and generate no spendable receipts. The model suspends loss-making shipments when working cash or FX is exhausted. It treats programme export contracts separately from the broader product catalogue and treats the two order books as disjoint.
6. **Spend and build.** Private wage offers use 32% of the previous month’s local sales and 25% of net catalogue export receipts, adjusted for programme employment and automation. The export component sets the minimum offer before take-up and cash constraints. Only funded equivalents count toward paid employment. Wallets can spend only available balances. Deliver accepted household orders before additional investment. The [household comparison](PROSPERITY.md) explains savings, food price reductions and how new export assets can earn a return. Production inputs, programme machines, equipment and service inputs receive priority in FX settlement. Further investment requires retained cash, domestic room, currency and space under the investment ceiling. Domestic building payments return to the consolidated producer as construction revenue. Foreign payments reduce reserves. Unused foreign balances carry forward. No automatic import order spends surplus FX. Finally, the issuer matches additional demand against the remaining capacity. Suppliers pay the same sales tax on each additional delivery.
7. **Settle the optional [venture pilots](VENTURES.md).** In December, teams can use spare capacity after existing orders. Only new collections after displaced business add to exports. Paid design work enters investment once. Trials and research consume capacity even when they earn nothing. Accrued tax and creator shares settle the following month.
8. **Close the year.** The monthly totals determine household and public use, GDP, imports, investment and closing stocks. Programme capital already tracked by vintage is taken out before allocating other capital to renewal, qualification, automation, export plants and domestic works. Construction lead times, expiry and repair still apply. An approved input processor can reduce its customer’s actual invoice before close. Savings reduce outgoing payments. They create no new deposit. The [audit](iraq/audit.py) reconstructs balances from postings and statements and checks the CSVs independently.

## What counts as freedom from paid work?

The model starts with a $2,000 annual basket per person. It applies programme bill changes once, deducts estimated usable services and adds a protected 20,000 IQD per month for choice. Each month the independence test sets earnings, voluntary distributions, savings drawdowns, back pay and borrowing to zero. Existing pension and transfer receipts enter the actual wallet but are excluded from the universal claim. A positive actual spending margin can coexist with an unmet guarantee.

The basic claim is 100,000 IQD for every resident, including children. The model assigns 5% of residents from the middle group to a care or disability example costing an additional 25,000 IQD per month. Both values are invented sensitivities. No supplement is assumed by default. If one is specified, an underfunded month prorates credits against the combined entitlement. Nobody has to report employment or activity attendance to qualify.

* `guarantee_iqd` is average monthly current-year credit. `required_iqd` is average remaining cost. `reliable_iqd` is the lowest monthly non-oil headroom after commitments in that year. It describes Treasury room and has no authority to cap production-linked issuance.
* `covered` is the value of usable services plus current guaranteed credits capped at each group’s remaining monthly requirement, divided by total basket and choice value. Variable distributions enter actual cash only. The older programme’s coverage measure used a different denominator and counted dividends.
* `cash_failed_people` and `cash_failed_households` count each group once if it falls short in any month. Household equivalents use the national mean size. For the remainder, joint access is unknown. The upper bound on complete access is the remainder and the lower bound is zero. No individual passes on the basis of a paid provider bill.
* Service value uses staffing, imported inputs, essential power, water and connection assumptions. Activity requests split into paid visits, a capacity queue and unfunded places. These are monthly or annual value and slot screens. Regional population and payment totals allocate national results by census share. They do not establish local prices, enforceable housing rights, wait times, care quality or personal control of an account.
* Residents have a non-transferable claim on the selected share of active programme assets, 100% in the opening comparison. A positive distribution requires operator cash after costs, tax, renewal, reserves and retention. The same share governs the return on newly commissioned catalogue export lines under resident equity. It excludes pre-existing export assets. The programme grid varies the share between 0% and 70%. Public leasing sends the eligible export return to the Treasury.

## Change the assumptions

Save a terms file and run `python3 -B national --economy --terms FILE --out NEW_DIRECTORY`. The [reader cases](iraq/life/publish.py) set the same inputs. For example, remove oil sales from 2040 and halve collections from catalogue customers at the same time.

```json
{
  "population": "fall1",
  "policy": {
    "stop_year": 2040,
    "default_year": 2040,
    "collection": 0.5,
    "monthly_iqd": 100000,
    "choice_iqd": 20000,
    "imports": "transition"
  }
}
```

The [policy inputs](iraq/life/settlement.py) also permit changes to the Treasury share, tax rates, staff availability, care share, extra costs and supplement. Try `"staff": 0` to see a paid but unusable service. With `"imports": "strict"`, machinery and crude shipment costs can clear. The approved list is empty by default. Adding a catalogue line to `approved_markets` permits its input and selling costs as an explicit hypothetical exception. No approved raw-material list has evidence yet. Unclassified imported inputs, household goods, licences, spares and service dependencies are blocked. The strict case conservatively shuts affected operations. The transition allows funded purchases. This is an aggregate stress test. It cannot certify the origin or eligibility of a shipment. Spare-parts availability uses a $3bn resources threshold, with no part-level inventories. Unserved demand and unfilled foreign orders remain visible.

The economy still quotes construction, trade orders, technology and programme capacity annually. It settles them over twelve months. Detailed producer wages, prices, regional household needs, qualification of each foreign invoice, resilience during outages, displacement, migration between groups, offline payment retries and refund handling need further evidence or implementation. A complete system would have to demonstrate joint access through shocks and replacement cycles before making a permanent promise.

## Reproduce the main comparison

The command `python3 -B national --economy --out national/output/current` uses the default production rule. For comparison put `{"policy":{"issue_mode":"treasury"}}` or `{"policy":{"stock_months":3}}` into a terms file. Add `--terms FILE` and use a different output directory. In `uses.csv`, check each order against `issued_for_delivery_bn`, `unavailable_bn` and `circulation_gap_bn`. Reconcile the issue with the household statements, supplier postings and `programme_monthly.csv`.

### What changes the result?

The comparison below keeps births falling 1% annually. Payment and purchasing power are monthly IQD per person. The price change is cumulative from the opening retail index to the end of 2050.

| 2050 rule | Payment | At opening prices | Retail price change | Outstanding trillion IQD | Living costs covered |
| --- | ---: | ---: | ---: | ---: | ---: |
| Responsive pricing, six months of turnover | 24,889 | 23,662 | +4.39% | 107.50 | 19.71% |
| Same rules with no price response | 26,567 | 26,567 | 0% | 112.59 | 21.26% |
| No stock ceiling | 99,064 | 80,155 | +22.83% | 759.28 | 43.53% |
| No supplier redemption | 15,013 | 14,600 | +2.00% | 108.59 | 16.00% |
| Three times current ordinary sales | 17,334 | 16,711 | +2.53% | 54.19 | 16.85% |
| Additional purchases from savings | 56,011 | 43,579 | +26.46% | 116.26 | 27.40% |
| Savings withdrawals and 25% supply ceiling | 16,547 | 14,111 | +16.63% | 1.03 | 14.93% |
| Earlier fixed-price production rule | 48,248 | 48,248 | 0% | 254.43 | 30.44% |
| Treasury comparison | 10,554 | 10,554 | 0% | 0 | 14.48% |

**The default contains outstanding issue at a substantial cost to residents.** In 2050 the 77.39 trillion IQD claim produces 19.26 trillion of deliveries at transaction prices. Supply prevents 3.40 trillion of orders and the ceiling holds back another 54.73 trillion. The ceiling binds in every month. The Treasury retires 9.20 trillion and suppliers return 6.26 trillion. Household groups retain 91.49 trillion of the closing issue and other holders retain 16.01 trillion. The 1,359.11 trillion IQD cumulative unfilled claim is separate from the currency in circulation.

Annual inflation is −1.52% in 2050 despite the cumulative price rise. The peak annual rate in the default path is 6.69%. Real household purchases reach $202.69bn. Nominal purchases converted at the model rate reach $213.17bn. A smaller outstanding stock alone does not prove that families can afford necessities. These results cannot identify an optimal ceiling or redemption rate.

The savings case uses `{"policy":{"savings_from":2040,"savings_rate":0.02}}`. Each month households offer 2% of the opening balance still available after ordinary needs. In 2050 they spend 48.14 trillion IQD of those funds. This raises ordinary turnover as well as demand, affecting future issuance limits. The joint stress adds `"ready_share":0.25`. The earlier comparison uses `{"policy":{"monetary_rule":"fixed"}}`, with half of spare capacity available, no turnover ceiling, fixed prices, no holder attribution and only public retirement.

To test changing preferences without changing the claim, set `policy.order_mix` to ten percentages totalling 100 in the household order of [the design file](iraq/life/data/design.json). The mix moves from the opening shares to these 2050 targets. In `uses.csv`, compare `resident_order_bn`, `unavailable_bn`, `issued_for_delivery_bn`, `circulation_gap_bn`, `targeted_tooling_bn` and `next_supply_share`. Targeted tooling is a use of the existing investment budget. If all categories sell out, the sector mix can change even when total issue stays constant.

### Why the supplied run differs

The supplied patch on revision `5ef99e3` first met the full claim throughout 2044. We reproduced its [annual summary](reference/production_iqd_5ef99e3.csv) and the 2050 result of 100,000 IQD per month, 51.97% cost coverage and 1,045.01 trillion IQD outstanding. Revision `4c1fee5` integrated the patch with household and industrial changes. The fixed replay preserves its production result. The main comparison also changes price formation, readiness, retirement and the turnover limit. It retains the later household spending, ownership, payroll and equipment rules. Ordinary purchases and capital orders draw on supply before the new orders clear. The matched Treasury comparison also includes those changes. All versions settle the initial purchase on delivery.

### Who would have to close the gaps?

| Finding in the simulation | Proposed response and evidence required |
| --- | --- |
| The first missed instalment occurs in January 2027. In 2050 58.13 trillion IQD of the annual basic claim remains unpaid. | Before enrolment the issuer would publish a delivery schedule and a separate register of outstanding entitlements. Existing support would continue until replacement credits and services reach the same households. |
| In 2050 the higher collection case still pays only 69,330 IQD per month against 242,003 IQD needed on average. | Treasury and independent auditors would test levies against actual firm cash after payroll and renewal. The service purchaser would seek lower delivered costs and publish any remaining unmet need each month. |
| The 2050 strict rule blocks about $3.87bn of orders. | Procurement agencies would list each blocked essential, supplier, delivered quantity, alternative and expiry before any restriction. They would have to fund exceptions explicitly. The simulation lacks the invoice evidence to authorise restrictions. |
| Joint access remains unknown throughout 2027–2050. | Local providers would record waiting time, accessibility, availability and remedies against the same households. An independent appeals office would handle denials, including lost devices and guardian disputes. Publish aggregate results without purchase histories. |

The proposed resident trust would publish operating costs, maintenance, renewal deposits, liabilities, realised distributions and conflicts of interest every year. Residents would keep their interest through job loss or refusal. Essential roles require paid, qualified cover. An inability to staff a service must appear as a missed delivery. No household would have to volunteer or disclose its use of free time to retain its claim.
