# Which parts of the national plan have support?

[Open the planner](https://modernecotech.github.io/cylinder_seal/) and choose a reporting year. **Ambitious plan 991487** combines the five expansion policies. **Reference plan 991456** turns all five off while retaining the same credit and service settings. Both are policy scenarios. Neither represents observed Iraqi outcomes. To isolate a single switch, change it on the same plan.

## Read the three views together

- **Resident security** shows the equal December order and the number of months with gaps. Wider gaps include housing and services. Modelled supply, a recorded payment and access to a particular service are separate facts. Area assumptions about waiting time and quality do not verify access. Hours saved do not measure chosen leisure.
- **Buildable transition** repeats the whole national calculation with an additional requirement for new generating capacity. A named project must have funding, equipment, staff, water, maintenance and a connection date. Its customers, population and other sectors still follow the selected assumptions. The empty register is a stress test. It does not establish that Iraq has no projects.
- **Ambitious opportunity** shows conditional non-crude receipts under the selected settings. The customer register separately measures how much forward business can be traced to repeat buyers. It starts empty. A positive simulated forecast provides no documentary evidence.

The desktop and WebAssembly planners use the same [Rust settlement](src/economy.rs) and [evidence calculation](src/evidence.rs). The older [national study](../national/README.md) supplies an independent historical comparison. The [comparison guide](README.md#which-accounts-still-need-work) explains the five accepted differences.

## Load the evidence register

In [Buyer evidence](https://modernecotech.github.io/cylinder_seal/#customer-evidence), open **Load customer and power records on this device**. Save the current register, edit the JSON and choose that file to recalculate. The desktop equivalent is the `economy.evidence` object in the grid supplied to `cylinder-plan --grid`. The initial register is empty.

```json
{
  "buyers": [],
  "facilities": [],
  "grid_projects": [],
  "require_grid_projects": false
}
```

The browser processes the file locally. A download includes the submitted register. Use stable buyer codes, document references and public project identifiers. Keep names of private individuals, payment credentials and the underlying contracts outside the file. The planner checks internal consistency. An independent reviewer must authenticate the documents and verify that different codes represent different customers and assets.

### Customer and delivery records

Add one object per buyer and product in `buyers`. Use the exact **Production line or route** name. The production register includes the individual visitor routes and freight lanes. Submit those directly, since the corresponding tourism and logistics headings aggregate their trade results. Changing a destination cannot create another sale for the same buyer and product.

| Field | Meaning |
|---|---|
| `buyer_id`, `product`, `destination`, `unit` | Nonempty text. The unit is the physical unit or service item sold. |
| `contact` | Object with integer `year` and document `reference` for the approach. |
| `comparison` | Optional object with `year`, `route`, `reference`, `competitor`, `landed_unit_usd` and `rival_unit_usd`. Supply both positive prices for like units. An expensive offer may still win a documented order. |
| `payments` | Chronological array. Each payment requires `year`, unique `invoice`, `delivery` and `receipt` references, positive `accepted_units` and positive `collected_usd`. Consolidate instalments under the original invoice. The first accepted payment is the trial. Later payments are repeats. |
| `facility_id` | Optional link to a funded facility for this product and unit. |
| `contracts` | Array of additional forward commitments. Each has `year`, distinct `order_id`, positive `units` and positive `unit_usd`. A repeat payment and linked facility are required. Move an order out of this array when it settles. |

The six stages run from catalogue opportunity through contact, competing offer and route, paid trial, collected repeat and commissioned capacity. The stage reflects only records dated by the chosen year. Money flows belong to the year recorded. A previous collection creates no future sale. Transactions within a year use the submitted payment order. Amounts use constant 2024 USD.

### Commissioned capacity

Each object in `facilities` has a unique `id`, `product`, `unit`, positive `annual_units`, and `funding` and `commissioning` objects containing `year` and `reference`. Set `reservations` to an object keyed by the four-digit delivery year. Each value contains the unique input allocation `reference` and the number of finished `units` those inputs can support. Missing reservations contribute zero.

For each facility and year the planner takes the smaller of its commissioned capacity and reserved inputs. Accepted deliveries consume those units first. Remaining units are divided across forward orders in proportion to requested units. The planner checks the resulting value against modelled deliverable output for the product after staffing, dispatch and other constraints, allowing for payments already recorded. This measures the supported portion of the selected production plan. It does not impose an aggregate export ceiling or add any forward order to GDP or the FX ledger. A supported order still needs collection. The covered amount can change with both the submitted commitments and the national supply plan.

The `export_evidence` account reports stage, buyer, destination, route, facility, trial and repeat collections, forward value, reserved units and supported value. For an opportunity with no records it reports the catalogue stage and zero documented amounts. The `buyer_orders` and `trade` accounts retain the hypothetical programme for comparison.

### New generating projects

Each entry in `grid_projects` represents a dated, divisible procurement package. Use a unique `id`, `site`, `funding_ref`, `connection_ref`, `funded_year`, `connection_year` and the following resource commitments. References may be empty for pending projects. Such packages cannot start.

| Field | Unit and scope |
|---|---|
| `mw` | Total nameplate MW |
| `local_m`, `imports_m` | Domestic budget in millions of USD equivalent and imported equipment budget in millions of USD |
| `installation_h`, `build_gwh`, `build_mm3` | Total construction hours, GWh and million cubic metres |
| `annual_upkeep_m`, `annual_operating_h`, `annual_cooling_mm3` | Annual maintenance budget in millions of USD equivalent, operating hours and million cubic metres of cooling water |

The existing station design has two paid stages. A package can start two years before its connection year, with funding already available. The earliest new connection is 2029. The planner prices each input using the same station terms as the national budget. The tightest resource determines eligible MW. The commitments authorise work and never create extra cash. Annual eligible packages are pooled for national settlement. Actual starts can be smaller. An unpaid stage carries forward and delays output. A missed start needs a revised package date.

Use the checkbox under **Power projects** to apply the project requirement to the entire selected run and policy search. The parallel buildable view always requires it. Inspect `power_stations` for the requested MW before the project test, eligible starts, actual purchases, completion, commissioning, running capacity and retirement. This test covers new generating plant. It does not independently verify inherited generation, separate public works, other infrastructure, individual site dispatch or the existence of customer demand.

## Population sensitivity

The `national_comparisons` account has four rows per year across the four cases. Three change only the population path. The fourth applies the project requirement at the central population. The lower and higher cases multiply each 2030, 2040 and 2050 population anchor by one minus or plus `economy.population_spread`. The default 0.10 is a sensitivity selected for this exercise. Change it in the input editor. All three retain the opening population, age shares, selected credit, industry, service and stress settings. Each solves domestic provision, investment, imports and exports again.

The policy search still uses the selected economy for each of its 1,048,576 combinations. The four accompanying national comparisons run when opening or saving an individual plan. They do not mix different populations into the policy ranking.
