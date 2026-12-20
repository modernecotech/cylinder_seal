# Iraq’s development atlas

> **Earlier study · 2027–2051.** Trace employment, household bills and funding across places. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

**[Follow one local investment through Iraq’s national accounts](../coupled/)**. The [offline development explorer](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/coupled/index.html) traces Baghdad care, Nineveh mills and Hammar Marsh restoration through households, funding, displaced work and future obligations. [Read the four-page report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/coupled/output/pdf/iraq-coupled.pdf) for the conditions that reverse the gains in 4,608 matched simulations.

**[Save the interactive atlas and open it offline](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/atlas/index.html)** in English, العربية or کوردیی سۆرانی. Choose a place on the map, compare two programmes, then change the year or the external conditions. The reader works without a server. It includes a text download of the comparison. Arabic and Sorani translations await local review.

[Four-page illustrated report](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/atlas/output/pdf/iraq-atlas.pdf) · [Local evidence](REGISTER.md) · [Programme requirements](opportunities.csv) · [Change one assumption](experiments.csv) · [3,072 designs](comparison.csv) · [Model and replay](METHODS.md)

**Where should the next investment go?** In the central simulation, Dhi Qar’s 2051 service access index reaches 63.7 under restoration and 63.0 under industry. Their environmental consequences differ sharply. The restoration case reaches 79.0 on the habitat index and withdraws 298 million m³ over 25 years. Industry reaches 28.6 and withdraws 1.8 million m³. Those numbers describe programme activity. Actual marsh condition and locally available water require field measurements.

- **العربية** — اختر محافظة وقارن مسارين للتنمية. غيّر السنة أو ظروف المياه والطاقة لترى أثر الخيارات على السكان والبيئة والإنفاق العام.
- **کوردیی سۆرانی** — پارێزگایەک هەڵبژێرە و دوو ڕێگای گەشەپێدان بەراورد بکە. ساڵ یان دۆخی ئاو و وزە بگۆڕە و کاریگەرییەکان لەسەر خەڵک و ژینگە ببینە.

## Start with the place

The [1,950-row register](inventory.csv) covers 18 census reporting areas with a combined 46,118,793 residents. Halabja is included with Sulaymaniyah for census comparisons. The 19 original [climate observations](../inputs/climate.csv) remain available. Each register entry gives a year, unit, source, status and uncertainty note. [Household evidence](LABOUR.md), [production and plant records](PRODUCTION.md), [heritage and wetland references](sites.json) and [electricity and solar coverage](REGISTER.md) have different boundaries. The register preserves 90 unknown values. In particular, the federal crop, industrial and electricity tables leave gaps for Duhok, Erbil and Sulaymaniyah. The simulation uses disclosed proxies.

| Place to try | What to compare | What to look for |
|---|---|---|
| Dhi Qar | Restoration and industry, 2031 to 2051 | Treatment takes time. Additional withdrawals can reduce water reaching southern habitats. |
| Nineveh | Industry under central conditions, drought and the joint shock | Compare inherited harvest, installed handling capacity, usable capacity and grain saved after sales and transport. |
| Baghdad | Learning and care versus the combined programme | The full proposed railway is already in the common account. In 2051 the alternatives relieve up to 38.9m and 25.5m hours of care respectively. How people use those hours remains unknown. |
| Basra | Combined programme, then increase the weight of Basra’s bids | A stronger local outcome can displace other places’ contracts. See the matched experiment below. |

## What changes across Iraq?

These eight **simulated** pathways share the same national accounts. Activity begins after commissioning. Access, habitat and culture are illustrative indices from 0 to 100. A score of 100 is a model ceiling. It cannot establish universal access or a fully preserved heritage site. Grain measures annual losses avoided in 2051. Water and payments accumulate from 2027 to 2051. Gross payments include principal and interest in constant model dollars.

| Central conditions | Access | Habitat | Culture | Grain, thousand t | Fresh water, million m³ | Payments, $bn |
|---|---:|---:|---:|---:|---:|---:|
| No new programme | 52.85 | 31.09 | 42.76 | 0 | 0 | 0 |
| Maintenance | 67.95 | 30.09 | 42.76 | 0 | 45 | 29.41 |
| Restoration | 63.40 | 80.22 | 53.45 | 127.5 | 1,157 | 29.80 |
| Industry | 63.64 | 29.62 | 42.76 | 159.7 | 58 | 30.61 |
| Learning and care | 67.45 | 30.52 | 89.11 | 0 | 69 | 30.94 |
| Shared automation | 65.42 | 29.91 | 42.76 | 91.9 | 74 | 30.25 |
| Combined | 65.38 | 55.58 | 48.66 | 105.8 | 192 | 31.14 |
| Conservation | 60.06 | 84.22 | 100.00 | 0 | 1,817 | 21.60 |

