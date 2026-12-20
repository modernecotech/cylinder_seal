# How much of your week is your own?

> **Earlier study · 2027–2051.** Compare how ownership and service rules affect income and control of time. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

**[Follow one local investment through Iraq’s national accounts](../coupled/)**. The [offline development explorer](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/coupled/index.html) traces Baghdad care, Nineveh mills and Hammar Marsh restoration through households, funding, displaced work and future obligations. [Read the four-page report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/coupled/output/pdf/iraq-coupled.pdf) for the conditions that reverse the gains in 4,608 matched simulations.

**[Download the interactive comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/society/index.html)** and open the file offline. Compare two or three arrangements in English, العربية or کوردیی سۆرانی. Choose a future, inspect households and areas, then save a brief. Arabic and Sorani need local review.

**In one rapid automation experiment, two hypothetical Iraqs deliver the same amount of market work by 2051. People have 19.79 secure hours a week in one and 31.17 in the other.** Shared returns help lower-income adults, but the change costs owners income and the service programme uses more water. The two economies deliver different amounts during the transition.

These are **simulated** results from deliberately contrasting assumptions. They describe the people and rules in the experiment. Iraq’s actual level of security, the size of an appropriate service budget and the voluntary nature of unpaid work remain **unknown**.

[Four-page illustrated report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/society/output/pdf/iraq-society.pdf) · [How the model works](METHODS.md) · [96 activity templates](CATALOGUE.md) · [25-year records for both Iraqs](two-iraqs.json) · [3,072 designs and their trade-offs](comparison.csv) · [36,864 cases in Parquet](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/society/results.parquet) · [Source and result hashes](receipt.json)

## Two Iraqs under rapid automation

Both keep the existing full Baghdad rail proposal, its city funding and the same monthly national accounts. The same power, water, demographics and task technology are available. By 2051, 65.74% of the modelled market tasks are delivered by automation in both cases. Each figure below uses the same denominator across columns.

| Measure | Private returns | Shared returns |
|---|---:|---:|
| Public / worker / private share of residual income | 0 / 0 / 100% | 45 / 40 / 15% |
| Levy on unprotected receipts | 6.5% | 19% |
| Target market workweek | 42 h | 29 h |
| Share of released time people can choose to use | 14% | 78% |
| Care target in provider hours relative to household needs | 4% | 56% |
| **2027** market task output, target 100 | 92.01 | 74.67 |
| **2051** market task output, target 100 | 99.46 | 99.46 |
| Adults with secure essentials, estimated share | 27.72% | 39.78% |
| Freely chosen hours per adult per week | 73.80 | 79.03 |
| Of those hours, time with security | 19.79 | 31.17 |
| Paid task and programme hours per adult per week | 4.92 | 5.26 |
| Imposed unpaid care / unmet weekly hours | 4.26 / 0.26 | 4.14 / 0.04 |
| Owner minus lower-income group, USD per adult per year | 5,440 | 2,858 |
| Healthy area of hypothetical restoration site | 35.85% | 82.08% |
| **2027–51** income bridge paid | $8.07bn | $16.32bn |
| Programme levies collected | $64.45bn | $186.71bn |
| Service payments including wages, maintenance and leases | $47.92bn | $144.83bn |
| Programme imports including task equipment | $54.50bn | $67.18bn |
| Programme water | 34.71 million m³ | 280.26 million m³ |

Amounts are undiscounted constant model dollars. The output index measures one market task bundle. It excludes programme services and ecological change. Weekly hours average across adults including nonworkers. A lower target week can coexist with more paid service hours. The bridge covers part of income lost in the first five years. Other spending is shown separately.

**The final year matters.** In 2027 both cases start near 41 secure hours per adult per week. Both lose time with security as the population grows and inherited service access declines. The [full series](two-iraqs.json) also shows swings as simulated AI service quality changes. The shared advantage is 6.29 hours in 2050 and 11.38 in 2051. This difference between years is a reason to examine the trajectory before quoting either endpoint.

### Where the difference comes from

Changing **only ownership** in the private case raises secure hours to **27.39**. Changing **only the assumed freedom to use released hours** raises them to **21.92**, with no increase in access. Changing **only the target week** cuts first-year output by 17.34 points and has almost no effect on secure time by 2051. Changes interact. Adding the individual differences would misstate the joint result. [Matched changes and sensitivity records](sensitivity.json)

| Synthetic household group | Disposable USD per adult in 2051, private → shared | Weekly secure hours, private → shared |
|---|---:|---:|
| Lower income | 855 → 1,277 | 0.00 → 1.20 |
| Care responsibilities | 1,256 → 1,666 | 0.00 → 19.94 |
| Other households | 1,903 → 2,403 | 24.72 → 39.61 |
| Owners | 6,295 → 4,135 | 40.26 → 45.78 |

A zero here means nobody in that synthetic income band clears the assumed security test. It says nothing about the worth or experience of an individual. Caregivers still carry **12 imposed hours per week** in both examples. The shared arrangement leaves the equivalent of **$408.98bn** of requested care outside its earmark over 25 years, even with **$25.56bn** of funded work undelivered. Raising a target creates neither willing helpers nor money. The gap is priced at illustrative service rates. It is neither actual debt nor an Iraqi needs estimate.

The [area view](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/society/public.json) shows how an assumed rural and climate exposure gradient changes incidence. Under shared returns it gives 36.01% secure access in Qadisiyah and 43.77% in the combined Sulaymaniyah reporting area. These two endpoints depend on the allocation rule. No independent local security observations enter that calculation.

### The result changes with the future

