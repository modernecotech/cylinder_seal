# EcoCollect civic-work intake review

The Baghdad public baseline provides a municipal source digest and a list of operational records required to assemble the service case. Use the offline CLI to check completeness and record the civic-work software's default programme controls.

```bash
cargo run --locked -p cs-civic-work --bin ecocollect-review -- /path/to/civic-work-intake.json
```

The `civic-work.evidence.v1` input carries a case ID, the hash of the municipal baseline and opaque references for local authority, funded commitment, assignment, independent verification, receiving receipt and provider confirmation. Absent references appear in `missing_records`. The `civic-work.review.v1` output preserves the baseline hash and case ID and omits the reference values.

The public baseline yields `awaiting_partner_records` and records settlement as `not_evidenced`. A full list still yields `document_review_required`. A provider reference moves the evidence status to `reconciliation_required`. Advance the operational case through the responsible reviewers, the existing civic-work checks and provider reconciliation. The offline intake emits review metadata and leaves all authorisations, instructions and transactions to those workflows.
