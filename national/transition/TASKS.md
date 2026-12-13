# How much human work remains?

[National comparison](README.md) · [Task assumptions](../engine/technology/tasks.json) · [Calculation](../engine/technology/tasks.py) · [Equipment and power](../engine/technology/task_workload.py) · [Tests](test_tasks.py)

**The near-total experiment permits every conventional task-hour to be technically eligible.** How much work people actually stop doing depends on orders, equipment lives, access to parts and software, funding, electricity, water, errors and review. A household can lose earnings even as production continues. The national accounts allocate the income and time changes separately.

## One million service hours

Consider orders for the same one million conventional service hours every year. Start with no equipment, ample financing and no interruptions in 2027. The funded equipment first works in 2028. The last two rows use the same 2027 near-total purchases and change a single operating condition in 2028.

| Hypothetical terms | 2027 investment, USD | 2028 operation, USD | 2028 kWh | Review hours | Conventional hours released |
|---|---:|---:|---:|---:|---:|
| Modest | 44,729 | 3,055 | 3,409 | 7,678 | 30,079 |
| Extensive | 205,921 | 14,634 | 17,185 | 25,790 | 249,395 |
| Near-total | 356,023 | 26,136 | 19,102 | 11,905 | 980,892 |
| Near-total with no external software | 356,023 | 25,334 | 12,416 | 7,738 | 637,580 |
| Near-total with 5,000 kWh | 356,023 | 6,841 | 5,000 | 3,116 | 256,754 |

The near-total row still requires 1,200 technical support hours in 2028. Those are new jobs in the physical account. The table excludes further orders in 2028. In the last row the model can fund only part of a joint operating contract, so lower spending accompanies service interruption. Human fallback fills the gap wherever staff remain available. The figures illustrate the mechanism on one isolated order.

From `national/` run the following to reproduce the table.

```sh
python3 -B - <<'PY'
from transition.tasks import opening, profile, step
d = dict(background=0, service=1e6, build=0, operating=0, training=0)
caps = dict(cash_m=10, fx_m=10, hours=1e6, gwh=10, mm3=1)
w = dict(ai=1, robots=1, kwh=.12, imports=1, chips=1, parts=1, software=1)
for name, software, gwh in [
    ("modest",1,10), ("extensive",1,10), ("near",1,10),
    ("near",0,10), ("near",1,.005),
]:
    fleet, cfg = opening(), profile(name)
    first = step(fleet, cfg, w | {"year":2027}, caps, d, 4.35)
    row = step(fleet, cfg, w | {"year":2028,"software":software}, caps | {"gwh":gwh}, d, 4.35)
    print(name, round(first["capital_m"]*1e6), round(row["upkeep_m"]*1e6),
          round(row["gwh"]*1e6), round(row["review_h"]), round(row["saved_h"]))
PY
python3 -B -m unittest transition.test_tasks
```

## What can change?

The [ILO's occupational exposure analysis](https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure) motivates separating tasks from jobs. The [IEA's account of AI electricity demand](https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary) motivates tracking efficiency alongside deployment and workload. Both are background sources. **All twelve task profiles, example production costs and exposure shares here are assumed.** None is a measurement of Iraqi work practices. The near-total case tests a speculative breakthrough.

| Input | Modest | Extensive | Near-total |
|---|---:|---:|---:|
| Eligible share across tasks | 9–54% | 50–90% | 100% |
| Fraction of remaining eligible capacity gap ordered before constraints | 16% | 42% | 100% |
| Equipment material price relative to task specification | 1 | 0.52 | 0.23 |
| IT and equipment energy per conventional hour relative to specification | 1 | 0.55 | 0.16 |
| Error, review and downtime fractions relative to specification | 1 | 0.42 | 0.05 |

These bundles change several assumptions together. For a matched experiment set a single common or task-specific override. For example, `profile("near", {"tasks": {"care": {"potential": 0.25}}})` changes care alone. `profile("modest", {"potential": 1})` isolates technical potential while retaining the slower adoption and higher costs. Set `potential` to zero to leave tasks with people. Set `quality_factor` to zero to test perfect operation subject to resource constraints. Each effective fraction must stay within [0, 1]. Life is a positive whole number of operating years. Other quantities can exceed the published ranges if physically meaningful.

## Follow a purchase

1. **Request work.** The demand ledger separates remaining national paid work, new services, operations, construction and training. Each set of percentages in `uses` partitions one category across twelve task families. Every task has a unit such as a checked application or an assisted routine. `units` counts transactions per conventional hour. Counts are useful within tasks. Use hours when comparing across occupations. Keep conventional hours already displaced by earlier AI out of the request.
2. **Check capacity.** The model pools each task across uses. Today's eligible hours equal requested hours times potential. Equipment in its last year remains available. Order the adoption fraction of the shortfall expected next year at unchanged demand. An AI speed multiplier changes cognitive adoption by its square root, capped at the whole gap. The same square root divides IT energy per hour. Machinery electricity remains separate. The robot price multiplier applies to equipment with a physical drive.
3. **Cost hardware.** Capital covers equipment per unit of annual capacity plus paid setup hours. A local offline fraction carries a capital premium. The chip supply fraction determines regular deliveries. Alternative hardware can cover the `substitute` fraction of missing shipments at a separate cost and IT energy intensity. Each cohort records both quantities until expiry. At current prices a fraction `fx_share` of equipment and maintenance materials requires foreign currency. The import price multiplier applies to that portion. Annual maintenance is a fraction of the equipment's replacement price before setup labour. Technical support consumes hours on the installed stock. The power bill includes IT energy multiplied by facility overhead and the separate machine load. Cooling uses litres per IT kWh. Water and drive energy are incremental to existing production.
4. **Pay for operation before expansion.** Current workload is limited by eligible demand, operating capacity, usable software, available parts and downtime. The offline fraction can run without external software. Spares and electricity still matter. Pay the largest common share of operations that fits cash, imports, technical hours, electricity and water. Allocate the remaining resources proportionally across orders. A purchase can remain idle during an outage. Contracts cover the installation inputs. New capacity starts earning service next year. No provision for a future purchase is spendable today.
5. **Check quality.** A failed task needs full human rework. A successful task uses its stated review fraction. Attempted hours equal failed hours plus review hours plus saved hours. The human requirement for each task is the original hours less savings. Technical installation and support hours remain separate. Residual labour demand and released income enter the national comparison. The end-of-period renewal estimate prices the surviving stock and committed deliveries at current terms. Next upkeep assumes unchanged workload and access.

The trial treats capacities as divisible and transferable within each task across regions. IT intensity and prices follow current terms for all vintages. No observation establishes that one checked application has the same quality, safety or social value as another. Care includes paid routines only. Unpaid care, dignity, preferences, displacement and distribution require separate household evidence.
