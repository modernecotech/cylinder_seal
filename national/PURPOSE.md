# How much freedom can productivity buy?

The [national demand comparison](ECONOMY.md) asks how many residents and households a development plan could serve. Use this separate controlled experiment to ask what happens to people’s freedom when a community can produce more with less labour. Keep its time and ownership results separate from Iraq’s dollar accounts.

Test the proposition in three steps. Could producers maintain the required quality and quantity with one fifth of the available work? Could they finance the equipment that makes that possible? Who could use the result without having to keep a job?

The [physical experiment](iraq/possibilities.py) deliberately strips out national GDP targets. Its [assumptions](iraq/possibilities.json) describe a hypothetical community. The [Iraq programme accounts](ENGINE.md) are the place to check particular investments against national evidence. The two sets of figures have different units and cannot be added.

## What the earlier results leave open

| Earlier assumption | What it can predetermine | A challenge that could overturn the interpretation |
| --- | --- | --- |
| The [2050 experiment](../archive/2026-12-14/Cylinder_Seal_Iraq_2050.html) buys extra imports towards four times initial consumption per person | Open and expanded support both report 4.00×, despite very different trade receipts. The domestic component can exceed that level. | Run with 35% and 58% of expansion funds available for exports. Exports rise from 1,487 to 1,950 billion model dollars while the consumption multiple falls from 4.61 to 3.84. |
| Buyer pools, service effects and the speed of cost improvement are stipulated | Support can appear productive by construction. | Pay the same fees with zero additional effectiveness. After foreign costs this yields 236 billion against 256 billion without support. Seek paid repeat orders and a comparison group before inferring an effect. |
| The [programme model](inputs/policy.json) allocates 50% of net task capacity to profits, 12% to shorter hours and 12% to displacement | A change in eligibility need not reveal how the gain would be shared. Employer adoption also depends on the assumed profit share. | Keep the same technology, work requirement and total pay claims, then change who gets shifts. Compare carers and members with no work. |
| One model basket, partial cash incomes and aggregate service budgets | Average coverage can conceal missing essentials and different losses over time. | Compare each household group's cash after the basket with the same year's continuation. Report years worse off and the lowest change. Joint individual access remains unknown. |

The five export scenarios are reproducible. The reference sales figures have no effect in the open case. The [strategy](../archive/2026-12-14/Cylinder_Seal_Iraq_2050_Strategy.md) is a source of proposals. Its sixty candidate lines still need customer, production and funding evidence. The optional command `node scripts/audit_2050.cjs` runs the original embedded calculation after checking the supplied file's digest. The national run requires only Python.

## A controlled example

One hundred residents need a bundle each year. Eighty can take paid shifts, ten are unpaid carers and ten hold the private capital. These deliberately separate groups make exclusions visible. The total annual production budget is the effort of making 100 bundles manually. Unpaid care is outside this denominator. The test starts with installed equipment and asks whether it can be sustained. It leaves the original construction bill open.

The following are year 25 examples holding the opening conditions and resident replacement contract fixed. Foreign units stay in a separate account.

| Choice | Domestic work | Export work | Studio work | Closing foreign balance | Staffed studio places |
| --- | ---: | ---: | ---: | ---: | ---: |
| Keep markets known in year one | 100% | 0% | 0% | 0 | 0 |
| Take orders to fund routine renewal | 16% | 3.2% | 0% | 38.31 | 0 |
| Take all feasible orders | 16% | 4.2% | 0% | 116.55 | 0 |
| Also finance shared studios | 16% | 4.2% | 3% | 46.31 | 20 |

For the third row to fit inside 20%, domestic work would have to fall to 15.8% or the export process would have to improve. The fourth row offers opportunities for learning at an additional time and currency cost. No value is assigned to attendance or to an hour of free time. A preference between these uses needs evidence about what people want.

**Who benefits?** The physical output in the third row covers all 100 requirements. Under the resident replacement contract, with shorter shifts and no prior guarantee, the least served group can claim about 75% of a bundle. A universal first claim can increase access only by giving up other claims. If holders can freely redirect unused claims, every contract could cover everybody in this case. Under a 20% failure rate even perfect sharing leaves a shortfall. An apparent ranking based on untouchable claims would be fragile.

## Accounting boundaries

1. Use opening foreign currency for upkeep, replacement, trials and production inputs. Existing machines wear by 8% each year. Unfunded machines lose their productive advantage. Manual fallback is assumed available at the original effort. Machine returns apply only to assisted output. A renewable input constrains production and trade together.
2. Reconsider all discovered product and destination pairs annually. Compare the offer plus switching cost with the rival. Pay for the pilot before qualification. Returning orders come only from prior deliveries. Spend against available time, inputs, capacity and opening currency. Receipts arrive at year end. Orders compete by foreign margin per work unit. This heuristic can miss better portfolios.
3. Compare paid subscriptions from the same export reserve. Initially residents hold 20% and private investors 80% of equipment. Contracts assign the right to subscribe replacement funds and claim future output. Existing title survives until retirement. No household wealth, tax authority or voluntary saving response is inferred from the pooled reserve.
4. A full working year earns a claim on one essential bundle. Under the shared schedule all workers get the same shorter shift. Under concentrated work some members get no shift. Member returns survive loss of employment. Provision of zero, half or one bundle per person takes priority through a proportional levy on claims. This isolates redistribution at fixed production. Willingness to supply labour under those terms is unknown.
5. Credit each person at most one accepted bundle. Report claims in excess of need and the upper bound under costless sharing. Missing quality evidence leaves access unknown. Time without work is counted separately from time held by people with adequate access. Neither measure identifies voluntary leisure.
6. The studio option uses at most the prior year's foreign earnings above routine renewal needs and available uncommitted currency. Each place costs one unit, opens a year later, requires staff and inputs, and lasts five years. All places are capacity equivalents. No future sales, productivity premium or cultural benefit is assigned automatically.

## Try to disprove the result

From the repository root run

```sh
python3 -B national --purpose --out national/output/example
python3 -B national --terms national/output/example/terms.json
cd national
python3 -B -m unittest test_possibilities
```

Use a new output directory for each run. The reader downloads the selected terms. A JSON terms file can contain the following.

```json
{
  "subscription": "member",
  "condition": "reference",
  "trade": "learn",
  "priority": 0.5,
  "schedule": "concentrate",
  "changes": {"assisted_work": 0.2, "opening_fx": 40}
}
```

The choices for `subscription` and `condition` are in [the input file](iraq/possibilities.json). Trade can be `expand`, `learn`, `renew`, `opening` or `none`. Schedules are `share` or `concentrate`. To test products, include a `markets` list with the same fields as the inputs. It replaces the complete list. Use distinct product and destination pairs and independent orders. Add a late opportunity, fail its trial, or cut a competitor's price. Inspect the forgone uses of every pilot payment in the annual, order and group CSVs.

The [tests](test_possibilities.py) include cases where extra exports save domestic capacity, a failed pilot consumes reserves, lost employment leaves claims intact, and adequate aggregate production coexists with unmet needs. The full grid crosses four replacement contracts, nine conditions, five trade rules, three levels of provision and two work schedules. Its 1,080 paths are controlled comparisons with no probabilities attached.

## What would justify an Iraq conclusion?

Start with a specific household requirement and a local producer. Measure delivered quality, hours including unpaid care, full replacement costs, foreign inputs, local skills and resource use. Record who controls each asset. Follow a real bid through qualification, an actual payment, a subsequent renewal and its effect on the domestic service. Compare households gaining and losing access under the same shocks. Record learning and creative opportunities actually used. Until these measurements exist, leave the corresponding national conclusion open.
