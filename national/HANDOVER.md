# How Iraq can protect income while paid hours fall

[National timeline](../docs/iraq-worker-transition.html) · [25 national runs](../docs/data/iraq-worker-cases.csv) · [Every month](../docs/data/iraq-worker-monthly.csv) · [Annual funding and FX](../docs/data/iraq-worker-annual.csv) · [Governorate totals](../docs/data/iraq-worker-regions.csv)

**The transition still requires insurance in December 2050.** The managed run pays $3.542bn equivalent that month. Even counting variable dividends toward the taper leaves $2.917bn due. Financial coverage of the basic order and the end of wage protection answer different questions.

The [settlement](SETTLEMENT.md) covers the entire model population, payroll and all 18 areas in the input geography for 288 months. It uses no sample weights or extrapolation from selected workers. No personal histories, independent buyer orders or course records are included in the public run. The accounts cannot establish individual eligibility or an achievable national funding commitment.

## What reaches residents

| December 2050 | IQD per person | Treatment |
| --- | ---: | --- |
| Basic order | 251,691 | Equal from the outset, settled against domestic delivery. Separately eligible care costs have their own account. |
| Cash dividend | 558,876 | Equal across residents. Paid from November operating surplus already reserved. |
| Combined | 810,568 | The sum uses unrounded inputs. Only the basic order and usable services count toward financial coverage. |

Optional family purchases settle against their own deliveries. Their full value is recorded in `elective_m`. They never generate a second dividend credit. The 97.1% net saving of hours in this month measures time released. It has no multiplier in the payout rule. For example, the model pays a dividend in June 2027 with zero net hours saved.

The [monthly engine](iraq/life/settlement.py) starts with operating cash after settled wages, taxes, imported inputs, selling costs, operations, investment and loan service. It excludes financing inflows, deducts existing owner claims, foreign programme costs, employer contributions, worker rights, training fees, FX purchases and uncovered replacement requirements. Unpaid worker claims, current private payroll gaps or overdue equipment interest suspend optional distributions. A prior claim already reserved cannot be spent again.

The model reserves the existing resident share of positive net cash, **14% in this run**, for the following month. In December the model has $290.667bn operating cash, $37.035bn owner claims and $32.760bn other deductions. That leaves $220.871bn, of which $30.922bn is reserved for January 2051 outside the simulation. The reader separates the previous payment from this new liability. Releases of older retained balances and other ownership income appear in the broader wallet accounts. They do not enter this dividend. The calculation verifies model cash flows. No external audit of productive profits exists.

## How the insurance fund works

1. Protect previously funded private hours lost involuntarily to automation. Exclude unfilled roles and voluntary reductions. Index the previous earnings loss by prices. Reassignment reduces exposure. Public wages and pensions stay in their own Treasury and arrears ledgers.
2. Apply the replacement fraction and deduct the tapered improvement in real basic provision and usable services since displacement. Preserve any remaining basic gap up to the lost earnings. The default protects earnings independently of a spouse, pensions or savings. `count_dividend` is an explicit sensitivity. Support can resume after a deterioration. There is no expiry date.
3. After senior contractual rights, assess the consolidated private employers for unpaid claims plus current claims plus the desired reserve, less opening reserves. The managed reserve target is one cycle at the current monthly claim rate. Collect the specified fraction up to available employer liquidity after commitments. Record the uncollected amount. Reassess net needs next month to avoid billing the same deficit twice.
4. Pay prior arrears before new claims. Within each priority, linked claims receive the same funded fraction as the national balance. Carry unpaid claims. The fund has no implicit Treasury rescue, borrowing or new issue. Opening reserve plus contributions equals payouts plus closing reserve. An actual mutual would require contribution enforcement, employer-level solvency records, independent claims adjudication and appeal rights.

