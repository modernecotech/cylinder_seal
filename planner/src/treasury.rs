//! Domestic public accounts. All flows and opening stocks are USD millions
//! equivalent. Fiscal oil allocation is a claim on the exporter, never a
//! second FX inflow. The foreign equipment credit line is settled separately.
use crate::{engine::Ledger, inputs::Economy};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Deserialize)]
struct Anchors {
    census: Census,
    household: Household,
    imf: Imf,
}
#[derive(Deserialize)]
struct Census {
    people: f64,
    ages: [f64; 3],
}
#[derive(Deserialize)]
struct Household {
    monthly_spending_iqd_person: f64,
    participation: f64,
    water_connection: f64,
    grid_connection: f64,
    unemployment: f64,
}
#[derive(Deserialize)]
struct Imf {
    iqd_per_usd: f64,
    debt_bn: f64,
    bank_claims_other_iqd_bn: f64,
    central_iqd_trillion: Spending,
}
#[derive(Deserialize)]
struct Spending {
    interest: f64,
    salary: f64,
    pensions: f64,
    transfers: f64,
    services: f64,
}
#[derive(Deserialize)]
struct Policy {
    #[serde(rename = "cohorts")]
    reported: std::collections::BTreeMap<String, [f64; 6]>,
    household_savings_m: f64,
    bank_opening_m: f64,
    bank_inflow_m: f64,
    cash_buffer_m: f64,
    bank_net_limit_m: Option<f64>,
    annual_bank_loss: f64,
    wage_usd_y: f64,
}

pub struct Terms {
    pub reporting_shares: [f64; 3],
    pub wage_weights: [f64; 4],
    pub cost_weights: [f64; 4],
    pub service_weights: [f64; 4],
    pub jobs_m: f64,
    pub participation: f64,
    pub spending_usd: f64,
    pub savings: f64,
    pub wage: f64,
    pub salary: f64,
    pub pensions: f64,
    pub transfers: f64,
    pub connection: f64,
    pub child_share: f64,
    pub older_share: f64,
    pub census: f64,
    pub services: f64,
    pub opening_credit_m: f64,
    opening_debt: f64,
    rate: f64,
    buffer: f64,
    bank: f64,
    funding: f64,
    loss: f64,
    monthly_limit: Option<f64>,
}
impl Terms {
    pub fn read(root: &Path) -> Result<Self> {
        let a: Anchors = serde_json::from_slice(&crate::data::read(root.join("anchors.json"))?)?;
        let p: Policy = serde_json::from_slice(&crate::data::read(root.join("policy.json"))?)?;

        let mut wage_weights = [0.; 4];
        for (i, name) in crate::necessities::LABELS.into_iter().enumerate() {
            wage_weights[i] = p
                .reported
                .get(name)
                .ok_or_else(|| anyhow::anyhow!("missing reporting share for {name}"))?[1];
            ensure!(wage_weights[i] > 0., "invalid earnings share");
        }
        let mut reporting_shares = [0.; 3];
        for (weight, name) in reporting_shares.iter_mut().zip(crate::necessities::LABELS) {
            *weight = p
                .reported
                .get(name)
                .ok_or_else(|| anyhow::anyhow!("missing household statement {name}"))?[0];
        }
        ensure!(
            reporting_shares.iter().all(|s| *s >= 0.)
                && (reporting_shares.iter().sum::<f64>() - 1.).abs() < 1e-9,
            "invalid national reporting shares"
        );
        let g = a.imf.central_iqd_trillion;
        let fx = a.imf.iqd_per_usd;
        let monthly = 1e6 / fx / 12.;
        let debt = a.imf.debt_bn * 1000.;
        ensure!(
            fx > 0.
                && debt > 0.
                && a.census.people > 0.
                && p.wage_usd_y > 0.
                && [
                    p.household_savings_m,
                    p.bank_opening_m,
                    p.bank_inflow_m,
                    p.cash_buffer_m,
                    p.bank_net_limit_m.unwrap_or_default(),
                    a.imf.bank_claims_other_iqd_bn,
                    g.salary,
                    g.pensions,
                    g.transfers,
                    g.interest,
                    g.services
                ]
                .iter()
                .all(|v| *v >= 0.)
                && (0.0..=1.).contains(&p.annual_bank_loss)
                && (0.0..=1.).contains(&a.household.water_connection)
                && (0.0..=1.).contains(&a.household.grid_connection),
            "invalid national public accounts"
        );
        Ok(Self {
            reporting_shares,
            wage_weights,
            cost_weights: crate::necessities::LABELS.map(|g| p.reported[g][2]),
            service_weights: crate::necessities::LABELS.map(|g| p.reported[g][3]),
            participation: a.household.participation,
            jobs_m: (a.census.ages[1] + a.census.ages[2])
                * a.household.participation
                * (1. - a.household.unemployment)
                / 1e6,
            spending_usd: a.household.monthly_spending_iqd_person * 12. / fx,
            savings: p.household_savings_m,
            wage: p.wage_usd_y,
            salary: g.salary * monthly,
            pensions: g.pensions * monthly,
            transfers: g.transfers * monthly,
            census: a.census.people,
            services: g.services * monthly,
            opening_credit_m: a.imf.bank_claims_other_iqd_bn * 1000. / fx,
            connection: a
                .household
                .water_connection
                .min(a.household.grid_connection),
            child_share: a.census.ages[0] / a.census.people,
            older_share: a.census.ages[2] / a.census.people,
            opening_debt: debt,
            rate: g.interest * 1e6 / fx / debt,
            buffer: p.cash_buffer_m,
            bank: p.bank_opening_m,
            funding: p.bank_inflow_m,
            loss: a.imf.bank_claims_other_iqd_bn * 1000. / fx * p.annual_bank_loss / 12.,
            monthly_limit: p.bank_net_limit_m.map(|x| x / 12.),
        })
    }
    pub fn service_order(&self, people: f64) -> f64 {
        self.services * (people / self.census).max(1.)
    }
    pub fn open(&self) -> State {
        State {
            debt: self.opening_debt,
            bank: self.bank,
            buffer: self.buffer,
            ..Default::default()
        }
    }
}

