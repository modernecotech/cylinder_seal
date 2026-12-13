# Can local suppliers keep essential equipment working?

[Assumed terms](routes.json) · [Calculation](../engine/technology/capability.py) · [Tests](test_capability.py) · [National accounts](../engine/technology/integration.py) · [External changes](worlds.json) · [Policy alternatives](plans.json)

**In one simulation, faster engineering leaves more than a fifth of equipment demand unmet in some years.** Faster work cannot replace a failed hot-cycle test, missing controller or unavailable power. A second result goes the other way. When imports get much cheaper, all five buyers prefer imported equipment in 2034. Domestic production has to compete on the cost of providing the service.

## Compare the same buyer under different conditions

These are **simulated** results for the adaptive plan over 2027–51. Trial and cost columns count first tests and renewals. Failed costs are included in research spending. Delivery is the simple average of 25 annual equipment service fractions, each giving the five products equal weight.

| World | Trials | Failed | Failed cost, USD m | All research, USD m | Mean delivery | Product and route options in 2034 |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 63 | 3 | 7.91 | 160.92 | 92.85% | 29 |
| Faster research | 63 | 3 | 7.91 | 139.34 | 94.93% | 29 |
| Faster research, poor trial results | 40 | 23 | 48.65 | 90.91 | 87.67% | 27 |
| Import disruption | 42 | 3 | 7.91 | 122.34 | 64.61% | 29 |
| Cheaper imports | 25 | 3 | 7.91 | 62.14 | 96.39% | 5 |

The second and third rows have the same eightfold engineering opportunity from 2031. Only the assumed quality score differs. After a failed test the buyer waits for materially better conditions before paying to repeat it. This explains how the failure case can spend less overall while losing more money on failed tests. The import disruption and normal cases have the same option count in 2034, yet equipment availability differs. Counts give no guarantee about the quantity a supplier can deliver. They carry no monetary benefit.

To reproduce the table from `national/` using the standard library, run

```sh
python3 -B - <<'PY'
from adaptive.integration import simulate
from adaptive.scenarios import common, policy
for name in ("normal", "research", "failure", "embargo", "cheap"):
    rows = simulate(common(name), policy("adaptive"))["annual"]
    totals = [sum(r[k] for r in rows) for k in ("trials", "failed", "failed_m", "research_m")]
    print(name, *totals, sum(r["delivery_pct"] for r in rows) / len(rows), rows[7]["options"])
PY
python3 -B -m unittest -q adaptive.test_capability
```

## What a customer can buy

Each product has six technical variants. The corresponding service unit is held constant within that product. The full list, dependencies and price assumptions are in [routes.json](routes.json). Quantities represent an additional hypothetical order book. They do not estimate the size of Iraqi industry or repay the existing rail, textile or computing assets.

| Product | Annual 2027 target | Examples of competing ways to supply it | Local consequence of interrupted supply |
|---|---:|---|---|
| Pumping and controls | 410 million m³ at common head | New pump sets, rewound motors, retrofit drives, machined housings | Less support for marsh stewardship |
| Adaptable machinery | 1.55 million conforming machine-hours | New or rebuilt equipment, programmable retrofits, local tooling | Fewer available laboratory hours, weaker milling and habitat work |
| Shade | 3,500 million comfortable outdoor m²-hours | Finished structures, replacement covers, locally woven coated cloth | Less usable care space in Baghdad |
| Storage | 135 million useful electrical kWh | Imported LFP, improved control systems, sodium-ion pack assembly or cell production | Less support for mills |
| Computing | 600 million verified tasks | Vendor appliances, repairs, offline operation or portable software | Fewer assisted service tasks and slower engineering |

The target grows at an assumed 1.4% annually. For each product the buyer may import, repair, adapt, assemble, manufacture or develop a more independent design. **Independent still uses imported inputs.** For example, at least 78% of the computing route remains exposed to processor access. Repair and adaptation need an available retired unit of that product. A recovered core can be used once and unused cores lose 10% of availability a year.

The national calculation uses the actual delivered fraction of each product. The weaker of the two inputs limits the exposed part of each local project. The five-product mean limits the dependent portion of general services. Computing also limits automation. Electricity charged to storage is a real resource use. Useful stored electricity enters the service measure, without a second entry as new generation.

## What changes each year

