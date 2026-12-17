# What earns another round of investment?

These are proposed decision rules for research and public review. They do not confer authority, commit funds or establish that a supplier, customer or household has been verified. The [current model](README.md) and [scale audit](../docs/iraq-calibration.md) use **no private field records**.

## Run a local review

From the repository root, use the first command to reproduce the empty book. The second command uses the handover population and employer insurance. The third accepts two private JSON arrays. Either option may be omitted. Use newly assigned identifiers and keep names, addresses, payment details, source documents and the re-identification key out of Git. The output can include confidential programme information.

```sh
python3 -B scripts/field_checks.py
python3 -B scripts/field_checks.py --handover
python3 -B scripts/field_checks.py --initiatives /private/pilots.json --households /private/access.json
```

The empty order book exposes a January 2050 FX gap of $642.945m in Basket first and $722.205m in the [managed handover](HANDOVER.md). The difference reflects the full package of changed assumptions. The command labels the scenario on output and omits the underlying buyer and production-line references.

The [synthetic fixtures](test_calibration.py) show one complete record of each kind. The command runs a separate national replay with `policy.documented_orders`. An omitted policy in the usual run keeps the assumed markets. An empty list removes new catalogue demand and its investment bids. Existing receipts, the crude path and other programme exports still follow their own rules. Check `national_stop` before reading any conclusions. Missing evidence can expose a funding dependency without establishing the actual size of a market.

## Separate cooperation from commercial performance

Fund the social purpose on its own merits. For example, partner universities can measure course completion and research shared with Iraqi labs. A museum exchange can count access to translated collections. A diaspora distributor can test delivery and returns. Agree the outcome and comparison group before launch, and keep the buyer register independent of the promoter.

1. Give the initiative a unique `reference`, `review_year`, `channel`, social `objective`, measured `outcome`, `local_iqd` and `foreign_usd`. Record distinct participants `reached`, `aware`, `trusted` and `qualified` as nested counts. Define trust through a recorded action such as agreeing to a technical reference call. Include zero orders and failed trials. An audience alone generates no sales.
2. Record each end `buyer` and `product` once in `offers`, even when several channels helped. Include the `supplier`, `destination`, `unit`, `price` and comparable `rival_delivered`. Use the catalogue unit and price where present. Use 2024 USD per unit for `unit_local`, `unit_imports`, `unit_service`, `unit_freight`, `unit_insurance` and `daily_carry`. Enter `delay_days` and the effective seller-borne `duty` as a fraction of price. All amounts must describe the same terms of delivery.
3. Link a unique `market_file` to dated product classification, duties, eligibility and origin evidence, quality certification, route, insurance, settlement risk and counterparty screening for that destination. The reviewer sets `cleared` only after checking them. The code checks the decision and arithmetic. It cannot validate documents, the applicable law or an asserted zero duty.
4. Use `trial` and `repeat` records with a unique `receipt`, settlement `year`, units `delivered` and `returned`, `collected_usd` net of refunds, and `extra_cost_usd` including trial, return and aftercare costs outside unit costs. A missing repeat is `null`. Charge all shipped units. Reference a matched comparison for the same period, product and exposure in `comparison_ref` with its `comparison_usd` of collections. A worse result reduces programme surplus. The comparison cannot establish causality by itself.
5. Supply a `contracts` array with one entry per delivery year and reservation. Leave it empty without signed business. Identify a signed order and dedicated production reservation by unique `order_ref` and `lot_ref`. Give each physical production line a stable `facility` identifier. For each year provide a unique `capacity_ref` and `line_units` remaining for export. All reservations on that line in the same year must use the same reference, product, units and capacity. Their feasible unit totals must fit together. Specify `signed_year`, `delivery_year`, `requested_units`, and independently supported output equivalents for `plant_units`, `materials_units`, `skills_units`, `power_units` and `water_units`. Use remaining capacity after domestic obligations. Technical reviewers must reconcile reservations across suppliers and shared utilities. Changing a lot reference cannot create new capacity. The reviewer must check facility aliases and shared resources across lines. In a private run, `programme_field_collections.csv` links the end buyer, plant, paid pilot references, delivered and rival quotes, binding inputs and sales. New and repeat collections split the same modelled receipts.