#[derive(Default)]
pub struct State {
    debt: f64,
    bank: f64,
    buffer: f64,
    arrears: [f64; 5],
    oil_due: f64,
    secured: f64,
}

#[derive(Default)]
pub struct Budget {
    pub year: u32,
    pub month: u32,
    pub crude_m: f64,
    pub net_exports_m: f64,
    pub upkeep_m: f64,
    pub tax_due_m: f64,
    pub programme_tax_m: f64,
    pub salary_m: f64,
    pub services_m: f64,
    pub redeemable_m: f64,
    pub commitments_m: f64,
    pub new_credit_m: f64,
    pub repaid_credit_m: f64,
    pub impairment_m: f64,
}

#[derive(Serialize, Debug)]
pub struct Statement {
    pub year: u32,
    pub month: u32,
    pub opening_debt_m: f64,
    pub bank_open_m: f64,
    pub opening_contingency_m: f64,
    pub opening_arrears_m: f64,
    pub opening_oil_due_m: f64,
    pub crude_m: f64,
    pub oil_cost_m: f64,
    pub oil_allocated_m: f64,
    pub oil_retained_m: f64,
    pub oil_m: f64,
    pub oil_due_m: f64,
    pub receipt_draw_m: f64,
    pub receipt_repaid_m: f64,
    pub export_tax_m: f64,
    pub other_tax_m: f64,
    pub tax_m: f64,
    pub revenue_m: f64,
    pub obligations_m: f64,
    pub financing_m: f64,
    pub commitments_m: f64,
    pub retirement_room_m: f64,
    pub public_retired_m: f64,
    pub interest_m: f64,
    pub services_m: f64,
    pub pensions_m: f64,
    pub transfers_m: f64,
    pub salary_m: f64,
    pub salary_gap_m: f64,
    pub service_gap_m: f64,
    pub prior_support_m: f64,
    pub prior_interest_m: f64,
    pub prior_pensions_m: f64,
    pub prior_transfers_m: f64,
    pub salary_catchup_m: f64,
    pub old_services_settled_m: f64,
    pub interest_arrears_m: f64,
    pub service_arrears_m: f64,
    pub pension_arrears_m: f64,
    pub transfer_arrears_m: f64,
    pub salary_arrears_m: f64,
    pub arrears_paid_m: f64,
    pub arrears_m: f64,
    pub bank_funding_m: f64,
    pub bank_loss_m: f64,
    pub new_credit_m: f64,
    pub repaid_credit_m: f64,
    pub bank_cash_m: f64,
    pub contingency_draw_m: f64,
    pub contingency_deposit_m: f64,
    pub contingency_m: f64,
    pub gross_borrowing_m: f64,
    pub principal_m: f64,
    pub debt_m: f64,
}
impl Statement {
    pub fn household_m(&self) -> f64 {
        self.salary_m + self.pensions_m + self.transfers_m + self.prior_support_m
    }
}
impl State {
    pub fn bank_cash(&self) -> f64 {
        self.bank
    }
    pub fn authority(&self, t: &Terms, receipts: f64, service: f64) -> (f64, f64) {
        let arrears = self.arrears.iter().sum::<f64>();
        let continuing = t.salary + t.transfers + t.pensions + t.services.max(service);
        (
            (receipts - 12. * continuing - self.debt * t.rate - arrears).max(0.),
            arrears,
        )
    }
    /// Additional service invoices require receipts after existing commitments.
    pub fn uncommitted(&self, t: &Terms, e: &Economy, b: &Budget) -> f64 {
        let oil = if e.remittance_lag {
            self.oil_due
        } else {
            b.crude_m * 0.92 * e.oil_share
        };
        let tax =
            b.tax_due_m + b.programme_tax_m + (b.net_exports_m - b.upkeep_m).max(0.) * e.export_tax;
        (oil + tax
            - self.debt * t.rate / 12.
            - b.services_m
            - t.pensions
            - t.transfers
            - b.salary_m
            - b.commitments_m
            - self.arrears.iter().sum::<f64>()
            - self.secured)
            .max(0.)
    }
    pub fn settle(&mut self, t: &Terms, e: &Economy, b: Budget) -> Statement {
        let allocated = b.crude_m * 0.92 * e.oil_share;
        let oil = if e.remittance_lag {
            self.oil_due
        } else {
            allocated
        };
        let levy = b.programme_tax_m + (b.net_exports_m - b.upkeep_m).max(0.) * e.export_tax;
        let tax = b.tax_due_m + levy;
        let revenue = oil + tax;
        let debt = self.debt;
        let buffer = self.buffer;
        let bank = self.bank;
        let old = self.arrears.iter().sum::<f64>();
        let secured_due = self.secured;
        let bills = [
            debt * t.rate / 12.,
            b.services_m,
            t.pensions,
            t.transfers,
            b.salary_m,
        ];
        let total = bills.iter().sum::<f64>();
        let room = (revenue - total - b.commitments_m - old - secured_due).max(0.);
        let retired = b.redeemable_m.max(0.).min(room);
        let obligations = total + b.commitments_m + retired;
        let gap = obligations - revenue;
        let losses = t.loss + b.impairment_m;
        let funds = bank + t.funding + b.repaid_credit_m - losses - b.new_credit_m;
        let liquid = (funds + secured_due).max(0.);
        // The annual regular facility is a source term. A bank cannot lend
        // funds it lacks, and a windfall cannot retire more than outstanding.
        let ordinary = t
            .monthly_limit
            .unwrap_or(liquid)
            .min(liquid)
            .min((secured_due - debt).max(gap + old + secured_due));
        let opening_oil = self.oil_due;
        self.oil_due += allocated - oil;
        self.secured = if e.remittance_lag && e.receipt_bridge {
            (gap + old + secured_due - ordinary - buffer)
                .max(0.)
                .min(self.oil_due)
                .min((liquid - ordinary).max(0.))
        } else {
            0.
        };
        let net = ordinary + self.secured - secured_due;
        let due = (debt * 0.06 / 12.).max(-ordinary) + secured_due;
        let deposit = (net - gap - old).max(0.);
        let draw = buffer.min((gap + old - net).max(0.));
        let unpaid = (gap + old - net - draw).max(0.);
        self.bank = (funds - net).max(0.);
        self.debt = (debt + net).max(0.);
        self.buffer = buffer - draw + deposit;

        // Preserve the creditor for each missed bill. A repayment to a firm
        // or bank must never become a household transfer.
        let mut remaining = (total + old - unpaid).max(0.);
        let mut pay = |bill: f64| {
            let x = bill.min(remaining);
            remaining -= x;
            x
        };
        let paid = bills.map(&mut pay);
        let prior = self.arrears.map(pay);
        for i in 0..5 {
            self.arrears[i] = (self.arrears[i] - prior[i] + (bills[i] - paid[i])).max(0.);
        }
        Statement {
            year: b.year,
            month: b.month,
            opening_debt_m: debt,
            bank_open_m: bank,
            opening_contingency_m: buffer,
            opening_arrears_m: old,
            opening_oil_due_m: opening_oil,
            crude_m: b.crude_m,
            oil_cost_m: b.crude_m * 0.08,
            oil_allocated_m: allocated,
            oil_retained_m: b.crude_m * 0.92 - allocated,
            oil_m: oil,
            oil_due_m: self.oil_due,
            receipt_draw_m: self.secured,
            receipt_repaid_m: secured_due,
            export_tax_m: levy,
            other_tax_m: b.tax_due_m,
            tax_m: tax,
            revenue_m: revenue,
            obligations_m: obligations,
            financing_m: gap,
            commitments_m: b.commitments_m,
            retirement_room_m: room,
            public_retired_m: retired,
            interest_m: paid[0],
            services_m: paid[1],
            pensions_m: paid[2],
            transfers_m: paid[3],
            salary_m: paid[4],
            salary_gap_m: bills[4] - paid[4],
            service_gap_m: bills[1] - paid[1],
            prior_support_m: prior[2..].iter().sum(),
            prior_interest_m: prior[0],
            prior_pensions_m: prior[2],
            prior_transfers_m: prior[3],
            salary_catchup_m: prior[4],
            old_services_settled_m: prior[1],
            interest_arrears_m: self.arrears[0],
            service_arrears_m: self.arrears[1],
            pension_arrears_m: self.arrears[2],
            transfer_arrears_m: self.arrears[3],
            salary_arrears_m: self.arrears[4],
            arrears_m: self.arrears.iter().sum(),
            arrears_paid_m: prior.iter().sum(),
            bank_funding_m: t.funding,
            bank_loss_m: losses,
            new_credit_m: b.new_credit_m,
            repaid_credit_m: b.repaid_credit_m,
            bank_cash_m: self.bank,
            contingency_draw_m: draw,
            contingency_deposit_m: deposit,
            contingency_m: self.buffer,
            gross_borrowing_m: due + net,
            principal_m: due,
            debt_m: self.debt,
        }
    }
}

