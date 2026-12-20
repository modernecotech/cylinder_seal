# What makes a society prosperous?

[National plan](GATEWAY.md) · [Household indicators](../NATIONAL_RECORD.md#everyday-life-in-iraq) · [Interactive dashboard](../docs/iraq-freedom.html) · [Annual accounts](../docs/data/iraq-gateway-annual.csv)

Start with the life someone wants to lead. A child needs a way to get to school. That might mean a bus, a safer walk, a nearer class or a different school timetable. Success could mean fewer journeys, a shorter wait and a lower family bill. The bus operator’s revenue alone gives no answer.

[Public transport and local manufacturing](../planner/PROGRESS.md#public-transport-and-local-manufacturing) follows track commissioning, fleet equipment and funding. Test whether a car-free journey is usable, affordable and reliable. A railway that saves kilometres of travel by connecting the right places can be a better outcome even with fewer trips.

## How to measure prosperity

**Everyday access** is the percentage of residents who could obtain all ten outcomes in the same period without having to take a paid job. Count each person once. A choice to decline a trip, an outing or a purchase leaves the right intact. Test whether an appropriate option was available, usable and affordable, with adaptations where needed. Publish the actual time, distance, price, reliability and quality standard for each test. Check individual experience and report the worst-served places alongside the country result.

**Iraq’s all-ten result is unknown.** The national accounts contain neither linked evidence of access to all ten outcomes nor an independent prescription record. Keep the following three readings separate.

1. **Provision from the start.** Count each month with the protected order delivered without wages, adequate homes, essential power and water together. This uses the existing [monthly checks](iraq/life/handover_report.py) for all residents, including municipal, farm and process water. The home stock updates in December. A later surplus cannot undo a missed month. A second, broader test also checks the public service budget and targeted support hours. Neither test verifies individual access.
2. **Possibilities beyond the basics.** Report service quantities, time in paid work, resident receipts, cultural and learning opportunities, housing stock, paid qualifications, local supplier capacity, outstanding debts and net foreign earnings. Count a reusable asset again only when it provides a distinct service. Unpaid work, travel and waiting time need time-use evidence before claiming any gain in leisure. A future society must also be able to maintain and replace what it builds.
3. **Life as people experience it.** Iraq’s published national life evaluation was **5.212 out of 10** for 2023–25 in the [World Happiness Report 2026, statistical appendix, figure 11](https://files.worldhappiness.report/WHR26_Statistical_Appendix.pdf#page=31). This [Cantril ladder](https://www.worldhappiness.report/faq/) result is a historical survey estimate. It is separate from the 2027–50 simulations. Measure satisfaction, purpose, feelings, loneliness and control of time directly, with consistent wording and separate distributions. See the [OECD survey guidance](https://www.oecd.org/en/publications/oecd-guidelines-on-measuring-subjective-well-being-2025-update_9203632a-en/full-report/core-and-extended-survey-modules_37f842ef.html). No future happiness score is inferred from expenditure, output or the conditional HDI.

### For another country

Use the same ten outcomes, resident denominator and time period. Include everyone regardless of employment. Publish local definitions, the collection date, missing evidence and survey uncertainty. Report a comparable common standard separately if local definitions differ. Someone who lacks two essentials counts once in the all-ten shortfall.

The dashboard calculator and [Python calculation](iraq/life/everyday.py) accept counts of residents with access in each category. Without linked counts, the largest possible overlap is the smallest category count. The smallest possible overlap is the population less the sum of the shortfalls, or zero if that sum exceeds the population. A missing category leaves the lower bound at zero. An independently measured joint count must lie inside the bounds. Never assume independence or average away a missing necessity. No names or private histories are needed.

## Where to start

These are national priorities for the first month. Existing resources have competing uses. Verify opening stock, safety, accessibility, consent, staffing and costs locally. Keep an unfilled claim visible until a usable alternative is offered. The accounts give families a claim from the first settlement. They still show a physical shortage of homes.

| Outcome | First option to price and test | What might replace today’s arrangement | Evidence of success |
| --- | --- | --- | --- |
| Housing | Repair habitable units, lease verified vacant rooms with consent and inspect connections | Convert suitable unused buildings before ordering new estates | Safe, occupied homes, secure tenure and the remaining shortage |
| Transport | Join frequent city and regional routes with accessible stops, timed transfers and a common ticket | Move the service closer or remove an unnecessary journey | Door-to-door time, missed appointments and cost |
| Food | Use school kitchens after class, aggregate produce pickups and improve storage | Neighbourhood meals alongside household groceries | Adequate diets, delivered meals and spoilage |
| Medicine | Check pharmacy stock, expiry and unmet prescriptions. Pool replenishment and delivery | Refill delivery where appropriate instead of repeat collection trips | Timely, affordable dispensing of the prescribed item. [WHO Iraq facility data](https://cdn.who.int/media/docs/default-source/documents/emergencies/herams/herams_iraq_status_update_report_2024_11_general_clinical_services.pdf?download=true#page=38) can inform checks but cannot identify patient access |
| Education | Offer evening tutoring and shared laboratories | Learning spaces open across age groups and schedules | Attendance, attainment, time and teaching capacity |
| Clothing | Repair, resize and exchange garments | Reuse serviceable stock before replacing it | Suitable fit, condition, choice and months of use |
| Energy | Treat roofs, maintain cooling and share cool spaces during peak heat | Avoid some peak load through passive design | Safe indoor conditions, bills and outage hours |
| Electronics | Lend devices, provide repairs and open existing computer rooms | Reliable access through a device library or home ownership | Working device days, privacy and connectivity |
| Entertainment | Share projection equipment, sports spaces and local stages | Locally produced events, games and performances | Affordable access, participation and creator income |
| Furniture | Repair chairs, share tools and remanufacture parts | A refurbishment and exchange service | Usable household items and lifetime cost |

**Additional priorities** include clean water, sanitation, safety, disability access, reliable communication, environmental restoration and the freedom to participate in community life. Targeted support remains available throughout. The model’s eight [community support activities](../NATIONAL_RECORD.md#income-care-and-the-choice-to-work) include respite and mobility-aid repair. Public hours supplied divided by assumed hours needed measures support workload. The denominator uses inherited household weights, adult numbers and the child-to-adult ratio. It requires direct evidence of need. It does not measure healthcare coverage.

## Which methods would change?

- **Repairs and homes first** applies the existing [construction allocation](iraq/life/productivity.py) from the opening invoice. The same civil budget and installers pay for repairs, then new homes, then the other works that fit. Completion lags, stock retirement, crew capacity and the repair inventory remain. Occupied-home upgrades cannot count as additional homes.
- **Shared neighbourhood facilities** offers eleven alternative service contracts. Each year a provider can enter, lose or regain the order. Only one method delivers any given unit. The baseline leases one setup. The alternative spreads its rental and a coordination fee across contracted uses. The two-session experiment charges one extra ordinary upkeep bill per setup for coordination. Both prices are hypothetical. Each service unit still carries its usual upkeep, staff, power, water and material costs. The cheaper accepted quote replaces the old method only for the same outcome. Ties keep the standard method. The one-session comparison tests whether sharing still pays when reuse falls through.
- **Evidence before adoption.** Require safe premises, distinct available slots, equivalent quality, a provider quote and verified attendance. The public scenarios assume bids pass and that uses can be booked. They do not establish those facts or price new buildings. If an existing school cannot host both sessions, withdraw that bid. A cheaper session need not improve access if travel, waiting or unpaid work rises. Audit the full public envelope and what other activities lose.
- **A new need or an obsolete task.** Add offers with a dated start and end and a stable outcome ID in [the service tender](iraq/life/everyday.py). Reprice them against that year’s import cost. Retire a particular method without cancelling the underlying entitlement. A genuinely different outcome needs its own specification and unit. The [enterprise register](FREEDOM.md#where-could-a-new-enterprise-start) and [new product path](GATEWAY.md#reproduce-or-extend) describe how new ventures can enter.

## Services and tourism

Residents need education, transport, leisure, repairs and digital services in their own right. Overseas customers may also pay Iraqi providers for language courses, design, engineering, logistics, software, franchises, performances and licensing. Distinguish domestic public service invoices from those foreign receipts. A room night, a packaged ticket and an export receipt can describe the same visit.

**Expandable visitor routes** replaces fixed itinerary forecasts with paid capacity on additional sites. The nine purposes keep their demand mix. Each expansion pays for accommodation, transfers, water, waste, power, site access, training and booking. Available rooms, opening dates, seasonal capacity, resident reservations, buyer demand and collection still govern sales. Further sites are a hypothesis. Carrying capacity, conservation, air links, local consent and hotel staffing need independent verification. The simulation does not grant permission for extra visitors to a protected site. Trips refer only to the new portfolio and can include return visitors.

**Qualified bids across sectors** shares available export investment in proportion to qualified, unfilled capital bids after deducting installed and queued capacity. This replaces the fixed priority shares and ranking of the reference case. It can divert resources from more profitable services. The model still screens bids for cost and net returns. **Order-led expansion** combines this change with shared facilities and expandable routes. Its demand stress halves the visitor response. **Homes and shared services** combines housing priority, sharing and expandable routes, keeping the original export ranking. Its automation variant advances both AI and robotics.

**Integrated build** adds industry mentoring and earlier replacement of electricity generation to that automation variant. Compare it with **Combined build with earlier grid replacement** to isolate the additional housing priority, shared spaces and visitor expansion together. **Integrated build under disruption** changes only the first year’s oil shipments relative to Integrated build. In that stress the missed orders are in culture, outings, sport and dining. A public cinema programme cannot erase an unpaid household claim. A replacement has to be available, acceptable to the resident and paid for once.

<!-- begin social-comparison -->

**What changes for residents?** Combining earlier automation, shared facilities, repairs first and additional visitor sites gives 278.2 paid hours and $61,107 in purchases per resident in 2050. Open Iraq has 325.0 hours and $53,059. The combined case changes several policies. The individual cases below help distinguish their effects.

| National case | Basic misses | Foundation months | 2050 paid hours¹ | Purchases¹ $ | Trips m | Rooms, thousands | Tourism net FX $bn | All services net FX $bn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Open Iraq | 0 | 145 | 325.0 | 53,059 | 12.00 | 197.1 | 8.03 | 802.24 |
| Repairs and homes first | 0 | 181 | 323.0 | 52,438 | 12.29 | 204.5 | 8.24 | 790.85 |
| Homes and shared services | 0 | 181 | 323.1 | 52,426 | 15.52 | 197.8 | 9.74 | 792.36 |
| Homes, services and earlier automation | 0 | 181 | 278.2 | 61,107 | 29.91 | 381.0 | 18.82 | 650.00 |
| Shared neighbourhood facilities | 0 | 145 | 325.1 | 53,045 | 12.00 | 197.0 | 8.03 | 802.23 |
| One session per setup | 0 | 145 | 325.0 | 53,059 | 12.00 | 197.1 | 8.03 | 802.24 |
| Expandable visitor routes | 0 | 145 | 325.0 | 53,055 | 14.97 | 190.7 | 9.39 | 803.60 |
| Qualified bids across sectors | 0 | 145 | 315.1 | 51,232 | 12.65 | 216.7 | 8.56 | 395.61 |
| Shared facilities and open routes | 0 | 145 | 325.1 | 53,041 | 14.96 | 190.6 | 9.38 | 803.58 |
| Order-led expansion | 0 | 145 | 312.4 | 52,135 | 155.06 | 2,060.8 | 98.38 | 403.52 |
| Order-led with half visitor demand | 0 | 145 | 314.0 | 51,217 | 71.37 | 984.1 | 44.74 | 395.75 |
| Integrated build | 0 | 181 | 277.2 | 62,357 | 18.68 | 238.0 | 11.72 | 776.27 |
| Integrated build under disruption | 2 | 181 | 278.5 | 55,933 | 16.47 | 209.8 | 10.31 | 815.95 |

¹ Months span the full 2027–2050 transition. All other figures are for 2050. Paid hours and purchases are annual averages per resident including children. Purchases include earnings and savings. Net FX deducts imported inputs and selling costs before capital and debt service. The last column already includes tourism.

| Purpose | Location | What to organise | Base trips m | Expandable trips m | Expandable receipts $m |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pilgrimage | Najaf and Karbala | Accessible lodgings, station transfers, shaded queues and multilingual hosts | 3.461 | 5.119 | 2,354.7 |
| Archaeology | Ur, Uruk and Babylon | Timed entry, conservator-led routes, replicas and interpretation centres | 0.950 | 1.294 | 1,391.4 |
| Architecture and crafts | Mosul and Erbil | Courtyard stays, artisan studios and guided neighbourhood walks | 1.108 | 1.446 | 1,070.3 |
| Food and fashion | Baghdad and Babil | Market kitchens, tailoring workshops and date farm tours | 1.266 | 1.267 | 963.3 |
| Marsh ecology | Chibayish and the southern marshes | Small boats, local naturalists, waste return and seasonal closures | 0.095 | 0.771 | 428.1 |
| Mountain and family holidays | Duhok and Sulaymaniyah | Family rooms, trail shuttles, accessible recreation and rescue provision | 1.341 | 1.476 | 1,284.4 |
| Diaspora visits | Baghdad, Basra and regional towns | Family apartments, rail transfers and genealogy workshops | 1.452 | 1.147 | 963.3 |
| Music, sport and festivals | Basra and Baghdad | Performance spaces, event trains, ticketing and late transport | 0.742 | 1.338 | 963.3 |
| Business and learning | Baghdad, Erbil and Basra | Exhibition halls, interpreting, studio visits and conference hotels | 1.583 | 1.107 | 1,284.4 |

## Which plans merit another test?

Among the 47 paths on the same population calendar, 32 meet the basic order and the [settlement timing test](iraq/life/security.py). This checks Treasury arrears, equipment payments, repayment of the bridge and coverage of immediate invoices from opening FX. Every failed path stays in the [case register](../docs/data/iraq-gateway-cases.csv).

Of those 32, the following paths have a trade-off or tie across four measures. A path leaves this table only if another performs at least as well on every measure and better on at least one. Compare more months with the four foundations together, more months passing the broader national supply test, more tutoring hours and larger dividends actually paid. Figures are cumulative over 2027–2050 and compared at the precision shown. The two month counts overlap. Paid hours are reported separately and carry no preference. Dividends use constant 2024 USD equivalent. GDP carries no weight.

| National case | Foundation months | Broader supply months | Tutoring hours m | Paid dividends $bn |
| --- | ---: | ---: | ---: | ---: |
| Combined build with earlier grid replacement | 157 | 155 | 1,096.34 | 1,842.95 |
| Integrated build | 181 | 145 | 1,139.79 | 1,797.99 |

These four choices are open to challenge. More tutoring may reflect a need for extra help. A fall in hours may reflect lost opportunities. The lower-population run is reported separately because its national totals use a different denominator. Check voluntary choices, service quality, unequal access, unpaid work and direct life evaluations before recommending any path. The table cannot identify the happiest society.

<!-- end social-comparison -->

[Public contracts](../docs/data/iraq-gateway-contracts.csv) cover all 94 services for Open Iraq and the shared offer, plus the eleven tenders in the other social experiments. The domestic column is total direct cost less imported requirements, translated to billion IQD. [Visitor itineraries](../docs/data/iraq-gateway-routes.csv) reconcile with the tourism export line. The [annual ledger](../docs/data/iraq-gateway-annual.csv) includes services, housing and household indicators for every complete run. Stopped runs remain in the [case register](../docs/data/iraq-gateway-cases.csv). Run `python3 -B scripts/gateway.py --check` at the repository root to reproduce the comparisons.
