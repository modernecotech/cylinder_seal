# A national month in Iraq

The [combined proposal](../docs/combined-institutional-proposal.md) would protect housing, care, learning and other essentials, pay residents in ordinary digital IQD, and distribute any realised ownership surplus separately. [The family example](../README.md) explains what a payment would buy. The simulation asks how much of that promise survives a funding or supply failure.

The [settlement](iraq/life/settlement.py) and [resident accounts](iraq/life/households.py) are illustrative. They have no connection to real accounts. All monetary assumptions below are scenario inputs. The economy uses constant 2024 US dollars, expressed in billions in the annual planning tables and millions in the monthly accounts. One model dollar equals 1,300 IQD, the [opening conversion](inputs/anchors.json). The fixed conversion treats mixed-year programme inputs as 2024 equivalents for this exercise. It is an assumption about relative prices. The reader’s 4% inflation option changes only the presentation.

## What one month settles

1. **Open the stocks.** Carry foreign currency, public debt, unpaid bills, bank liquidity, oil and tax payables, firm cash and resident balances forward. Start with the selected trade buffer ($40bn by default), no pending oil remittance and the existing programme’s debt and credit stocks. The 2026 opening is a reference year. The first new payment is due in January 2027. Each household group retains its own savings even as weights change.
2. **Sell and collect.** Apply the oil path, price and volume factors once. Crude sales enter the foreign account on collection. Export costs take 8%. Set aside 95% of the remaining cash for the Treasury, payable next month. The producer keeps the rest. Thus December 2049 sales can produce a January 2050 Treasury receipt even when all 2050 sales are zero. A 2027 stop generates no remittances. Use `remittance_lag: 0` in the policy object for immediate payment. Only changes in physical oil volume affect linked power.
3. **Fund existing commitments.** The scenario withholds 15% of local household sales for next month. It collects 35% of positive non-oil export proceeds after imported inputs, sales costs and the export upkeep provision, plus the programme’s own tax. These replace the independent study's baseline tax and other receipts. They are hypothetical turnover and export levies, with no claim to describe Iraq’s tax code. Existing pensions, transfers, salaries, service contracts and interest remain due. The programme bid cap uses expected net oil proceeds and the last observed taxes after these commitments and prior arrears. Only accepted orders and their training, overlap, protection and service contracts are charged. Unused programme authority remains unspent. The reference investment amount caps service expansion. It is not a second source of funding.
4. **Credit residents.** Income credits can use collected receipts remaining after current commitments and old public bills. They cannot draw on loans, the contingency reserve or the trust dividend. Earlier unpaid income claims have a separate balance. Catch-up payments enter wallets but cannot repair past failures. The shared [Treasury function](finance.py) bounds bank lending for existing obligations. Contracted programme costs settle first. In distress the remaining cash pays interest, services, pensions, transfers and salaries in that order, followed by old bills. This priority is a modelling decision. The statement records unpaid bills even if the lender still has funds.
5. **Match orders.** The [existing programme](ENGINE.md) dispatches power and water and applies labour, training, replacement and equipment constraints. For producers without metering, average monthly electricity fulfilment capped by process-water availability limits domestic and export throughput. Customers compete for commissioned factory space. Uncollected export deliveries use inputs and generate no spendable receipts. The model suspends loss-making shipments when working cash or FX is exhausted. It treats programme export contracts separately from the broader product catalogue and treats the two order books as disjoint.
6. **Spend and build.** Private wage offers use 32% of the previous month’s local sales and 25% of net catalogue export receipts, adjusted for programme employment and automation, capped by producer cash. Wallets can spend only available balances. Deliver accepted household orders before additional investment. Production inputs, programme machines, equipment and service inputs receive priority in FX settlement. Further investment requires retained cash, domestic room, currency and space under the investment ceiling. Domestic building payments return to the consolidated producer as construction revenue. Foreign payments reduce reserves. Unused foreign balances carry forward. No automatic import order spends surplus FX.
7. **Settle the optional [venture pilots](VENTURES.md).** In December, teams can use spare capacity after existing orders. Only new collections after displaced business add to exports. Paid design work enters investment once. Trials and research consume capacity even when they earn nothing. Accrued tax and creator shares settle the following month.
8. **Close the year.** The monthly totals determine household and public use, GDP, imports, investment and closing stocks. Programme capital already tracked by vintage is taken out before allocating other capital to renewal, qualification, automation, export plants and domestic works. Construction lead times, expiry and repair still apply. An approved input processor can reduce its customer’s actual invoice before close. Savings reduce outgoing payments. They create no new deposit. The [audit](iraq/audit.py) reconstructs balances from postings and statements and checks the CSVs independently.

