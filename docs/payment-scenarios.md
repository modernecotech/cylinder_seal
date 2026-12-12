# Ordinary payments and optional industrial policy experiments

**Use ordinary Iraqi dinars and voluntary payment channels as the policy baseline.** A family can help a relative, hire a repair worker or buy an essential import without a project-imposed local-content charge or salary limit. The prototype keeps its existing ledger units. These examples create no money and move no funds.

To support domestic production, compare a published purchasing contract, supplier training or a financed equipment upgrade. Name the payer, publish the cost and test quality, delivery and continued demand. Keep household payment choices separate from those decisions.

## What changes at 50% local content?

The [classifier](../crates/cs-policy/src/merchant_tier.rs) retains origin bands for reporting and explicit constraints. Its default quote for a valid merchant has zero content fee and no salary cap. The historical proposal remains available through [PaymentScenario](../crates/cs-policy/src/payment_scenario.rs) for offline comparisons.

| Reported Iraqi content | Band | Historical fee on principal | Historical share of monthly salary allowed |
| --- | --- | ---: | --- |
| 100% | 1 | 0% | Unlimited |
| 50–99% | 2 | 0.5% | 50% |
| 1–49% | 3 | 3% | Unlimited |
| 0% | 4 | 8% | 15%, waived for an exempt essential import |

**At 49% a purchase for 60% of salary passes the historical cap test. At 50% it fails.** The quoted fee falls, yet the salary cap starts binding. Ordinary payments have no such cliff. The essential exemption in the last row removes only the cap. A separate category restriction can still block that purchase. Missing or invalid registered percentages require data checks. An unregistered recipient has no merchant quote charge.

## Reproduce the example

From the repository root, run the [offline comparison](../crates/cs-policy/examples/payment_scenarios.rs) and compare it with the [24 published rows](data/payment-scenarios.csv).

```bash
cargo run --locked --quiet -p cs-policy --example payment_scenarios -- 20 75 | diff -u docs/data/payment-scenarios.csv -
```

Each row starts with **100 intended digital payments**, independently of the other rows. On 1 January 2027 each sender uses salary funds, with a payment of 6 million micro-OWC and a salary of 10 million micro-OWC. These are test units. No prior spending uses the cap. The example checks the category gate first, then the cap on principal. If a fee remains, the first argument assumes 20% decline the digital channel. The second assumes 75% of people who cannot or choose not to pay digitally complete the transaction by other available means. Both arguments accept whole percentages from 0 through 100. Round alternative payments down to whole transactions. The remainder goes unmet.

| Simulated case | Digital | Other means | Unmet |
| --- | ---: | ---: | ---: |
| Ordinary, any example | 100 | 0 | 0 |
| Historical fees and caps alone, food at 49% local content | 80 | 15 | 5 |
| Historical fees and caps alone, food at 50% local content | 0 | 75 | 25 |
| Category restrictions alone, unregistered relative or repair worker | 0 | 75 | 25 |
| Both proposals, exempt imported food | 0 | 75 | 25 |
| Both proposals, exempt imported medicine outside the three categories | 80 | 15 | 5 |

These are assumed responses. Changing the second argument to zero tests a household with no available alternative. A missed essential purchase can impose significant harm when no local substitute exists. The counts cannot establish actual adoption, avoidance, welfare, domestic substitution or government income. The national accounts receive no levy revenue from these examples.

## What the payment code does

- **Classifier and settlement.** A quote describes a possible fee and cap. The [ledger applier](../crates/cs-sync/src/state_machine.rs) records zero applied tier fees because the posting path collects none. Earlier audit records can contain the hypothetical rate. Check for an actual debit before treating any historical entry as revenue. Earlier records are preserved.
- **Configured controls.** The [node](../crates/cs-node/src/main.rs) wires the [sync validator](../crates/cs-sync/src/sync_service.rs) to the [active restriction repository](../crates/cs-storage/src/producer_repo.rs). The [gate](../crates/cs-policy/src/hard_restrictions.rs) continues enforcing active rules. Even one active category can block a salary, pension, social protection or UBI payment to an unregistered recipient or an unknown category. The repository filters active dates. The evaluator groups these four origins together and does not distinguish the historical SQL field `restricted_for`. Review the scope before enabling any rule.
- **Other protections.** The examples do not override configured controls, signed spending constraints, signatures, source balances, release conditions or AML checks. A successful simulation provides no authorisation to spend.

## Existing installations

**`CBI-2026-Q4-001` is illustrative and unverified.** See the [source review](institutional-choices.md#what-the-central-bank-sources-establish). The category API and dashboard return a separate reference status. Neither a stored identifier nor an active flag establishes regulatory authority.

The [original seed](../migrations/20260420000001_producer_ip_doc.sql) named food, textiles and household goods from 1 October 2026. A [later migration](../migrations/20260725000001_policy_runtime_repairs.sql) added an active flag defaulting to true. A database still at that version can enforce all three examples. Changing application code alone does not retire those records.

The [forward migration](../migrations/20260727000001_ordinary_payments.sql) keeps the example rows, labels the unverified reference and deactivates only entries matching the original values and unchanged timestamps. It defaults new rows to inactive. Edited entries and explicitly active controls can remain effective. A manually created exact copy with unchanged timestamps is indistinguishable from an original seed. Review matching rows and operator decisions before deploying. No earlier migration checksum changes. The [SQL fixture](../crates/cs-tests/tests/payment_defaults.sql) tests preservation of operator edits in a temporary table.
