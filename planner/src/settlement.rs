//! Monthly household circulation and the paired domestic ledger. Amounts in
//! the solver are 2024 USD billions. Explicit statement columns use IQD millions.
use crate::{engine::Month, inputs::Economy};
use serde::Serialize;

#[derive(Default)]
pub struct Demand {
    first: Option<f64>,
    previous: f64,
}
impl Demand {
    /// Annualised nominal USD bn. A separate, voluntary order may be
    /// specified even when nobody has a wage. The default proxy uses bids
    /// before any family issue, never idle capacity or prior extra sales.
    pub fn requested(&self, e: &Economy, people_m: f64, local_bids: f64) -> f64 {
        if e.replicate_study {
            self.orders(people_m, e.resident_orders_fraction)
        } else {
            e.additional_request_iqd
                .map(|v| v * people_m * 12. / (1000. * e.iqd_per_usd))
                .unwrap_or(local_bids)
                * e.resident_orders_fraction
        }
    }
    // Historical comparison with the original annual growth experiment.
    pub fn close(&mut self, current: f64, ordinary: f64, people: f64) {
        self.previous = (current + ordinary) / people;
        self.first.get_or_insert(self.previous);
    }
    pub fn orders(&self, people: f64, factor: f64) -> f64 {
        factor * (self.previous - self.first.unwrap_or_default()).max(0.) * people
    }
}

pub struct Wallet {
    pub opening: f64,
    pub received: f64,
    pub need: f64,
}
impl Wallet {
    pub fn order(&self, spend_surplus: f64, withdraw: f64) -> (f64, f64) {
        let balance = self.opening + self.received;
        let extra = (self.received - self.need).max(0.) * spend_surplus;
        let ordinary = balance.min(self.need + extra);
        let free = (balance - self.received.max(ordinary)).max(0.);
        (ordinary + free * withdraw, free * withdraw)
    }
}

pub struct Circulation {
    pub opening: f64,
    pub saved: f64,
    pub payroll: f64,
    pub wallet: f64,
    pub purchases: f64,
    pub local: f64,
    pub treasury_room: f64,
    pub retained: f64,
    pub family: f64,
}
pub struct Movement {
    pub public: f64,
    pub merchant: f64,
    pub returned: f64,
    pub supplier: f64,
    pub wages: f64,
    pub spent: f64,
    pub saved: f64,
}
impl Movement {
    pub fn retired(&self) -> f64 {
        self.public + self.merchant + self.supplier
    }
}
impl Circulation {
    pub fn trace(&self, e: &Economy) -> Movement {
        self.trace_with_returns(e, None)
    }
    pub fn trace_with_returns(&self, e: &Economy, returns: Option<f64>) -> Movement {
        // A tag identifies a share of existing wages. It adds no income.
        let available = (self.opening - self.saved).max(0.);
        let public = available.min(self.treasury_room.max(0.));
        let wages = (available - public).min(self.payroll * e.payroll_share);
        let held = self.saved + wages;
        let spent = if self.wallet > 0. {
            held.min(self.purchases * (held / self.wallet).min(1.))
        } else {
            0.
        };
        let spent = returns.unwrap_or(spent).min(held);
        let returned = if self.purchases > 0. {
            spent * (self.local / self.purchases).min(1.)
        } else {
            0.
        };
        let merchant = returned * (1. - e.sales_tax) * e.return_share;
        let supplier = (available - public - wages)
            .max(0.)
            .min(self.retained.max(0.))
            .min(self.family * (1. - e.sales_tax) * e.supplier_redemption);
        Movement {
            public,
            returned,
            merchant,
            supplier,
            wages,
            spent,
            saved: held - spent,
        }
    }
}

