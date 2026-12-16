# How much work would a more productive Iraq require?

The national reader opens on [Basket first](../docs/transition-income.md). The earlier [Plan 054](../docs/iraq-wellbeing.md) extends [Iraqi AI, robotics and human development](../docs/iraq-human-development.md). Its task accounts distinguish local engineering, imported parts, paid maintenance, support income for residents and capacity under Iraqi management. The social comparison tracks the time reassigned to public services and the conditional HDI. Select **National automation** for the technology comparison on this page. Move the year from 2027 to 2029 to see equipment ordered, stages paid and power delivered. Expand the task table to see which hours disappear and which still need people. Choose a service family to compare requests with completed visits, lessons, repairs and other deliveries.

The dashed GDP line compounds at 10% a year. Only the reader draws it. The national accounts calculate real GDP from household and public use, investment, exports and imports. Money creation, equipment capacity, time saved and volunteer hours receive no separate addition to GDP.

## What changes by 2050?

These are experiments using the population path with births falling 1% per year. The opening GDP is $274.6bn in 2026. All dollar amounts use constant 2024 prices. Paid work is in millions of full-time equivalents at 1,600 hours a year. It measures paid hours, so it cannot identify how many people choose to work.

| Experiment | Annual real growth | GDP, $bn | Annual household purchases per resident | Paid work, millions | Public contracts delivered, $bn |
| --- | ---: | ---: | ---: | ---: | ---: |
| Expand electricity and plant without task machines | 6.05% | 1,124 | $5,467 | 13.13 | 9.74 |
| Modest automation | 6.21% | 1,165 | $5,565 | 12.66 | 9.68 |
| Extensive automation | 7.14% | 1,439 | $6,103 | 10.98 | 9.49 |
| Near-total technical potential, 90% of work eligible | 10.64% | 3,108 | $11,166 | 7.65 | 9.21 |
| Same, half of private shifts available from 2035 | 6.70% | 1,302 | $5,474 | 5.15 | 9.26 |
| All work eligible, half of private shifts from 2035 | 10.67% | 3,128 | $11,322 | 3.54 | 4.50 |
| All work eligible, one fifth of private shifts from 2035 | 7.07% | 1,416 | $7,002 | 0.30 | 1.26 |
| 90% eligible, chip and software disruption | 6.74% | 1,315 | $5,814 | 11.30 | 9.53 |
| 90% eligible, no voluntary service shifts | 10.71% | 3,154 | $11,486 | 7.76 | 0.11 |

The National automation experiment reaches 10% growth in 19 of 24 years. Its modelled workload in 2050 takes 12.24 billion human hours including support, compared with 71.56 billion conventional hours at that scale of output. Annual household purchases include earnings, transfers, dividends and spending from savings. The separate living-cost test excludes wages and dividends. All four groups cover current monthly costs from 2034 and current orders clear from 2035. The model still carries $377.88bn equivalent in **earlier unpaid claims** in 2050. Those claims are separate from issued money.

The model needs very large foreign markets to sustain that growth. In 2050 it sells $2,452.52bn in non-crude exports, including $384.26bn in AI and software products, $179.17bn in engineering and architecture, and $140.05bn in tourism and hospitality. These orders depend on hypothetical buyer pools and repeat purchases. Changing the GDP ambition from $2tn to $4tn leaves the entire output series unchanged. Across all ten population paths, the opening technology assumptions give annual growth between 10.51% and 10.73%.

**Full financial coverage leaves real questions open.** The service portfolio needs about 1.26 billion volunteer hours in 2050. With no volunteer shifts, most of its contracts lose an input and the value delivered falls to $0.11bn. Higher cash orders can fill the financial gap in the model. They do not demonstrate access to a carer or a classroom. For that reason the reader reports both orders and deliveries. Paid work can also fall when private shifts go unfilled and production is lost.

## Where the growth comes from

