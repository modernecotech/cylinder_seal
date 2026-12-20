# How can Iraq pay for imported machinery before factories open?

An Iraqi household can buy locally supplied food, care or software with digital IQD. An Iraqi manufacturer ordering foreign machinery needs foreign currency. When several factories order equipment together, the payments can arrive years before the new plants supply local customers or help earn export receipts.

The [monthly settlement](iraq/life/settlement.py) now produces separate domestic and foreign statements. The [construction and credit model](iraq/life/external.py) tests whether an international buyer credit can cover this timing gap. The experiment leaves ordinary household entitlements independent of employment, export sales and borrowing.

For the [no-new-sales stress test](FX_CONTINUITY.md), follow the separate monthly ledger through the oil phase-out. It shows when equipment debt is repaid, how much FX remains for orders and how earlier saving affects housing and household use.

## Follow the Shared prosperity case

The [front page](../NATIONAL_RECORD.md#annual-fx-cash-flow) reconciles every year from 2027 to 2050. The [monthly FX ledger](../docs/data/iraq-fx-monthly.csv) uses millions of 2024 US dollars for monetary amounts. Join its year and month to the [domestic ledger](../docs/data/iraq-domestic-monthly.csv) in millions of IQD. The [annual account](../docs/data/iraq-domestic-and-fx.csv) distinguishes annual flows in billions of dollars from closing balances and the minimum monthly FX balance.

Shared prosperity borrows $39.91bn, pays $8.73bn of interest and clears the last principal in December 2040. The [loan schedule](../NATIONAL_RECORD.md#loan-repayments-and-cash-after-debt) distinguishes available cash from cash less principal. At year-end 2031 these stand at $23.06bn and −$16.57bn respectively. Only the actual monthly payment is due that month.

The [financing data](../docs/data/iraq-credit.csv) contain two groups. The last seven rows use Shared prosperity with domestic suppliers. They vary the credit terms or oil price with procurement held constant. The other rows reproduce the earlier imported equipment comparison below. Run `python3 -B scripts/render_readme.py --check` to reconcile the ledgers and verify the generated tables, figures and CSVs against new simulations.

## Bringing the same factory bids forward

The [early schedule](../INVESTMENT_PLAN.md#front-loading-the-transition) also changes the timing of other investment, the mix of goods and service bids and the import cover used for borrowing. Compare the [288 monthly foreign statements](../docs/data/iraq-early-fx-monthly.csv) with the matching [domestic statements](../docs/data/iraq-early-domestic-monthly.csv). The annual [investment timing tests](../docs/data/iraq-timing.csv) include changes to factory dates alone and to the credit trigger alone.

The early schedule draws $72.43bn on the same $100bn line and pays $15.94bn in interest. At the end of 2031 it holds $28.08bn in foreign cash against $62.57bn of outstanding principal. Cash less principal is −$34.49bn. A larger bank balance can therefore accompany a larger net debt position. The [annual schedule](../docs/iraq-industrial-plan.md#earlier-schedule-in-the-accounts) tracks payments until the final cohort repays in 2040.

## Earlier construction and loan comparison

Open **Imports & credit** in the national reader. Set the population to births falling by 1% annually. Select **Test bridge credit** and move the year from 2027 to 2033. This selects the earlier financing comparison shown below. The reader opens on [Basket first](../docs/transition-income.md). [Shared prosperity](iraq/life/prosperity.json) is the reference with earlier orders and shared producer earnings. [Iraqi suppliers with credit](SOURCING.md) retains the earlier schedule.

Each construction comparison requests $50bn in real additional production lines annually from 2027 through 2031. The illustrative imported equipment share is 85%. Iraqi installation takes the remaining 15%. The example credit line is $100bn over the entire programme. It charges 4% annual real interest on outstanding principal. The examples below vary only the stated terms. All dollar values use constant 2024 prices.

| Scenario | Orders paid, $bn | Credit drawn, $bn | Interest paid, $bn | Lowest month-end FX, $bn | Months at zero | Unfilled imports, $bn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Available FX only | 217.62 | 0 | 0 | 0 | 33 | 61.16 |
| Draw only at a cash shortfall | 246.59 | 24.89 | 5.44 | 0 | 36 | 49.13 |
| Draw with six months of import needs in view | 246.59 | 64.51 | 14.16 | 0.046 | 0 | 0 |
| Draw with twelve months in view | 250.00 | 98.51 | 21.83 | 7.77 | 0 | 0 |
| Six months, four years to commission | 246.59 | 45.28 | 13.51 | 14.35 | 0 | 0 |
| Six months, 9% annual interest | 246.59 | 65.26 | 32.22 | 0 | 13 | 8.72 |
| Oil price down 20% from 2030, available FX only | 183.14 | 0 | 0 | 0 | 53 | 126.02 |
| Same oil shock with six months in view | 246.59 | 79.56 | 17.46 | 0 | 36 | 71.36 |
| Same oil shock with twelve months in view | 250.00 | 100.00 | 22.28 | 0 | 34 | 76.27 |

Credit and interest are cumulative through 2050. Unfilled imports include machinery. They measure rejected orders at the time of ordering, so repeated requests can reappear. Ordinary household and service imports receive priority and show no gaps on these nine paths. A month at zero measures cash exposure even if essential orders cleared that month.

**The six-month example comes close to running out.** Its lowest cash balance is about $46 million in 2033. It avoids a zero month-end balance on eight of ten population paths under the reference oil price. Twelve months avoids zero on all ten, with higher borrowing and interest. Neither approach prevents depletion under the lower oil price on any population path. More credit can also accelerate new demand for imports and increase the service bill. Compare the two oil-shock rows before selecting a funding rule.

The earlier investment plan remains visible to measure the domestic trade-off. In 2027, household purchases fall from $133.98bn under that plan to $126.32bn in the six-month example as installation competes for capacity. By 2050 they reach $757.29bn compared with $720.10bn under the earlier plan and $754.32bn under the same construction orders financed from available FX alone.

## How an order becomes productive

1. Each month the model collects current export payments. Uncollected sales cannot fund an import. It pays foreign production costs, outstanding operating commitments and ordinary household imports before the special orders.
2. The producer sector services earlier foreign borrowing from available liquidity up to collected export earnings after direct foreign costs. Interest accrues on opening principal each month, including during construction. It is paid before principal. Any unpaid interest is carried separately without compounding. Missed principal stays within outstanding debt.
3. The [order schedule](iraq/life/hybrid.json) spreads the year's requested invoices across twelve months. Installation can displace discretionary investment. The model releases the associated machinery invoice and preserves funded renewal. The special order must fit available local capacity and the producer's cash contribution. Import restrictions still apply.
4. The optional draw considers the current month's protected imports, ordinary household import demand and service import orders multiplied by the selected number of months. It draws only against the part of an actual imported equipment invoice that would use this amount or exceed available FX. All reserves remain spendable. No new borrowing pays wages, resident credits, interest or principal. Repaying a loan leaves the unused commitment unchanged.
5. The paid order joins construction in progress. January of the order year plus the construction lag brings the cohort into service. The model adds plant using the existing capital-to-output ratio and qualifies the tooling share to replace imported supply. These are overlapping measures of capacity and qualification. Actual delivery still depends on customers, staffing, maintenance, electricity and water. Export projects retain the [existing buyer and investment model](PRODUCTIVITY.md). The factory order earns no automatic foreign sale.
6. Equal monthly principal instalments start in the cohort's opening year and run for eight years in the example. The first credit is drawn in 2029, principal begins in 2031 and the last payment clears in 2040. Credit outstanding after an earlier simulation end stays visible. When exports fail, scheduled service can remain overdue. The model assumes the lender honours the agreed line even during arrears.

## Read the two statements

For example, the six-month case opens 2031 with $23.52bn of foreign cash. Crude and other exports bring in $104.32bn after foreign costs. Household imports, public services, operating inputs and capital require $150.44bn. The construction facility supplies $41.98bn and debt service uses about $2.00bn. The year closes with $17.37bn in cash and $64.16bn in outstanding principal. Rounding can affect displayed sums.

| Statement | Reconciliation |
| --- | --- |
| Domestic uses | Local household and public consumption plus local capital formation, less imported operating inputs, gives the domestic contribution to GDP. |
| Export earnings | Collected crude and other exports less their imported inputs, oil costs and selling fees gives the export contribution to GDP. The two contributions sum to real GDP. |
| Foreign cash | Opening FX plus net export earnings and credit drawn, less non-export imports, foreign owner payments, interest and principal, gives closing FX. |
| Foreign liabilities | Opening principal plus draws less principal paid gives closing principal. Cash net of bridge liabilities also deducts unpaid interest. This measure covers only the new facility. |
| Digital IQD | New issue and retirement follow the [delivery and circulation rules](SETTLEMENT.md). The model uses 1,300 IQD per dollar to compare accounts. A domestic credit cannot pay a foreign supplier. |

The split is an accounting allocation in an aggregate simulation. Both statements use the same producers. The project does not segregate legal entities or model an exchange market. It assumes a consolidated foreign cash pool, uniform monthly export collections within each year, an agreed interest rate, a fixed commissioning calendar and national repayment capacity. Export proceeds cannot yet be attributed to an individual financed factory. No country rating, lender offer, engineer's schedule, future customer or refinancing commitment has been verified.

## Reproduce the comparison

Run from the project root with fresh export directories. The first command reproduces the Shared prosperity cash flows above. The second tests the earlier import-led programme. The next two run the [Basket first reference](../docs/data/transition-terms.json) and [managed handover](HANDOVER.md). Their standby facilities and draw rules differ.

<!-- begin case-credit -->

| Case | Facility, $bn | Cover, months | Drawn, $bn | Principal paid, $bn | Interest paid, $bn | Debt left, $bn | Last principal payment |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Basket first | 150 | 10 | 150.00 | 150.00 | 32.81 | 0.00 | 2040 |
| Managed handover | 212.5 | 10 | 172.44 | 172.44 | 37.85 | 0.00 | 2040 |
| Shared prosperity | 100 | 6 | 39.91 | 39.91 | 8.73 | 0.00 | 2040 |

<!-- end case-credit -->

Flows cover 2027–2050 in constant 2024 dollars. Debt left is the closing balance in December 2050. Each facility is a scenario assumption. Only the amount actually borrowed enters the FX ledger.

```sh
python3 -B national --economy --terms national/iraq/life/prosperity.json --out national/output/shared-credit
python3 -B national --economy --terms national/iraq/life/hybrid.json --out national/output/credit-run
python3 -B national --economy --out national/output/basket-credit
python3 -B national --handover --out national/output/managed-credit
python3 -B national --jobs 6
python3 -B national --audit
```

Use `programme_domestic_account.csv` for millions of IQD at 2024 prices and separately marked nominal issue and retirement. Use `programme_foreign_account.csv` for constant USD millions. Join by year and month. `programme_transactions.csv` records counterparties. `national.csv` records annual construction, commissioning, arrears and foreign balances in billions of dollars. The cross-scenario files are `domestic.csv` and `settlements.csv`. Match population, experiment, year and month where applicable.

Edit `policy.industry` in the selected terms. Change `orders_bn` for the annual capital sequence, `import_share` for equipment content, `build_years` for construction time, `line_bn` for the lifetime commitment, `rate` for annual interest, `term` for amortisation years and `cover_months` for the borrowing decision. Setting `line_bn` to zero keeps the construction programme. Removing `industry` restores the original automation comparison.
