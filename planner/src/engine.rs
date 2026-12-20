//! National accounts, audit, policy choices and service outcomes.
use crate::{
    data,
    places::{self, Area, Plan},
};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};

pub const PATHS: usize = 32;
pub const YEARS: usize = 24;
pub const POLICIES: u32 = 8192;
pub const STRESSES: u32 = 128;
pub const COUNT: u32 = POLICIES * STRESSES;
pub const REF_STRESS: u32 = 1 + 2 * 4 + 3 * 16 + 64;
pub const REFERENCE: u32 = REF_STRESS * POLICIES + 31 + 3 * 32 + 128;

#[derive(Deserialize, Serialize)]
pub struct Line {
    pub processor_saving_bn: f64,
    pub buyer_pool_bn: f64,
    pub generic_repeat_bn: f64,
    pub contested_bn: f64,
    pub reached_bn: f64,
    pub bids_bn: f64,
    pub won_bn: f64,
    pub relative_cost: f64,
    pub channels: f64,
    pub service: f64,
    pub terms: f64,
    pub quote_fixed: f64,
    pub quote_external: f64,
    pub quote_freight: f64,
    pub quote_water: f64,
    pub quote_power: f64,
    pub quote_saving: f64,
    pub quote_rival: f64,
    pub commissioning_ratio: Option<f64>,
    pub prospective_bn: f64,

    pub capital_bid_bn: f64,
    pub pooled_capacity_bn: f64,
    pub owner_accrual_bn: f64,
    pub pathway: u32,
    pub year: u32,
    pub product: String,
    pub industry: String,
    pub eligible_orders_bn: f64,
    pub capacity_bn: f64,
    pub delivered_bn: f64,
    pub receipts_bn: f64,
    pub net_fx_bn: f64,
    pub repeat_bn: f64,
    pub delivered_repeat_bn: f64,
    pub marketed_bn: f64,
    pub marketed_repeat_bn: f64,
    pub investment_bn: f64,
    pub imported_inputs_bn: f64,
    pub fees_bn: f64,
    pub iraqi_inputs_bn: f64,
    pub skills_gap_bn: f64,
    pub network_gap_bn: f64,
    pub dispatch_gap_bn: f64,
}
#[derive(Default, Deserialize, Serialize, Debug)]
pub struct Year {
    pub network_reserved_h: f64,
    pub opening_essential: f64,
    pub outage_jobs: f64,
    pub works_share_pct: f64,
    pub machinery_pool_bn: f64,
    pub qualification_stock_bn: f64,
    pub integration_orders_bn: f64,
    pub utilisation_limit: f64,
    pub output_usd_h: f64,
    pub site_route: f64,
    pub site_outage: f64,
    pub site_solar: f64,
    pub site_scarcity: f64,
    pub site_digital: f64,
    pub site_cold: f64,
    pub grid_decline_gwh: f64,
    pub task_peak_growth_gwh: f64,
    pub grid_demand_gwh: f64,
    pub task_service_rate: f64,
    pub task_eligible_h: f64,
    pub conventional_scope: f64,
    pub task_build_pool_h: f64,
    pub private_offered_h: f64,
    pub private_available_h: f64,
    pub private_needed_h: f64,
    pub private_assigned_h: f64,
    pub task_requested_h: f64,
    pub task_unserved_h: f64,
    pub private_work_share: f64,
    pub unstaffed_capacity_bn: f64,
    pub staff_home_gap_bn: f64,
    pub staff_export_gap_bn: f64,
    pub staffing_gap_bn: f64,
    pub gateway_reduction: f64,
    pub gateway_maintenance: f64,
    pub deferred_programme_m: f64,
    pub grid_renewal_m: f64,
    pub system_open_bid_bn: f64,
    pub system_import_lots_bn: f64,
    pub grid_stage_h_per_mw: f64,
    pub design_contracts_bn: f64,
    pub forward_tools_bn: f64,
    pub commissioned_output_bn: f64,
    pub supplier_bn: f64,
    pub network_bid_bn: f64,
    pub network_paid_bn: f64,
    pub network_fill: f64,
    pub network_site_h: f64,
    pub home_bid_bn: f64,
    pub repair_bid_bn: f64,
    pub finishing_bid_bn: f64,
    pub home_bn: f64,
    pub automation_bn: f64,
    pub experiences_bn: f64,
    pub adequate_homes_stock: f64,
    pub retired_homes: f64,
    pub finishing_bn: f64,
    pub housing_paid_bn: f64,
    pub programmes_bn: f64,
    pub plant_paid_bn: f64,
    pub local_input_saving_bn: f64,
    pub dedicated_bn: f64,
    pub dedicated_fx_bn: f64,
    pub dedicated_premium_bn: f64,
    pub dedicated_water_mm3: f64,
    pub water_allocation_mm3: f64,
    pub desk_available_bn: f64,
    pub desk_paid_bn: f64,
    pub tooling_bn: f64,
    pub annual_building_works_bn: f64,
    pub pathway: u32,
    pub year: u32,
    pub residents_m: f64,
    pub adults: f64,
    pub students: f64,
    pub retention: f64,
    pub places: f64,
    pub health: f64,
    pub reference_hdi: f64,
    pub reference_paid: f64,
    pub reference_assigned: f64,
    pub reference_life: f64,
    pub reference_completed: f64,
    pub reference_stock: f64,
    pub mean_school_years: f64,
    pub expected_school_years: f64,
    pub life_years: f64,
    pub gni_ppp_proxy: f64,
    pub household_bn: f64,
    pub real_gdp_bn: f64,
    pub purchases_per_person: f64,
    pub housing_gap: f64,
    pub short_months: u32,
    pub provision_gaps: u32,
    pub investment_bn: f64,
    pub capital_iqd_tn: f64,
    pub capital_fx_bn: f64,
    pub commissioned_mw: f64,
    pub ai_local_iqd_tn: f64,
    pub ai_fx_bn: f64,
    pub robotics_local_iqd_tn: f64,
    pub robotics_fx_bn: f64,
    pub oil_bn: f64,
    pub exports_bn: f64,
    pub imports_bn: f64,
    pub net_non_crude_bn: f64,
    pub opening_fx_bn: f64,
    pub closing_fx_bn: f64,
    pub debt_bn: f64,
    pub draw_bn: f64,
    pub interest_bn: f64,
    pub repaid_bn: f64,
    pub visitor_trips_m: f64,
    pub service_exports_bn: f64,
    pub base_iqd: f64,
    pub dividend_iqd: f64,
    pub care_pct: f64,
    pub paid_fte_m: f64,
    pub released_fte_m: f64,
    pub exposed_fte_m: f64,
    pub paid_h_per_resident: f64,
    pub upkeep_bn: f64,
    pub renewal_paid_bn: f64,
    pub qualification_bn: f64,
    pub retrofit_bn: f64,
    pub food_tools_bn: f64,
    pub food_orders_bn: f64,
    pub automated_bn: f64,
    pub food_rebate_bn: f64,
    pub food_cost_gain_bn: f64,
    pub industrial_order_bn: f64,
    pub growth_capital_bn: f64,
    pub supplier_deliveries_bn: f64,
    pub car_redirect_bn: f64,
    pub fleet_orders_bn: f64,
    pub fleet_delivered_bn: f64,
    pub source_machines_orders_bn: f64,
    pub source_machines_bn: f64,
    pub source_household_bn: f64,
    pub source_service_bn: f64,
    pub source_factory_bn: f64,
    pub source_business_bn: f64,
    pub source_experience_bn: f64,
    pub source_factor: f64,
    pub issued_iqd_tn: f64,
    pub retired_iqd_tn: f64,
    pub public_bn: f64,
    pub programme_dividends_bn: f64,
    pub basic_domestic_bn: f64,
    pub wallet_bn: f64,
    pub family_bn: f64,
    pub imports_household_bn: f64,
    pub imports_operating_bn: f64,
    pub wages_bn: f64,
    pub transfers_bn: f64,
    pub pensions_bn: f64,
    pub prior_support_bn: f64,
    pub treasury_debt_bn: f64,
    pub treasury_arrears_bn: f64,
    pub treasury_revenue_bn: f64,
    pub oil_cost_bn: f64,
    pub legacy_bn: f64,
    pub service_imports_bn: f64,
    pub protection_bn: f64,
    pub contribution_bn: f64,
    pub reserve_bn: f64,
    pub outstanding_claims_bn: f64,
    pub personal_conversion_bn: f64,
    pub distributable_bn: f64,
    pub dividend_bn: f64,
    pub retained_paid_bn: f64,
    pub wallet_paid_bn: f64,
    pub technology_return_bn: f64,
    pub common_dividend_bn: f64,
    pub export_margin_bn: f64,
    pub owner_accrual_bn: f64,
    pub owner_due_bn: f64,
    pub savings_bn: f64,
    pub deferred_capital_bn: f64,
    pub water_ratio: f64,
    pub power_ratio: f64,
    pub grid_mw: f64,
    pub supplier_capacity_bn: f64,
    pub task_capital_bn: f64,
    pub task_service_bn: f64,
    pub task_service_fx_bn: f64,
    pub task_public_rate: f64,
    pub task_private_rate: f64,
    pub task_order_scale: f64,
    pub task_work_h: f64,
    pub task_public_h: f64,
    pub task_support_h: f64,
    pub task_saved_h: f64,
    pub task_install_h: f64,
    pub managed_share: f64,
    pub eligible_share: f64,
    pub automation_stock_bn: f64,
    pub interest_unpaid_bn: f64,
    pub overdue_bn: f64,
    #[serde(skip)]
    pub budget_m: f64,
}

