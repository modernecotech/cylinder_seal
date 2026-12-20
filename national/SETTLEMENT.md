# A national month in Iraq

**Iraq can create digital IQD when Iraqi producers deliver additional goods and services to residents.** This is the default national model. It asks whether producers can fill the orders, how much of the cost of living the new money covers and what happens to the money after the sale. Eligibility is independent of employment. Owner returns, public procurement and export contracts have distinct accounts.

The [settlement](iraq/life/settlement.py) and [resident accounts](iraq/life/households.py) are illustrative. They have no connection to real accounts. All monetary assumptions below are scenario inputs. Production, imports and GDP use 2024 prices. Wallets, firm receipts, Treasury payments and issuer balances use nominal amounts. Annual planning tables report billions of model dollars and monthly accounts report millions. One model dollar equals 1,300 IQD, the [opening conversion](inputs/anchors.json). The fixed conversion treats mixed-year programme inputs as 2024 equivalents for this exercise. It is an assumption about relative prices. The reader’s separate 4% conversion changes only the display of dollar values. The monthly retail price mechanism below changes what households actually receive.

## When paid work changes

The standard comparison also settles [the managed handover](HANDOVER.md). It reconciles the entire private and public payroll, separates the delivered basic order from a dividend on prior net operating cash and carries salary, pension and bridge arrears separately. Each month covers the complete population across all governorates in the model. The service plan pays for extra care shifts after reassigning available time. The Treasury payroll includes the premium for eligible voluntary transfers. Only the lost earnings that those shifts actually replace reduce the insurance claim. The national provision test excludes all such pay and tests the common minimum against delivered orders and service capacity. Employers contribute to an insurance fund after senior contractual rights. The fund pays prior arrears first and carries unspent reserves. Remaining employer cash can fund documented training and identified voluntary FX sales. The paid sale enters closing national FX once. Retained personal dollars stay outside this account. A payroll conversion of an existing export receipt reallocates the same proceeds. Neither exchange increases domestic issue. Run `python3 -B national --handover --out worker-run` for all transactions.

## Basket first in the national model

The [main simulation](../docs/transition-income.md) uses the same ten household categories with a different sequence. Protected contracts and renewal take priority. The issuer quotes a basket from the remaining pool, holding only the plant needed for matched lines. The household orders the uncovered share from existing funds and can spend some of its freed cash on other purchases. Only current matched domestic sales issue IQD. An unfilled order remains a claim.

With invoice settlement enabled, an initial quote uses already paid staff, maintained capacity and zero prospective complementary imports. Only the after-tax proceeds of that quote and existing cash can bring accepted payroll up to the offered wage. Actual settlement must cover every reserved invoice. The tax and sale post once. A second check reconstructs the payroll limit, held plant, category matches and displaced wallet imports from the published monthly records.

During installation, the model protects the local portion of scheduled factory bids and the investment target supported by confirmed deliveries before allocating discretionary domestic capacity. Additional import requests compete for foreign cash. The optional family order base includes ordinary local purchases and delivered current baskets at opening prices, so moving an order between the two channels cannot lower the starting point artificially. Old claims and optional purchases are excluded.

### How much can the available crews produce?

Basket first and its physical plans use the [installed equipment schedule](iraq/life/productivity.py). Set `policy.staffing` to `legacy` for the earlier labour calculation or `dispatch` for the current calculation. With no setting, feedback plans use dispatch and historical comparisons keep their original rule.

