//! National accounts at constant 2024 prices. The opening balance sheet is
//! inherited, so it has no simulated payroll, programme flows or debt service.
use crate::{
    construction,
    engine::{Country, Ledger, Month},
    participation::opening_consumption,
};
use anyhow::{Result, ensure};
use serde_json::{Value, json};

pub fn statements(c: &Country, b: &Ledger) -> Result<Vec<Value>> {
    let d = &c.inputs;
    let o = &d.design.opening;
    let e = &c.grid.economy;
    let plan = &d.design.build;
    let count = b.years.len();
    ensure!(
        b.prices.len() == 3 * (count + 1)
            && b.attainment.len() == count
            && b.months.len() == 12 * count
            && b.power_stations.len() == count,
        "incomplete source ledgers for national accounts"
    );
    let mut out = Vec::with_capacity(count + 1);
    let mut rail_committed = 0.;
    let mut rail_ready = 0.;
    let mut first_shortfall = None;
    let mut progress = Progress::default();
    let mut opening = crate::engine::Year::default();
    let stock = construction::stock(d, e);
    let total = opening_consumption(o.gdp);
    let upkeep = 0.07 * (o.plant() + 0.92 * o.oil);
    let household = total * 171813982599982. / 247052733225465.;
    opening.year = o.year;
    opening.real_gdp_bn = o.gdp;
    opening.household_bn = household;
    opening.public_bn = total - household;
    opening.residents_m = o.pop;
    opening.adequate_homes_stock = stock;
    opening.housing_gap = (o.pop * 1e6 / construction::size(d, e, 0) - stock).max(0.);
    opening.investment_bn = o.i;
    opening.capital_fx_bn = o.i * 0.5;
    opening.exports_bn = o.x;
    opening.legacy_bn = o.x;
    opening.oil_bn = o.oil;
    opening.net_non_crude_bn = o.x * 0.72;
    opening.imports_bn = o.imp;
    opening.closing_fx_bn = e.initial_reserves_bn;
    opening.upkeep_bn = upkeep;
    opening.renewal_paid_bn = upkeep.min(o.i);
    opening.supplier_capacity_bn = o.plant();
    for (i, y) in std::iter::once(&opening).chain(&b.years).enumerate() {
        let yr = y.year;
        let p = &b.prices[3 * i];
        ensure!(
            yr == o.year + i as u32 && p.year == yr,
            "wrong national calendar {yr}"
        );
        let size = construction::size(d, e, i);
        let consumption = y.household_bn + y.public_bn;
        let target = total * y.residents_m / o.pop * (1. + plan.floor_gain / 100.).powi(i as i32);
        let trade = y.exports_bn + y.oil_bn - y.imports_bn;
        let work = |id: &str| {
            b.works
                .iter()
                .find(|r| r.year == yr && r.id == id)
                .expect("audited works")
        };
        let products = b.trade.iter().filter(|r| r.year == yr);
        let activities = b.activities.iter().filter(|r| r.year == yr);
        let capital = products.clone().map(|r| r.investment_bn).sum::<f64>();
        let mut row = if i == 0 {
            json!({})
        } else {
            serde_json::to_value(y)?
        };
        let mut add = |v: Value| {
            row.as_object_mut()
                .unwrap()
                .extend(v.as_object().unwrap().clone())
        };
        if y.renewal_paid_bn < 0.999999 * y.upkeep_bn || consumption < target - 1e-5 {
            first_shortfall.get_or_insert(yr);
        }
        // Population levels enter directly. Changes do not identify the
        // underlying migration, births and deaths separately.
        add(json!({
            "population_case":"wpp2024","package":"build","currency":"2024 USD",
            "year":yr,"residents_m":y.residents_m,"household_size":size,"households_m":y.residents_m/size,
            "births_proxy":null,"deaths_proxy":null,"net_migration":null,
            "annual_real_gdp_bn":y.real_gdp_bn,"annual_real_consumption_bn":consumption,
            "household_bn":y.household_bn,"public_bn":y.public_bn,
            "annual_combined_use_per_resident_usd":1000.*consumption/y.residents_m,
            "annual_household_use_per_resident_usd":1000.*y.household_bn/y.residents_m,
            "inventory_bn":p.inventories_bn,"opening_adjustment_bn":p.opening_adjustment_bn,
            "investment_bn":y.investment_bn,"capital_imports_bn":y.capital_fx_bn,
            "upkeep_bn":y.upkeep_bn,"renewal_paid_bn":y.renewal_paid_bn,
            "protected_use_bn":target,"first_shortfall":first_shortfall,
            "domestic_capacity_bn":y.supplier_capacity_bn,
            "adequate_homes_stock":y.adequate_homes_stock,"remaining_gap":y.housing_gap,
            "retired_homes":y.retired_homes,"restored_homes":work("repairs").cumulative,
            "new_homes_completed_cumulative":work("homes").cumulative,
            "factory_limit_bn":(e.factory_output_usd_m2>0.).then_some(work("factories").operational*e.factory_output_usd_m2/1e9),
            "school_buildings_added_cumulative":work("schools").cumulative
        }));
        let export_fees = products.clone().map(|r| r.fees_bn).sum::<f64>()
            + b.months
                .iter()
                .filter(|m| m.year == yr)
                .map(|m| m.market_fx_m)
                .sum::<f64>()
                / 1000.;
        add(json!({
            "exports_bn":y.exports_bn,"legacy_bn":y.legacy_bn,"oil_bn":y.oil_bn,
            "fees_bn":export_fees,"inputs_bn":y.exports_bn-y.net_non_crude_bn-export_fees,
            "net_exports_bn":y.net_non_crude_bn,"service_exports_bn":y.service_exports_bn,
            "imports_bn":y.imports_bn,"trade_bn":trade,"closing_fx_bn":y.closing_fx_bn,
            "new_sales_bn":products.clone().map(|r|r.new_bn).sum::<f64>(),
            "repeat_sales_bn":products.clone().map(|r|r.repeat_bn).sum::<f64>(),
            "blocked_by_space_bn":products.clone().map(|r|r.blocked_by_space_bn).sum::<f64>(),
            "export_capital_bn":capital,"programmes_bn":y.programmes_bn,
            "tooling_bn":y.tooling_bn,"qualification_bn":y.qualification_bn,
            "annual_building_works_bn":(i!=0).then_some(y.annual_building_works_bn),
            "visitor_bn":activities.clone().map(|r|r.visitor_bn).sum::<f64>(),
            "licences_bn":activities.clone().map(|r|r.rights_bn).sum::<f64>(),
            "domestic_leisure_bn":crate::residents::accurate_sum(activities.clone().map(|r|r.households_bn+r.public_bn)),
            "plant_paid_bn":y.plant_paid_bn,"local_input_saving_bn":y.local_input_saving_bn,
            "works_share_pct":if i==0 {plan.build_share}else{y.works_share_pct},"housing_priority_pct":if yr<e.works_from{plan.priority}else{100.*e.housing_priority}
        }));
        ensure!(
            (y.real_gdp_bn
                - consumption
                - y.investment_bn
                - p.inventories_bn
                - p.opening_adjustment_bn
                - trade)
                .abs()
                < 1e-6,
            "national expenditure discrepancy {yr}"
        );
        if i == 0 {
            // No new programmes were tendered before month one. The historical
            // ten percent export allocation is the opening prosperity policy.
            add(
                json!({"home_bn":o.i-opening.renewal_paid_bn,"export_share_pct":10.,
                "use_imports_bn":o.imp-o.i*0.5-o.oil*0.08-o.x*0.28,
                "foreign_returns_bn":0.,"supplier_bn":0.,"replaced_bn":0.,
                "commissioned_output_bn":0.,"operations_gap_bn":0.,"operations_screen_bn":0.,
                "automation_bn":0.}),
            );
        } else {
            let t = i - 1;
            let ms = &b.months[12 * t..12 * i];
            let s = &b.power_stations[t];
            let a = &b.attainment[t];
            let end = &ms[11];
            let total = |f: fn(&Month) -> f64| ms.iter().map(f).sum::<f64>();
            let bn = |f: fn(&Month) -> f64| total(f) / 1000.;
            ensure!(
                s.year == yr
                    && a.year == yr
                    && ms
                        .iter()
                        .enumerate()
                        .all(|(j, m)| m.year == yr && m.month == 1 + j as u32),
                "national sources misaligned {yr}"
            );
            add(json!({
                "export_share_pct":e.export_fraction(yr)*100.,
                "export_stock_bn":products.clone().map(|r|r.active_cost_bn).sum::<f64>(),
                "common_export_stock_bn":products.clone().filter_map(|r|r.common_cost_bn).sum::<f64>(),
                "uncollected_bn":products.clone().map(|r|r.uncollected_bn).sum::<f64>(),
                "activity_queue_m":activities.clone().map(|r|r.capacity_queue_m).sum::<f64>(),
                "activity_unfunded_m":activities.map(|r|r.unfunded_m).sum::<f64>(),
                "wallet_orders_bn":bn(|m|m.ordinary_orders_m),"wallet_unfilled_bn":bn(|m|m.unfilled_orders_m),
                "basket_short_months":ms.iter().filter(|m|m.guarantee_gap_m>1e-7).count(),
                "producer_cash_bn":end.firm_cash_m/1000.,"issue_stock_bn":end.issue_stock_m/1000.,
                "treasury_oil_bn":bn(|m|m.oil_m),"nominal_purchases_bn":bn(|m|m.actual_purchases_m),
                "real_issue_bn":bn(|m|m.additional_local_m),"resident_savings_bn":end.savings_m/1000.,
                "bridge_debt_bn":end.bridge_debt_m/1000.,"bridge_unused_bn":end.bridge_unused_m/1000.,
                "bridge_interest_arrears_bn":end.bridge_interest_arrears_m/1000.,
                "bridge_principal_arrears_bn":end.bridge_principal_arrears_m/1000.,
                "minimum_fx_bn":ms.iter().map(|m|m.reserves_m).fold(f64::INFINITY,f64::min)/1000.,
                "empty_fx_months":ms.iter().filter(|m|m.reserves_m<1e-7).count(),
                "net_reserves_bn":y.closing_fx_bn-y.debt_bn,
                "net_financing_bn":bn(|m|m.net_financing_m)
            }));
            add(json!({
                "grid_capital_bn":s.capital_m/1000.,"grid_online_mw":s.online_mw,"grid_completed_mw":s.completed_mw,
                "grid_start_offer_mw":s.started_mw,
                "source_factory_exports_bn":y.exports_bn-y.legacy_bn-y.service_exports_bn,
                "grid_requested_mw":s.requested_mw,"grid_pipeline_mw":s.pipeline_mw,"grid_started_mw":s.started_mw,
                "service_exports_bn":y.service_exports_bn - bn(|m|m.programme_exports_m),
                "living_gap_bn":total(|m|m.living_gap_m)/1e3,
                "grid_retired_mw":s.retired_mw,"grid_build_fx_m":s.machinery_m,"grid_crew_h":s.installation_h,
                "grid_upkeep_m":s.upkeep_local_m+s.upkeep_fx_m,"grid_service_fx_m":s.upkeep_fx_m,
                "grid_operation_h":s.operating_h,"grid_advance_replacement_mw":s.advance_replacement_mw,
                "task_gwh":total(|m|m.task_gwh),"task_grid_gwh":total(|m|m.task_grid_gwh),
                "task_build_gwh":total(|m|m.task_build_gwh),"task_water_mm3":total(|m|m.task_water_mm3),
                "care_hire_h":total(|m|m.care_hire_h),"care_hire_bn":bn(|m|m.care_hire_pay_m),
                "service_reassigned_h":total(|m|m.reassigned_h),"contract_paid_h":total(|m|m.contract_paid_h),
                "programme_health_index":a.health_index,"programme_education_index":a.education_index,
                "programme_income_index":a.income_index,"hdi_goal":a.goal,
                "housing_gap_share":y.housing_gap*size/(y.residents_m*1e6),
                "travel_trips_m":y.visitor_trips_m
            }));
            let services = b.public_services.iter().filter(|r| r.year == yr);
            let tours = b.visitor_routes.iter().filter(|r| r.year == yr);
            let industrial = b.industrial.iter().filter(|r| r.year <= yr);
            let tech = b.automation.iter().filter(|r| r.year == yr);

            let rail = work("rail");
            let upgrade = rail
                .investment_bn
                .min((crate::transport::RAIL_REHAB_BN - rail_committed).max(0.));
            rail_committed += upgrade;
            rail_ready += b
                .works
                .iter()
                .filter(|w| w.id == "rail" && w.due_year == yr)
                .map(|w| w.investment_bn)
                .sum::<f64>();
            let controlled = tech.clone().map(|r| r.controlled_invoice_m).sum::<f64>();
            let quote = tech.clone().map(|r| r.equipment_fx_m).sum::<f64>();
            let foreign = tech.clone().map(|r| r.system_fx_m).sum::<f64>();
            let homes = work("homes");
            let housing_fx = homes.capital_fx_bn + work("repairs").capital_fx_bn;
            let finishing_fx =
                y.finishing_bn * crate::production::fill(housing_fx, y.housing_paid_bn);
            add(json!({
                "lease_bn":bn(|m|m.lease_m),
                "venture_exports_bn":bn(|m|m.venture_exports_m),
                "venture_foreign_bn":bn(|m|m.venture_foreign_m),
                "venture_tax_bn":bn(|m|m.venture_tax_paid_m),
                "venture_capital_bn":bn(|m|m.venture_capital_m),
                "venture_trial_bn":bn(|m|m.venture_trial_m),
                "venture_research_bn":bn(|m|m.venture_research_m),
                "venture_creators_bn":bn(|m|m.venture_creator_paid_m),
            }));
            add(json!({
                // No named project blocks in this continuously divisible grid bid.
                "grid_unmatched_mw":0.,
                "market_local_bn":bn(|m|m.market_local_m),
                "fallback_orders_bn":bn(|m|m.basket_fallback_m),
                "required_work_h":y.task_work_h-y.task_saved_h+y.task_support_h+total(|m|m.reassigned_h+m.care_hire_h),
                "task_setup_h":y.task_install_h+s.installation_h,
                "unpaid_claims_bn":end.guarantee_arrears_m/1e3,
                "rail_upgrade_bn":upgrade,
                "rail_reopened_km":if rail_ready+1e-9>=crate::transport::RAIL_REHAB_BN{crate::credentials::REOPENED_KM}else{0.},
                "attainment_bn":bn(|m|m.attainment_m),
                "local_module_bn":controlled/1e3,
                "local_order_share":if quote>0.{controlled/quote}else{0.},
                // The two-stage programme can rely on the lower of the
                // current and previous crew pools for follow-up work.
                "grid_followup_pool_h":(y.task_build_pool_h.min(b.years[t.saturating_sub(1)].task_build_pool_h)
                    - y.task_install_h - y.network_reserved_h).max(0.),
                "grid_peak_stage_h":s.started_mw*y.grid_stage_h_per_mw*d.utilities.stations.peak_stage(),
                "industrial_opened_bn":industrial.clone().filter(|r|r.opens==yr).map(|r|r.bought_m).sum::<f64>()/1e3,
                "industrial_pipeline_bn":industrial.filter(|r|r.opens>yr).map(|r|r.bought_m).sum::<f64>()/1e3,
                "care_peak_gwh":ms.iter().map(|m|m.care_requested_gwh).fold(0.,f64::max),
                "grid_prior_bn":s.prior_paid_m/1e3,
                "task_grid_imports_bn":s.imported_m/1e3+y.ai_fx_bn+y.robotics_fx_bn,
                "task_grid_equipment_bn":(s.machinery_m+quote)/1e3,
                "task_grid_upkeep_bn":(s.upkeep_local_m+s.upkeep_fx_m)/1e3+y.task_service_bn,
                "task_grid_service_fx_bn":s.upkeep_fx_m/1e3+y.task_service_fx_bn,
                "grid_closure_provision_m":s.closure_provision_m,
                "grid_unstarted_mw":(s.requested_mw-s.started_mw).max(0.),
                "ai_capital_bn":tech.clone().filter(|r|r.family=="ai").map(|r|r.capital_m).sum::<f64>()/1e3,
                "robotics_capital_bn":tech.clone().filter(|r|r.family=="robotics").map(|r|r.capital_m).sum::<f64>()/1e3,
                "equipment_fx_bn":foreign/1e3,
                "equipment_iraqi_bn":y.task_capital_bn-foreign/1e3,
                "repair_local_bn":tech.clone().map(|r|r.repair_local_m).sum::<f64>()/1e3,
                "managed_ai_h":tech.clone().filter(|r|r.family=="ai").map(|r|r.managed_h).sum::<f64>(),
                "managed_robot_h":tech.clone().filter(|r|r.family=="robotics").map(|r|r.managed_h).sum::<f64>(),
                "installed_task_h":tech.map(|r|r.installed_h).sum::<f64>(),
                "travel_sales_bn":tours.clone().map(|r|r.sales_bn).sum::<f64>(),
                "travel_investment_bn":tours.clone().map(|r|r.capital_bn).sum::<f64>(),
                "travel_rooms":tours.map(|r|r.open_rooms).sum::<f64>()
            }));
            add(json!({
                "contract_cost_bn":services.clone().map(|r|r.cost_m).sum::<f64>()/1e3,
                "contract_fx_bn":services.clone().map(|r|r.imports_m).sum::<f64>()/1e3,
                "contract_voluntary_h":services.clone().map(|r|r.voluntary_h).sum::<f64>(),
                "contract_gwh":services.clone().map(|r|r.power_gwh).sum::<f64>(),
                "contract_mm3":services.clone().map(|r|r.water_mm3).sum::<f64>(),
                "service_tools_bn":services.clone().map(|r|r.tool_order_m).sum::<f64>()/1e3,
                "service_routine_h":services.clone().map(|r|r.routine_h).sum::<f64>(),
                "service_automation_bn":services.map(|r|r.automation_m).sum::<f64>()/1e3,
                "operations_gap_bn":b.works.iter().filter(|r|r.year==yr).map(|r|r.uncovered_bn).sum::<f64>(),
                "operations_screen_bn":b.works.iter().filter(|r|r.year==yr).map(|r|r.operating_screen_bn).sum::<f64>(),
                "housing_fx_bn":housing_fx,"housing_local_iqd_bn":(y.housing_paid_bn-housing_fx)*e.iqd_per_usd,
                "finishing_fx_bn":finishing_fx,"finishing_local_iqd_bn":(y.finishing_bn-finishing_fx)*e.iqd_per_usd,
                "resident_share":end.dividend_rate,
                "hdi_programme":a.hdi,"hdi_programme_gap":a.gap
            }));
            add(progress.advance(c, b, t));
            for id in ["schools", "campuses", "beds", "clinics"] {
                let w = work(id);
                add(
                    json!({format!("open_{id}"):w.operational,format!("{id}_investment_bn"):w.investment_bn}),
                );
            }
            // Flow fields use the same name in monthly millions and annual billions.
            macro_rules! flows {($($key:ident),+ $(,)?) => {$({
                let key=stringify!($key).strip_suffix("_m").unwrap();
                add(json!({format!("{key}_bn"):bn(|m|m.$key)}));
            })+}}
            flows!(
                sales_investment_m,
                sales_machinery_m,
                programme_capital_m,
                payroll_netted_m,
                local_order_m,
                household_unmet_m,
                programme_exports_m,
                source_extra_capital_m,
                source_raw_m,
                source_advanced_m,
                source_saved_m,
                source_export_saving_m,
                source_machine_saving_m,
                source_service_saving_m,
                source_household_saving_m,
                source_delivered_m,
                source_qualified_m,
                source_spare_m,
                source_factory_orders_m,
                source_household_orders_m,
                source_service_orders_m,
                source_business_orders_m,
                use_imports_m,
                replaced_m,
                guarantee_m,
                issued_m,
                retired_m,
                denied_m,
                resident_distribution_m,
                partnership_m,
                partnership_local_m,
                partnership_foreign_m,
                partnership_domestic_m,
                environment_m,
                science_m,
                technology_m,
                culture_m,
                worker_rights_m,
                worker_bridge_m,
                worker_payroll_m,
                local_household_m,
                local_public_m,
                local_investment_m,
                domestic_value_m,
                net_export_fx_m,
                consumer_imports_m,
                operating_imports_m,
                essential_gap_m,
                industrial_requested_m,
                industrial_imports_m,
                industrial_deferred_m,
                industrial_reallocated_m,
                bridge_draw_m,
                bridge_interest_due_m,
                bridge_scheduled_m,
                bridge_principal_m,
                bridge_interest_m,
                service_tool_bid_m,
                market_fx_m,
                foreign_returns_m
            );
        }
        out.push(row);
    }
    Ok(out)
}