#[derive(Serialize)]
pub struct Domestic {
    pub year: u32,
    pub month: u32,
    pub private_use_real_iqd_m: f64,
    pub consumer_imports_real_iqd_m: f64,
    pub local_household_real_iqd_m: f64,
    pub public_use_real_iqd_m: f64,
    pub service_imports_real_iqd_m: f64,
    pub local_public_real_iqd_m: f64,
    pub local_investment_real_iqd_m: f64,
    pub operating_imports_real_iqd_m: f64,
    pub domestic_value_real_iqd_m: f64,
    pub issued_nominal_iqd_m: f64,
    pub current_issue_iqd_m: f64,
    pub claim_issue_iqd_m: f64,
    pub family_issue_iqd_m: f64,
    pub family_retired_iqd_m: f64,
    pub retired_nominal_iqd_m: f64,
    pub outstanding_nominal_iqd_m: f64,
}
impl Domestic {
    pub fn statement(m: &Month) -> Self {
        let rate = m.rate;
        let local = m.private_use_m - m.consumer_imports_m;
        let public = m.public_use_m - m.service_imports_m;
        let investment = m.investment_m - m.capital_imports_m;
        Self {
            year: m.year,
            month: m.month,
            private_use_real_iqd_m: m.private_use_m * rate,
            consumer_imports_real_iqd_m: m.consumer_imports_m * rate,
            local_household_real_iqd_m: local * rate,
            public_use_real_iqd_m: m.public_use_m * rate,
            service_imports_real_iqd_m: m.service_imports_m * rate,
            local_public_real_iqd_m: public * rate,
            local_investment_real_iqd_m: investment * rate,
            operating_imports_real_iqd_m: m.operating_imports_m * rate,
            domestic_value_real_iqd_m: (local + public + investment - m.operating_imports_m) * rate,
            issued_nominal_iqd_m: (m.issued_m + m.interim_issue_m) * rate,
            current_issue_iqd_m: m.current_issue_m * rate,
            claim_issue_iqd_m: m.claim_issue_m * rate,
            family_issue_iqd_m: m.family_issue_m * rate,
            family_retired_iqd_m: m.family_retired_m * rate,
            retired_nominal_iqd_m: m.retired_m * rate,
            outstanding_nominal_iqd_m: m.issue_stock_m * rate,
        }
    }
}

