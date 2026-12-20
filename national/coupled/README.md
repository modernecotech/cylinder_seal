# What would it take to improve everyday life?

> **Earlier study · 2027–2051.** Follow a local project into shared budgets and household accounts across Iraq. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

**[Save the development explorer](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/coupled/index.html)** and open the HTML file offline. Choose a place, change the proposal, year or future, inspect local evidence and compare the national consequences. The same numbers appear in English, العربية and کوردیی سۆرانی. The translations need local review.

[Four-page report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/coupled/output/pdf/iraq-coupled.pdf) · [Follow Baghdad year by year](baghdad.csv) · [National trajectories](trajectory.csv) · [Change a single assumption](sensitivity.csv) · [Calculation and replay](METHODS.md) · [Source and result hashes](receipt.json)

**Under the central assumptions, only the largest of three service targets improves secure time between 2027 and 2051.** That plan redirects $187.28bn of investment over 25 years. It falls short if each dollar buys only 65% of the assumed service. No design improves secure time in all twelve futures. The figures are simulations in constant model dollars. There is no validated national spending target here.

Secure time estimates how much of an adult’s freely chosen week coincides with access to services, affordable essentials and covered care needs. It includes chosen care. Each plan starts with the full proposed Baghdad railway once, the same existing commitments and the same four-enterprise supply chain. Each order changes the accounts for Iraq, 18 reporting areas and four illustrative household groups per area together.

## Start with one place

Choose **Baghdad**, the Baghdad pilot and **2051** under central assumptions. Compare with the reference, then check 2027. [The annual record](baghdad.csv) puts the two paths side by side by year key.

1. In 2027 the first $203.00m purchase requires about 744 tonnes of steel and 3,383 tonnes of cement. A $40.60m external loan plus $172.71m of cancelled investment pays for construction, an $8.12m disposal deposit and a $2.19m fall in tax. The centres open from 2028.
2. In 2051 the model funds 150,000 places, 99m hours of care capacity, up to 1.98m travel hours saved and 95 cultural maintenance jobs. Operations cost $154.5m. Existing users give up 72 GWh and 0.87 million m³ of water. The assumed link between diversion and habitat pressure leaves about four fewer healthy hectares at Hammar than the reference. Actual attendance, journey savings and this water effect remain unknown.
3. Baghdad carers gain 0.36 secure hours per adult per week relative to the reference that year. Baghdad household income rises $34.96m while the other areas together lose $36.97m. The national change is **−$2.01m**. The pilot helps locally and slightly reduces the national average of secure time.
4. The model retires the first assets in 2040 and pays for disposal from the deposit. At the end of 2051, $58.20m of debt and $36m in retirement deposits remain. Replacing surviving assets as they expire would require $936m including new deposits. This future purchase is unfunded.

Now select **Nineveh** and the mill pilot. In 2051 the central case avoids 31,105 tonnes of losses. At $5.02m after additional haul, the grain covers only 42% of $11.90m in public operating costs, before recovering capital. Drought reduces avoided losses to 11,676 tonnes.

In **Dhi Qar**, choose the marsh pilot. The same 12.75 million m³ of project water supplies only 4.39 million m³ in suitable conditions under drought. Simulated healthy area in 2051 falls from about 172,775 ha in the central future to 29,951 ha under drought. The 180,000 ha site boundary is documented. Initial health, survival, connectivity, eligible area and repair demand are assumptions. [Regional evidence, units and gaps](REGIONS.md)

## Does life improve over time?

| Named central case | Secure hours in 2027 | 2031 | 2040 | 2051 | Service access in 2051 | Essentials security in 2051 |
|---|---:|---:|---:|---:|---:|---:|
| Reference | 40.17 | 36.43 | 30.37 | 25.18 | 55.4% | 36.7% |
| Linked pilots and $1.6bn annual service target | 40.15 | 37.42 | 32.92 | 28.03 | 61.5% | 40.9% |
| Expansion with $11.8bn annual service target | 40.15 | 43.74 | 46.66 | 46.43 | 99.99% | 67.9% |

The inherited model spreads largely fixed service capacity over a growing population. In the earlier rapid automation example, changing just the population divisor raises the shared case from 31.17 to 42.20 hours in 2051. That diagnostic supplies no additional services. [The household analysis](LIVING.md) tests income, the essentials basket and service capacity separately. The new model instead charges for expanding delivery. Its service index has a ceiling. Even near that ceiling, affordability and care leave many needs unmet.

Expansion redirects $187.28bn and displaces $126.74bn of domestic investment and later production over 25 years. These overlap. Against the reference, household income rises $54.19bn, firm cash flow falls $24.79bn and national value added rises $34.12bn cumulatively. Taxes and wages are already within the accounts. The programme leaves $224.55m in outstanding debt and $1.80bn of future capital needs. Security also varies within the country. In 2051 the lower-income group averages just 6.17 secure hours a week under expansion.

**What changes that conclusion?** The central expansion gains 6.28 hours over its own starting year. Changing only the electricity allocation from 3% to 0.3% gives a loss of 3.25 hours. Delivering 65% of the assumed services per dollar gives a loss of 1.18 hours. Raising the assumed annual return on displaced investment from 4% to 12% leaves a time gain but changes cumulative extra output to **−$8.51bn**. Measuring throughput and identifying the investments actually at risk of cancellation are priorities for fieldwork. [All ten tests](sensitivity.csv)

## Matched decisions under twelve common futures

The [384 designs](comparison.csv) cross three service targets with seven independent choices about training, electricity feeders, mill and marsh start dates, automation, sharing and regional allocation. The annual ceiling is $12.5bn in this search. The named examples above have separate settings in [policy.json](policy.json). IDs describe exactly one set of decisions across the accounts. They do not select a hidden programme.

| Future | Designs with more secure time in 2051 than 2027 | Also improve access, essentials security and healthy hectares |
|---|---:|---:|
| Recovery from early shortages | 384 | 384 |
| Abundant resources | 256 | 256 |
| Rapid automation and grid investment | 256 | 256 |
| Central | 128 | 128 |
| Slow automation | 128 | 128 |
| Drought | 128 | 64 |
| Oil shock, heat, trade disruption, faster population growth, outages, combined stress | 0 in each | 0 in each |

A gain can start from a low base. The named expansion rises from 16.89 to 19.33 hours in drought, well below the central reference in 2051. Oil and combined stress leave unresolved national financing in every design. Completion of a run certifies neither feasibility nor welfare. These counts carry no probability weights.

Across 192 otherwise matched pairs in the central future, sharing all additional surplus raises the change in secure time by 0.13 hours a week on average. More automation helps 96 pairs and hurts 96. [See the paired changes](contrasts.csv). Sixty designs lie on the [five-objective frontier](METHODS.md#matched-decisions). None dominates on every measure.

The [4,608 run records](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/coupled/results.parquet) and [replay instructions](METHODS.md) support independent checks. The [atlas](../atlas/) and [society study](../society/) remain separate historical experiments. This release combines three specific local systems with funded national services. It leaves background prices, credit supply and population paths conditional. It does not solve every market or integrate all earlier templates.
