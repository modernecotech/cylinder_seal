# What should Iraq gain from AI and robotics?

This review describes the earlier technology plan. Both national readers open on [Basket first](transition-income.md). [Plan 054](iraq-wellbeing.md) is the earlier service procurement comparison. The figures below remain reproducible under **Iraqi AI, robotics and human development**.

A family should gain secure access to essentials, time to use as it chooses, good care and more opportunities to learn. Design and maintenance work should build Iraqi capabilities each time a machine is installed. The proposal tests both goals against the same equipment orders, payroll, household transactions, service contracts and foreign currency balances.

[National results](../NATIONAL_RECORD.md#iraqi-ai-robotics-and-human-development) · [36 comparisons](data/iraq-guardrails.csv) · [Annual accounts](data/iraq-human-development.csv) · [Equipment register](data/iraq-technology.csv) · [Adjustable assumptions](../national/iraq/life/data/development.json)

## What changed after reviewing the limits?

The eight-year rollout is a **planning experiment**. Its first orders cover one eighth of the equipment gap. Each successive year adds another eighth to the share tendered, reaching full tenders in 2034. Actual delivery still depends on the budget, imported components, installation and willing labour. The same assets expire and need replacement. These dates reflect an assumption about implementation speed.

| Assumption under review | What the comparisons show | Decision |
| --- | --- | --- |
| Investment settings admitted only 20–42% of GDP, 0–25% of expansion funds for automation and up to 4% annual modernisation potential | Restoring 42%, 15% and 4% together cuts 2050 household purchases from $45,927 to $32,662 per person under the same social rules. | Accept 0–100% for budget shares and remove the upper input limit on modernisation. Test 45%, 45% and 6%. The existing 0.5% underlying improvement remains explicit. Each further gain needs funded upgrades. |
| Every additional allocation to automation accelerates growth | At 25%, 45% and 65%, purchases are $45,842, $45,927 and $45,927. Increasing total investment to 50% raises them to $56,795 but reduces minimum FX to $3.14bn from $14.47bn. | Price the orders. Keep unused capacity and money available to competing projects. No optimal percentage has been established. |
| The country can absorb all machines immediately | Opening full tenders in 2027 reduces paid work from 8.72m to 1.18m full-time equivalents in one year. The eight-year schedule gives 8.73m in 2028, 5.28m in 2030 and 2.20m in 2032. Peak year-end arrears fall from 290 to 279 trillion IQD. | Keep the immediate comparison. Distinguish a launch period from permanently buying only a quarter of the gap, which leaves 9.50m full-time equivalents in 2050. Even the staged change needs trials. |
| Exactly 90% of tasks can ever be attempted | With that fixed share, paid work reaches 8.16m full-time equivalents in 2050. Allowing local adaptation reduces it to 2.38m, with similar household purchases. | Test whether local teams can adapt the remaining tasks. Report eligibility, installed capacity, successful performance, reviews and support separately. |
| Public payroll hours saved by automation disappear | Without redeployment the plan delivers 12.7% of care orders. Offering a quarter of freed hours raises delivery to 64.8%. Offering half or all gives the same result. | Make shifts voluntary. Charge each hour used against actual payroll and add it back to required work. Investigate the remaining service constraints before offering more shifts. |
| Schools and clinics can wait until other building is complete | Returning to the later schedule raises purchases to $46,261 but cuts the conditional HDI to 0.812. | Allow earlier bids for schools, clinics, hospital beds and campuses. A 2034 tender target still leaves incomplete sites that year. Only sites in operation count. |
| All spare production is readily available for families | If only a quarter is ready, basic payments fall short in 179 months, up from 48. Suppressing extra withdrawals from savings cuts purchases to $31,796. | Retain the delivery test and measure conversion of spare capacity to actual local orders. Read household purchases alongside the wage-independent entitlement. |

The results use the path with births falling 1% each year. Prices are 2024 dollars unless identified otherwise. Full-time equivalents divide paid hours by 1,600. They do not count individual workers or prove how many people enjoy more leisure. The full package changes investment, task scope, construction, sourcing and services together. Compare individual rows against **Iraqi technology and services** to isolate a change.

## How technology can stay under Iraqi control

1. **2027–2030 · Buy the right to operate and repair.** Tender separate lots for computing, Arabic and Kurdish software, controllers, sensors, motors, service tools and installation. Require operating rights, repair documentation, access to build materials and a tested offline mode for public systems. Iraqi university and supplier teams should demonstrate replacement, recovery and data portability before an award counts as locally managed. The model assumes these rights follow qualification. It has no register of actual rights holders.
2. **2031–2035 · Qualify Iraqi suppliers.** Test irrigation equipment, production inspection, building components and logistics alongside teaching and administrative tools. Record Iraqi invoices, foreign content, acceptance tests, technicians and equipment life for each order. Continue buying scarce parts abroad. The first locally controlled capacity enters service in 2032 in this run.
3. **2036–2040 · Maintain the installed base.** Train independent service teams, publish parts catalogues and pay for verified availability. Test service continuity with foreign software unavailable. Use Iraqi-managed machines to broaden the set of tasks that people can choose to delegate. Hold a person responsible for reviewing consequential public decisions.
4. **2041–2050 · Share returns and renew equipment.** Keep a public record of licence rights, repair contracts, supplier payments and resident distributions. Publish performance by service and governorate before renewing contracts. Separate the funds for replacement and support from distributions. These procurement and oversight steps are proposals. The simulation tracks spending and task capacity at national level.

### What the accounts recognise

The [technology ledger](../national/iraq/life/local_technology.py) uses twelve task types. It classifies machines with drive energy as powered equipment and the remainder as AI and software equipment. This is a modelling convention. A local invoice, the right to operate an asset and domestic manufacture of its chips are three different claims.

- The local share of the equipment invoice comes from the existing [Iraqi supplier awards](../national/SOURCING.md). Technology receives the same proportional FX savings as the machinery pool. A contract already dedicated to a different use cannot qualify another domestic integrator. The model does not credit the same import saving twice.
- The foreign share of joint work falls from 67% to 25%. Technology receives 15% of local partnership work. One quarter of that technology share pays for design and testing. Earlier contracts support awards up to five times their remaining value, with 20% annual obsolescence. Awards also need an actual general machinery purchase and a domestic share of the original foreign quote. These ratios need supplier evidence.
- Control starts the year after the order and ends when the equipment retires. The managed share weights installed capacity by conventional task hours. Eligibility starts at 90% and can expand by the remaining 10 percentage points times the managed share. Machines still need power, cooling water, software, working parts, maintenance and people. The comparison with fixed eligibility removes that expansion.
- Local operation assumes local software continuity, 25% more technician time on managed capacity, and conversion of 83% of its imported maintenance quote to Iraqi work at base cost. Raw inputs and specialist components retain 12% and 5% exposure. New machines remain dependent on chips. The [disruption](../national/adaptive/worlds.json) removes standard chips from 2036, leaves software at 5% and parts at 75%, and permits costlier substitute orders.
- Providers distribute 10% of the redirected repair invoice equally per resident. In 2050 that transfers $137m from booked receipts to households. The [monthly settlement](../national/iraq/life/settlement.py) records the counterparty. This share of revenue is variable, has no assumed profit margin and creates no new money. The basic payment remains independent of earnings and distributions.

### Selected annual budgets

<!-- begin annual-technology -->

| Year | Iraqi equipment, tn IQD | Equipment FX, $bn | Support FX, $bn | Iraqi design, $bn | Schools, campuses, clinics and beds, $bn | Capacity managed in Iraq | Conditional HDI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | 0.42 | 0.43 | 0.00 | 0.01 | 3.81 | 0.0% | 0.696 |
| 2030 | 1.08 | 1.11 | 0.13 | 0.03 | 14.32 | 0.0% | 0.711 |
| 2032 | 0.97 | 0.46 | 0.23 | 0.05 | 57.53 | 2.6% | 0.721 |
| 2035 | 2.04 | 0.28 | 0.27 | 0.09 | 0.00 | 24.5% | 0.736 |
| 2040 | 4.93 | 0.59 | 0.19 | 2.89 | 0.00 | 83.1% | 0.779 |
| 2045 | 7.30 | 0.87 | 0.26 | 10.64 | 0.00 | 91.9% | 0.806 |
| 2050 | 12.13 | 1.46 | 0.42 | 24.19 | 0.00 | 92.0% | 0.824 |

<!-- end annual-technology -->

The accounting conversion is 1,300 IQD per dollar. The [yearly file](data/iraq-human-development.csv) gives the complete schedule including construction, operation, borrowing, FX, purchasing power and settlement. The social construction column covers investment in incremental sites. Spending stops once those orders have been placed. Completion and annual funding for services follow separately. Fixed numbers of sites cannot establish adequate provision for a growing population.

Over 2027–2050 equipment costs $104.14bn, including $20.71bn of AI and software equipment and $83.43bn of powered machinery. Iraqi supply accounts for $86.27bn and imported content for $17.87bn. Imported upkeep costs $5.39bn over the period, against $14.48bn without local qualification. Under the chip and software disruption, household purchases in 2050 are $31,830 per person with the proposed rights and adaptation, $24,625 with local rights and fixed scope, and $15,708 with neither.

**A procurement concern remains.** The design allocation reaches $134.09bn cumulatively within existing partnership contracts. Reducing the earmark from 25% to 5% gives similar paid work and purchases but increases lifetime support imports to $7.33bn. The simulation assigns the balance to other technology work and cannot value the alternative research. Release funding against engineering milestones and test local quotations before adopting this budget.

## Put health and education beside income

Iraq’s reported 2025 HDI is **0.696**. The inequality-adjusted value is **0.535**. The [UNDP statistical table](https://hdr.undp.org/sites/default/files/2026_HDR/HDR26_Statistical_Annex_HDI_Table.pdf#page=3) gives rounded national results. The [UNDP time series](https://hdr.undp.org/sites/default/files/2026_HDR/HDR26_Composite_indices_complete_time_series.csv) supplies the unrounded components and inequality adjustment. These observations are carried into the 2026 opening. The four household groups lack the outcome distributions needed to project the inequality-adjusted index.

![Three conditional HDI paths against the improving Norway stress test](diagrams/iraq-human-development.svg)

| Measure | Iraq, 2025 | Earlier response assumptions | 2050 with that response |
| --- | ---: | ---: | ---: |
| Life expectancy at birth, years | 72.53 | 80 | 75.28 |
| Expected years of schooling | 12.64 | 16 | 13.87 |
| Mean schooling for adults, years | 6.84 | 11 | 8.15 |
| GNI per person, 2021 PPP dollars | 11,669 | Track real income | 257,850 proxy |
| HDI | 0.696 | 0.992 planning test | 0.824 |

The [index calculation](../national/iraq/life/human.py) follows [UNDP Technical Note 1](https://hdr.undp.org/sites/default/files/2025_HDR/HDR25_Technical_Notes.pdf#page=3). Health scales life expectancy between 20 and 85. Education averages expected years divided by 18 and mean years divided by 15. Income uses the natural log of GNI per person between 100 and 75,000 international dollars. Each index is bounded between zero and one. HDI is their geometric mean. The upper income endpoint affects the score only. It never constrains GDP, supply, earnings or issuance.

**The response to public services is a scenario assumption.** Each year earns up to one twenty-fourth of the distance from opening outcomes to the earlier response assumptions. Health progress depends on the lower completion share of 10,500 clinics and 175,000 beds. Education uses the lower share of 20,000 schools and 520 campuses. Each is multiplied by the lowest of delivered care or learning, water fulfilment, service funding and coverage of living costs without earnings. Delivery combines different units using their original contact hours. Health and expected schooling respond one year later, adult schooling three years later. Missed delivery slows improvement. The calculation does not model deterioration or feed life expectancy back into the population path.

The income proxy scales opening GNI per person by growth in real output per resident after subtracting recorded foreign returns and bridge interest and adding income on Iraqi holdings abroad. It holds the other GNI and PPP relationships fixed. The large result reflects simulated compound GDP growth of about 15.2% annually from 2026 to 2050. This conversion needs independent national accounts evidence. Household purchases and the universal payment are measured separately.

**Three readings of the same economy** give 0.776 in 2050 if health and schooling stay fixed, 0.800 with half the assumed gains, and 0.824 with the full response. Both fall short of the [national 2050 goal of exceeding Norway](../national/HDI.md). The old 0.800 milestone is insufficient. The slower automation comparison changes adoption, costs, technical potential and reliability. It scores 0.825 with only $22,563 of purchases per resident. Its care delivery reaches 66.5%, versus 64.8% in the featured case. The income index has saturated in both. Such small differences do not establish which rollout is best.

## What is still missing for families?

- **Income security.** The earlier family plan leaves 60 months of basic shortfalls. The featured plan leaves 48, with current claims paid from 2031 and earlier claims cleared in 2040. In 2050 the basic and extra monthly amounts average 258,278 and 2,050,998 IQD per resident. Together that is 7.87m IQD for four residents at opening prices. Extra orders can shrink with supply. Only the basic part enters the guarantee.
- **Services people can use.** The plan redirects 942m paid hours in 2050. It funds 87.2% of the service target. Care and learning both reach 64.8% of weighted orders because contracts face common delivery limits. The fallback reprices uncovered voluntary care and teaching shifts as paid work within existing commitments. Removing all voluntary shifts can increase measured care by shifting the mix toward paid cover. A shared delivery ratio cannot establish attendance, outcomes or access in every district.
- **Financial durability.** The bridge debt clears in 2040. Closing foreign balances reach $8.48tn in 2050. Outstanding new money is 772 trillion IQD, rising to 5,437 trillion if suppliers stop redeeming family receipts. Returning to the 67% foreign share of joint work raises it to 1,849 trillion. These balances require scrutiny of repeat orders, supplier cash needs, prices and actual FX convertibility before treating any balance as distributable.
- **Independent evidence.** Collect time-use surveys, service waiting times, actual school attendance and attainment, health outcomes, equipment failure rates and imported bills of materials. Publish these by locality and household circumstances. Use them to test whether the proposed response occurs, who gains time, and whether the income remains sufficient for people who never accept paid work.

## Reproduce and challenge the results

Run from the repository root with Python 3.13. The observations and assumptions are stored in the repository. The comparison runs offline.

```sh
python3 -B scripts/human_development.py --check
python3 -B national --jobs 6
python3 -B national --audit
(cd national && python3 -B -m unittest test_human_development)
```

The [comparison script](../scripts/human_development.py) computes 36 paths, 864 annual observations and 288 task rows for the featured path. Omit `--check` to regenerate the tables and chart. The [national readers](../national/README.md) include the featured, immediate and slower profiles across all ten populations. The [audit](../national/iraq/audit.py) checks procurement, installation and expiry, labour, maintenance, transfers and indicator calculations against published accounts. The [tests](../national/test_human_development.py) also change assumptions and deliberately corrupt records. Agreement establishes accounting consistency. A clinical, educational or industrial forecast requires independent evidence.
