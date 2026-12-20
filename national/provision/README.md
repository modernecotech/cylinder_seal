# What can people count on without wages?

> **Earlier study · service and ownership experiments through 2051.** Compare the earlier fixed-output experiment, service credits and the Samawah workshop reconstruction. The results below use the original model. [Read the current guide](../../GUIDE.md) or [restore the study for replay](../../archive/README.md#restore-the-source-and-outputs).

**[Open the offline comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/provision/index.html)** · [Economic principles and development plan](../../docs/economic-principles-and-development-plan.md) · [Change assumptions](design.json) · [National accounts](../development/)

Start in **Work & ownership**. Imagine 1,000 people producing the same output with 20% of their original hours. Who gets the other 80%? Does a bigger stake in the machines help someone without a job? Change the year, reserve service funding, then set profit to zero.

The Iraq view uses the existing national settlement. The organisation, workshop and water plant are separate hypothetical experiments. Never add their flows to Iraq’s accounts.

## A fixed-output experiment

The standard example automates 80% of 1.6 million annual hours. The combined response allocates 512,000 hours to shorter weeks on unchanged pay for those hours, 256,000 to other work and 512,000 to lost paid hours. The remaining 320,000 hours produce the original goods. Hours are divisible. This says nothing about how many people lose a job.

With $800,000 a year in public funds, continued margins and investment first, a resident without wages, private assets or worker rights has the following share of one essential bundle covered.

| Arrangement | Year 1 | Year 25 | Direct services in year 25 | Resident stake after 25 years |
| --- | ---: | ---: | ---: | ---: |
| Private-led | 38.53% | 32.83% | 21.87% | 11.24% |
| Mixed ownership | 32.05% | 43.44% | 21.00% | 37.51% |
| Worker cooperative | 38.53% | 32.83% | 21.87% | 11.24% |
| Universal + shared | 25.58% | 54.04% | 20.12% | 63.78% |

The cooperative also builds a 52.46% worker stake. Its members receive more than the non-member shown here. Membership cannot be assumed for everyone.

**The timing changes the answer.** The shared plan first beats the private-led plan on annual coverage in year 6. Cumulative coverage first exceeds the private-led total in year 12, weighting every year equally. A lost year of schooling or essential care cannot simply be repaid later. Reserving 20% of each resident’s bundle before investing lifts first-year shared coverage to 34.78% but reduces year 25 coverage to 41.01%. Set public funds to $100,000 to see the reserve fail.

**The ranking can reverse.** With zero profit, the shared plan covers 24.75% in year 25 against 26.91% under private-led investment. Cheaper goods help both. Spending more on shares still displaces service orders, and neither fund receives a dividend. These results depend on the specified prices, funding, demand and renewal rule. They do not establish a national policy ranking.

### Follow the accounts

[Production and ownership](economy.py) hold plant at $10m and output at 6,000 divisible bundles for 2,000 residents plus other buyers. The initial price is $2,000 per bundle. Opening pay is $8,000 for 1,600 hours per worker. Other inputs cost $2m plus up to $1m proportional to automation. An $800,000 annual capital charge returns the principal of the retiring 8% to opening owners.

1. Divide released hours among paid time off, reassignment and lost pay. Only lost pay reduces payroll. Reassignment carries no assumed financial return. The six choices in [design.json](design.json) include cost cutting, shorter weeks, reassignment, sharing income, lowering prices and a combination.
2. Deduct automation cost from payroll savings before sharing incremental gains. In the combination, half the net gain cuts prices. Half the remainder goes to a contract split equally between residents and the original workforce. The balance and ordinary profit pay opening owners. Full competition here passes all margin to buyers, including the contractual pool.
3. The public buyer has a fixed outside budget plus the principal returned to its fund. It targets 10%, 40%, 10% or 70% of replacement investment respectively. Under the reserve option it sets aside up to one fifth of each resident’s bundle first. All residual funds buy services up to the full need. Public orders displace commercial orders one for one.
4. The cooperative targets an additional 60% of replacement plant. It can reinvest retired principal and take up to 8% of current payroll. Private savers finance unsubscribed replacement. Each closing share equals 92% of its opening stake plus new subscriptions divided by total plant. There is no transfer of continuing assets.
5. Divide annual service orders and equal cash by the population. Count at most one bundle per resident, with direct services credited first. Annual wage, worker, private and universal receipts are distinct. The model assumes the budget, private financing and external demand are available. It omits taxation, risk premia, regional distribution and feedback from lost wages to demand. The [development simulation](../development/METHODS.md) addresses several of those mechanisms.

## What can a resident count on?

[Coverage](./__init__.py) checks the [development receipt](../development/receipt.json) and reads 375 observations from [national.csv](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/development/national.csv). The five plans use the same service rules, starting technology, treatment of work and protection. Only financing and ownership arrangements change. Match the same future and year, including the two shocks. Later conditions can diverge.

The national basket is an **assumed $2,000 per resident per year** in constant model USD, separate from the development study’s per-adult basket. It represents needs, including public services. It is neither a poverty line nor a measured cost of living.

- Service value is the smaller of the amount paid and the target multiplied by the national access index, divided by population after converting millions to dollars. Access already includes funding, so multiplying paid spending by access again could apply the funding shortfall twice. Credit all, half or none of this estimated value.
- Cash is the **paid** resident trust distribution divided by population for public purchases, the levy fund or the active temporary contract. Employee membership, private capital, unexercised rights, wages and transition compensation do not qualify.
- Combined coverage credits cash against the remaining basket only. Cash presumes purchasable supply. Report service value separately because it is a proxy. The estimate excludes unclassified income and other benefits whose eligibility cannot be identified here.

Under reference conditions in 2051, estimated services are $205.66 per person. Public purchases add $22.49 in equal cash, taking estimated coverage from 10.28% under private ownership to 11.41%. With no value credited to the service proxy, only 1.12% remains in the public-purchase case. Public debt is about $1.98bn higher. The household survey gap, unequal delivery and unknown quality prevent an inference about actual Iraqi living standards.

## Samawah

The workshop is a **reconstruction from the proposal’s two reported rows**. The original interactive file and its 9,690-case verification were unavailable. The following is one consistent specification. Other costs and payment schedules could produce the same two observations.

There are 1,000 repair slots, 800 local needs and up to 400 prepaid export orders. At IQD 1,300 per dollar, local repairs cost IQD 390,000, exports earn $500 and replacements cost $600. Assume $150 of parts per repair, IQD 171m in fixed costs, IQD 390m of public purchasing authority and $50,000 of opening FX. Dollar conversion for accounting creates no new dollars.

| Rule | Exports | Local repairs | Imported replacements | Needs met | Public cost, IQD m | Surplus, IQD m |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Highest price first | 400 | 600 | 166 | 766 | 363.48 | 128 |
| Reserve local capacity | 200 | 800 | 0 | 800 | 312.00 | 76 |

[Settlement](constraints.py) books exports, pays for parts, fills local orders up to capacity and the two budgets, then imports replacements. This assumes pooled FX at the stated rate, with no credit or settlement delay. A replacement consumes public money and FX but no workshop slot. The adaptive rule tries all 401 export counts. It maximises fulfilled local needs, then minimises public spending, then prefers remaining dollars and workshop surplus.

With no opening FX, reserving slots serves 466, taking 400 exports serves 683 and **300 exports support 700 local repairs**. The $150,000 in export advances exactly funds parts for 1,000 repairs. An exporter paid only after delivery could not start this way.

## Oil and water

The fiscal check uses [December 2025 cumulative budget flows](../inputs/cbi_budget.csv) in millions of IQD. A receipts loss raises the deficit one for one at fixed expenditure. Compare the loss with investment as a scale reference. The physical check takes the smaller of available energy and annual nameplate energy at 90% availability, divides by 4.5 kWh/m³ and deducts 15% losses. Neither calculation changes the other. The [development plan](../../docs/economic-principles-and-development-plan.md) identifies the missing oil, gas, power and water links.

## Reproduce or extend

From the repository root with Python 3.12 or 3.13, using the standard library only, run any of the following.

```sh
python3 -B -m national.provision
python3 -B -m national.provision --csv national > provision-national.csv
python3 -B -m national.provision --csv transition > provision-transition.csv
python3 -B -m unittest discover -s national/provision -t national
python3 -B -m national.provision --check
python3 -B -m national.provision --build
```

The national export uses full service credit. The transition export has 33,600 annual rows covering four institutions, six responses, seven automation rates, two public budgets, two margin settings, two service priorities and 25 years. Fractions are in [0, 1] except columns marked `_pct`. Hours and dollar amounts in the organisation are annual totals except for the price per bundle. National figures use annual USD per resident, billions of USD for columns marked `_bn`, weekly hours per adult for chosen and idle time, and hectares for the habitat site.

The [tests](test_provision.py) check every transition row and 567 workshop input combinations, including the two stated outcomes, capacity, public spending and dollar balances. The offline reader contains selected snapshots and the full annual comparison of shared and private-led coverage. After editing assumptions, rebuild the reader and review the resulting changes, including explanatory text and control ranges in [the template](template.html).
