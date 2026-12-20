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

## What reaches the foreign currency account?

The field check reports all catalogue lines without supported orders, plus each offer’s destination, product, unit, delivered and competing quotes, pilot collections, comparison and eligible order value. Failed offers stay visible even when the national replay stops. The report omits buyer, receipt and production-line identifiers. Keep even the summary private because product and market combinations can identify counterparties.

1. **Pilot cash.** For a complete FX calculation supply both `unit_compliance` (additional cost per shipped unit outside other charges) and `fx_costs` on the offer. In the latter object give the overseas portion in USD per shipped unit for `service`, `freight`, `insurance`, `duty`, `carry` and `compliance`. Give the overseas portion of each lot’s extra cost in `trial_extra` and `repeat_extra`. Use zero for an absent repeat. Each portion must fit its corresponding cost. Imported inputs are already foreign and must never be repeated in the split. A missing split leaves the pilot net FX unknown.
2. **Evaluation.** Offer `net_fx_usd` deducts those FX costs on every shipped unit, including returns and unpaid deliveries. Programme `net_fx_usd` deducts foreign programme work once. This is cash retained from the submitted business. The separate `surplus_usd` test uses incremental collections and all economic costs. Neither amount is a new posting to the national accounts.
3. **National replay.** A signed order competes for delivery. The private collections table splits final imported inputs and selling fees by each reservation’s share of eligible value after Iraqi sourcing and local processing replace imports. For each product and year with orders, `net_fx_bn` sums to the national line’s collected sales less those two costs. This measure excludes subsequent owner distributions and financing. The separate `quote_net_fx_bn` uses the offer’s FX cost on delivered units, including unpaid shipments. It stays unknown without a split. Compare it with the national calculation to spot missing costs. Adding the two would count the same sale twice.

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

## Paid trials before production expands

