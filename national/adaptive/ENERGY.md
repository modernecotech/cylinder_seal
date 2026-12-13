# When would Iraq buy a new source of electricity?

[Annual calculation](../engine/technology/energy.py) · [Engineering and price assumptions](energy.json) · [Dated scenarios](worlds.json) · [Tests](test_energy.py)

In the **breakthrough** experiment an overseas development in 2033 can affect Iraq's export markets. An Iraqi commercial offer first appears in **2044**. Even with full financing and supplies, a new firm plant can first deliver in **2048**. In **missed**, the foreign change still occurs but an Iraqi offer never arrives. A buyer waiting exclusively for that offer gets no new electricity. A flexible buyer can order solar, storage and network upgrades while waiting.

These dates, prices and capabilities are **hypotheses**. A 2025 [US Government Accountability Office assessment](https://www.gao.gov/products/gao-25-107037) describes unresolved technical and commercial challenges for fusion. There is no documented Iraqi fusion price, deployment timetable or measured performance behind the firm option. The model takes an annual local offer as an input. It cannot determine when a technology will work.

## Compare bids on the same basis

This worked example assumes an incumbent delivered cost of $0.12/kWh, effective autonomy of 0.70, full access to parts and all external multipliers at one. The two bids illustrate a choice **if both are available**. They assume different lives and delivery profiles. In a [national run](../engine/technology/integration.py), the smaller of power and controls capability scales the [requested autonomy](plans.json), so actual quotes can differ.

| Assumed per MW | Solar, storage and feeder work | Hypothetical firm plant |
|---|---:|---:|
| Base capital before local substitution and disposal | $1.09m | $2.90m |
| Annual construction stages | 45%, 55% | 15%, 35%, 30%, 20% |
| Operating life | 15 years | 30 years |
| Gross capacity factor | 21% | 82% |
| Station use before pumping and treatment | 2% | 13% |
| Losses on the reinforced connection | 12% | 14% |
| Base annual maintenance and operation | $24,000 | $110,000 |
| Additional annual imported fuel or consumables | $0 | $12,000 |
| Calculated cost per delivered kWh | $0.09169 | $0.06364 |

The buyer compares the incumbent price divided by the bid with `energy_hurdle`. At 1.2 the highest acceptable bid is $0.10/kWh. `grid` and `firm` consider only their respective technologies, `flexible` takes the least costly eligible bid, and `none` makes no new commitments. Previously signed obligations still come first. With firm trial performance reduced to 0.45, the flexible buyer chooses the solar route. At a hurdle of 2, neither default offer qualifies. A lower annual energy cost alone cannot establish the value of reliable supply at peak hours.

For each bid the model carries each instalment forward to the end of construction at 5%, then spreads that amount over the discounted years of service. Incomplete access to parts reduces the share available to run while leaving capital due. Add the operating cost per active MW and divide by net delivered GWh. A million dollars per GWh equals one dollar per kWh. This is a screening calculation under current conditions. It assumes continuous demand and timely completion. Delays or curtailment can raise actual cost. The 5% rate is an appraisal assumption. The national account pays actual invoices and handles financing.

## What has to be paid and supplied

Each year the operator first tries to run the installed fleet. Older plants have priority. Losing the local firm offer also interrupts its assumed consumables contract. A shortage of parts, cash, currency, workers or cooling water cuts operation and leaves deferred maintenance visible. Plants still age during outages. The model resumes operation once inputs return, without estimating permanent damage or restart delays.

Outstanding stages draw on the remaining allocation before a new start. The buyer sizes new starts against the resources left for a full build or one year of operation, whichever requires more of each input. Annual start rates also limit construction. Only the current instalment is paid. Incomplete stages carry over. A sudden price increase can leave expensive signed commitments, since a fresh bid test governs new starts only. When local availability vanishes, unfinished firm orders pause. `paused_m` shows the spend already exposed on wholly stalled orders. No resale or salvage proceeds are assumed.

- `capital_m` and `upkeep_m` share the smaller of the national cash allocation and `power_m`. Imported inputs and wages at $4.35/hour are inside the invoices. Construction draws electricity from the existing grid. A 4% closure charge is prepaid with each instalment. `retired_m` releases that provision without a second public charge.
- `finish_m` reprices unfinished construction. `renewal_m` reprices future replacement of completed equipment. `next_upkeep_m` is the first year of `future_upkeep_m`, the remaining full-service operating bill at current prices for completed assets. These are exposures, not appropriations.
- Autonomy shifts up to 35% of the imported equipment and maintenance component to local provision at a 20% premium on the shifted work. It increases labour requirements. Imported fuel remains separate. AI reduces assumed construction hours only to the extent chips and software are accessible. The equipment price multiplies the imported construction component. No household dividend is created here.

## Energy and water checks

The [IRENA 2024 cost summary, p. 3](https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2025/Jul/IRENA_TEC_RPGC_in_2024_Summary_2025.pdf#page=3) gives global reference costs of $691/kW for solar PV and $192/kWh for batteries. At 1.5 MWh per MW that suggests about $979,000 combined before a further assumed $111,000 for connections and integration. Actual Iraqi bids, supply chains and network losses remain unknown. The [2024 Annual Technology Baseline](https://atb.nlr.gov/electricity/2024b/utility-scale_battery_storage) supplies the 85% storage round-trip assumption. The model routes 75% of net solar output directly and charges storage from the remainder, limited to 300 cycles a year. Storage cannot create energy. The entire package retires together.

The [IEA assessment for Iraq](https://www.iea.org/reports/national-climate-resilience-assessment-for-iraq) identifies heat, dust and water risks. The example divides gross production by the heat multiplier above one raised to 0.35. Dust further reduces solar output. Pumping and treatment draw on plant output. Gross generation equals station use, storage loss, curtailment, network loss and delivered electricity. The national account spreads annual output evenly across months and limits actual delivery to each month's unmet demand. The same check limits use of reclaimed water. Hourly dispatch, transmission paths and a guarantee of uninterrupted power remain unresolved.

The fresh-water account covers construction plus cooling or cleaning. The annual operating assumptions are 1.8 m³/MWh for firm generation and 0.045 m³/MWh for solar, rising with heat. Of these withdrawals 76% and 90% respectively are consumed. Treating the remainder recovers 70% for potential non-potable reuse and discharges the balance. Pumping uses 0.2 kWh/m³ withdrawn and treatment uses 1.2 kWh/m³ processed. Construction water receives no reuse credit. The [DOE cooling-water guide](https://www.energy.gov/cmei/femp/best-management-practice-10-cooling-tower-management) explains evaporation and bleed water. The [World Bank reuse assessment](https://www.worldbank.org/en/topic/water/publication/scaling-water-reuse) describes municipal and industrial reuse opportunities. Neither establishes local yields, water quality, treatment permissions or downstream demand.

Run `python3 -B -m unittest -q adaptive.test_energy` from `national` to check availability, economic rejection, stalled projects, commissioning delays, resource limits, water and energy balances, and prepaid closure.
