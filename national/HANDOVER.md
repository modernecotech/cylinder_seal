# How Iraq can protect income while paid hours fall

[National timeline](../docs/iraq-worker-transition.html) · [35 national runs](../docs/data/iraq-worker-cases.csv) · [Every month](../docs/data/iraq-worker-monthly.csv) · [Annual funding and FX](../docs/data/iraq-worker-annual.csv) · [Governorate totals](../docs/data/iraq-worker-regions.csv)

**Basic orders clear from January 2027. The national supply test clears continuously from December 2038.** Estimated care hours are fully delivered from November 2037. The last national shortfall is housing. The comparison with all voluntary transfers declined reaches the same provision milestone. Access within each community remains unverified.

**Wage protection remains expensive.** With full uptake of funded job transfers, no insurance claim remains due from January 2048. By December 2050, protected pay for care staff still costs $2.753bn equivalent that month. Nobody has to take a shift to receive the basic order or services.

The [settlement](SETTLEMENT.md) covers the entire model population, payroll and all 18 areas in the input geography for 288 months. It uses no sample weights or extrapolation from selected workers. No personal histories, independent buyer orders or course records are included in the public run. The accounts cannot establish individual eligibility or an achievable national funding commitment.

## What reaches residents

| December 2050 | IQD per person | Treatment |
| --- | ---: | --- |
| Basic order | 246,384 | Equal from the outset, settled against domestic delivery. Separately eligible care costs have their own account. |
| Cash dividend | 525,691 | Equal across residents. Paid from November operating surplus already reserved. |
| Combined | 772,075 | The sum uses unrounded inputs. Only the basic order and usable services count toward financial coverage. |

Optional family purchases settle against their own deliveries. Their full value is recorded in `elective_m`. They never generate a second dividend credit. The 97.1% saving measures the change against the conventional task workload before care hiring and reassignment. Total paid work still rises from 9.74m FTE in January 2027 to 13.04m FTE in December 2050. It has no multiplier in the payout rule. For example, the model pays a dividend in June 2027 with zero net hours saved.

The [monthly engine](iraq/life/settlement.py) starts with operating cash after settled wages, taxes, imported inputs, selling costs, operations, investment and loan service. It excludes financing inflows, deducts existing owner claims, foreign programme costs, employer contributions, worker rights, training fees, FX purchases and uncovered replacement requirements. Unpaid worker claims, current private payroll gaps or overdue equipment interest suspend optional distributions. A prior claim already reserved cannot be spent again.

The model reserves the existing resident share of positive net cash, **14% in this run**, for the following month. In December the model has $270.192bn operating cash, $35.459bn owner claims and $26.979bn other deductions. That leaves $207.753bn, of which $29.085bn is reserved for January 2051 outside the simulation. The reader separates the previous payment from this new liability. Releases of older retained balances and other ownership income appear in the broader wallet accounts. They do not enter this dividend. The calculation verifies model cash flows. No external audit of productive profits exists.

## How the country supplies essentials

The [rules](iraq/life/provision.py) use the equipped public service plan and its local machine purchases. The [monthly accounts](../docs/data/iraq-worker-monthly.csv) track resources, missed orders and costs. The comparison named **Prior handover** replays the previous unexpanded policy with the same population path.

* **Care orders.** Estimate need from the national age distribution. Subtract delivered care and quote the remainder reachable through working utilities. Paid public time made available by automation can be reassigned voluntarily. Additional shifts require trained, willing labour after existing public and private work. The Treasury has to pay supplies and wages after existing commitments. Only actual imported inputs draw FX. The limiting input and hours missing are recorded every month.
* **Preparation.** Give care applicants first call on delivered trade mentoring hours. Prepare for open positions and the largest year-on-year increase in vacancies observed so far. Courses use already purchased trainee hours and become available for assignments the following month. The scenario assumes 40 hours per community support FTE, 90% completion and 98% annual retention. These are sensitivity inputs under `policy.care_staffing`. No clinical certification, unique graduates or individual acceptance decisions can be inferred. Time used for care preparation is unavailable for other training.
* **Power.** Providers can use metered surplus beyond the regular service provision. Subtract unavailable off-peak energy after battery charging and flexible machinery use. Deduct the purchased power before allocating construction loads. The next grid order reflects observed care load, machinery growth, declining incumbent supply and competing replacements using the same installation crews. Only commissioned capacity produces power.
* **Water.** Schedule the existing annual abstraction budget around the seasonal farm profile, protecting steady municipal and process demand. Every month still requires actual inflow after the environmental release. There is no new reservoir or transfer of water between months. The annual and monthly withdrawal checks both apply.
* **Homes.** Assume commissioned occupied-home upgrades reach unconnected homes first. Test no targeting separately. Year-end housing stock is carried to the next annual observation. The service connection estimate cannot establish which home received an upgrade.
* **Equipment finance.** In the managed run the standby line covers the imported share of the five launch orders, 85% of $250bn. The facility is a financing assumption. Only actual draws fund orders and incur repayment obligations. The prior $150bn line is also tested.

