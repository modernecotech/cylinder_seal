# Why can free time rise while secure time falls?

[Calculator](../engine/contracts/living.py) · [Tests](test_living.py) · [Earlier society study](../society/README.md) · [Household survey notes](../atlas/LABOUR.md)

**Service access is the main reason for the decline in the earlier mixed example.** Under those assumptions, the average adult's free time grows from 72.44 to 73.06 hours a week. The part of that time with secure essentials falls from 40.75 to 26.81 hours. Holding just the service access denominator at its starting value gives 37.27 hours in 2051. Providing services for the extra residents would still require staff, money and supplies.

## What changed in the earlier simulations?

These are **matched replays of the society experiment**, separate from the new local projects. Each column after the original results changes one assumption. All figures are simulated weekly secure hours per adult, including adults without a paid job.

| Earlier scenario | 2027 | 2051 | 2051 with 2027 population divisor in access | 2051 with 2027 inherited access | 2051 with 2027 inherited income bands |
|---|---:|---:|---:|---:|---:|
| Central, mixed | 40.75 | 26.81 | 37.27 | 38.02 | 29.37 |
| Rapid automation, private returns | 41.00 | 19.79 | 27.79 | 28.36 | 23.00 |
| Rapid automation, shared returns | 41.07 | 31.17 | 42.20 | 42.99 | 35.50 |

The [national calculation](../model.py) combines water connections, water shortages, service funding and electricity for essential uses. It also divides access by population growth above the starting level. In these runs population rises from 46.12 to 69.00 million and the inherited access index falls from 84.94% to 55.44%. The index is a model assumption about service availability. It does not measure the share of Iraqi families actually served.

- **Population divisor** changes only that final division. It multiplies inherited access by the ratio of current to initial population, leaving about 82.95% in 2051. Actual simulated population, care needs, physical shortages and upstream payments stay on their original paths.
- **Inherited access** holds the entire incoming index at its 2027 value. The society programme can still add services. This test and the divisor test overlap.
- **Income bands** replaces the three incoming amounts per adult with their 2027 values each year. The society model recalculates work, paid services, taxes and distribution. This does not hold each household's final cash fixed.

The tests diagnose arithmetic and behavioural assumptions. They supply no extra resources to the national model. Adding up the gains would double count effects. The private example still loses over 12 weekly hours even at its initial access rate. Its [published group accounts](../society/two-iraqs.json) show lower-income adults and carers below the affordability test by 2051. In the shared example the same access experiment more than restores the initial secure time. Ownership, care priorities, levies and control over released time all differ between those two cases.

## How much does the assumed basket matter?

