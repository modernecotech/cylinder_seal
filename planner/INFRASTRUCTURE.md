# What can each part of Iraq build and use?

[Open the infrastructure map](https://modernecotech.github.io/cylinder_seal/#infrastructure) in the national planner. Pick a reporting area, move the year between 2027 and 2050 and switch themes. The area stays selected. You can also choose it by name or focus its shape with the keyboard and press Enter. The map follows the same national replay as the other pages.

## Four ways into the map

| Theme | A question to try | Evidence to seek locally |
| --- | --- | --- |
| [People](https://modernecotech.github.io/cylinder_seal/#map-people) | If basic orders are funded in every month, can a family also reach a clinic, school, station or food market? Compare costs, housing, cooling and childcare. | Occupancy, local prices, step-free journeys, opening times, appointment waits and actual deliveries |
| [Industry](https://modernecotech.github.io/cylinder_seal/#map-industry) | Can a farm or factory obtain equipment, repairs, storage, freight and customs clearance when it needs them? | Accepted production lots, downtime, lead times, utility connections, imported parts and paid repeat orders |
| [Society](https://modernecotech.github.io/cylinder_seal/#map-society) | Does an area have the funds, labs, training, digital access and meeting places to host new activities? | Staffing, admissions, resident bookings, accessibility, voluntary participation and complaints resolved |
| [Environment](https://modernecotech.github.io/cylinder_seal/#map-environment) | What happens to water demand, electricity use and habitat as activity expands? | Seasonal metering, freshwater and reuse quality, ecological flows, heat exposure and habitat recovery |

For example, choose **Babil** and open **Industry → Local suppliers**. The garment line connects Mosul with Hilla. Follow **Project output → Pumps & motors** to see what the repair programme supplies. Then open **Which industries depend on these networks? → Rail** to inspect the national clothing account. A joint supplier bid, an allocated share of repairs and national clothing deliveries measure different things. Adding them would count some activity twice.

## What each number means

The opening planner has 42 map layers. Three kinds of calculation have different geographic meanings.

1. **Regional accounts and fixed inputs.** The [resident account](src/residents.rs) contains 12 monthly entries for each area and year. Essential orders count failed months. Prices, waiting times and the basic gap use December. A missing waiting time stays unknown. The model allocates residents and households using the 2024 population shares in the [source register](../national/inputs/sources.json). The 18 reporting areas group Halabja with Sulaymaniyah. The climate layer uses the maximum [2025 vulnerability index](../national/inputs/climate.csv) within each reporting area, multiplied by 100 for display. It is a fixed input.
2. **Modelled allocations.** The [project account](src/projects.rs) calculates regional shares for 13 project lines. The map multiplies each line’s annual delivered units and commitments by its own share for the area. The shares account for the project’s applicable population, transport, heat, rural, climate and visitor terms. The desalination proposal assigns its weight to Basra. Each line’s weights sum to one. A year without an operating record contributes zero programme output. No claim is made about inherited local production. The solar installation layer shows equipment in kW. The regional energy layer shows programme output in MWh. Net water demand subtracts savings and desalination from programme water use. The household change measure uses the original census denominator, matching the national incidence calculation.
3. **Named proposals and connections.** [City rail](NETWORKS.md) uses a point-in-polygon test on the 139 city centres. Opening the 139-city scenario assigns service to places. A national timetable alone gives no city allocation. The [visitor map](TOURISM.md) shares the same stops and nine itineraries. A circuit counts once per area containing a stop. Freight uses only Iraqi stops named in the six offers. For this crosswalk, Ibrahim Khalil maps to Duhok, Trebil to Anbar and Safwan and Umm Qasr to Basra. Lines connect reporting centres schematically. They do not establish surveyed routes. Supplier and workshop lines can name several locations. Desert land and water use the six proposed zones in the [land plan](iraq/desert.json). The shared western site appears under Najaf and Karbala. Read the national total directly from the site account, since adding both area readings would count that site twice.

### Where should a new facility go?

The separate **Equal share test** makes the geographic assumption explicit. Open **Explore all construction programmes and public services** to search the current accounts. The opening plan provides 32 construction programmes and 99 service activities, including sports, accessible transport, food, civic services, heritage and neighbourhood cooling.

For construction, multiply national year-end operating units by area population divided by national population. For services use delivered units over the year. The comparison holds total capacity fixed. It illustrates what equal per-person provision would require locally. It cannot determine where a hospital is built or who can use it. Remote settlements, peak visitors, age, disability, heat exposure and existing facilities could justify a different distribution. National capital is shown separately in domestic IQD and FX, alongside national service costs where applicable. No share creates a payment, a construction order or export income.

### What can the network support?

The national table retains all seven shared networks. The [relationship catalogue](src/graph.rs) assigns one primary network to each of 15 industries. The map reads the current production ledger, including any new activities. In the opening plan, 87 production lines are assigned across six networks. Colleges train specialists across sectors. The sector table separates national deliveries, skills gaps, network gaps and net foreign earnings. A programme’s construction stock can differ from the network account, which also allows for existing or restored assets. The map leaves national production unassigned to individual locations.

## Reproduce a reading

Use **Save map data** to download one layer for 18 areas over 24 years. Each file includes the plan number, unit, method and 432 unrounded observations. Missing values are null. Save the full results alongside it to retain edited assumptions. The browser uses a fixed colour scale per layer and replay, with a square-root transformation to distinguish smaller values. The chart uses a linear scale for the selected area. Compare figures across plans directly because a new plan can change the colour range.

The [Rust test](src/tests.rs) checks all 13 sets of weights and reproduces commitments and photovoltaic generation for every area and year. The [browser checks](web/test-browser.mjs) exercise map selection, unverified access, national totals, cross-area projects, the service search, the industry table and downloads. From this directory with the [planner prerequisites](README.md) installed, run the following checks. Use a new output directory for the publication test.

```sh
cargo test --locked --release map_weights_reproduce_regional_commitments_and_power
bash web/build.sh
node web/pages.mjs target/map-publication
```
