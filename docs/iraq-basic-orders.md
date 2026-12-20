# What can a resident obtain without wages?

**Basket first funds a basic domestic order of $1,970 per resident in 2050.** The $80,135 annual average also includes voluntary orders, earnings and savings. Those sources cannot repair a missed basic delivery in the [household assessment](../national/iraq/life/security.py). All values here use constant 2024 dollars unless labelled IQD.

[National plan](../NATIONAL_RECORD.md) · [Household and financing tests](data/iraq-security.csv) · [Transition results](data/iraq-transition-grid.csv) · [Monthly evidence](data/iraq-transition-months.csv)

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

**What changed when we matched production to available hours?** The [paired study](data/iraq-transition-grid.csv) replays the same 100 settings under both rules. The earlier rule reproduces the previous published results. The revised rule applies to Basket first and its physical plans. The 100 settings overlap, so these counts cannot predict the probability of success.

| Outcome in the 100 settings | Earlier rule | Revised schedule |
| --- | ---: | ---: |
| Full basic entitlement and both goods tests in every month | 29 | 72 |
| Also clear the debt, arrears and opening FX tests | 21 | 65 |
| No annual fall in real GDP from 2034 through 2050 | 5 | 83 |
| Annual GDP declines across the 1,700 annual comparisons | 615 | 71 |
| Worst annual GDP change | −86.9% | −54.5% |
| Verified universal access | 0 | 0 |

The revised schedule preserves all 21 previous financing passes. The number of months with inadequate basics falls in 70 settings and stays unchanged in 30. **Some outcomes get worse.** In 18 settings the final share of care need met declines. Two see more years of falling GDP and two see more months of insufficient farm water. The model still assumes one national pool of private skills and a rapid pace of equipment adoption. No growth rate is imposed.

### The five neighbouring offers

Half of released public hours can move to other activities. From 2034 people offer 20% of conventional private hours. Imports can replace half of displaced wallet orders. All five runs use the faster automation profile. Actual investment still needs finance, equipment and crews. Purchases include ordinary spending and savings.

| Investment offer | Earlier months short | Revised months short | Earlier worst annual GDP change | Revised worst annual GDP change | 2050 purchases per resident | 2050 non-crude exports, $bn |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40% | 9 | 0 | −78.3% | +6.1% | $32,437 | 825.4 |
| 41% | 0 | 0 | −69.1% | +7.3% | $35,653 | 955.8 |
| 42% | 0 | 0 | −69.9% | +9.5% | $38,651 | 1,099.6 |
| 43% | 11 | 0 | −85.2% | +1.2% | $40,729 | 1,184.7 |
| 44% | 11 | 0 | −85.0% | +6.0% | $43,412 | 1,287.8 |

![Annual GDP and household purchases in the 42% offer from 2033 to 2050 under both staffing rules](diagrams/iraq-transition-work.svg)

1. **Separate manual work from machine output.** Previously, a shortage of manual hours reduced the whole production line. A weak year then reduced the following year's estimated workload, even when customers still wanted the goods. The [new calculation](../national/SETTLEMENT.md#how-much-can-the-available-crews-produce) tests the actual workload against installed machines and available people. Review, rework and support still require time. It uses unfilled orders to size future bids. They earn no income or digital IQD.
2. **Allow time to complete a grid replacement.** At 42% investment in 2043, the grid could start 43.70 GW before competing site work and the next stage are considered. It starts 12.14 GW. The larger construction stage needs 54.04 million hours, the available estimate for that stage. Outstanding power needs return in later tenders. See the [annual comparison](data/iraq-transition-work.csv) and [monthly settlements](data/iraq-transition-months.csv).
3. **Check what families receive.** All five still have housing shortages in 11 years. Public care covers only about 32.2% of estimated need in 2050. None demonstrates independence from work for every household.

### When more credit does not fix the shortage

At 42% investment with the **slower automation** profile and the same 50% import fallback, the first miss is January 2034. There are 1.70 billion private hours available for a workload that would need 8.45 billion. Equipment and workers together can serve 26.7% of the requested private workload. Opening FX is $170.17bn, yet the basic claim falls short by $814m equivalent.

The [equipment credit comparison](data/iraq-transition-credit.csv) increases the line from $150bn to $212.5bn. Both runs draw $50.20bn, miss 65 months and record 72 months of Treasury arrears. The larger unused line cannot operate equipment or supply a missing shift. The planning question is which capabilities can be commissioned before 2034 and which services need qualified cover.

The [planner](../national/iraq/life/security.py) can now accept the original 52% investment and 85% fallback offer with faster automation and 20% private availability. Its lowest opening FX margin is $2.84bn. The earlier planner’s alternative of 42% investment and 42.5% fallback clears seven of ten additional sensitivities. At 20% private availability it misses 67 months with slower automation. A passing offer establishes neither an optimum nor universal access.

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
