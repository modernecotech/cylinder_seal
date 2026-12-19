//! Foreign grants and amortising loans for the additional grid tender.
//! Constant USD millions. Only a commissioned award draws committed credit.
use crate::engine::Ledger;
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq)]
#[serde(default, deny_unknown_fields)]
pub struct Terms {
    pub request_m: f64,
    pub grant_share: f64,
    pub grant_line_m: f64,
    pub loan_line_m: f64,
    pub interest: f64,
    pub years: u16,
    pub inflation: f64,
    pub depreciation: f64,
}
impl Default for Terms {
    fn default() -> Self {
        Self {
            request_m: 0.,
            grant_share: 1.,
            grant_line_m: 0.,
            loan_line_m: 0.,
            interest: 0.03,
            years: 8,
            inflation: 0.03,
            depreciation: 0.03,
        }
    }
}
impl Terms {
    pub fn valid(self) -> bool {
        [
            self.request_m,
            self.grant_line_m,
            self.loan_line_m,
            self.interest,
        ]
        .into_iter()
        .all(|v| v.is_finite() && v >= 0.)
            && (0. ..=1.).contains(&self.grant_share)
            && self.years > 0
            && [self.inflation, self.depreciation]
                .into_iter()
                .all(|v| v.is_finite() && v > -1.)
            && ((1. + self.depreciation) / (1. + self.inflation))
                .powi(i32::from(self.years))
                .is_finite()
    }
}
#[derive(Default, Debug, Copy, Clone, Serialize, PartialEq)]
pub struct Payment {
    pub year: u32,
    pub infra_available_m: f64,
    pub infra_capital_m: f64,
    pub infra_grant_m: f64,
    pub infra_new_m: f64,
    pub infra_opening_m: f64,
    pub infra_revaluation_m: f64,
    pub infra_paid_m: f64,
    pub infra_interest_m: f64,
    pub infra_closing_m: f64,
    pub infra_unused_grant_m: f64,
    pub infra_unused_loan_m: f64,
}
impl Payment {
    pub fn service(&self) -> f64 {
        self.infra_paid_m + self.infra_interest_m
    }
}
pub struct Facility {
    terms: Terms,
    loans: Vec<(f64, u16)>,
}
impl Facility {
    pub fn new(terms: Terms) -> Self {
        Self {
            terms,
            loans: vec![],
        }
    }
    pub fn quote(&self) -> f64 {
        let t = self.terms;
        let mut value = t.request_m;
        if t.grant_share > 0. {
            value = value.min(t.grant_line_m / t.grant_share);
        }
        if t.grant_share < 1. {
            value = value.min(t.loan_line_m / (1. - t.grant_share));
        }
        value
    }
    pub fn settle(&mut self, year: u32, spent: f64) -> Payment {
        let offer = self.quote();
        debug_assert!((0. ..=offer).contains(&spent));
        let t = &mut self.terms;
        let grant = spent * t.grant_share;
        let loan = spent - grant;
        let mut p = Payment {
            year,
            infra_available_m: offer,
            infra_capital_m: spent,
            infra_grant_m: grant,
            infra_new_m: loan,
            ..Default::default()
        };
        let factor = (1. + t.depreciation) / (1. + t.inflation);
        self.loans.retain_mut(|(balance, remaining)| {
            p.infra_opening_m += *balance;
            p.infra_revaluation_m += *balance * (factor - 1.);
            *balance *= factor;
            let paid = *balance / f64::from(*remaining);
            p.infra_paid_m += paid;
            p.infra_interest_m += *balance * t.interest;
            *balance -= paid;
            *remaining -= 1;
            *remaining != 0
        });
        if loan > 0. {
            self.loans.push((loan, t.years));
        }
        t.grant_line_m = (t.grant_line_m - grant).max(0.);
        t.loan_line_m = (t.loan_line_m - loan).max(0.);
        p.infra_unused_grant_m = t.grant_line_m;
        p.infra_unused_loan_m = t.loan_line_m;
        p.infra_closing_m = self.loans.iter().map(|v| v.0).sum();
        p
    }
    pub fn runoff(mut self, mut year: u32) -> Vec<Payment> {
        self.terms.request_m = 0.;
        let mut rows = Vec::new();
        while !self.loans.is_empty() {
            year += 1;
            rows.push(self.settle(year, 0.));
        }
        rows
    }
}
pub fn audit(b: &Ledger, t: Terms) -> Result<()> {
    let mut f = Facility::new(t);
    let mut debt = 0.;
    let eq = |x: f64, y: f64| (x - y).abs() < 1e-7 + 1e-12 * y.abs();
    for (i, r) in b.project_funding.iter().enumerate() {
        let a = b
            .applications
            .iter()
            .filter(|v| v.year == r.year)
            .collect::<Vec<_>>();
        let spent = a.iter().map(|v| v.infrastructure_m).sum::<f64>();
        ensure!(
            spent <= f.quote() + 1e-8
                && a.iter().all(|v| v.infrastructure_m >= 0.
                    && v.infrastructure_m <= v.capital_m + 1e-8
                    && (v.id == "grid" || v.infrastructure_m == 0.)),
            "unfunded grid tender {}",
            r.year
        );
        let p = f.settle(r.year, spent);
        ensure!(
            eq(r.infra_opening_m, debt)
                && eq(
                    r.infra_opening_m + r.infra_revaluation_m + r.infra_new_m - r.infra_paid_m,
                    r.infra_closing_m
                )
                && eq(r.infra_capital_m, spent)
                && eq(r.infra_closing_m, p.infra_closing_m)
                && eq(r.infra_available_m, p.infra_available_m)
                && eq(r.infra_unused_loan_m, p.infra_unused_loan_m)
                && eq(r.infra_unused_grant_m, p.infra_unused_grant_m)
                && eq(r.infra_revaluation_m, p.infra_revaluation_m)
                && b.months[i * 12..(i + 1) * 12].iter().all(|m| [
                    (m.grid_loan_m, p.infra_new_m, r.infra_new_m),
                    (m.grid_grant_m, p.infra_grant_m, r.infra_grant_m),
                    (m.grid_interest_m, p.infra_interest_m, r.infra_interest_m),
                    (m.grid_principal_m, p.infra_paid_m, r.infra_paid_m)
                ]
                .iter()
                .all(|&(month, calc, annual)| eq(12. * month, calc) && eq(annual, calc))),
            "grid funding or payment mismatch {}",
            r.year
        );
        debt = r.infra_closing_m;
    }
    ensure!(
        f.runoff(b.years.last().unwrap().year) == b.grid_runoff,
        "grid runoff mismatch"
    );
    Ok(())
}