| Full-country rule | 2027–50 payments, $bn equivalent | December 2050 due, $bn | Interpretation |
| --- | ---: | ---: | --- |
| Managed | 1,803.18 | 3.54 | All modelled claims paid. Closing reserve $3.54bn. |
| Count cash dividends in the taper | 1,735.46 | 2.92 | More risk passes to residents if the return falls. |
| Replace 80% of lost wages | 1,468.90 | 2.90 | Earnings insurance falls. The basic entitlement stays equal. |
| No voluntary transfers | 2,085.49 | 8.50 | More earnings remain protected. |
| No contributions collected | 0 | 4.43 | Accumulated unpaid claims reach $1,902.36bn. |

The managed case collects $1,806.73bn equivalent and pays $1,803.18bn. The food-processing ledger can attribute $69.23bn of contributions to its specific savings after checkout rebates and replacement. Other available producer cash funds the balance. This assumes pooling across firms. It cannot prove that each employer can pay. The annual sum of employer contributions and the annual sum of household payments differ as the reserve changes.

## Population and access

The handover uses the [UN World Population Prospects 2024](https://population.un.org/wpp/) medium path at three anchors. The starting point remains the model’s 2026 opening of 47.816m, with census age shares. Straight lines interpolate the population and rounded age shares separately. Construction planning beyond 2050 extends the last slope. The simulation leaves births, deaths and migration blank for these paths because totals do not identify flows.

| Projection year and source | Residents | Under 15 | 65 and older |
| --- | ---: | ---: | ---: |
| [2030](https://www.populationpyramid.net/iraq/2030/) | 51,937,208 | 32.9% | 4.0% |
| [2040](https://www.populationpyramid.net/iraq/2040/) | 62,223,211 | 30.1% | 5.7% |
| [2050](https://www.populationpyramid.net/iraq/2050/) | 71,928,750 | 27.4% | 7.4% |

The `iraq2050` sensitivity replaces only the last population total with the [Ministry of Planning and UNFPA medium projection](https://iraq.unfpa.org/en/news/ministry-planning-and-unfpa-launch-node4-depth-studies-iraqs-2entity24-census-drive-evidence) of 73.77m. Keeping the other anchors and shares is a modelling choice. The Basket first reference retains `fall1` at 64.49m. The [decline stress](../docs/iraq-calibration.md) reaches 46.00m. Compare total provision with per-person results and the mean household amount. Age allocations follow equal entitlements. The reader also shows household statement populations, total spending nationwide and purchases per person within each existing account category. Individual use and within-household distribution remain unknown.

The default national household order clears the financial test every month. Housing falls short in 13 years. Estimated public care covers 15.58% in 2050. Regional population follows fixed census shares. Without local evidence, a financial pass leaves physical access **unverified**. Set `local` by governorate or Iraq with `price`, `access`, `wait_days`, `agreed_days` and `quality`. Late or failed service loses its value. Missing basic goods fail the coverage test even with a positive dividend. Regional exposure to job loss is still a population-based estimate.

## Private records and two currencies

The 2024 national FX inputs use World Bank World Development Indicators for Iraq. [Personal remittances received](https://data.worldbank.org/indicator/BX.TRF.PWKR.CD.DT?locations=IQ) totalled [$696.3 million](https://www.analyzeit.si/data/iraq/personal-remittances-received-current-usd). That already includes [$631.8 million](https://statisticsoftheworld.com/series/WB.L.WDI.BX.TRF.PWKR.CD.A/iraq) of [personal transfers](https://data.worldbank.org/indicator/BX.TRF.PWKR.CD?locations=IQ). Following the [series definition](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/BX.TRF.PWKR.CD.DT), the $64.5 million difference serves as the employee-compensation proxy. Receipts can include transfers in kind. Treating the full amount as available currency and holding 2024 receipts constant over the simulation are assumptions.

The managed case starts with no recorded private deposits. With no holder instructions or recorded spending, it accumulates $16.7112bn in private FX. This is a mechanical balance. To supply annual alternatives use `receipts_by_year` with year strings and `wages_m`, `remittances_m` and a `source`. The engine spreads receipts evenly over the year, applying `fx_factor`. No residual FX is sold by population share.

An elected sale uses the holder’s available dollars after spending. Dealer liquidity limits settlement proportionally. Only the filled amount is debited, credited once to that resident in IQD at the displayed rate and added to national FX. Unfilled dollars stay private. Export receipts separately cover imported inputs and selling costs. Net proceeds attributed to existing local payroll cannot create another export or a second IQD issue. Holding IQD gives no claim to automatic reverse exchange.

### Reconcile individual records without extrapolation

The [private register](iraq/life/register.py) reconciles one entry at a time within the full national calculation. Keep source material and re-identification keys outside Git. Use pseudonyms in a private copy of the terms and a private output directory. **The saved terms and linked CSV contain submitted data.** The published reader and tables use empty registers.

| Input under `policy.handover` | Required fields and checks |
| --- | --- |
| `register` | Array of unique `resident_id`, `area`, household `group`, `opening_iqd`, `opening_usd` and contiguous `months`. A nonzero opening USD deposit must start in January 2027. |
| Monthly payroll | `month` as YYYY-MM, unique `source`, `employer`, `task`, `hours`, `earnings_iqd`, `choice`, `notice` and `appeal`. Job fields can be null without work. Record a notice reference before the loss. |
| Decision | `unchanged`, `voluntary`, `reduced`, `displaced`, `transferred` or `learning`. The latter four require a prior paid role and notice. A review moves from `none` to `filed`, then `upheld` or `denied`. A label alone cannot change the award. Correct source records and replay an adjudicated change. |
| Training | The month records `provider` or null and boolean `completed`. Each `providers` contract gives `provider`, `month`, `places` and `cost_iqd` per occupied place. The employer pays the provider separately. Missing capacity or cash rejects the claim. |
| Wallet | Record `foreign_wage_usd`, `remittance_usd`, `spent_usd`, `sale_usd` and `spent_iqd` in individual currency units. Ordinary spending precedes end-of-month insurance and conversions. The basic order settles directly. |

The linked calculation checks private payroll, hours, wage loss, household spending, opening and closing balances, area populations and national FX totals. Its claim replaces the same fraction of the national loss estimate. The remainder stays unassigned to individuals. Anonymous insurance follows wage shares. Linked credits go to the recorded household account. Earlier records can end only with outstanding arrears and pending reviews resolved. `programme_linked_residents.csv` appears only with linked records. Its income history covers private pay, the equal order, the net dividend, insurance and FX. Public pay, pensions and other household assets are still aggregate. No household means test is inferred.

## What happens without documented customers

The national managed case still uses assumed buyer pools. With `policy.documented_orders=[]`, the engine withdraws new catalogue bids and orders. It stops in January 2050 with a **$726.482m protected input shortfall**. The [evidence rules](FIELDWORK.md) trace qualified orders to a buyer, supplier, annual production line, competing offer, market file and paid trial and repeat receipts. They constrain orders to remaining physical resources and actual collections to the simulation’s ability to supply them. Independent checks of the records and access terms remain necessary.

## Reproduce the whole country

```sh
python3 -B national --handover --out iraq-transition
python3 -B national --economy --terms iraq-transition/terms.json --out iraq-replay
python3 -B national --handover --population iraq2050
python3 -B scripts/field_checks.py --handover
python3 -B scripts/worker_transition.py --check
```

The [generator](../scripts/worker_transition.py) runs 25 scenarios. Two stop before completion. The annual table includes the 23 completed runs. The reader uses the managed case. The four monthly ledgers are `worker_roles`, `resident_provision`, `transition_support` and `personal_fx`. Join by year and month to `regional_provision` and the detailed settlement. Single-case files use the `programme_` prefix. The full build also publishes `handover_monthly.csv`, `handover_fx.csv`, `handover_terms.json` and `handover.html`. Monetary fields ending in `_m` are millions of model dollars unless IQD or a population unit is explicit. The display rate is 1,300 IQD per dollar. No operational payment system is connected.
