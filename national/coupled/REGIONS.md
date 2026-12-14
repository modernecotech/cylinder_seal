# What one year of regional service delivers

[Compare programmes](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/national/coupled/index.html) · [Change block assumptions](sites.json) · [Inspect the calculations](../engine/contracts/places.py) · [Run the tests](test_places.py)

An operating block represents one year of contracted work. A half year at full service counts as half a block. The common simulation settles commissioning, staffing, money, electricity and fresh water before passing operating blocks to these calculations. The examples below use one **fully supplied** block, normal heat and inflow, full irrigation and the reference freight rate. All benefit figures are **simulated**. The historical evidence establishes the local setting. The available contracts, unit costs and effects still need local measurement.

| Place | What one block can do | What can go wrong |
|---|---|---|
| Baghdad | Offer 660,000 care hours, maintain a literary room or collection and save up to 13,200 travel hours | Rail links may be unavailable. Households may lack access or choose other care. |
| Nineveh | Handle 5,000 t of wheat and prevent 225 t of losses, worth about $36,325 after additional haulage | The additional grain alone covers only 43% of the assumed $85,000 annual operating cost, before capital recovery. |
| Dhi Qar | Treat up to 400 ha at Hammar Marsh, with 288 ha establishing the following year if survival is 72% and wet conditions persist | A dry season can erase the previous year's treatment. Paying crews after the site fills cannot create more habitat. |

Read each result against the same place and year without the intervention. Existing harvest and habitat still appear in that comparison. Zero in an unrelated output field means the project supplies none of that service. Missing real-world observations appear as `null` under `unknown` in [the site file](sites.json).

## Baghdad • care near public transport and literary rooms