1. **Operate existing purchases.** Each product starts with assumed imported equipment for half its initial target and three remaining service years. Current maintenance, inputs, electricity, water and labour compete for the same five limits. A common funded fraction scales operation when a resource runs out. Deferred operating costs are shown separately. Supplier interruption can reduce delivery further even when owners have paid for the equipment. The calculation conservatively charges the scheduled operating resources for funded equipment that is subsequently interrupted.
2. **Use physical inventories.** For each dependency, the exposed fraction times the unavailable share gives a service loss. A paid spare reduces the parts loss only. The largest remaining loss limits the cohort. Heat, dust and 1.2 percentage points of relative performance loss per year of age lower availability. The oldest purchases use parts first. Product inventories use annual target-equivalents. Each round purchases at most one year's normal quantity multiplied by parts access, up to the desired inventory and remaining means.
3. **Test equipment and materials.** Practical machinery delivery limits shared lab hours. Effective engineering productivity equals one plus 46% of the potential AI improvement times actual computing delivery. It reduces test time and the labour needed for new equipment. It never changes an observed test result. Research competes for the same staffed hours, cash, imports, water and power as orders. A test requires at least 10% parts and 5% chip access under these assumptions. Trials are indivisible. The queue checks storage precursors first, then complete products in file order by manufacturing stage. This is an allocation assumption worth testing.
4. **Compare bids and order.** Test results become usable the next year and last seven years. Unqualified bids and bids with insufficient skills remain in the trace with a reason. Imported equipment competes with eligible domestic supply. Only uncovered demand for the following year generates an order. The model scales the awards together when an input is scarce. New cohorts first deliver next year. The active route in the reader is the preferred eligible offer, which can differ from the mix of equipment operating today. An offer can win without an order when no new stock is required.
5. **Update capabilities.** Mechanical skills, controls, materials, power and software are shared across products. Each stock retains 96.6% annually. A passed trial adds 0.058 to each relevant stock, a failure adds 0.009 from diagnostic work. Local orders add 0.13 per target-equivalent and productive operation adds 0.025 per effective target-equivalent. Annual additions are capped at 0.24 and the index at one. Lab experience retains 92% of the previous increment and adds 16% of hours used. A failed route is suspended until the score exceeds the failed score by more than 0.015. Bad results thus prevent repeated spending or qualification even when engineers learn from them.

### Cost per useful service and policy choices

For the same product, the calculator divides upfront capital plus discounted annual operating costs by discounted effective output over the route's useful life. It assumes a real 5% discount rate, current prices and current interruptions throughout that life. It includes power, staff at USD 4.35 per hour, other operating inputs, ageing and prepaid disposal. It adjusts estimated availability using earlier realised performance. Each observed cohort updates the previous estimate with 45% weight and the estimate contributes 20% to the bid adjustment. A bid giving no useful service has a null unit cost. Research and precautionary inventories remain separate programme expenses. The per-unit bid is therefore a purchase comparison, with those common expenses visible in the wider budget.

The imports strategy allows finished equipment only. Repair adds one route, selective adoption adds adaptation and assembly, and broad and adaptive strategies consider all six. An optional risk preference raises the ranking cost in proportion to the bid's import fraction times the autonomy setting. This preference affects ranking only. A local bid must also meet the selected hurdle times the market factor times the current import cost per useful unit. When imports cannot operate there is no meaningful ratio and the buyer compares the remaining working alternatives. The adaptive strategy can pause retesting after a price rejection until the product of market, import price and hurdle improves. These are selectable policies. They cannot establish the value of local production independently of the assumptions.

### Read an individual decision

Call `simulate(common("normal"), policy("adaptive"), trace=True)` as in the reproduction example. Record `bids[7]["equipment"]` describes 2034. The `comparison` table includes the six bids, unit costs, lifetimes, dependency losses and exclusion reasons for each product. `viable` lists the candidates, `orders` contains the actual awards and `by_product` reports delivery from prior purchases. `tests` names the score, target, outcome and paid cost of each test. `negative_results` retains the history of failed routes even if later trials succeed.

Capital includes a 2.5% disposal prepayment on the base equipment cost. It enters the national disposal fund and is released at retirement. Research, inventories and operation share the current expense account. Imported components and labour are already included in these costs. The replacement estimate reprices stock with service life remaining using today's terms. Next upkeep covers its scheduled annual operation. Neither amount guarantees future funding. The machine records in `after` retain product, route, quantity, remaining years, original service life and prepaid disposal in USD millions.

## Evidence and gaps

- The [US Department of Energy pumping cost guide](https://www.energy.gov/sites/prod/files/2014/05/f16/pumplcc_1001.pdf#page=9) explains why energy, maintenance and downtime matter. Iraqi pumping head, duty cycles, repair skills and bid prices require measurement.
- [Patamia and colleagues](https://welab.umass.edu/patamia-et-al-2024-microstructured-reflective-coatings-on-commodity-textiles-for-passive-personal-cooling.pdf) investigated coatings on commodity fabrics for personal cooling. Recycled canopy strength, wind loading, fire performance, comfort, shedding and weathering need separate local testing. The service target covers outdoor shade only.
- The [IEA battery assessment](https://www.iea.org/reports/global-ev-outlook-2026/electric-vehicle-batteries/) identifies supply constraints for sodium-ion hard carbon. A [petroleum coke study](https://pure.dongguk.edu/en/publications/transforming-petroleum-coke-into-high-performance-carbon-anodes-f/) investigates processed material. The model demands a passed converted-salt test and at least one passed carbon test for local cells. At the default score of 1, refinery carbon fails its assumed impurity and cycle target of 1.09, agricultural residues fail the yield and ash target of 1.025, and converted salt fails the purity and effluent target of 1.04. With a score of 1.06, residue carbon and salt pass even though refinery carbon still fails. These **hypothetical** thresholds demonstrate substitution. Actual feedstock quality, alternative uses, process yields, conversion waste and delivered prices are unknown.
- The [IEA analysis of AI electricity demand](https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai) motivates explicit infrastructure constraints. There is no measured local task benchmark behind the productivity coefficient. Criticality, compatible spare inventories and portable software require supplier and field evidence.

All engineering coefficients, thresholds, costs, performance results and initial stocks here are **assumed**. A single common trial score cannot capture variation among individual laboratories and technologies. Fixed product targets, a single preferred new route per year and representative life profiles simplify the relationship between competition, reliability and real household demand. Operating a larger portfolio can increase unmet demand elsewhere in the country. Evaluate these bids alongside the national budget, service outcomes and competing resource uses.