#[derive(Default, Deserialize, Serialize, Debug)]
pub struct Month {
    // The standalone host, traction and storage schemes have no order
    // in the integrated catalogue. Task AI and rail works have separate bills.
    pub rail_gwh: f64,
    pub charge_gwh: f64,
    pub discharge_gwh: f64,
    pub storage_loss_gwh: f64,
    pub ai_gwh: f64,
    pub desal_gwh: f64,
    pub brine_mm3: f64,
    pub intake_mm3: f64,
    pub pipe_loss_mm3: f64,
    // Separate appropriation lines. The production-backed run has no
    // additional venture fund, customs tariff or Treasury issuance mandate.
    pub venture_exports_m: f64,
    pub venture_foreign_m: f64,
    pub venture_capital_m: f64,
    pub venture_running_m: f64,
    pub venture_trial_m: f64,
    pub venture_research_m: f64,
    pub venture_creator_paid_m: f64,
    pub venture_creator_due_m: f64,
    pub venture_tax_due_m: f64,
    pub venture_tax_paid_m: f64,
    pub venture_reserve_m: f64,
    pub venture_reallocated_m: f64,
    pub lease_m: f64,
    pub cancelled_m: f64,
    pub treasury_credit_m: f64,
    pub customs_paid_m: f64,
    pub household_priority_m: f64,
    pub repeat_hold_m: f64,
    pub customs_due_m: f64,
    pub blocked_m: f64,
    pub restart_m: f64,
    pub production_gwh: f64,
    pub water_authorised_mm3: f64,
    pub water_stress: f64,
    pub host_gwh: f64,
    pub avoided_gwh: f64,
    pub essential_gwh: f64,
    pub essential_ratio: f64,
    pub initial_curtailment_gwh: f64,
    pub flexible_window_gwh: f64,
    pub flexible_offer_gwh: f64,
    pub flexible_free_gwh: f64,
    pub desal_mm3: f64,
    pub care_spare_gwh: f64,
    pub care_hour_usd: f64,
    pub care_input_quote_m: f64,
    pub care_required_staff_h: f64,
    pub care_fill: f64,
    pub care_vacancy_h: f64,
    pub guarantee_arrears_m: f64,
    pub crude_m: f64,
    pub oil_cost_m: f64,
    pub bridge_open_m: f64,
    pub bridge_interest_due_m: f64,
    pub bridge_scheduled_m: f64,
    pub bridge_interest_arrears_m: f64,
    pub bridge_principal_arrears_m: f64,
    pub industrial_requested_m: f64,
    pub industrial_order_m: f64,
    pub industrial_imports_m: f64,
    pub industrial_deferred_m: f64,
    pub industrial_reallocated_m: f64,
    pub industrial_available_m: f64,
    pub industrial_cover_m: f64,
    pub bridge_unused_m: f64,
    pub joint_bid_m: Option<f64>,
    pub partnership_m: f64,
    pub partnership_domestic_m: f64,
    pub partnership_bills_m: f64,
    pub partnership_foreign_m: f64,
    pub partnership_floor_m: f64,
    pub partnership_ready_m: f64,
    pub partnership_experience: u32,
    pub partnership_cash_m: f64,
    pub partnership_fx_m: f64,
    pub partnership_open: u32,
    pub personal_fx_sold_m: f64,
    pub imported_inputs_m: f64,
    pub essential_gap_m: f64,
    pub denied_m: f64,
    pub net_export_fx_m: f64,
    pub processor_returns_m: f64,
    pub oil_due_m: f64,
    pub oil_m: f64,
    pub oil_allocated_m: f64,
    pub oil_retained_m: f64,
    pub tax_m: f64,
    pub revenue_m: f64,
    pub obligations_m: f64,
    pub interest_m: f64,
    pub salary_m: f64,
    pub salary_gap_m: f64,
    pub pensions_m: f64,
    pub transfers_m: f64,
    pub services_m: f64,
    pub service_gap_m: f64,
    pub service_arrears_m: f64,
    pub old_services_settled_m: f64,
    pub prior_support_m: f64,
    pub salary_catchup_m: f64,
    pub salary_arrears_m: f64,
    pub financing_m: f64,
    pub retirement_room_m: f64,
    pub opening_arrears_m: f64,
    pub debt_m: f64,
    pub arrears_m: f64,
    pub arrears_paid_m: f64,
    pub contingency_m: f64,
    pub principal_m: f64,
    pub gross_borrowing_m: f64,
    pub bank_cash_m: f64,
    pub bank_open_m: f64,
    pub bank_funding_m: f64,
    pub bank_loss_m: f64,
    pub new_credit_m: f64,
    pub repaid_credit_m: f64,
    pub fresh_mm3: f64,
    pub eco_mm3: f64,
    pub eco_gap_mm3: f64,
    pub withdrawn_mm3: f64,
    pub reused_mm3: f64,
    pub consumed_mm3: f64,
    pub returns_mm3: f64,
    pub spill_mm3: f64,
    pub farm_mm3: f64,
    pub process_water_ratio: f64,
    pub generation_gwh: f64,
    pub power_imports_gwh: f64,
    pub network_loss_gwh: f64,
    pub unserved_gwh: f64,
    pub curtailed_gwh: f64,
    pub water_schedule_mm3: f64,
    pub municipal_need_mm3: f64,
    pub municipal_short_mm3: f64,
    pub process_need_mm3: f64,
    pub process_short_mm3: f64,
    pub farm_need_mm3: f64,
    pub essential_short_gwh: f64,
    pub reserved_gwh: f64,
    pub task_surplus_gwh: f64,
    pub shifted_gwh: f64,
    pub initial_load_gwh: f64,
    pub initial_served_gwh: f64,
    pub installed_plant_m: f64,
    pub shifted_capacity_m: f64,
    pub water_need_mm3: f64,
    pub water_short_mm3: f64,
    pub water_residual: f64,
    pub solar_gwh: f64,
    pub crop_ratio: f64,
    pub load_gwh: f64,
    pub served_gwh: f64,
    pub energy_residual: f64,
    pub task_grid_gwh: f64,
    pub task_upkeep_m: f64,
    pub service_paid_m: f64,
    pub delayed_m: f64,
    pub machinery_m: f64,
    pub service_import_order_m: f64,
    pub use_imports_m: f64,
    pub import_orders_m: f64,
    pub home_delivered_m: f64,
    pub local_household_m: f64,
    pub local_public_m: f64,
    pub local_investment_m: f64,
    pub domestic_value_m: f64,
    pub goods_and_services_va_m: f64,
    pub actual_purchases_m: f64,
    pub unfilled_orders_m: f64,
    pub missed_service_m: f64,
    pub guarantee_m: f64,
    pub guarantee_gap_m: f64,
    pub physical_gap_m: f64,
    pub real_shortage_m: f64,
    pub guarantee_catchup_m: f64,
    pub further_issue_m: f64,
    pub family_sales_tax_m: f64,
    pub additional_local_m: f64,
    pub ordinary_local_m: f64,
    pub elective_delivery_m: f64,
    pub net_hours_share: f64,
    pub worker_bridge_m: f64,
    pub worker_contribution_m: f64,
    pub worker_claim_m: f64,
    pub worker_rights_m: f64,
    pub worker_fees_m: f64,
    pub worker_senior_m: f64,
    pub worker_payroll_m: f64,
    pub offered_jobs: f64,
    pub conventional_jobs: f64,
    pub accepted_jobs: f64,
    pub paid_jobs: f64,
    pub wage_short_m: f64,
    pub producer_open_m: f64,
    pub process_saving_m: f64,
    pub price_pass_m: f64,
    pub resident_due_m: f64,
    pub family_return: f64,
    pub next_retail_price: f64,
    pub capacity_use: f64,
    pub rationed_share: f64,
    pub normal_use: f64,
    pub price_response: f64,
    pub price_reversion: f64,
    pub payroll_share: f64,
    pub return_share: f64,
    pub sales_tax_rate: f64,
    pub outside_stock_m: f64,
    pub capital_m: f64,
    pub protection_m: f64,
    pub training_m: f64,
    pub overlap_m: f64,
    pub contract_m: f64,
    pub oil_price: f64,
    pub employment: f64,
    pub entrants: f64,
    pub exits: f64,
    pub workers_residual: f64,
    pub required_m: f64,
    pub living_gap_m: f64,
    pub savings_spent_m: f64,
    pub household_gap_m: f64,
    pub unmet_survey_m: f64,
    pub goods_residual: f64,
    pub government_residual: f64,
    pub cash_residual: f64,
    pub debt_residual: f64,
    pub bank_residual: f64,
    pub credit_residual: f64,
    pub fx_residual: f64,
    pub production_mode: u32,
    pub feedback: u32,
    pub basket_first: u32,
    pub responsive: u32,
    pub labour_dispatch: u32,
    pub family_enabled: u32,
    pub package: String,
    pub scenario: String,
    pub rights: String,
    pub ownership: f64,
    pub investment_rate: f64,
    pub service_target_m: f64,
    pub service_order_m: f64,
    pub extra_paid_m: f64,
    pub substitution_m: f64,
    pub household_order_m: f64,
    pub household_unmet_m: f64,
    pub digital_exports_m: f64,
    pub oil_volume: f64,
    pub care_connection: f64,
    pub care_workforce_fte: f64,
    pub household_imports_m: f64,
    pub family_retained_m: f64,
    pub ceiling_m: f64,
    pub legacy_m: f64,
    pub switches: f64,
    pub recurring_room_m: f64,
    pub payroll_certified_m: f64,
    pub payroll_initial_ready: f64,
    pub payroll_initial_jobs: f64,
    pub basket_ready: f64,
    pub local_return_m: f64,
    pub staff_capacity: f64,
    pub input_capacity: f64,
    pub maintained_capacity: f64,
    pub ready_fraction: f64,
    pub inputs_t: f64,
    pub products_t: f64,
    pub retired_t: f64,
    pub recovered_t: f64,
    pub substituted_t: f64,
    pub residual_waste_t: f64,
    pub stocks_t: f64,
    pub materials_residual: f64,
    pub population_residual: f64,
    pub budget_residual: f64,
    pub payroll_open_cash_m: f64,
    pub payroll_unit_m: f64,
    pub payroll_netted_m: f64,
    pub payroll_topup_m: f64,
    pub basket_booked_m: f64,
    pub basket_reserved_m: f64,
    pub deferred_investment_m: f64,
    pub net_gain_m: f64,
    pub environment_m: f64,
    pub technology_m: f64,
    pub culture_m: f64,
    pub replaced_m: f64,
    pub credit_m: f64,
    pub protected_m: f64,
    pub gain_dividend_paid_m: f64,
    pub whole_additional_m: f64,
    pub gain_workers_m: f64,
    pub gain_replacement_m: f64,
    pub gain_common_m: f64,
    pub gain_public_m: f64,
    pub gain_unassigned_m: f64,
    pub specialist_bid_m: f64,
    pub specialist_paid_m: f64,
    pub market_local_m: f64,
    pub market_fx_m: f64,
    pub market_local_available_m: f64,
    pub market_fx_available_m: f64,
    pub processor_pending_m: f64,
    pub processor_asset_parts_m: f64,
    pub processor_export_parts_m: f64,
    pub local_export_saving_m: f64,
    pub local_capital_saving_m: f64,
    pub pathway: u32,
    pub year: u32,
    pub month: u32,
    pub basic: u32,
    pub provision: u32,
    pub rate: f64,
    pub equipment_imports_m: f64,
    pub equipment_gap_m: f64,
    pub seller_collected_m: f64,
    pub seller_inputs_m: f64,
    pub seller_fees_m: f64,
    pub seller_shortfall_m: f64,
    pub seller_net_fx_m: f64,
    pub export_payroll_exchange_m: f64,
    pub seller_other_fx_m: f64,
    pub export_payroll_iqd_m: f64,
    pub opening_fx_m: f64,
    pub exports_m: f64,
    pub imports_m: f64,
    pub foreign_returns_m: f64,
    pub local_order_m: f64,
    pub net_financing_m: f64,
    pub grid_grant_m: f64,
    pub grid_loan_m: f64,
    pub grid_principal_m: f64,
    pub grid_interest_m: f64,
    pub personal_conversion_m: f64,
    pub outward_income_m: f64,
    pub reserves_m: f64,
    pub bridge_draw_m: f64,
    pub essential_draw_m: f64,
    pub equipment_draw_m: f64,
    pub bridge_principal_m: f64,
    pub bridge_interest_m: f64,
    pub bridge_debt_m: f64,
    pub overdue_m: f64,
    pub principal_due_m: f64,
    pub interest_due_m: f64,
    pub deferral_m: f64,
    pub domestic_order_m: f64,
    pub imported_order_m: f64,
    pub resident_distribution_m: f64,
    pub dividend_paid_m: f64,
    pub technology_return_m: f64,
    pub wallet_due_m: f64,
    pub retained_paid_m: f64,
    pub retained_release_m: f64,
    pub worker_liquidity_m: f64,
    pub producer_available_m: f64,
    pub senior_unpaid_m: f64,
    pub release_space_m: f64,
    pub release_target_m: f64,
    pub release_queue_m: f64,
    pub eligible_margin_m: f64,
    pub wallet_paid_m: f64,
    pub wallet_share: f64,
    pub wallet_choice: crate::inputs::WalletChoice,
    pub wallet_paired_m: f64,
    pub wallet_import_order_m: f64,
    pub wallet_import_paid_m: f64,
    pub wallet_declined_m: f64,
    pub common_dividend_m: f64,
    pub owner_due_m: f64,
    pub free_operating_m: f64,
    pub producer_reserve_m: f64,
    pub producer_fx_cover_m: f64,
    pub working_credit_m: f64,
    pub export_dispatch: f64,
    pub export_loss_bn: f64,
    pub export_risk_cash_bn: f64,
    pub worker_cash_m: f64,
    pub dividend_reserved_m: f64,
    pub dividend_rate: f64,
    pub net_productive_m: f64,
    pub producer_opening_m: f64,
    pub producer_close_m: f64,
    pub renewal_provision_m: f64,
    pub expansion_charge_m: f64,
    pub operating_loss_m: f64,
    pub redemption_shortfall_m: f64,
    pub private_use_m: f64,
    pub consumer_imports_m: f64,
    pub public_use_m: f64,
    pub service_imports_m: f64,
    pub domestic_capacity_m: f64,
    pub unstaffed_capacity_m: f64,
    pub domestic_used_m: f64,
    pub ordinary_orders_m: f64,
    pub ordinary_filled_m: f64,
    pub food_orders_m: f64,
    pub food_capacity_m: f64,
    pub automated_m: f64,
    pub food_cost_gain_m: f64,
    pub food_rebate_m: f64,
    pub basket_fallback_m: f64,
    pub idle_m: f64,
    pub direct_service_m: f64,
    pub basket_pool_m: f64,
    pub ready_local_m: f64,
    pub guarantee_due_m: f64,
    pub extra_care_limit: &'static str,
    pub service_allocation_gwh: f64,
    pub care_reachable_h: f64,
    pub extra_care_bid_m: f64,
    pub extra_care_material_t: f64,
    pub contract_cost_m: f64,
    pub contract_fx_m: f64,
    pub contract_voluntary_h: f64,
    pub contract_gwh: f64,
    pub contract_mm3: f64,
    pub contract_material_t: f64,
    pub contract_material_fx_m: f64,
    pub care_training_target_fte: f64,
    pub care_completed_upgrades: f64,
    pub service_tools_m: f64,
    pub service_routine_h: f64,
    pub contract_paid_h: f64,
    pub care_need_h: f64,
    pub base_care_h: f64,
    pub extra_care_h: f64,
    pub care_gap_h: f64,
    pub care_willing_fte: f64,
    pub care_qualified_fte: f64,
    pub care_next_fte: f64,
    pub care_mentor_h: f64,
    pub care_training_h: f64,
    pub care_graduated_fte: f64,
    pub care_posts_fte: f64,
    pub care_transfer_fte: f64,
    pub care_openings_fte: f64,
    pub care_candidates_fte: f64,
    pub care_premium_m: f64,
    pub care_hire_pay_m: f64,
    pub care_room_m: f64,
    pub task_gwh: f64,
    pub task_water_mm3: f64,
    pub task_imports_m: f64,
    pub task_grid_invoice_m: f64,
    pub fees_m: f64,
    pub station_local_m: f64,
    pub station_imports_m: f64,
    pub task_build_gwh: f64,
    pub care_hire_h: f64,
    pub care_spare_h: f64,
    pub reassigned_h: f64,
    pub care_grid_gwh: f64,
    pub care_requested_gwh: f64,
    pub available_service_h: f64,
    pub extra_care_m: f64,
    pub extra_care_fx_m: f64,
    pub extra_care_staff_h: f64,
    pub extra_care_gwh: f64,
    pub extra_care_mm3: f64,
    pub partnership_displaced_m: f64,
    pub shift_invoice_m: f64,
    pub shop_requested_gwh: f64,
    pub shop_tool_h: f64,
    pub shop_available_gwh: f64,
    pub shop_available_mm3: f64,
    pub shop_power_gwh: f64,
    pub shop_water_mm3: f64,
    pub dedicated_water_mm3: f64,
    pub dedicated_machines_m: f64,
    pub dedicated_machines_orders_m: f64,
    pub dedicated_household_m: f64,
    pub dedicated_household_orders_m: f64,
    pub machinery_share: f64,
    pub firm_cash_m: f64,
    pub firm_cash_change_m: f64,
    pub renewal_reserve_m: f64,
    pub return_deduction_m: f64,
    pub other_investment_m: f64,
    pub service_fx_gap_m: f64,
    pub contract_bid_fx_m: f64,
    pub service_tool_bid_m: f64,
    pub source_service_m: f64,
    pub source_qualified_m: f64,
    pub source_spare_m: f64,
    pub source_saved_m: f64,
    pub source_raw_m: f64,
    pub source_advanced_m: f64,
    pub source_delivered_m: f64,
    pub foreign_system_bid_m: f64,
    pub foreign_system_lot_m: f64,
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
    pub operating_imports_m: f64,
    pub capital_imports_m: f64,
    pub investment_m: f64,
    pub sales_investment_m: f64,
    pub sales_machinery_m: f64,
    pub tracked_open_m: f64,
    pub tracked_wages_m: f64,
    pub tracked_spent_m: f64,
    pub tracked_saved_m: f64,
    pub public_retired_m: f64,
    pub merchant_retired_m: f64,
    pub family_retired_m: f64,
    pub opening_wallet_m: f64,
    pub private_earnings_m: f64,
    pub programme_capital_m: f64,
    pub programme_renewal_m: f64,
    pub programme_machinery_m: f64,
    pub programme_operations_m: f64,
    pub programme_exports_m: f64,
    pub contract_paid_m: f64,
    pub programme_training_m: f64,
    pub programme_overlap_m: f64,
    pub programme_protection_m: f64,
    pub programme_net_jobs: f64,
    pub programme_dividend_m: f64,
    pub programme_reserve_m: f64,
    pub programme_draw_m: f64,
    pub programme_deposit_m: f64,
    pub project_interest_m: f64,
    pub task_local_service_m: f64,
    pub savings_orders_m: f64,
    pub savings_draw_m: f64,
    pub savings_m: f64,
    pub household_cash_change_m: f64,
    pub family_orders_m: f64,
    pub retail_price: f64,
    pub next_price: f64,
    pub wallet_local_m: f64,
    pub wallet_imported_m: f64,
    pub issue_open_m: f64,
    pub issued_m: f64,
    pub retired_m: f64,
    pub current_issue_m: f64,
    pub family_issue_m: f64,
    pub claim_issue_m: f64,
    pub interim_issue_m: f64,
    pub issue_stock_m: f64,
    pub attainment_bid_m: f64,
    pub attainment_m: f64,
    pub science_m: f64,
    pub partnership_local_m: f64,
    pub base_iqd: f64,
    pub dividend_iqd: f64,
}
impl Month {
    pub(crate) fn change(&self) -> f64 {
        self.exports_m - self.imports_m - self.foreign_returns_m
            + self.net_financing_m
            + self.personal_conversion_m
            + self.outward_income_m
    }
}
fn check(a: f64, b: f64, period: u32, label: &str) -> Result<()> {
    ensure!((a - b).abs() < 1e-6, "{label} in {period}: {a} vs {b}");
    Ok(())
}
pub fn audit(path: u32, years: &mut [Year], months: &[Month]) -> Result<()> {
    let (mut fx, mut debt, mut issue) = (months[0].opening_fx_m, 0., 0.);
    for (i, y) in years.iter_mut().enumerate() {
        let year = 2027 + i as u32;
        ensure!(
            (path, year) == (y.pathway, y.year)
                && y.adults > 0.
                && y.students > 0.
                && y.residents_m >= y.adults + y.students
                && (0.0..=1.).contains(&y.retention)
                && y.places >= 0.
                && y.health >= 0.
                && y.health <= y.residents_m + 1e-7,
            "invalid annual population or service capacity"
        );
        let period = &months[i * 12..i * 12 + 12];
        check(fx, y.opening_fx_bn * 1e3, year, "annual opening FX")?;
        ensure!(
            (0. ..=1.).contains(&y.private_work_share)
                && y.task_unserved_h >= 0.
                && y.staff_home_gap_bn >= 0.
                && y.staff_export_gap_bn >= 0.,
            "invalid work coverage in {year}"
        );
        check(
            y.private_assigned_h / 1e6,
            y.private_available_h.min(y.private_needed_h) / 1e6,
            year,
            "assigned private hours",
        )?;
        check(
            (y.task_work_h + y.task_unserved_h) / 1e6,
            y.task_requested_h / 1e6,
            year,
            "requested work",
        )?;
        check(
            y.unstaffed_capacity_bn,
            period.iter().map(|m| m.unstaffed_capacity_m).sum::<f64>() / 1e3,
            year,
            "unstaffed plant",
        )?;
        check(
            y.staffing_gap_bn,
            y.staff_home_gap_bn + y.staff_export_gap_bn,
            year,
            "unfilled orders",
        )?;
        let missed = period
            .iter()
            .map(|m| {
                let orders = (m.ordinary_orders_m - m.ordinary_filled_m).max(0.)
                    + (m.guarantee_due_m - m.current_issue_m).max(0.) / m.retail_price
                    + (m.family_orders_m - m.family_issue_m).max(0.) / m.retail_price;
                m.unstaffed_capacity_m.min(orders)
            })
            .sum::<f64>();
        check(
            y.staff_home_gap_bn,
            missed / 1e3,
            year,
            "household orders missing shifts",
        )?;
        y.budget_m = f64::INFINITY;
        for (j, m) in period.iter().enumerate() {
            ensure!(
                (path, year, j as u32 + 1) == (m.pathway, m.year, m.month),
                "broken monthly calendar"
            );
            ensure!(
                m.rate > 0.
                    && m.basic <= 1
                    && m.provision <= m.basic
                    && m.attainment_m >= 0.
                    && m.attainment_m <= m.science_m.min(m.partnership_local_m) + 1e-7,
                "invalid coverage or unsupported invoice"
            );
            for (field, v) in [
                ("issued_m", m.issued_m),
                ("claim_issue_m", m.claim_issue_m),
                ("current_issue_m", m.current_issue_m),
                ("family_issue_m", m.family_issue_m),
                ("retired_m", m.retired_m),
                ("interim_issue_m", m.interim_issue_m),
                ("issue_stock_m", m.issue_stock_m),
                ("bridge_draw_m", m.bridge_draw_m),
                ("bridge_principal_m", m.bridge_principal_m),
                ("bridge_interest_m", m.bridge_interest_m),
                ("bridge_debt_m", m.bridge_debt_m),
                ("reserves_m", m.reserves_m),
            ] {
                ensure!(
                    v.is_finite() && v >= -1e-6,
                    "negative or invalid {field} in {year}-{:02}: {v}",
                    m.month
                );
            }
            check(m.opening_fx_m, fx, year, "reserves brought forward")?;
            check(
                m.essential_draw_m + m.equipment_draw_m,
                m.bridge_draw_m,
                year,
                "credit sources",
            )?;
            check(
                m.interest_due_m + m.principal_due_m - m.bridge_principal_m - m.bridge_interest_m,
                m.overdue_m,
                year,
                "overdue debt",
            )?;
            check(
                m.current_issue_m,
                m.domestic_order_m * m.retail_price,
                year,
                "domestic backing",
            )?;
            check(
                m.net_financing_m,
                m.bridge_draw_m - m.bridge_principal_m - m.bridge_interest_m
                    + m.grid_grant_m
                    + m.grid_loan_m
                    - m.grid_principal_m
                    - m.grid_interest_m,
                year,
                "net financing",
            )?;
            fx += m.change();
            check(fx, m.reserves_m, year, "monthly FX")?;
            debt += m.bridge_draw_m - m.bridge_principal_m;
            check(debt, m.bridge_debt_m, year, "bridge principal")?;
            check(
                m.issued_m,
                m.current_issue_m + m.family_issue_m + m.claim_issue_m,
                year,
                "issue components",
            )?;
            check(issue, m.issue_open_m, year, "IQD brought forward")?;
            issue += m.issued_m + m.interim_issue_m - m.retired_m;
            check(issue, m.issue_stock_m, year, "outstanding IQD")?;
            y.budget_m = y.budget_m.min(12. * m.attainment_m);
        }
        let total = |f: fn(&Month) -> f64| period.iter().map(f).sum::<f64>();
        check(
            total(|m| m.attainment_m),
            y.reference_paid,
            year,
            "contract payments",
        )?;
        check(
            total(|m| m.issued_m * m.rate) / 1e6,
            y.issued_iqd_tn,
            year,
            "annual IQD",
        )?;
        check(
            total(|m| m.retired_m * m.rate) / 1e6,
            y.retired_iqd_tn,
            year,
            "annual redemption",
        )?;
        check(
            total(|m| m.bridge_draw_m) / 1e3,
            y.draw_bn,
            year,
            "annual draw",
        )?;
        check(
            total(|m| m.bridge_principal_m) / 1e3,
            y.repaid_bn,
            year,
            "annual principal",
        )?;
        check(
            total(|m| m.bridge_interest_m) / 1e3,
            y.interest_bn,
            year,
            "interest",
        )?;
        check(
            total(|m| m.exports_m) / 1e3,
            y.exports_bn + y.oil_bn,
            year,
            "exports",
        )?;
        check(total(|m| m.imports_m) / 1e3, y.imports_bn, year, "imports")?;
        check(debt, y.debt_bn * 1e3, year, "closing bridge")?;
        check(fx, y.closing_fx_bn * 1e3, year, "annual closing FX")?;
        check(period[11].base_iqd, y.base_iqd, year, "December base")?;
        check(
            period[11].dividend_iqd,
            y.dividend_iqd,
            year,
            "December dividend",
        )?;
        ensure!(
            y.short_months == period.iter().filter(|m| m.basic == 0).count() as u32
                && y.provision_gaps == period.iter().filter(|m| m.provision == 0).count() as u32,
            "coverage mismatch"
        );
    }
    Ok(())
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Grid {
    #[serde(default)]
    pub economy: crate::inputs::Economy,
    pub contract_years: [u32; 3],
    pub annual_interest: f64,
    pub bid_multipliers: [f64; 4],
    pub adult_take_up: [f64; 4],
    pub available_providers: [f64; 4],
    pub completion: [f64; 2],
    pub added_life_years: [f64; 2],
    pub hub_overhead_usd_m: f64,
    pub mobile_usd_per_person_km: f64,
}
impl Default for Grid {
    fn default() -> Self {
        Self {
            economy: Default::default(),
            contract_years: [5, 10, 15],
            annual_interest: 0.04,
            bid_multipliers: [0.8, 1., 1.25, 1.5],
            adult_take_up: [0.25, 0.4, 0.55, 0.7],
            available_providers: [0.4, 0.6, 0.8, 1.],
            completion: [0.8, 0.95],
            added_life_years: [0.25, 0.5],
            hub_overhead_usd_m: 0.,
            mobile_usd_per_person_km: 0.025,
        }
    }
}
impl Grid {
    pub fn validate(&self) -> Result<()> {
        self.economy.validate()?;
        ensure!(
            self.contract_years
                .iter()
                .all(|&n| n > 0 && n.checked_mul(12).is_some())
                && self.bid_multipliers.iter().all(|&v| v > 0.)
                && self
                    .adult_take_up
                    .iter()
                    .chain(&self.available_providers)
                    .chain(&self.completion)
                    .all(|x| (0.0..=1.).contains(x))
                && self.added_life_years.iter().all(|&v| v >= 0.)
                && self.annual_interest >= 0.
                && self.hub_overhead_usd_m >= 0.
                && self.mobile_usd_per_person_km >= 0.,
            "invalid planning assumptions"
        );
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Serialize)]
pub struct Choice {
    pub id: u32,
    pub pathway: u32,
    pub hubs: usize,
    pub shifts: u32,
    pub priority: usize,
    pub credit: usize,
    pub price: f64,
    pub uptake: f64,
    pub providers: f64,
    pub completion: f64,
    pub life_gain: f64,
}
pub const PRIORITIES: [&str; 4] = [
    "Proportional",
    "Health first",
    "School first",
    "Adult places first",
];
impl Choice {
    pub fn decode(id: u32, g: &Grid) -> Self {
        let pair = |shift: u32| ((id >> shift) & 3) as usize;
        let stress = (id >> 19) as usize;
        Self {
            id,
            pathway: id % 32,
            hubs: pair(5),
            shifts: pair(7) as u32 + 1,
            priority: pair(9),
            credit: pair(11),
            price: g.bid_multipliers[pair(13)],
            uptake: g.adult_take_up[pair(15)],
            providers: g.available_providers[pair(17)],
            completion: g.completion[stress],
            life_gain: g.added_life_years[stress],
        }
    }
}

#[derive(Clone, Serialize, Debug)]
pub struct Cash {
    pub year: u32,
    pub month: u32,
    pub draw_m: f64,
    pub principal_m: f64,
    pub interest_m: f64,
    pub debt_m: f64,
    pub closing_fx_m: f64,
    pub issued_iqd_tn: f64,
    pub retired_iqd_tn: f64,
    pub outstanding_iqd_tn: f64,
    pub exports_m: f64,
    pub imports_m: f64,
    pub other_net_m: f64,
    pub overdue_m: f64,
    pub deferred_capital_m: f64,
    pub base_iqd: f64,
    pub dividend_iqd: f64,
    pub basic: u32,
    pub provision: u32,
}
impl From<&Month> for Cash {
    fn from(m: &Month) -> Self {
        let tn = m.rate / 1e6;
        Self {
            year: m.year,
            month: m.month,
            draw_m: m.bridge_draw_m,
            principal_m: m.bridge_principal_m,
            interest_m: m.bridge_interest_m,
            debt_m: m.bridge_debt_m,
            closing_fx_m: m.reserves_m,
            issued_iqd_tn: m.issued_m * tn,
            retired_iqd_tn: m.retired_m * tn,
            outstanding_iqd_tn: m.issue_stock_m * tn,
            exports_m: m.exports_m,
            imports_m: m.imports_m,
            other_net_m: m.personal_conversion_m + m.outward_income_m - m.foreign_returns_m,
            base_iqd: m.base_iqd,
            dividend_iqd: m.dividend_iqd,
            basic: m.basic,
            provision: m.provision,
            overdue_m: m.overdue_m,
            deferred_capital_m: m.deferral_m,
        }
    }
}

#[derive(Clone, Copy, Default, Serialize, Debug)]
pub struct Outcome {
    pub year: u32,
    pub health_m: f64,
    pub youth_m: f64,
    pub adults_m: f64,
    pub completed_m: f64,
    pub stock_m: f64,
    pub life: f64,
    pub mean: f64,
    pub expected: f64,
    pub hdi: f64,
    pub paid_m: f64,
    pub assigned_m: f64,
    pub logistics_m: f64,
    pub unassigned_m: f64,
    pub months_short: u32,
    pub wider_gaps: u32,
    pub purchases_usd: f64,
    pub residents_m: f64,
    pub housing_gap: f64,
}
#[derive(Default)]
pub struct History {
    stock: f64,
    exposure: f64,
}
impl History {
    pub fn next(&mut self, y: &Year, c: Choice, overhead: f64, travel: f64) -> Outcome {
        // Quote complete service years. Mobile teams travel out and back.
        let mut budget = y.budget_m;
        let mut fixed = if budget >= overhead { overhead } else { 0. };
        budget = if budget >= overhead {
            budget - overhead
        } else {
            0.
        };
        let seats = y.places * c.shifts as f64;
        let demand = y.adults * c.uptake;
        let youth_need = y.students * (18. - y.expected_school_years).max(0.) / 20.;
        let (mut youth, mut adults) = if c.priority == 3 {
            let a = demand.min(seats);
            (youth_need.min(seats - a), a)
        } else {
            let k = youth_need.min(seats);
            (k, demand.min(seats - k))
        };
        let mut health = y.health;
        let clinic = 80. * c.price + travel;
        let school = 700. * c.price + travel;
        let ask = health * clinic + (youth + adults) * school;
        if ask == 0. {
            fixed = 0.;
        }
        if c.priority == 0 {
            let fill = if ask > 0. {
                c.providers.min(budget / ask)
            } else {
                0.
            };
            health *= fill;
            youth *= fill;
            adults *= fill;
        } else {
            let mut buy = |people: f64, cost: f64| {
                let delivered = (people * c.providers).min(budget / cost);
                budget = (budget - cost * delivered).max(0.);
                delivered
            };
            match c.priority {
                1 => {
                    health = buy(health, clinic);
                    youth = buy(youth, school);
                    adults = buy(adults, school);
                }
                2 => {
                    youth = buy(youth, school);
                    adults = buy(adults, school);
                    health = buy(health, clinic);
                }
                _ => {
                    adults = buy(adults, school);
                    youth = buy(youth, school);
                    health = buy(health, clinic);
                }
            }
        }
        let completed = adults * c.completion;
        self.stock = y.retention * self.stock + completed;
        let life = y.life_years + self.exposure * c.life_gain;
        self.exposure += health / y.residents_m;
        let mean = y.mean_school_years + self.stock / y.adults;
        let expected = y.expected_school_years + 20. * youth / y.students;
        let education = ((expected / 18.).clamp(0., 1.) + (mean / 15.).clamp(0., 1.)) / 2.;
        let income = libm::log(y.gni_ppp_proxy.clamp(100., 75000.) / 100.) / libm::log(750.);
        let hdi = libm::cbrt(((life - 20.) / 65.).clamp(0., 1.) * education * income);
        let logistics = fixed + (health + youth + adults) * travel;
        let assigned = fixed + health * clinic + (youth + adults) * school;
        Outcome {
            year: y.year,
            health_m: health,
            youth_m: youth,
            adults_m: adults,
            completed_m: completed,
            stock_m: self.stock,
            life,
            mean,
            expected,
            hdi,
            paid_m: y.reference_paid,
            assigned_m: assigned,
            logistics_m: logistics,
            unassigned_m: (y.reference_paid - assigned).max(0.),
            months_short: y.short_months,
            wider_gaps: y.provision_gaps,
            purchases_usd: y.purchases_per_person,
            residents_m: y.residents_m,
            housing_gap: y.housing_gap,
        }
    }
}

#[derive(Default)]
pub struct Finance {
    pub months: Vec<Cash>,
    pub interest_bn: f64,
}
#[derive(Serialize)]
pub struct Works {
    pub population_case: &'static str,
    pub package: &'static str,
    pub currency: &'static str,
    pub id: String,
    pub asset: String,
    pub unit: String,
    pub price_usd: f64,
    pub starts: f64,
    pub due_year: u32,
    pub ready: f64,
    pub cumulative: f64,
    pub operational: f64,
    pub investment_bn: f64,
    pub civil_bn: f64,
    pub operating_screen_bn: f64,
    pub uncovered_bn: f64,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub finishing_bn: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub pipeline_ready: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub after_december_service: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub pipeline_unfunded: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub pipeline_waiting: Option<f64>,
    pub year: u32,
    pub site: String,
    pub ordered: f64,
    pub commission_year: u32,
    pub available: f64,
    pub capital_iqd_tn: f64,
    pub capital_fx_bn: f64,
}
#[derive(Default)]
pub struct Ledger {
    pub basket_real_iqd: f64,
    pub export_evidence: Vec<crate::evidence::Pipeline>,
    pub national_accounts: Vec<serde_json::Value>,
    pub programme_annual: Vec<crate::annual::Statement>,
    pub trade: Vec<crate::trade::ProductAccount>,
    pub households: Vec<crate::wallets::Annual>,
    pub statements: Vec<crate::wallets::Statement>,
    pub programme_regions: Vec<crate::projects::Region>,
    pub machine_tools: Vec<crate::suppliers::Machine>,
    pub domestic_bids: Vec<crate::suppliers::Bid>,
    pub makers: Vec<crate::makers::Contract>,
    pub maker_sites: Vec<crate::makers::Location>,
    pub applications: Vec<crate::projects::Application>,
    pub firms: Vec<crate::projects::Firm>,
    pub project_funding: Vec<crate::projects::Funding>,
    pub supply: Vec<crate::projects::Supply>,
    pub retirements: Vec<crate::projects::Retirement>,
    pub gateway_lines: Vec<crate::credentials::Branch>,
    pub gateway_skills: Vec<crate::credentials::Credential>,
    pub gateway_works: Vec<crate::credentials::Works>,
    pub market_work: Vec<crate::markets::Work>,
    pub buyer_orders: Vec<crate::markets::Sale>,
    pub market_attribution: Vec<crate::markets::Credit>,
    pub market_plans: Vec<crate::markets::Bid>,
    pub claims: Vec<crate::claims::Event>,
    pub grid_runoff: Vec<crate::grid_finance::Payment>,
    pub input_orders: Vec<crate::input_orders::Row>,
    pub processors: Vec<crate::materials::Processor>,
    pub processor_invoices: Vec<crate::materials::Invoice>,
    pub opportunities: Vec<crate::materials::Exposure>,
    pub prices: Vec<crate::participation::Price>,
    pub activities: Vec<crate::participation::Activity>,
    pub uses: Vec<crate::participation::Use>,
    pub utilities: Vec<crate::utilities::Month>,
    pub transactions: Vec<crate::journal::Payment>,
    pub instructions: Vec<crate::journal::Payment>,
    pub cash_checks: Vec<crate::journal::CashCheck>,
    pub tasks: Vec<crate::workload::Task>,
    pub automation: Vec<crate::automation::Record>,
    pub work: Vec<crate::residents::Work>,
    pub provision: Vec<crate::residents::Provision>,
    pub sourcing: Vec<crate::industry::Sourcing>,
    pub treasury: Vec<crate::treasury::Statement>,
    pub public_services: Vec<crate::services::Service>,
    pub domestic: Vec<crate::settlement::Domestic>,
    pub foreign: Vec<crate::settlement::Foreign>,
    pub industrial: Vec<crate::industry::Funding>,
    pub regions: Vec<crate::residents::Regional>,
    pub visitor_routes: Vec<crate::transport::Visit>,
    pub freight: Vec<crate::transport::Shipment>,
    pub transit_work: Vec<crate::transport::Work>,
    pub equipment: Vec<crate::equipment::Statement>,
    pub power_stations: Vec<crate::power::Account>,
    pub necessities: Vec<crate::necessities::Statement>,
    pub deliveries: Vec<crate::residents::Delivery>,
    pub household_sales: Vec<crate::residents::HouseholdSale>,
    pub benefits: Vec<crate::residents::Benefit>,
    pub personal_fx: Vec<crate::residents::PersonalFx>,
    pub works: Vec<Works>,
    pub years: Vec<Year>,
    pub months: Vec<Month>,
    pub lines: Vec<Line>,
    pub services: Vec<Outcome>,
    pub attainment: Vec<crate::participation::Attainment>,
    pub funding: Finance,
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
pub struct Score {
    pub id: u32,
    pub hdi: f64,
    pub basic: u32,
    pub wider: u32,
    pub household_bn: f64,
    pub net_fx_bn: f64,
    pub min_fx_bn: f64,
    pub service_fx_gap_bn: f64,
    pub peak_arrears_bn: f64,
    pub deferred_capital_bn: f64,
    pub exports_bn: f64,
    pub closing_debt_bn: f64,
    pub health_years_m: f64,
    pub completed_m: f64,
    pub logistics_bn: f64,
    pub max_km: f64,
    pub unassigned_bn: f64,
}
impl Score {
    pub fn feasible(&self) -> bool {
        self.basic == 0
            && self.min_fx_bn >= -1e-9
            && self.peak_arrears_bn <= 1e-9
            && self.service_fx_gap_bn <= 1e-9
    }
}
pub struct Country {
    pub joint_bids: Option<[f64; YEARS * 12]>,
    pub root: PathBuf,
    pub areas: Vec<Area>,
    pub plans: Vec<Plan>,
    pub inputs: crate::inputs::Inputs,
    pub grid: Grid,
}
impl Country {
    pub fn open(root: &Path, grid: Grid) -> Result<Self> {
        data::verify(root)?;
        grid.validate()?;
        let areas = data::load(root, "areas")?;
        let plans = places::plans(&areas)?;
        ensure!(
            grid.economy
                .local
                .keys()
                .all(|name| name == "Iraq" || areas.iter().any(|a| a.id == *name)),
            "unknown governorate"
        );
        crate::progress::validate_access(&grid.economy.transit_access, &areas)?;
        places::boundaries(root, &areas)?;
        let inputs = crate::inputs::Inputs::read(root, &grid.economy)?;
        grid.economy.evidence.validate(&inputs.lines)?;
        if let Some(rules) = &grid.economy.response {
            rules.validate(&inputs)?;
        }
        let mut country = Self {
            joint_bids: None,
            root: root.to_owned(),
            areas,
            plans,
            inputs,
            grid,
        };
        // Price the common work programme from the same unsolved inputs,
        // using the direct domestic offer in scripts/transit_work.py.
        // No workshop or supplier desk has opened in that comparison.
        let mut base = Ledger::default();
        crate::economy::settle::<true>(&country, REFERENCE & !3, &mut base);
        country.joint_bids = Some(std::array::from_fn(|i| {
            base.foreign[i].partnership_foreign_m / country.inputs.dev.foreign_share / 1000.
        }));
        Ok(country)
    }
    pub fn choice(&self, id: u32) -> Choice {
        Choice::decode(id, &self.grid)
    }
    pub fn evaluate(&self, id: u32) -> Score {
        crate::economy::settle::<false>(self, id, &mut Ledger::default())
    }
    pub fn replay(&self, id: u32) -> Result<(Score, Ledger)> {
        ensure!(id < COUNT, "invalid case");
        let mut book = Ledger::default();
        let score = crate::economy::settle::<true>(self, id, &mut book);
        audit(id % 32, &mut book.years, &book.months)?;
        crate::monthly::link(self, &mut book)?;
        crate::residents::regions(self, &mut book);
        crate::projects::regions(self, &mut book)?;
        crate::necessities::audit(self, &book)?;
        crate::residents::reconcile(&book, &self.grid.economy)?;
        crate::economy::reconcile(self, &book)?;
        crate::treasury::audit(&self.inputs.fiscal, &book)?;
        crate::claims::post(self, &mut book)?;
        crate::wallets::post(self, &mut book)?;
        self.inputs.services.audit(&book)?;
        self.inputs
            .markets
            .audit(&book, &self.grid.economy, &self.inputs.lines)?;
        crate::utilities::audit(&book)?;
        crate::power::audit(self, &book)?;
        crate::transport::audit(self, &book)?;
        crate::credentials::audit(&self.inputs, &self.grid.economy, &book)?;
        crate::construction::audit(&book, &self.inputs, &self.grid.economy)?;
        crate::materials::audit(&book, &self.grid.economy)?;
        crate::participation::attainment(self, &mut book, id)?;
        crate::participation::audit(&book)?;
        crate::equipment::audit(&book, &self.inputs.services.equipment)?;
        crate::settlement::audit(&book)?;
        crate::trade::post(&self.inputs, &self.grid.economy, &mut book)?;
        crate::annual::close(self, &mut book)?;
        crate::journal::post(&mut book, &self.grid.economy)?;
        book.national_accounts = crate::national_accounts::statements(self, &book)?;
        book.household_sales = self
            .inputs
            .basket
            .sales(&self.grid.economy, &book.deliveries)?;
        book.export_evidence = crate::evidence::pipeline(&self.grid.economy.evidence, &book);
        Ok((score, book))
    }
    pub fn verify(&self) -> Result<()> {
        for path in 0..PATHS as u32 {
            let id = REFERENCE - 31 + path;
            let (s, _) = self.replay(id)?;
            ensure!(
                s == self.evaluate(id),
                "summary and full ledger differ for {id}"
            );
        }
        Ok(())
    }
}
