# What can a resident obtain without wages?

**Basket first funds a basic domestic order of $1,970 per resident in 2050.** The $80,135 annual average also includes voluntary orders, earnings and savings. Those sources cannot repair a missed basic delivery in the [household assessment](../national/iraq/life/security.py). All values here use constant 2024 dollars unless labelled IQD.

[National plan](../README.md) · [Household and financing tests](data/iraq-security.csv) · [Transition results](data/iraq-transition-grid.csv) · [Monthly evidence](data/iraq-transition-months.csv)

## A household that stops placing optional orders

A household can set discretionary food and clothing preferences to zero. The issuer still reserves basic orders by category before wallet purchases. The [reference schedule](../national/iraq/life/data/design.json) evolves over the transition independently of those preferences. The check takes each group's share of the current matched order. It excludes wages, savings, dividends, shopping rebates, old claims and optional family purchases. A member of the care group retains the existing additional entitlement. This tests resources available without wages in a working economy. A simultaneous national withdrawal from paid work would change production.

| 2050 purchases when optional food and clothing weights reach zero | Food at home | Clothing and footwear |
| --- | ---: | ---: |
| Basket first, $bn | 16.46 | 6.33 |
| Iraqi service equipment, $bn | 16.58 | 6.38 |

**Two quantities are tested for each of four groups every month.** The [illustrative inputs](../national/iraq/life/data/necessities.json) assume 20 kg of a staple mix at $1/kg and one month of clothing and footwear upkeep at $7.50 per person. The same minimum applies to each resident. These are hypothetical test quantities and prices. They establish neither dietary adequacy nor a validated clothing standard. Replacing them requires local prices, representative needs and supplier records.

* A dated offer in `policy.basket_stock` gives the national quantity available to the issuer **in millions of the named unit**. For example, 100 under food means 100 million kg. A zero blocks that line. The issuer checks stock when reserving goods, calculating payroll against invoices, issuing IQD and offering any remainder to later orders. A returned payment or an import cannot create another domestic credit.
* Without an offer, the model infers supply from available category capacity. It divides each group's current domestic purchase by the unit price at the monthly retail index. This assumes a uniform bundle within a broad category. A blank stock field means quantity evidence is missing. The computed amount is a proxy.
* The June 2035 food outage leaves a named gap for all four groups. A second test limits the offer to 100 million kg. Across all groups the issuer settles exactly that quantity. Later payments leave the original missed month on record. There is no assumed substitution from meals out or other purchases.

The detailed run writes `programme_necessities.csv`. Units, prices and current orders are per person, except the national offer. `security.json` reports the first missing item and separate counts for funding, goods and their union. A missing delivery record fails the check. Public services already reduce the financial requirement. They receive no second credit as food or clothing.

**Actual access remains unknown.** The model lacks district stocks, provider reach, acceptable substitutes, individual refusals, travel times and quality evidence. A zero discretionary preference does not establish a refusal of a protected delivery. Housing, water, electricity and care have [separate physical checks](iraq-provision.md). The universal access flag stays false while joint household evidence is missing.

## One limestone plant

The [illustrative plant](../national/iraq/life/example.json) costs $10m of existing tooling funds. It starts commissioning in 2029 and opens in 2031. The 75 resource opportunities remain screening candidates. The central run commits no money to individual plants without specified costs and qualification.

| First operating year, household input | Original offer | 20% returned |
| --- | ---: | ---: |
| Input lots processed | 80,000 | 80,000 |
| Returned lots | 0 | 16,000 |
| Accepted units at 80% yield | 64,000 | 51,200 |
| Import displaced at $1,300 per accepted unit, $m | 83.20 | 66.56 |
| Imported parts paid, $m | 8.00 | 8.00 |
| Domestic processing and repair costs, $m | 20.00 | 20.00 |
| Reduction in the import bill, $m | 75.20 | 58.56 |
| Foreign profit payment, $m | 13.80 | 9.64 |
| Additional FX available the following year, $m | 61.40 | 48.92 |

A returned lot uses plant time, materials and repairs. The original supplier still fills the rejected part. The foreign owner receives 25% of the margin after costs. The $20m domestic bill stays inside the consolidated firms account. Avoided imports never appear as new export receipts, household sales or IQD issuance.