/// Opportunities are measured in the hours of equivalent service before
/// automation. Paid and volunteered time use actual assignments instead.
#[derive(Default)]
struct Progress {
    health: f64,
    schools: f64,
    adult: f64,
    target: f64,
    education: [f64; 2],
}
impl Progress {
    fn advance(&mut self, c: &Country, b: &Ledger, t: usize) -> Value {
        let d = &c.inputs;
        let p = &b.programme_annual[t];
        let y = &b.years[t];
        let adults = p.working_age + p.older;
        let services = b.public_services.iter().filter(|r| r.year == y.year);
        let mut offered = [0.; 4];
        let mut actual = [0.; 4];
        let mut voluntary = 0.;
        for r in services {
            voluntary += r.voluntary_h;
            let i = match r.family.as_str() {
                "care" => 0,
                "learning" => 1,
                "culture" | "heritage" => 2,
                "civic" => 3,
                _ => continue,
            };
            let unit = d.services.reference_hours(r);
            offered[i] += unit * r.ordered;
            actual[i] += unit * r.delivered;
        }
        let delivery = |i: usize| {
            if offered[i] > 0. {
                (actual[i] / offered[i]).min(1.)
            } else {
                0.
            }
        };
        let need = d.services.care_hours(p.children / (p.children + adults)) * 52.;
        let care_share = if c
            .grid
            .economy
            .response
            .as_ref()
            .is_some_and(|r| r.care_orders.contains_key(&y.year))
        {
            let demand = b
                .months
                .iter()
                .filter(|m| m.year == y.year)
                .map(|m| m.care_need_h)
                .sum::<f64>();
            if demand > 0. { actual[0] / demand } else { 0. }
        } else {
            actual[0] / adults / need
        };
        let paid = p.employment * 1600. / adults;
        let reach = |id: &str| {
            let target = d.sites.iter().find(|s| s.id == id).unwrap().quantity;
            let served = b
                .works
                .iter()
                .find(|r| r.year == y.year && r.id == id)
                .unwrap()
                .operational;
            crate::production::fill(served, target)
        };
        let ready = p.water_fulfilled.min(p.service_funded).min(p.covered);
        let clinics = reach("clinics").min(reach("beds"));
        let health = clinics * ready.min(delivery(0));
        let target = clinics * ready.min(care_share);
        let learn = reach("schools").min(reach("campuses")) * ready.min(delivery(1));
        let a = &d.dev.iraq;
        let goals = &d.dev.reference_outcomes;
        let income = libm::log(y.gni_ppp_proxy.clamp(100., 75000.) / 100.) / libm::log(750.);
        let scale = |effect: f64, progress: f64| {
            let life = a.life_years + (goals.life_years - a.life_years) * progress.min(1.) * effect;
            let school = a.expected_school_years
                + (goals.expected_school_years - a.expected_school_years)
                    * self.schools.min(1.)
                    * effect;
            let adult = a.mean_school_years
                + (goals.mean_school_years - a.mean_school_years) * self.adult.min(1.) * effect;
            let hi = ((life - 20.) / 65.).clamp(0., 1.);
            let ei = ((school / 18.).clamp(0., 1.) + (adult / 15.).clamp(0., 1.)) / 2.;
            (life, school, adult, hi, ei, libm::cbrt(hi * ei * income))
        };
        let (life, school, adult, hi, ei, hdi) = scale(1., self.health);
        let target_score = scale(1., self.target);
        let result = json!({
            "care_need_h":need,"care_target_h":need,"care_provided_h":actual[0]/adults,
            "care_need_share":care_share,"care_target_share":care_share,
            "learning_provided_h":actual[1]/adults,"cultural_provided_h":actual[2]/adults,"civic_provided_h":actual[3]/adults,
            "paid_h_per_adult":paid,"voluntary_h_per_adult":voluntary/adults,"recorded_h_per_adult":paid+voluntary/adults,
            "target_health_delivery":target,"target_progress":self.target,"life_years_target":target_score.0,"hdi_care_target":target_score.5,
            "care_delivery":delivery(0),"learning_delivery":delivery(1),"health_delivery":health,"education_delivery":learn,
            "prior_education":self.education[0],"education_two_years_ago":self.education[1],
            "health_progress":self.health,"school_progress":self.schools,"adult_progress":self.adult,
            "life_years":life,"expected_school_years":school,"mean_school_years":adult,
            "health_index":hi,"education_index":ei,"income_index":income,
            "hdi_conditional":hdi,"hdi_gap":(b.attainment[t].goal-hdi).max(0.),
            "hdi_income_only":scale(0.,self.health).5,"hdi_half_response":scale(0.5,self.health).5
        });
        // Current provision first affects outcomes next year. The adult
        // calculation waits two additional school years.
        let years = crate::engine::YEARS as f64;
        self.health += health / years;
        self.target += target / years;
        self.schools += learn / years;
        self.adult += self.education[1] / years;
        self.education = [learn, self.education[0]];
        result
    }
}