| National result | 2027 | 2034 | 2038 | 2050 |
| --- | ---: | ---: | ---: | ---: |
| Estimated care hours delivered | 17.93% | 91.52% | 100% | 100% |
| Additional care supplies, $bn | 0.30 | 14.00 | 16.91 | 20.52 |
| Included imported inputs, $bn | 0.12 | 5.77 | 4.97 | 3.19 |
| Additional care payroll, $bn | 1.35 | 15.93 | 31.53 | 74.10 |
| Included pay protection, $bn | 0 | 0 | 5.24 | 33.25 |
| Months meeting national provision | 0 | 0 | 1 | 12 |

By December 2050, 4.70m additional care FTE include 1.40m protected placements. These are large staffing assumptions. Without recruitment, coverage falls to 52.6%. Requiring 160 trainee hours per post leaves the same funded mentoring programme able to support only 77.4% care coverage. With no connection targeting, coverage reaches 86.48%. These tests expose the need for actual provider capacity, qualifications, recruitment decisions and utility records.

The [comparison](../docs/data/iraq-worker-cases.csv) gives the first month of each uninterrupted run through December 2050. A blank date means the condition did not hold through the end. Check the stop column for incomplete runs.

| Field | What has to hold |
| --- | --- |
| `minimum_without_pay_from` | All household statements clear the no-earnings test. Basic domestic orders, the specified food and clothing minima and all modelled regional financial checks pass. |
| `provision_from` | Also require no housing, care, municipal, industrial or farm water, essential power, or public service gap. Missing physical records cannot pass. |
| `independent_from` | The national provision test passes and no insurance is due, paid or outstanding. Protected wages may still be paid. |
| `without_wage_protection_from` | The same tests pass and there is no salary premium for transfers. The managed run never reaches this stricter milestone. |

Two comparisons reach the last milestone. The extensive automation profile reaches it in February 2040, with 18.44m paid FTE in December 2050 and four months of FX timing exposure during the transition. The chip shortage stress reaches it in September 2047, with 17.97m paid FTE in December 2050. Both finish with zero protected private exposure and more paid work than the managed case. Eliminating insurance expense alone would reward scenarios that simply leave more labour to people.

These tests measure the resources supporting the common minimum while willing people continue to supply services and work. They do not simulate the simultaneous withdrawal of every worker or prove individual access.

## How the insurance fund works

1. Protect previously funded private hours lost involuntarily to automation. Exclude unfilled roles and voluntary reductions. Index the previous earnings loss by prices. Reassignment reduces exposure. Public wages and pensions stay in their own Treasury and arrears ledgers.
2. Apply the replacement fraction and deduct the tapered improvement in real basic provision and usable services since displacement. Preserve any remaining basic gap up to the lost earnings. The default protects earnings independently of a spouse, pensions or savings. `count_dividend` is an explicit sensitivity. Support can resume after a deterioration. There is no expiry date.
3. After senior contractual rights, assess the consolidated private employers for unpaid claims plus current claims plus the desired reserve, less opening reserves. The managed reserve target is one cycle at the current monthly claim rate. Collect the specified fraction up to available employer liquidity after commitments. Record the uncollected amount. Reassess net needs next month to avoid billing the same deficit twice.
4. Pay prior arrears before new claims. Within each priority, linked claims receive the same funded fraction as the national balance. Carry unpaid claims. The fund has no implicit Treasury rescue, borrowing or new issue. Opening reserve plus contributions equals payouts plus closing reserve. An actual mutual would require contribution enforcement, employer-level solvency records, independent claims adjudication and appeal rights.

A new care post can replace lost private work. Retain existing ordinary hires, account for private re-entry first, then offer openings to willing displaced workers at the higher of the care scale and the indexed prior earnings rate. Fund any premium out of actual remaining Treasury room. Only pay for staffed hours. The insurance account offsets the earnings replaced that month and preserves the original exposure if an assignment later ends. It leaves directly registered claims intact. No extra digital IQD is issued for the transfer.

<!-- begin insurance -->

