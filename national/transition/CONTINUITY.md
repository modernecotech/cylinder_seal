# Can households get through the transition?

[Open the comparison guide](READER.md) · [Six-page report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/transition/output/pdf/iraq-work-and-ownership.pdf) · [Edit inputs](METHODS.md) · [Compare all schedules](continuity.csv) · [Power sensitivity](power.csv)

In the ordinary citizen-fund example the government can collect advances immediately or wait while people receive income support. Waiting closes a simulated **$7.41bn shortfall**. Lower-income adults still fall behind the comparison without new task equipment for **seven years**. The allocation of payments between households matters as much as the order in which bills are paid.

All results below are **simulated** for 2027–2051. The starting national accounts, pensions, salaries, specialist supply chains and full Baghdad railway are shared. Prices, payment rules and future technology are assumptions. Dollar amounts use constant model USD.

## Who waits, and for how long?

These are matched examples for near-total technical eligibility, domestic learning and equal adult dividends under ordinary trade. The reference keeps earlier AI use and all other policies, with the new automation appropriation set to zero. It runs the economy again, allowing resources and forgone investment to change. It holds the underlying electricity rule fixed. Each row is one simulation.

| Schedule | 2028 lower-income secure hours/week | Years below reference | Cumulative hours below reference | Largest year-end public advance | Unpaid protection over 25 years |
|---|---:|---:|---:|---:|---:|
| Capital first | 2.06 | 6 | 566 | $6.00bn | $7.41bn |
| Protection first | 3.94 | 7 | 687 | $8.42bn | $0 |
| Six-year rollout with protection | 4.98 | 9 | 668 | $6.18bn | $0 |
| $8bn set aside with protection | 3.91 | 6 | 497 | $6.00bn | $0 |
| Targeted protection | 27.72 | 1 | 12 | $8.42bn | $0 |

A secure hour is a weekly hour of free time weighted by affordability, service access and care coverage. The cumulative figure sums annual weekly deficits multiplied by 52. A later gain cannot cancel a previous loss. The [case file](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/transition/continuity.parquet) stores gains, losses, years behind, minima, the year of the minimum, final differences and accumulated disposable income deficits separately for lower-income adults, carers, the middle group and owners. These are comparisons of representative adults. Their membership can change. The figures do not trace a particular family over its life.

### What the payment changes do

- **Protection first** allows slower recovery of public capital after current operations. A transfer target equals 80% of modelled displaced earnings above their lowest level in the current and five previous years. It approximates overlapping cohorts. Even a fully funded target can leave households with lower income. No claim is recorded separately from a paid claim. No distributions are financed by a promise of future income.
- **Phased rollout** makes one sixth of potential eligible for the first order and increases the fraction annually to full eligibility. Machines still take a year to enter operation. Access to hardware, operating cash, skills, errors and energy determine actual use.
- **Cash set aside** pays up to $8bn in 2027 into a separate domestic escrow from settled investment remaining after prior orders. This competes with other investment. Opening lower-income secure time falls from 5.23 to 4.87 hours. Only cash on hand at the start of a year can cover the after-tax shortfall before postponing capital recovery. The fund pays $7.41bn in 2028 and returns $0.59bn to the Treasury in 2037 after ten years. There is no presumed yield, new debt or second purchase. A longer contract can leave a balance for the next generation.
- **Targeted support** redirects the same national compensation pool within each area. A share of zero uses the existing income weights. A share of one uses relative per-person weights of 2, 1.7, 0.72 and 0.25, normalised for group sizes. Intermediate shares blend both rules. In 2028 the switch raises annual disposable income by $517 per lower-income adult and $340 per carer while reducing it by $98 per middle-group adult and $474 per owner. Group sizes differ. The response of the secure-time index is particularly strong around the assumed basket threshold.
- **Parts pause** stops new task orders when current parts access falls below an editable fraction, initially 25%. Existing stock still needs operating costs and retires on schedule. In the restricted-import case this closes a $1.45bn protection gap and lowers closing advances from $18.11bn to $12.20bn compared with protection first. In the combined shock the pause clears advances while automation falls to zero.
- **Share new power** changes the resource allocation separately from the timing experiment. See the electricity comparison below.

