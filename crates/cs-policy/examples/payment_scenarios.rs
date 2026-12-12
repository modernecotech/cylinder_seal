//! Offline sensitivity to industrial payment rules. Each row represents a
//! separate group of 100 intended salary-funded payments, not a forecast.

use chrono::NaiveDate;
use cs_core::producer::FundsOrigin;
use cs_policy::{MerchantRecord, PaymentScenario, TransferContext};
use uuid::Uuid;

const SALARY: i64 = 10_000_000;
const AMOUNT: i64 = 6_000_000;
const POLICIES: [PaymentScenario; 4] = [
    PaymentScenario::Ordinary,
    PaymentScenario::LegacyMerchantTiers,
    PaymentScenario::IllustrativeRestrictions,
    PaymentScenario::LegacyCombined,
];

struct Purchase {
    purpose: &'static str,
    category: &'static str,
    content: Option<u8>,
    essential: bool,
}

const PURCHASES: [Purchase; 6] = [
    Purchase {
        purpose: "family_help",
        category: "",
        content: None,
        essential: false,
    },
    Purchase {
        purpose: "informal_repair",
        category: "repairs",
        content: None,
        essential: false,
    },
    Purchase {
        purpose: "essential_food_import",
        category: "food",
        content: Some(0),
        essential: true,
    },
    Purchase {
        purpose: "imported_medicine",
        category: "medicine",
        content: Some(0),
        essential: true,
    },
    Purchase {
        purpose: "food_49",
        category: "food",
        content: Some(49),
        essential: false,
    },
    Purchase {
        purpose: "food_50",
        category: "food",
        content: Some(50),
        essential: false,
    },
];

#[derive(Debug)]
struct Outcome {
    fee: i64,
    cap: Option<u32>,
    reason: &'static str,
    digital: u32,
    other: u32,
    unmet: u32,
}

fn compare(policy: PaymentScenario, purchase: &Purchase, fee_exit: u32, fallback: u32) -> Outcome {
    let merchant = purchase.content.map(|pct| MerchantRecord {
        merchant_id: Uuid::nil(),
        display_name: purchase.purpose.into(),
        iraqi_content_pct: pct,
        category: purchase.category.into(),
        public_key: vec![0; 32],
        essential_exempt: purchase.essential,
        business_user_id: None,
    });
    let quote = policy.quote(merchant.as_ref(), AMOUNT);
    let context = TransferContext {
        funds_origin: FundsOrigin::Salary,
        product_category: merchant.as_ref().map(|m| m.category.clone()),
        merchant_tier: if merchant.is_some() {
            quote.tier.code()
        } else {
            0
        },
        today: NaiveDate::from_ymd_opt(2027, 1, 1).unwrap(),
    };
    // No prior purchases in the band. Apply a possible cap to principal only.
    let (reason, digital) = if !policy.illustrative_gate(&context).is_allowed() {
        ("restriction", 0)
    } else if quote
        .salary_cap_bps
        .is_some_and(|cap| AMOUNT > SALARY * i64::from(cap) / 10_000)
    {
        ("salary_cap", 0)
    } else if quote.fee_micro_owc > 0 {
        ("fee", 100 - fee_exit)
    } else {
        ("ordinary", 100)
    };
    let other = (100 - digital) * fallback / 100;
    Outcome {
        fee: quote.fee_micro_owc,
        cap: quote.salary_cap_bps,
        reason,
        digital,
        other,
        unmet: 100 - digital - other,
    }
}

fn main() -> Result<(), &'static str> {
    let mut args = std::env::args().skip(1);
    let percent = |arg: String| {
        arg.parse::<u32>()
            .ok()
            .filter(|v| *v <= 100)
            .ok_or("expected a percentage from 0 to 100")
    };
    let fee_exit = percent(args.next().unwrap_or_else(|| "20".into()))?;
    let fallback = percent(args.next().unwrap_or_else(|| "75".into()))?;
    if args.next().is_some() {
        return Err("usage: payment_scenarios [fee_exit_percent] [fallback_percent]");
    }
    println!("scenario,purpose,fee_exit_pct,fallback_pct,quoted_fee_micro_owc,cap_bps,condition,digital,other_means,unmet");
    for policy in POLICIES {
        for purchase in &PURCHASES {
            let r = compare(policy, purchase, fee_exit, fallback);
            let cap = r.cap.map(|v| v.to_string()).unwrap_or_default();
            println!(
                "{policy:?},{},{fee_exit},{fallback},{},{cap},{},{},{},{}",
                purchase.purpose, r.fee, r.reason, r.digital, r.other, r.unmet
            );
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn no_added_barrier_on_the_ordinary_path() {
        for p in &PURCHASES {
            let r = compare(PaymentScenario::default(), p, 100, 0);
            assert_eq!((r.fee, r.cap, r.digital, r.unmet), (0, None, 100, 0));
        }
    }

    #[test]
    fn legacy_cliff_can_reverse_the_effect_of_a_lower_fee() {
        let low = compare(PaymentScenario::LegacyMerchantTiers, &PURCHASES[4], 20, 75);
        let high = compare(PaymentScenario::LegacyMerchantTiers, &PURCHASES[5], 20, 75);
        assert_eq!((low.digital, low.other, low.unmet), (80, 15, 5));
        assert_eq!((high.digital, high.other, high.unmet), (0, 75, 25));
        assert!(low.fee > high.fee);
        assert_eq!(high.reason, "salary_cap");
    }

    #[test]
    fn essential_exemption_covers_only_the_cap() {
        let r = compare(PaymentScenario::LegacyCombined, &PURCHASES[2], 0, 0);
        assert_eq!((r.reason, r.cap, r.unmet), ("restriction", None, 100));
        let medicine = compare(PaymentScenario::LegacyCombined, &PURCHASES[3], 100, 100);
        assert_eq!(
            (medicine.reason, medicine.digital, medicine.other),
            ("fee", 0, 100)
        );
    }

    #[test]
    fn outcomes_partition_intended_payments() {
        for p in POLICIES {
            for c in &PURCHASES {
                for a in [0, 1, 37, 99, 100] {
                    for b in [0, 17, 100] {
                        let r = compare(p, c, a, b);
                        assert_eq!(r.digital + r.other + r.unmet, 100);
                    }
                }
            }
        }
    }
}
