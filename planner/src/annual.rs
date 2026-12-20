//! Nationwide programme statements. Add flows over exactly twelve
//! settlements and report closing balances once, including December arrears.
use crate::engine::{Country, Ledger};
use crate::production::fill;
use anyhow::{Result, ensure};
use serde::Serialize;
#[derive(Serialize, Default)]
pub struct Statement {
    // Keep inactive industry and host accounts separate from the
    // integrated programme's projects and task automation.
    pub milk_chilled_t: f64,
    pub milk_saved_t: f64,
    pub sorted_debris_t: f64,
    pub road_base_t: f64,
    pub rejects_t: f64,
    pub freight_handled_t: f64,
    pub supplier_loss: f64,
    pub ai_power: f64,
    pub ai_quality: f64,
    pub ai_renewal: f64,
    pub ai_reserve: f64,
    pub external_gap: f64,
    pub ai_displaced: f64,
    pub ai_output: f64,
    pub ai_wages: f64,
    pub ai_prices: f64,
    pub ai_profit: f64,
    pub ai_shorter: f64,
    pub pet: f64,
    pub hdpe: f64,
    pub rail: f64,
    pub ai_net_profit: f64,
    pub ai_training: f64,
    pub price_relief: f64,
    pub lost_build_jobs: f64,
    pub private_m: f64,
    pub chain_jobs: f64,
    pub shade_active_m2: f64,
    pub workshop_wage_premium_m: f64,
    pub cancelled_m: f64,
    pub desal_gwh: f64,
    pub lease_m: f64,
    pub treasury_credit_m: f64,
    pub blocked_m: f64,
    pub care_places: f64,
    pub outage_jobs: f64,
    pub ceiling: f64,
    pub legacy: f64,
    pub switches: f64,
    pub kcal_per_m3: f64,
    pub funded_extra_m: f64,
    pub survey_difference_m: f64,
    pub export_claim_m: f64,
    pub ready_fraction: f64,
    pub reliable_iqd: f64,
    pub deferred_programme_m: f64,
    pub unallocated_programme_m: f64,
    // This projection supplies levels and an age structure only. A
    // population change cannot identify any of these individual flows.
    pub births: Option<f64>,
    pub deaths: Option<f64>,
    pub migration: Option<f64>,
    pub population_residual: f64,
    pub household_gap: f64,
    pub survey_gap: f64,
    pub energy_relief: f64,
    pub food_relief: f64,
    pub bill_relief: f64,
    pub per_person: f64,
    pub fees: f64,
    pub entrants: f64,
    pub exits: f64,
    pub worst_group: &'static str,
    pub group_margin_usd: f64,
    pub worst_area: String,
    pub area_change_usd: f64,
    pub price_index: f64,
    pub real_income: f64,
    pub low_cash: f64,
    pub low_basket: f64,
    pub low_real: f64,
    pub low_margin: f64,
    pub distribution_usd: f64,
    pub beneficial_m: f64,
    pub beneficial_usd_person: f64,
    pub visitor_turned_away: f64,
    pub oil_price: f64,
    pub recurring_fx_m: f64,
    pub new_net_fx_m: f64,
    pub guarantee_arrears_m: f64,
    pub service_powered: f64,
    pub stress: f64,
    pub essential: f64,
    pub workforce: f64,
    pub paid_care_places: f64,
    pub additional_participants: f64,
    pub employment: f64,
    pub unemployment: f64,
    pub offered_jobs: f64,
    pub accepted_jobs: f64,
    pub net_jobs: f64,
    pub displaced: f64,
    pub income_at_risk_m: f64,
    pub wage_cover: f64,
    pub service_jobs: f64,
    pub service_target_m: f64,
    pub access: f64,
    pub service_unfunded_m: f64,
    pub service_funded: f64,
    pub water_fulfilled: f64,
    pub farm_water: f64,
    pub usable_hours_m2: f64,
    pub peak_month: f64,
    pub oil_volume: f64,
    pub nonfarm_sales: f64,
    pub crop_receipts_usd_m3: f64,
    pub visitor_local_m: f64,
    pub peak_nights: f64,
    pub repaired: f64,
    pub clearances: f64,
    pub city: f64,
    pub host: f64,
    pub substitute: f64,
    pub private_availability: f64,
    pub denied_m: f64,
    pub apprentices: f64,
    pub ai_users: f64,
    pub ai_cost: f64,
    pub forgone_junior: f64,
    pub joint_access: Option<f64>,
    pub savings_draw: f64,
    pub actual_spending: f64,
    pub va: f64,
    pub import_orders_m: f64,
    pub protected_m: f64,
    pub service_order_m: f64,
    pub common_dividend_m: f64,
    pub physical_gap_m: f64,
    pub real_shortage_m: f64,
    pub deferred_investment_m: f64,
    pub technology_return_m: f64,
    pub year: u32,
    pub package: &'static str,
    pub scenario: &'static str,
    pub rights: &'static str,
    pub ownership: f64,
    pub first_gap_month: Option<u32>,
    pub first_deficit: Option<String>,
    pub worst_cash_group: Option<&'static str>,
    pub fx: f64,
    pub exports: f64,
    pub training: f64,
    pub overlap: f64,
    pub protection: f64,
    pub fx_capital: f64,
    pub sales_investment_m: f64,
    pub sales_machinery_m: f64,
    pub investment_m: f64,
    pub issued_m: f64,
    pub claim_issue_m: f64,
    pub family_retired_m: f64,
    pub family_issue_m: f64,
    pub family_orders_m: f64,
    pub public_retired_m: f64,
    pub merchant_retired_m: f64,
    pub tracked_wages_m: f64,
    pub tracked_spent_m: f64,
    pub savings_orders_m: f64,
    pub retired_m: f64,
    pub bank_loss: f64,
    pub service_gap: f64,
    pub financing: f64,
    pub revenue: f64,
    pub existing: f64,
    pub service_paid_m: f64,
    pub programme_tax_m: f64,
    pub oil_receipts_m: f64,
    pub crude_m: f64,
    pub oil_cost_m: f64,
    pub tax_m: f64,
    pub unmet_service_m: f64,
    pub unpaid_salary_m: f64,
    pub unmet_essentials_m: f64,
    pub experiences_m: f64,
    pub voluntary_saving_m: f64,
    pub enterprise_saving_m: f64,
    pub contract: f64,
    pub held: f64,
    pub operating_reserve: f64,
    pub draw: f64,
    pub fund: f64,
    pub renewal: f64,
    pub public_renewal: f64,
    pub renewal_due: f64,
    pub lapsed: f64,
    pub maintenance_deferred: f64,
    pub unprovided: f64,
    pub worker: f64,
    pub unsubsidised: f64,
    pub operating_gap: f64,
    pub places: f64,
    pub visitor_nights: f64,
    pub cultural_visits: f64,
    pub food_saved: f64,
    pub food_rebate_m: f64,
    pub discharge: f64,
    pub solar: f64,
    pub digital_exports_m: f64,
    pub substitution_m: f64,
    pub desal_mm3: f64,
    pub brine_mm3: f64,
    pub gas_gwh: f64,
    pub active_capital_m: f64,
    pub population: f64,
    pub children: f64,
    pub working_age: f64,
    pub older: f64,
    pub households_m: f64,
    pub household_size: f64,
    pub income: f64,
    pub bank_cash: f64,
    pub debt: f64,
    pub reserves: f64,
    pub arrears: f64,
    pub additional_grid_m: f64,
    pub grid_debt_m: f64,
    pub public_debt_total_m: f64,
    pub workshop_sales_m: f64,
    pub workshop_jobs: f64,
    pub project_overdue_m: f64,
    pub committed: f64,
    pub dividend: f64,
    pub capital_per_person: f64,
    pub water: f64,
    pub water_short: f64,
    pub unserved_gwh: f64,
    pub load: f64,
    pub reliability: f64,
    pub peak_short_gwh: f64,
    pub peak_water_short_mm3: f64,
    pub equipment_local: f64,
    pub equipment_price: f64,
    pub equipment_saving_m: f64,
    pub equipment_renewal_m: f64,
    pub equipment_idle: f64,
    pub equipment_rival: f64,
    pub payroll_m: f64,
    pub salary_arrears_m: f64,
    pub guarantee_due_m: f64,
    pub guarantee_paid_m: f64,
    pub guarantee_catchup_m: f64,
    pub family_iqd: f64,
    pub real_family_iqd: f64,
    pub tracked_saved_m: f64,
    pub outside_stock_m: f64,
    pub retail_index: f64,
    pub inflation: f64,
    pub real_credit_iqd: f64,
    pub savings_spent_m: f64,
    pub issue_stock_m: f64,
    pub guarantee_gap_m: f64,
    pub living_gap_m: f64,
    pub guarantee_iqd: f64,
    pub required_iqd: f64,
    pub choice_iqd: f64,
    pub direct: f64,
    pub cash: f64,
    pub covered: f64,
    pub cash_failed_people: f64,
    pub cash_failed_households: f64,
    pub access_unknown_people: f64,
    pub access_unknown_households: f64,
    pub worst_gap_iqd: f64,
    pub oil_due_m: f64,
    pub support_paid_m: f64,
}
pub fn close(c: &Country, b: &mut Ledger) -> Result<()> {
    ensure!(b.programme_annual.is_empty(), "duplicate annual settlement");
    for (t, y) in b.years.iter().enumerate() {
        let year = y.year;
        let p = &b.provision[12 * t];
        let residual = p.children + p.working_age + p.older - p.people;
        ensure!(
            residual.abs() < 1e-6,
            "unbalanced age distribution in {year}"
        );
        b.months[12 * t].population_residual = residual;
        let ms = &b.months[12 * t..12 * (t + 1)];
        let ts = &b.treasury[12 * t..12 * (t + 1)];
        let us = &b.utilities[12 * t..12 * (t + 1)];
        // A policy can make a reporting label empty. Only count the
        // statements actually issued this year and verify the full population.
        let hs = &b.households[b.households.partition_point(|r| r.year < year)
            ..b.households.partition_point(|r| r.year <= year)];
        let statements = &b.statements[b.statements.partition_point(|r| r.year < year)
            ..b.statements.partition_point(|r| r.year <= year)];
        ensure!(
            !hs.is_empty()
                && (hs.iter().map(|r| r.people).sum::<f64>() - p.people).abs() < 1e-5
                && statements.len() == 12 * hs.len()
                && statements
                    .chunks_exact(hs.len())
                    .enumerate()
                    .all(|(m, rows)| rows.iter().all(|r| r.month == m as u32 + 1)
                        && (rows.iter().map(|r| r.people).sum::<f64>() - p.people).abs() < 1e-5),
            "incomplete household book {year}"
        );
        let fs: Vec<_> = b.firms.iter().filter(|r| r.year == year).collect();
        let projects = &b.project_funding[t];
        let equipment = &b.equipment[t];
        let people = p.people;
        let size = y.residents_m / p.households_m;
        let last = &ms[11];
        let fiscal = &ts[11];
        let scale = ms[0].rate / (12. * y.residents_m);
        let rate = ms[0].rate * 1e6;
        let due = statements
            .iter()
            .map(|r| r.required_iqd * r.people)
            .sum::<f64>()
            / rate;
        let paid = ms.iter().map(|r| r.current_issue_m).sum::<f64>();
        let direct = ms.iter().map(|r| r.direct_service_m).sum::<f64>();
        let gap = statements
            .iter()
            .map(|r| r.no_earnings_gap_iqd * r.people)
            .sum::<f64>()
            / rate;
        let total = due + direct;
        let failed = hs
            .iter()
            .filter(|h| h.months_short > 0)
            .map(|h| h.people)
            .sum::<f64>();
        let worst = hs
            .iter()
            .filter(|h| h.people > 0.)
            .reduce(|a, z| {
                if z.zero_earnings_gap_iqd_month > a.zero_earnings_gap_iqd_month {
                    z
                } else {
                    a
                }
            })
            .unwrap();
        let load = us
            .iter()
            .map(|u| {
                u.initial_load_gwh
                    + u.task_surplus_gwh
                    + u.build_surplus_gwh
                    + u.shop_surplus_gwh
                    + u.care_grid_gwh
            })
            .sum::<f64>();
        let unserved = us.iter().map(|u| u.unserved_gwh).sum::<f64>();
        let first_gap_month = statements
            .chunks_exact(hs.len())
            .position(|chunk| {
                chunk
                    .iter()
                    .map(|r| r.no_earnings_gap_iqd * r.people)
                    .sum::<f64>()
                    / rate
                    > 1e-7
            })
            .map(|i| i as u32 + 1);
        ensure!(
            total > 0. && (due - paid - gap).abs() < 1e-6 + 1e-10 * due,
            "unbalanced annual order {year}"
        );
        let delivered = |name: &str| {
            fs.iter()
                .filter(|r| r.id == name)
                .map(|r| r.delivered)
                .sum::<f64>()
        };
        let paid_care_places = delivered("care");
        let workforce = ms[0].care_workforce_fte;
        let employment = ms.iter().map(|m| m.paid_jobs).sum::<f64>() / 12.;
        let active_jobs = fs.iter().map(|r| r.jobs + r.install_jobs).sum::<f64>();
        let displaced = (active_jobs - ms[0].programme_net_jobs).max(0.);
        let wage = c
            .grid
            .economy
            .annual_wage_usd
            .unwrap_or(c.inputs.fiscal.wage);
        let tasks = b.tasks.iter().filter(|r| r.year == year);
        let service_paid = ms.iter().map(|m| m.service_paid_m).sum::<f64>();
        let target = ms.iter().map(|m| m.service_target_m).sum::<f64>();
        let spent = ms.iter().map(|m| m.private_use_m).sum::<f64>();
        let denied = ms.iter().map(|m| m.denied_m).sum::<f64>();
        let farm = ms.iter().map(|m| m.farm_mm3).sum::<f64>();
        let water = ms.iter().map(|m| m.water_need_mm3).sum::<f64>();
        // First month at peak electrical shortage, including its coincident water shortage.
        let peak = ms
            .iter()
            .reduce(|p, m| {
                if m.unserved_gwh > p.unserved_gwh {
                    m
                } else {
                    p
                }
            })
            .unwrap();
        // Compare an annual basket with income at the same local prices.
        // Regional incidence is measured against the opening area register.
        let low = &hs[0];
        let margin = |h: &crate::wallets::Annual| h.income_usd_person - h.spending_usd_person;
        let group = hs
            .iter()
            .min_by(|a, z| margin(a).total_cmp(&margin(z)))
            .unwrap();
        let change = |r: &crate::projects::Region| r.household_change_m * 1e6 / r.residents_2024;
        let area = b
            .programme_regions
            .iter()
            .filter(|r| r.year == year && r.residents_2024 > 0.)
            .min_by(|a, z| change(a).total_cmp(&change(z)))
            .ok_or_else(|| anyhow::anyhow!("missing regional accounts {year}"))?;
        let relief = crate::wallets::Relief::invoices(c, fs.iter().copied());
        let bill_relief = hs
            .iter()
            .map(|h| h.bill_relief_usd_person * h.people / 1e6)
            .sum::<f64>();
        ensure!(
            (bill_relief
                - relief.total()
                - equipment.saved_m
                - hs.iter().map(|h| h.rebate_m).sum::<f64>())
            .abs()
                < 1e-6,
            "household relief {year}"
        );
        let dividend = ms
            .iter()
            .map(|m| m.programme_dividend_m + m.common_dividend_m + m.resident_distribution_m)
            .sum::<f64>();
        let beneficial_m = fs
            .iter()
            .map(|f| f.capital_stock_m * f.ownership)
            .sum::<f64>();
        let recurring_fx_m = fs.iter().map(|r| r.operating_fx).sum::<f64>();
        let fx_capital = ms.iter().map(|r| r.programme_machinery_m).sum::<f64>();
        let legacy = ms.iter().map(|m| m.legacy_m).sum::<f64>();
        let essential = y.opening_essential;
        let cereal =
            c.inputs.projects.cereal_t * ms.iter().map(|m| m.crop_ratio).sum::<f64>() / 12.;
        let row = Statement {
            births: None,
            deaths: None,
            migration: None,
            population_residual: ms.iter().map(|m| m.population_residual).sum(),
            ceiling: ms.iter().map(|m| m.ceiling_m).sum(),
            legacy,
            unallocated_programme_m: legacy,
            deferred_programme_m: y.deferred_programme_m,
            switches: ms.iter().map(|m| m.switches).sum(),
            milk_chilled_t: delivered("dairy"),
            sorted_debris_t: delivered("aggregate"),
            freight_handled_t: delivered("freight"),
            ai_power: ms.iter().map(|m| m.ai_gwh).sum(),
            cancelled_m: ms.iter().map(|m| m.cancelled_m).sum(),
            desal_gwh: ms.iter().map(|m| m.desal_gwh).sum(),
            lease_m: ms.iter().map(|m| m.lease_m).sum(),
            treasury_credit_m: ms.iter().map(|m| m.treasury_credit_m).sum(),
            blocked_m: ms.iter().map(|m| m.blocked_m).sum(),
            care_places: c
                .inputs
                .projects
                .grants(ms.iter().map(|m| m.programme_protection_m).sum()),
            outage_jobs: y.outage_jobs,
            kcal_per_m3: (cereal + fs.iter().map(|r| r.food_saved_t).sum::<f64>()) * 3.3
                / farm.max(1.),
            survey_difference_m: ms.iter().map(|m| m.household_gap_m).sum(),
            export_claim_m: b
                .trade
                .iter()
                .filter(|r| r.year == year)
                .filter_map(|r| r.common_cost_bn)
                .sum::<f64>()
                * 1000.,
            funded_extra_m: ms.iter().map(|m| m.extra_paid_m).sum(),
            ready_fraction: ms.iter().map(|m| m.ready_fraction).sum::<f64>() / 12.,
            reliable_iqd: ms
                .iter()
                .map(|m| m.recurring_room_m)
                .fold(f64::INFINITY, f64::min)
                * 1e6
                * c.grid.economy.iqd_per_usd
                / p.people,
            household_gap: ms.iter().map(|m| m.household_gap_m).sum(),
            survey_gap: ms.iter().map(|m| m.unmet_survey_m).sum(),
            entrants: ms.iter().map(|m| m.entrants).sum(),
            exits: ms.iter().map(|m| m.exits).sum(),
            energy_relief: relief.energy,
            food_relief: relief.food,
            fees: relief.fees,
            bill_relief,
            per_person: bill_relief / y.residents_m,
            worst_group: group.group,
            group_margin_usd: margin(group),
            worst_area: area.area.clone(),
            area_change_usd: change(area),
            price_index: hs.iter().map(|h| h.price_index * h.people).sum::<f64>() / people,
            real_income: hs.iter().map(|h| h.real_income_usd * h.people).sum::<f64>() / people,
            low_cash: low.income_usd_person,
            low_basket: low.basket_usd,
            low_real: low.real_income_usd,
            low_margin: low.cash_after_basket_usd,
            distribution_usd: dividend / y.residents_m,
            beneficial_m,
            beneficial_usd_person: beneficial_m / y.residents_m,
            visitor_turned_away: fs.iter().filter_map(|f| f.denied_visits).sum(),
            oil_price: peak.oil_price,
            recurring_fx_m,
            new_net_fx_m: fs
                .iter()
                .map(|r| r.visitor_exports + r.digital_exports + r.substitution)
                .sum::<f64>()
                - recurring_fx_m
                - fx_capital,
            guarantee_arrears_m: last.guarantee_arrears_m,
            service_powered: fill(
                ms.iter()
                    .map(|m| m.service_paid_m.min(m.service_target_m) * m.essential_ratio)
                    .sum(),
                target,
            ),
            stress: ms.iter().map(|m| m.water_stress).sum::<f64>() / 12.,
            essential,
            workforce,
            paid_care_places,
            additional_participants: c
                .inputs
                .projects
                .participants(paid_care_places, p.working_age),
            employment,
            unemployment: if workforce > 0. {
                1. - employment / workforce
            } else {
                0.
            },
            offered_jobs: last.offered_jobs,
            accepted_jobs: last.accepted_jobs,
            net_jobs: ms[0].programme_net_jobs,
            displaced,
            income_at_risk_m: displaced * wage / 1e6,
            wage_cover: fill(
                active_jobs + ms.iter().map(|m| m.programme_protection_m).sum::<f64>() * 1e6 / wage,
                displaced,
            ),
            service_jobs: projects.service_jobs,
            service_target_m: target,
            access: fill(direct, target),
            service_unfunded_m: (target - service_paid).max(0.),
            service_funded: fill(service_paid, target),
            water_fulfilled: fill(
                water - ms.iter().map(|m| m.water_short_mm3).sum::<f64>(),
                water,
            ),
            farm_water: farm,
            usable_hours_m2: fs.iter().map(|r| r.comfort).sum(),
            peak_month: peak.month as f64,
            oil_volume: peak.oil_volume,
            nonfarm_sales: fs
                .iter()
                .filter(|r| !matches!(r.id, "crops" | "dates" | "battery"))
                .map(|r| r.fee)
                .sum(),
            crop_receipts_usd_m3: fs
                .iter()
                .filter(|r| matches!(r.id, "dates" | "crops"))
                .map(|r| r.fee)
                .sum::<f64>()
                / farm.max(1.),
            visitor_local_m: fs
                .iter()
                .filter(|r| r.id == "tourism")
                .map(|r| r.fee - r.upkeep - r.commission - r.wages)
                .sum(),
            peak_nights: fs.iter().map(|r| r.peak_visits).sum(),
            repaired: delivered("repair"),
            clearances: delivered("customs"),
            city: c.inputs.utilities.city_cash_m(t),
            host: c.inputs.utilities.district[t].city_records_host_cost_usd,
            substitute: ms.iter().map(|m| m.substituted_t).sum(),
            private_availability: fill(spent, spent + denied),
            denied_m: denied,
            apprentices: b
                .applications
                .iter()
                .filter(|r| r.year == year)
                .map(|r| r.seats)
                .sum(),
            ai_users: tasks.clone().map(|r| r.users).sum(),
            ai_cost: tasks.clone().map(|r| r.cost_m).sum(),
            forgone_junior: tasks.map(|r| r.lost_entry_roles).sum(),
            joint_access: None,
            savings_draw: ms.iter().map(|m| m.savings_draw_m).sum(),
            actual_spending: ms.iter().map(|m| m.actual_purchases_m).sum(),
            va: ms.iter().map(|m| m.goods_and_services_va_m).sum(),
            import_orders_m: ms.iter().map(|m| m.import_orders_m).sum(),
            protected_m: ms.iter().map(|m| m.protected_m).sum(),
            service_order_m: ms.iter().map(|m| m.service_order_m).sum(),
            common_dividend_m: ms.iter().map(|m| m.common_dividend_m).sum(),
            physical_gap_m: ms.iter().map(|m| m.physical_gap_m).sum(),
            real_shortage_m: ms.iter().map(|m| m.real_shortage_m).sum(),
            deferred_investment_m: ms.iter().map(|m| m.deferred_investment_m).sum(),
            technology_return_m: ms.iter().map(|m| m.technology_return_m).sum(),
            year,
            package: "integrated",
            scenario: "reference",
            ownership: 1.,
            rights: "limited",
            first_gap_month,
            first_deficit: b.months[..12 * (t + 1)]
                .iter()
                .find(|m| m.guarantee_gap_m > 1e-7)
                .map(|m| format!("{}-{:02}", m.year, m.month)),
            // Do not name a group on a rounding residual when every claim cleared.
            worst_cash_group: first_gap_month.map(|_| worst.group),
            fx: ms.iter().map(|r| r.imports_m).sum::<f64>(),
            exports: ms.iter().map(|r| r.exports_m).sum::<f64>(),
            training: ms.iter().map(|r| r.programme_training_m).sum::<f64>(),
            overlap: ms.iter().map(|r| r.programme_overlap_m).sum::<f64>(),
            protection: ms.iter().map(|r| r.programme_protection_m).sum::<f64>(),
            fx_capital,
            sales_investment_m: ms.iter().map(|r| r.sales_investment_m).sum::<f64>(),
            sales_machinery_m: ms.iter().map(|r| r.sales_machinery_m).sum::<f64>(),
            investment_m: ms.iter().map(|r| r.investment_m).sum::<f64>(),
            issued_m: ms.iter().map(|r| r.issued_m).sum::<f64>(),
            claim_issue_m: ms.iter().map(|r| r.claim_issue_m).sum::<f64>(),
            family_retired_m: ms.iter().map(|r| r.family_retired_m).sum::<f64>(),
            family_issue_m: ms.iter().map(|r| r.family_issue_m).sum::<f64>(),
            family_orders_m: ms.iter().map(|r| r.family_orders_m).sum::<f64>(),
            public_retired_m: ms.iter().map(|r| r.public_retired_m).sum::<f64>(),
            merchant_retired_m: ms.iter().map(|r| r.merchant_retired_m).sum::<f64>(),
            tracked_wages_m: ms.iter().map(|r| r.tracked_wages_m).sum::<f64>(),
            tracked_spent_m: ms.iter().map(|r| r.tracked_spent_m).sum::<f64>(),
            savings_orders_m: ms.iter().map(|r| r.savings_orders_m).sum::<f64>(),
            retired_m: ms.iter().map(|r| r.retired_m).sum::<f64>(),
            bank_loss: ts.iter().map(|r| r.bank_loss_m).sum::<f64>(),
            service_gap: ts.iter().map(|r| r.service_gap_m).sum::<f64>(),
            financing: ts.iter().map(|r| r.financing_m).sum::<f64>(),
            revenue: ts.iter().map(|r| r.revenue_m).sum::<f64>(),
            existing: ts.iter().map(|r| r.obligations_m).sum::<f64>(),
            service_paid_m: ts.iter().map(|r| r.services_m).sum::<f64>(),
            programme_tax_m: fs.iter().map(|r| r.tax).sum::<f64>(),
            oil_receipts_m: ts.iter().map(|r| r.oil_m).sum::<f64>(),
            crude_m: ts.iter().map(|r| r.crude_m).sum::<f64>(),
            oil_cost_m: ts.iter().map(|r| r.oil_cost_m).sum::<f64>(),
            tax_m: ts.iter().map(|r| r.tax_m).sum::<f64>(),
            unmet_service_m: ts.iter().map(|r| r.service_gap_m).sum::<f64>(),
            unpaid_salary_m: ts.iter().map(|r| r.salary_gap_m).sum::<f64>(),
            unmet_essentials_m: hs.iter().map(|r| r.unmet_essentials_m).sum::<f64>(),
            experiences_m: hs.iter().map(|r| r.experiences_m).sum::<f64>(),
            voluntary_saving_m: hs.iter().map(|r| r.voluntary_saving_m).sum::<f64>(),
            enterprise_saving_m: hs.iter().map(|r| r.enterprise_saving_m).sum::<f64>(),
            contract: fs.iter().map(|r| r.contract).sum::<f64>(),
            held: fs.iter().map(|r| r.held).sum::<f64>(),
            operating_reserve: fs.iter().map(|r| r.closing_reserve).sum::<f64>(),
            draw: fs.iter().map(|r| r.draw).sum::<f64>(),
            fund: fs.iter().map(|r| r.closing_fund).sum::<f64>(),
            renewal: fs.iter().map(|r| r.renewal_paid).sum::<f64>(),
            public_renewal: fs.iter().map(|r| r.public_renewal).sum::<f64>(),
            renewal_due: fs.iter().map(|r| r.renewal_due).sum::<f64>(),
            lapsed: fs.iter().map(|r| r.lapsed).sum::<f64>(),
            maintenance_deferred: fs.iter().map(|r| r.deferred_upkeep).sum::<f64>(),
            unprovided: fs.iter().map(|r| r.unprovided).sum::<f64>(),
            worker: fs.iter().map(|r| r.worker).sum::<f64>(),
            unsubsidised: fs.iter().map(|r| r.unsubsidised).sum::<f64>(),
            operating_gap: fs.iter().map(|r| r.operating_gap).sum::<f64>(),
            places: fs.iter().map(|r| r.places).sum::<f64>(),
            visitor_nights: fs.iter().map(|r| r.visitor_nights).sum::<f64>(),
            cultural_visits: fs.iter().map(|r| r.cultural_visits).sum::<f64>(),
            food_rebate_m: ms.iter().map(|m| m.food_rebate_m).sum(),
            food_saved: fs.iter().map(|r| r.food_saved_t).sum::<f64>(),
            discharge: fs.iter().map(|r| r.discharge).sum::<f64>(),
            solar: ms.iter().map(|r| r.solar_gwh).sum(),
            digital_exports_m: fs.iter().map(|r| r.digital_exports).sum::<f64>(),
            substitution_m: fs.iter().map(|r| r.substitution).sum::<f64>(),
            desal_mm3: fs.iter().map(|r| r.desal).sum::<f64>(),
            brine_mm3: fs.iter().map(|r| r.brine).sum::<f64>(),
            gas_gwh: fs.iter().map(|r| r.gas).sum::<f64>(),
            active_capital_m: fs.iter().map(|r| r.capital_stock_m).sum::<f64>(),
            population: people,
            children: p.children,
            working_age: p.working_age,
            older: p.older,
            households_m: p.households_m,
            household_size: size,
            income: hs.iter().map(|r| r.received_m).sum::<f64>() / y.residents_m,
            bank_cash: fiscal.bank_cash_m,
            debt: fiscal.debt_m,
            reserves: last.reserves_m,
            arrears: fiscal.arrears_m,
            additional_grid_m: projects.infra_capital_m,
            grid_debt_m: projects.infra_closing_m,
            public_debt_total_m: fiscal.debt_m + projects.infra_closing_m,
            workshop_sales_m: projects.sales_m,
            workshop_jobs: projects.service_jobs,
            project_overdue_m: projects.overdue_m,
            committed: ms.iter().map(|m| m.capital_m).sum(),
            dividend,
            capital_per_person: fs.iter().map(|r| r.capital_stock_m).sum::<f64>() / y.residents_m,
            // task_water_mm3 already includes construction after the station meter.
            water: us
                .iter()
                .map(|u| {
                    u.municipal_need_mm3
                        + u.process_need_mm3
                        + u.farm_need_mm3
                        + u.task_water_mm3
                        + u.shop_mm3
                })
                .sum(),
            water_short: us
                .iter()
                .map(|u| {
                    u.municipal_short_mm3
                        + u.process_short_mm3
                        + (u.farm_need_mm3 - u.farm_mm3).max(0.)
                })
                .sum(),
            unserved_gwh: unserved,
            load,
            reliability: if load > 0. { 1. - unserved / load } else { 1. },
            peak_short_gwh: us.iter().map(|u| u.unserved_gwh).fold(0., f64::max),
            peak_water_short_mm3: peak.water_short_mm3,
            equipment_local: equipment.domestic,
            equipment_price: equipment.price_usd,
            equipment_saving_m: equipment.saved_m,
            equipment_renewal_m: equipment.renewal_m,
            equipment_idle: equipment.idle_slots,
            equipment_rival: equipment.rival_usd,
            payroll_m: ms
                .iter()
                .zip(ts)
                .map(|(m, r)| m.private_earnings_m + r.salary_m)
                .sum(),
            salary_arrears_m: fiscal.salary_arrears_m,
            guarantee_due_m: due,
            guarantee_paid_m: paid,
            guarantee_catchup_m: ms.iter().map(|m| m.claim_issue_m).sum(),
            family_iqd: ms.iter().map(|m| m.family_issue_m).sum::<f64>() * scale,
            real_family_iqd: ms
                .iter()
                .map(|m| m.family_issue_m / m.retail_price)
                .sum::<f64>()
                * scale,
            tracked_saved_m: last.tracked_saved_m,
            outside_stock_m: last.issue_stock_m - last.tracked_saved_m,
            retail_index: last.next_price,
            inflation: last.next_price / ms[0].retail_price - 1.,
            real_credit_iqd: ms
                .iter()
                .map(|m| m.current_issue_m / m.retail_price)
                .sum::<f64>()
                * scale,
            savings_spent_m: statements
                .iter()
                .map(|s| s.savings_spent_iqd * s.people)
                .sum::<f64>()
                / rate,
            issue_stock_m: last.issue_stock_m,
            guarantee_gap_m: gap,
            living_gap_m: gap,
            guarantee_iqd: paid * scale,
            required_iqd: due * scale,
            choice_iqd: ms
                .iter()
                .map(|m| c.grid.economy.nominal_choice(m.retail_price))
                .sum::<f64>()
                / 12.,
            direct: direct / total,
            cash: paid / total,
            covered: ((direct + paid) / total).min(1.),
            cash_failed_people: failed,
            cash_failed_households: failed / size,
            access_unknown_people: (people - failed).max(0.),
            access_unknown_households: (people - failed).max(0.) / size,
            worst_gap_iqd: worst.zero_earnings_gap_iqd_month,
            oil_due_m: fiscal.oil_due_m,
            support_paid_m: ts.iter().map(|r| r.pensions_m + r.transfers_m).sum(),
            ..Default::default()
        };
        ensure!(
            (row.issue_stock_m - ms[0].issue_open_m - row.issued_m + row.retired_m).abs()
                < 1e-6 + 1e-10 * row.issued_m,
            "annual stock and flow mismatch {year}"
        );
        b.programme_annual.push(row);
    }
    Ok(())
}
