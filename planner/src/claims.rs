//! Attribute late payments to their original creditors. These events split
//! actual arrears and repayments. They never credit a wallet a second time.
use crate::{
    engine::{Country, Ledger},
    necessities::{LABELS, distribution},
    residents::N,
};
use anyhow::{Context, Result, ensure};
use serde::Serialize;
use std::collections::VecDeque;

#[derive(Serialize)]
pub struct Event {
    pub year: u32,
    pub month: u32,
    pub due: String,
    pub group: &'static str,
    pub kind: &'static str,
    pub created_m: f64,
    pub paid_m: f64,
}
struct Bill {
    year: u32,
    month: u32,
    remaining: f64,
    shares: Vec<(&'static str, &'static str, f64)>,
}
#[derive(Default)]
struct Account {
    balance: f64,
    queue: VecDeque<Bill>,
}
impl Account {
    fn apply(
        &mut self,
        p: Period<'_>,
        mut payment: f64,
        created: f64,
        weights: &[(&'static str, [f64; 4])],
    ) -> Result<()> {
        ensure!(
            created >= -1e-6 && payment >= 0. && payment <= self.balance + 1e-6,
            "unmatched creditor payment"
        );
        while payment > 1e-9 {
            let bill = self
                .queue
                .front_mut()
                .context("repayment without outstanding claim")?;
            let amount = payment.min(bill.remaining);
            for &(group, kind, f) in &bill.shares {
                p.events.push(Event {
                    year: p.year,
                    month: p.month,
                    due: format!("{}-{:02}", bill.year, bill.month),
                    group,
                    kind,
                    created_m: 0.,
                    paid_m: amount * f,
                })
            }
            self.balance -= amount;
            bill.remaining -= amount;
            payment -= amount;
            if bill.remaining <= 0. {
                self.queue.pop_front();
            }
        }
        if created > 1e-10 {
            let total = weights.iter().flat_map(|(_, w)| w).sum::<f64>();
            ensure!(total > 0., "unidentified recipients of missed provision");
            let mut shares = Vec::new();
            for (kind, w) in weights {
                for (&group, weight) in LABELS.iter().zip(w) {
                    if *weight > 0. {
                        let share = weight / total;
                        shares.push((group, *kind, share));
                        p.events.push(Event {
                            year: p.year,
                            month: p.month,
                            due: format!("{}-{:02}", p.year, p.month),
                            group,
                            kind,
                            created_m: created * share,
                            paid_m: 0.,
                        })
                    }
                }
            }
            self.queue.push_back(Bill {
                year: p.year,
                month: p.month,
                remaining: created,
                shares,
            });
            self.balance += created;
        }
        Ok(())
    }
}
struct Period<'a> {
    year: u32,
    month: u32,
    events: &'a mut Vec<Event>,
}

pub fn post(c: &Country, b: &mut Ledger) -> Result<()> {
    let e = &c.grid.economy;
    let t = &c.inputs.fiscal;
    let shares = distribution(t.reporting_shares, e.care_supplement_share);
    let wages = std::array::from_fn(|i| shares[i] * t.wage_weights[i]);
    let mut accounts: [Account; 3] = Default::default();
    let mut orders = Account::default();
    ensure!(b.claims.is_empty(), "claims already posted");
    for (i, x) in b.treasury.iter().enumerate() {
        for (account, (kind, payment, created, closing, weights)) in accounts.iter_mut().zip([
            (
                "salary",
                x.salary_catchup_m,
                x.salary_gap_m,
                x.salary_arrears_m,
                wages,
            ),
            (
                "pensions",
                x.prior_pensions_m,
                t.pensions - x.pensions_m,
                x.pension_arrears_m,
                shares,
            ),
            (
                "transfers",
                x.prior_transfers_m,
                t.transfers - x.transfers_m,
                x.transfer_arrears_m,
                shares,
            ),
        ]) {
            account.apply(
                Period {
                    year: x.year,
                    month: x.month,
                    events: &mut b.claims,
                },
                payment,
                created,
                &[(kind, weights)],
            )?;
            ensure!(
                (account.balance - closing).abs() <= 1e-6 + closing * 1e-12,
                "{kind} ledger out of balance"
            );
        }
        // An undelivered order is a pending right. Prior unmet quantities
        // confer no right to a second issue on this month's delivery.
        let d = &b.deliveries[i * N..(i + 1) * N];
        let nominal = d
            .iter()
            .map(|q| q.protected_due_m * q.price_index)
            .sum::<f64>();
        let gap = d
            .iter()
            .map(|q| (q.protected_due_m - q.domestic_m - q.imported_m).max(0.) * q.price_index)
            .sum::<f64>();
        let care = e.care_cost_iqd * e.care_supplement_share * d[0].people_m * d[0].price_index
            / e.iqd_per_usd;
        let base = shares.map(|f| f * (nominal - care).max(0.));
        orders.apply(
            Period {
                year: x.year,
                month: x.month,
                events: &mut b.claims,
            },
            0.,
            gap,
            &[("base", base), ("care", [0., 0., 0., care])],
        )?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn oldest_entitlements_keep_their_original_recipients() {
        let mut account = Account::default();
        let mut events = Vec::new();
        for (month, payment, created, weights) in [
            (1, 0., 50., [1., 0., 0., 3.]),
            (2, 0., 40., [0., 1., 0., 0.]),
            (3, 65., 0., [0., 0., 1., 0.]),
            (4, 25., 0., [0., 0., 1., 0.]),
        ] {
            account
                .apply(
                    Period {
                        year: 2027,
                        month,
                        events: &mut events,
                    },
                    payment,
                    created,
                    &[("salary", weights)],
                )
                .unwrap();
        }
        let payments: Vec<_> = events
            .iter()
            .filter(|e| e.paid_m > 0.)
            .map(|e| (e.due.as_str(), e.group, e.paid_m))
            .collect();
        assert_eq!(
            payments,
            vec![
                ("2027-01", LABELS[0], 12.5),
                ("2027-01", LABELS[3], 37.5),
                ("2027-02", LABELS[1], 15.),
                ("2027-02", LABELS[1], 25.)
            ]
        );
        assert_eq!(account.balance, 0.);
        assert!(account.queue.is_empty());
        assert!(
            account
                .apply(
                    Period {
                        year: 2027,
                        month: 5,
                        events: &mut events
                    },
                    1.,
                    0.,
                    &[]
                )
                .is_err()
        );
    }
}