[Iraq's national strategy, printed p. 67](https://www.ilo.org/sites/default/files/wcmsp5/groups/public/%40arabstates/%40ro-beirut/documents/publication/wcms_916523.pdf#page=69) identifies care and transport barriers to women's participation. [UNESCO's Baghdad profile](https://www.unesco.org/en/creative-cities/baghdad) describes the city's literary institutions, poetry events and youth activities. Baghdad joined the network in 2015. The proposal pairs accessible care with reading spaces, book maintenance and local events. No venue or provider has been selected.

Each operating block offers 1,000 places for three hours on 220 days. Capacity is distinct from hours taken up or paid work obtained. Neighbourhood access continues on foot or by other transport. The travel calculation assumes 30% of place-days could save one 12-minute round trip at full rail operation. Multiply the potential saving by the share of the [proposed Baghdad network's](../inputs/rail.json) annual electricity load in operation. With the railway closed that saving is zero. This proxy leaves actual routes, accessibility, fares, schedules, trip times and attendance unresolved. The network's costs and electricity stay in the common account.

## Nineveh • wheat handling at existing mills

The [2024 Iraqi agricultural report](https://ihsa.gov.iq/ar/DynamicPage/Menu/62) estimates 438,040 irrigated and 955,698 rainfed tonnes. The [atlas table guide](../atlas/PRODUCTION.md#winter-crops) identifies the village exclusions, estimation method and Tables 2–5. A [University of Mosul study of 2020 milling](https://magrj.uomosul.edu.iq/index.php/magrj/article/view/57593) describes 41 mills and how grain allocations affect costs. It gives historical context. A block is a tranche of handling capacity, so several blocks can serve one mill. No count of idle or repairable lines is available.

The [atlas harvest response](../atlas/services.py) scales irrigated tonnes by the delivered farm-water fraction raised to 0.55 and rainfed tonnes by inflow capped at one. It divides the sum by the greater of one and the heat multiplier raised to 0.35. Inflow stands in for rainfall. These responses are assumptions. At most half of this grain is assumed available under handling contracts. Even with 150 blocks rated for 750,000 t, the example harvest limits throughput to 696,869 t.

Repairs are assumed to reduce handling losses from 7% to 2.5%. Only the difference earns additional output. Value the saved grain at $210/t and deduct transport on 65% of it at $0.09/t-km over the [assumed 830 km route](../inputs/governorates.csv), scaled by the cost multiplier. The other 35% stays local. Expensive freight can make this value negative. `food_value_m` already deducts `haul_m`. It is an estimate of additional output value, with no automatic guarantee of buyer payment, public revenue or operator profit. Verify crop allocations, weighbridge losses, quality, actual destinations, fees and additional sales before relying on this case.

## Dhi Qar • Hammar Marsh and Al-Mudhif practice

[Ramsar site 2242](https://rsis.ramsar.org/RISapp/files/RISrep/IQ2242RIS_1509_en.pdf#page=5) covers 180,000 designated hectares. The [Iraq list](https://rsis.ramsar.org/sites/default/files/rsiswp_search/exports/Ramsar-Sites-annotated-summary-Iraq.pdf#page=1) records 2014 designation and Al-Nasyriah. Following the [atlas](../atlas/REGISTER.md), Dhi Qar holds one account for the site. The boundary provides an upper bound only. Current inundation, rights, salinity, eligible land and measured connectivity remain unknown. [UNESCO's 2023 inscription](https://ich.unesco.org/en/RL/traditional-craftsmanship-of-the-mudhif-building-01950) documents Al-Mudhif reed construction and its role in community gatherings across southern Iraq. Local consent, available reeds and practitioners require separate checks.

- Assume 35% of the area starts healthy and no treatment is pending. The seasonal factor is inflow divided by the larger of heat and one, capped at one. `seasonal_mm3` is the fraction of funded project water reaching suitable conditions, **already included** in fresh-water use. Basin flow and total environmental water requirements remain unmeasured.
- The [EcoCollect cohort function](../inputs/habitat.py) removes the pressure fraction of opening healthy habitat. Last year's pending area establishes at the survival fraction times this year's seasonal factor. The balance fails and becomes available for retreatment. Zero new blocks can still coincide with last year's work maturing.
- Multiply this year's 400 ha per block by the seasonal factor. Admit only the remaining degraded area. `treated_ha` and `pending_ha` describe the same cohort. `unused_ha` records excess seasonally feasible capacity. Healthy, pending and still degraded areas sum to 180,000 ha. The connectivity proxy is the healthy percentage multiplied by the seasonal factor. It cannot establish whether two actual channels connect.

## Keeping cultural work visible

One funded block can complete one maintenance job equivalent. Baghdad starts with 65 assumed jobs outstanding and adds 95 each year. Dhi Qar starts with 48 and adds 60 each year. Unfinished jobs carry forward. Completed work supports an assumed 240 participant visits per job in Baghdad or 72 in Dhi Qar. These include repeat visits. There is no imputed ticket revenue. The project accounts for support to practitioners separately from ecological success. A paid workshop does not demonstrate reed recovery or continuity of the craft. Nineveh's milling example contains no cultural programme.

## Assumed resource and cost envelopes

| Block | Build $m | Commissioning hours | Annual cost $m | Annual work hours | GWh/year | Million m³/year |
|---|---:|---:|---:|---:|---:|---:|
| Baghdad | 6.00 | 28,500 | 1.030 | 82,000 | 0.48 | 0.0058 |
| Nineveh | 0.80 | 5,500 | 0.085 | 6,000 | 0.38 | 0.0005 |
| Dhi Qar | 2.10 | 12,000 | 0.170 | 13,500 | 0.09 | 0.326 |

These constant-dollar allowances adapt [atlas care, food and restoration examples](../atlas/opportunities.csv) to different block sizes. The dry mill has its own assumed water load. Care and marsh allowances include cultural work. Annual costs include operating labour. The six trades in [the site file](sites.json) divide commissioning hours without adding hours. National electricity reliability already affects the number of operating blocks. The site calculation never applies it twice.

From `national`, run `python3 -B -m unittest -q coupled.test_places`. Tests cover interrupted funding, rail closure, low harvest, freight losses, treatment failure, saturation and stock reconciliation. They check internal behaviour. Local evidence is still required to validate each response.
