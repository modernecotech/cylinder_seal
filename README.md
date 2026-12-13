# Cylinder Seal

[Understand Iraq today → choose a future → change a development plan → see who benefits and what it consumes → inspect the evidence.](https://github.com/modernecotech/cylinder_seal/tree/main/national/transition)

**[Who gains when machines do more?](national/transition/)** Compare private returns, a citizen fund, essential bills, cooperatives and a mixed plan with the same production. Follow paid hours, care, living costs, local materials trials and public obligations through 2051. The full proposed Baghdad railway enters the accounts once.

[Save the English explorer](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/transition/index.html) · [Read the six-page report](national/transition/output/pdf/iraq-work-and-ownership.pdf) · [Change assumptions](national/transition/METHODS.md) · [Compare 4,320 transition paths](national/transition/CONTINUITY.md) · [Original 2,880 cases](national/transition/results.parquet)

**[Can households get through the transition?](national/transition/CONTINUITY.md)** Compare paying people first, staging equipment orders, setting cash aside and sharing new power. Check how long households fall behind and what remains unpaid in 2051.

<details>
<summary>Earlier experiments and reference accounts</summary>

**[What should Iraq build now if technology and trade change?](national/adaptive/)** Compare interrupted imports, cheaper AI-assisted research and a hypothetical energy breakthrough abroad before Iraq gains access. [Save the offline explorer](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/adaptive/index.html) or [read the four-page report](national/adaptive/output/pdf/iraq-adaptive.pdf) on 2,880 matched cases and a separate test of service funding.

**[Follow one local investment through Iraq’s national accounts](national/coupled/)**. The [offline development explorer](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/coupled/index.html) traces Baghdad care, Nineveh mills and Hammar Marsh restoration through households, funding, displaced work and future obligations. [Read the four-page report](national/coupled/output/pdf/iraq-coupled.pdf) for the conditions that reverse the gains in 4,608 matched simulations.

**[Explore Iraq’s development atlas](national/atlas/)**. Select a place and compare how investment changes access, livelihoods, water use and cultural and habitat conditions through 2051. [Save the offline map](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/atlas/index.html) in English, العربية or کوردیی سۆرانی. The [four-page report](national/atlas/output/pdf/iraq-atlas.pdf) shows who gains and who gives something up across 36,864 simulated cases.

**Who gets the time saved by automation?** [Compare two hypothetical Iraqs](national/society/) that reach equal market task output in 2051 with different care arrangements, ownership and hours. The [offline reader](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/society/index.html) shows household gains and losses in English, العربية and کوردیی سۆرانی. The study includes 3,072 designs under twelve common futures.

**How can Iraq invest in better services while keeping existing obligations funded?** Cylinder Seal brings the accounts for households, firms, government, banks and trade into one national simulation. It uses monthly balances and annual investment decisions for 2027–2051. The proposed Baghdad railway and city services are detailed inputs to that national comparison.

**[Download the policy comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/choices/index.html)** and open it offline in English, العربية or کوردیی سۆرانی. A workshop can buy $55m of equipment without using opening national reserves and still end up with overdue loans. [Follow the money, compare grant and loan funding for the grid, or inspect the four shade suppliers](national/choices/).

For the ordinary reference, run `python3 -B national` from this directory. The reference keeps ordinary voluntary payments and existing budget responsibilities. The full Baghdad rail proposal stays in every case. No new development allowance, merchant preference, conversion deadline or institutional restructuring is required.

A procurement rule alone left $702m of retiring equipment unreplaced in one replay. Removing the rule closed that gap. In another experiment, removing the arrears veto changed nothing until a workshop had its own working cash. [Compare the funding records](national/choices/data/financing.csv) and [read the reasons behind each decision](national/choices/data/decisions.csv).

See the [national study guide](national/README.md) for a governorate map, household accounts, public finance and the English, Arabic and Sorani Kurdish workbench. The [combined portfolio study](national/synergy/) compares all 36 pairs of nine investment programmes at a fixed budget. Its [offline comparison](https://raw.githubusercontent.com/modernecotech/cylinder_seal/main/national/synergy/index.html) shows how sharing workers and infrastructure affects bills, job-years, imports and service continuity. Save the file and open it in English, العربية or کوردیی سۆرانی. The translations need local review.

| Question | Evidence to open |
|---|---|
| Which changes are optional? | [Institutional choices](docs/institutional-choices.md) · [Payment alternatives](docs/payment-scenarios.md) · [Grants, debt and macroeconomic advice](crates/cs-analytics/APPRAISAL.md) |
| Can services keep pace with population growth? | [6,192 budget cases, payment failures and employment effects](national/services/) |
| Who can pay when each household group keeps its own savings? | [5,160 household cases and the transfer comparison](national/household/) |
| Does a combined programme outperform its alternatives? | [12,900 runs and a freight experiment](national/synergy/) |
| Who performs maintenance when production stops? | [Crew capacity, payment priority and tariffs](national/upkeep/) |
| Can an operator pay for replacement when equipment expires? | [Operator savings and renewal contracts](national/renewal/) |
| What changes when oil, credit, weather and power fail together? | [Ten-factor stress comparison](national/sweep/) |
| How can I change the assumptions? | [Run a custom experiment](national/EXPERIMENTS.md) · [Methods](national/METHODS.md) · [Sources](national/inputs/sources.json) |

Each study reuses controls. Read its denominator before comparing results. The public investment allowance is a modelling assumption. The household funding gap remains unresolved, and no simulated receipt authorises a payment or dividend.

The [national programme](national/PROGRAMME.md) defines evidence still needed for the wider development plan. The institutional and payment software below explores how public commitments could be reviewed and audited.

- [Arabic institutional brief](INSTITUTIONAL_BRIEF_AR.md)
- [Institutional brief](INSTITUTIONAL_BRIEF.md)
- [Pilot design](PILOT_DESIGN.md)

</details>

## How the projects work together

The national model runs offline using [pinned versions and file hashes](national/inputs/snapshots.json). Use the links below to inspect how each calculation is produced. New upstream results enter the study only after review. [Browse the README index across all five projects](national/PROJECT-GUIDES.md).

| Project | What it supplies or checks |
|---|---|
| [Cylinder Seal](national/) | Applies the budget once, pays operators, allocates scarce resources and compares household and regional outcomes. |
| [EcoCollect](https://github.com/modernecotech/EcoCollect/tree/main/national) | Supplies the physical model, technology assumptions and integrated Baghdad account through 2051, including material recovery and power allocation. |
| [OpenSourceRail](https://github.com/modernecotech/OpenSourceRail/tree/main/cities/Baghdad) | Exports one full metropolitan reference. Rail capital, power and workshop hours enter through the integrated city account. Adding its capital a second time would overstate costs. |
| [OpenSourceDataCentre](https://github.com/modernecotech/OpenSourceDataCentre/tree/main/data/ai-ready) | Prices AI workloads and limits service by available power, equipment and renewal funding. The existing city records host is accounted for separately. |
| [platform-automation](https://github.com/modernecotech/platform-automation) | Supplies the balance and behaviour checks and explains how to verify a five-repository workspace. |

For a practical example, follow [power available to computing](https://github.com/modernecotech/EcoCollect/tree/main/national#how-shortages-affect-computing) into [subscriptions and equipment replacement](https://github.com/modernecotech/OpenSourceDataCentre/tree/main/data/ai-ready#what-happens-after-power-returns). To inspect the economics of public work, see [civic-work evidence](docs/national-civic-work-system.md) and [benefit auditing](docs/benefit-realization-and-claim-audit.md).

**Try a funding decision in the Baghdad digital twin.** Allocate the same simulated budget to existing service, workshop rehabilitation or additional fleet and receiving capacity. Cut funding by 20%, then inspect the commitments, held invoices, dispute decisions and simulated settlements. The model uses Cylinder Seal’s weekly hours limit and verification requirement. [Run the comparison and inspect an order](https://github.com/modernecotech/EcoCollect/tree/main/twin)

The local Baghdad public baseline now calls the civic-work intake reviewer to identify the records needed for that trace. [EcoCollect intake review](docs/ecocollect-intake-review.md)

![Cylinder Seal business value chain](docs/diagrams/business-value-chain-overview.svg)

## How to read the institutional proposals

The [reference economy](national/choices/) uses budgets, invoices and payments. Funded investment can expand production when customers, labour, electricity, water, equipment and finance are available. The study counts intermediate purchases, wages, taxes and loan flows separately from final output. Its results depend on the assumed response of firms and households.

The documents below describe proposals with different degrees of institutional change. The older combined design links a holding company, Digital IQD, oil receipts and citizen dividends. Each choice needs a separate case for its cost, authority, alternatives and effect on residents. Ordinary payments remain available in the reference. Any dividend requires settled surplus after obligations and can be zero.

## System Map

| Layer | Purpose | Main document |
| --- | --- | --- |
| Unified model | Explores the earlier combined institutional design. | [Unified economic model](docs/unified-economic-model.md) |
| Business value chains | Shows sector value chains, funding lanes, repayment paths, and society/economy feedback loops. | [Business value chain charts](docs/business-value-chain-charts.md) |
| Operating logic | Describes optional project screens and the records needed to check cash and claimed benefits. | [National economic operating logic](docs/national-economic-operating-logic.md) |
| Data and AI sovereignty | Plans domestic data centres, open-source cloud, public-interest social media, and AI infrastructure that can operate without proprietary foreign cloud or AI dependencies. | [National data centre, cloud, social media, and AI sovereignty system](docs/national-data-centre-cloud-ai-sovereignty.md) |
| Legal roadmap | Maps the authority path for the oil lockbox, INDHC, citizen entitlements, Digital IQD, project debt, securities, privacy, emergency powers, federalism, and appeals. | [National legal and institutional roadmap](docs/national-legal-institutional-roadmap.md) |
| Project pipeline | Converts sector ambition into project families with capex, revenue source, DSCR, FX exposure, facility reuse, environmental, legal, and evidence gates. | [Project pipeline and investment gates](docs/project-pipeline-and-investment-gates.md) |
| Political economy | Models resistance, capture risk, reform coalition strength, service continuity, staff transition, procurement transparency, and pause/rollback rules. | [Political-economy transition and anti-capture model](docs/political-economy-transition-and-anti-capture.md) |
| Citizen rights | Controls citizen-share legal authority, identity integrity, non-saleability, pledge/collateral protection, inheritance, minors, deceased records, diaspora/displaced claims, privacy separation, data minimization, payment exceptions, appeals, suspensions, accessibility, public dashboard, and independent audit. | [Citizen entitlement, privacy, and appeals](docs/citizen-entitlement-privacy-and-appeals.md) |
| Cash formalization | Compares continued cash access with voluntary conversion, deadlines and the risk of losing redemption. | [Cash formalization and demonetization window](docs/cash-formalization-and-demonetization-window.md) |
| Federalism equity | Controls governorate/regional authority, local compact readiness, needs-adjusted allocation fairness, local revenue/jobs/suppliers, grievance resolution, data publication, audit, appeals, and land/water/heritage disputes. | [Federalism, governorate equity, and local compacts](docs/federalism-governorate-equity-and-local-compacts.md) |
| Environmental and social safeguards | Blocks or redesigns projects when water, pollution, marshland, biodiversity, heritage, resettlement, safety, maintenance, remediation, monitoring, audit, or accessibility gates fail. | [Environmental, social, water, and cultural safeguards](docs/environmental-social-cultural-safeguards.md) |
| Macro stability | Compares advisory signals with the earlier stop rules. The national accounts run independently of this Rust screen. | [Macro, monetary, inflation, and FX stability](docs/macro-monetary-fx-stability.md) |
| Fiscal stress | Tests oil-equity caps, stressed DSCR, FX mismatch, maintenance gaps, guarantees, collection weakness, capex overruns, and dividend affordability under downside cases. | [Fiscal stress and contingent liability model](docs/fiscal-stress-and-contingent-liability-model.md) |
| Program sequencing | Proposes review and restart conditions for the combined institutional design. | [National program sequencing and dependency control](docs/national-program-sequencing-and-dependency-control.md) |
| Procurement integrity | Controls beneficial ownership, competition depth, price benchmarks, single-source justification, contract variations, milestone evidence, payment discipline, quality, and SME participation. | [Procurement integrity and market discipline](docs/procurement-integrity-and-market-discipline.md) |
| Benefit realization | Audits whether claimed cashflows, public benefits, avoided costs, service outcomes, and dividends are measured, attributable, audited, and correctly classified. | [Benefit realization and claim audit](docs/benefit-realization-and-claim-audit.md) |
| Public-finance architecture | Proposes an oil-income lockbox, citizen beneficial shares, ministry-funding feedback, cash formalization controls, and Digital IQD dividends. | [National dividend holding company](docs/national-dividend-holding-company.md) |
| Ten-year productive plan | Maps import substitution, profitable subsidiaries, strategic resilience, electronics, HVAC, water, irrigation, food, tourism, green capital, rail, raw-material processing, and Iraqi-only staffing. | [INDHC ten-year plan](docs/indhc-10-year-plan.md) |
| Affordability and cashflow | Explores assumed spending envelopes using fiscal reference figures. | [Iraq quantified affordability model](docs/iraq-quantified-affordability-model.md) |
| Growth and benefits | Quantifies scenario paths for non-oil growth, infrastructure, environmental, social, cultural, and dividend benefits. | [Growth model](docs/iraq-integrated-growth-impact-model.md), [benefits model](docs/iraq-comprehensive-benefits-model.md) |
| Facility recycling | Screens underutilized Iraqi assets before greenfield builds and maps international credit, PPP, domestic bond/sukuk/equity, local-bank, and diaspora finance lanes. | [Facility recycling and capital markets](docs/facility-recycling-and-capital-markets.md) |
| Import, services, diaspora | Adds missing import screens, attraction-based service production, and diaspora income, expertise, capital, marketing, and distribution channels. | [Import, services, and diaspora expansion](docs/import-services-diaspora-expansion.md) |
| Industrial champions | Reframes the industrial-group idea as sectoral Iraqi production champions with conditional demand, credit, export discipline, competition gates, and anti-capture controls. | [Digitally governed industrial champions](docs/digitally-governed-industrial-champions.md) |
| Civic work | Defines and screens verified public-value work, training, care, environmental restoration, sport, culture, municipal repair, disaster resilience, wage release, anti-ghost-worker controls, dignity safeguards, and bridge-to-work outcomes. | [National civic work system](docs/national-civic-work-system.md) |
| Ministry transition | Screens candidate functions for deprecation, merger, regulation, corporatization, or sunset after legal, service-continuity, staff, audit, anti-capture, and citizen-appeal gates pass. | [Ministry transition roadmap](docs/ministry-transition-roadmap.md) |

## Business Charts

These diagrams describe the wider institutional proposal.

| Chart | What it demonstrates |
| --- | --- |
| [Business value chain overview](docs/diagrams/business-value-chain-overview.svg) | How capital, Digital IQD evidence, facility reuse, sectors, markets, cash waterfalls, public benefits, and risk gates connect. |
| [Sector value chain matrix](docs/diagrams/sector-value-chain-matrix.svg) | Asset base, operations, customers, revenue, public benefit, and evidence controls for every current sector. |
| [Capital and repayment lanes](docs/diagrams/capital-and-repayment-lanes.svg) | Which sources of capital fit which sectors and how repayment or return works. |
| [Society and economy feedback loop](docs/diagrams/society-economy-feedback-loop.svg) | How citizens benefit through wages, local goods, civic work, public services, credit histories, and dividends from audited surplus. |
| [System and financial flow diagrams](docs/system-and-financial-flow-diagrams.md) | End-to-end financial-flow combinations, with software architecture treated as an implementation appendix. |

## Current Status

| Status | Scope |
| --- | --- |
| Economic-system front door | Unified economic architecture, business value-chain charts, source discipline, legal/institutional roadmap, political-economy controls, project pipeline, affordability framing, ministry transition, civic work, facility recycling, industrial champions, tourism, diaspora channels, domestic data/cloud/AI sovereignty, domestic capital markets, and long-horizon benefit scenarios. |
| Governance and cashflow model | Oil-income lockbox, capital allocation gates, treasury levy, debt-service waterfalls, retained earnings, audited dividend constraints, ministry feedback mechanisms, and citizen benefit channels. |
| Sector production model | Import substitution, profitable domestic subsidiaries, defence manufacturing, electronics, HVAC, water desalination, irrigation, food substitution, raw-material post-processing, Open Source Rail, green technology, tourism, services, domestic data-centre/cloud/AI platforms, and cultural production, reduced to project families before capital allocation. |
| Evidence software appendix | Rust analytics modules, SQL tables, payment-rail primitives, dashboard routes, and tests exist only to demonstrate how the economic model could be measured and audited. |
| Not production-ready | Real CBDC issuance, national identity/KYC integration, HSM or secure-element custody, audited offline double-spend prevention, live multi-peer deployment, CBI/core-banking integration, privacy review, disaster recovery, and independent economic validation. |

The repo is suitable first for policy review, economic-model critique, and
scenario debate. The software appendix can support demo workflows and technical
review, but it should not be represented as ready for national-scale deployment
or as a validated investment program.

## Source Discipline

The front README intentionally does not present national-scale deployment
timelines, sovereign-rating upgrade paths, diaspora capital figures, or Year 5
benefit ranges as project deliverables. Scenario figures belong only in the
source-disciplined documents with explicit caveats and independent-validation
requirements.

Current public facts that shape the framing:

- Iraq's final 2024 census count was reported at 46.1 million people, not the
  older approximately 43 million baseline used in earlier drafts. Source:
  [AP, Feb. 24, 2025](https://apnews.com/article/iraq-census-final-count-45b7753ddc82c188c79faea0d5a8c90d).
- Iraq's National Financial Inclusion Strategy 2025-2029 targets account
  ownership of 50% by 2030 and digital payment usage of 85%. Sources:
  [CBI NFIS PDF](https://cbi.iq/static/uploads/up/file-175032973296039.pdf),
  [Arab Monetary Fund](https://www.amf.org.ae/en/news/25-05-2025/iraq-launches-national-financial-inclusion-strategy-2025-2029).
- On June 12, 2026, S&P affirmed Iraq at `B-/B`, removed the long-term rating
  from CreditWatch negative, and kept a negative outlook. Source:
  [S&P Global Ratings](https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3580474).
- Public sources continue to describe Iraq as highly oil-revenue-dependent and
  fiscally exposed to rigid spending and weak non-oil revenues. Sources:
  [EIA Iraq analysis](https://www.eia.gov/international/analysis/country/irq),
  [EITI Iraq country page](https://eiti.org/countries/iraq),
  [IMF Iraq 2025 Article IV](https://www.imf.org/-/media/files/publications/cr/2025/english/1irqea2025001-source-pdf.pdf).

See [Economic assumptions](docs/economic-assumptions.md) for source discipline
and current public facts.

## Production Readiness Boundary

Before this could be evaluated as real payment or economic infrastructure, the
project would need at minimum:

- legal authority for Digital IQD, INDHC, citizen entitlements, oil-income
  allocation, borrowing, securities issuance, privacy, and dispute resolution;
- a formal threat model for wallets, POS devices, offline settlement,
  super-peers, operator access, and emergency controls;
- hardware-backed key custody and recovery design;
- offline double-spend limits backed by secure monotonic counters or equivalent
  attestation;
- privacy architecture separating payment data, identity data, regulatory
  access, and aggregate economic analytics;
- real multi-node consensus deployment with operational runbooks and failover
  tests;
- project-level feasibility studies, debt-capacity analysis, procurement
  sequencing, and independent macroeconomic review;
- legal and institutional validation for the lockbox, INDHC, citizen shares,
  federal/governorate compacts, project finance, domestic securities, privacy,
  appeals, and emergency powers;
- independent security audit, compliance review, and economic model validation.

## Software Appendix

The [national model](national/) uses Python and local data. The Rust workspace tests separate parts of a proposed payment and evidence system. The two can be reviewed independently.

| Area | Crates and files |
| --- | --- |
| Core ledger models | `crates/cs-core`, `crates/cs-storage` |
| Sync and consensus | `crates/cs-sync`, `crates/cs-consensus`, `proto/chain_sync.proto` |
| Policy, AML, credit | `crates/cs-policy`, `crates/cs-credit`, `crates/cs-exchange`, `crates/cs-feeds` |
| APIs and node runtime | `crates/cs-api`, `crates/cs-node` |
| POS and mobile surfaces | [Merchant POS](crates/cs-pos/), `crates/cs-mobile-core`, [Android bindings](android/core/core-ffi/), [iOS app](ios/) |
| CBI-style dashboard and analytics | [Dashboard prototype](crates/cbi-dashboard/), `crates/cs-analytics` |
| Civic-work evidence models | `crates/cs-civic-work` |
| Specification tests | `crates/cs-tests` |

Technical review entry points:

- [Technical primitives](docs/technical-primitives.md) maps offline payments,
  double-spend checks, wire-format primitives, Raft, key handling, privacy, AML,
  and disaster recovery to code and remaining gaps.
- [Implementation status](IMPLEMENTATION_STATUS.md) summarizes current prototype
  scope and important gaps.
- [Specification and fixture results](SPECIFICATION_AND_FIXTURE_RESULTS.md) and
  [cs-tests README](crates/cs-tests/README.md) describe test evidence and the
  remaining live integration coverage.
- [API reference](API_REFERENCE.md) documents dashboard endpoints.
- [Security model](SECURITY.md) lists threat areas and production requirements.

## Software Appendix: Scenario Analytics

The `cs-analytics` crate carries executable planning primitives for parts of
the economic model. These are scenario engines, not calibrated national
forecasts.

| Model | Code | Migration |
| --- | --- | --- |
| Economic operating kernel | `crates/cs-analytics/src/economic_operating.rs` | `migrations/20260702000001_economic_operating_kernel.sql` |
| Sovereign holding capital plan | `crates/cs-analytics/src/sovereign_holding.rs` | `migrations/20260703000001_sovereign_holding_capital_plan.sql` |
| Economic cycle and citizen income | `crates/cs-analytics/src/economic_cycle.rs` | `migrations/20260704000001_economic_cycle_projection.sql` |
| Integrated growth impact | `crates/cs-analytics/src/growth_impact.rs` | `migrations/20260705000001_growth_impact_projection.sql` |
| Comprehensive benefits | `crates/cs-analytics/src/comprehensive_benefits.rs` | `migrations/20260706000001_comprehensive_benefits_projection.sql` |
| Production capacity and import substitution | `crates/cs-analytics/src/production_capacity.rs` | `migrations/20260707000001_production_capacity_projection.sql` |
| Strategic resilience | `crates/cs-analytics/src/strategic_resilience.rs` | `migrations/20260708000001_strategic_resilience_projection.sql` |
| Tourism and tradable services | `crates/cs-analytics/src/tourism_services.rs` | `migrations/20260709000001_tourism_services_projection.sql` |
| Diaspora channels | `crates/cs-analytics/src/diaspora_channels.rs` | `migrations/20260710000001_diaspora_channels_projection.sql` |
| Facility recycling and capital markets | `crates/cs-analytics/src/facility_recycling.rs` | `migrations/20260711000001_facility_recycling_projection.sql` |
| Political-economy transition and anti-capture | `crates/cs-analytics/src/political_economy.rs` | `migrations/20260712000001_political_economy_transition.sql` |
| Fiscal stress and contingent liabilities | `crates/cs-analytics/src/fiscal_stress.rs` | `migrations/20260713000001_fiscal_stress_projection.sql` |
| Program sequencing and dependencies | `crates/cs-analytics/src/program_sequencing.rs` | `migrations/20260714000001_program_sequencing.sql` |
| Minimum viable pilot readiness | `crates/cs-analytics/src/minimum_viable_pilot.rs` | `migrations/20260724000001_minimum_viable_pilot.sql` |
| Benefit realization and claim audit | `crates/cs-analytics/src/benefit_realization.rs` | `migrations/20260715000001_benefit_realization_claim_audit.sql` |
| Procurement integrity and market discipline | `crates/cs-analytics/src/procurement_integrity.rs` | `migrations/20260716000001_procurement_integrity.sql` |
| Federalism, governorate equity, and local compacts | `crates/cs-analytics/src/federalism_equity.rs` | `migrations/20260717000001_federalism_equity_compact.sql` |
| Environmental, social, water, and cultural safeguards | `crates/cs-analytics/src/environmental_social_safeguards.rs` | `migrations/20260718000001_environmental_social_safeguards.sql` |
| Macro, monetary, inflation, and FX stability | `crates/cs-analytics/src/macro_stability.rs` | `migrations/20260719000001_macro_stability.sql` |
| Citizen entitlement, privacy, and appeals | `crates/cs-analytics/src/citizen_rights.rs` | `migrations/20260720000001_citizen_rights.sql` |
| Cash formalization and demonetization window | `crates/cs-analytics/src/cash_formalization.rs` | `migrations/20260721000001_cash_formalization.sql` |
| Civic work verification and public value | `crates/cs-analytics/src/civic_work.rs` | `migrations/20260722000001_civic_work.sql` |
| Ministry transition and deprecation controls | `crates/cs-analytics/src/ministry_transition.rs` | `migrations/20260723000001_ministry_transition.sql` |

## Developer Appendix: Local Software Demo

Install Rust and Docker if you want to run the dashboard stack locally. The
dashboard currently uses PostgreSQL and Redis. POS-local SQLite remains only for
the device-side terminal store, not for the dashboard runtime.

```bash
# Start PostgreSQL and Redis.
cp .env.example .env
docker compose up -d

# Build the main dashboard package.
cargo build --package cbi-dashboard

# Run the dashboard.
export DATABASE_URL="postgresql://postgres:${DB_PASSWORD:-change-me-dev-only}@localhost:5432/cylinder_seal"
cargo run --package cbi-dashboard
```

The dashboard defaults to `http://127.0.0.1:8081` when run locally. Demo
operators are seeded only for local development; see `.env.example` and
[API_REFERENCE.md](API_REFERENCE.md) before using them.

`docker-compose.yml` reads `DB_PASSWORD` from `.env` and falls back to
`change-me-dev-only` for local demos. Change all demo secrets before sharing,
deploying, or connecting real systems.

## Repository Hygiene

Local artifacts such as generated databases, Redis dumps, virtualenvs, local
env files, ad hoc logs, and build outputs are ignored. Do not commit generated
database state.