## What counts as freedom from paid work?

The model starts with a $2,000 annual basket per person. It applies programme bill changes once, deducts estimated usable services and adds a protected 20,000 IQD per month for choice. Each month the independence test sets earnings, voluntary distributions, savings drawdowns, back pay and borrowing to zero. Existing pension and transfer receipts enter the actual wallet but are excluded from the universal claim. A positive actual spending margin can coexist with an unmet guarantee.

The basic claim is 100,000 IQD for every resident, including children. The model assigns 5% of residents from the middle group to a care or disability example costing an additional 25,000 IQD per month. Both values are invented sensitivities. No supplement is assumed by default. If one is specified, an underfunded month prorates credits against the combined entitlement. Nobody has to report employment or activity attendance to qualify.

* `guarantee_iqd` is average monthly current-year credit. `required_iqd` is average remaining cost. `reliable_iqd` is the lowest monthly non-oil headroom after commitments in that year. It cannot guarantee next year's funding.
* `covered` is the value of usable services plus current guaranteed credits capped at each group’s remaining monthly requirement, divided by total basket and choice value. Variable distributions enter actual cash only. The older programme’s coverage measure used a different denominator and counted dividends.
* `cash_failed_people` and `cash_failed_households` count each group once if it falls short in any month. Household equivalents use the national mean size. For the remainder, joint access is unknown. The upper bound on complete access is the remainder and the lower bound is zero. No individual passes on the basis of a paid provider bill.
* Service value uses staffing, imported inputs, essential power, water and connection assumptions. Activity requests split into paid visits, a capacity queue and unfunded places. These are monthly or annual value and slot screens. Regional population and payment totals allocate national results by census share. They do not establish local prices, enforceable housing rights, wait times, care quality or personal control of an account.
* Residents have a non-transferable claim on the selected share of active programme assets, 100% in the opening comparison. A positive distribution requires operator cash after costs, tax, renewal, reserves and retention. The model grants no such title to all private investment. The programme grid varies the claim between 0% and 70%.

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

The [policy inputs](iraq/life/settlement.py) also permit changes to the Treasury share, tax rates, staff availability, care share, extra costs and supplement. Try `"staff": 0` to see a paid but unusable service. With `"imports": "strict"`, machinery and crude shipment costs can clear. No approved raw-material list has evidence yet. Unclassified imported inputs, household goods, licences, spares and service dependencies are blocked. The strict case conservatively shuts affected operations. The transition allows funded purchases. This is an aggregate stress test. It cannot certify the origin or eligibility of a shipment. Spare-parts availability uses a $3bn resources threshold, with no part-level inventories. Unserved demand and unfilled foreign orders remain visible.

The economy still quotes construction, trade orders, technology and programme capacity annually. It settles them over twelve months. Detailed producer wages, prices, regional household needs, qualification of each foreign invoice, resilience during outages, displacement, migration between groups, offline payment retries and refund handling need further evidence or implementation. A complete system would have to demonstrate joint access through shocks and replacement cycles before making a permanent promise.

## Who would have to close the gaps?

These are proposed responsibilities for a trial. No authority or funding is assumed. The figures come from the 1% annual birth decline path at constant 2024 prices.

| Finding in the simulation | Proposed response and evidence required |
| --- | --- |
| The first missed instalment occurs in January 2027. In 2050 the entire 77.39 trillion IQD annual basic claim is unpaid. | Before enrolment the Treasury would publish a funded monthly schedule and a separate register of outstanding entitlements. Existing support would continue until replacement credits and services reach the same households. |
| In 2050 the higher collection case still pays only 2,951 IQD per month against 214,273 IQD needed on average. | Treasury and independent auditors would test levies against actual firm cash after payroll and renewal. The service purchaser would seek lower delivered costs and publish any remaining unmet need each month. |
| The 2050 strict rule blocks about $3.20bn of orders. | Procurement agencies would list each blocked essential, supplier, delivered quantity, alternative and expiry before any restriction. They would have to fund exceptions explicitly. The simulation lacks the invoice evidence to authorise restrictions. |
| Joint access remains unknown throughout 2027–2050. | Local providers would record waiting time, accessibility, availability and remedies against the same households. An independent appeals office would handle denials, including lost devices and guardian disputes. Publish aggregate results without purchase histories. |

The proposed resident trust would publish operating costs, maintenance, renewal deposits, liabilities, realised distributions and conflicts of interest every year. Residents would keep their interest through job loss or refusal. Essential roles require paid, qualified cover. An inability to staff a service must appear as a missed delivery. No household would have to volunteer or disclose its use of free time to retain its claim.
