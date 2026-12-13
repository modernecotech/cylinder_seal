# Who can deliver and maintain a PET shade order?

Four independent businesses supply covered space for domestic market operators. A customer pays for installed area and annual upkeep. Each supplier must cover its own equipment and working costs before receiving payment. With no processing equity, the order cannot start even if the installer has cash. There is no imported replacement supplier in this experiment.

The [coefficients](chain.json) and [scenario settings](design.json) are illustrative assumptions for 2027–2051. All monetary amounts in the accounts are constant model USD millions. Prices in this table are USD per unit sold.

| Firm and owner | Paid unit | Price | Owner commitment | Equipment | Imported share |
|---|---|---:|---:|---:|---:|
| Sorting cooperative | Tonne of qualified PET sold to the processor | 960 | $0.84m | $0.45m | 30% |
| Polymer investors | Tonne of pellets sold to the fabricator | 3,000 | $2.50m | $1.40m | 70% |
| Weaving partnership | Square metre of fabric sold to the installer | 7 | $6.10m | $2.40m | 65% |
| Installer association | Square metre installed for market operators | 13 | $10.70m | $0.75m | 50% |
| Same installer | Previously installed square metre maintained for one year | 0.90 | Shared | Hand tools | Included in operating costs |

## What the comparison tests

- **Who pays?** Prior retained cash pays first. The owner supplies the outstanding amount from a finite commitment. This version has no loans, pooling, subsidy or forced transfers between businesses. Payment receipts enter closing cash after suppliers, wages, operating services, removal provision and tax. Tax applies to positive operating margins before equipment costs. Supplier sales cancel against the next firm's purchases. The final customer bill counts installation and maintenance only.
- **What gets made?** For a unit-scale chain, annual demand is 600,000 m². Installed shade contains 0.8 kg of PET per m². Sorting accepts an assumed 80% of incoming mass. Processing yields 89% of the qualified mass in pellets and fabrication retains 90% of pellet mass. The sorter handles at most 750 raw tonnes per year. At 40% sorting quality this limits delivery to 300,375 m² before financial or resource constraints. Lower quality can leave too little cash for replacement. A lower cumulative waste total can also signal lost production.
- **What lasts?** Equipment lasts eight years. Installation requires a complete set across all four businesses. The $5m set needs $3.05m of import funding at unit scale. A missing renewal halts new orders. The installer can still service earlier cohorts using hand tools. Servicing has first call on available cash, workers, water and electricity. Only serviced or newly installed area counts as usable. Each installation retires after six years even if service was interrupted.
- **What returns?** The installer deposits $0.30 per m² in a separate account for removal at retirement. A domestic contractor receives that amount when the cohort retires. Up to 65% of retired PET can re-enter sorting if there is a buyer this year. Returned material displaces fresh feed one for one and faces the same quality test. Unused retirements and production losses enter residual waste. External PET feed equals the change in installed PET plus waste. These quantities cover the polymer in shades. Equipment, coatings, fixtures and transport are outside that mass boundary.
- **Who works?** Job counts are paid full-time equivalents for sorters, process operators, weavers and installers. Hours scale with actual throughput and service. The model does not establish who leaves another job, whether a worker owns a share or how much extra income reaches an individual household.

## Change the experiment

From the repository root, use separate new directories for each export.

```sh
python3 -B national --profile chain --out shade-base
python3 -B national --profile chain --changes '{"processor_equity_m":0}' --out shade-funding
python3 -B national --profile chain --changes '{"chain_quality":0.4}' --out shade-quality
```

The `chain_scale` setting multiplies plant size, equity commitments and customer orders. The `chain_demand` setting changes orders only. The `processor_equity_m` setting changes the processing firm's committed capital per unit of scale. The `chain_quality` setting varies the fraction that passes sorting.

The [model](../engine/chain.py) treats each year's orders as one matched batch. A new batch requires positive unit margins, available inputs and cash for every stage. There is no test of lifetime profitability before an order. The assumed uninterrupted customer commitments, work rates, technical performance and costs need independent evidence. Actual procurement would require site-level demand, resin testing, strength and durability data, replacement quotes and evidence of collection and disposal costs. The [tests](test_chain.py) cover shortened service, funding and renewal interruptions, independent balances and returns.
