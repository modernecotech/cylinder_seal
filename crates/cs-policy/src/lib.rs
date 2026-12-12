//! Cylinder Seal policy engine.
//!
//! Ordinary voluntary payments carry no local-content charge or salary cap.
//! Historical trade incentives and illustrative transfer rules are explicit
//! simulation choices. The transfer gate separately enforces configured active
//! controls. AML/CFT, signature and funds-origin checks remain independent.

pub mod aml;
pub mod hard_restrictions;
pub mod individual_producer;
pub mod merchant_tier;
pub mod payment_scenario;
pub mod pg;
pub mod primitives;
pub mod reporting;
pub mod risk_scoring;
pub mod rule_engine;

pub use hard_restrictions::{HardRestrictionOutcome, TransferContext};
pub use individual_producer::{
    evaluate_cap, graduation_hint_flag, micro_tax_rate_bps, new_ip_registration, period_for,
    withhold_micro_tax, CapDecision, IP_DEFAULT_MONTHLY_CAP_IQD, IP_MICRO_TAX_MAX_BPS,
    IP_MICRO_TAX_MIN_BPS, IP_SOCIAL_SECURITY_SHARE_BPS,
};
pub use primitives::{evaluate_expiry, evaluate_release_condition, evaluate_spend_constraint};

pub use aml::{AmlDecision, AmlEngine, AmlFlag, SanctionsRepository, VelocityWindow};
pub use merchant_tier::{
    MerchantRecord, MerchantRepository, MerchantTier, MerchantTierClassifier, TierPolicy,
};
pub use payment_scenario::PaymentScenario;
pub use pg::{PgMerchantRepository, PgSanctionsRepository};
pub use reporting::{CtrReport, RegulatoryReport, ReportStatus, ReportType, SarReport, StrReport};
pub use risk_scoring::{CounterpartyRiskScore, RiskAssessment, RiskFactor, UserRiskProfile};
pub use rule_engine::{
    AmlRule, EvaluationContext, EvaluationResult, RiskLevel, RuleAction, RuleCategory,
    RuleCondition, RuleEngine, RuleSeverity,
};
