# cs-tests — workspace-wide validation

**Who this is for**

Contributors checking payment and invoice behaviour in the prototype. These checks exercise software rules. They cannot establish household access or economic feasibility.

**Start here**

[Run the suite](#run-the-full-suite) or [find a test by file](#file-index). For current economic scenarios see the [public guide](../../GUIDE.md).

The [national research model](../../national/) checks economic assumptions separately.

1. **Spec checks** exercise selected technical requirements. A `"Spec violation: …"` message identifies the requirement under test.
2. **End-to-end harnesses** — hermetic, in-process simulations of the
   full payment and invoice flows. No Docker required.

## Run the full suite

```bash
cargo test -p cs-tests
```

Individual tests:

```bash
cargo test -p cs-tests --test spec_01_crypto_primitives
cargo test -p cs-tests --test e2e_offline_payment
```

## File index

| File                               | Technical behaviour under test                           |
|------------------------------------|----------------------------------------------------|
| `spec_01_crypto_primitives.rs`     | Technical Implementation — crypto primitives       |
| `spec_02_canonical_signing.rs`     | Security Model — Ed25519 over canonical CBOR       |
| `spec_03_nonce_chain.rs`           | Security Model — RFC 6979 hardware-bound nonces    |
| `spec_04_journal_chain.rs`         | Architecture — per-user chained journals           |
| `spec_05_raft_consensus.rs`        | Architecture Decisions — 3-of-5 Raft (CFT)         |
| `spec_06_merchant_tiers.rs`        | Ordinary quotes and opt-in legacy fees and caps  |
| `spec_07_aml_flagging.rs`          | Monetary Policy Framework — AML/CFT monitoring     |
| `spec_08_credit_scoring.rs`        | Key Features #4 — supply chain financing           |
| `spec_09_account_types.rs`         | Account Types — Individual / POS / Electronic      |
| `spec_10_api_key_auth.rs`          | Account Types — hash-only API-key storage          |
| `spec_11_invoice_lifecycle.rs`     | Account Types — invoice + CS1:INV: URI             |
| `spec_12_wire_formats.rs`          | Architecture Decisions — NFC → BLE → QR fallback   |
| `spec_13_conflict_resolution.rs`   | Security Model — timestamp + NFC receipt tiebreaker|
| `spec_14_rule_engine.rs`           | AML/CFT — flexible rule engine, FATF categories    |
| `spec_15_risk_scoring.rs`          | AML/CFT — user-level risk scoring (Basel/FATF)     |
| `spec_16_regulatory_reporting.rs`  | AML/CFT — SAR/CTR/STR reporting (FinCEN/CBI)      |
| `spec_17_cbi_integration.rs`       | Real-Time Monetary Policy — CBI data integration   |
| `spec_23_tier_policy_enforcement.rs` | [Explicit restriction fixtures and signed origins](../../docs/payment-scenarios.md) |
| `e2e_offline_payment.rs`           | Full flow: sign → CBOR → wire → decode → verify    |
| `e2e_invoice_flow.rs`              | Full flow: register → issue key → pay → webhook    |

## Shared fixtures

`src/fixtures.rs` exposes:

- `seeded_keypair(seed)` — generate an Ed25519 keypair
- `signed_tx(kp, to_pk, amount)` — pre-signed Transaction fixture
- `signed_entry(kp, seq, prev_hash, txs)` — pre-signed JournalEntry
- `individual_user(pk, name)` / `business_user(pk, name, kind)`
- `tagged_nonce(tag)` — 32-byte nonce whose first byte is `tag`

## Unit tests in the other crates

The spec checks cover end-to-end guarantees. Per-module unit tests live
inside each crate's `#[cfg(test)]` block:

| Crate              | Notable unit-test files                       |
|--------------------|-----------------------------------------------|
| `cs-core`          | `cryptography.rs`, `models.rs`, `nonce.rs`, `hardware_binding.rs` |
| `cs-consensus`     | `log.rs`, `node.rs`                          |
| `cs-policy`        | `aml.rs`, `merchant_tier.rs`, `rule_engine.rs`, `risk_scoring.rs`, `reporting.rs` |
| `cs-exchange`      | `cbi.rs`, `feed_aggregator.rs`               |
| `cs-credit`        | `scorer.rs`                                  |
| `cs-mobile-core`   | `lib.rs`, `wire.rs`                          |
| `cs-api`           | `middleware.rs` (token parsing)              |

Run the whole lot:

```bash
cargo test --workspace
```

## Mobile harnesses

- **Android**: `./gradlew test` (unit) and `./gradlew connectedAndroidTest`
  (instrumented, requires device/emulator).
- **iOS**: Open the XcodeGen-produced project and run the `CylinderSealTests`
  scheme, or `xcodebuild test -scheme CylinderSealTests`.

## Adding a spec check

When a technical requirement changes, update its test in the matching
`spec_*.rs` file. Check the [software reference](../../REFERENCE.md#software-appendix)
and [payment scenarios](../../docs/payment-scenarios.md) for the applicable rule.
Use `spec_NN_<topic>.rs` for a new file and increment NN. Each test should

- cite the exact source and section in its module documentation,
- assert the promise as explicitly as possible,
- phrase failures as `"Spec violation: …"` so they trace back to the doc.
