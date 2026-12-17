# Which run produced this table?

[Current model and commands](../../national/README.md) · [Baseline and limitations](../iraq-calibration.md) · [Older research](../../national/STUDIES.md)

Use [Basket first](transition-terms.json) as the reference. [Compare the three national cases](../../README.md#which-national-scenario-am-i-reading) before joining data. The managed handover has a separate population path and a larger credit facility. The detailed [monthly FX](iraq-fx-monthly.csv) and [domestic](iraq-domestic-monthly.csv) tables belong to Shared prosperity. The worker generator also checks the front-page comparison, handover milestones, insurance and [loan tables](../../national/FOREIGN_EXCHANGE.md#reproduce-the-comparison).

Run each command from the repository root. Each generator uses the documented terms for its comparison. Add `--check` to compare a fresh build with the publication. Some commands also regenerate charts and sections of the front page. Keep the listed sequence when rebuilding the entire collection.

## Current reference, calibration and tests of alternatives

| Rebuild | Tables and inputs |
| --- | --- |
| `python3 -B scripts/gateway.py` | [Open Iraq](../../national/GATEWAY.md) · [Cases](iraq-gateway-cases.csv) · [Annual accounts](iraq-gateway-annual.csv) · [Products](iraq-gateway-products.csv) · [Dispatch](iraq-gateway-lines.csv) · [Qualifications](iraq-gateway-skills.csv) · [Networks](iraq-gateway-works.csv) · [Processors](iraq-gateway-processors.csv) · [Suppliers](iraq-gateway-suppliers.csv) · [Partners](iraq-gateway-markets.csv) · [Chart](../images/iraq-gateway.svg) |
| `python3 -B scripts/briefing.py` | [Annual accounts](iraq-briefing.csv) · [Missed guarantees](iraq-briefing-gaps.csv) · [Buyer tests](iraq-trial-buyers.csv) · [Bilingual reader](../iraq-briefing.html) · [Chart](../images/iraq-briefing.svg) · [Printing and methods](../iraq-briefing.md) |
| `python3 -B scripts/machine_tools.py` | [Machine policies](iraq-machine-cases.csv) · [Annual budgets](iraq-machine-annual.csv) · [Six machine lines](iraq-machine-plants.csv) · [Terms](iraq-machine-terms.json) · [Chart](../images/iraq-machine-tools.svg) |
| `python3 -B scripts/technology_transition.py` | [Technology cases](iraq-technology-cases.csv) · [Annual domestic and FX budgets](iraq-technology-transition.csv) · [Staged terms](iraq-technology-terms.json) · [Work chart](../images/iraq-technology-work.svg) |
| `python3 -B scripts/worker_transition.py` | [39 national cases](iraq-worker-cases.csv) · [National monthly accounts](iraq-worker-monthly.csv) · [All modelled governorates](iraq-worker-regions.csv) · [Annual accounts](iraq-worker-annual.csv) · [National timeline](../iraq-worker-transition.html) |
| `python3 -B scripts/transition_income.py` | [transition-hours-2034.json](transition-hours-2034.json) · [transition-hours.csv](transition-hours.csv) · [transition-income-infeasible.csv](transition-income-infeasible.csv) · [transition-income-years.csv](transition-income-years.csv) · [transition-income.csv](transition-income.csv) · [transition-terms.json](transition-terms.json) |
| `python3 -B scripts/sector_guide.py` | [iraq-capacity-review.csv](iraq-capacity-review.csv) · [iraq-feedback-monthly.csv](iraq-feedback-monthly.csv) · [iraq-feedback.csv](iraq-feedback.csv) · [iraq-group-months.csv](iraq-group-months.csv) · [iraq-household-sources.csv](iraq-household-sources.csv) · [iraq-programme-decisions.csv](iraq-programme-decisions.csv) · [iraq-regional-provision.csv](iraq-regional-provision.csv) · [iraq-sector-exports.csv](iraq-sector-exports.csv) · [iraq-sector-invoices.csv](iraq-sector-invoices.csv) · [iraq-sector-sites.csv](iraq-sector-sites.csv) · [iraq-utility-orders.csv](iraq-utility-orders.csv) |
| `python3 -B scripts/calibration.py` | [iraq-baseline.csv](iraq-baseline.csv) · [iraq-buyer-pools.csv](iraq-buyer-pools.csv) · [iraq-demography.csv](iraq-demography.csv) · [iraq-scale.csv](iraq-scale.csv) |
| `python3 -B scripts/review_stresses.py` | [iraq-review-stresses.csv](iraq-review-stresses.csv) |
| `python3 -B scripts/sustainability.py` | [iraq-security-cases.json](iraq-security-cases.json) · [iraq-security-months.csv](iraq-security-months.csv) · [iraq-security-years.csv](iraq-security-years.csv) · [iraq-security.csv](iraq-security.csv) |
| `python3 -B scripts/physical_provision.py` | [iraq-provision-cases.json](iraq-provision-cases.json) · [iraq-provision-months.csv](iraq-provision-months.csv) · [iraq-provision-sites.csv](iraq-provision-sites.csv) · [iraq-provision-terms.json](iraq-provision-terms.json) · [iraq-provision-years.csv](iraq-provision-years.csv) · [iraq-provision.csv](iraq-provision.csv) |
| `python3 -B scripts/service_equipment.py` | [iraq-service-equipment-cases.json](iraq-service-equipment-cases.json) · [iraq-service-equipment-months.csv](iraq-service-equipment-months.csv) · [iraq-service-equipment-orders.csv](iraq-service-equipment-orders.csv) · [iraq-service-equipment-terms.json](iraq-service-equipment-terms.json) · [iraq-service-equipment-years.csv](iraq-service-equipment-years.csv) · [iraq-service-equipment.csv](iraq-service-equipment.csv) · [iraq-service-shifts.csv](iraq-service-shifts.csv) · [iraq-service-time-off.json](iraq-service-time-off.json) |
| `python3 -B scripts/transition_grid.py` | [iraq-transition-credit.csv](iraq-transition-credit.csv) · [iraq-transition-grid.csv](iraq-transition-grid.csv) · [iraq-transition-months.csv](iraq-transition-months.csv) · [iraq-transition-work.csv](iraq-transition-work.csv) |
| `python3 -B scripts/outreach.py` | [iraq-outreach-projects.csv](iraq-outreach-projects.csv) · [iraq-outreach-terms.json](iraq-outreach-terms.json) · [iraq-outreach.csv](iraq-outreach.csv) |
| `python3 -B scripts/international_markets.py` | [iraq-buyer-orders.csv](iraq-buyer-orders.csv) · [iraq-international-terms.json](iraq-international-terms.json) · [iraq-market-attribution.csv](iraq-market-attribution.csv) · [iraq-market-evidence.csv](iraq-market-evidence.csv) · [iraq-market-scenarios.csv](iraq-market-scenarios.csv) · [iraq-market-work.csv](iraq-market-work.csv) · [iraq-wallet-terms.json](iraq-wallet-terms.json) |

## Earlier investment calendars and household rules

These published comparisons predate Basket first. Their spending and export totals belong to separate scenarios. Run `industrial_plan.py` once for the industrial workbook and all three indented sections. Its [timing](../../scripts/investment_timing.py), [visitor](../../scripts/visitor_economy.py) and [competition](../../scripts/competitive_investment.py) modules are imported by that command.

| Rebuild | Tables and inputs |
| --- | --- |
| `python3 -B scripts/render_readme.py` | [iraq-credit.csv](iraq-credit.csv) · [iraq-domestic-and-fx.csv](iraq-domestic-and-fx.csv) · [iraq-domestic-monthly.csv](iraq-domestic-monthly.csv) · [iraq-free-city.csv](iraq-free-city.csv) · [iraq-fx-monthly.csv](iraq-fx-monthly.csv) · [iraq-growth.csv](iraq-growth.csv) · [iraq-shared-prosperity.csv](iraq-shared-prosperity.csv) · [iraq-sourcing.csv](iraq-sourcing.csv) |
| `python3 -B scripts/resident_demand.py` | [iraq-resident-demand.csv](iraq-resident-demand.csv) |
| `python3 -B scripts/industrial_plan.py` | [iraq-capital.csv](iraq-capital.csv) · [iraq-export-orders.csv](iraq-export-orders.csv) · [iraq-industrial-orders.csv](iraq-industrial-orders.csv) · [iraq-infrastructure.csv](iraq-infrastructure.csv) · [iraq-invoices.csv](iraq-invoices.csv) · [iraq-local-markets.csv](iraq-local-markets.csv) · [iraq-programme.csv](iraq-programme.csv) · [iraq-projects.csv](iraq-projects.csv) · [iraq-rollout-tests.csv](iraq-rollout-tests.csv) · [iraq-service-orders.csv](iraq-service-orders.csv) · [iraq-tertiary.csv](iraq-tertiary.csv) |
| ↳ Investment timing in `industrial_plan.py` | [iraq-early-capital.csv](iraq-early-capital.csv) · [iraq-early-domestic-monthly.csv](iraq-early-domestic-monthly.csv) · [iraq-early-fx-monthly.csv](iraq-early-fx-monthly.csv) · [iraq-early-invoices.csv](iraq-early-invoices.csv) · [iraq-early-orders.csv](iraq-early-orders.csv) · [iraq-timing.csv](iraq-timing.csv) |
| ↳ Visitor economy in `industrial_plan.py` | [iraq-product-markets.csv](iraq-product-markets.csv) · [iraq-service-comparison.csv](iraq-service-comparison.csv) · [iraq-visitor-routes.csv](iraq-visitor-routes.csv) |
| ↳ Competition in `industrial_plan.py` | [iraq-competition.csv](iraq-competition.csv) · [iraq-competitive-exports.csv](iraq-competitive-exports.csv) · [iraq-domestic-bids.csv](iraq-domestic-bids.csv) |
| `python3 -B scripts/family_income.py` | [iraq-family-income.csv](iraq-family-income.csv) · [iraq-family-tooling.csv](iraq-family-tooling.csv) · [iraq-family-wallets.csv](iraq-family-wallets.csv) |
| `python3 -B scripts/human_development.py` | [iraq-guardrails.csv](iraq-guardrails.csv) · [iraq-human-development.csv](iraq-human-development.csv) · [iraq-technology.csv](iraq-technology.csv) |
| `python3 -B scripts/wellbeing.py` | [iraq-wellbeing-infeasible.csv](iraq-wellbeing-infeasible.csv) · [iraq-wellbeing-years.csv](iraq-wellbeing-years.csv) · [iraq-wellbeing.csv](iraq-wellbeing.csv) |
| `python3 -B scripts/wellbeing_reader.py` | [Offline comparison](../iraq-wellbeing.html) and [front-page table](../../README.md#which-plan-improves-everyday-life) from the wellbeing data above |

## Independent inputs and prototypes

* The [project worksheet](iraq-project-pipeline-template.csv) is a blank planning input.
* The [affordability example](historical/iraq-affordability-model.csv), [revenue illustration](historical/iraq-revenue-generation-model.csv) and [tourism proposal](historical/iraq-tourism-revenue-benefits-model.csv) are preserved source tables from the [ten-year proposal](../indhc-10-year-plan.md). These have no national replay command.
* The [integrated growth](iraq-integrated-growth-impact-timeline.csv) and [benefits](iraq-comprehensive-benefits-timeline.csv) assumptions remain at the paths referenced by Rust analytics and SQL migrations. Neither is a current settlement. No duplicate copy is needed.
* The [payment scenarios](payment-scenarios.csv) belong to the independent prototype. [Run the Rust example](../payment-scenarios.md) to verify its output.
