# How Iraq can protect income as automation changes work

[National timeline](../docs/iraq-worker-transition.html) · [39 national runs](../docs/data/iraq-worker-cases.csv) · [Every month](../docs/data/iraq-worker-monthly.csv) · [Annual funding and FX](../docs/data/iraq-worker-annual.csv) · [Governorate totals](../docs/data/iraq-worker-regions.csv)

**Basic orders clear from January 2027. The national supply test clears continuously from December 2038.** Estimated care hours are fully delivered from November 2037. The last national shortfall is housing. The comparison with all voluntary transfers declined reaches the same provision milestone. Access within each community remains unverified.

**Wage protection remains expensive.** With full uptake of funded job transfers, no insurance claim remains due from January 2048. By December 2050, protected pay for care staff still costs $2.753bn equivalent that month. Nobody has to take a shift to receive the basic order or services.

The [settlement](SETTLEMENT.md) covers the entire model population, payroll and all 18 areas in the input geography for 288 months. It uses no sample weights or extrapolation from selected workers. No personal histories, independent buyer orders or course records are included in the public run. The accounts cannot establish individual eligibility or an achievable national funding commitment.

## How much does the technology schedule matter?

This handover offers the advanced engineering profile from 2027 and ramps up tendering over eight years. The [technology comparison](TECHNOLOGY.md) starts with less capable systems, lets AI and physical robotics improve on separate schedules and follows each paid installation until retirement. It compares imports, assembly and Iraqi management on the same population path. Its results have their own [annual accounts](../docs/data/iraq-technology-transition.csv).

## What the evidence can support

The published handover assumes that employers contribute, people accept qualified care shifts and buyers pay. The tests below replace each assumption with the corresponding **empty register**, first separately and then in combination. Each still covers Iraq as a whole. They measure dependence on assumptions. Missing records tell us nothing about how many real offers or receipts exist.

<!-- begin evidence -->

| Managed handover test | Fund receipts, $bn | Insurance paid, $bn | Unpaid at close, $bn | 2050 care met | Closing dividend, IQD each | Continuous provision from or reason for stop |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Managed assumptions | 1,271.59 | 1,270.52 | 0.00 | 100.0% | 525,691 | 2038-12 |
| Empty employer returns | 0.00 | 0.00 | 1,145.33 | 100.0% | 0 | 2038-01 |
| Empty additional care rosters | 1,767.73 | 1,763.99 | 0.00 | 52.6% | 507,672 | Never |
| Empty catalogue order book | — | — | — | — | — | 2050-01 needs an additional USD 722.205m to cover protected production inputs |
| Empty returns and care rosters | 0.00 | 0.00 | 2,646.64 | 52.6% | 0 | Never |
| All three empty | — | — | — | — | — | 2050-01 needs an additional USD 715.747m to cover protected production inputs |

<!-- end evidence -->

Fund flows cover 2027–2050 in model dollar equivalents. Unpaid claims are the December 2050 stock. An incomplete run has no closing figures. The provision date tests national supplies and can pass with outstanding wage claims. When both employer receipts and new care hires are absent, unpaid claims reach $2,646.64bn and the December 2050 dividend falls to zero. The basic order still settles. None of these financial tests establishes local access, insurance solvency or individual freedom to decline work.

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

**Why exclude the dividend from the taper?** The managed rule protects an involuntary earnings loss. A variable distribution can disappear when operating surplus falls. Everyone keeps the same basic order and dividend, including residents who have never earned wages. Total incomes can differ. For a linked worker who returns to paid work, remaining lost earnings reflect the new pay. The aggregate calculation uses re-entry hours and indexed national earnings. A protected care placement replaces the corresponding earnings for the paid month.

At full replacement, each additional IQD of usable provision above the pre-loss benchmark reduces the remaining bridge by at most one IQD at current prices, subject to the basic gap. The bridge ends when earnings recover or the provision gain covers the insured loss and no basic gap remains. A decline can reopen the claim. A large continuing loss can persist through 2050. The comparison below also counts the change in real dividend income, so readers can see the cost of the default choice. Neither choice changes the common payment rule.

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