The [processor ledger](../national/iraq/life/resources.py) matches the annual award against residual monthly invoices in proportion to their open value. Earlier domestic supply contracts, their imported components and other customers' bills stay protected. `programme_processor_invoices.csv` records each bidder's opening bill, ordered lots, accepted units, returns, displacement, costs, remittance and remaining bill. The next supplier can bid only against that balance. These monthly allocations approximate an annual contract. Settlement adjusts the paid invoices and reserves, while the [audit](../national/iraq/audit.py) reconstructs the original credit decision before the savings became available.

## Why nearby investment plans diverge

The [grid](data/iraq-transition-grid.csv) repeats the review's 100 distinct settings and adds ten sensitivities. **21 of the 100** meet the financial, goods and opening FX checks. None verifies universal access. The settings overlap and do not estimate the probability of success.

The following five runs allow half of released public hours to move into other activities. Private participation falls to 20% in 2034. Imports can replace half of displaced wallet orders. The investment percentage is an offer. Actual orders compete for finance, equipment and staffed capacity.

| Investment offer | Months short | First miss | Years short of homes | 2050 purchases per resident | 2050 non-crude exports, $bn |
| ---: | ---: | --- | ---: | ---: | ---: |
| 40% | 9 | Apr 2047 | 17 | $4,920 | 67.6 |
| 41% | 0 | — | 16 | $26,233 | 598.4 |
| 42% | 0 | — | 15 | $9,255 | 220.5 |
| 43% | 11 | Jan 2050 | 17 | $4,656 | 63.9 |
| 44% | 11 | Jan 2048 | 17 | $6,885 | 93.2 |

The [monthly accounts](data/iraq-transition-months.csv) show three stages of the divergence between 41% and 42%.

1. **February 2027.** January investment is identical. February's other investment is $3,423.99m and $3,423.08m respectively. The difference reaches producer balances and ordinary purchases in March. April's equipment draws are $3,463.62m and $3,485.26m.
2. **January 2043.** Both paths first lose capacity to unfilled shifts. The monthly value unavailable is $53.53bn at 41% and $4.66bn at 42%. Optional family issuance falls to zero in the former and reaches $30.98bn equivalent in the latter. Both still fill the basic order.
3. **January 2044.** The pattern reverses. The 41% path loses no capacity to staffing, while 42% loses $92.70bn. The [workload calculation](../national/iraq/life/productivity.py) uses last year's realised output and the productivity of operating equipment to size this year's hours. When required private hours exceed those offered, both local production and export shipments fall. Lower realised output can then reduce the following year's workload. These swings warrant testing the annual timing rule before treating either outcome as durable.

**The wider search finds an alternative, with substantial remaining risk.** When the standard offers fail, the [planner](../national/iraq/life/security.py) retries the construction catalogue setting and nearby increments with the proposed, half and zero extra import fallback. It preserves participation and care terms. At 20% participation, the first passing option has a 42% investment offer and 42.5% fallback. Its lowest FX margin is $28.82bn. Housing is short in 16 years and public care falls short every month.

That option clears only **five of ten** further checks across five participation levels and two automation profiles. At 18% participation with standard automation it misses 11 months of basics. At 20% with slower automation it misses 158. The first passing offer is a candidate for further investigation. It cannot establish an optimal investment rate.

## Reproduce the checks

Run from the repository root. Use a fresh output directory for each replay.

```sh
python3 -B national --economy --out /tmp/seal-basic-orders
python3 -B scripts/transition_grid.py --check
python3 -B scripts/industrial_plan.py --check
(cd national && python3 -B -m unittest test_basic_orders test_security)
```

To replay a shortage and a processor return together, start with the [published Basket first terms](data/transition-terms.json).

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
t = json.loads(Path("docs/data/transition-terms.json").read_text())
t["plants"] = json.loads(Path("national/iraq/life/example.json").read_text())["plants"]
t["plants"][0]["return_fraction"] = 0.2
t["policy"]["basket_stock"] = {"2035-06": {"Food and eating at home": 0}}
Path("/tmp/seal-stress.json").write_text(json.dumps(t))
PY
python3 -B national --economy --terms /tmp/seal-stress.json --out /tmp/seal-stress
```