**Observed survey estimates.** The detailed 2023–24 Iraq Household Socio-Economic Survey reports national monthly spending at market prices of IQD 284,600 per person. Food and non-alcoholic drinks account for IQD 89,500, and housing, water, electricity, gas and other fuels account for IQD 61,700. See [IHSES3, table 10-1, p. 296][spend]. Monthly income averages IQD 201,400 per person in [table 8-1, p. 261][income]. The [earlier national inputs](../inputs/anchors.json) retain IQD 248,600 and IQD 201,300 respectively from the [ministry announcement](https://mop.gov.iq/archives/29726). The reason for the difference requires reconciliation. A difference between survey income and spending cannot by itself establish unpaid needs or household borrowing.

**Conversion assumptions.** The [census and currency inputs](../inputs/anchors.json) imply 1.55997 residents per adult aged 15+ and 1,300 IQD per model dollar. At the start, the assumed annual USD 1,860 per adult translates to about IQD 130,874 per person per month. The annual base incorporates children through a further adjustment of 22% per additional dependent relative to 0.5 dependents per adult. Here dependents are residents under 15.

```text
d = residents / adults - 1
monthly IQD per person = annual base USD × (1 + 0.22 × (d - 0.5)) × 1300 / (12 × (1 + d))
```

The [2025 Iraq Voluntary National Review, figure 6, p. 39](https://mop.gov.iq/documents/SustainableDev/SummeryResearches/volrep.pdf#page=58) shows a 2024 poverty line of IQD 136,601 and a national poverty rate of 17.5%. The figure labels the amount in thousands of dinars. For a **conditional comparison** we interpret it as monthly per person. Another comparison uses only the two survey spending categories above. Reversing the conversion at the starting population mix gives the base amounts below. Each alternative keeps the original dependency adjustment in later years. Table entries are **simulated secure hours per adult per week in 2051**.

| Basis | Base USD per adult per year | Central, mixed | Rapid, private | Rapid, shared |
|---|---:|---:|---:|---:|
| Low sensitivity value | 1,300 | 36.73 | 29.51 | 44.46 |
| Original assumption | 1,860 | 26.81 | 19.79 | 31.17 |
| Poverty line if monthly per person | 1,941.40 | 25.69 | 18.79 | 29.65 |
| Average food and housing group spending | 2,148.88 | 22.84 | 16.22 | 26.30 |
| High sensitivity value | 2,450 | 18.54 | 12.49 | 21.11 |

**Unresolved.** Average expenditure includes choices and constraints. A partial basket omits transport, healthcare and other essentials. The conversion has no regional price correction, purchasing-power adjustment or independent 2027 price survey. The official poverty measure and the model's combination of cash, access and care have different definitions. The comparison cannot identify an adequate minimum or validate the model's synthetic household distribution.

## How the integrated local calculation works

[The household function](../engine/contracts/living.py) receives annual disposable income **after** the local accounts have settled. It redistributes that same total. It never reruns the earlier society programme to fund a local service.

1. **Incidence.** The [society model](../engine/social/economy.py) splits adults into lower income (17.5%), care responsibilities (15%), middle (47.5%) and owners (20%). The care group's reference income is 72% of the original middle band. The remaining middle group takes the balance. These group labels and weights are synthetic. Local baseline cash and residual changes follow those income proportions. New wages use relative labour weights of 1.25, 0.60, 1 and 0.90, normalised across adults. Lost wages follow inherited income weights. The shared fraction of the change in surplus goes equally to adults, the remainder to owners. Losses use the same split. Negative group cash stays visible and fails the affordability test. No automatic loan fills the gap.
2. **Work.** Annual net paid hours divided by adults and 52 change a 14-hour weekly average. The input already includes displacement from automation. Continuing work follows inherited income weights, up to the smaller of actual paid hours and 14 times the unautomated share. Additional work follows the labour weights above. The [default assumption](../society/design.json) makes 42% of lost hours freely usable. The remaining 58% is involuntary idle time. These assumptions describe the modelled tasks across all adults. They cannot infer an employed individual's workweek.
3. **Care.** Weekly needs start at 6, 20, 5 and 4 hours by group, scaled by `0.75 + 0.5 × d`. Effective annual care relief is distributed in proportion to need and capped at that need. Excess stays visible as `unused_care_h`. Households supply chosen care first, up to 2, 5, 2 and 1 hour respectively, then imposed care up to 6, 12, 6 and 5 hours. The remainder is unmet. Chosen care is part of free time. Effective outside help satisfies a need without adding hours to the week.
4. **Security.** The basket is multiplied once by the local price factor and the dependency adjustment. Within each group spending power is assumed uniformly distributed between 55% and 145% of mean disposable cash. The share clearing the basket is multiplied by actual service access and the fraction of care needs met. That product assumes conditional independence inside the group. Multiplying by the group's free time gives its secure hours. Aggregation averages group results by adult shares, including people with zero secure time.

For every group, 77 personal and domestic hours plus paid work, travel, imposed care, involuntary idle time and free time total 168. Chosen care must fit within free time. The calculator rejects impossible weeks and paid hours below zero. USD totals in millions and adults in millions cancel to USD per adult. Changes in paid work and available care enter as total annual hours. Returned hours are weekly per adult and percentages run from 0 to 100.

## Reproduce the comparisons

From `national/`, run the following commands with the standard Python library.

```sh
python3 -B -m coupled.living
python3 -B -m unittest -q coupled.test_living
```

The first command prints the conversion and all 25 annual rows for each of the three earlier cases. The tests compare both rapid trajectories to all 50 published records and verify group cash, weekly time and care, signed losses, automation, ownership and sensitivity to costs. Neither command rewrites the earlier study.

[income]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=285
[spend]: https://krso.gov.krd/content/upload/1/root/%D9%85%D8%B3%D8%AD-%D8%A7%D9%84%D8%A7%D8%AD%D8%B3%D8%A7%D8%B3-%D8%AA%D9%82%D8%B1%D9%8A%D8%B11.pdf#page=320
