//! Review intake completeness without issuing a payment or approving evidence.

use std::{env, error::Error, fs::File, io::BufReader};

use cs_civic_work::ProgramControls;
use serde::{Deserialize, Serialize};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Intake {
    schema: String,
    case_id: String,
    baseline_sha256: String,
    records: RecordReferences,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RecordReferences {
    local_authority: Option<String>,
    funded_commitment: Option<String>,
    assignment: Option<String>,
    independent_verification: Option<String>,
    receiving_receipt: Option<String>,
    provider_confirmation: Option<String>,
}

impl RecordReferences {
    fn entries(&self) -> [(&'static str, Option<&str>); 6] {
        [
            ("local_authority", self.local_authority.as_deref()),
            ("funded_commitment", self.funded_commitment.as_deref()),
            ("assignment", self.assignment.as_deref()),
            (
                "independent_verification",
                self.independent_verification.as_deref(),
            ),
            ("receiving_receipt", self.receiving_receipt.as_deref()),
            (
                "provider_confirmation",
                self.provider_confirmation.as_deref(),
            ),
        ]
    }
}

#[derive(Serialize)]
struct IntakeReview {
    schema: &'static str,
    case_id: String,
    baseline_sha256: String,
    status: &'static str,
    missing_records: Vec<&'static str>,
    settlement_status: &'static str,
    program_controls: ProgramControls,
}

fn identifier(value: &str) -> bool {
    !value.is_empty()
        && value.len() <= 128
        && value
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || b"-_.:".contains(&byte))
}

fn review(intake: Intake) -> Result<IntakeReview, Box<dyn Error>> {
    if intake.schema != "civic-work.evidence.v1" || !identifier(&intake.case_id) {
        return Err("invalid intake schema or case ID".into());
    }
    if intake.baseline_sha256.len() != 64
        || !intake
            .baseline_sha256
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
    {
        return Err("baseline_sha256 must be a lowercase SHA-256 digest".into());
    }
    let mut missing_records = Vec::new();
    for (kind, reference) in intake.records.entries() {
        match reference {
            None => missing_records.push(kind),
            Some(value) if identifier(value) => (),
            Some(_) => return Err(format!("invalid opaque reference for {kind}").into()),
        }
    }
    Ok(IntakeReview {
        schema: "civic-work.review.v1",
        case_id: intake.case_id,
        baseline_sha256: intake.baseline_sha256,
        status: if missing_records.is_empty() {
            "document_review_required"
        } else {
            "awaiting_partner_records"
        },
        missing_records,
        settlement_status: if intake.records.provider_confirmation.is_some() {
            "reconciliation_required"
        } else {
            "not_evidenced"
        },
        program_controls: ProgramControls::default(),
    })
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut args = env::args_os().skip(1);
    let path = args.next().ok_or("usage: ecocollect-review INPUT.json")?;
    if args.next().is_some() {
        return Err("usage: ecocollect-review INPUT.json".into());
    }
    let file = File::open(path)?;
    if !file.metadata()?.is_file() || file.metadata()?.len() > 16 * 1024 {
        return Err("expected a regular intake file no larger than 16 KiB".into());
    }
    let intake = serde_json::from_reader(BufReader::new(file))?;
    serde_json::to_writer_pretty(std::io::stdout().lock(), &review(intake)?)?;
    println!();
    Ok(())
}
