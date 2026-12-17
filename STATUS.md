# Evidence and limits

Use the [national comparison](national/) for the current economic experiment. These commands exercise different products.

| Scope | Evidence to reproduce | Limit |
| --- | --- | --- |
| [Managed handover](national/HANDOVER.md) | Run `python3 -B scripts/worker_transition.py --check` and in `national/` run `python3 -B -m unittest test_handover`. | National payroll, care shifts, matched transfers and FX are modelled. The [empty-register tests](national/HANDOVER.md#what-the-evidence-can-support) expose reliance on assumed contributions and staffing. No personal payroll, provider rosters or employer receipts are verified. |
| [Calibration and market evidence](docs/iraq-calibration.md) | Run `python3 -B scripts/calibration.py --check`, `python3 -B scripts/outreach.py --check` and `python3 -B scripts/international_markets.py --check`. | Buyer pools are assumptions. [Field checks](national/FIELDWORK.md) can restrict sales to supported orders. |
| Population, domestic use and production | In `national/` run `python3 -B -m unittest test_life`. Compare 250 supplied rows and check the annual accounts for 910 combinations of population and condition. | [Planning assumptions](national/ECONOMY.md) include age proxies, customer demand, return on capital and operating rates. The 75 material routes have no verified supply credited. |
| [Investment feedback](docs/data/iraq-feedback.csv) | Run `python3 -B scripts/sector_guide.py --check` and `python3 -B scripts/review_stresses.py --check`. Inspect each year in the [offline reader](docs/iraq-scenarios.html). | A bid compares recoverable work with annualised cost. This does not establish that a project will earn a return or that buyers, crews and inputs will be available. |
| [Domestic service equipment](docs/iraq-service-equipment.md) | Run `python3 -B scripts/service_equipment.py --check` and in `national/` run `python3 -B -m unittest test_service_equipment`. | Equipment costs, staff availability and production capabilities are simulated. Field trials must establish time savings and quality. |
| [Physical provision](docs/iraq-provision.md) | Run `python3 -B scripts/physical_provision.py --check` and in `national/` run `python3 -B -m unittest test_provision`. | National deliveries and assumed shifts leave household connections, consent and qualifications unverified. |
| [Monthly protection and borrowing](docs/iraq-sustainability.md) | Run `python3 -B scripts/sustainability.py --check` and in `national/` run `python3 -B -m unittest test_security`. | Tests the timing of group entitlements and financing under 74 sets of assumptions. Actual service access and credit terms need evidence. |
| [Early household provision](docs/transition-income.md) | Run `python3 -B scripts/transition_income.py --check` and, in `national/`, `python3 -B -m unittest test_transition_income`. | Reconcile first claims, wallet purchases, payroll, loans and voluntary participation. |
| [Time, care and quality of life](docs/iraq-wellbeing.md) | Run `python3 -B scripts/wellbeing.py --check` and `python3 -B scripts/wellbeing_reader.py --check`. | 168 budgets tested under the same demographic assumptions. Future life evaluation needs resident surveys. |
| [Human development and Iraqi technology](docs/iraq-human-development.md) | Run `python3 -B scripts/human_development.py --check` and in `national/` run `python3 -B -m unittest test_human_development`. | UNDP index arithmetic with a proxy for income and assumed changes in schooling and longevity. The speed of installation and local control require evidence. |
| Work, ownership and trade | Run `python3 -B national --purpose` and in `national/` run `python3 -B -m unittest test_possibilities`. | [Counterexamples and assumptions](national/PURPOSE.md) for an illustrative community. No national calibration. |
| Iraq | Run `python3 -B national`. In `national/` run `python3 -B -m unittest test_iraq test_opening test_national test_delivery test_experiments test_fiscal`. | Internal consistency, conditional household and asset outcomes. Income, prices and access remain incomplete. |
| Reviewed studies | [Restore and replay](archive/). Run `python3 -B scripts/check_review.py --choices` after restoration. | Reproduction of scenarios at a named revision does not establish their realism. |
| Analytical and civic pilots | `cargo test --locked -p cs-analytics --lib` and `cargo test --locked -p cs-civic-work` | Readiness screens and hypothetical programmes confer no legal authority. |
| Operational prototypes | `cargo check --locked --workspace` and `cargo test --locked --workspace` | Specifications and fixtures cover only parts of the real handlers. Mobile interoperability needs device testing. |
| Dashboard | Follow the [development guide](DEVELOPMENT_GUIDE.md) for PostgreSQL and Redis. See the [API](API_REFERENCE.md) and [disclosure instructions](SECURITY.md). | Some routes are skeletal. Browser flows, permission coverage, retention and immutable audit exports remain incomplete. |

## Current review

The [reference](docs/data/transition-terms.json) and the [managed handover](national/HANDOVER.md) answer different questions. The first tests the order of household purchases. The second also changes demographics, equipment finance, utility planning and care staffing. Use the [scenario table](docs/data/iraq-worker-cases.csv) to distinguish continuous provision, the end of insurance claims and the end of pay protection. No scenario establishes universal local access.

[Family purchasing power](docs/iraq-family-income.md) follows the additional domestic issue from household orders to supplier payments, prior claims, retirement, the remaining liability and the separate foreign account. Use `python3 -B scripts/family_income.py --check` and run `python3 -B -m unittest test_family_income` inside `national/`. The case is selectable. The national command, both readers and the main dashboard data export use [Basket first](docs/transition-income.md).

The operational overview reads dated macroeconomic records. It no longer estimates GDP from the number of active accounts. The prototype workflow exercises the live dashboard against disposable PostgreSQL and Redis services including its producer register. The currency simulation cannot initiate a bank or wallet transfer.

## Rechecking the national results

Run `python3 -B national` and then `python3 -B national --audit`. The [checker](national/iraq/audit.py) reads the generated CSVs, compact reader and dashboard file. It verifies the expected cases and years, checks balances and identities, and compares the published files with the build checksums. In `national/` run `python3 -B -m unittest test_audit test_life test_settlement test_ventures test_prosperity` for deliberate errors and source comparisons.

| Active comparison | Coverage of this revision | Checks |
| --- | ---: | --- |
| Domestic economy | 22,750 annual records across 910 paths | Household counts, housing stocks, consumption, investment, imports, trade, GDP and foreign currency |
| Reporting prices | 68,250 rows in three price bases | Independent annual compounding, reversibility, GDP identity and unchanged funding flags |
| Monthly programme | 6,720 programme years, 21,840 matched years and 262,080 published months | Issue, retirement, outstanding liabilities, household withdrawals, water, power, work, supplies, group purchasing power, annual sums and closing stocks |
| Household orders | 218,400 annual category records | Rebuild each monthly sale from the order mix, available capacity and retail quote. Trace real shortages into next year’s tooling. |
| [Foreign cash and industrial credit](national/FOREIGN_EXCHANGE.md) | 90 construction cases and 25,920 settlement months | Separate domestic and export contributions, foreign supplier payments, credit draws, unpaid debt service, commissioning and remaining principal |
| [Iraqi suppliers](national/SOURCING.md) | 40 matched paths with and without industrial credit | Paid tooling, spare capacity, supplier receipts, raw materials, specialist imports and repeat orders |
| [Automation and public services](national/PRODUCTIVITY.md) | 10,080 technology years, 120,960 task rows and 947,520 service rows | Commissioning, retirement, energy, spending and staff time, delivered services and reader detail |
| [Managed handover](national/HANDOVER.md) | 288 national months and 5,184 governorate-months in a separate replay | Household orders, care capacity, staffing, water and power, payroll, premiums, insurance, personal FX and the offline timeline |
| [Venture pilots](national/VENTURES.md) | 2,880 team seasons in four cases across ten populations | Invoices, write-offs, displaced sales, development reserves, research and monthly payment lags |
| Investment orders | 34,560 applications | Proposed, delivered and unfilled amounts, funding sources and annual public commitments |
| Work and ownership | 27,000 physical years | Labour and time, resources, replacement, claims, trade, foreign balances and unknown quality |
| Dashboard | 250 annual records | Every exported field against the default [Basket first](docs/transition-income.md) scenario |

The [resident comparison](national/PROSPERITY.md) explains the ownership cases and traces unpaid claims to the original group. The [current settlement](national/SETTLEMENT.md) covers 2027–2050. The 280-case grid varies programme, future, service rule and ownership. The second grid varies 91 conditions across ten populations. Their common scenarios overlap. Each case has its own monthly settlement. The old 2051 results remain available with `--programme-study`.

**Earlier study corrections.** The review found that a report reused the last facility’s staffing rate for all assets. In the 2050 70% case with births falling 1% annually, the implied operating gap falls from $16.49bn to $14.35bn in original 2024 prices. The correction changes 230 annual operating gap entries across the previous 2,500 rows. The other annual fields, including GDP and household use, are unchanged. We also separated funding for installed assets. In the 2033 education case under reference conditions with fixed service funding and zero resident ownership, installations worth $324.62m used $215.63m of public capital and $108.99m of renewal funds in programme dollars.

The [scale audit](docs/iraq-calibration.md) distinguishes these arithmetic checks from real-world evidence. They cannot establish that a productivity rate, customer pool, operating cost or funding arrangement is feasible. Earlier studies have their own replay checks. This audit does not certify every historical formula, external source, payment implementation or legal assumption.

## Dashboard verification

```sh
cargo check --package cbi-dashboard
cargo test --package cbi-dashboard --test fixture_inventory
cargo test --package cbi-dashboard --test integration_dashboard
cargo test --package cbi-dashboard --test route_integration
CBI_DASHBOARD_LIVE_TESTS=1 cargo test --package cbi-dashboard --test live_postgres_redis
```

Use isolated PostgreSQL and Redis fixtures for live tests. SQLite has a separate client role. Keep money movement, policy calculations, wallet data and simulated national accounts separate. Before considering wider use, establish authority and governance, voluntary participation and appeals, independent economic and privacy review, staff transition, service continuity, realistic data, adversarial and operational testing, recovery, incident rollback and independent audit. Offline conflict fixtures cannot certify secure elements or prevent double spending in deployment.

## Previous inventories

The original [completion checklist](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/COMPLETION_CHECKLIST.md), [implementation details](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/IMPLEMENTATION_STATUS.md), [institutional summary](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/FINAL_SUMMARY.md) and [test inventory](https://github.com/modernecotech/cylinder_seal/blob/f4376925d6002bf2d4565d8aedbe00172aaae615/SPECIFICATION_AND_FIXTURE_RESULTS.md) preserve additional commands and caveats. No passing test certifies a production currency, a budget forecast or a statutory entitlement.