pub fn audit(t: &Terms, book: &Ledger) -> Result<()> {
    let eq = |x: f64, y: f64| (x - y).abs() < 1e-6 + 1e-12 * y.abs();
    let mut debt = t.opening_debt;
    let mut bank = t.bank;
    let mut buffer = t.buffer;
    let (mut oil, mut secured, mut arrears, mut wallet) = (0., 0., 0., t.savings);
    let n = book.months.len();
    ensure!(
        [book.treasury.len(), book.foreign.len(), book.benefits.len()]
            .iter()
            .all(|v| *v == n),
        "missing fiscal counterparties"
    );
    for (i, x) in book.treasury.iter().enumerate() {
        let m = &book.months[i];
        let f = &book.foreign[i];
        let net = x.gross_borrowing_m - x.principal_m;
        let spending = x.interest_m + x.services_m + x.household_m() - x.prior_support_m
            + x.arrears_paid_m
            + x.public_retired_m
            + x.commitments_m;
        ensure!(
            (x.year, x.month) == (m.year, m.month)
                && eq(oil, x.opening_oil_due_m)
                && eq(secured, x.receipt_repaid_m)
                && eq(x.crude_m, f.crude_m)
                && eq(x.oil_cost_m, f.oil_cost_m)
                && eq(
                    x.crude_m,
                    x.oil_cost_m + x.oil_allocated_m + x.oil_retained_m
                )
                && eq(oil + x.oil_allocated_m, x.oil_due_m + x.oil_m)
                && x.receipt_draw_m <= x.oil_due_m + 1e-6
                && secured <= x.oil_m + 1e-6
                && eq(bank, x.bank_open_m)
                && eq(debt, x.opening_debt_m)
                && eq(arrears, x.opening_arrears_m)
                && eq(buffer, x.opening_contingency_m)
                && eq(x.debt_m, debt + net)
                && eq(
                    bank + x.bank_funding_m + x.repaid_credit_m,
                    x.bank_cash_m + x.bank_loss_m + x.new_credit_m + net
                )
                && eq(
                    x.contingency_m,
                    buffer - x.contingency_draw_m + x.contingency_deposit_m
                )
                && eq(x.tax_m, x.export_tax_m + x.other_tax_m)
                && eq(x.revenue_m, x.oil_m + x.tax_m)
                && eq(
                    x.revenue_m + net + x.contingency_draw_m,
                    spending + x.contingency_deposit_m
                )
                && eq(x.obligations_m + arrears, spending + x.arrears_m)
                && eq(
                    x.arrears_m,
                    x.interest_arrears_m
                        + x.service_arrears_m
                        + x.pension_arrears_m
                        + x.transfer_arrears_m
                        + x.salary_arrears_m
                )
                && eq(x.public_retired_m, m.public_retired_m)
                && eq(
                    m.public_use_m,
                    x.salary_m
                        + x.services_m
                        + f.partnership_m
                        + m.contract_paid_m
                        + m.programme_training_m
                        + m.programme_overlap_m
                )
                && eq(
                    x.commitments_m,
                    m.programme_capital_m - m.grid_grant_m - m.grid_loan_m
                        + m.grid_interest_m
                        + m.grid_principal_m
                        + m.contract_paid_m
                        + m.programme_protection_m
                        + m.programme_training_m
                        + m.programme_overlap_m
                )
                && eq(m.opening_wallet_m, wallet)
                && eq(
                    m.savings_m,
                    wallet
                        + x.household_m()
                        + m.programme_protection_m
                        + m.programme_dividend_m
                        + m.common_dividend_m
                        + m.technology_return_m
                        + m.private_earnings_m
                        + book.benefits[i].paid_m
                        + m.resident_distribution_m
                        + m.personal_conversion_m
                        - m.wallet_local_m * m.retail_price
                        - m.wallet_imported_m * m.retail_price
                )
                && eq(m.savings_draw_m, (wallet - m.savings_m).max(0.)),
            "unreconciled bank, Treasury or household account at {}-{:02}",
            x.year,
            x.month
        );
        (debt, bank, buffer, oil, secured, arrears, wallet) = (
            x.debt_m,
            x.bank_cash_m,
            x.contingency_m,
            x.oil_due_m,
            x.receipt_draw_m,
            x.arrears_m,
            m.savings_m,
        );
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Deserialize)]
    struct National {
        year: u32,
        month: u32,
        crude_m: f64,
        tax_m: f64,
        salary_m: f64,
        services_m: f64,
        commitments_m: f64,
        new_credit_m: f64,
        repaid_credit_m: f64,
        bank_loss_m: f64,
        redeemable_m: f64,
        revenue_m: f64,
        obligations_m: f64,
        interest_m: f64,
        gross_borrowing_m: f64,
        principal_m: f64,
        bank_cash_m: f64,
        debt_m: f64,
        contingency_m: f64,
        arrears_m: f64,
        public_retired_m: f64,
    }

    #[test]
    fn public_finance_reprices_the_entire_national_calendar() {
        let t = Terms::read(Path::new("iraq")).unwrap();
        let mut state = t.open();
        let e = Economy::default();
        let mut reader = csv::Reader::from_path("tests/reference/treasury.csv").unwrap();
        let mut n = 0;
        for row in reader.deserialize() {
            let r: National = row.unwrap();
            assert_eq!((r.year, r.month), (2027 + n / 12, 1 + n % 12));
            // The tax bill, service invoices and bank's losses are exogenous
            // to this subtest. Carry the computed stocks through all 24 years.
            let b = Budget {
                year: r.year,
                month: r.month,
                crude_m: r.crude_m,
                tax_due_m: r.tax_m,
                salary_m: r.salary_m,
                services_m: r.services_m,
                commitments_m: r.commitments_m,
                new_credit_m: r.new_credit_m,
                repaid_credit_m: r.repaid_credit_m,
                impairment_m: r.bank_loss_m - t.loss,
                redeemable_m: r.redeemable_m,
                ..Default::default()
            };
            let x = state.settle(&t, &e, b);
            for (a, b) in [
                (x.revenue_m, r.revenue_m),
                (x.obligations_m, r.obligations_m),
                (x.interest_m, r.interest_m),
                (x.gross_borrowing_m, r.gross_borrowing_m),
                (x.principal_m, r.principal_m),
                (x.bank_cash_m, r.bank_cash_m),
                (x.debt_m, r.debt_m),
                (x.contingency_m, r.contingency_m),
                (x.arrears_m, r.arrears_m),
                (x.public_retired_m, r.public_retired_m),
            ] {
                assert!(
                    (a - b).abs() < 1e-6 + 1e-12 * b.abs(),
                    "{}-{}: {a} vs {b}",
                    r.year,
                    r.month
                );
            }
            n += 1;
        }
        assert_eq!(n, 288);
    }

    #[test]
    fn a_missed_salary_follows_the_household_and_cannot_fund_a_redemption() {
        let t = Terms::read(Path::new("iraq")).unwrap();
        let e = Economy::default();
        let mut state = t.open();
        let a = state.settle(
            &t,
            &e,
            Budget {
                salary_m: t.salary,
                services_m: t.services,
                redeemable_m: 1e5,
                ..Default::default()
            },
        );
        assert!(a.salary_gap_m > 0. && a.public_retired_m == 0.);
        let b = state.settle(
            &t,
            &e,
            Budget {
                salary_m: t.salary,
                services_m: t.services,
                tax_due_m: 2e4,
                ..Default::default()
            },
        );
        assert!((b.salary_catchup_m - a.salary_gap_m).abs() < 1e-7);
        assert!(
            (b.prior_support_m - a.salary_arrears_m - a.pension_arrears_m - a.transfer_arrears_m)
                .abs()
                < 1e-7
        );
        assert!(b.arrears_m < 1e-7);
        let c = state.settle(
            &t,
            &e,
            Budget {
                tax_due_m: 2e4,
                ..Default::default()
            },
        );
        assert!(c.prior_support_m < 1e-7);
    }
}
