# Which investments improve everyday life in Iraq?

[Explore 168 budgets offline](iraq-wellbeing.html) · [Summary](data/iraq-wellbeing.csv) · [Year-by-year data](data/iraq-wellbeing-years.csv) · [Failed commitments](data/iraq-wellbeing-infeasible.csv) · [National reader guide](../national/README.md)

**Plan 054 is a candidate for further testing.** With the same population, prices of equipment and technical assumptions as the [previous technology plan](iraq-human-development.md), it improves average household purchases, care, learning and culture. Its cost is about 34 more hours of paid and voluntary work per adult each year on average over the transition. The model cannot tell us who enjoys more free time. It also leaves 48 early months of basic shortfalls. This is a material failure against the goal of secure living without compulsory work.

The [transition comparison](transition-income.md) revisits the early shortages under a different order of settlement. Its budget and timing tests are separate from the 168 budgets here.

## How the search works

The [search](../scripts/wellbeing.py) settles the national economy month by month. It uses births falling by 1% annually, the same buyer pool and the same eight-year equipment rollout for the budget comparisons. All money amounts use 2024 dollars unless marked otherwise. The model compares offers, then pays only what can be funded and supplied.

- **120 combinations** vary investment offers of 42%, 45%, 48%, 50% and 55%, export floors of 15%, 21%, 30% and 45%, care budget shares of 40%, 50% and 60%, and retention of 60% or 100% of the original tooling allocation after 2035.
- **48 additional combinations** start with a 48% investment offer and test 50%, 55%, 60%, 65%, 70%, 80%, 90% and 100% from 2033. They vary the export floor across 15%, 21% and 30%, the care share across 50% and 60%, and retain the tooling allocation. Names such as “After ramp 80-15-60” list these three percentages. These are sample points. The engine accepts other percentages.
- **23 further runs** include the previous plan, isolated changes in service constraints, and disruptions. Of the 191 paths, 190 settle through 2050. The zero supplier tooling test lacks $641m to cover protected production commitments in January 2050. The search preserves this failure separately. Unexpected accounting errors stop the run.

For each budget, the comparison asks whether average GDP and purchases per person, conditional HDI, hours of care, learning and culture, and the lowest FX balance match or exceed the previous plan. It also checks that the average housing shortfall, months of unpaid basic orders, and peak year-end arrears do not rise. Each year has equal weight. The criteria filter the list after all simulations have run. Select **All budget combinations** to remove the filter. No preference weights or combined happiness score determine the ranking.

Plans 051–054 pass these ten comparisons. All four require more average time in paid work and public volunteering. Plan 054 keeps the tooling share and favours care. Plan 052 directs a larger share of the same service budget toward other services. The two plans produce nearly identical household purchases. Their different results for culture and teaching are a public choice. The selection is conditional on these assumptions and this sample of policies.

## What the former limits were doing

| Previous rule | Change in the service comparison | What still constrains delivery |
| --- | --- | --- |
| Only 85% of eligible output could be delivered | Remove the blanket haircut and allow delivery losses as a sensitivity | Paid work, power, water, volunteer consent and funded invoices |
| Services could use at most 14 kg of materials per adult annually | Price all material quantities at the existing cost and include them once in the FX invoice | Available FX, the import price and actual service budget. Supplier availability is assumed at that price. |
| Three paid service hours per adult per week | Use hours supported by the existing payroll and voluntary reassignment | Staff time after automation, within actual paid hours. Restoring the old limit alone makes little difference. |
| New service funding limited to a fraction of the old capital budget | Request the population-adjusted target | Treasury settlement, utility access and competing commitments |
| Reserve a fixed 16% of the service purchase for imports | Quote foreign inputs for the staffed order and settle only the affordable amount | Existing production contracts have priority. An imported part or material is charged once. |
| Spare parts orders barred below $3bn of FX | Allow bidding at any cash balance | Actual imported bills still need funds. Strict import policy continues to block the orders. |
| Export and tooling offers restricted to narrower ranges, and tooling cut by 40% after year nine | Accept shares from 0 to 100% and let later tooling retention vary | Competing proposals share the same residual capital. Market reach, prices, construction delays and maintenance remain explicit. |

The [service orders](../national/iraq/life/services.py) still use 94 contract lines. In Plan 054, 2050 service deliveries cost $16.15bn, including $3.31bn in FX. Materials account for $315m of that FX and about 1.05m tonnes. These are components of the existing [monthly accounts](../national/SETTLEMENT.md). The 60% care share limits how much of the service budget can be committed to care. The 15% export floor applies to eligible expansion funding, subject to the earlier 35% launch offer through 2031. Retaining 100% of the tooling allocation means continuing the original 45% share of eligible residual domestic funds.