This comparison keeps the managed policy, equipment facility and buyer assumptions fixed. Only demographic inputs change. Annual purchases include all funding sources. Reading the national total alongside the average shows how a smaller population changes the denominator. Work and care posts are measured in December. The last column dates the first uninterrupted run through December 2050.

<!-- begin population-paths -->

| 2050 population path | Residents, m | Purchases, $bn | Purchases per resident, $ | Paid work, m FTE | Extra care, m FTE | Continuous provision from |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| UN medium anchors | 71.93 | 4,704 | 65,403 | 13.04 | 4.70 | 2038-12 |
| Iraq medium endpoint | 73.77 | 4,704 | 63,764 | 13.30 | 4.95 | 2046-12 |
| Births falling 1% annually | 64.49 | 4,993 | 77,412 | 12.27 | 3.78 | 2037-12 |
| Decline stress | 46.00 | 5,444 | 118,351 | 9.87 | 1.20 | 2036-12 |

<!-- end population-paths -->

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

### Check contributions, decisions and provider capacity

Start with the saved managed terms from [the reproduction command](#reproduce-the-whole-country). Add the following optional fields to a private copy. Omission keeps the published assumptions. A supplied register replaces the corresponding assumption for every month, including months without entries. The simulation cannot authenticate a document or enforce payment.

* **Employer receipts.** Set `policy.handover.employer_returns` to an array. For each employer and month record `month` (YYYY-MM), `employer`, a unique `statement`, `payroll_iqd`, available cash after commitments in `liquid_iqd`, `assessed_iqd`, `paid_iqd`, a unique `receipt` for positive payments and a `follow_up` file reference for any short payment. Use null for unused references. The fund takes the stated bills from the filings. It does not infer an assessment rate from payroll. Linked earnings must fit the corresponding filed payroll. All filings together must fit national payroll, free producer cash and the monthly call.
* **Unpaid contributions.** The [employer ledger](iraq/life/mutual.py) separates the unassigned call, bills beyond each employer’s available cash and affordable amounts still uncollected. Their sum plus receipts equals the call. Only settled amounts enter the fund, regardless of `collection_rate`. Older worker arrears carry forward once, so the next call already includes them. An employer shortfall requires follow-up outside the simulation. Inspect `programme_transition_support.csv` and, when there are filings, `programme_employer_receipts.csv`. Setting the array to `[]` reproduces **Filed receipts only**.
* **Appeals.** To require a trace for every resolved dispute, supply `policy.handover.appeal_decisions`. Each decision has `resident_id`, the original `filing_source`, `outcome_source` from the resolution month, `outcome`, `reviewer`, `reason`, a unique `decision_ref` and a unique `correction_ref` for an upheld appeal or null for a denial. A reviewer must correct the source and replay the claim. No status creates a second credit. The private `programme_appeal_decisions.csv` records the trail. Without this field, histories check only the filing sequence.
* **Care recruitment.** Set `policy.care_staffing.rosters` to an object keyed by YYYY-MM. Each month contains an array of sites. Each `site` gives a unique `source` and hours for extra work after existing commitments. Start with `equipped_h` available at the site. Of these, count hours covered by qualified staff in `qualified_h` and the subset voluntarily accepted in `accepted_h`. Check shared workers across sites before submission. Only accepted hours can support additional hiring, subject to the national training, staffing, utility and payroll accounts. Existing public shifts can still be reassigned. An empty object reproduces **Rostered shifts only**. The three `care_roster_` columns in `programme_monthly.csv` record the monthly totals.

These files can contain private identifiers. Keep the terms and all outputs outside the repository. Data completeness, the legitimacy of bills, qualification standards, independent appeal review and recovery from insolvent firms still require institutions and source records.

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

The [generator](../scripts/worker_transition.py) runs 39 scenarios. Three stop before completion. The annual table includes the 36 completed runs. The reader uses the managed case. The four monthly ledgers are `worker_roles`, `resident_provision`, `transition_support` and `personal_fx`. Join by year and month to `regional_provision` and the detailed settlement. Single-case files use the `programme_` prefix. The full build also publishes `handover_monthly.csv`, `handover_fx.csv`, `handover_terms.json` and `handover.html`. Monetary fields ending in `_m` are millions of model dollars unless IQD or a population unit is explicit. The display rate is 1,300 IQD per dollar. No operational payment system is connected.