**Evidence gap.** Transfer coverage and the assumed weights require local testing. The [ILO study of agricultural workers in federal Iraq and the Kurdistan Region](https://www.ilo.org/publications/extending-social-security-own-account-workers-and-unpaid-family-workers) identifies barriers for self-employed and unpaid family workers. The [World Bank discussion of targeting in Iraq](https://documents1.worldbank.org/curated/en/099090825130083773/pdf/P502135-4495f182-a70a-4ada-a2b3-1c590c066b5b.pdf#page=86) describes administrative verification. This experiment assumes perfect delivery to the specified groups. Neither publication supplies the weights, assumed technology costs or coverage rates. The model cannot establish a legal entitlement or an individual income guarantee.

## Which outcomes survive the wider search?

The [timing experiment](timing.py) crosses three technology packages, five uses of returns, phase lengths of one, six or ten years, two payment priorities, two opening escrow requests ($0 and $8bn), two thresholds for pausing orders (0 and 25%) and two targeting weights (0 and 1). Each of **720 designs** faces the same six futures. Domestic learning, the original electricity allocation, the standard fiscal package and the normal time and rebate rules are fixed here.

| Future | Pay the target | Also recover advances | Also automate work in 2051 | Also clear the financing check and improve both time measures |
|---|---:|---:|---:|---:|
| Ordinary trade | 440 | 440 | 440 | 352 |
| Restricted imports | 60 | 0 | 0 | 0 |
| Faster engineering | 440 | 440 | 440 | 352 |
| Cheap imports | 460 | 460 | 460 | 368 |
| Combined shocks | 260 | 70 | 0 | 0 |
| Higher population | 440 | 440 | 0 | 0 |
| **All paths** | **2,100** | **1,850** | **1,340** | **1,072** |

Each column includes the previous conditions. The financing check looks for any public arrears, overdue programme debt or external shortfall during the 25 years. Both national and lower-income secure hours must exceed their matched 2051 reference. The dollar tolerance is $10 for cumulative gap, year-end advance balance and peak financing shortfall. The operating test only asks if the released share exceeds 0.000001 percentage points. These are reporting questions. They impose no new conditions on decisions and establish neither solvency nor adequate service.

**No design pays the target and clears its advances across all six futures.** Every path has at least one year in which lower-income secure time falls below reference. Repeated results are expected. A parts threshold, for example, does nothing under ordinary trade. There are 4,320 distinct design–future keys and 1,776 distinct rounded summary records when the design name is removed and the future retained. The study shares cases with the original ownership experiment and the reader. Counts must not be added or interpreted as probabilities.

## Who gets the next unit of electricity?

The original programme can divert up to 12% of the smallest monthly non-reserved power supply, annualised, before new generation. In the higher-population case other orders consume all of this allowance by 2047. New generators still deliver electricity. The alternative extends the allocation base to a chosen fraction of new deliveries. It takes the lesser of the minimum monthly delivery and the increase in dependable non-reserved supply. Spilled and reserved power cannot be reassigned. Existing generation and equipment contracts are settled first. The additional pool serves task machines and then service dispatch. Only actual diversions reduce other users’ service. The national ledger deducts these units and the model removes the incremental access credit for them.

The [power table](power.csv) has 300 matched programme rows. It varies five fractions of new deliveries, the hold on distributions, five ownership plans and six futures. Every row includes a separate reference with the same power allocation and no new task orders. The reader’s common benchmark keeps the original allocation for comparability across all seven schedules.

| Fraction included under the 12% rule | Extra diversion in 2051 | Hours automated | National secure hours/week | Lower-income secure hours/week |
|---|---:|---:|---:|---:|
| 0% | 0 GWh | 0.0% | 22.71 | 3.41 |
| 25% | 261 GWh | 25.6% | 20.80 | 1.47 |
| 50% | 522 GWh | 51.3% | 17.79 | 0.09 |
| 75% | 783 GWh | 76.9% | 13.63 | 0.00 |
| 100% | 1,044 GWh | 96.5% | 27.02 | 12.72 |

These rows use higher population, the citizen fund, near-total technical eligibility, protection first and the existing hold on distributions. Including all 8,703 GWh of new deliveries in the allocation base transfers 1,044 GWh from other users. At that same power setting, the alternative without new automation delivers **27.45 national and 4.14 lower-income secure hours**. The national and lower-income comparisons point in different directions.

**The dip is partly a policy effect.** With half of new supply included, incomplete operation triggers a hold on the entire remaining distribution. Retained cash reaches $271.74bn. Disabling that hold raises lower-income secure time from 0.09 to 8.13 hours with $484m of unmet operating requirements still visible. The release never authorises payouts against uncollected advances. Neither approach establishes that these assumed balances could be managed in practice. Future work needs evidence on repair costs, settlement delays, access to benefits and household responses.

## Reproduce and challenge a result

Run from the repository’s `national/` directory with Python 3.13. Only archived verification and the Parquet campaign need DuckDB 2.0.1. Edit the JSON or use another external future. The [methods](METHODS.md) describe the other inputs.

```sh
python3 -B -m transition --design timing-near-citizen-1y-protect-direct-pause-proportional --future embargo --year 2051 --verify
python3 -B -m transition --future normal --research learning --change '{"protect_first":1,"bridge_m":8000,"bridge_years":10}' --trace bridge.json
python3 -B -m transition --future normal --research learning --change '{"protect_first":1,"priority_share":0.5,"phase_years":6}' --year 2028
python3 -B -m transition --future growth --research learning --change '{"protect_first":1,"new_supply_share":0.5,"hold":0}' --year 2051
python3 -B -m transition.schedules --jobs 4 --check
python3 -B -m transition.power --jobs 4 --check
python3 -B -m transition.timing --jobs 4 --check
```

Monthly settlements use the inherited release calendar. The escrow, operating reserve and public advances each reconcile separately across years. Deposits enter escrow saving. Payments enter disposable income and returns enter public receipts. The value-added change equals household contribution plus public receipts plus the change in firm income less escrow payments and returns. The latter have already been funded. The [shared rollforward check](pinned/settlement.py) validates balances without prescribing the recipient. The [release record](receipt.json) binds both campaigns, source revisions and output checksums.
