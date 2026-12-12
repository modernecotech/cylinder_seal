//! Gate configured, active restrictions on government-origin transfers.
//! Registration, category and date checks operate independently of any
//! simulation. A reference supplied by a repository is not verified here.

use chrono::NaiveDate;
use serde::{Deserialize, Serialize};

use cs_core::producer::{restriction_reference_status, FundsOrigin, RestrictedCategory};

/// Context the payment flow passes into the gate.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct TransferContext {
    pub funds_origin: FundsOrigin,
    /// Declared product category for the purchase (e.g. "food", "textiles").
    /// `None` means the caller couldn't determine a category. Government
    /// transfers fail closed when active restrictions exist, because otherwise
    /// unknown/P2P categories become a one-hop escape from the policy.
    pub product_category: Option<String>,
    /// Effective tier of the receiving merchant (1..=4). 0 is sentinel for
    /// "not a merchant" (peer-to-peer).
    pub merchant_tier: u8,
    /// Today's date (used to decide whether an upcoming restriction is yet
    /// effective). Caller supplies `Utc::now().date_naive()` normally.
    pub today: NaiveDate,
}

/// Outcome of the hard-restriction gate.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum HardRestrictionOutcome {
    /// Transaction may proceed.
    Allowed,
    /// Transaction must be blocked. `reason` is human-readable and suitable
    /// for the phone UI (translated downstream).
    Blocked { reason: String },
}

impl HardRestrictionOutcome {
    pub fn is_allowed(&self) -> bool {
        matches!(self, HardRestrictionOutcome::Allowed)
    }
}

