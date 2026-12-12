//! Merchant origin bands describe registered content. A change in band has
//! no effect on ordinary prices or spending limits. The historical schedule
//! is available for explicit policy comparisons only.

use crate::PaymentScenario;
use async_trait::async_trait;
use serde::{Deserialize, Serialize};
use uuid::Uuid;

use cs_core::error::Result;

/// Descriptive origin bands shared by reporting and explicit spending constraints.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum MerchantTier {
    /// 100% Iraqi content.
    Tier1,
    /// 50–99% Iraqi content.
    Tier2,
    /// 1–49% Iraqi content.
    Tier3,
    /// 0% Iraqi content.
    Tier4,
    /// Missing or invalid origin data. An invalid registered profile fails classification.
    Unclassified,
}

impl MerchantTier {
    /// Classify by Iraqi content percentage (0-100).
    pub fn from_content_percent(pct: u8) -> Self {
        match pct {
            100 => MerchantTier::Tier1,
            50..=99 => MerchantTier::Tier2,
            1..=49 => MerchantTier::Tier3,
            0 => MerchantTier::Tier4,
            _ => MerchantTier::Unclassified, // >100 is invalid data
        }
    }

    /// Numeric merchant code for transfer rules and origin reporting.
    /// Zero is reserved for a peer or an unclassified record.
    pub fn code(self) -> u8 {
        match self {
            Self::Tier1 => 1,
            Self::Tier2 => 2,
            Self::Tier3 => 3,
            Self::Tier4 => 4,
            Self::Unclassified => 0,
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            MerchantTier::Tier1 => "tier1",
            MerchantTier::Tier2 => "tier2",
            MerchantTier::Tier3 => "tier3",
            MerchantTier::Tier4 => "tier4",
            MerchantTier::Unclassified => "unclassified",
        }
    }
}

/// The policy output when a transaction is classified.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct TierPolicy {
    pub tier: MerchantTier,
    /// Quoted fee in micro-OWC. A quote creates no debit.
    pub fee_micro_owc: i64,
    /// Fraction of a month's salary that may be routed through this tier,
    /// expressed as basis points (10000 = 100%). `None` means unlimited.
    pub salary_cap_bps: Option<u32>,
    /// Whether the merchant record passes this check. Separate payment controls still apply.
    pub allowed: bool,
    /// Human-readable reason (for logging / user feedback).
    pub reason: String,
}

/// Merchant profile as persisted in PostgreSQL.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct MerchantRecord {
    pub merchant_id: Uuid,
    pub display_name: String,
    /// 0-100 inclusive; percentage of goods/services sold that are of Iraqi
    /// origin by value.
    pub iraqi_content_pct: u8,
    /// Category like "food", "textiles", "medicine", "fuel", "imports" —
    /// used for reporting and exemptions.
    pub category: String,
    /// Registered merchant public key (Ed25519).
    pub public_key: Vec<u8>,
    /// In the legacy simulation, whether the exemption applies (medicines, vehicles,
    /// industrial equipment). Essential Tier-4 merchants still pay fee but
    /// are not capped to 15% of salary.
    pub essential_exempt: bool,
    /// Optional link to the legal business entity ([`User::user_id`] of a
    /// `business_pos` or `business_electronic` account). `None` for
    /// informal sellers who haven't registered as a business yet.
    pub business_user_id: Option<Uuid>,
}

/// Data access for merchants. Implementations persist in PostgreSQL.
#[async_trait]
pub trait MerchantRepository: Send + Sync {
    async fn get_by_public_key(&self, public_key: &[u8]) -> Result<Option<MerchantRecord>>;
    async fn get_by_id(&self, merchant_id: Uuid) -> Result<Option<MerchantRecord>>;
    async fn upsert(&self, merchant: &MerchantRecord) -> Result<()>;
}

pub struct MerchantTierClassifier<R: MerchantRepository> {
    merchants: R,
}

impl<R: MerchantRepository> MerchantTierClassifier<R> {
    pub fn new(merchants: R) -> Self {
        Self { merchants }
    }

    /// Classify a transaction destined for `recipient_public_key` with
    /// notional `amount_micro_owc`. Returns the applicable [`TierPolicy`].
    pub async fn classify(
        &self,
        recipient_public_key: &[u8],
        amount_micro_owc: i64,
    ) -> Result<TierPolicy> {
        let merchant = self
            .merchants
            .get_by_public_key(recipient_public_key)
            .await?;
        Ok(PaymentScenario::Ordinary.quote(merchant.as_ref(), amount_micro_owc))
    }
}

