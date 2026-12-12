//! Standalone project appraisal and distribution scenarios.
//!
//! The Python national simulations run independently. These screens apply only
//! when a caller chooses them. The original entry point models a borrower.
//! Grant-funded projects can instead document public value and appropriations
//! without inventing debt service or commercial receipts.

use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use uuid::Uuid;

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub enum LedgerKind {
    Capital,
    ProductiveAsset,
    BookedCash,
    PublicBenefit,
    CitizenStateDistribution,
    RiskRightsControl,
}

impl LedgerKind {
    pub fn as_str(self) -> &'static str {
        match self {
            LedgerKind::Capital => "capital",
            LedgerKind::ProductiveAsset => "productive_asset",
            LedgerKind::BookedCash => "booked_cash",
            LedgerKind::PublicBenefit => "public_benefit",
            LedgerKind::CitizenStateDistribution => "citizen_state_distribution",
            LedgerKind::RiskRightsControl => "risk_rights_control",
        }
    }

    pub fn can_fund_senior_claims(self) -> bool {
        matches!(self, LedgerKind::BookedCash)
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct LedgerImpact {
    pub ledger: LedgerKind,
    pub amount_usd: f64,
    pub source_tag: String,
    pub confidence: ConfidenceLevel,
    pub no_dividend_flag: bool,
}

impl LedgerImpact {
    pub fn booked_cash(amount_usd: f64, source_tag: impl Into<String>) -> Self {
        Self {
            ledger: LedgerKind::BookedCash,
            amount_usd,
            source_tag: source_tag.into(),
            confidence: ConfidenceLevel::Medium,
            no_dividend_flag: false,
        }
    }

    pub fn public_benefit(amount_usd: f64, source_tag: impl Into<String>) -> Self {
        Self {
            ledger: LedgerKind::PublicBenefit,
            amount_usd,
            source_tag: source_tag.into(),
            confidence: ConfidenceLevel::Low,
            no_dividend_flag: true,
        }
    }

    pub fn distributable_amount(&self) -> f64 {
        if self.ledger.can_fund_senior_claims() && !self.no_dividend_flag {
            self.amount_usd.max(0.0)
        } else {
            0.0
        }
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub enum ConfidenceLevel {
    High,
    Medium,
    Low,
    Illustrative,
}

impl ConfidenceLevel {
    pub fn as_str(self) -> &'static str {
        match self {
            ConfidenceLevel::High => "high",
            ConfidenceLevel::Medium => "medium",
            ConfidenceLevel::Low => "low",
            ConfidenceLevel::Illustrative => "illustrative",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct ScenarioAssumptionSet {
    pub assumption_set_id: Uuid,
    pub name: String,
    pub source: String,
    pub confidence: ConfidenceLevel,
    pub owner: String,
    pub reviewed_at: DateTime<Utc>,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub enum OperatingPeriodKind {
    Monthly,
    Quarterly,
    Annual,
}

impl OperatingPeriodKind {
    pub fn as_str(self) -> &'static str {
        match self {
            OperatingPeriodKind::Monthly => "monthly",
            OperatingPeriodKind::Quarterly => "quarterly",
            OperatingPeriodKind::Annual => "annual",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct EconomicOperatingPeriod {
    pub period_id: Uuid,
    pub period_code: String,
    pub period_kind: OperatingPeriodKind,
    pub portfolio_mode: PortfolioMode,
    pub assumption_set_id: Option<Uuid>,
    pub closed_at: Option<DateTime<Utc>>,
    pub published_at: Option<DateTime<Utc>>,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct EconomicEvent {
    pub event_id: Uuid,
    pub actor: String,
    pub counterparty: Option<String>,
    pub amount_usd: f64,
    pub sector: String,
    pub governorate: Option<String>,
    pub source_of_funds: String,
    pub source_of_revenue_or_benefit: String,
    pub evidence_hash: String,
    pub privacy_tier: PrivacyTier,
    pub risk_tags: Vec<String>,
    pub ledger_impacts: Vec<LedgerImpact>,
}

impl EconomicEvent {
    pub fn booked_cash_total(&self) -> f64 {
        self.ledger_impacts
            .iter()
            .map(LedgerImpact::distributable_amount)
            .sum()
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub enum PrivacyTier {
    PublicAggregate,
    RegulatorAggregate,
    RegulatorIdentified,
    RestrictedPII,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub enum PortfolioMode {
    Defensive,
    Build,
    Scale,
    Dividend,
}

impl PortfolioMode {
    pub fn as_str(self) -> &'static str {
        match self {
            PortfolioMode::Defensive => "defensive",
            PortfolioMode::Build => "build",
            PortfolioMode::Scale => "scale",
            PortfolioMode::Dividend => "dividend",
        }
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub enum HardGateKind {
    LegalAuthority,
    FiscalAffordability,
    DebtSafety,
    MaintenanceCoverage,
    RevenueProof,
    BenefitDiscipline,
    LocalCapability,
    AntiCapture,
    PrivacySecurity,
    CitizenFairness,
}

impl HardGateKind {
    pub fn as_str(self) -> &'static str {
        match self {
            HardGateKind::LegalAuthority => "legal_authority",
            HardGateKind::FiscalAffordability => "fiscal_affordability",
            HardGateKind::DebtSafety => "debt_safety",
            HardGateKind::MaintenanceCoverage => "maintenance_coverage",
            HardGateKind::RevenueProof => "revenue_proof",
            HardGateKind::BenefitDiscipline => "benefit_discipline",
            HardGateKind::LocalCapability => "local_capability",
            HardGateKind::AntiCapture => "anti_capture",
            HardGateKind::PrivacySecurity => "privacy_security",
            HardGateKind::CitizenFairness => "citizen_fairness",
        }
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub enum GateStatus {
    Pass,
    Warn,
    Fail,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct HardGateResult {
    pub gate: HardGateKind,
    pub status: GateStatus,
    pub reason: String,
}

impl HardGateResult {
    pub fn pass(gate: HardGateKind, reason: impl Into<String>) -> Self {
        Self {
            gate,
            status: GateStatus::Pass,
            reason: reason.into(),
        }
    }

    pub fn warn(gate: HardGateKind, reason: impl Into<String>) -> Self {
        Self {
            gate,
            status: GateStatus::Warn,
            reason: reason.into(),
        }
    }

    pub fn fail(gate: HardGateKind, reason: impl Into<String>) -> Self {
        Self {
            gate,
            status: GateStatus::Fail,
            reason: reason.into(),
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct PortfolioScorecard {
    pub cash_adequacy: f64,
    pub fiscal_relief: f64,
    pub import_fx_effect: f64,
    pub strategic_resilience: f64,
    pub iraqi_employment_capability: f64,
    pub public_service_benefit: f64,
    pub citizen_distribution_potential: f64,
    pub negative_modifier: f64,
}

impl PortfolioScorecard {
    pub fn weighted_score(&self) -> f64 {
        let positive = self.cash_adequacy * 0.25
            + self.fiscal_relief * 0.15
            + self.import_fx_effect * 0.15
            + self.strategic_resilience * 0.15
            + self.iraqi_employment_capability * 0.10
            + self.public_service_benefit * 0.10
            + self.citizen_distribution_potential * 0.10;
        (positive - self.negative_modifier).clamp(0.0, 100.0)
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct BenefitAttribution {
    pub benefit_id: Uuid,
    pub benefit_kind: String,
    pub estimated_value_usd: f64,
    pub source_tag: String,
    pub confidence: ConfidenceLevel,
    pub no_dividend_flag: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct CashBenefitConversion {
    pub conversion_id: Uuid,
    pub benefit_id: Uuid,
    pub booked_cash_usd: f64,
    pub conversion_evidence_hash: String,
    pub converted_at: DateTime<Utc>,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub enum RevenueContractKind {
    Sale,
    Ppa,
    Lease,
    Fare,
    AvailabilityPayment,
    ServiceContract,
    PlatformFee,
    ExportReceipt,
    LandValueCapture,
    GrossProfitLevy,
}

impl RevenueContractKind {
    pub fn as_str(self) -> &'static str {
        match self {
            RevenueContractKind::Sale => "sale",
            RevenueContractKind::Ppa => "ppa",
            RevenueContractKind::Lease => "lease",
            RevenueContractKind::Fare => "fare",
            RevenueContractKind::AvailabilityPayment => "availability_payment",
            RevenueContractKind::ServiceContract => "service_contract",
            RevenueContractKind::PlatformFee => "platform_fee",
            RevenueContractKind::ExportReceipt => "export_receipt",
            RevenueContractKind::LandValueCapture => "land_value_capture",
            RevenueContractKind::GrossProfitLevy => "gross_profit_levy",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct RevenueContract {
    pub contract_id: Uuid,
    pub contract_kind: RevenueContractKind,
    pub counterparty: String,
    pub annual_expected_cash_usd: f64,
    pub currency: String,
    pub collection_evidence_required: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct HardGateInput {
    pub legal_authority_confirmed: bool,
    pub annual_oil_equity_draw_usd_b: f64,
    pub fiscal_cap_usd_b: f64,
    pub base_dscr: f64,
    pub stress_dscr: f64,
    pub maintenance_reserve_funded: bool,
    pub revenue_source_identified: bool,
    pub public_benefits_excluded_from_dividends: bool,
    pub iraqi_staffing_and_transfer_plan: bool,
    pub related_party_exposure_pct: f64,
    pub procurement_concentration_pct: f64,
    pub privacy_security_review_passed: bool,
    pub citizen_appeal_path_ready: bool,
}

/// Choose the financing terms before evaluating a proposal. A mixed project
/// with debt service belongs on the borrowing path, even if it also has a grant.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub enum ProjectFunding {
    Borrowing {
        annual_oil_equity_draw_usd_b: f64,
        fiscal_cap_usd_b: f64,
        base_dscr: f64,
        stress_dscr: f64,
        minimum_base_dscr: f64,
        stress_warning_dscr: f64,
        revenue_source_identified: bool,
    },
    /// Debt-free public investment. The operating budget covers one year
    /// separately from capital and the maintenance reserve.
    PublicGrant {
        public_value_supported: bool,
        public_value_evidence_ref: String,
        capital_cost_usd: f64,
        capital_appropriation_usd: f64,
        annual_operating_cost_usd: f64,
        annual_operating_appropriation_usd: f64,
    },
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct ProjectAppraisalInput {
    pub funding: ProjectFunding,
    pub legal_authority_confirmed: bool,
    pub maintenance_reserve_funded: bool,
    pub public_benefits_excluded_from_dividends: bool,
    pub iraqi_staffing_and_transfer_plan: bool,
    pub related_party_exposure_pct: f64,
    pub procurement_concentration_pct: f64,
    pub privacy_security_review_passed: bool,
    pub citizen_appeal_path_ready: bool,
}

impl From<&HardGateInput> for ProjectAppraisalInput {
    fn from(input: &HardGateInput) -> Self {
        Self {
            funding: ProjectFunding::Borrowing {
                annual_oil_equity_draw_usd_b: input.annual_oil_equity_draw_usd_b,
                fiscal_cap_usd_b: input.fiscal_cap_usd_b,
                base_dscr: input.base_dscr,
                stress_dscr: input.stress_dscr,
                minimum_base_dscr: 1.30,
                stress_warning_dscr: 1.10,
                revenue_source_identified: input.revenue_source_identified,
            },
            legal_authority_confirmed: input.legal_authority_confirmed,
            maintenance_reserve_funded: input.maintenance_reserve_funded,
            public_benefits_excluded_from_dividends: input.public_benefits_excluded_from_dividends,
            iraqi_staffing_and_transfer_plan: input.iraqi_staffing_and_transfer_plan,
            related_party_exposure_pct: input.related_party_exposure_pct,
            procurement_concentration_pct: input.procurement_concentration_pct,
            privacy_security_review_passed: input.privacy_security_review_passed,
            citizen_appeal_path_ready: input.citizen_appeal_path_ready,
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct WaterfallInput {
    pub gross_operating_receipts_usd: f64,
    pub refunds_reversals_fraud_usd: f64,
    pub operating_costs_usd: f64,
    pub maintenance_reserve_usd: f64,
    pub project_debt_service_usd: f64,
    pub statutory_risk_reserve_usd: f64,
    pub gross_profit_levy_tax_usd: f64,
    pub retained_earnings_usd: f64,
    pub dividend_stabilization_reserve_usd: f64,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct WaterfallStatement {
    pub gross_operating_receipts_usd: f64,
    pub senior_claims_usd: f64,
    pub distributable_surplus_usd: f64,
    pub solvent: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct DividendGateDecision {
    pub approved: bool,
    pub dividend_pool_usd: f64,
    pub reason: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct CapitalAllocationDecision {
    pub approved: bool,
    pub mode: PortfolioMode,
    pub reason: String,
}

fn covered(cost: f64, budget: f64) -> bool {
    cost.is_finite() && budget.is_finite() && cost >= 0.0 && budget >= cost
}

fn check(gate: HardGateKind, pass: bool, success: &str, failure: &str) -> HardGateResult {
    if pass {
        HardGateResult::pass(gate, success)
    } else {
        HardGateResult::fail(gate, failure)
    }
}

fn debt_cover(base: f64, stress: f64, minimum: f64, warning: f64) -> HardGateResult {
    use HardGateKind::DebtSafety;
    if ![base, stress, minimum, warning]
        .iter()
        .all(|v| v.is_finite())
        || minimum <= 0.0
        || warning <= 0.0
    {
        HardGateResult::fail(DebtSafety, "invalid debt coverage inputs or thresholds")
    } else if base < minimum {
        HardGateResult::fail(DebtSafety, "base DSCR is below threshold")
    } else if stress < warning {
        HardGateResult::warn(DebtSafety, "base DSCR passes but stress DSCR is weak")
    } else {
        HardGateResult::pass(DebtSafety, "base and stress DSCR thresholds pass")
    }
}

pub struct EconomicOperatingKernel;

impl EconomicOperatingKernel {
    /// Compatibility entry point for the original 1.30 base and 1.10 stress case.
    pub fn evaluate_hard_gates(input: &HardGateInput) -> Vec<HardGateResult> {
        Self::appraise_project(&input.into())
    }

    /// A grant has no debt or revenue gates. Fiscal affordability tests capital,
    /// maintenance coverage tests continued operation, and benefit discipline
    /// includes a documented appraisal of public value. Both paths keep the
    /// same legal, distribution, capability, procurement and rights checks.
    pub fn appraise_project(input: &ProjectAppraisalInput) -> Vec<HardGateResult> {
        use HardGateKind::*;
        let mut results = vec![check(
            LegalAuthority,
            input.legal_authority_confirmed,
            "statutory mandate is present",
            "missing statutory mandate",
        )];
        let reserve = input.maintenance_reserve_funded;
        let exclude_benefits = input.public_benefits_excluded_from_dividends;
        match &input.funding {
            ProjectFunding::Borrowing {
                annual_oil_equity_draw_usd_b,
                fiscal_cap_usd_b,
                base_dscr,
                stress_dscr,
                minimum_base_dscr,
                stress_warning_dscr,
                revenue_source_identified,
            } => results.extend([
                check(
                    FiscalAffordability,
                    covered(*annual_oil_equity_draw_usd_b, *fiscal_cap_usd_b),
                    "oil-equity draw is within fiscal cap",
                    "oil-equity draw exceeds fiscal cap",
                ),
                debt_cover(
                    *base_dscr,
                    *stress_dscr,
                    *minimum_base_dscr,
                    *stress_warning_dscr,
                ),
                check(
                    MaintenanceCoverage,
                    reserve,
                    "maintenance reserve is funded",
                    "maintenance reserve is unfunded",
                ),
                check(
                    RevenueProof,
                    *revenue_source_identified,
                    "cashflow source is identified",
                    "cashflow source is not identified",
                ),
                check(
                    BenefitDiscipline,
                    exclude_benefits,
                    "public benefits are excluded from dividend cash",
                    "public benefits are being counted as dividend cash",
                ),
            ]),
            ProjectFunding::PublicGrant {
                public_value_supported,
                public_value_evidence_ref,
                capital_cost_usd,
                capital_appropriation_usd,
                annual_operating_cost_usd,
                annual_operating_appropriation_usd,
            } => results.extend([
                check(
                    FiscalAffordability,
                    *capital_cost_usd > 0.0
                        && covered(*capital_cost_usd, *capital_appropriation_usd),
                    "grant appropriation covers capital costs",
                    "valid capital cost and sufficient grant appropriation required",
                ),
                if !reserve {
                    HardGateResult::fail(MaintenanceCoverage, "maintenance reserve is unfunded")
                } else {
                    check(
                        MaintenanceCoverage,
                        covered(
                            *annual_operating_cost_usd,
                            *annual_operating_appropriation_usd,
                        ),
                        "annual operations and maintenance reserve are funded",
                        "annual operations lack a valid, sufficient appropriation",
                    )
                },
                if !exclude_benefits {
                    HardGateResult::fail(
                        BenefitDiscipline,
                        "public benefits are being counted as dividend cash",
                    )
                } else {
                    check(
                        BenefitDiscipline,
                        *public_value_supported && !public_value_evidence_ref.trim().is_empty(),
                        "public value is documented and excluded from dividend cash",
                        "a positive public value appraisal with an evidence reference is required",
                    )
                },
            ]),
        }
        results.extend([
            check(
                LocalCapability,
                input.iraqi_staffing_and_transfer_plan,
                "local staffing and transfer plan exists",
                "local staffing and transfer plan is missing",
            ),
            Self::anti_capture_gate(
                input.related_party_exposure_pct,
                input.procurement_concentration_pct,
            ),
            check(
                PrivacySecurity,
                input.privacy_security_review_passed,
                "privacy and security review passed",
                "privacy or security review has not passed",
            ),
            check(
                CitizenFairness,
                input.citizen_appeal_path_ready,
                "citizen appeal path is ready",
                "citizen appeal path is missing",
            ),
        ]);
        results
    }

    pub fn can_allocate_capital(results: &[HardGateResult]) -> bool {
        !results.iter().any(|r| r.status == GateStatus::Fail)
    }

    pub fn decide_capital_allocation(
        mode: PortfolioMode,
        results: &[HardGateResult],
    ) -> CapitalAllocationDecision {
        if !Self::can_allocate_capital(results) {
            return CapitalAllocationDecision {
                approved: false,
                mode,
                reason: "one or more hard gates failed".to_string(),
            };
        }

        let reason = match mode {
            PortfolioMode::Defensive => {
                "approved only for protected maintenance, water, food, power, or debt service"
            }
            PortfolioMode::Build => "approved for gated quick-cashflow or resilience projects",
            PortfolioMode::Scale => {
                "approved for proven sectors with strong collections and governance"
            }
            PortfolioMode::Dividend => {
                "approved only if mature portfolio and dividend gate also pass"
            }
        };

        CapitalAllocationDecision {
            approved: true,
            mode,
            reason: reason.to_string(),
        }
    }

    pub fn compute_waterfall(input: &WaterfallInput) -> WaterfallStatement {
        let senior_claims = input.refunds_reversals_fraud_usd
            + input.operating_costs_usd
            + input.maintenance_reserve_usd
            + input.project_debt_service_usd
            + input.statutory_risk_reserve_usd
            + input.gross_profit_levy_tax_usd
            + input.retained_earnings_usd
            + input.dividend_stabilization_reserve_usd;
        let distributable_surplus = input.gross_operating_receipts_usd - senior_claims;

        WaterfallStatement {
            gross_operating_receipts_usd: input.gross_operating_receipts_usd,
            senior_claims_usd: senior_claims,
            distributable_surplus_usd: distributable_surplus.max(0.0),
            solvent: distributable_surplus >= 0.0,
        }
    }

    pub fn decide_dividend(
        statement: &WaterfallStatement,
        holding_dscr: f64,
        audit_complete: bool,
    ) -> DividendGateDecision {
        if !statement.solvent {
            return DividendGateDecision {
                approved: false,
                dividend_pool_usd: 0.0,
                reason: "waterfall is insolvent after senior claims".to_string(),
            };
        }
        if holding_dscr < 1.50 {
            return DividendGateDecision {
                approved: false,
                dividend_pool_usd: 0.0,
                reason: "holding-company DSCR is below dividend threshold".to_string(),
            };
        }
        if !audit_complete {
            return DividendGateDecision {
                approved: false,
                dividend_pool_usd: 0.0,
                reason: "audit is incomplete".to_string(),
            };
        }

        DividendGateDecision {
            approved: statement.distributable_surplus_usd > 0.0,
            dividend_pool_usd: statement.distributable_surplus_usd,
            reason: "audited distributable surplus remains after senior claims".to_string(),
        }
    }

    fn anti_capture_gate(
        related_party_exposure_pct: f64,
        procurement_concentration_pct: f64,
    ) -> HardGateResult {
        if related_party_exposure_pct > 10.0 {
            HardGateResult::fail(
                HardGateKind::AntiCapture,
                "related-party exposure exceeds 10%",
            )
        } else if procurement_concentration_pct > 35.0 {
            HardGateResult::warn(
                HardGateKind::AntiCapture,
                "procurement concentration exceeds 35%",
            )
        } else {
            HardGateResult::pass(
                HardGateKind::AntiCapture,
                "capture indicators are within planning thresholds",
            )
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn passing_gate_input() -> HardGateInput {
        HardGateInput {
            legal_authority_confirmed: true,
            annual_oil_equity_draw_usd_b: 5.0,
            fiscal_cap_usd_b: 6.0,
            base_dscr: 1.45,
            stress_dscr: 1.15,
            maintenance_reserve_funded: true,
            revenue_source_identified: true,
            public_benefits_excluded_from_dividends: true,
            iraqi_staffing_and_transfer_plan: true,
            related_party_exposure_pct: 2.0,
            procurement_concentration_pct: 20.0,
            privacy_security_review_passed: true,
            citizen_appeal_path_ready: true,
        }
    }

    fn school_grant() -> ProjectAppraisalInput {
        ProjectAppraisalInput {
            funding: ProjectFunding::PublicGrant {
                public_value_supported: true,
                public_value_evidence_ref: "school access review".into(),
                capital_cost_usd: 100_000.0,
                capital_appropriation_usd: 100_000.0,
                annual_operating_cost_usd: 15_000.0,
                annual_operating_appropriation_usd: 15_000.0,
            },
            legal_authority_confirmed: true,
            maintenance_reserve_funded: true,
            public_benefits_excluded_from_dividends: true,
            iraqi_staffing_and_transfer_plan: true,
            related_party_exposure_pct: 0.0,
            procurement_concentration_pct: 10.0,
            privacy_security_review_passed: true,
            citizen_appeal_path_ready: true,
        }
    }

    #[test]
    fn school_grant_needs_neither_sales_nor_invented_debt_ratios() {
        let grant = school_grant();
        let gates = EconomicOperatingKernel::appraise_project(&grant);
        assert!(EconomicOperatingKernel::can_allocate_capital(&gates));
        assert!(gates.iter().all(|r| !matches!(
            r.gate,
            HardGateKind::DebtSafety | HardGateKind::RevenueProof
        )));
        let mut mixed = serde_json::to_value(&grant).unwrap();
        mixed["funding"]["PublicGrant"]["base_dscr"] = 1.40.into();
        assert!(serde_json::from_value::<ProjectAppraisalInput>(mixed).is_err());
    }

    #[test]
    fn grant_requires_public_value_capital_and_running_costs_independently() {
        use HardGateKind::*;
        for (field, value, expected) in [
            ("public_value_supported", false.into(), BenefitDiscipline),
            ("public_value_evidence_ref", " ".into(), BenefitDiscipline),
            (
                "capital_appropriation_usd",
                99_999.into(),
                FiscalAffordability,
            ),
            (
                "annual_operating_appropriation_usd",
                14_999.into(),
                MaintenanceCoverage,
            ),
            (
                "annual_operating_cost_usd",
                (-1).into(),
                MaintenanceCoverage,
            ),
        ] {
            let mut proposal = serde_json::to_value(school_grant()).unwrap();
            proposal["funding"]["PublicGrant"][field] = value;
            let grant = serde_json::from_value(proposal).unwrap();
            let gates = EconomicOperatingKernel::appraise_project(&grant);
            assert!(
                gates
                    .iter()
                    .any(|r| r.gate == expected && r.status == GateStatus::Fail),
                "{field}"
            );
            assert!(!EconomicOperatingKernel::can_allocate_capital(&gates));
        }
    }

    #[test]
    fn grant_keeps_common_obligations_and_excludes_public_value_from_cash() {
        let mut grant = school_grant();
        grant.maintenance_reserve_funded = false;
        grant.public_benefits_excluded_from_dividends = false;
        grant.legal_authority_confirmed = false;
        let gates = EconomicOperatingKernel::appraise_project(&grant);
        for kind in [
            HardGateKind::MaintenanceCoverage,
            HardGateKind::BenefitDiscipline,
            HardGateKind::LegalAuthority,
        ] {
            assert!(gates
                .iter()
                .any(|r| r.gate == kind && r.status == GateStatus::Fail));
        }
    }

    #[test]
    fn debt_terms_are_selectable_and_the_legacy_boundary_is_preserved() {
        let mut input = passing_gate_input();
        input.base_dscr = 1.30;
        input.stress_dscr = 1.10;
        let original = EconomicOperatingKernel::evaluate_hard_gates(&input);
        assert!(original.iter().all(|r| r.status == GateStatus::Pass));
        input.base_dscr = 1.29;
        input.stress_dscr = 1.09;
        let failed = EconomicOperatingKernel::evaluate_hard_gates(&input);
        assert!(!EconomicOperatingKernel::can_allocate_capital(&failed));

        let mut custom = ProjectAppraisalInput::from(&input);
        let ProjectFunding::Borrowing {
            minimum_base_dscr, ..
        } = &mut custom.funding
        else {
            unreachable!()
        };
        *minimum_base_dscr = 1.20;
        let gates = EconomicOperatingKernel::appraise_project(&custom);
        assert!(EconomicOperatingKernel::can_allocate_capital(&gates));
        assert!(gates
            .iter()
            .any(|r| r.gate == HardGateKind::DebtSafety && r.status == GateStatus::Warn));
        input.base_dscr = f64::INFINITY;
        assert!(!EconomicOperatingKernel::can_allocate_capital(
            &EconomicOperatingKernel::evaluate_hard_gates(&input)
        ));
    }

    #[test]
    fn hard_gates_block_missing_legal_authority() {
        let mut input = passing_gate_input();
        input.legal_authority_confirmed = false;

        let results = EconomicOperatingKernel::evaluate_hard_gates(&input);

        assert!(!EconomicOperatingKernel::can_allocate_capital(&results));
        assert!(results
            .iter()
            .any(|r| r.gate == HardGateKind::LegalAuthority && r.status == GateStatus::Fail));
    }

    #[test]
    fn public_benefits_do_not_become_distributable_cash() {
        let event = EconomicEvent {
            event_id: Uuid::new_v4(),
            actor: "INDHC Green Power".to_string(),
            counterparty: Some("Grid operator".to_string()),
            amount_usd: 110.0,
            sector: "green_power".to_string(),
            governorate: Some("Basra".to_string()),
            source_of_funds: "green_sukuk".to_string(),
            source_of_revenue_or_benefit: "grid_loss_reduction".to_string(),
            evidence_hash: "audit-hash".to_string(),
            privacy_tier: PrivacyTier::PublicAggregate,
            risk_tags: vec![],
            ledger_impacts: vec![
                LedgerImpact::booked_cash(10.0, "settled PPA invoice"),
                LedgerImpact::public_benefit(100.0, "estimated avoided fuel cost"),
            ],
        };

        assert_eq!(event.booked_cash_total(), 10.0);
    }

    #[test]
    fn waterfall_pays_senior_claims_before_dividend() {
        let statement = EconomicOperatingKernel::compute_waterfall(&WaterfallInput {
            gross_operating_receipts_usd: 100.0,
            refunds_reversals_fraud_usd: 2.0,
            operating_costs_usd: 45.0,
            maintenance_reserve_usd: 10.0,
            project_debt_service_usd: 12.0,
            statutory_risk_reserve_usd: 3.0,
            gross_profit_levy_tax_usd: 8.0,
            retained_earnings_usd: 15.0,
            dividend_stabilization_reserve_usd: 2.0,
        });

        assert!(statement.solvent);
        assert_eq!(statement.distributable_surplus_usd, 3.0);
    }

    #[test]
    fn dividend_gate_requires_dscr_and_audit() {
        let statement = WaterfallStatement {
            gross_operating_receipts_usd: 100.0,
            senior_claims_usd: 80.0,
            distributable_surplus_usd: 20.0,
            solvent: true,
        };

        let weak_dscr = EconomicOperatingKernel::decide_dividend(&statement, 1.20, true);
        let missing_audit = EconomicOperatingKernel::decide_dividend(&statement, 1.60, false);
        let approved = EconomicOperatingKernel::decide_dividend(&statement, 1.60, true);

        assert!(!weak_dscr.approved);
        assert!(!missing_audit.approved);
        assert!(approved.approved);
        assert_eq!(approved.dividend_pool_usd, 20.0);
    }
}