/// Evaluate `ctx` against the list of currently-effective restricted
/// categories. `restrictions` should be the output of
/// `RestrictedCategoryRepository::list_active_on(today)`.
///
/// Rules:
/// - If `funds_origin` is not a government transfer → always allow.
/// - If active restrictions exist and a government-transfer category is
///   unknown → block.
/// - If active restrictions exist and government funds are sent to an
///   unregistered recipient → block.
/// - If product_category is not on the restricted list and the recipient is a
///   registered merchant → allow.
/// - If effective_from is in the future → allow (not yet active).
/// - If merchant_tier > max_allowed_tier → block.
pub fn evaluate(
    ctx: &TransferContext,
    restrictions: &[RestrictedCategory],
) -> HardRestrictionOutcome {
    if !ctx.funds_origin.is_government_transfer() {
        return HardRestrictionOutcome::Allowed;
    }
    // Expired rows are excluded by the repository. Never treat an inactive
    // or future example as grounds for rejecting an unregistered recipient.
    if !restrictions
        .iter()
        .any(|r| r.is_active && r.effective_from <= ctx.today)
    {
        return HardRestrictionOutcome::Allowed;
    }
    let Some(category) = ctx.product_category.as_deref() else {
        return HardRestrictionOutcome::Blocked {
            reason: format!(
                "{} funds require a registered merchant category while configured restrictions are active",
                ctx.funds_origin.as_str()
            ),
        };
    };

    // Government-origin P2P is not category-verifiable, even when the sender
    // supplies a category string. Without this fail-closed rule, salary/UBI
    // funds can be laundered through a cooperating peer and spent as "personal"
    // funds on the next hop.
    if ctx.merchant_tier == 0 {
        return HardRestrictionOutcome::Blocked {
            reason: format!(
                "{} funds cannot be sent to an unregistered counterparty while configured restrictions are active",
                ctx.funds_origin.as_str()
            ),
        };
    }

    let hit = restrictions.iter().find(|r| {
        r.is_active && r.category.eq_ignore_ascii_case(category) && r.effective_from <= ctx.today
    });
    let Some(rule) = hit else {
        return HardRestrictionOutcome::Allowed;
    };

    if ctx.merchant_tier > rule.max_allowed_tier {
        HardRestrictionOutcome::Blocked {
            reason: format!(
                "{} funds cannot be spent in category '{}' at Tier {} merchants \
                 (max allowed Tier {}, reference status {})",
                ctx.funds_origin.as_str(),
                rule.category,
                ctx.merchant_tier,
                rule.max_allowed_tier,
                restriction_reference_status(rule.cbi_circular_ref.as_deref())
            ),
        }
    } else {
        HardRestrictionOutcome::Allowed
    }
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;
    use chrono::NaiveDate;

    fn rules() -> Vec<RestrictedCategory> {
        vec![RestrictedCategory {
            category: "food".into(),
            effective_from: NaiveDate::from_ymd_opt(2026, 10, 1).unwrap(),
            max_allowed_tier: 2,
            cbi_circular_ref: Some("CBI-2026-Q4-001".into()),
            is_active: true,
            notes: None,
        }]
    }

    fn ctx(
        origin: FundsOrigin,
        cat: Option<&str>,
        tier: u8,
        d: (i32, u32, u32),
    ) -> TransferContext {
        TransferContext {
            funds_origin: origin,
            product_category: cat.map(|s| s.to_string()),
            merchant_tier: tier,
            today: NaiveDate::from_ymd_opt(d.0, d.1, d.2).unwrap(),
        }
    }

    #[test]
    fn only_active_current_rules_restrict_unregistered_recipients() {
        let mut controls = rules();
        let mut c = ctx(FundsOrigin::Pension, None, 0, (2026, 9, 30));
        assert!(evaluate(&c, &controls).is_allowed());
        c.today = NaiveDate::from_ymd_opt(2027, 1, 1).unwrap();
        controls[0].is_active = false;
        assert!(evaluate(&c, &controls).is_allowed());
        controls[0].is_active = true;
        assert!(!evaluate(&c, &controls).is_allowed());
    }

    #[test]
    fn an_active_configured_rule_is_enforced_without_asserting_regulatory_authority() {
        let c = ctx(FundsOrigin::Salary, Some("food"), 4, (2027, 1, 1));
        let mut controls = rules();
        for (reference, status) in [
            (Some("CBI-2026-Q4-001"), "illustrative_unverified"),
            (Some("operator record"), "not_checked"),
            (None, "not_provided"),
        ] {
            controls[0].cbi_circular_ref = reference.map(str::to_owned);
            let HardRestrictionOutcome::Blocked { reason } = evaluate(&c, &controls) else {
                panic!("active rule ignored");
            };
            assert!(reason.contains(status));
            assert!(!reason.contains("per CBI"));
        }
    }

    #[test]
    fn personal_funds_always_allowed() {
        let c = ctx(FundsOrigin::Personal, Some("food"), 4, (2026, 12, 1));
        assert_eq!(evaluate(&c, &rules()), HardRestrictionOutcome::Allowed);
    }

    #[test]
    fn gov_funds_tier_1_always_allowed() {
        let c = ctx(FundsOrigin::Salary, Some("food"), 1, (2026, 12, 1));
        assert_eq!(evaluate(&c, &rules()), HardRestrictionOutcome::Allowed);
    }

    #[test]
    fn gov_funds_tier_2_allowed_food() {
        let c = ctx(FundsOrigin::Ubi, Some("food"), 2, (2026, 12, 1));
        assert_eq!(evaluate(&c, &rules()), HardRestrictionOutcome::Allowed);
    }

    #[test]
    fn gov_funds_tier_3_blocked_for_food() {
        let c = ctx(FundsOrigin::Salary, Some("food"), 3, (2026, 12, 1));
        assert!(matches!(
            evaluate(&c, &rules()),
            HardRestrictionOutcome::Blocked { .. }
        ));
    }

    #[test]
    fn gov_funds_tier_4_blocked_for_food() {
        let c = ctx(FundsOrigin::Pension, Some("food"), 4, (2026, 12, 1));
        assert!(matches!(
            evaluate(&c, &rules()),
            HardRestrictionOutcome::Blocked { .. }
        ));
    }

    #[test]
    fn before_effective_date_allowed() {
        let c = ctx(FundsOrigin::Salary, Some("food"), 4, (2026, 9, 30));
        assert_eq!(evaluate(&c, &rules()), HardRestrictionOutcome::Allowed);
    }

    #[test]
    fn unrestricted_category_allowed() {
        let c = ctx(FundsOrigin::Salary, Some("electronics"), 4, (2026, 12, 1));
        assert_eq!(evaluate(&c, &rules()), HardRestrictionOutcome::Allowed);
    }

    #[test]
    fn unknown_category_blocks_government_transfer_when_rules_are_active() {
        let c = ctx(FundsOrigin::Salary, None, 4, (2026, 12, 1));
        assert!(matches!(
            evaluate(&c, &rules()),
            HardRestrictionOutcome::Blocked { .. }
        ));
    }

    #[test]
    fn unknown_category_allowed_when_no_rules_are_active() {
        let c = ctx(FundsOrigin::Salary, None, 4, (2026, 12, 1));
        assert_eq!(evaluate(&c, &[]), HardRestrictionOutcome::Allowed);
    }

    #[test]
    fn gov_funds_p2p_blocked_even_with_unrestricted_declared_category() {
        let c = ctx(FundsOrigin::Salary, Some("electronics"), 0, (2026, 12, 1));
        assert!(matches!(
            evaluate(&c, &rules()),
            HardRestrictionOutcome::Blocked { .. }
        ));
    }

    #[test]
    fn case_insensitive_category_match() {
        let c = ctx(FundsOrigin::Salary, Some("FOOD"), 3, (2026, 12, 1));
        assert!(matches!(
            evaluate(&c, &rules()),
            HardRestrictionOutcome::Blocked { .. }
        ));
    }
}