impl PaymentScenario {
    /// Compare a merchant quote without authorising a transfer or collecting a fee.
    pub fn quote(self, merchant: Option<&MerchantRecord>, amount_micro_owc: i64) -> TierPolicy {
        let Some(merchant) = merchant else {
            return TierPolicy {
                // Preserve the classifier's historical peer response. The sync
                // service uses its distinct unregistered-recipient sentinel.
                tier: MerchantTier::Tier1,
                fee_micro_owc: 0,
                salary_cap_bps: None,
                allowed: true,
                reason: "peer-to-peer transfer (no merchant profile)".into(),
            };
        };
        let tier = MerchantTier::from_content_percent(merchant.iraqi_content_pct);
        if tier == MerchantTier::Unclassified {
            return TierPolicy {
                tier,
                fee_micro_owc: 0,
                salary_cap_bps: None,
                allowed: false,
                reason: format!(
                    "Invalid registered content percentage {}",
                    merchant.iraqi_content_pct
                ),
            };
        }
        if !matches!(self, Self::LegacyMerchantTiers | Self::LegacyCombined) {
            return TierPolicy {
                tier,
                fee_micro_owc: 0,
                salary_cap_bps: None,
                allowed: true,
                reason: "ordinary payment without an origin-based fee or salary cap".into(),
            };
        }
        let (bps, salary_cap_bps) = match tier {
            MerchantTier::Tier1 => (0, None),
            MerchantTier::Tier2 => (50, Some(5000)),
            MerchantTier::Tier3 => (300, None),
            MerchantTier::Tier4 => (800, (!merchant.essential_exempt).then_some(1500)),
            MerchantTier::Unclassified => unreachable!("invalid profiles already rejected"),
        };
        TierPolicy {
            tier,
            // Calculate in i128 so even the largest i64 notional fits before division.
            fee_micro_owc: (i128::from(amount_micro_owc) * bps / 10_000) as i64,
            salary_cap_bps,
            allowed: true,
            reason: format!(
                "hypothetical legacy {} schedule for {}",
                tier.as_str(),
                merchant.display_name
            ),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn merchant(pct: u8, essential: bool) -> MerchantRecord {
        MerchantRecord {
            merchant_id: Uuid::new_v4(),
            display_name: "Test Merchant".into(),
            iraqi_content_pct: pct,
            category: "general".into(),
            public_key: vec![0u8; 32],
            essential_exempt: essential,
            business_user_id: None,
        }
    }

    #[test]
    fn ordinary_is_neutral_at_every_origin_percentage() {
        for pct in 0..=100 {
            let p = PaymentScenario::default().quote(Some(&merchant(pct, false)), 1_000_000);
            assert!(p.allowed);
            assert_eq!((p.fee_micro_owc, p.salary_cap_bps), (0, None));
        }
        assert!(
            !PaymentScenario::default()
                .quote(Some(&merchant(101, false)), 1)
                .allowed
        );
    }

    #[test]
    fn legacy_fee_and_cap_move_in_opposite_directions_at_fifty_percent() {
        let quote = |pct| {
            PaymentScenario::LegacyMerchantTiers.quote(Some(&merchant(pct, false)), 1_000_000)
        };
        let before = quote(49);
        let after = quote(50);
        assert_eq!(
            (before.fee_micro_owc, before.salary_cap_bps),
            (30_000, None)
        );
        assert_eq!(
            (after.fee_micro_owc, after.salary_cap_bps),
            (5_000, Some(5000))
        );
        let large = PaymentScenario::LegacyMerchantTiers.quote(Some(&merchant(0, false)), i64::MAX);
        assert_eq!(large.fee_micro_owc, (i128::from(i64::MAX) * 8 / 100) as i64);
    }

    #[test]
    fn tier_thresholds() {
        assert_eq!(MerchantTier::from_content_percent(100), MerchantTier::Tier1);
        assert_eq!(MerchantTier::from_content_percent(80), MerchantTier::Tier2);
        assert_eq!(MerchantTier::from_content_percent(50), MerchantTier::Tier2);
        assert_eq!(MerchantTier::from_content_percent(49), MerchantTier::Tier3);
        assert_eq!(MerchantTier::from_content_percent(1), MerchantTier::Tier3);
        assert_eq!(MerchantTier::from_content_percent(0), MerchantTier::Tier4);
    }

    #[test]
    fn tier1_zero_fee_uncapped() {
        let m = merchant(100, false);
        let p = PaymentScenario::LegacyMerchantTiers.quote(Some(&m), 1_000_000);
        assert_eq!(p.fee_micro_owc, 0);
        assert!(p.salary_cap_bps.is_none());
        assert!(p.allowed);
    }

    #[test]
    fn tier2_half_percent_fee() {
        let m = merchant(75, false);
        let p = PaymentScenario::LegacyMerchantTiers.quote(Some(&m), 1_000_000);
        assert_eq!(p.fee_micro_owc, 5_000); // 0.5% of 1 OWC
        assert_eq!(p.salary_cap_bps, Some(5000));
    }

    #[test]
    fn tier3_three_percent_fee() {
        let m = merchant(20, false);
        let p = PaymentScenario::LegacyMerchantTiers.quote(Some(&m), 10_000_000);
        assert_eq!(p.fee_micro_owc, 300_000); // 3% of 10 OWC
    }

    #[test]
    fn tier4_eight_percent_capped() {
        let m = merchant(0, false);
        let p = PaymentScenario::LegacyMerchantTiers.quote(Some(&m), 10_000_000);
        assert_eq!(p.fee_micro_owc, 800_000);
        assert_eq!(p.salary_cap_bps, Some(1500));
    }

    #[test]
    fn tier4_essential_exempt_uncapped() {
        let m = merchant(0, true);
        let p = PaymentScenario::LegacyMerchantTiers.quote(Some(&m), 10_000_000);
        assert_eq!(p.fee_micro_owc, 800_000);
        assert!(p.salary_cap_bps.is_none());
    }

    #[test]
    fn unclassified_rejects() {
        let m = merchant(101, false); // invalid
        let p = PaymentScenario::LegacyMerchantTiers.quote(Some(&m), 1_000_000);
        assert!(!p.allowed);
    }
}