/// External cash only. Domestic IQD, contract offers and unfilled orders
/// never appear as foreign receipts.
#[derive(Serialize)]
pub struct Foreign {
    pub partnership_m: f64,
    pub partnership_domestic_m: f64,
    pub partnership_displaced_m: f64,
    pub partnership_bills_m: f64,
    pub partnership_local_m: f64,
    pub partnership_foreign_m: f64,
    pub partnership_floor_m: f64,
    pub partnership_ready_m: f64,
    pub partnership_experience: u32,
    pub partnership_cash_m: f64,
    pub partnership_fx_m: f64,
    pub partnership_open: u32,
    pub joint_bid_m: Option<f64>,
    pub processor_pending_m: f64,
    pub processor_returns_m: f64,
    pub local_export_saving_m: f64,
    pub local_capital_saving_m: f64,
    pub year: u32,
    pub month: u32,
    pub source_service_m: f64,
    pub source_qualified_m: f64,
    pub source_spare_m: f64,
    pub source_saved_m: f64,
    pub source_raw_m: f64,
    pub source_advanced_m: f64,
    pub source_delivered_m: f64,
    pub source_machines_orders_m: f64,
    pub source_machines_m: f64,
    pub source_machine_saving_m: f64,
    pub source_household_m: f64,
    pub source_household_saving_m: f64,
    pub source_service_orders_m: f64,
    pub source_household_orders_m: f64,
    pub source_factory_orders_m: f64,
    pub source_business_orders_m: f64,
    pub source_factory_m: f64,
    pub source_business_m: f64,
    pub source_export_saving_m: f64,
    pub source_extra_capital_m: f64,
    pub source_prior_sales_m: f64,
    pub source_factor: f64,
    pub source_service_saving_m: f64,
    pub seller_collected_m: f64,
    pub seller_inputs_m: f64,
    pub seller_fees_m: f64,
    pub seller_shortfall_m: f64,
    pub seller_net_fx_m: f64,
    pub export_payroll_exchange_m: f64,
    pub seller_other_fx_m: f64,
    pub export_payroll_iqd_m: f64,
    pub denied_m: f64,
    pub opening_fx_m: f64,
    pub crude_m: f64,
    pub oil_cost_m: f64,
    pub other_exports_m: f64,
    pub imported_inputs_m: f64,
    pub fees_m: f64,
    pub net_export_fx_m: f64,
    pub personal_fx_sold_m: f64,
    pub personal_conversion_m: f64,
    pub consumer_imports_m: f64,
    pub service_imports_m: f64,
    pub operating_imports_m: f64,
    pub capital_imports_m: f64,
    pub foreign_returns_m: f64,
    pub industrial_requested_m: f64,
    pub industrial_order_m: f64,
    pub industrial_imports_m: f64,
    pub industrial_deferred_m: f64,
    pub industrial_reallocated_m: f64,
    pub industrial_available_m: f64,
    pub industrial_cover_m: f64,
    pub bridge_open_m: f64,
    pub bridge_draw_m: f64,
    pub bridge_interest_due_m: f64,
    pub bridge_scheduled_m: f64,
    pub bridge_interest_m: f64,
    pub bridge_principal_m: f64,
    pub bridge_debt_m: f64,
    pub bridge_unused_m: f64,
    pub bridge_principal_arrears_m: f64,
    pub bridge_interest_arrears_m: f64,
    pub net_financing_m: f64,
    pub reserves_m: f64,
    pub essential_gap_m: f64,
}
use anyhow::{Result, ensure};
pub fn audit(book: &crate::engine::Ledger) -> Result<()> {
    let n = book.months.len();
    ensure!(
        book.domestic.len() == n && book.foreign.len() == n && book.benefits.len() == n,
        "missing statements"
    );
    let mut tags = 0.;
    let mut wallet = book.months.first().map_or(0., |m| m.opening_wallet_m);
    let mut released = 0.;
    let mut payable = 0.;
    let mut allocation = 0.;
    let mut owner = 0.;
    let mut producer = 0.;
    let mut experience = 0;
    let eq = |a: f64, b: f64| (a - b).abs() < 1e-6 + 1e-12 * b.abs();
    for (i, m) in book.months.iter().enumerate() {
        let d = &book.domestic[i];
        let f = &book.foreign[i];
        let b = &book.benefits[i];
        let when = (m.year, m.month);
        let international = f.partnership_m - f.partnership_domestic_m;
        ensure!(
            eq(
                f.partnership_local_m + f.partnership_foreign_m,
                f.partnership_m
            ) && eq(f.partnership_local_m, m.partnership_local_m)
                && f.partnership_domestic_m >= 0.
                && f.partnership_m <= f.partnership_cash_m + 1e-6
                && f.partnership_experience == experience
                && f.joint_bid_m
                    .is_some_and(|offer| international <= offer + 1e-6)
                && international >= -1e-6
                && international - f.partnership_foreign_m <= f.partnership_ready_m + 1e-6
                && (f.partnership_foreign_m == 0.
                    || (f.partnership_open == 1
                        && f.partnership_fx_m + 1e-6
                            >= f.partnership_floor_m + f.partnership_foreign_m
                        && m.bridge_draw_m == 0.)),
            "unfunded joint work in {}-{}",
            m.year,
            m.month
        );
        if f.partnership_foreign_m > 1e-7 {
            experience += 1;
        }
        ensure!(
            when == (d.year, d.month) && when == (f.year, f.month) && when == (b.year, b.month),
            "misdated ledger at {i}"
        );
        ensure!(
            eq(m.domestic_capacity_m, m.idle_m + m.domestic_used_m)
                && eq(
                    m.contract_bid_fx_m + f.partnership_foreign_m,
                    m.service_imports_m + m.source_service_saving_m + m.service_fx_gap_m
                )
                && m.idle_m >= -1e-6
                && m.ordinary_filled_m <= m.ordinary_orders_m + 1e-6
                && eq(
                    m.ordinary_filled_m,
                    m.wallet_local_m + m.wallet_imported_m + m.food_rebate_m
                )
                && m.automated_m <= m.food_orders_m.min(m.food_capacity_m) + 1e-6
                && eq(m.food_cost_gain_m, m.automated_m * 0.10)
                && eq(m.food_rebate_m, m.food_cost_gain_m * 0.75)
                && eq(m.opening_wallet_m, wallet)
                && eq(wallet + m.household_cash_change_m, m.savings_m)
                && m.savings_draw_m <= wallet + 1e-7
                && m.savings_m >= -1e-7
                && eq(m.tracked_open_m, tags)
                && eq(
                    tags + m.tracked_wages_m - m.tracked_spent_m,
                    m.tracked_saved_m
                )
                && m.tracked_saved_m <= m.savings_m + 1e-6
                && m.tracked_saved_m <= m.issue_stock_m + 1e-6
                && m.retired_m <= m.issue_open_m + 1e-6
                && m.family_retired_m + m.public_retired_m + m.tracked_open_m + m.tracked_wages_m
                    <= m.issue_open_m + 1e-6
                && eq(
                    m.retired_m,
                    m.public_retired_m + m.merchant_retired_m + m.family_retired_m
                ),
            "unbacked circulation or withdrawal at {i}"
        );
        ensure!(
            eq(m.resident_distribution_m, payable + allocation + released)
                && eq(m.retained_paid_m, released)
                && eq(
                    m.resident_due_m,
                    m.dividend_reserved_m + m.retained_release_m
                )
                && m.retained_release_m <= m.release_target_m + 1e-6
                && m.release_target_m <= m.release_space_m + 1e-6
                && m.retained_release_m
                    <= (m.producer_available_m - m.producer_reserve_m).max(0.) + 1e-6
                && (m.retained_release_m == 0. || m.senior_unpaid_m < 1e-6)
                && eq(m.wallet_paid_m, allocation)
                && eq(m.dividend_paid_m, payable)
                && eq(
                    m.wallet_due_m,
                    (m.wallet_due_m + m.family_retired_m) * m.wallet_share
                )
                && m.wallet_import_paid_m <= m.wallet_import_order_m + 1e-6
                && m.wallet_import_order_m <= m.wallet_paired_m + 1e-6
                && eq(m.common_dividend_m, owner)
                && m.owner_due_m <= m.free_operating_m.max(0.) + 1e-6
                && eq(m.dividend_reserved_m, m.net_productive_m * m.dividend_rate)
                && eq(m.producer_opening_m, producer)
                && b.contribution_m <= producer.max(0.) + 1e-6
                && eq(b.assessment_m, b.contribution_m + b.assessment_gap_m)
                && (m.dividend_reserved_m == 0.
                    || (m.overdue_m <= 1e-6 && b.outstanding_m <= 1e-6)),
            "unfunded distribution at {i}"
        );
        wallet = m.savings_m;
        tags = m.tracked_saved_m;
        ensure!(
            (0. ..=1.).contains(&m.export_dispatch)
                && m.export_risk_cash_bn >= 0.
                && m.export_loss_bn >= 0.
                && eq(
                    m.export_dispatch * m.export_loss_bn,
                    m.export_loss_bn.min(m.export_risk_cash_bn)
                )
                && (m.export_loss_bn > 0. || m.export_dispatch == 1.),
            "export commitments exceed available cash at {i}"
        );
        released = m.retained_release_m;
        payable = m.dividend_reserved_m;
        allocation = m.wallet_due_m;
        owner = m.owner_due_m;
        producer = m.producer_close_m;

        // The conversion is a use of non-crude receipts, never an extra
        // receipt or an addition to the resident's private earnings.
        let net = f.other_exports_m
            - m.programme_exports_m
            - f.imported_inputs_m
            - f.local_export_saving_m
            - f.seller_fees_m;
        let payroll = net.max(0.).min(m.private_earnings_m);
        ensure!(
            eq(
                f.seller_collected_m + m.programme_exports_m,
                f.other_exports_m
            ) && eq(f.other_exports_m + f.crude_m, m.exports_m)
                && eq(
                    f.seller_inputs_m,
                    f.imported_inputs_m + f.local_export_saving_m
                )
                && eq(f.local_export_saving_m, m.local_export_saving_m)
                && eq(f.local_capital_saving_m, m.local_capital_saving_m)
                && eq(f.processor_pending_m, m.processor_pending_m)
                && eq(f.seller_fees_m + m.market_fx_m, f.fees_m)
                && eq(f.seller_shortfall_m, (-net).max(0.))
                && eq(f.seller_net_fx_m, net.max(0.))
                && eq(f.export_payroll_exchange_m, payroll)
                && eq(f.export_payroll_iqd_m, payroll * m.rate)
                && eq(f.seller_other_fx_m, net.max(0.) - payroll)
                && f.denied_m >= -1e-6
                && f.denied_m + 1e-6 >= m.service_fx_gap_m
                && eq(f.seller_collected_m, m.seller_collected_m)
                && eq(f.seller_inputs_m, m.seller_inputs_m)
                && eq(f.seller_fees_m, m.seller_fees_m)
                && eq(f.seller_shortfall_m, m.seller_shortfall_m)
                && eq(f.seller_net_fx_m, m.seller_net_fx_m)
                && eq(f.export_payroll_exchange_m, m.export_payroll_exchange_m)
                && eq(f.seller_other_fx_m, m.seller_other_fx_m)
                && eq(f.export_payroll_iqd_m, m.export_payroll_iqd_m)
                && eq(f.source_service_m, m.source_service_m)
                && eq(f.source_qualified_m, m.source_qualified_m)
                && eq(f.source_spare_m, m.source_spare_m)
                && eq(f.source_saved_m, m.source_saved_m)
                && eq(f.source_raw_m, m.source_raw_m)
                && eq(f.source_advanced_m, m.source_advanced_m)
                && eq(f.source_delivered_m, m.source_delivered_m)
                && eq(f.source_machines_orders_m, m.source_machines_orders_m)
                && eq(f.source_machines_m, m.source_machines_m)
                && eq(f.source_machine_saving_m, m.source_machine_saving_m)
                && eq(f.source_household_m, m.source_household_m)
                && eq(f.source_household_saving_m, m.source_household_saving_m)
                && eq(f.source_service_orders_m, m.source_service_orders_m)
                && eq(f.source_household_orders_m, m.source_household_orders_m)
                && eq(f.source_factory_orders_m, m.source_factory_orders_m)
                && eq(f.source_business_orders_m, m.source_business_orders_m)
                && eq(f.source_factory_m, m.source_factory_m)
                && eq(f.source_business_m, m.source_business_m)
                && eq(f.source_export_saving_m, m.source_export_saving_m)
                && eq(f.source_extra_capital_m, m.source_extra_capital_m)
                && eq(f.source_prior_sales_m, m.source_prior_sales_m)
                && eq(f.source_factor, m.source_factor)
                && eq(f.source_service_saving_m, m.source_service_saving_m),
            "incorrect seller receipts, sourcing or payroll exchange at {i}"
        );
        let fx = f.opening_fx_m + f.net_export_fx_m + f.personal_conversion_m + f.net_financing_m
            - f.consumer_imports_m
            - f.service_imports_m
            - f.operating_imports_m
            - f.capital_imports_m
            - f.foreign_returns_m;
        ensure!(
            eq(f.fees_m, m.fees_m)
                && eq(fx, m.reserves_m)
                && eq(f.reserves_m, m.reserves_m)
                && eq(
                    m.imports_m,
                    f.consumer_imports_m
                        + f.service_imports_m
                        + f.operating_imports_m
                        + f.capital_imports_m
                        + f.fees_m
                        + f.imported_inputs_m
                        + f.oil_cost_m
                )
                && eq(
                    f.net_export_fx_m,
                    m.exports_m - f.imported_inputs_m - f.fees_m - f.oil_cost_m
                )
                && eq(
                    f.bridge_open_m + f.bridge_draw_m - f.bridge_principal_m,
                    f.bridge_debt_m
                )
                && eq(
                    d.domestic_value_real_iqd_m / m.rate + f.net_export_fx_m,
                    m.private_use_m + m.public_use_m + m.investment_m + m.exports_m - m.imports_m
                ),
            "unreconciled domestic and foreign flows at {i}"
        );
    }
    for (i, y) in book.years.iter().enumerate() {
        let months = &book.months[i * 12..i * 12 + 12];
        let total = |f: fn(&Month) -> f64| months.iter().map(f).sum::<f64>() / 1000.;
        ensure!(
            eq(total(|m| m.private_use_m), y.household_bn)
                && eq(total(|m| m.public_use_m), y.public_bn)
                && eq(total(|m| m.investment_m), y.investment_bn)
                && eq(total(|m| m.dividend_paid_m), y.dividend_bn)
                && eq(total(|m| m.retained_paid_m), y.retained_paid_bn)
                && eq(total(|m| m.wallet_paid_m), y.wallet_paid_bn)
                && eq(total(|m| m.technology_return_m), y.technology_return_bn)
                && eq(total(|m| m.common_dividend_m), y.common_dividend_bn)
                && eq(total(|m| m.owner_due_m), y.owner_accrual_bn)
                && eq(total(|m| m.net_productive_m), y.distributable_bn)
                && eq(months[11].savings_m * 0.001, y.savings_bn),
            "annual statement mismatch at {}",
            y.year
        );
    }
    Ok(())
}