* **Request work.** Start with the larger of conventional offered hours and last year’s output plus the previous year’s estimated staffing gap divided by output per conventional hour. Maintenance and paid retrofits change this yield. Public contracts keep their own hours. Participation applies to the remaining private offers, measured in full-time equivalents.
* **Test the workload.** Quote the full private workload on a copy of the installed fleet. The quote includes downtime, errors, review, support, power, water, cash and imported components. When people cannot supply the resulting hours, solve for the largest feasible fraction of the private workload by bisection. Requote the machines at each trial volume. Include the grid and equipment support hours once. Only the chosen operating bill settles. A smaller order can still use a whole installed machine. The same staffed share applies to residual domestic production and eligible exports. Other restrictions, including payroll funding, still apply.
* **Record constrained orders.** Each month take the smaller of unstaffed domestic capacity and unfilled wallet, basic and optional orders in real terms. For permitted exports estimate the lost domestic margin after operating restrictions, imported inputs and fees. These are signals of possible unmet demand. Other bottlenecks can overlap. They never count as deliveries, new IQD, earned FX or a contractual backlog. Each year replaces the previous estimate.
* **Order equipment.** Bid against the requested task mix, including work the fleet could not perform. The current year’s settled volume and staffing gap can raise the offer. Processor import savings settle afterwards. Only paid equipment enters next year’s fleet. The audit compares actual and conventional hours, offered and accepted jobs, current sales, installation invoices and next year’s order volume.
* **Schedule construction.** In the housing plan, protect funded grid stages and share remaining installation hours across feasible new machinery, grid and site bids. Start replacing a retiring cohort over at least its construction lead time and the crew-years its replacement needs. Test the largest future stage against the installer pool observed throughout the construction cycle after recurring machine and site work. A temporary increase in manual work need not persist once machines return. Unbuilt MW stay in the next calculation. Unused hours can return to civil work. The estimate cannot guarantee future crew availability.
* **Maintain adequate housing.** After a year with sufficient stock, pay for forecast repairs and new households first within the awarded civil budget and remaining crew hours. Other bids divide the balance. Setting `policy.maintain_housing` to `false` retains proportional site funding. Neither schedule changes the number of households, the lead times or the contractual grid bills.