| Full-country rule | 2027–50 insurance payments, $bn equivalent | December 2050 due, $bn | Cumulative care pay premiums, $bn |
| --- | ---: | ---: | ---: |
| Prior handover | 1,803.18 | 3.54 | 0.00 |
| Managed handover | 1,270.52 | 0.00 | 408.42 |
| Include dividend in taper | 1,253.32 | 0.00 | 409.39 |
| 80 percent wage replacement | 1,009.30 | 0.00 | 390.53 |
| Half transfer uptake | 1,524.36 | 3.36 | 361.89 |
| No pay-protected care transfers | 1,865.22 | 4.06 | 0.00 |
| No voluntary transfers | 2,217.66 | 9.76 | 0.00 |

<!-- end insurance -->

The managed case collects $1,271.59bn equivalent and pays $1,270.52bn. The closing reserve is $1.07bn. The food-processing ledger attributes $40.44bn of contributions to its specific savings after checkout rebates and replacement. Other available producer cash funds the balance. With no collections, peak arrears reach $1,145.33bn. The estimated pool cannot establish each employer’s solvency. Separately, cumulative new Treasury payroll is $956.09bn including the $408.42bn in premiums. A shift in costs to the Treasury does not remove the public cost of wage protection.

## Population and access

The handover uses the [UN World Population Prospects 2024](https://population.un.org/wpp/) medium path at three anchors. The starting point remains the model’s 2026 opening of 47.816m, with census age shares. Straight lines interpolate the population and rounded age shares separately. Construction planning beyond 2050 extends the last slope. The simulation leaves births, deaths and migration blank for these paths because totals do not identify flows.

| Projection year and source | Residents | Under 15 | 65 and older |
| --- | ---: | ---: | ---: |
| [2030](https://www.populationpyramid.net/iraq/2030/) | 51,937,208 | 32.9% | 4.0% |
| [2040](https://www.populationpyramid.net/iraq/2040/) | 62,223,211 | 30.1% | 5.7% |
| [2050](https://www.populationpyramid.net/iraq/2050/) | 71,928,750 | 27.4% | 7.4% |

The `iraq2050` sensitivity replaces only the last population total with the [Ministry of Planning and UNFPA medium projection](https://iraq.unfpa.org/en/news/ministry-planning-and-unfpa-launch-node4-depth-studies-iraqs-2entity24-census-drive-evidence) of 73.77m. Keeping the other anchors and shares is a modelling choice. The Basket first reference retains `fall1` at 64.49m. The [decline stress](../docs/iraq-calibration.md) reaches 46.00m. Compare total provision with per-person results and the mean household amount. Age allocations follow equal entitlements. The reader also shows household statement populations, total spending nationwide and purchases per person within each existing account category. Individual use and within-household distribution remain unknown.

The default national household order clears the financial test every month. Housing falls short at 11 year ends. Estimated care hours fall short in 125 months. Regional population follows fixed census shares. Without local evidence, a financial pass leaves physical access **unverified**. Set `local` by governorate or Iraq with `price`, `access`, `wait_days`, `agreed_days` and `quality`. Late or failed service loses its value. Missing basic goods fail the coverage test even with a positive dividend. Regional exposure to job loss is still a population-based estimate.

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

The national managed case still uses assumed buyer pools. With `policy.documented_orders=[]`, the engine withdraws new catalogue bids and orders. It stops in January 2050 with a **$722.205m protected input shortfall**. The [evidence rules](FIELDWORK.md) trace qualified orders to a buyer, supplier, annual production line, competing offer, market file and paid trial and repeat receipts. They constrain orders to remaining physical resources and actual collections to the simulation’s ability to supply them. Independent checks of the records and access terms remain necessary.

## Reproduce the whole country

```sh
python3 -B national --handover --out iraq-transition
python3 -B national --economy --terms iraq-transition/terms.json --out iraq-replay
python3 -B national --handover --population iraq2050
python3 -B scripts/field_checks.py --handover
python3 -B scripts/worker_transition.py --check
```

The [generator](../scripts/worker_transition.py) runs 35 scenarios. Two stop before completion. The annual table includes the 33 completed runs. The reader uses the managed case. The four monthly ledgers are `worker_roles`, `resident_provision`, `transition_support` and `personal_fx`. Join by year and month to `regional_provision` and the detailed settlement. Single-case files use the `programme_` prefix. The full build also publishes `handover_monthly.csv`, `handover_fx.csv`, `handover_terms.json` and `handover.html`. Monetary fields ending in `_m` are millions of model dollars unless IQD or a population unit is explicit. The display rate is 1,300 IQD per dollar. No operational payment system is connected.
