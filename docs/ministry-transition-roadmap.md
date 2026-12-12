# Ministry Transition And Deprecation Roadmap

**Optional restructuring scenario.** The comparison starts with the existing ministry responsible for its service. Test better maintenance, purchasing and reporting under the same mandate. Compare a transfer, merger or closure only if it would solve a documented problem that remains.

The historical roadmap below assumes a wider package of [institutional changes](institutional-choices.md). Its analytics can flag missing conditions. They cannot authorise any transfer of powers. Budget the overlap, payroll, training and the cost of keeping the current provider available. A missed service or income floor should halt the change. Record any harm that reversing it could not repair.

## Source Discipline

| Public fact | Use in this roadmap | Source |
| --- | --- | --- |
| Iraq's cabinet structure is politically fluid. AP reported on May 14, 2026 that parliament approved 14 ministers in a 23-member cabinet while several posts were delayed or rejected. | Any ministry list must be verified at transition launch; this roadmap uses ministry functions, not named officeholders. | [AP News, May 14, 2026](https://apnews.com/article/iraq-cabinet-parliament-government-10d14e41dd8a5c54d982874aeece4005) |
| The Embassy of Iraq's government links list federal ministry websites, including Oil, Finance, Trade, Planning, Electricity, Agriculture, Communications, Construction and Housing, Health, Education, Higher Education, Transportation, Industry and Minerals, Water Resources, Culture, Labor and Social Affairs, Migration and Displacement, and Youth and Sports. | Provides a practical baseline list of current/recent federal ministry functions. | [Embassy of Iraq government links](https://iraqiembassy.us/government-links/) |
| Iraq's government formation has historically treated some ministries as "sovereign" and ministry allocation can follow political power-sharing logic. | The roadmap preserves sovereign functions and tries to reduce ministry-as-patronage incentives. | [Washington Institute, Minister Allocation in Iraq's New Government](https://www.washingtoninstitute.org/policy-analysis/minister-allocation-iraqs-new-government) |

These sources support the institutional baseline. They do not validate the legal
feasibility of any transition.

Use this roadmap with the
[Political-Economy Transition And Anti-Capture Model](political-economy-transition-and-anti-capture.md).
The first per-function control primitive now lives in
`crates/cs-analytics/src/ministry_transition.rs`, with persistence in
`migrations/20260723000001_ministry_transition.sql`. It screens the roadmap; it
does not execute a legal transition.
No ministry function should move beyond visibility or pilot mode when legal
authority, service continuity, staff transition, procurement transparency,
federal/governorate authority, citizen appeals, or anti-capture controls are not
ready.

## Principle

Deprecating a ministry does not mean deleting the public service.

It means moving from:

```text
ministry as budget claimant
```

to:

```text
regulator + digital payments + service contracts + public dashboard + audited
operator
```

The state keeps sovereign authority. It removes automatic budget entitlement,
opaque procurement, duplicated administration, and weak feedback.

## No-Abolition Gate

No ministry can be deprecated until all gates pass:

1. Parliament or competent legal authority approves the transfer.
2. Essential service continuity is proven for at least 12 months.
3. Replacement entity has a published mandate, budget, audit process, and appeal
   path.
4. Staff are mapped into regulator, municipality, INDHC, private operator,
   school, hospital, or retraining pathways.
5. Procurement, payroll, and service payments are visible in Cylinder Seal.
6. Citizen complaint and appeal channels are live.
7. Anti-corruption, conflict-of-interest, and beneficial-ownership controls are
   in force.
8. Independent audit confirms the transition does not hide debt, service cuts, or
   politically directed layoffs.
9. The political-economy readiness engine permits pilot, controlled transition,
   or scale mode for the specific function and governorates affected.
10. `MinistryTransitionAssessment` does not return blocked, visibility-only, or
    retained-sovereign status for the proposed transfer.

## Permanent Sovereign Core

These functions should not be deprecated. They may be modernized, audited, and
digitized, but they remain core state functions.

| Function | Future form |
| --- | --- |
| Foreign affairs | Ministry or sovereign diplomatic service. |
| Defense | Ministry of Defense plus lawful defense procurement and oversight. INDHC may support regulated sustainment and industrial supply, not command authority. |
| Interior / policing | Ministry of Interior or equivalent public-security authority with civil-rights safeguards and audit. |
| Finance / Treasury | Treasury, debt office, tax authority, budget office, and fiscal-risk monitor. |
| Justice | Courts, corrections, legal registry, administrative justice, and appeal mechanisms. |
| Public health authority | Health ministry may shrink as provider operations become autonomous, but epidemic control, standards, licensing, and health equity remain sovereign. |
| Education standards | School operations can decentralize, but curriculum standards, child protection, teacher accreditation, and equal access remain public duties. |
| Environmental and water sovereignty | Environment, water rights, basin negotiations, pollution control, and climate adaptation require a strong regulator even if service delivery is corporatized. |

## Candidate Ministry Deprecation Register

Timelines are counted from legal launch of the unified model, not from the date
of this document.

| Current / recent ministry function | Why ministry form becomes redundant | Replacement home | Transition timeline | Formal deprecation target | Hard gate |
| --- | --- | --- | --- | --- | --- |
| Planning | Real-time project dashboards, investment ledgers, and performance budgets replace static central planning. | National Performance and Investment Office under Treasury/PMO; Cylinder Seal economic projections. | Years 1-2: publish project registry. Years 3-4: move capital-budget scoring to performance office. | Year 5 | All public investment projects have digital milestones and audit trails. |
| Industry and Minerals | Commercial industrial policy moves to INDHC subsidiaries, SME finance, standards, and competition rules. | INDHC Materials/Chemicals/Strategic Manufacturing; Industrial Standards and Competition Authority. | Years 1-2: SOE inventory. Years 3-5: transfer viable assets to subsidiaries; close or restructure loss-makers. | Year 6 | Every transferred asset has audited accounts and no hidden payroll liability. |
| Trade | Digital procurement, strategic reserves, customs data, Digital IQD merchant rails, and targeted vouchers replace broad trade-ministry administration. | Trade Facilitation and Strategic Reserves Agency; Treasury; digital PDS/voucher platform. | Years 1-3: digitize PDS and import licenses. Years 4-6: move procurement to transparent platforms. | Year 7 | Strategic food reserves and voucher payments operate for 12 months without service failure. |
| Electricity | Generation, distribution, renewable PPAs, metering, and grid services become regulated operating companies, not a classic ministry. | Energy regulator; grid operator; GENCO/DISCO companies; INDHC Green Power. | Years 2-4: regulator and metering baseline. Years 5-7: corporatize assets. | Year 8 | Grid reliability, tariff protection, and PPA obligations are independently audited. |
| Communications | Telecom and digital infrastructure should be regulated, not ministry-operated. | Digital Communications Regulator; corporatized/public-private operators; Digital IQD infrastructure office. | Years 1-2: license audit. Years 3-5: operator separation. | Year 6 | Universal-service obligations and cybersecurity regulator are live. |
| Transport | Rail, ports, airports, and logistics can operate as regulated companies and authorities. | Transport Safety and Network Regulator; INDHC Rail and Urban Mobility; port/airport/rail companies. | Years 2-4: asset registry. Years 5-8: operational transfer and performance contracts. | Year 9 | Safety regulator is independent and service contracts meet uptime/ridership targets. |
| Construction, Housing, Municipalities, and Public Works | Delivery belongs to municipalities, utilities, housing finance, contractors, and INDHC urban services. | Municipal Finance and Urban Standards Authority; local governments; INDHC Materials/Urban Services. | Years 2-5: municipal service contracts. Years 6-9: move works delivery to operators. | Year 10 | Municipal finance, maintenance, and complaint systems operate in all participating governorates. |
| Agriculture | Input subsidies, irrigation equipment, cold chain, food processing, and farmer credit can be delivered through INDHC, banks, and extension platforms. | Food and Water Productivity Agency; INDHC Food/Cold Chain; INDHC Water/Irrigation; bank credit. | Years 2-4: farmer registry and water-efficient equipment finance. Years 5-8: move input programs to voucher/service contracts. | Year 9 | Food security reserves and farmer payments are stable across two crop cycles. |
| Water Resources | Water is too critical to abolish as a sovereign function, but construction/service delivery should move to operators and water-efficiency contracts. | Water Security and Basin Authority; INDHC Water/Irrigation; municipal utilities. | Years 2-5: water accounting and basin data. Years 6-9: transfer works and equipment programs to operators. | Year 10 as service ministry; regulator remains | Basin, desalination, irrigation, and water-rights functions are legally protected. |
| Oil | Oil should stop funding ministries directly. The ministry form shrinks as lockbox, regulator, national oil companies, and INDHC handle receipts and investment. | Petroleum Resource Regulator; Oil Income Lockbox; national oil companies; Treasury. | Years 1-3: lockbox and revenue rules. Years 4-7: separate regulator from operators. | Year 8 as revenue allocator; regulator remains | Oil receipts flow through lockbox for 24 months with audited reconciliation. |
| Culture / tourism-adjacent functions | Commercial tourism and cultural services can be managed by heritage authorities, municipalities, and INDHC tourism platforms. | Heritage and Creative Economy Authority; INDHC Tourism and Services; local governments. | Years 2-4: heritage registry and tourism platform. Years 5-6: transfer commercial tourism programs. | Year 7 | Heritage protection remains independent from commercial tourism revenue. |
| Youth and Sports | Sports facilities, youth grants, and community programs can be municipal/service-contract functions. | Community Sport and Youth Grants Agency; municipalities; schools; civil society contracts. | Year 1: grant registry. Years 2-3: municipal transfer. | Year 4 | Youth access targets and anti-patronage grant controls are live. |
| Migration and Displacement | If displacement caseloads decline, a full ministry should sunset into a disaster/displacement agency. | Disaster, Return, and Social Reintegration Agency under Interior/Labor/Treasury coordination. | Years 2-5: case closure and benefit digitization. Years 6-9: transfer residual cases. | Year 10 | No unresolved protected caseload is abandoned. |
| Labor and Social Affairs | Routine cash transfers and benefits move to Digital IQD; labor standards and social insurance remain. | Labor Standards Authority; Social Insurance and Dividend Interface; Treasury transfer platform. | Years 3-5: digitize benefits. Years 6-9: integrate with dividends, pensions, and labor inspection. | Year 10 as broad welfare ministry; standards/insurance remain | Vulnerable households are protected and appeals are live. |
| Higher Education and Scientific Research | Universities and research institutes should become autonomous institutions funded by transparent formulas and competitive grants. | Higher Education Accreditation and Research Funding Council; autonomous universities; INDHC Academy/R&D. | Years 4-6: autonomy framework. Years 7-9: funding formula and grants. | Year 10 as operating ministry; accreditation remains | Equal access, accreditation, and research integrity are protected. |
| Science and Technology, where still separate | R&D should be integrated into universities, standards labs, INDHC applied research, and grant councils. | Research Funding Council; standards labs; INDHC R&D; universities. | Years 1-2: portfolio audit. Years 3-4: merge grants/labs. | Year 5 | Research assets and staff have receiving institutions. |

## Ministries To Transform, Not Deprecate In Ten Years

Some ministries should become smaller and more measurable, but not be deprecated
within the ten-year plan.

| Ministry function | Ten-year direction |
| --- | --- |
| Health | Convert hospitals and procurement into autonomous trusts/service contracts where feasible, but keep public health, licensing, emergency preparedness, epidemic response, and health-equity authority. |
| Education | Decentralize school operations to local boards and digital funding formulas, but keep standards, curriculum, child protection, teacher accreditation, and national equity funding. |
| Environment | Strengthen into a climate/environment regulator, potentially merged with water-risk oversight, but do not bury it inside INDHC or industry ministries. |
| Defense, Interior, Justice, Foreign Affairs, Finance | Modernize and audit; do not deprecate. |

## Ten-Year Transition Timeline

| Phase | Years | Main action | Ministries/functions affected |
| --- | --- | --- | --- |
| Phase 0: legal baseline | 0-1 | Verify cabinet structure, pass transition law, create service-continuity and staff-protection rules. | All ministries. |
| Phase 1: visibility | 1-2 | Publish budgets, payroll, procurement, project milestones, service metrics, and staff maps in Cylinder Seal. | Planning, Trade, Industry, Electricity, Communications, Youth/Sports, Oil. |
| Phase 2: quick deprecation | 2-4 | Deprecate ministries with mostly grant, coordination, or duplicated planning functions. | Youth/Sports by Year 4; Science/Technology by Year 5 if still separate; Planning prepared for Year 5. |
| Phase 3: commercial transfer | 3-6 | Move commercial/industrial/service delivery into INDHC subsidiaries, municipalities, operators, and regulators. | Industry and Minerals, Communications, Trade, Culture/Tourism functions. |
| Phase 4: infrastructure corporatization | 5-8 | Corporatize generation, distribution, transport, water works, housing works, and project delivery. | Electricity, Transport, Construction/Housing/Municipalities, Water Resources service functions. |
| Phase 5: fiscal conversion | 7-10 | Ministries become regulators, standard-setters, purchasers, or sunset agencies; direct oil-funded bureaucracy is mostly gone. | Oil as revenue allocator, Agriculture service programs, Labor/Social Affairs broad welfare ministry, Migration/Displacement, Higher Education operations. |

## Budget And Cashflow Transition

Illustrative share of affected ministry operating/program budgets moved from
direct ministry administration into service contracts, regulators, municipalities,
INDHC operating companies, digital transfers, or sunset funds.

| Year | Direct ministry administration | Contracted / regulated service delivery | Regulator and standards budget | Staff transition / retraining | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 | 95% | 2% | 2% | 1% | Visibility first; no abrupt cuts. |
| 2 | 88% | 6% | 3% | 3% | Youth/Sports, Science/Technology, and Planning pilots. |
| 3 | 78% | 13% | 4% | 5% | Trade/PDS, Industry asset transfer, Communications operator separation. |
| 4 | 68% | 22% | 5% | 5% | First formal deprecations possible after audit gates. |
| 5 | 57% | 33% | 5% | 5% | Planning and Science/Technology functions merged or sunset. |
| 6 | 47% | 42% | 6% | 5% | Industry and Communications ministry form can end if gates pass. |
| 7 | 38% | 50% | 7% | 5% | Trade and Culture/Tourism commercial functions transfer. |
| 8 | 30% | 58% | 7% | 5% | Electricity and Oil revenue-allocation ministry forms shrink sharply. |
| 9 | 24% | 64% | 7% | 5% | Agriculture/Transport/Water service transfers mature. |
| 10 | 20% | 68% | 7% | 5% | Residual state functions are regulators, purchasers, courts, security, diplomacy, treasury, health/education standards. |

Rules:

- Budget movement is not a spending cut unless Parliament makes it one.
- Savings from administrative duplication first fund maintenance, staff
  transition, service continuity, debt reduction, and audit capacity.
- Staff are transitioned before ministry form is deprecated.
- No ministry budget is moved to dividends. Dividends come from audited INDHC
  distributable surplus.

## Staff Transition

Deprecation must not become arbitrary mass dismissal. It should create a path
from low-feedback bureaucracy into productive, regulated, or local service work.

| Staff group | Preferred destination |
| --- | --- |
| Engineers, technicians, project managers | INDHC subsidiaries, regulators, municipal utilities, rail/power/water operators. |
| Procurement staff | Public procurement authority, audit office, project-contract management teams. |
| Social-service case workers | Digital benefits offices, municipal service centers, disaster/return agency. |
| Teachers, lecturers, researchers | Schools, autonomous universities, accreditation bodies, grant councils, INDHC Academy. |
| Inspectors | Independent regulators, standards labs, environmental/water/food safety authorities. |
| Administrative staff | Retraining into digital service centers, audit support, records management, citizen appeal desks. |

## Current Analytics Primitive

The roadmap is now represented by a scenario-control primitive:

| Object | Purpose |
| --- | --- |
| `MinistryTransitionInput` | Records function type, replacement home, target year, budget, staff count, essential-service status, oil-funding dependency, duplicate administration, commercial potential, legal approval, service continuity, replacement mandate, staff map, payroll reconciliation, procurement transparency, beneficial ownership, audit, appeals, local compact, service metrics, asset registry, operator readiness, digital-payment coverage, service milestones, capture risk, layoff risk, and citizen-service risk. |
| `MinistryTransitionAssessment` | Scores governance, continuity, staff protection, financial control, anti-capture, deprecation readiness, transferable budget, staff ready for transition, decision, and required actions. |
| `MinistryTransitionGateResult` | Stores pass/warn/fail gates for legal authority, sovereign-core retention, service continuity, replacement mandate, regulator/operator separation, staff transition, payroll, financial disclosure, procurement transparency, beneficial ownership, independent audit, citizen appeals, local compact, operator readiness, service metrics, and capture risk. |

Decision states:

| Decision | Meaning |
| --- | --- |
| Retain sovereign | The function is a sovereign core and should be modernized, not deprecated. |
| Blocked | Legal authority, approval, capture risk, or citizen-service risk blocks transition. |
| Visibility only | Publish data and prepare gates, but move no budget or staff. |
| Pilot only | Limited pilots may proceed under tight gate review. |
| Controlled transfer | Budget and staff can move gradually under quarterly review. |
| Sunset eligible | A final sunset audit can be prepared before formal deprecation. |

## Cylinder Seal Implementation Surface

| Model | Purpose |
| --- | --- |
| `MinistryTransitionAssessment` | Current analytics primitive for transition readiness, budget movement, staff protection, anti-capture, and required actions. |
| `MinistryTransitionGateResult` | Current gate result for legal, continuity, staff, payroll, audit, appeal, local compact, and capture controls. |
| `MinistryFunctionRegistry` | Future registry listing each ministry function, legal basis, budget, staff, service metrics, and replacement home. |
| `DeprecationGate` | Future operational workflow for legal approval, service continuity, audit, staff transition, and citizen appeal readiness. |
| `ServiceContractBudget` | Moves budget from ministry payroll/procurement into priced outputs and milestones. |
| `RegulatorMandate` | Defines what remains as sovereign regulation or standards authority. |
| `StaffTransitionLedger` | Tracks staff transfer, retraining, compensation, and receiving institution. |
| `CitizenServiceContinuityMetric` | Measures whether citizens still receive the service after transition. |
| `MinistrySunsetAudit` | Final audit before formal deprecation or merger. |

## Bottom Line

The unified model should make many ministry forms unnecessary over time, but not
because public services disappear. They become unnecessary because services are
delivered through audited operators, regulators, digital transfers, municipal
contracts, INDHC subsidiaries, and public dashboards.

The end-state is a smaller cabinet with stronger sovereign functions:

- Treasury and tax;
- justice and courts;
- defense, interior, and foreign affairs;
- public health and education standards;
- environmental/water sovereignty;
- independent regulators;
- audited service contracts;
- productive national capital through INDHC.