The [paired study](../docs/iraq-basic-orders.md#why-nearby-investment-plans-diverge) reports annual work and monthly orders. One national private task mix assumes that suitably qualified hours are interchangeable across industries. The model still needs evidence on qualifications, regional mobility and actual shift acceptance.

### How retained producer cash reaches residents

Basket First uses `policy.feedback=true` and `policy.retained_payout=null`. The issuer settles each qualifying order once. A separate next-month distribution transfers existing producer cash to residents. It creates no currency and never counts towards unconditional coverage. [Five fixed rates](../docs/transition-income.md#what-if-producers-distribute-more-retained-cash) provide comparisons.

1. Value residual ready output at today’s price, using the smaller of deliverable idle capacity and uncommitted ready output after issue. Deduct unfilled wallet orders. Any unpaid basic claim blocks the extra distribution.
2. Start with opening producer cash, allow for current deficits and deduct payroll and working loans. This excludes newly borrowed money.
3. Allow for one observed month of imports because households receive the payment next month. Reserve outstanding equipment principal and overdue interest. Divide the remaining foreign balance by the assumed import share to estimate the spending it can support. This estimate can be wrong when orders change.
4. Transfer the smallest of the three amounts into resident payables. The [monthly record](../docs/data/iraq-feedback-monthly.csv) shows the inputs, binding reason and price change. The consolidated ledger cannot identify individual companies at risk of failure.

The three `log_change_` columns in the monthly record attribute the price response to plant utilisation, unfilled orders and the assumed return towards the opening price. Add them and exponentiate the sum to recover the ratio of the next price to this one. A positive change can occur even if basic provision clears. Ordinary buyers can still be competing for scarce supply.

### How the plan responds to shortages

The [annual decisions](../docs/data/iraq-feedback.csv) apply to 13 local programmes. Dollar amounts ending in `_m` are millions. The opening mix sets initial orders per resident. Subsequent ordinary bids reflect population, utilisation and service pressure. Electricity and water bids price measured deficits after allowing for newly completed grid stages and permitted discharge. Continuing bills, debt, arrears and committed rail works reduce the cash available. Bids compete for financing, imports and operating resources. The model cannot settle foreign invoices with IQD.

[The calculation](engine/feedback.py) compares prior funded work with current inputs. For each input divide available units by required units. Raise the lowest ratio to the next distinct ratio or full coverage, whichever comes first. Reprice tied inputs together. Exclude additional corrective orders from the work that can trigger another round. Value the potential gain at the smaller of last year’s blocked work and the improvement in the ratio times core orders. Bid only if that gain covers the catalogue price divided by service life plus annual upkeep. This is a comparison of gross work with annual cost, without a forecast of net value added.

Each operating $1m of college provision is assumed to supply nine lab hours and seven places. A college provides both, so use the larger requirement. Allow for people already training and the qualification rate. Customs provision supplies 15 tonnes per operating $1m. Actual deliveries still have to compete for the very resources they expand. Reassess next year, including when no expansion is justified. An unfunded order is not an asset. This rule can miss a multi-year investment whose benefits arrive late. It also cannot verify demand, site suitability or financing terms.

### Checking whether expansion helped

For a matched replay set `policy.support_orders` to `neither`, `college`, `customs` or `both` (the default). Only extra capacity bids are varied. Ordinary procurement, training and the physical settlement continue in every run. The [four replays](../docs/data/iraq-capacity-review.csv) compare actual delivery and service gaps year by year. A positive change in a shortage means more unmet need. The [offline reader](../docs/iraq-scenarios.html) repeats the comparison without either extra bid for each feedback case.

The decision to bid uses information available at the start of that year. The replay then checks what actually happened, including competing uses of equipment and labour. The review flag asks a planner to investigate a loss. It does not retrospectively cancel orders or give the model advance knowledge of the future. A shortfall can also reflect demand changes several years after commissioning.

### How the model treats risk and export customers

The feedback run uses the [market calculation](iraq/life/trade.py) for sales and for bids to install future production. An offer can win all the bids it reaches and retain every eligible buyer. The old 85% and 95% limits remain in the earlier comparisons. A forecast still requires an addressable market, a competitive quote and distribution. Winning a bid cannot supply anything without operating capacity. During a default the plan uses last month’s import and payroll commitments to identify cash at risk in each currency. It no longer reserves a flat $3bn against each one.

The $150bn equipment line, loan term and draw rules are hypothetical financing terms. Product prices, customer pools, family demand, operating yields, social priorities and brine discharge allowances are scenario inputs. The [comparisons](../docs/iraq-scenarios.html) show how sensitive the result can be. This calculation does not establish that any particular terms, buyers or capacity are available in Iraq.

## Physical provision and the basket

`--economy --protect-basics` starts from [these terms](../docs/data/iraq-service-equipment-terms.json) unless a terms file is supplied. The `provision` list activates separate responses for `housing`, `power`, `water` and `care`. The first three compete for investment. Additional care uses paid time released by automation, utility capacity and a separate invoice for operating inputs. It cannot reduce the basket due to a family. The [annual budgets and stress tests](../docs/iraq-provision.md) show the trade-offs.

The [equipment schedule](../docs/iraq-service-equipment.md) uses `routine_tools` to price additional routine work and `local_service_tools` to allow Iraqi tenders. Both require physical care provision. An optional `routine_time_off` between zero and one gives staff that fraction of the extra routine hours avoided in supplementary care back as shorter shifts. It defaults to zero. No leave is earned from an undelivered unit.

The Treasury reserves the gross staffed quote before ordinary orders. Qualified service bids share real production capacity with capital machinery, household goods and factory inputs. A successful bid redirects a provider payment, consumes domestic plant and keeps its raw materials and advanced components on the FX bill. The original reservation stays in the timing test. The later saving enters closing cash. A local award cannot create a second purchase, a second equipment vintage or a new issue of IQD.

The security report separates current household coverage (`covered`), payment of bills and bridge loans (`settled`), and exposure if imports must be paid before receipts (`timing_test_passed`). A successful financial replay can have `universal_access_verified` false. Each household would need evidence of simultaneous access. Public care is measured against total estimated need even when the regular service contract targets only part of it.

## What the shared plan pays for

The [shared plan](iraq/life/prosperity.json) retains the [supplier comparison](iraq/life/sourcing.json) for reference. The two cash distributions and the delivery credit have separate sources.

1. Export operators reserve 75% of the eligible resident share after their costs and renewal provisions. Operators cannot distribute more than the available operating cash.
2. After that reservation, producers set aside 14% of the remaining positive operating cash. The higher-payment case reserves 25%. The calculation removes credit advances and releases of operating reserves. Each person receives the same share the following month. A December accrual is payable in January. Neither this payment nor the export return reduces the cost of the guaranteed basket.
3. When additional household orders exceed the room left for them, up to 20% of flexible expansion orders can wait. Maintenance and contracted installation stand. Only a delivery creates new IQD.
4. For comparison, the shared plan permits spending 2% of uncommitted old savings a month from 2034. One experiment removes that permission and another gives it to the earlier supplier plan. Changing this setting changes orders, future production and the ability to finance investment.

The [public contracts](iraq/life/prosperity.py) draw on opening producer cash still available after commitments. The contribution pays Iraqi suppliers and international partners through a separate account that clears monthly. Up to 2% of discretionary installation work can support local-only contracts. Available staffed capacity and six months of gross ordinary import commitments plus outstanding equipment principal constrain international work. The calculation uses invoices before optional sourcing savings and preserves later contracted input costs. A loan draw, arrears on the facility or an unfilled essential import blocks new overseas work. This threshold governs discretionary contracts. It cannot prevent an essential purchase from reducing foreign cash further.

The share of staffed capacity accessible for joint contracts rises with each month of paid international work over 60 months. All projects together may use up to 9% of staffed capacity. The foreign share applies only to the joint work. Overseas invoices enter both service consumption and imports. Local service purchases occupy real domestic capacity. These orders confer no automatic return, improvement in the living-cost test or additional visitors. [Compare annual spending and the proposed public tests](../NATIONAL_RECORD.md#what-can-iraq-build-for-the-world).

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
- Every matched order settles. Outstanding balances, ordinary turnover, current earnings and dividends do not enter the decision to issue. Savings affect demand when spent. A shortage changes the next production plan. Money is created only when the additional delivery occurs.
- The model records the outstanding digital IQD created by this mechanism. Bank lending, legacy cash, stocks of savings and foreign balances have different definitions. Adding them together would double count positions.

## How prices and circulation change

The [circulation account](iraq/life/circulation.py) carries the retail price, balances by household group and maintenance across years. These rules are hypotheses that can be changed in the terms file.

1. The Treasury can retire only opening issue outside household wallets, up to current receipts left after bills and prior arrears. That payment reduces Treasury funds. New loans and foreign reserves cannot fund it.
2. By assumption, earlier issue funds up to 25% of actual private payroll, capped by what remains outside wallets. This attributes part of an existing posting to previously issued IQD. It creates no new wages or deposits. Households spend that money in proportion to its share of available cash. Each group carries the rest into its next opening balance.
3. Suppliers return 25% of this repeat spending on local deliveries after the normal sales tax. The ledger charges the supplier, credits the issuer and reduces investable firm cash. An ordinary sale alone never retires money. Today's newly issued payment cannot be redeemed again in this step.
4. Compare demand and supply at the same monthly price. For each category, divide its requested budget by the retail quote, take the smaller of this quantity and ready supply, and pay the supplier for the delivered quantity at that quote. For example, at a quote of two, a budget of 100 buys up to 50 units. Delivering 30 units releases 60 and leaves 20 units missing. Only real output enters production, capacity use and GDP. The remaining 40 is an unfilled order. Imported goods still require foreign settlement.
5. At month end, the model updates the next retail quote. It uses the fraction of funded ordinary orders left unfilled and the fraction of plant in use. Unfunded entitlement requests exert no direct price pressure. Let `P` be the current index, starting at 1. The monthly change in log price is `0.08 × (utilisation − 0.90 + unfilled fraction) − 0.025 × log(P)`, with no monthly band or minimum index in Basket First. The response and return toward opening cost are modelling assumptions. Older comparison cases restrict the change to ±0.04 and the index to at least 1. Reported annual inflation compares the following January’s quote with the current January’s. Annual real credit averages the twelve separately deflated payments.

Set `payroll_share`, `return_share`, `input_dependency`, `normal_use`, `price_response` and `price_reversion` to test alternatives. The model uses one household retail index. It has no independently estimated price elasticities, regional inflation, exchange-rate response or full input inventory. It cannot establish stable purchasing power from a simulated price path.

In `settlements.csv` reconcile `tracked_open_m + tracked_wages_m − tracked_spent_m = tracked_saved_m` and `tracked_saved_m + outside_stock_m = issue_stock_m`. Savings are part of the liability. The model groups firms, government, banks and other non-household holders together. The attribution assumes fungibility. Only recorded payments to the issuer reduce its liability. Compare `actual_purchases_m` with `private_use_m × retail_price`. In `uses.csv`, `real_delivery_bn` records the physical value that corresponds to `issued_for_delivery_bn`.

### Family orders after other contracts clear

Select [Family income](../docs/iraq-family-income.md) to test a second settlement against the remaining supply. In `settlements.csv` the reconciliation is `current_issue_m + claim_issue_m + family_issue_m = issued_m` and `public_retired_m + merchant_retired_m + family_retired_m = retired_m`. The issuer already includes the two additional flows in total issue. Never add them again. `guarantee_catchup_m` includes the amount paid against prior obligations. This is separate from this month's `guarantee_m`.

The case checks the basket before discounts on ordinary spending. This avoids counting a saving that depends on a separate purchase in the no-earnings test. Earlier comparisons retain the post-discount definition. The annual category register adds only accepted supplementary deliveries to orders. The unfulfilled portion of discretionary demand is visible in the difference between `family_orders_m` and `family_issue_m`. It creates no arrears. The annual category field `family_short_bn` counts only unmet orders in months eligible for extra credit, at opening prices. After plant payments, named supplier contracts and basic shortages have first call on tooling, `family_tooling_bn` assigns the uncommitted portion to these categories in proportion to the remaining requests. It is already included in `targeted_tooling_bn`. This changes next year's mix without increasing total equipment or current supply. The last year has no such assignment. The [category comparison](../docs/data/iraq-family-tooling.csv) repeats the run with this adjustment disabled.

### Occupied accommodation during construction

In the optional [interim housing comparison](ACCOMMODATION.md), `issued_m` still covers the household order only. The national issuer follows `total_issue_m = issued_m + interim_issue_m` and `issue_stock_m = issue_open_m + total_issue_m − retired_m`. A provider receives `interim_paid_m = interim_issue_m + interim_reused_m`. The reused part transfers existing money. The service enters real public consumption once, outside ordinary household purchases. Early access to an already funded repair carries no second invoice. No lease creates a permanent dwelling or earns foreign currency.

### What to verify before treating this as a workable monetary system

Track local offers by region, units, reference price, imported content, quality, delivery date and prior payment. Verify independent acceptance and reverse refunded sales. Distinguish capacity from realised production. Show whether residents actually want the extra order, retain a balance, replace a previous purchase or switch suppliers. Match deficits to the affected category and direct investment to durable unmet needs.

A monetary authority in the model would then need to observe supplier cash use, repeat spending, savings withdrawals, price changes and demand for imports. Compare returning public earnings, retiring tax receipts and expanding supply against the same resource constraints. Protect the resident’s underlying entitlement when an order fails. Record an appeal and a remedy. None of these scenarios establishes price stability or authority to issue real currency.

## Protecting households during construction

Basket first pays for current domestic deliveries independently of earnings. The [monthly test](iraq/life/security.py) checks every group separately before accepting the household outcome. An advance on public receipts and a foreign machinery loan fund distinct obligations.

- **Domestic advance.** When a remittance takes one month, the Treasury may assign the new oil receivable to a bank. After ordinary borrowing and contingency funds the draw is the smallest of remaining bills, available bank liquidity and the earned amount still payable. The next remittance repays the principal before spare public cash can retire digital IQD. The loan enters public debt, gross borrowing and bank liquidity once. Interest uses the existing Treasury rate on opening debt. The interest shown for the advance is part of that total. Compare `receipt_bridge: false` under `remittance_lag: 1`. Same-month receipt needs no advance.
- **Foreign equipment loan.** The [buyer credit](iraq/life/external.py) pays only for delivered imported equipment. A standby offer extends eligibility to the import fraction of planned orders. The existing ten months of import cover guide draw timing in the central case. The model can spend foreign cash below that level. No foreign loan counts as domestic output or household income.

The [development review](../docs/iraq-sustainability.md) shows the dates, costs, incomplete cases and remaining physical shortages. A successful basket payment alone cannot establish household access to housing, water, electricity or care.

## What one month settles

1. **Open the stocks.** Carry outstanding digital IQD, foreign currency, public debt, unpaid bills, bank liquidity, oil and tax payables, firm cash and resident balances forward. Start with the selected trade buffer ($40bn by default), no pending oil remittance and the existing programme’s debt and credit stocks. The 2026 opening is a reference year. The first new payment is due in January 2027. Each household group retains its own savings even as weights change.
2. **Sell and collect.** Apply the oil path, price and volume factors once. Crude sales enter the foreign account on collection. Export costs take 8%. The Treasury receives its share on collection in Basket first (`remittance_lag: 0`). In the one-month lag comparison, December 2049 sales can produce a January 2050 Treasury receipt even when all 2050 sales are zero. A 2027 stop generates no remittances. Only changes in physical oil volume affect linked power.
3. **Fund existing commitments.** The scenario withholds 15% of local household sales for next month. It collects 35% of positive non-oil export proceeds after imported inputs, sales costs and the export upkeep provision, plus the programme’s own tax. These replace the independent study's baseline tax and other receipts. They are hypothetical turnover and export levies, with no claim to describe Iraq’s tax code. Existing pensions, transfers, salaries, service contracts and interest remain due. The programme bid cap uses expected net oil proceeds and the last observed taxes after these commitments and prior arrears. Only accepted orders and their training, overlap, protection and service contracts are charged. Unused programme authority remains unspent. The reference investment amount caps service expansion. It is not a second source of funding.
4. **Separate fiscal and monetary decisions.** Under the main rule the Treasury uses any eligible surplus for retirement. Under the earlier `treasury` rule the residual funds current credits and then overdue claims, with no new issue. The [Treasury function](finance.py) still bounds public borrowing. After programme contracts the priority is interest, services, pensions, transfers and salaries, followed by old bills. The [claims ledger](iraq/life/claims.py) records the original due month, group, category and amount. The Treasury comparison pays each category’s oldest bills first. Back wages remain earnings and care payments stay with eligible groups.
5. **Match orders.** The [existing programme](ENGINE.md) dispatches power and water and applies labour, training, replacement and equipment constraints. For producers without metering, average monthly electricity fulfilment capped by process-water availability limits domestic and export throughput. Customers compete for commissioned factory space. Uncollected export deliveries use inputs and generate no spendable receipts. The model suspends loss-making shipments when working cash or FX is exhausted. It treats programme export contracts separately from the broader product catalogue and treats the two order books as disjoint.
6. **Spend and build.** Private wage offers use 32% of the previous month’s local sales and 25% of net catalogue export receipts, adjusted for programme employment and automation. The export component sets the minimum offer before take-up and cash constraints. Only funded equivalents count toward paid employment. Wallets can spend only available balances. Deliver accepted household orders before additional investment. The [household comparison](PROSPERITY.md) explains savings, food price reductions and how new export assets can earn a return. Production inputs, programme machines, equipment and service inputs receive priority in FX settlement. Further investment requires retained cash, domestic room, currency and space under the investment ceiling. Domestic building payments return to the consolidated producer as construction revenue. Foreign payments reduce reserves. Unused foreign balances carry forward. No automatic import order spends surplus FX. The issuer then matches additional orders against the remaining capacity. Suppliers pay the same sales tax on each additional delivery.
7. **Settle the optional [venture pilots](VENTURES.md).** In December, teams use spare capacity after household orders. If needed, a paid pilot can take capacity from discretionary investment above monthly upkeep. The corresponding purchases of machinery and domestic works are cancelled. Only new collections after displaced business add to exports. Paid design work enters investment once. Trials and research consume capacity even when they earn nothing. Accrued tax and creator shares settle the following month.
8. **Reinvest after delivery.** In the responsive model, producers recompute their existing investment plan using the additional real sales. Only the increase can enter `sales_investment_m`. It needs producer cash after taxes, domestic slots left after deliveries and foreign currency for `sales_machinery_m`. The latter is included in the former. Neither amount is another credit. These purchases join the existing capital budget and follow its normal allocation, commissioning and wear rules. The comparison `{"policy":{"invest_sales":false}}` leaves the initial plan unchanged.
9. **Close the year.** The monthly totals determine household and public use, GDP, imports, investment and closing stocks. Programme capital already tracked by vintage is taken out before allocating other capital to renewal, qualification, automation, export plants and domestic works. Construction lead times, expiry and repair still apply. An approved input processor can reduce its customer’s actual invoice before close. Savings reduce outgoing payments. They create no new deposit. The [audit](iraq/audit.py) reconstructs balances from postings and statements and checks the CSVs independently.

## How are new investments chosen?

The optional [combined plan](PROSPERITY.md#supplying-households-and-winning-repeat-orders) uses the following downloadable terms. Each number is a scenario choice that can be varied. The rule for creating IQD on delivery is unchanged.

```json
{
  "population": "fall1",
  "changes": {
    "exportFund": 40,
    "kit": 40,
    "service": 200
  },
  "policy": {
    "monthly_iqd": null,
    "net_priority": true,
    "shortage_export_share": 20,
    "works_plan": {
      "from_year": 2034,
      "shortage_share": 60,
      "fulfilled_share": 95,
      "housing_priority": 95
    }
  }
}
```

* Each December, add up unfilled household credit orders at opening prices. The test uses a one-dollar numerical tolerance across the country. Any larger shortage offers 20% of remaining expansion funds to export lines, otherwise 40%. This leaves more capital for domestic suppliers and plant when households face shortages. Unused offers return to domestic investment. The shares apply after committed projects, renewal, qualification and automation.
* The original works shares apply through 2033. From 2034 the share available to named works after supplier tooling is 60% when orders are short and 95% when they clear. Housing has 95% priority after repairs, subject to requests and construction limits. Uncommitted funds go to productive plant. The next year can reverse the switch. Read `export_share_pct`, `works_share_pct` and `housing_priority_pct` alongside actual `export_capital_bn`, `tooling_bn` and `programmes_bn`.
* With `net_priority`, [export projects](iraq/life/trade.py) request only forecast demand beyond installed capacity and projects already in the queue. A new sale must cover imported inputs, ongoing support, acquisition, service and payment terms at the observed collection rate. Projects compete on the remaining foreign earnings per dollar of capital. The best positive proposals receive funding first. The score assumes a new customer uses the incremental unit. It is a ranking estimate before domestic wages, taxes and upkeep. Check `net_fx_per_capital`, `requested_bn`, `investment_bn` and later `commissioned_bn` in `trade.csv`. Only actual collected sales enter receipts.
* `kit` raises the minimum imported share of investment from 23% to 40%. `service` raises after-sales support from 130% to 200% of the model package. Firms pay its fixed and variable charges even when buyer response disappoints. These alternatives retain the existing market size, competition and operating constraints. The investment schedule never draws foreign currency from digital IQD.

## What counts as freedom from paid work?

The model starts with a $2,000 annual basket per person. It applies programme bill changes once, deducts estimated usable services and adds a protected 20,000 IQD per month for choice. Each month the independence test sets earnings, voluntary distributions, savings drawdowns, back pay and borrowing to zero. Existing pension and transfer receipts enter the actual wallet but are excluded from the universal claim. A positive actual spending margin can coexist with an unmet guarantee.

The fixed-order comparison requests 100,000 IQD for every resident, including children. The model assigns 5% of residents from the middle group to a care or disability example costing an additional 25,000 IQD per month. Both values are invented sensitivities. No supplement is assumed by default. If one is specified, an underfunded month prorates credits against the combined entitlement. Nobody has to report employment or activity attendance to qualify.

Select **Order the cost of living** or use `{"policy":{"monthly_iqd":null}}` to replace that number with the monthly cost of the basket after estimated services, including care at current prices and the personal choice allowance. The order precedes discounts on ordinary food purchases. The care component is already included, so the separate care supplement applies only to fixed amounts. This is a demand test. It assumes households want the full order in addition to ordinary purchases at the existing category shares. Actual households could instead substitute among purchases or save their other income. The independence test compares the credit with the remaining bill each month. It does not remove paid employment from the wider economy.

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

## International equipment credit

The [two monthly statements](FOREIGN_EXCHANGE.md) reconcile domestic uses and foreign earnings separately. The optional construction programme has its own machinery, installation and debt schedule. A draw changes foreign cash and external liabilities. Principal and interest use cash. These financial flows stay outside GDP, domestic issue, programme taxes and investment income. In the foreign account, add `net_financing_m` to the trade balance and deduct `foreign_returns_m` before rolling opening cash forward.

## Reproduce the main comparison

Run `python3 -B national --economy --out national/output/current` for [Shared prosperity](iraq/life/prosperity.json). Add `--terms national/iraq/life/productivity.json` to isolate [national automation and services](PRODUCTIVITY.md). Add `--terms national/iraq/life/transition.json` for the 100,000 IQD example. For the cost-of-living case, save `{"policy":{"monthly_iqd":null}}` in a terms file, add `--terms FILE` and use a different output directory. The earlier revenue rule uses `{"policy":{"issue_mode":"treasury"}}`.

In `uses.csv`, `resident_order_bn` equals `issued_for_delivery_bn + unavailable_bn`. At opening prices the quantities are `real_delivery_bn` and `real_shortage_bn`. Reconcile the issue with the household statements, supplier postings and `programme_monthly.csv`. The full publication includes `household_orders.csv` for all 780 paths. The audit reconstructs each monthly purchase from the category shares, quote and ready supply. It also checks how paid tooling changes next year’s production mix.

### What changes the result?

The comparison below keeps births falling 1% annually. Payment and purchasing power are monthly IQD per person. The price change is cumulative from the opening retail index to the end of 2050.

| 2050 rule | Payment | At opening prices | Retail price change | Outstanding trillion IQD | Living costs covered |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100,000 IQD orders | 100,000 | 76,186 | +30.02% | 991.93 | 41.67% |
| Orders for the cost of living | 173,836 | 126,265 | +37.68% | 1,187.26 | 63.88% |
| Exclude new sales from investment plans | 99,939 | 79,734 | +24.30% | 985.85 | 43.32% |
| Same rules with no price response | 89,231 | 89,231 | 0% | 478.19 | 47.80% |
| No supplier redemption | 100,000 | 76,186 | +30.02% | 1,097.01 | 41.67% |
| Additional purchases from savings | 98,763 | 71,736 | +37.68% | 716.08 | 39.64% |
| Withdrawals with 25% of spare supply available | 23,238 | 19,628 | +17.82% | 1.45 | 17.28% |
| Earlier fixed-price production rule | 48,248 | 48,248 | 0% | 254.43 | 30.44% |
| Treasury comparison | 10,554 | 10,554 | 0% | 0 | 14.48% |

**How much can residents buy?** The fixed-order comparison meets the full 100,000 IQD order every month from 2047. In 2050 households buy $215.33bn from all sources at 2024 prices. The cost-of-living case reaches $245.09bn. It still lacks $49.12bn of real deliveries, including $9.50bn in culture, outings, sports and eating out, and $7.56bn in housing services and regular repairs. Categories follow the assumed order shares. They do not identify individual deprivation.

**What happens to the new money?** In 2050 the fixed-order comparison issues 77.39 trillion IQD. Public surplus retires 23.16 trillion and suppliers return 7.60 trillion. Of the 991.93 trillion outstanding, household groups hold 90.03 trillion and other holders account for 901.90 trillion. Historical unpaid claims of 234.03 trillion are separate. The model cannot tell how quickly the non-household balances might be spent.

**Does higher investment improve living conditions?** In 2050 additional resident sales support $28.15bn of investment including $6.48bn of machinery imports. Compared with excluding these sales from investment plans, domestic capacity reaches $483.67bn instead of $469.43bn. But more intensive plant use raises the simulated retail quote and real purchases per person fall from $3,430 to $3,339. This is a reason to test what the added plant produces and how it affects household prices. The retail equation and investment shares are illustrative.

**What happens when savings are spent?** In `{"policy":{"savings_from":2040,"savings_rate":0.02}}`, residents offer 2% of available opening savings monthly after ordinary needs. In 2050 they spend 45.65 trillion IQD of those funds. Real purchases per person rise to $3,682 while coverage without savings declines to 39.64%. The joint stress adds `"ready_share":0.25`. The earlier replay uses `{"policy":{"monetary_rule":"fixed"}}`, with half of spare capacity available, fixed prices, no holder attribution and only public retirement.

To change preferences, set `policy.order_mix` to ten percentages totalling 100 in the household order of [the design file](iraq/life/data/design.json). The mix moves from the opening shares to these 2050 targets. Compare `real_shortage_bn`, `targeted_tooling_bn` and `next_supply_share`. Paid tooling addresses real shortages. A nominal price increase alone does not warrant more tooling.

### Why the supplied run differs

The supplied patch on revision `5ef99e3` first met the full claim throughout 2044. We reproduced its [annual summary](reference/production_iqd_5ef99e3.csv) and the 2050 result of 100,000 IQD per month, 51.97% cost coverage and 1,045.01 trillion IQD outstanding. Revision `4c1fee5` integrated the patch with household and industrial changes. The fixed replay preserves its production result. The main comparison also changes price formation, readiness, retirement and investment after delivery. It retains the later household spending, ownership, payroll and equipment rules. Ordinary purchases and capital orders draw on supply before the new orders clear. The matched Treasury comparison also includes those changes. All versions settle the initial purchase on delivery.

### Who would have to close the gaps?

| Finding in the simulation | Proposed response and evidence required |
| --- | --- |
| The first missed instalment occurs in January 2027. The cost-of-living case still has 87.92 trillion IQD of unfilled orders in 2050. | Before enrolment the issuer would publish a delivery schedule and a separate register of outstanding entitlements. Existing support would continue until replacement credits and services reach the same households. |
| In 2050 the higher collection case still pays only 100,000 IQD per month against 270,754 IQD needed on average. | Treasury and independent auditors would test levies against actual firm cash after payroll and renewal. The service purchaser would seek lower delivered costs and publish any remaining unmet need each month. |
| The 2050 strict rule blocks about $11.13bn of orders. | Procurement agencies would list each blocked essential, supplier, delivered quantity, alternative and expiry before any restriction. They would have to fund exceptions explicitly. The simulation lacks the invoice evidence to authorise restrictions. |
| Joint access remains unknown throughout 2027–2050. | Local providers would record waiting time, accessibility, availability and remedies against the same households. An independent appeals office would handle denials, including lost devices and guardian disputes. Publish aggregate results without purchase histories. |

The proposed resident trust would publish operating costs, maintenance, renewal deposits, liabilities, realised distributions and conflicts of interest every year. Residents would keep their interest through job loss or refusal. Essential roles require paid, qualified cover. An inability to staff a service must appear as a missed delivery. No household would have to volunteer or disclose its use of free time to retain its claim.
