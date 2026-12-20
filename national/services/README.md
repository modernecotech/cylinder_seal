# Can Iraq keep public service spending level per person?

> **Earlier study · 2027–2051.** Examine what public works gave way to a fixed spending target per resident. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

[Four-page report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/services/output/pdf/iraq-services.pdf) · [Download the comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/services/index.html) · [Sources and coverage](EVIDENCE.md) · [Run a case](#reproduce-a-decision) · [National guide](../README.md)

In the reference simulation, **keeping central service payments at $298.56 per resident costs $84.27bn in proposed public works over 25 years**. That requires a decision about the wider capital budget. The annual $1bn development programme stays intact. Salaries, pensions, transfers and the full integrated Baghdad plan retain priority.

This is a test of a spending target. More funding raises the access index by design. Actual service quality, the availability of workers and the value of lost infrastructure remain uncertain. None of the 6,192 simulations held government debt at or below its opening balance.

Save [index.html](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/services/index.html) and open it offline. Select **Local livelihoods**, the reference setting and the original model population to reproduce the report. The table shows additional settings for Continuation, Maintenance and Storage + Trade and reuse. All figures below are simulated, in constant model USD without discounting.

- العربية — قارن تكلفة الخدمات لكل فرد، والمشاريع التي تُلغى قبل التعاقد، والفواتير المستحقة التي تأخّر دفعها.
- کوردیی سۆرانی — تێچووی خزمەتگوزاری بۆ هەر تاکێک، پرۆژە هەڵوەشاوەکان و پارەی دواکەوتووی پسووڵەکان بەراورد بکە.

The translations need local review. Regional income groups are synthetic. These cases assign no probabilities to future conditions.

## What gets funded?

The [reference cases](data/reference.csv) start with 46.12 million residents and $13.77bn in annual central services. Under the original cohort assumptions the population grows to 69.00 million by 2051. The area accounts allocate central transfers by population. The separate $1.7bn annual KRI own-source assumption remains outside this central target.

| Reference Local livelihoods | Annual payment per person in 2051 | Proposed works cancelled over 25 years | Target outside the budget over 25 years | Access index in 2051 |
|---|---:|---:|---:|---:|
| Fixed service budget | $199.54 | $0 | $84.27bn | 0.558 |
| 15% cancellation limit | $245.52 | $59.55bn | $24.73bn | 0.686 |
| 40% cancellation limit | $298.56 | $84.27bn | $0 | 0.835 |

The 15% limit first binds in 2038. In these reference cases the treasury settles every service order on time. Payment failures appear when revenues and bank funding fall together. [Year-by-year figures](data/annual.csv)

The [second population path](EVIDENCE.md#what-a-fixed-budget-buys-per-resident) reaches the Planning Ministry and UNFPA medium endpoint of 73.77 million in 2050. It starts with the same population in 2027. The model solves for a constant annual birth rate of about 2.7414% instead of 2.4%, leaving deaths, migration and ageing rules unchanged. It matches one total, without recreating the ministry's demographic model. This path reaches 75.15 million in 2051. Even with $103.86bn in proposed works cancelled across the period, $207.34m falls outside the 2051 budget. The final payment is $295.80 per person in the reference case.

## What happens when cash runs out?

With the original population path, the 40% rule meets the target every month in 384 of 512 stress comparisons. Only 128 also avoid arrears across government. The table separates the effects of lower oil receipts and less bank funding. Each row holds one pair of financial settings fixed while varying the other five factors across four programmes.

| Oil income and sales in 2030–34 | Monthly bank funding | Target met in all months | No new arrears anywhere | Months of unpaid service bills, median |
|---|---:|---:|---:|---:|
| Unchanged | $1.8bn | 128/128 | 128/128 | 0 |
| Down 20% | $1.8bn | 128/128 | 0/128 | 0 |
| Unchanged | $1.1bn | 128/128 | 0/128 | 0 |
| Down 20% | $1.1bn | 0/128 | 0/128 | 35 |

On the second population path no combination meets the 25-year target because of the 2051 ceiling. Across both paths even the lowest closing government debt was $465.77bn, against $129.5bn at opening. The debt test is a transparent comparison of constant-dollar stocks. It cannot establish a sustainable debt ratio.

### The same capital cannot fund two responses

A year with lower oil receipts or arrears carried in from December triggers the two additional policies. **Finance first** cancels 40% of eligible works that year to reduce financing needs, leaving services at the original budget. **Services first** pays for target growth from the same limit and cancels the remaining eligible amount during the shock. In other years it follows the ordinary 40% service rule.

| Medians with both financial shocks, original population path | Works cancelled | Peak outstanding bills | Services ordered but unpaid on time | Need left outside the budget |
|---|---:|---:|---:|---:|
| Fixed | $0 | $107.29bn | $0.66bn | $84.27bn |
| 40% limit | $84.27bn | $107.29bn | $5.55bn | $0 |
| Finance first | $104.74bn | $33.43bn | $0.65bn | $84.27bn |
| Services first | $181.74bn | $40.41bn | $5.55bn | $0 |

Peak outstanding bills are a stock. The other columns add flows over 2027–51. Government lets ordinary capital invoices wait first. Cancelling proposals to enlarge the service budget leaves fewer capital bills available to defer. Service invoices can then go unpaid even if the annual appropriations balance. Settling late restores cash to a supplier without raising the service score for the missed month.

[Each interaction](data/interactions.csv) equals the services-first result minus the 40% result minus finance first plus fixed, within one programme, population path and setting. The interaction includes both competition for capital and later changes in trigger years. It must be calculated before taking medians.

## Who gains work?

The model removes 21 construction job-years per $1m of cancelled work. It tests 35 or 10 service job-years per $1m of additional paid services, scaled by essential electricity supplied. These are assumed employment intensities. They describe aggregate paid work, with no guarantee of a placement for the same person.

With the same $84.27bn reallocation, Local livelihoods gains **1.18 million job-years** at 35 and loses **1.15 million** at 10 relative to the fixed budget. The former reduces the cumulative household spending gap by $10.09bn. The latter raises it by $9.33bn. In all 1,024 stress comparisons across the two population paths, the staffing assumption changes the direction of the employment effect.

Why does [childcare](../household/) change too? The model pauses programme orders if new work and income protection cover less than 75% of displaced jobs. The low staffing assumption causes that test to fail. Programme investment falls from $2.48bn to $0.47bn in the reference case. Wage changes also feed the 54 household accounts and next year's fee demand. A lower household gap cannot resolve the difference between measured income and spending. [Household measurement limits](../household/EVIDENCE.md)

## Follow the payments

1. [Annual decisions](https://github.com/modernecotech/cylinder_seal/blob/main/national/services/__init__.py) remove the protected $1bn allowance and scheduled railway construction from the wider capital budget. The percentage limit applies to the remainder. The experiment assumes the selected amount can be cancelled before tender without compensation. Actual contract registers and the lost value of future infrastructure must be assessed separately.
2. [Monthly finance](../finance.py) reduces obligations by cancellations and adds the service order. Receipts, limited bank financing and the contingency balance determine how much can be paid. An increase in arrears is a liability. A cancellation never becomes an overdue bill. Old service bills clear before old capital bills. All original salaries and pensions remain due.
3. Current central service payments include maintenance, transfers for service provision and Baghdad's non-capital city payment. Monthly target equals **paid now + ordered but unpaid + outside the appropriation**. The original $1bn programme and Baghdad railway are counted once. The forecast on copied treasury balances must agree with actual funded additions before recording results.
4. [Employment and access](../model.py) respond to current funded additions. Jobs and wages are annual averages. The additional service import share is 16%, compared with 45% on cancelled works. Jobs attributed to the new purchases are limited by essential power supply. The access index combines the share of the target paid with power, water and connection limits. The exercise does not add a separate engineering load profile for new public services or reduce future physical capacity for each unrealised project.
5. The [prior household rules](../household/design.json) use the conditional transfer policy, separate savings and 40% household cash coverage. The annual programme order cap is $130m. Check the [common methods](../METHODS.md) and [source boundaries](EVIDENCE.md) before interpreting any result.

## Reproduce a decision

Use Python 3.13 from the national directory. The numerical study, checks and browser generator use only the standard library. Choose fresh directories for new exports.

```sh
python3 -B -m unittest -q
python3 -B -m services.analyse services/data --check
python3 -B -m services.explore --check
python3 -B -m services.case /tmp/iraq-services --population medium --rule both --cell 134
python3 -B -m services.case /tmp/iraq-variant --rule indexed --cap 0.22 --cover 0.8 --jobs-m 25
python3 -B -m services.batch /tmp/iraq-service-study --workers 8
python3 -B -m services.analyse /tmp/iraq-service-study
diff -rq services/data /tmp/iraq-service-study
```

The [independent checker](https://github.com/modernecotech/platform-automation#check-service-funding-as-the-population-grows) reconciles each monthly export against transactions, household savings and lender limits. The [case exporter](case.py) includes a matched fixed-budget timeline for changed policies. To regenerate this edition's narrative with ReportLab 4.5.1, run `python3 -B -m services.brief /tmp/iraq-services.pdf`. Review the narrative when inputs change.

### Audit trail

- [Design](design.json) and [stress windows](../sweep/design.json) cover six policies, two population paths, four programmes and 129 settings. The reference is separate from the 128 combinations of oil, inflows, power losses, ports, bank funding, technicians and costs. Heat, AI and the contract share stay at their earlier reference levels.
- [All 6,192 runs](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/services/data/runs.csv) include 516 controls matched to the earlier household experiment. [5,160 differences from fixed](data/changes.csv) and [1,032 interactions](data/interactions.csv) reuse those cases. [Counts and medians](data/summary.csv) exclude the reference setting. No probabilities or welfare weights are attached.
- Two complete local batches with nine and eight workers produced identical records. [Balance checks](data/residuals.json) · [File hashes](data/receipt.json) · [Behavioural tests](test_services.py). Continuous integration verifies stored comparisons and replays selected cases.
