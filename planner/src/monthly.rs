//! Reporting for the complete monthly accounts. Read after the last invoice
//! adjustment, so stock and flow columns use the same settlement date.
use crate::engine::{Country, Ledger};
use anyhow::{Result, ensure};

pub fn link(c: &Country, b: &mut Ledger) -> Result<()> {
    let e = &c.grid.economy;
    let mut previous_jobs = e.opening_fte_m.unwrap_or(c.inputs.fiscal.jobs_m) * 1e6;
    let mut credit = 0.;
    let mut stock = 0.;
    let mut installed = 0.;
    let mut retired = 0.;
    let mut recovered = 0.;
    let mut prior_gain = 0.;
    let mut guarantee_arrears = 0.;
    for (i, m) in b.months.iter_mut().enumerate() {
        let f = &b.foreign[i];
        let t = &b.treasury[i];
        let u = &b.utilities[i];
        let jobs = &b.work[i];
        let claim = &b.benefits[i];
        ensure!(
            [
                (f.year, f.month),
                (t.year, t.month),
                (u.year, u.month),
                (jobs.year, jobs.month),
                (claim.year, claim.month)
            ]
            .into_iter()
            .all(|period| period == (m.year, m.month)),
            "mixed settlement dates at {i}"
        );
        m.crude_m = f.crude_m;
        m.oil_cost_m = f.oil_cost_m;
        m.bridge_open_m = f.bridge_open_m;
        m.bridge_interest_due_m = f.bridge_interest_due_m;
        m.bridge_scheduled_m = f.bridge_scheduled_m;
        m.bridge_interest_arrears_m = f.bridge_interest_arrears_m;
        m.bridge_principal_arrears_m = f.bridge_principal_arrears_m;
        m.industrial_requested_m = f.industrial_requested_m;
        m.industrial_order_m = f.industrial_order_m;
        m.industrial_imports_m = f.industrial_imports_m;
        m.industrial_deferred_m = f.industrial_deferred_m;
        m.industrial_reallocated_m = f.industrial_reallocated_m;
        m.industrial_available_m = f.industrial_available_m;
        m.industrial_cover_m = f.industrial_cover_m;
        m.bridge_unused_m = f.bridge_unused_m;
        m.joint_bid_m = f.joint_bid_m;
        m.partnership_m = f.partnership_m;
        m.partnership_domestic_m = f.partnership_domestic_m;
        m.partnership_bills_m = f.partnership_bills_m;
        m.partnership_foreign_m = f.partnership_foreign_m;
        m.partnership_floor_m = f.partnership_floor_m;
        m.partnership_ready_m = f.partnership_ready_m;
        m.partnership_experience = f.partnership_experience;
        m.partnership_cash_m = f.partnership_cash_m;
        m.partnership_fx_m = f.partnership_fx_m;
        m.partnership_open = f.partnership_open;
        m.personal_fx_sold_m = f.personal_fx_sold_m;
        m.imported_inputs_m = f.imported_inputs_m;
        m.essential_gap_m = f.essential_gap_m;
        m.denied_m = f.denied_m;
        m.net_export_fx_m = f.net_export_fx_m;
        m.processor_returns_m = f.processor_returns_m;
        m.oil_due_m = t.oil_due_m;
        m.oil_m = t.oil_m;
        m.oil_allocated_m = t.oil_allocated_m;
        m.oil_retained_m = t.oil_retained_m;
        m.tax_m = t.tax_m;
        m.revenue_m = t.revenue_m;
        m.obligations_m = t.obligations_m;
        m.interest_m = t.interest_m;
        m.salary_m = t.salary_m;
        m.salary_gap_m = t.salary_gap_m;
        m.pensions_m = t.pensions_m;
        m.transfers_m = t.transfers_m;
        m.services_m = t.services_m;
        m.service_gap_m = t.service_gap_m;
        m.service_arrears_m = t.service_arrears_m;
        m.old_services_settled_m = t.old_services_settled_m;
        m.prior_support_m = t.prior_support_m;
        m.salary_catchup_m = t.salary_catchup_m;
        m.salary_arrears_m = t.salary_arrears_m;
        m.financing_m = t.financing_m;
        m.retirement_room_m = t.retirement_room_m;
        m.opening_arrears_m = t.opening_arrears_m;
        m.debt_m = t.debt_m;
        m.arrears_m = t.arrears_m;
        m.arrears_paid_m = t.arrears_paid_m;
        m.contingency_m = t.contingency_m;
        m.principal_m = t.principal_m;
        m.gross_borrowing_m = t.gross_borrowing_m;
        m.bank_cash_m = t.bank_cash_m;
        m.bank_open_m = t.bank_open_m;
        m.bank_funding_m = t.bank_funding_m;
        m.bank_loss_m = t.bank_loss_m;
        m.new_credit_m = t.new_credit_m;
        m.repaid_credit_m = t.repaid_credit_m;
        m.fresh_mm3 = u.fresh_mm3;
        m.eco_mm3 = u.eco_mm3;
        m.eco_gap_mm3 = u.eco_gap_mm3;
        m.withdrawn_mm3 = u.withdrawn_mm3;
        m.reused_mm3 = u.reused_mm3;
        m.consumed_mm3 = u.consumed_mm3;
        m.returns_mm3 = u.returns_mm3;
        m.spill_mm3 = u.spill_mm3;
        m.farm_mm3 = u.farm_mm3;
        m.process_water_ratio = u.process_water_ratio;
        m.generation_gwh = u.generation_gwh;
        m.power_imports_gwh = u.power_imports_gwh;
        m.network_loss_gwh = u.network_loss_gwh;
        m.unserved_gwh = u.unserved_gwh;
        m.curtailed_gwh = u.curtailed_gwh;
        m.water_schedule_mm3 = u.water_schedule_mm3;
        m.municipal_need_mm3 = u.municipal_need_mm3;
        m.municipal_short_mm3 = u.municipal_short_mm3;
        m.process_need_mm3 = u.process_need_mm3;
        m.process_short_mm3 = u.process_short_mm3;
        m.farm_need_mm3 = u.farm_need_mm3;
        m.essential_short_gwh = u.essential_short_gwh;
        // Operating reservations include all subsequent uses. Only power
        // taken from previously unused supply increases total metered load.
        m.reserved_gwh = u.reserved_gwh
            + u.task_gwh
            + u.shifted_gwh
            + u.build_gwh
            + u.shop_gwh
            + u.care_grid_gwh;
        m.water_authorised_mm3 = u.water_authorised_mm3;
        m.water_stress = u.water_stress;
        m.host_gwh = u.host_gwh;
        m.avoided_gwh = u.avoided_gwh;
        m.desal_mm3 = u.programme_desal_mm3;
        m.essential_gwh = u.essential_gwh;
        m.essential_ratio =
            crate::production::fill(u.essential_gwh - u.essential_short_gwh, u.essential_gwh);
        m.initial_curtailment_gwh = u.initial_curtailment_gwh;
        m.flexible_window_gwh = u.offpeak_gwh;
        m.flexible_offer_gwh = u.flexible_offer_gwh;
        m.flexible_free_gwh = (u.task_room_gwh - u.task_gwh).max(0.);
        m.care_fill = crate::production::fill(m.extra_care_staff_h, m.care_required_staff_h);
        m.care_vacancy_h = (m.care_required_staff_h - m.care_spare_h).max(0.);
        m.task_surplus_gwh = u.task_surplus_gwh;
        m.shifted_gwh = u.shifted_gwh;
        m.initial_load_gwh = u.initial_load_gwh;
        m.initial_served_gwh = u.initial_served_gwh;
        m.installed_plant_m = u.installed_plant_m;
        m.shifted_capacity_m = u.shifted_capacity_m;
        // All four loads are drawn from energy previously recorded as spare.
        let extra = u.task_surplus_gwh + u.build_surplus_gwh + u.shop_surplus_gwh + u.care_grid_gwh;
        m.water_need_mm3 = u.municipal_need_mm3
            + u.process_need_mm3
            + u.farm_need_mm3
            + u.task_water_mm3
            + u.shop_mm3;
        m.water_short_mm3 =
            u.municipal_short_mm3 + u.process_short_mm3 + (u.farm_need_mm3 - u.farm_mm3).max(0.);
        m.water_residual = u.fresh_mm3 + u.reused_mm3 + u.programme_desal_mm3
            - u.eco_mm3
            - u.spill_mm3
            - u.returns_mm3
            - u.consumed_mm3;
        m.solar_gwh = u.programme_solar_gwh + u.commissioned_gwh;
        m.crop_ratio = crate::production::fill(u.farm_mm3, u.farm_need_mm3);
        m.production_gwh = u.programme_process_gwh + extra;
        m.load_gwh = u.initial_load_gwh + extra;
        m.served_gwh = u.served_gwh + extra;
        m.energy_residual = u.generation_gwh + m.solar_gwh + u.power_imports_gwh
            - u.network_loss_gwh
            - m.served_gwh
            - u.curtailed_gwh;
        m.task_grid_gwh = u.commissioned_gwh;
        m.task_upkeep_m = m.task_local_service_m + m.station_local_m + m.task_imports_m;
        m.service_paid_m = t.services_m;
        m.delayed_m = (t.arrears_m - t.opening_arrears_m).max(0.);
        m.machinery_m = m.programme_machinery_m;
        m.service_import_order_m = m.service_imports_m + m.service_fx_gap_m;
        m.use_imports_m = m.operating_imports_m
            + m.service_imports_m
            + m.equipment_imports_m
            + m.household_imports_m;
        m.import_orders_m = m.imports_m + f.denied_m;
        m.home_delivered_m = m.wallet_local_m + m.issued_m / m.retail_price;
        m.local_household_m = m.private_use_m - m.consumer_imports_m;
        m.local_public_m = m.public_use_m - m.service_imports_m;
        m.local_investment_m = m.investment_m - m.capital_imports_m;
        m.domestic_value_m =
            m.local_household_m + m.local_public_m + m.local_investment_m - m.operating_imports_m;
        m.goods_and_services_va_m =
            m.private_use_m + m.public_use_m + m.investment_m + m.exports_m - m.imports_m;
        m.actual_purchases_m = m.private_use_m * m.retail_price;
        m.unfilled_orders_m = (m.ordinary_orders_m - m.ordinary_filled_m).max(0.);
        m.missed_service_m = (m.service_target_m - m.direct_service_m).max(0.);
        m.guarantee_m = m.current_issue_m;
        m.guarantee_gap_m = (m.guarantee_due_m - m.current_issue_m).max(0.);
        m.physical_gap_m = m.guarantee_gap_m;
        m.real_shortage_m = m.physical_gap_m / m.retail_price;
        m.guarantee_catchup_m = m.claim_issue_m;
        guarantee_arrears += m.guarantee_gap_m - m.guarantee_catchup_m;
        ensure!(
            guarantee_arrears >= -1e-6,
            "unmatched guarantee settlement {i}"
        );
        m.guarantee_arrears_m = guarantee_arrears.max(0.);
        m.further_issue_m = m.claim_issue_m + m.family_issue_m;
        m.family_sales_tax_m = m.further_issue_m * e.sales_tax;
        m.additional_local_m = m.issued_m / m.retail_price;
        m.ordinary_local_m = m.wallet_local_m;
        m.elective_delivery_m = m.family_issue_m;
        m.net_hours_share = if jobs.work_h > 0. {
            (jobs.saved_h - jobs.operation_h).max(0.) / jobs.work_h
        } else {
            0.
        };
        m.worker_bridge_m = claim.paid_m;
        m.worker_contribution_m = claim.contribution_m;
        m.worker_claim_m = claim.outstanding_m;
        m.worker_rights_m = claim.rights_paid_m;
        m.worker_fees_m = claim.training_cost_m;
        m.worker_senior_m =
            claim.outstanding_m + claim.rights_outstanding_m + jobs.private_pay_gap_m;
        m.worker_payroll_m = jobs.payroll_m;
        m.offered_jobs = jobs.public_offered_fte + jobs.private_accepted_fte + jobs.declined_fte;
        m.conventional_jobs = jobs.conventional_fte;
        m.accepted_jobs = jobs.public_offered_fte + jobs.private_accepted_fte;
        m.paid_jobs = jobs.paid_fte;
        // Positions expressed as full-time equivalents. A net change in
        // paid work gives no evidence of who was hired or displaced.
        m.employment = m.paid_jobs;
        m.entrants = (m.employment - previous_jobs).max(0.);
        m.exits = (previous_jobs - m.employment).max(0.);
        m.workers_residual = previous_jobs + m.entrants - m.exits - m.employment;
        if i % 12 == 0 {
            let new_posts = b
                .firms
                .iter()
                .filter(|r| r.year == m.year)
                .map(|r| r.jobs + r.install_jobs)
                .sum::<f64>();
            m.switches = (previous_jobs - m.exits)
                .min(new_posts)
                .min((new_posts - m.programme_net_jobs).max(0.));
        }
        previous_jobs = m.employment;
        // The policy changes oil volumes at the baseline real price.
        m.oil_price = 1.;
        m.goods_residual = m.goods_and_services_va_m + m.imports_m
            - m.private_use_m
            - m.public_use_m
            - m.investment_m
            - m.exports_m;
        m.producer_open_m = m.producer_opening_m - m.processor_pending_m;
        m.process_saving_m = m.food_cost_gain_m * m.retail_price;
        m.price_pass_m = m.food_rebate_m * m.retail_price;
        m.resident_due_m = m.dividend_reserved_m + m.retained_release_m;
        m.family_return = e.supplier_redemption;
        m.next_retail_price = m.next_price;
        m.capacity_use = 1. - m.idle_m / m.domestic_capacity_m.max(1e-9);
        m.rationed_share = if m.ordinary_orders_m > 0. {
            m.unfilled_orders_m / m.ordinary_orders_m
        } else {
            0.
        };
        m.normal_use = e.normal_use;
        m.price_response = e.price_response;
        m.price_reversion = e.price_reversion;
        m.payroll_share = e.payroll_share;
        m.return_share = e.return_share;
        m.sales_tax_rate = e.sales_tax;
        m.outside_stock_m = m.issue_stock_m - m.tracked_saved_m;

        m.protection_m = m.programme_protection_m;
        m.training_m = m.programme_training_m;
        m.overlap_m = m.programme_overlap_m;
        m.contract_m = m.contract_paid_m;
        // The dedicated grid facility finances part of the capital invoice.
        m.budget_residual = m.ceiling_m + m.grid_grant_m + m.grid_loan_m
            - m.legacy_m
            - m.capital_m
            - m.training_m
            - m.overlap_m
            - m.protection_m
            - m.contract_m;
        // Existing municipal collections are separate from the new capital
        // stock. Only a qualified substitute leaves the retirement stream.
        if i % 12 == 0 {
            installed = b
                .applications
                .iter()
                .filter(|r| r.year == m.year)
                .map(|r| c.inputs.projects.installed_t(r))
                .sum::<f64>()
                / 12.;
            retired = b
                .retirements
                .iter()
                .filter(|r| r.year == m.year)
                .map(|r| r.retired_t)
                .sum::<f64>()
                / 12.;
            recovered = b
                .retirements
                .iter()
                .filter(|r| r.year == m.year)
                .map(|r| r.substitute_t)
                .sum::<f64>()
                / 12.;
        }
        let city = &c.inputs.utilities.district[i / 12];
        m.inputs_t = installed + city.citywide_collected_t / 12.;
        m.products_t = installed;
        m.retired_t = retired;
        m.substituted_t = recovered;
        m.recovered_t = city.citywide_recovered_output_t / 12. + recovered;
        m.residual_waste_t =
            (city.citywide_disposed_t + city.process_loss_t) / 12. + retired - recovered;
        m.stocks_t = stock + installed - retired;
        m.materials_residual = stock + m.inputs_t - m.recovered_t - m.residual_waste_t - m.stocks_t;
        ensure!(
            m.materials_residual.abs() < 1e-6
                && m.stocks_t >= -1e-6
                && m.budget_residual.abs() < 1e-6,
            "unbalanced material or programme budget at month {i}"
        );
        stock = m.stocks_t;
        m.debt_residual = t.debt_m - t.opening_debt_m - t.gross_borrowing_m + t.principal_m;
        m.bank_residual = t.bank_open_m + t.bank_funding_m + t.repaid_credit_m
            - t.bank_cash_m
            - t.bank_loss_m
            - t.new_credit_m
            - (t.gross_borrowing_m - t.principal_m);
        m.credit_residual = m.working_credit_m - credit - t.new_credit_m + t.repaid_credit_m;
        m.fx_residual = m.opening_fx_m + m.change() - m.reserves_m;
        m.production_mode = 1;
        m.feedback = 1;
        m.basket_first = 1;
        m.responsive = 1;
        m.labour_dispatch = 1;
        m.family_enabled = u32::from(e.resident_orders_fraction > 0.);
        m.package = "integrated".to_owned();
        m.scenario = "reference".to_owned();
        m.rights = "limited".to_owned();
        m.ownership = e.export_common_share;
        credit = m.working_credit_m;
        let lines = &b.deliveries[i * crate::residents::N..(i + 1) * crate::residents::N];
        let due = lines.iter().map(|l| l.protected_due_m).sum::<f64>();
        m.whole_additional_m = lines
            .iter()
            .filter(|l| l.protected_due_m > 0.)
            .map(|l| l.optional_m * m.retail_price * due / l.protected_due_m)
            .fold(m.family_issue_m, f64::min);
        // Attribute the measured net gain only once. These are subsets of
        // existing payments, never additional distributions or GDP.
        let mut remaining = m.net_gain_m;
        let mut assign = |amount: f64| {
            let paid = remaining.min(amount);
            remaining -= paid;
            paid
        };
        m.gain_replacement_m = assign(m.renewal_reserve_m);
        m.gain_workers_m = assign(m.worker_contribution_m);
        m.gain_common_m = m.dividend_reserved_m.min(remaining * m.dividend_rate);
        remaining -= m.gain_common_m;
        m.gain_public_m = remaining.min(m.partnership_local_m);
        m.gain_unassigned_m = remaining - m.gain_public_m;
        m.gain_dividend_paid_m = prior_gain;
        prior_gain = m.gain_common_m;
        ensure!(
            m.gain_dividend_paid_m <= m.dividend_paid_m + 1e-6
                && (m.gain_replacement_m
                    + m.gain_workers_m
                    + m.gain_common_m
                    + m.gain_public_m
                    + m.gain_unassigned_m
                    - m.net_gain_m)
                    .abs()
                    < 1e-6
                && m.net_gain_m <= m.process_saving_m - m.price_pass_m + 1e-6
                && m.whole_additional_m <= m.family_issue_m + 1e-6,
            "unfunded productivity gain at {i}"
        );
    }
    Ok(())
}
