# Can demand support an Iraqi machinery industry?

The [national comparison](../NATIONAL_RECORD.md#making-machinery-in-iraq) tests whether orders from residents, Iraqi businesses and foreign customers could sustain a network of domestic suppliers. Its results are conditional on the [technology assumptions](PRODUCTIVITY.md), available customers, actual payment and supplier capability. The simulation does not establish the size of Iraq’s future market.

**Iraqi suppliers with credit** is the earlier comparison. The [shared prosperity plan](../NATIONAL_RECORD.md#what-changes-for-residents) retains the same domestic sourcing rules. Existing launch contracts remain in place. For ordinary orders the model buys as much as qualified Iraqi suppliers can deliver, importing the remaining finished equipment when funds allow.

## Two procurement choices with the same initial investment

Open **Imports & credit** in the national reader and find **What can Iraqi suppliers make?** Compare imported equipment with Iraqi suppliers, with or without credit. Choose the population path where births fall 1% a year to reproduce the numbers below. All amounts use constant 2024 dollars.

All four paths request the [same five years of industrial orders](FOREIGN_EXCHANGE.md) and keep existing foreign equipment contracts in place. The 40% long-run machinery share of ordinary investment describes the package of equipment to buy. The sourcing calculation determines how much of that package still needs foreign settlement.

In these four runs, the automation programme can place orders at year end using newly settled real output. For expansion, the task engine takes the greater of current conventional hours and the hours implied by that output at current productivity. It prices the extra equipment, checks available funds, setup labour, parts and FX content, and adds only funded purchases to next year’s stock. The previous method could require a second year to respond to a jump in workload. Neither method lets a current order change work already completed.

| Experiment | Credit | Annual imports in 2050 | Non-crude exports | GDP | Purchases per resident |
| --- | --- | ---: | ---: | ---: | ---: |
| Imported equipment | Yes | $1,547bn | $2,636bn | $3,281bn | $11,635 |
| Iraqi suppliers | Yes | $565bn | $2,977bn | $5,593bn | $11,963 |
| Imported equipment | No | $1,575bn | $2,681bn | $3,322bn | $11,737 |
| Iraqi suppliers | No | $550bn | $2,921bn | $5,475bn | $11,518 |

In the credit pair, annual imports fall by 63.5% while purchases per person rise by 2.8%. Investment supplied in Iraq rises from $827bn to $2,185bn in 2050. The annual field `local_investment_bn` measures investment less capital imports. It includes construction, installation and machinery. In the cash-only pair, purchases per resident fall. The combination of domestic production and early borrowing raises simulated annual real GDP growth to 13.38% over 2026–50 in the example. The model does not set a growth rate.

Across the ten population paths, the first year in which Iraqi suppliers fill over half of eligible machinery orders is 2033 or 2034. With credit, 2050 imports fall on every path. Purchases per person rise on nine of ten paths. Under the medium population assumptions they fall by $355 per person. These comparisons use the same supplier terms without fitting each population separately.

**The large cash balances need further work.** The example ends with $16.28tn in consolidated foreign cash and $10.58tn in producer cash equivalents. Those accounts describe overlapping positions. Adding them or treating all balances as household wealth would overstate what people can spend. The simulation has no exchange-rate response or automatic rule to recycle all surpluses into resident benefits. About $708bn of potential capacity also lacks willing labour in 2050. These results leave open how to convert more productive potential into time, services and affordable consumption.

## How a supplier wins an order

1. **Establish demand.** Match eligible invoices for ordinary investment machinery, household goods and inputs bought by Iraqi factories serving export markets. Other export suppliers can buy locally with remaining capacity. The model uses actual orders and the existing buyer, price, service and repeat-purchase calculations. Advertising a larger customer pool cannot book sales.
2. **Commission equipment.** The existing domestic supplier stock grows through paid tooling and commissioned facilities, with deductions for wear. Existing household substitutions use it first. The new calculation uses remaining qualified throughput and unused staffed plant after ongoing public, household, investment, venture and city orders. Plant has already been adjusted for electricity, water and labour availability. This is a national production estimate. No machine-specific yield, power or material balance has been verified.
3. **Use experience.** Each year starts with cumulative settled domestic machinery and eligible newly localised household sales plus collected factory exports through the preceding December. Intermediate inputs in exported goods earn no second experience credit. One illustrative learning curve multiplies qualified throughput by (1 + experience / $50bn) raised to 0.12. Doubling the expression in parentheses increases throughput by about 8.7%. Learning cannot create missing plant, staff or orders. Setting the exponent to zero removes this effect.
4. **Allocate production.** Share limited supplier capacity across machinery, factory inputs and household goods in proportion to orders. After existing orders are covered, a previously deferred capital order can proceed if there is enough remaining tooling, staffed production room, producer money and FX for its actual inputs. No extra borrowing is permitted for this second purchase. A strict import prohibition disables the route.
5. **Settle each invoice once.** In the example a $100 finished import becomes a $100 Iraqi invoice with $12 for imported feedstock and $5 for advanced parts. The producer pays $17 abroad. Domestic production uses $83 of plant room. The previous $100 foreign payment is removed. For a component embedded in a finished export, only its net reduction in import cost raises GDP. The supplier payment does not create another export or resident issue. Existing industrial credit, municipal contracts, selling fees, programme equipment and foreign city purchases are separate.
6. **Reinvest and pay workers.** The prior month’s local value enters the existing producer investment calculation. The same 25% payroll parameter used for export income applies to new local supplier value in the next wage offer. Actual wages still require willing labour and producer cash. The supplier invoice does not generate another payment merely because it changes the plan.

## What still leaves Iraq?

Around $1,947bn of invoices are fulfilled domestically in 2050 in the credit example, including $938bn of ordinary machinery. Of this total, $1,616bn represents local value. This is the difference against buying those particular goods at the same prices abroad. The difference between complete national import bills is smaller because production, household demand and exports all change.

| Foreign payment in the Iraqi supplier case, 2050 | $bn |
| --- | ---: |
| Raw materials for newly localised production | 233.69 |
| Advanced components for that production | 97.37 |
| Foreign selling costs and market support | 227.39 |
| Other imports outside these orders | 6.18 |
| Total | **564.63** |

The national accounts assign the raw material and component costs to the relevant household, capital or export invoice. They are already included in totals. The two shares are scenario inputs shared across goods and business inputs. A supplier producing a motor, an optical sensor and a software service would in practice need different input schedules. The aggregate model cannot determine which metals, control chips, machine tools or licences would still need importing. It assumes equal quality and price for eligible Iraqi supply. Reaching 100% of eligible orders says nothing about the origin of every component.

## What changes the result?

| Change from the credit example | Iraqi share of eligible machinery orders in 2050 | Imports | GDP | Purchases per person |
| --- | ---: | ---: | ---: | ---: |
| Main case | 100% | $565bn | $5,593bn | $11,963 |
| No learning gain | 79.85% | $1,179bn | $5,319bn | $14,876 |
| Imported content rises to 25% materials and 15% components | 100% | $1,020bn | $5,348bn | $14,379 |
| Twice the potential foreign customers | 100% | $620bn | $6,074bn | $11,654 |

The model allocates spare capacity to substitution after matching household claims. Higher plant utilisation can raise the next retail quote. Higher output also changes future labour needs, investment, operating costs and exports. The household measure includes wages, dividends and transfers. Use the reader’s separate living-cost and delivery tests to examine life without wages. Maximising domestic content alone does not maximise real purchases in these runs.

## Reproduce the comparison

Use Python 3.13 from the repository root. Choose a fresh directory for each export.

```sh
python3 -B national --economy --out national/output/supplier-run
python3 -B scripts/render_readme.py --check
```

Passing `--terms national/iraq/life/sourcing.json` reproduces this earlier supplier comparison. A different terms file replaces the default. In Python, `iraq.life.compare()` opens [Basket first](../docs/data/transition-terms.json). Pass [Shared prosperity](iraq/life/prosperity.json) for the earlier industrial budgets. Use `iraq.life.replay(**terms)` to run an explicit scenario without inheriting those defaults.

[Editable terms](iraq/life/sourcing.json) · [Supplier calculation](iraq/life/sourcing.py) · [Monthly settlement](iraq/life/settlement.py) · [Annual comparisons](../docs/data/iraq-sourcing.csv) · [Checks](test_settlement.py)

The monthly `programme_sourcing.csv` separates gross orders, deliveries, foreign content, prior supplier value and paid additional investment. Join by year and month to `programme_foreign_account.csv`, `programme_transactions.csv` and `programme_monthly.csv`. The annual `national.csv` contains supplier experience and equipment imports. The `trade.csv` column `iraqi_inputs_bn` measures each export product’s share of locally fulfilled input invoices. Monthly amounts use millions, annual amounts billions.

Remove `policy.sourcing` to buy the equipment abroad with unchanged automation planning. Set `policy.industry.line_bn` to zero to remove early credit. The three sensitivities change `policy.sourcing.elasticity`, the two foreign input shares, or `changes.orders`. The chart script replays all seven paths and the full national reader includes the four matched procurement choices across all ten populations.