In the central future the shorter target constrains market output. Shared returns give **36.38%** secure access against **36.79%** with private returns. In the combined shock both fall below 4%. Across the entire campaign, even the highest minimum annual access across all twelve futures was just **6.58%** (`commons-110`). That severe result calls for checking the service baseline and assumed cost of essentials before recommending any arrangement.

Four separate national stress tests could not fund protected obligations. The compound case at 48% of baseline oil receipts stopped in August 2027 with $643.481m uncovered. At 57% it stopped in May 2031, and at 62% in March 2050. A separate oil path reaching 46% in 2031 stopped in January of that year. [Exact paths and errors](sensitivity.json) are retained outside the matched comparison. The household experiment cannot pay off a national deficit.

## What if ownership, production and services change together?

Eight starting points each include one named centre and 383 variations. The table gives the **median design** on each measure separately. Each design’s 2051 results are averaged equally across the same twelve futures. The last column counts designs on the five-objective frontier.

| Starting arrangement | Secure hours/week | Adults with secure essentials | Programme water, million m³ over 25 years | Frontier out of 384 |
|---|---:|---:|---:|---:|
| Mixed | 20.56 | 28.97% | 55.42 | 84 |
| Concentrated automation | 20.15 | 28.52% | 41.18 | 107 |
| Public dividends | 20.79 | 29.16% | 53.08 | 99 |
| Universal services | 20.23 | 28.56% | 93.86 | 34 |
| Income floor | 22.02 | 30.47% | 0.00 | 75 |
| Worker ownership | 20.53 | 28.49% | 58.91 | 77 |
| Commons | 20.88 | 29.44% | 85.73 | 62 |
| Shorter market week | 19.86 | 26.29% | 60.42 | 39 |

**Zero programme water deserves scrutiny.** In 3,505 of the 4,608 income-floor cases, the income bridge and floor absorbed all available funding before new neighbourhood services. Existing water consumption continues. The ordering of payments creates this result. Test a smaller floor, more funding or a different priority before attributing the outcome to a lack of resources.

**577 designs** are on the [Pareto frontier](comparison.csv) (`frontier=1`). No other sampled design matches or improves all five measures and strictly improves one. The objectives reward higher mean secure time, higher minimum annual security across all years and futures, more healthy habitat, lower programme water use and lower bridge costs. Keeping only time and habitat leaves **10** designs. Service failures, income losses, imports and external grants deserve separate review even for frontier cases. No probability weights or citizenship scores are used.

### What could reverse the result?

- **Model uncertainty.** In 192 matched Morris screening points, the shared example has more secure hours in all rapid automation comparisons, but fewer in 88 compound comparisons. The assumed essentials basket has the largest mean absolute effect on rapid secure hours among the seven tested coefficients. Habitat establishment dominates rapid site outcomes. Screening points are deliberately structured and correlated along paths. Counts are not real-world odds.
- **Price formation.** With a steady participation response, universal services lead the eight centres on secure time under compound stress at fixed prices (3.08 hours). Pricing scarcity into the basket puts worker ownership first (1.44 hours). All outcomes remain poor. The [screen](screen.py) crosses three participation responses and two pricing rules for each centre and future.
- **Service contracts.** At zero volunteer supply, a joint music and filter replacement contract delivers nothing. Independent contracts allow the paid filter work to continue. The [test](test_economy.py) reconciles the remaining payments. Neither model assumes that volunteers can be compelled.

## Replay or change a decision

Run these commands from `national` with Python 3.13. The calculator and offline reader use the standard library. Each command prints the interpreted settings. A trace records each year’s assumptions, orders, service costs, households, regional incidence, land and inherited obligations.

```bash
python3 -B -m society --profile shared --future rapid --trace shared.json
python3 -B -m society --design commons-110 --future compound
python3 -B -m society --profile private --change '{"public":0.45,"worker":0.4}'
python3 -B -m society --profile worker --drivers '{"oil":1.2,"inflow":1.4}' \
  --change '{"delivery":"independent","paths":{"week":[[2027,40],[2040,28]]},"portfolio":{"care_visits":0.35,"ecology_reeds":0.2,"learning_tutoring":0.45}}'
```

Edit a copy of the [catalogue](activities.csv) and pass `--catalogue path.csv` to test another service. Use [settings](design.json) and [future paths](futures.json) as examples. The [national experiment interface](../EXPERIMENTS.md#input-domains-and-worker-payments) also accepts deflation, currency appreciation and employee sharing after workshop obligations. Sampling suggestions never override input validity or the available reallocation budget.

For the full campaign, use a virtual environment and the [research dependencies](requirements.txt). Use `--output /path/to/new-study --count 64` instead of `--check` on the campaign command for a separate, smaller run. Change the objective list to explore a different frontier.

```bash
python3 -m pip install -r society/requirements.txt
python3 -B -m society.campaign --jobs 4 --check
python3 -B -m society.analysis --check
python3 -B -m society.analysis --axes secure_h habitat_pct
python3 -B -m society.screen --check
python3 -B -m society --design worker-134 --future compound --verify
python3 -B -m society.public --check
python3 -B -m society.explore --check
python3 -B -m society.receipt --check
python3 -B -m unittest discover -s society
```

For a new publication, omit `--check` on the generators. Rebuild campaign, public rows, reader, analysis, sensitivity and receipt in that order. Review the written results separately when assumptions change. The released analysis checks for 384 designs per family. The campaign generator accepts other counts.

A DuckDB query against the [local archive](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/society/results.parquet) can isolate cases that retain services under the compound shock.

```sql
SELECT design, secure_h, care_gap_h, imports_m, grants_m, transition_m
FROM read_parquet('society/results.parquet')
WHERE future = 'compound' AND status = 'ok' AND service_m > 0
ORDER BY secure_h DESC, design LIMIT 10;
```