[All 5,472 place and national snapshots](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/atlas/public.json) cover 2031, 2040 and 2051 in [twelve common futures](../society/futures.json). The conservation package also restores land, which accounts for much of its water requirement. Zero grain savings means the programme provides no new grain handling. Existing production continues.

**Stress changes the picture.** Under the joint shock, the combined programme’s 2051 access index falls from 65.38 to 13.85 and grain saved falls from 105,780 to 8,281 tonnes. Lower national service, lower oil receipts, heat, water scarcity and more costly purchases occur together. Use a single-change comparison to investigate a particular cause.

## Who gains and who gives something up?

Each row changes one assumption relative to the same combined pathway. The [matched tables](experiments.csv) include every area, national totals, the JSON override, two futures and all three reporting dates.

| Assumption changed | Simulated effect in 2051 under central conditions | Other consequences |
|---|---|---|
| Give Basra bids three times their usual weight | Basra access rises from 66.06 to 78.08. Its annual programme income rises from $9.51m to $20.87m. | Baghdad’s programme income falls $2.72m. Nineveh saves 3,001 fewer tonnes of grain and the national reduction is 9,656 t. |
| Start restoration in 2027 instead of 2032 | The national habitat index rises from 55.58 to 61.99. | Cumulative fresh withdrawals rise from 191.8m to 356.8m m³. |
| Open care orders in 2027 instead of 2032 | Annual care hours potentially relieved rise from 77.9m to 81.1m. | Habitat falls from 55.58 to 54.90. |
| Remove project loans | Closing project debt falls from $905m to zero. Access changes from 65.38 to 65.35. | Borrowing brings some orders forward. Loan payments also compete with later purchases. |

**Financing and inheritance.** The combined case redirects $28.75bn of existing investment authority over 25 years. It uses $2.69bn in new project loans, leaves $0.30bn unused and pays $31.14bn including debt service. It imports $6.83bn of equipment. The 2051 stock requires about $530m of upkeep at annual contract rates and $6.70bn for its next replacements. Discounted to 2027, that next replacement cycle costs $2.69bn at 3% and $0.85bn at 7%. Its timing is in the replay ledger. No funding after 2051 is assumed.

## Searching across different priorities

The [full archive](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/atlas/results.parquet) contains **36,864 deterministic results**. The [society experiment](../society/) supplies the 3,072 design IDs. This study translates selected institutional choices into the location, timing, ownership, skills and financing of regional orders. The two experiments answer different questions. Adding their budgets, care hours or benefits would double count overlapping programmes.

Across twelve futures, **1,188 designs** are on the [five-objective frontier](comparison.csv). For each such design no other design matches or improves all five outcomes and strictly improves one. There is no universal winner. The five objectives are the lowest national access across futures in 2051, mean grain saved, mean habitat, mean culture and the highest discounted programme cost including first renewal. The means describe this set of futures. They carry no real-world probability interpretation.

| Prioritise | Design | Programme | Mean grain saved, thousand t | Mean habitat index |
|---|---|---|---:|---:|
| Highest mean grain savings | worker-187 | Industry | 149.8 | 26.40 |
| Highest mean habitat score | concentrated-042 | Restoration | 118.3 | 75.36 |
| Best worst-case service access | universal-056 | Learning and care | 0 | 27.20 |

The names identify whole packages. They do not isolate the effect of ownership. All cases completed. **172 cases deferred some upkeep**, all in the oil shock. None ended with overdue project payments under the assumed priority of debt service. This says little about wider sovereign solvency. A funding freeze, changes in demand or less available skilled time can reverse a result.

## Try a different design

Run from `national/` with Python 3.13. The saved HTML needs no installation.

```sh
python3 -m pip install -r atlas/requirements.txt
python3 -B -m atlas --path industry --future drought --area Nineveh
python3 -B -m atlas --path combined --area Basra --change '{"location":{"Basra":3}}'
python3 -B -m atlas --area "Dhi Qar" --change '{"starts":{"restore":2027}}' --trace my-rivers.json
python3 -B -m atlas --design worker-187 --future compound --verify
python3 -B -m atlas.campaign --weights '{"min_access_pct":2,"mean_habitat_pct":1,"max_cost_m":1}'
```

[Methods, limits and verification](METHODS.md) explain the equations, annual ledger, changing dates, testing a single place and rebuilding the release. [Source and output hashes](receipt.json) bind the results to the shared components. The highest priorities for validation are actual local project costs, service interruptions, water rights and return flows, plant availability, condition of habitats and historic sites, and what households themselves report about care.
