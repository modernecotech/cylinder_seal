# Evidence and limits

Use the [national comparison](national/) for the current economic experiment. These commands exercise different products.

| Scope | Evidence to reproduce | Limit |
| --- | --- | --- |
| Population, domestic use and production | In `national/` run `python3 -B -m unittest test_life`. Compare 250 supplied rows and check the annual accounts for 100 paths. | [Planning assumptions](national/ECONOMY.md) include age proxies, customer demand, return on capital and operating rates. The 75 material routes have no verified supply credited. |
| Work, ownership and trade | Run `python3 -B national --purpose` and in `national/` run `python3 -B -m unittest test_possibilities`. | [Counterexamples and assumptions](national/PURPOSE.md) for an illustrative community. No national calibration. |
| Iraq | Run `python3 -B national`. In `national/` run `python3 -B -m unittest test_iraq test_opening test_national test_delivery test_experiments test_fiscal`. | Internal consistency, conditional household and asset outcomes. Income, prices and access remain incomplete. |
| Reviewed studies | [Restore and replay](archive/). Run `python3 -B scripts/check_review.py --choices` after restoration. | Reproduction of scenarios at a named revision does not establish their realism. |
| Analytical and civic pilots | `cargo test --locked -p cs-analytics --lib` and `cargo test --locked -p cs-civic-work` | Readiness screens and hypothetical programmes confer no legal authority. |
| Operational prototypes | `cargo check --locked --workspace` and `cargo test --locked --workspace` | Specifications and fixtures cover only parts of the real handlers. Mobile interoperability needs device testing. |
| Dashboard | Follow the [development guide](DEVELOPMENT_GUIDE.md) for PostgreSQL and Redis. See the [API](API_REFERENCE.md) and [disclosure instructions](SECURITY.md). | Some routes are skeletal. Browser flows, permission coverage, retention and immutable audit exports remain incomplete. |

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