## What reaches households?

| Plan 054 | Purchases per resident | Care hours per adult | Paid hours per adult | Volunteer hours per adult | Conditional HDI | Outstanding basic claims, tn IQD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | $2,513 | 57.8 | 439.4 | 35.9 | 0.696 | 100.9 |
| 2030 | $4,126 | 60.7 | 244.2 | 37.2 | 0.711 | 251.4 |
| 2035 | $5,246 | 60.0 | 88.5 | 38.1 | 0.738 | 245.2 |
| 2040 | $10,750 | 58.7 | 72.6 | 39.2 | 0.793 | 0 |
| 2045 | $23,974 | 57.4 | 79.6 | 39.7 | 0.829 | 0 |
| 2050 | $53,234 | 56.2 | 97.6 | 39.9 | 0.855 | 0 |

Current basic claims clear from 2031. Settling past obligations later cannot restore missed consumption. The 2050 basic and extra purchases for four residents average 9.85 million IQD per month at opening prices. Extra purchases depend on deliveries. Annual household use also includes purchases from earnings, retained income and savings.

**A larger investment offer can reduce what households receive.** Holding the export floor at 15% and care at 60%, offering 80% after the ramp gives $112,772 of 2050 purchases per resident and 274 recorded hours per adult. A 100% offer gives $83,676 and 328 hours. Both fall below $3bn of available FX during the transition and have 49 months of shortfalls. An offer can exceed the invoices that can actually clear. The results depend on the model’s capital costs, aggregate conversion of new facilities to output and buyer demand. These extreme GDP values need external validation.

**Robustness matters.** Under Plan 054 the slower automation comparison reduces purchases to $21,612 per person. Suppressing extra withdrawals from savings reduces them to $26,854. A chip disruption gives $35,503. With zero volunteer shifts the public service covers only 10.0% of estimated care need. Distinguish the sensitivity rows prefixed “054” from those changing only the service procurement case.

## How to judge progress and happiness

The earlier order-based score rewards fulfilment of approved contracts. A restricted budget can shrink that denominator. The new [care calculation](../national/iraq/life/human.py) estimates total need using the existing household workload assumptions and changes in the dependent population. The public target is 18% of this need. In 2050 Plan 054 provides 56.2 equivalent contact hours per adult against a target of 59.9 and estimated total need of 332.9 hours. It delivers all approved orders, reaches 93.8% of the public target and meets 16.9% of estimated need. Family care and other providers remain unmeasured. The rest cannot be classified as unmet from these data.

The new HDI sensitivity uses progress against the public care target in the health calculation. It retains the [existing UNDP index arithmetic and simulated outcome assumptions](iraq-human-development.md#put-health-and-education-beside-income). It first reaches 0.800 in 2041. The earlier order-based version gives 0.856 in 2050 and the revised version gives 0.855. Learning still depends on funded orders. Report absolute service volumes alongside both scores, particularly when teaching budgets change.

The [World Happiness Report 2026 statistical appendix](https://files.worldhappiness.report/WHR26_Statistical_Appendix.pdf#page=28) reports Iraq’s 2023–2025 life evaluation at 5.212 out of 10. This observation is separate from the simulation. Future readings require surveys. Follow the [OECD guidance on subjective well-being](https://www.oecd.org/content/dam/oecd/en/publications/reports/2025/10/oecd-guidelines-on-measuring-subjective-well-being-2025-update_b957f42e/9203632a-en.pdf#page=34) to track satisfaction, sense of purpose and feelings over time. Ask residents about control over their hours, unmet care, social connection and involuntary joblessness as well. Compare results by location, age, disability and employment situation with uncertainty intervals.

Paid time is annual paid full-time equivalents multiplied by 1,600, divided by the working-age and older population. The voluntary measure covers public service shifts. Neither includes household duties, travel or all unpaid work. Service quantities use conventional contact-hour equivalents. They must never be added to the time spent delivering them. An average across all adults cannot describe a particular person’s working week or prove that shorter hours are freely chosen.

## Reproduce

From the repository root with Python 3.13, run the following commands. Omit both `--check` flags to regenerate the data, offline reader and national record comparison. The search uses four workers by default. Use the reader’s **Save inputs** button to replay any completed case individually.

```sh
python3 -B scripts/wellbeing.py --check
python3 -B scripts/wellbeing_reader.py --check
(cd national && python3 -B -m unittest test_wellbeing)
python3 -B national --economy --terms iraq-terms.json
```
