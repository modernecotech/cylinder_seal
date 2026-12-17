# Development Guide

[Current Iraq comparison](national/) · [Settlement methods](national/SETTLEMENT.md) · [Evidence and limitations](STATUS.md) · [Disclosure](SECURITY.md)

The dashboard and payments interfaces below are separate prototypes. National research runs with `python3 -B national` and has no dashboard dependency.

## Testing the national report in the dashboard

Build the [national scenarios](national/ECONOMY.md) with `python3 -B national`. To run the protected read against that exact output, use

```sh
CYLINDER_SEAL_NATIONAL_REPORT="$PWD/national/output/iraq/national.json" cargo test --locked -p cbi-dashboard --test route_integration national_planning_report_is_a_protected_read
```

Set the same variable for the dashboard process to show the [Basket first reference](docs/data/transition-terms.json) across ten population paths on the analytics page. Without it the rest of the dashboard remains available. The [report contract](API_REFERENCE.md) permits only a read from a configured file.

## Verification boundaries

- [Research and study replay](national/) use Python. No database, Rust compiler, digital wallet or payment approval enters the national results.
- [Analytics and civic work](STATUS.md) have separate Rust checks. The general pilot omits rail evidence. Select `PilotWork::RailEnabling` explicitly for that type of proposal.
- [Dashboard interfaces](API_REFERENCE.md), PostgreSQL, payment fixtures, the common protocol and mobile bindings belong to operational experiments. Do not treat prototype outcomes as household data or policy authorisation. See [disclosure guidance](SECURITY.md).

Run `bash scripts/check_migrations.sh` as an unprivileged user with local PostgreSQL tools and uuid-ossp installed. It creates a disposable cluster on a private Unix socket, applies the ordered chain, checks a fresh schema against an upgrade with a retained operator rule, and exercises the payment fixture. It never connects to your normal database.

**Migration compatibility.** The reviewed chain failed before first install. The 20260417000002 seed now encodes the unit variant as a JSON string. The 20260418000001 extension runs only where invoices already exist. The new 20261214000001 migration applies those fields after invoice creation. Compare any previously patched installation against its recorded SQLx checksums and schema before upgrade. Do not overwrite migration history or assume a locally modified chain matches this test.

Use `bash scripts/check_bindings.sh` with protoc and Cargo. It validates the Android symlink, compiles the shared protocol, generates Kotlin and Swift in a temporary directory and compares the checked-in Kotlin file. CI checks the Cargo workspace, dashboard tests and Android debug package separately. The manual Prototype checks workflow includes the iOS simulator build on macOS. App packaging does not test transfers or device behaviour.

The [Android job on `befeb5a`](https://github.com/modernecotech/cylinder_seal/actions/runs/50080938048/job/154401194898) passed the binding checks, fresh-cache assembly and clean offline rebuild after the [Hilt resolution change](https://github.com/modernecotech/cylinder_seal/commit/9908585). The national workflow runs separately.

To reproduce the Android check, use JDK 17 and the Android SDK. The wrapper checks the pinned Gradle distribution. Plugin resolution uses the Dagger implementation at the shared catalogue version. The second assembly uses only dependencies available after the first build.

```sh
cd android
export GRADLE_USER_HOME="$(mktemp -d)"
./gradlew --no-daemon --stacktrace :app:assembleDebug
./gradlew --no-daemon --stacktrace --offline clean :app:assembleDebug
```

## Dashboard Runtime

`cbi-dashboard` is currently PostgreSQL-only. The code constructs a `PgPool` and
the dashboard crate enables SQLx's `postgres` feature. Historical root SQLite
dashboard fixtures have been removed so local development uses the same
PostgreSQL/Redis shape as the main dashboard runtime.

## Quick Start

```bash
cp .env.example .env
docker compose up -d

export DATABASE_URL="postgresql://postgres:${DB_PASSWORD:-change-me-dev-only}@localhost:5432/cylinder_seal"
export REDIS_URL="redis://localhost:6379"

cargo build --package cbi-dashboard
cargo run --package cbi-dashboard
```

The dashboard binds to `http://127.0.0.1:8081` by default.

## Local Demo Operators

The local seed password is documented in `.env.example` as `DEMO_OPERATOR_PASSWORD`. These operators are for local demos only:

- `supervisor` - highest-privilege demo operator
- `officer` - compliance/governance demo operator
- `analyst` - analytics demo operator
- `auditor` - audit/compliance demo operator

Replace all seeded hashes before using any shared environment.

## Main API Areas

- `GET /api/overview` - economic KPI dashboard
- `GET|POST /api/projects` - industrial project list/create
- `GET|PATCH /api/projects/:project_id` - industrial project detail/update
- `GET /api/analytics/import-substitution` - tier trend data
- `GET /api/analytics/sectors` - sector breakdown data
- `GET|POST /api/compliance/reports` - compliance reports
- `PATCH /api/compliance/reports/:report_id/status` - report workflow
- `GET /api/monetary/*` - monetary snapshots, rates, velocity limits, FX
- `GET /api/accounts/search` - account search
- `POST /api/accounts/:user_id/freeze` - freeze account
- `POST /api/accounts/:user_id/unfreeze` - unfreeze account
- `GET /api/risk/aml-queue` - AML queue
- `GET /api/audit/logs` - operator audit log
- `GET|POST /api/audit/directives` - emergency directives

## Example Login

```bash
TOKEN=$(curl -s -X POST http://localhost:8081/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"supervisor\",\"password\":\"${DEMO_OPERATOR_PASSWORD}\"}" \
  | jq -r '.token')

curl http://localhost:8081/api/overview \
  -H "Authorization: Bearer $TOKEN" | jq
```

## Testing

```bash
cargo test --workspace
cargo check --package cbi-dashboard
CBI_DASHBOARD_LIVE_TESTS=1 cargo test --package cbi-dashboard --test live_postgres_redis
```

Current tests provide useful specification coverage and one opt-in live
PostgreSQL/Redis auth/session/audit path. Broader live endpoint tests are still
needed before calling the backend production-ready.
