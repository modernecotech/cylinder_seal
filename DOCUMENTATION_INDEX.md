# Documentation index

**[Current public guide](GUIDE.md)** · [Run the planner](https://modernecotech.github.io/cylinder_seal/) · [Project overview](README.md)

The [public guide](GUIDE.md) explains the proposal. The [Rust planner](planner/README.md) calculates the current scenarios on desktop and in the browser. The [national research guide](national/README.md) documents separate studies. Their tables retain each study’s original assumptions.

| I want to understand | Start here |
| --- | --- |
| A family’s order and how much was supplied | [Read a worked example](GUIDE.md#read-the-money-correctly) |
| The choices facing a worker | [Explore the employment transition](https://modernecotech.github.io/cylinder_seal/#guide-work-1) |
| Government delivery from the first 100 days through 2050 | [First five years](https://modernecotech.github.io/cylinder_seal/opening/) · [Project register and ten financing cases](planner/opening/README.md) · [Roadmap and source checks](planner/GOVERNMENT.md) · [All 75 ledgers in both plans](planner/coverage.csv) |
| How household needs, work, construction and import finance interact | [Compare immediate responses](planner/DECISIONS.md) · [Test basic orders during disruption](planner/DECISIONS.md#protect-basic-orders) · [Check area records](planner/GOVERNMENT.md#check-local-service-and-funding-records) |
| A decision about investment or public finance | [Executive summary](EXECUTIVE_SUMMARY.md) |
| A payment interface or test | [Dashboard prototype](crates/cbi-dashboard/) · [Merchant terminal](crates/cs-pos/) · [Android](android/core/core-ffi/) · [iOS](ios/) · [Payment tests](crates/cs-tests/) |
| How to keep explanations consistent | [Editorial guide](EDITORIAL.md) · [Visitor checks](planner/VISITOR_TEST.md) |

## Understand the proposal

[Follow a delivery](GUIDE.md#follow-one-order) · [Income and employment](https://modernecotech.github.io/cylinder_seal/#guide-work-1) · [How money moves](GUIDE.md#read-the-money-correctly)

## Explore the national model

[Change one assumption](GUIDE.md#compare-a-change) · [Whole-country experiments](planner/EXPERIMENTS.md) · [Infrastructure](planner/INFRASTRUCTURE.md) · [Visitors and new industries](planner/TOURISM.md) · [Fashion and beauty](planner/WORLD_STANDARDS.md)

## Evidence and assumptions

[Read the evidence labels](https://modernecotech.github.io/cylinder_seal/#basis-check) · [Supplier and buyer evidence](planner/EVIDENCE.md) · [Calibration](docs/iraq-calibration.md) · [Study limits](STATUS.md) · [First-time visitor checks](planner/VISITOR_TEST.md)

## Technical reference

[Build, validate and run](planner/README.md) · [Recorded differences](planner/record-differences.csv) · [Detailed national study record](NATIONAL_RECORD.md) · [Data and generators](docs/data/README.md)

## Earlier studies and archive

[Original ten-package comparison, 2027–2051](national/published/) · [Earlier editions](EARLIER_STUDIES.md) · [Archived files](archive/) · [Study catalogue](national/STUDIES.md)

### Research questions and supporting comparisons

| What would you like to know? | Where to look |
| --- | --- |
| Which research cases supplied the comparisons? | [National study guide](national/README.md) explains Basket first, the managed handover and the earlier Shared prosperity tables. The [executive summary](EXECUTIVE_SUMMARY.md) gives the main findings. |
| What reaches people without wages, and who pays when work changes? | [National handover](national/HANDOVER.md) · [Monthly timeline](docs/iraq-worker-transition.html) · [Scenario comparison](docs/data/iraq-worker-cases.csv) |
| Which results are supported by evidence? | [Opening and scale audit](docs/iraq-calibration.md) · [Field evidence and appeal rights](national/FIELDWORK.md) · [How to reproduce each dataset](docs/data/README.md) |
| Do households receive the goods and services they need? | [Basket first](docs/transition-income.md) · [Physical provision](docs/iraq-provision.md) · [Iraqi service equipment](docs/iraq-service-equipment.md) · [Financing stresses](docs/iraq-sustainability.md) |
| How do international relationships generate paid orders? | [Export markets](docs/iraq-international.md) · [Commercial outreach](docs/iraq-outreach.md) · [Export reader](docs/iraq-export-markets.html) |
| Which budgets improve purchasing power, learning, care and time? | [Compare 168 budget choices](docs/iraq-wellbeing.html) and [read the analysis](docs/iraq-wellbeing.md). |
| Who builds the machines and what do people gain? | [Iraqi AI, robotics and human development](docs/iraq-human-development.md) compares local control, paid time, care, schooling and HDI under 36 sets of assumptions. |
| Can new digital dinars improve family life without a paid job? | [Family income, settlement and the repository review](docs/iraq-family-income.md) traces delivery, arrears, circulation and risks. |
| What could life in Iraq look like in 2050? | [Life & production](national/ECONOMY.md) covers households, prices, building, industry and trade. |
| Could people have a secure living with less paid work? | [Test the 20% premise](national/PURPOSE.md) explains the community experiment and the assumptions that could change its results. |
| How much could households spend and when could Iraqi firms invest abroad? | [Earlier resident payment comparison](NATIONAL_RECORD.md#how-higher-payments-reach-iraqi-businesses) and [funding checks](national/PROSPERITY.md#how-the-staged-case-works) |
| Who gains from a particular investment? | [Iraq programmes](national/ENGINE.md) traces monthly payments, services, ownership and household purchasing power. |
| Why compare these choices? | [Economic principles and alternatives](docs/economic-principles-and-development-plan.md) sets out the ideas being tested. |
| What did the neighbourhood study propose? | [What would change life in Iraq?](docs/next-national-study.md) reviews the calculations and proposes a neighbourhood study in Samawah. |

For a short introduction to the institutional proposals, read the [English brief](INSTITUTIONAL_BRIEF.md) or [الموجز المؤسسي](INSTITUTIONAL_BRIEF_AR.md).

### Earlier studies and related projects

The [earlier results and books](EARLIER_STUDIES.md#exploring-the-results) use different assumptions and definitions. Use the [study catalogue](national/STUDIES.md) and [archive](archive/) to find the inputs behind an older result.

- [Provision without wages](national/provision/) explores who pays for essential services and replacement equipment.
- [Seven businesses](national/development/) follows firms, ownership, taxes and living standards through 2051.
- [The economic model](docs/unified-economic-model.md) describes the six components of the earlier design.
- [Project and software reference](REFERENCE.md) explains how companion projects and prototypes fit together.
- [Economic assumptions](docs/economic-assumptions.md) records the sources behind Iraq-specific figures.
- [Archived institutional summary](FINAL_SUMMARY.md) and [retired policy paper](docs/policy-paper.md).

### Investment, production and trade

- [Current investment and production guide](SECTOR_GUIDE.md#iraqs-economy-on-one-page) · [Annual invoices](docs/data/iraq-sector-invoices.csv) · [Proposed sites](docs/data/iraq-sector-sites.csv)
- The earlier Shared prosperity comparison, [Industrialisation and tertiary industry](INVESTMENT_PLAN.md#industrialisation-and-tertiary-industry) sets out annual Iraqi investments, locations, buyers and tests through 2050. The [procurement guide](docs/iraq-industrial-plan.md) and [regional project register](docs/data/iraq-projects.csv) show the corresponding domestic and foreign costs.
- [How money moves through a business](docs/business-value-chain-charts.md) and [how payments move through the system](docs/system-and-financial-flow-diagrams.md) illustrate the proposed arrangements.
- [Choosing projects](docs/project-pipeline-and-investment-gates.md), [deciding when to start](docs/national-program-sequencing-and-dependency-control.md) and [tracking costs and benefits](docs/national-economic-operating-logic.md) explain the investment process.
- [How much Iraq could afford](docs/iraq-quantified-affordability-model.md), [risks to public finances](docs/fiscal-stress-and-contingent-liability-model.md) and [inflation, trade and foreign currency](docs/macro-monetary-fx-stability.md) examine funding constraints.
- [Reusing existing factories](docs/facility-recycling-and-capital-markets.md), [developing Iraqi industrial groups](docs/digitally-governed-industrial-champions.md) and [working with the diaspora](docs/import-services-diaspora-expansion.md) explore ways to expand production.
- [Data centres, cloud services and AI](docs/national-data-centre-cloud-ai-sovereignty.md) covers domestic computing infrastructure.
- [Earlier growth estimates](docs/iraq-integrated-growth-impact-model.md), [long-term benefits](docs/iraq-comprehensive-benefits-model.md) and [checking the evidence for a claimed benefit](docs/benefit-realization-and-claim-audit.md) explain how to interpret past projections.

### Ownership, public institutions and local decisions

These documents describe options for debate. The simulator can run without adopting any of them.

- [Combined institutional proposal](docs/combined-institutional-proposal.md), [national dividend holding company](docs/national-dividend-holding-company.md) and [ten-year investment plan](docs/indhc-10-year-plan.md)
- [Legal powers and responsibilities](docs/national-legal-institutional-roadmap.md), [changes to ministries](docs/ministry-transition-roadmap.md) and [decisions across regions and governorates](docs/federalism-governorate-equity-and-local-compacts.md)
- [Citizen rights, privacy and appeals](docs/citizen-entitlement-privacy-and-appeals.md) and [proposed rules for exchanging cash](docs/cash-formalization-and-demonetization-window.md)
- [Preventing abuse of power](docs/political-economy-transition-and-anti-capture.md), [public purchasing and competition](docs/procurement-integrity-and-market-discipline.md) and [protecting communities, heritage and the environment](docs/environmental-social-cultural-safeguards.md)
- [Paid civic work](docs/national-civic-work-system.md), [the proposed Samawah pilot](PILOT_DESIGN.md) and its [OpenSourceRail companion project](https://github.com/modernecotech/OpenSourceRail)

## Other software and prototype testing

- [Development guide](DEVELOPMENT_GUIDE.md) and [dashboard API](API_REFERENCE.md) explain how to run the prototypes and inspect a request.
- [Implementation status](IMPLEMENTATION_STATUS.md), [technical design](docs/technical-primitives.md), [test results](SPECIFICATION_AND_FIXTURE_RESULTS.md) and [readiness checklist](COMPLETION_CHECKLIST.md) distinguish working features from proposals.
- [Security and disclosure](SECURITY.md) explains how to report a vulnerability.

The dashboard uses PostgreSQL. [Docker Compose](docker-compose.yml) reads `DB_PASSWORD` from `.env` and falls back to `change-me-dev-only` for local demonstrations. SQLite is used on the payment terminal. The national simulation needs neither database.

Keep private settings, databases, local builds and personal records out of commits. Regenerate the [published tables and readers](docs/data/README.md) with their listed scripts.