The [order screen](iraq/life/fieldwork.py) subtracts comparison sales, delivered costs and the whole programme budget, converting local costs at the model exchange rate. It requires positive surplus, paid trial and repeat, clearance, a positive unit margin and a competitive delivered quote. The conservative comparison charges border costs to the supplier and also tests the all-in price against a rival. It can exclude premium offers. Only the smallest supported volume reaches the order book.

Orders become visible after signing and expire in the delivery year. Collections are apportioned by eligible order value. Repeat receipts cannot exceed the same end buyer’s paid business in the preceding year. [Factory bids and sales](iraq/life/trade.py) still face competition, construction delays, staffing, peak slots and collection risk. Pilot cash and costs belong to the evaluation record and are never posted again to national GDP or FX. National deliveries still use catalogue input shares, prices where available and collection rules. The evidence screen restricts eligible volume. It does not replace those cost accounts with audited invoices.

## Can the same household get everything it needs?

For each anonymous `household`, give its `year`, `month`, model `area` and `group`, and its monthly `unconditional_iqd` after unrelated commitments. Exclude wages, savings, borrowing and variable dividends. Record `may_decline_work` and `may_decline_purchases` separately. Use the [regional names](../docs/data/iraq-regional-provision.csv) and [household examples](../docs/data/iraq-group-months.csv). These group names serve as comparison categories.

The `services` object covers food, clothing, housing, water, electricity, care, health, transport and education. For each service, give a unique reservation `reference`, `unit`, units `needed` and `reserved`, out-of-pocket unit `price_iqd`, `wait_days`, `agreed_days`, `reachable`, `quality_ok` and `declined`. Record an assessed zero need explicitly. A missing service stays unknown. Agree quantities, quality and waiting standards with residents before observing results.

The [household check](iraq/life/access.py) adds all required costs before testing affordability, even when a purchase was declined. A refusal can coexist with an accessible offer. It never counts as delivery. A documented failure takes precedence over unknown items. The output counts observed household months and reasons, without extrapolating a sample to Iraq. A successful test cannot override national shortages or establish universal access.

## Who decides and who can challenge a decision?

| Decision | Proposed responsibility | Public evidence and remedy |
| --- | --- | --- |
| Basic provision | Local service teams and resident panels agree quantities and access standards. A separate appeals office handles missed claims. | Publish waiting times, shortages and remedies by area with privacy protection. Arrange an alternative provider while disputes are reviewed. Declining a shift, purchase or survey must leave the entitlement intact. |
| Asset control | Register each publicly financed asset, beneficial owners, taxpayer contribution, worker representation and operator mandate. Separate the owner from the operator and procurement panel. | Publish competing bids, conflicts and recusals. Independent auditors check related parties, reserved capacity and maintenance. Residents and workers can challenge an award before further draws. |
| Investment | Regional panels propose repairs and additional production. A national investment committee publishes the cost, delivery date, imported inputs and alternative uses of funds. | First address essential shortages. Stage commercial work against receipts. Record unsuccessful trials, contract changes and reasons for any exception. Review cultural and research budgets against their own outcomes. |
| Surplus | Operators reconcile collections, servicing, renewal, debt and owner claims before the public owner decides distributions and reinvestment. | Publish a reconciliation from sales to retained FX, local returns and new assets. Independent review can suspend discretionary expansion. The basic entitlement remains separate from distributions. |

A decision register should retain the proposal, evidence version, dissent, vote, appeal, correction and next review date. These institutions still require public design and implementation. No elected body, appeal or enforcement process is simulated here.
