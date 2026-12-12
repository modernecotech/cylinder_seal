//! Opt-in, offline proposals. No variant changes a live repository or authorises a payment.

use crate::hard_restrictions::{evaluate, HardRestrictionOutcome, TransferContext};
use chrono::NaiveDate;
use cs_core::producer::{RestrictedCategory, ILLUSTRATIVE_RESTRICTION_REF};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum PaymentScenario {
    /// Voluntary payment with no additional industrial policy.
    #[default]
    Ordinary,
    /// Historical fee and salary-cap schedule only.
    LegacyMerchantTiers,
    /// Historical government-origin category restrictions only.
    IllustrativeRestrictions,
    /// Apply both proposals in the same comparison.
    LegacyCombined,
}

impl PaymentScenario {
    /// Test only the hypothetical rules. The sync service separately checks
    /// configured controls for real submissions and never reads this switch.
    pub fn illustrative_gate(self, ctx: &TransferContext) -> HardRestrictionOutcome {
        if !matches!(self, Self::IllustrativeRestrictions | Self::LegacyCombined) {
            return HardRestrictionOutcome::Allowed;
        }
        let rules = ["food", "textiles", "household_goods"].map(|category| RestrictedCategory {
            category: category.into(),
            effective_from: NaiveDate::from_ymd_opt(2026, 10, 1).unwrap(),
            max_allowed_tier: 2,
            cbi_circular_ref: Some(ILLUSTRATIVE_RESTRICTION_REF.into()),
            is_active: true,
            notes: None,
        });
        evaluate(ctx, &rules)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use cs_core::producer::FundsOrigin;

    #[test]
    fn government_origin_has_no_extra_gate_without_explicit_selection() {
        let mut ctx = TransferContext {
            funds_origin: FundsOrigin::Salary,
            merchant_tier: 0,
            product_category: None,
            today: NaiveDate::from_ymd_opt(2027, 1, 1).unwrap(),
        };
        for (tier, category) in [(0, None), (4, Some("food")), (3, Some("textiles"))] {
            ctx.merchant_tier = tier;
            ctx.product_category = category.map(str::to_owned);
            assert!(PaymentScenario::default()
                .illustrative_gate(&ctx)
                .is_allowed());
            assert!(PaymentScenario::LegacyMerchantTiers
                .illustrative_gate(&ctx)
                .is_allowed());
            for policy in [
                PaymentScenario::IllustrativeRestrictions,
                PaymentScenario::LegacyCombined,
            ] {
                assert!(!policy.illustrative_gate(&ctx).is_allowed());
            }
        }
        ctx.funds_origin = FundsOrigin::Personal;
        assert!(PaymentScenario::LegacyCombined
            .illustrative_gate(&ctx)
            .is_allowed());
    }
}