1. **Orders and investment.** The [terms](iraq/life/productivity.json) combine the [investment response](PROSPERITY.md#supplying-households-and-winning-repeat-orders) with the technology model. Households order the cost of living after services. Additional domestic deliveries create digital IQD under the [same monetary rules](SETTLEMENT.md). The existing investment plan rises from 13.9% towards 42% over six years. The minimum machinery import share is 40%. Under shortages the export allocation falls from 40% to 20%. Acquiring buyers, servicing purchases and meeting repeat orders cost money. Export receipts have to cover foreign inputs. The customer pool is unchanged.
2. **What needs doing.** The [national workload](development/network.json) splits private work across general tasks, operations and building at 55%, 30% and 15%. Public work splits 80% to services and 20% to training. The model uses the greater of scheduled hours or hours implied by the preceding year's realised GDP at opening productivity, adjusted for paid renewal and modernisation. This is an aggregate estimate with a one-year lag. It cannot identify every occupation in each export.
3. **AI and robotics.** The [existing twelve-task engine](engine/technology/tasks.py) prices orders from the machinery budget. Starting eligibility is 90%. The [near profile](engine/technology/tasks.json) assumes annual adoption of the full feasible gap, a capital cost factor of 0.23, an energy factor of 0.16 and a factor of 0.05 on errors, review and downtime. These are highly optimistic assumptions. Service begins the year after purchase. The accounts deduct interruptions, errors and review, and add equipment and grid support. Installation draws on paid construction hours. The older AI seat programme is disabled in these comparisons. Remaining equipment funds can buy food tools and improvements to existing plant under the study's 4% annual efficiency assumption.
4. **Electricity.** The [grid model](engine/technology/energy.py) converts the largest monthly shortfall expected at commissioning into required MW using net output after storage and losses. Demand includes population growth and operating machines. Live capacity that will still be operating and projects already committed reduce the order. There is no fixed number of sites or fixed MW allowance for this expansion. For an unserved load, the price of electricity from the old grid cannot veto construction. The separate investment study keeps its price comparison. Each stage needs actual funding, foreign inputs, crews, materials, power and water. Existing works have priority. The first 43.88 GW start in 2027 and enter service in 2029. The new fleet reaches 119.95 GW online in 2050. Flexible loads use otherwise curtailed electricity first. This assumes unusually rapid parallel construction and spreads net supply evenly across months. No site, network or contractor survey validates the schedule.
5. **Services.** The [catalogue](society/activities.csv) contributes 94 executable contracts in 12 families. Two municipal reference entries already have separate accounts. The [service engine](engine/social/services.py) uses the mixed policy, equal starting weights, care priority and independent delivery. The policy assumes 0.8 volunteer hours per adult per week and an operating factor of 0.85. Paid hours, imported and local purchases and utility use must fit the public allocations. Only delivered contract spending counts towards the household service benefit. It is a subset of existing expenditure. Domestic leisure and non-factory exports are shown separately. Non-factory exports include products outside the factory group and are a broad measure of commercial activity.
6. **Choice.** The shift comparisons change participation in private paid work from 2035. People may decline shifts without losing their entitlement. Available hours are compared with the work left after automation. Lost sales, unfilled jobs and unpaid claims remain visible. Public staffing, the task mix and service needs remain assumptions. These experiments cannot establish that a particular person could dispense with employment indefinitely.

## Reproduce and inspect

From the repository root, use a fresh directory for the single-case export.

```sh
python3 -B national --economy --terms national/iraq/life/productivity.json --out national/output/productivity
python3 -B national --jobs 6
python3 -B national --audit
```

The single-case directory contains `national.csv`, `programme_monthly.csv`, `programme_automation.csv`, `programme_services.csv` and the trade and household ledgers. To reproduce another row, download its inputs in the reader and pass the saved file to `--terms`. Running `--economy` alone selects Shared prosperity. Use [the earlier terms](iraq/life/transition.json) to replay the fixed-order comparison.

The complete report in `national/output/iraq/` includes `automation.csv` and `services.csv` for all 40 technology cases including four [sourcing comparisons](SOURCING.md) and nine [industrial financing comparisons](FOREIGN_EXCHANGE.md), ten population paths and 24 years. Match on `population_case`, `experiment` and `year`. The audit checks installation timing, retirements, grid stages, energy and water, bill totals and delivered quantities against the monthly settlements and offline reader. The dashboard export uses Shared prosperity across all ten population paths. The earlier experiments retain their original terms.