Use [the national comparison](../NATIONAL_RECORD.md#what-would-need-to-be-demonstrated) to isolate the effect of absent evidence. The reference still uses engineering scenarios. The five alternatives admit expansion only for recorded trials in the selected families. No customer, supplier or equipment records have been supplied for the public runs.

For a private review, give `scripts/field_checks.py` a JSON object with any of the keys `machines`, `ai` and `robotics`. Each value is an array of dated expansion lots. An omitted family follows the scenario. An empty array means there is no supporting evidence for any new award in that family. The private command also tests the national account with only documented catalogue customers. To keep a complete customer book, include every eligible initiative in the same file. Without an initiatives file the order register is empty.

```sh
python3 -B scripts/field_checks.py --trials /private/production.json --initiatives /private/pilots.json
```

For the empty-register replay, the entire contents of the production file are `{"machines":[],"ai":[],"robotics":[]}`. Keep private files outside the repository. The [input reader](iraq/life/trials.py) checks the following fields. Monetary fields use 2024 USD. Use separate third-party review to authenticate receipts, technical results, capacity, ownership and signatures.

| Fields | Meaning |
| --- | --- |
| `line`, `unit` | One of the six [machine lines](MACHINE_TOOLS.md) and its physical output unit, or a [task identifier](iraq/life/technology_progress.py) and its exact task unit. Powered motion identifies robotics. |
| `supplier`, `buyer`, `facility` | Stable de-identified parties and one separately metered production line. Use the same line identifier across programmes. A line-year can only be reserved once. |
| `test_ref`, `trial_ref`, `repeat_ref`, `capacity_ref` | Independent record references for the acceptance test, initial and repeat collections and a signed expansion reservation. Each reference is used once across production and export records. |
| `trial_year`, `repeat_year`, `review_year`, `order_year` | Test, repeat, review and subsequent procurement decision. The decision comes after the review. The national model commissions funded capacity the following year. |
| `accepted`, `repair_passed` | Boolean decisions against the buyer’s recorded specification and a demonstrated repair. A failed test stays visible with zero qualifying capacity. |
| `tested_units`, `accepted_units`, `operator_hours` | Trial output, accepted output after defects and human operating time including inspection and review. Record rework once. |
| `hours`, `kwh`, `water_m3`, `imports_usd` | Measured line hours, electricity, water and foreign inputs for the complete trial including rejected items. Use zero only for an observed zero. |
| `collected_usd`, `local_cost_usd`, `warranty_usd`, `repeat_units`, `repeat_usd` | Initial net collection, domestic trial costs excluding imports and warranty, warranty provision, accepted repeat quantity and its net collection. The report shows the initial margin after all three costs. An expensive first trial can still demonstrate a useful process. Expansion must secure funding in the national procurement account. |
| `reserved_units`, `reserved_hours`, `reserved_kwh`, `reserved_water_m3`, `reserved_imports_usd` | Contracted annual expansion volume and its dedicated resources. Measure new commitments separately from existing equipment and existing orders. |

**What can be commissioned?** Each positive measured input supports the accepted trial volume multiplied by the reserved input divided by actual trial use. Take the smallest supported volume across the contract and inputs. For machines, value it at the lower collected unit price from the initial and repeat lots. This bounds incremental rated capacity in the equipment allocation. For AI and robots, convert work to equivalent conventional hours using the task definition. The normal procurement, budget, staffing, installation, power and service-life tests continue to apply.

**What can reduce workload?** The net fraction for each task is accepted units less conventional units equivalent to operator time, divided by tested units. A nonpositive gain does not qualify. The book pools simultaneous lots of the same task in proportion to supported capacity. The engine limits savings on attempted work to the weighted demonstrated rate of the surviving commissioned purchases. Remaining work stays with people. A subsequent machine generation needs a new dated reservation. The screen covers the six dedicated domestic lines and the twelve AI and robotics tasks. It does not validate unrelated productivity assumptions, imported equipment availability, training records or the care workforce.

Earlier trial cash and energy do not enter GDP, issuer accounts or FX again. The operating simulation still prices subsequent installations using national engineering assumptions. The five production sensitivities in the [briefing](../docs/iraq-briefing.md) keep the customer assumptions fixed. The two [customer stresses](../docs/data/iraq-trial-buyers.csv) additionally require documented buyers. Their first FX shortfall is a failure to settle one month. Further borrowing needs remain unknown.

## Attributing an introduction to a sale

An offer may include a `lead` object containing `programme` matching the project reference, `buyer` matching the end buyer, and four records named `reached`, `aware`, `trusted` and `qualified`. Each record needs a distinct source `reference` and a `year`. A commercial office introduction, documented response, independent assessment and consent to an offer can establish this sequence. They must be chronological and precede or coincide with the initial trial.

The private report retains the programme’s social goal, measured outcome, local and foreign budgets, funnel counts and distinct traced buyers. Only linked, cleared offers with trial **and** repeat collections enter `traced_incremental_usd`. This amount subtracts the comparison and can be negative. Existing orders without channel evidence can still be real sales. They earn no outreach attribution. Later payments carry the channel only when a linked offer generated an eligible contract. These figures are subsets of receipts. A documented introduction alone cannot establish causation or prove that a sale would otherwise have been lost.

## Documented delivery and commissioning

Use the [two national paths](GATEWAY.md#what-can-iraq-finance) to distinguish what Iraq could attempt from what the submitted records support. The public evidence run has empty registers. It tests how much the ambition depends on unconfirmed business, technology and electricity. Zero supported sales tells us about the register. Iraq’s actual trade is not zero.

Run either command from the repository root. The second reads one local JSON object. Keep it outside the repository. The command prints only aggregate years, the first funding failure if any and the result of the monthly financing test. Never publish a private simulation dump. The model can check accounting, dates, references and limits. A reviewer must authenticate the documents, ownership, reserved inputs, contract enforceability and actual payments.

```sh
python3 -B scripts/field_checks.py --gateway
python3 -B scripts/field_checks.py --gateway /private/iraq-records.json
```

The empty input has the following structure. Supply all four top-level arrays and all three trial families as shown.

```json
{
  "initiatives": [],
  "trials": {"machines": [], "ai": [], "robotics": []},
  "deliveries": [],
  "sites": [],
  "grid": []
}
```

### When an order can pay for imports

1. **Bid.** Use the programme and order records above for `initiatives` and the paid technology tests for `trials`. Each offer needs its FX cost split. An eligible signed contract can inform a bid only after its signing year. The available amount is bounded by the factory, materials, skills, power and water reserved for the same line. A known reservation for the following year may trigger paid tuition before a plant opens. Tuition still draws on available cash, mentors and seats. Qualified staff arrive after course completion.
2. **Deliver.** Each item in `deliveries` supplies `order_ref`, unique `delivery_ref` and `receipt`, settlement `year`, units `delivered` and `returned`, `collected_usd` after refunds and boolean `verified`. Only the contract delivery year qualifies. A delayed payment needs separate evidence and is outside this version. Collections cannot exceed accepted units at the order price. A forecast never reads this later receipt.
3. **Settle.** Cap the sale at the smaller of the backed order and the net receipt. The national model may realise less due to competition, staffing, equipment, utilities, working cash or collection losses. It charges national imported inputs and selling costs once. The private document is evidence for the transaction and never a second cash deposit. The earlier paid trials and programme expenses are historical tests outside the replay. The resulting cash is a conservative scenario, not a bank reconciliation.
4. **Reconcile.** Every completed year's non-crude receipts must equal inherited trade plus catalogue sales. The separate visitor and digital programme cannot add assumed foreign fees. Oil and the inherited trade run-off use the same assumptions as Open Iraq. The published [evidence ledger](../docs/data/iraq-gateway-evidence.csv) retains completed years through the first failure. It never fills a stopped year with zero income. Closing FX is a national balance after other flows. Catalogue net FX excludes investment and debt service.

### When a grid package can supply electricity

Each item in `grid` represents one additional project. Use distinct evidence references, including distinct reservations for separate projects using the same substation. An empty register leaves the existing electricity system in place and adds no capacity under this procurement programme.

| Record fields | How they enter the calculation |
| --- | --- |
| `project`, `site`, `funding_ref`, `equipment_ref`, `crew_ref` | Name the package and location. Identify the financing, equipment allocation and workforce. |
| `connection_ref`, `acceptance_ref`, `replacement_ref`, `accepted` | Supply the network reservation, acceptance decision, renewal plan and boolean decision. Rejected packages cannot start. |
| `start`, `online`, `nameplate_mw`, `connected_mw` | Start year and earliest operating year. Count at most the smaller of nameplate and connected power. Each new stage competes for the same national resources. |
| `local_m`, `fx_m`, `hours` | Separate total local and foreign construction allocations in millions of constant 2024 USD equivalent and installation hours. Both stage invoices consume those allocations. |
| `annual_upkeep_m`, `annual_fx_m`, `annual_hours` | Annual operating budget, its foreign component and staff hours. They limit how much can run. The national accounts must also fund actual operating invoices. |

The existing [power calculation](engine/technology/energy.py) prices each stage, including imports, closure provision and site work. Eligible packages compete in project identifier order after demand and the national budget are known. A cost increase can leave a partially funded stage unfinished. Completion requires the final invoice and the connection date. A December completion first supplies power the following year. Retirement follows the technology life. Replacement capacity needs its own funded package. The [annual procurement ledger](../docs/data/iraq-gateway-grid.csv) shows requirements in the ambition case. Its year labels are planning lots. Annual construction bills can cover several lots. A replacement value is neither a purchase nor an additional reserve.

### What a visitor route must prove

For tourism use the catalogue unit `general visitor trips` with the itinerary price from the [route register](iraq/life/data/visitor_economy.json). One site-year backs one order. Each `sites` entry must identify the exact `route`, `site`, `order_ref`, `approved_year`, operating `year`, first open year `opened` and local `consent` (boolean).

| Evidence | Fields |
| --- | --- |
| Booking history, funded facilities, water reservation, staff, access and local decision | `booking_ref`, `construction_ref`, `water_ref`, `staff_ref`, `access_ref`, `consent_ref` |
| Annual trip capacities | `measured_trips`, `funded_trips`, `access_trips` including transport and conservation limits, `staff_trips` |
| Water | `water_m3` and `water_per_night` in cubic metres per guest night |
| Seasons | `rooms`, `guests_per_room`, `peak_days`, `peak_occupancy`, `other_occupancy` as fractions, `peak_resident_nights` and `other_resident_nights` |

Use the lowest supported throughput. In each season subtract reserved resident guest nights before dividing the remaining guest nights by stay length and the season’s share of trips. The model also checks operating rooms built with national funds and protects resident peak access. A receipt for one itinerary cannot move to another route. The ambition run builds the proposed mix of routes. The documented run bids only for the gap between known orders and rooms already built or ordered on each specific route. When several routes share a settlement, they scale together to preserve customer shares. Seasonal measurements, consent, site carrying capacity and transport reservations require independent review. The 155 million trip experiment has no such evidence behind it.
