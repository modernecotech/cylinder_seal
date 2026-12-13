# Can paid learning make domestic cells competitive?

[National comparison](README.md) · [Earlier equipment study](../adaptive/CAPABILITIES.md) · [Learning equations](../engine/technology/innovation.py) · [Procurement](../engine/technology/capability.py) · [Material balances](../engine/technology/materials.py)

**In the worked example, lower conversion costs strongly affect the orders that follow qualification.** Domestic learning enables orders for 384 MWh of sodium-ion cells. With the same trial learning but no reduction in conversion costs, orders fall to 15 MWh. With cheap imports, a paid partnership achieves qualification and receives no production orders.

## Isolate the mechanism

Hold the annual equipment envelope at $500m, 500 GWh of electricity, 20 million m³ of water and 25 million staff hours. Foreign purchases can use up to the whole $500m ceiling. Within that envelope, up to $35m a year can fund tests. Use the adaptive buyer and the same external quality score of 1 in every year. These are **illustrative supplier experiments**. The national simulation can leave suppliers fewer resources after paying other commitments.

| Experiment over 2027–2051 | First year eligible by tests | All research, $m | Failed tests, $m | Local cell awards, MWh |
|---|---:|---:|---:|---:|
| No technical progress | Never | 160.94 | 7.91 | 0 |
| Slow progress that stalls | Never | 208.37 | 55.34 | 0 |
| Domestic learning | 2033 | 201.31 | 24.56 | 383.87 |
| Paid partnership | 2032 | 237.40 | 13.70 | 606.86 |
| Paid partnership, cheap imports | 2032 | 194.06 | 13.70 | 0 |

Research covers all five equipment families. Failed costs and imported knowledge fees are already included. MWh here measure new nameplate capacity ordered, including replacements. The operating account measures useful service separately after commissioning, maintenance, losses and interruptions. No local sale follows automatically from passing a test.

Run in `cylinder_seal/national` using the standard library.

```sh
python3 -B -m unittest transition.test_innovation
python3 -B - <<'PY'
from transition.test_innovation import experiment
from transition.innovation import profile
for research, future in [
    ("stagnant", "normal"), ("failure", "normal"), ("learning", "normal"),
    ("partner", "normal"), ("partner", "cheap"),
    (profile("learning", {"conversion": 0}), "normal"),
]:
    rows = experiment(research, future)
    first = next((2027+i for i,r in enumerate(rows) if r["cell_ready"]), "Never")
    print(first, *[round(sum(r[k] for r in rows), 2)
                   for k in ("research_m", "failed_m", "cell_orders_mwh")])
PY
```

## What a laboratory learns

The historical adaptive study uses the external quality score directly. The new study passes an `innovation` setting into the same procurement model. Production and laboratory work now maintain knowledge for each precursor and each product-route pair.

1. A test sees external quality plus opening knowledge for that specific candidate. The buyer must fund the full test, including staff, foreign inputs, test time, electricity and water. An unsuccessful test records its cost and result. A new trial needs an improvement over the last failed score. The stagnant buyer retains the earlier 0.015 improvement threshold and market pause.
2. A paid trial adds the sum of domestic progress and accessible transfer, multiplied by the product's response, machinery service fraction and the average of 1 and its weakest required skill. A partner supplies at most 0.06 additional progress under the preset. The lowest availability of software, parts and chips determines how much reaches the laboratory. At full access the fee adds 25% of nominal test cost times the import price factor. The fee and benefit both scale with access.
3. Operating local equipment adds 0.025 per effective target-equivalent of service to the corresponding route. Annual learning adds to 98% of opening knowledge. A ceiling limits the resulting stock. New knowledge affects bids and tests next year. The lifetime quote reduces local conversion labour and other domestic conversion costs by up to 36%, reaching the full reduction at 0.08 knowledge. Imported components, processing feed, energy for material conversion and prepaid disposal retain their own costs.
4. The default learning case uses progress 0.035 and a ceiling of 0.16. The stalled case uses 0.005 and a ceiling of 0.018. The stagnant case sets progress and practice to zero. The separate external experiment `experiment("stagnant", quality=1.10)` allows qualification without endogenous progress. These deterministic scenarios have no assigned probability.

## Qualification, procurement and retirement

The bidder needs current test passes for the cell design, converted salt and at least one of two carbon routes. A pass becomes usable next year for seven years. The [assumed thresholds](../adaptive/routes.json) remain 1.040 for salt, 1.025 for residue carbon and 1.090 for refinery carbon. The latest score is absent until measured. Expired evidence, missing skills, no usable feedstock, unacceptable price and a depleted budget can each prevent an award.

[EcoCollect's process model](https://github.com/modernecotech/EcoCollect/tree/main/national#what-do-local-shade-and-cell-orders-require) tracks the two independent domestic routes for cells and shade. The buyer selects the cheapest qualified carbon source with available feed at the current electricity price. Orders cannot exceed its annual supply and the buyer cannot switch midway through a batch. The model charges purchased inputs, reject treatment, processing electricity and water in the equipment bid. The `production` record reports actual order quantities after rationing. Dry inputs equal products plus process rejects. During operation dust affects shade and heat affects storage. At retirement, recoverable material plus residuals equal retired mass. Those materials earn no monetary credit and cannot simultaneously become refurbishment cores.

Use `profile("partner", {"response": {"salt": 0}})` for a partnership that cannot improve salt conversion. Change `limits` in tonnes or `yields` as fractions to test local supply or process uncertainty. The [tests](test_innovation.py) include an alternative biomass route, interruption of knowledge transfer, depleted research inputs, interrupted learning and stock balances.

## What the evidence permits

[Argonne's hard-carbon study](https://www.anl.gov/argonne-scientific-publications/pub/206349) supports testing impurity and defect control. [Research on modified petroleum coke](https://pure.dongguk.edu/en/publications/transforming-petroleum-coke-into-high-performance-carbon-anodes-f/) motivates a separate refinery route. [Research on coated textiles](https://welab.umass.edu/patamia-et-al-2024-microstructured-reflective-coatings-on-commodity-textiles-for-passive-personal-cooling.pdf) motivates shade trials. Local feed quality, field durability, toxicity, product certification, effluent management, domestic equipment costs and production yields all require independent evidence. Scores, fees, knowledge retention, progression rates and material quantities here are hypotheses. No Iraqi factory performance or date of industrial readiness can be inferred from the table.
