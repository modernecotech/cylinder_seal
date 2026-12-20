//! Physical counterpart of current domestic orders. Calculate the specified rights
//! nationally. The old statement labels are only a disaggregation for comparison.
//! No person is sampled and these labels never set income, prices or production.
use crate::{
    engine::{Country, Ledger, Month},
    residents::{Delivery, N},
};
use anyhow::{Result, ensure};
use serde::Serialize;

pub const LABELS: [&str; 4] = [
    "Lower income",
    "Other households",
    "Higher income",
    "Care or disability example",
];

#[derive(Serialize)]
pub struct Statement {
    pub year: u32,
    pub month: u32,
    pub group: &'static str,
    pub people: f64,
    pub category: String,
    pub unit: String,
    pub required_units: f64,
    pub national_offer_m_units: Option<f64>,
    pub unit_iqd: f64,
    pub current_order_iqd: f64,
    pub local_units: f64,
    pub short_units: f64,
    pub household_access: &'static str,
}

// The original reporting schedule transfers eligibility out of "other" first.
// If the scenario extends eligibility further, keep the original ratio between
// the remaining two labels. No reporting split can limit eligibility.
pub(crate) fn distribution([low, other, high]: [f64; 3], eligible: f64) -> [f64; 4] {
    let remaining = if eligible > other {
        (1. - eligible) / (low + high)
    } else {
        1.
    };
    [
        low * remaining,
        (other - eligible).max(0.),
        high * remaining,
        eligible,
    ]
}

pub fn post(
    country: &Country,
    m: &Month,
    lines: &[Delivery; N],
    rows: &mut Vec<Statement>,
) -> usize {
    let basket = &country.inputs.basket;
    let e = &country.grid.economy;
    let weights = distribution(
        country.inputs.fiscal.reporting_shares,
        e.care_supplement_share,
    );
    let people_m = lines[0].people_m;
    let total = lines.iter().map(|d| d.protected_due_m).sum::<f64>() * m.rate / people_m;
    let base = (total - e.care_supplement_share * e.care_cost_iqd).max(0.);
    let mut missing = 0;
    for (j, d) in lines.iter().enumerate() {
        let Some(required_units) = d.required_units else {
            continue;
        };
        let unit_iqd = basket.terms(e, m.year, j).1 * m.rate * m.retail_price;
        let invoice_iqd = d.domestic_m * m.rate * m.retail_price / people_m;
        for (index, share) in weights.iter().enumerate() {
            if *share == 0. {
                continue;
            }
            let entitlement = if index == 3 {
                base + e.care_cost_iqd
            } else {
                base
            };
            let current_order_iqd = if total > 0. {
                invoice_iqd * entitlement / total
            } else {
                0.
            };
            let local_units = current_order_iqd / unit_iqd;
            let short_units = (required_units - local_units).max(0.);
            missing += usize::from(short_units > 1e-6);
            rows.push(Statement {
                year: m.year,
                month: m.month,
                group: LABELS[index],
                people: crate::residents::population(
                    &country.inputs.fiscal,
                    m.year,
                    country.inputs.pop[(m.year - 2026) as usize].total,
                ) * share,
                category: d.category.clone(),
                unit: basket.units[j].clone(),
                required_units,
                // No independently metered quantity offer in the public input catalogue.
                national_offer_m_units: None,
                unit_iqd,
                current_order_iqd,
                local_units,
                short_units,
                household_access: "unknown",
            });
        }
    }
    missing
}

pub fn audit(country: &Country, book: &Ledger) -> Result<()> {
    let e = &country.grid.economy;
    let weights = distribution(
        country.inputs.fiscal.reporting_shares,
        e.care_supplement_share,
    );
    let eq = |a: f64, b: f64| (a - b).abs() <= 1e-6 + 1e-12 * b.abs();
    let mut entries = book.necessities.iter();
    for (i, m) in book.months.iter().enumerate() {
        let mut missing = 0;
        let people = book.provision[i].people;
        let mut total = 0.;
        for (j, d) in book.deliveries[i * N..(i + 1) * N].iter().enumerate() {
            total += d.domestic_m * m.retail_price;
            let Some(required) = d.required_units else {
                continue;
            };
            let mut assigned = 0.;
            let mut paid = 0.;
            let mut quantity = 0.;
            for (index, share) in weights.iter().enumerate() {
                if *share == 0. {
                    continue;
                }
                let r = entries
                    .next()
                    .ok_or_else(|| anyhow::anyhow!("missing national order"))?;
                assigned += r.people;
                paid += r.current_order_iqd * r.people / 1e6;
                quantity += r.local_units * r.people / people;
                missing += usize::from(r.short_units > 1e-6);
                ensure!(
                    (r.year, r.month) == (m.year, m.month)
                        && r.category == d.category
                        && r.group == LABELS[index]
                        && eq(r.people, people * share)
                        && r.unit == country.inputs.basket.units[j]
                        && eq(r.required_units, required)
                        && r.local_units >= 0.
                        && r.unit_iqd > 0.
                        && eq(
                            r.unit_iqd,
                            country
                                .inputs
                                .basket
                                .terms(&country.grid.economy, m.year, j)
                                .1
                                * m.retail_price
                                * m.rate
                        )
                        && eq(r.short_units, (required - r.local_units).max(0.))
                        && eq(r.local_units * r.unit_iqd, r.current_order_iqd)
                        && r.household_access == "unknown"
                        && r.national_offer_m_units.is_none(),
                    "invalid protected delivery {}-{} {}",
                    m.year,
                    m.month,
                    d.category
                );
            }
            ensure!(
                eq(assigned, people)
                    && eq(paid, d.domestic_m * m.retail_price * m.rate)
                    && d.domestic_units.is_some_and(|n| eq(quantity, n)),
                "protected delivery allocated incorrectly {}-{} {}",
                m.year,
                m.month,
                d.category
            );
        }
        ensure!(
            eq(total, m.current_issue_m) && missing == book.provision[i].missing_goods,
            "unmatched current order {}-{}",
            m.year,
            m.month
        );
    }
    ensure!(entries.next().is_none(), "surplus protected deliveries");
    Ok(())
}
