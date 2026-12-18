//! Stock-flow projection. Real orders are tendered annually and settled in twelve
//! instalments. Only funded amounts enter the subsequent commissioning queues.
//! Internal money is billions of constant 2024 USD equivalent, people in millions.
use crate::{
    engine::*,
    places::HUB_COUNTS,
    production::{Capital, Context, fill},
};
use anyhow::{Result, ensure};

struct Bridge {
    debt: f64,
    overdue: f64,
    interest_unpaid: f64,
    monthly: f64,
    expires: [f64; YEARS * 12],
}
impl Bridge {
    fn due(&mut self, i: usize, rate: f64) -> (f64, f64) {
        self.monthly = (self.monthly - self.expires[i]).max(0.);
        (
            (self.monthly + self.overdue).min(self.debt),
            self.debt * rate / 12. + self.interest_unpaid,
        )
    }
    fn draw(&mut self, i: usize, term: usize, draw: f64) {
        self.debt += draw;
        let increment = draw / term as f64;
        self.monthly += increment;
        if i + term + 1 < self.expires.len() {
            self.expires[i + term + 1] += increment;
        }
    }
}

pub fn terms(country: &Country, c: Choice) -> (u32, f64) {
    let g = &country.grid;
    if c.credit == 0 {
        (g.economy.reference_term_years, g.economy.reference_interest)
    } else {
        (g.contract_years[c.credit - 1], g.annual_interest)
    }
}

pub fn settle<const DETAIL: bool>(country: &Country, id: u32, ledger: &mut Ledger) -> Score {
    let d = &country.inputs;
    let c = country.choice(id);
    let g = &country.grid;
    let e = &g.economy;
    let open = &d.design.opening;
    let build = &d.design.build;
    let plan = &country.plans[c.hubs];
    let travel = 2. * plan.mean_km * g.mobile_usd_per_person_km;
    let overhead = g.hub_overhead_usd_m * HUB_COUNTS[c.hubs] as f64;
    let (years, rate) = terms(country, c);
    let mut bridge = Bridge {
        debt: 0.,
        overdue: 0.,
        interest_unpaid: 0.,
        monthly: 0.,
        expires: [0.; YEARS * 12],
    };
    let mut capital = Capital::new(d, e);
    let mut history = History::default();
    let mut s = Score {
        id,
        hdi: 0.,
        basic: 0,
        wider: 0,
        household_bn: 0.,
        net_fx_bn: 0.,
        min_fx_bn: f64::INFINITY,
        peak_arrears_bn: 0.,
        deferred_capital_bn: 0.,
        exports_bn: 0.,
        closing_debt_bn: 0.,
        health_years_m: 0.,
        completed_m: 0.,
        logistics_bn: 0.,
        max_km: plan.farthest_km,
        unassigned_bn: 0.,
    };
    let mut fx = e.initial_reserves_bn;
    let mut stock = 0.;
    let mut savings = 0.;
    let mut gdp = open.gdp;
    let mut wages: f64 = e.opening_fte_m * e.annual_wage_usd / 1000.;
    let mut surplus: f64 = 0.;
    let mut dividend = 0.;
    let mut skilled = 0.;
    let mut health_progress = 0.;
    let mut school_progress = 0.;
    let mut adult_progress = 0.;
    let mut education = [0.; YEARS];
    let mut backlog = 0.;
    let mut grid = capital.grid;
    let mut need_local: f64 = open.gdp - open.oil;
    let initial_residents = d.pop[0].total / 1e6;
    let order_price = e.basic_monthly_usd.max(d.floor_usd);
    let share = if c.pathway & 16 != 0 { 0.5 } else { 0.30 };
    let desk = if c.pathway & 2 != 0 {
        d.desk_saving
    } else {
        0.
    };
    let managed = c.pathway & 4 != 0;
    for t in 0..YEARS {
        let previous = &d.pop[t];
        let pop = &d.pop[t + 1];
        let year = pop.year;
        let residents = pop.total / 1e6;
        let adults = pop.age_25_plus / 1e6;
        let retention =
            ((pop.age_25_plus - pop.age_20_24 / 5.) / previous.age_25_plus).clamp(0., 1.);
        let age = (t + 1) as f64 / YEARS as f64;
        let size = e.people_per_home + (build.size - e.people_per_home) * age;
        capital.open(t, d, e);
        let commissioned = capital.grid - grid * (1. - e.depreciation);
        grid = capital.grid;
        let homes =
            (e.opening_homes_m - build.gap).max(0.) * (1. - build.retire / 100.).powi(1 + t as i32);
        let target = (residents / size - homes) * 1e6;
        let repairs = capital.units(d, "repairs").min(build.gap * 1e6);
        let housing_gap = (target - repairs - capital.units(d, "homes")).max(0.);
        let technology = capital.technology;
        let learning = technology / (technology + open.i);
        let local = if managed {
            e.local_technology_share * learning
        } else {
            0.
        };
        // Installed AI and machinery augment active plant. The same machines
        // cannot raise productivity on every subsequently added plant for free.
        let productivity = 1. + e.automation_efficiency * technology / open.i;
        let power_need = e.initial_grid_mw
            * (residents / initial_residents
                + capital.purchased / open.gdp * e.grid_load_per_investment);
        let power = fill(grid, power_need);
        let water = fill(
            initial_residents + capital.reach(d, "sanitation") * residents,
            residents,
        );
        let utilities = power.min(water);
        let productive = capital.domestic * productivity * (1. + desk);
        let capacity = productive * utilities;
        let care = (e.base_care_share + (1. - e.base_care_share) * capital.reach(d, "centres"))
            .min(1.)
            * utilities;
        let clinic = capital.reach(d, "clinics").min(capital.reach(d, "beds"));
        let school = capital
            .reach(d, "schools")
            .min(capital.reach(d, "campuses"));
        let health = clinic * care;
        let reach = school * utilities;
        let basic = residents * 12. * order_price / 1000.;
        let input_cost = e.domestic_inputs_share * (1. - local) * e.imported_price;
        let labour_request = e.opening_fte_m * (gdp / open.gdp) / productivity
            + e.care_fte_m * care * residents / initial_residents;
        let payroll = labour_request.min(adults + pop.age_20_24 / 1e6);
        let earned = payroll * e.annual_wage_usd / 1000.;
        let protection = (wages - earned).max(0.).min(surplus.max(0.));
        wages = earned;
        let income = earned + dividend + protection + e.resident_fx_sales_bn;
        let desired_wallet = income * (1. - e.savings_rate) + savings * e.withdrawal_rate;
        let domestic_basic = basic.min(capacity);
        let missing = basic - domestic_basic;
        let extra = (capacity - domestic_basic).max(0.);
        let family = extra * e.resident_orders_fraction;
        let wallet = desired_wallet.min(extra - family);
        let wallet_imports = (desired_wallet - wallet).max(0.);
        let public =
            (open.gdp * e.public_share * residents / open.pop + capital.operating) * utilities;
        let programme = e.attainment_share * public;
        let annual_capital = gdp.max(0.) * e.investment_share;
        let context = Context {
            t,
            choice: c,
            specialists_m: skilled,
            capacity_ratio: utilities,
            health,
            budget: annual_capital,
            homes_needed: {
                let due = (t + 3).min(YEARS);
                let size = e.people_per_home
                    + (build.size - e.people_per_home) * (due as f64 / YEARS as f64);
                let surviving = (e.opening_homes_m - build.gap).max(0.)
                    * (1. - build.retire / 100.).powi(due as i32);
                (d.pop[due].total / size - surviving * 1e6 - repairs).max(0.)
            },
            demand: need_local.max(basic + desired_wallet + family + backlog) / productivity,
            local_fraction: local,
            power_need: e.initial_grid_mw
                * (d.pop[(t + 3).min(YEARS)].total / 1e6 / initial_residents
                    + (capital.purchased * (1. - e.depreciation).powi(2)
                        + annual_capital * (2. - e.depreciation))
                        / open.gdp
                        * e.grid_load_per_investment),
        };
        let q = capital.orders(d, e, &context);
        let oil = open.oil
            * e.oil_fraction
            * (e.oil_exit_year.saturating_sub(year) as f64
                / e.oil_exit_year.saturating_sub(2026).max(1) as f64);
        let inherited = if e.existing_input_share * e.imported_price < 1. {
            open.x * e.existing_exports_fraction
        } else {
            0.
        };
        let operating = inherited * e.existing_input_share * e.imported_price + q.inputs;
        let exports = inherited + q.receipts;
        let mut y = Year {
            pathway: c.pathway,
            year,
            residents_m: residents,
            adults,
            students: pop.age_5_24 / 1e6,
            retention,
            opening_fx_bn: fx,
            oil_bn: oil,
            exports_bn: exports,
            net_non_crude_bn: exports - operating,
            service_exports_bn: q.services,
            visitor_trips_m: q.trips,
            grid_mw: grid,
            commissioned_mw: commissioned,
            supplier_capacity_bn: capacity,
            automation_stock_bn: technology,
            housing_gap,
            wages_bn: earned,
            protection_bn: protection,
            paid_fte_m: payroll,
            paid_h_per_resident: payroll * 1600. / residents,
            power_ratio: power,
            water_ratio: water,
            dividend_bn: dividend,
            public_bn: public,
            ..Default::default()
        };
        let mut funded = 0.;
        let mut paid_wallet = 0.;
        let mut imported_basic = 0.;
        let mut min_service: f64 = 1.;
        let fx_quote = q.fx() * e.imported_price;
        let fixed_domestic = q.total() - q.fx();
        for month in 0..12 {
            let i = t * 12 + month;
            let opening = fx;
            let prior_stock = stock;
            let (principal_due, interest_due) = bridge.due(i, rate);
            // Legacy and new brands settle their foreign working inputs at collection.
            let sales = (oil + exports) / 12.;
            let other = e.resident_fx_sales_bn / 12.;
            fx += sales + other;
            let trade_inputs = operating / 12.;
            fx -= trade_inputs;
            // First call is the unconditional order. Import only missing final
            // units and the inputs needed for the domestic portion.
            let protected = (domestic_basic * input_cost + missing * e.imported_price) / 12.;
            let emergency = (protected - fx).max(0.) * e.essential_shortfall_financed;
            fx += emergency;
            let paid_basic = protected.min(fx.max(0.));
            let fraction = fill(paid_basic, protected);
            fx -= paid_basic;
            let current = domestic_basic * fraction / 12.;
            let imported = missing * fraction / 12.;
            imported_basic += imported * e.imported_price;
            let interest = interest_due.min(fx.max(0.));
            fx -= interest;
            let principal = principal_due.min(fx.max(0.));
            fx -= principal;
            bridge.interest_unpaid = interest_due - interest;
            bridge.overdue = principal_due - principal;
            bridge.debt = (bridge.debt - principal).max(0.);
            let arrears = bridge.overdue + bridge.interest_unpaid;
            // Suspended equipment advances resume when missed payments clear.
            let credit = if arrears > 1e-9 {
                0.
            } else {
                e.equipment_financed
            };
            let cash_call = fx_quote * (1. - credit) / 12.;
            let fraction_invest = fill(fx, cash_call);
            let paid_equipment = fx_quote * fraction_invest / 12.;
            // Never borrow to accumulate reserves. Count already placed
            // input and wallet orders in the gap, securing only the equipment invoice.
            let funding_gap =
                (paid_equipment + ((family + wallet) * input_cost + wallet_imports) / 12. - fx)
                    .max(0.);
            let loan = (paid_equipment * credit).min(funding_gap);
            let draw = loan + emergency;
            bridge.draw(i, years as usize * 12, draw);
            fx += loan - paid_equipment;
            funded += fraction_invest / 12.;
            let local_inputs = (family + wallet) * input_cost / 12.;
            let local_payment = fx.max(0.).min(local_inputs);
            fx -= local_payment;
            let delivered = fill(local_payment, local_inputs);
            let extra_issue = family * delivered / 12.;
            let paid_local = wallet * delivered / 12.;
            let foreign_wallet = (wallet_imports / 12.).min(fx.max(0.));
            fx -= foreign_wallet;
            paid_wallet += paid_local + foreign_wallet;
            y.imports_household_bn += foreign_wallet + imported * e.imported_price;
            let imports =
                trade_inputs + paid_basic + paid_equipment + local_payment + foreign_wallet;
            // Stock is an issuer liability. Redemption uses retained supplier
            // receipts. No further issue for wallet spending or a conversion.
            let issued = current + extra_issue;
            let retired = (issued * e.supplier_redemption + paid_local * e.supplier_redemption)
                .min(stock + issued);
            stock += issued - retired;
            let order_met = fraction >= 1. - 1e-10;
            let provision = order_met
                && housing_gap < 1e-6
                && care >= 1. - 1e-9
                && reach >= 1. - 1e-9
                && health >= 1. - 1e-9;
            let basic_iqd = current * 1000. * e.iqd_per_usd / residents;
            let dividend_iqd = dividend * 1000. * e.iqd_per_usd / (12. * residents);
            let service = programme / 12. * fraction;
            min_service = min_service.min(fraction);
            y.reference_paid += service * 1000.;
            y.short_months += (!order_met) as u32;
            y.provision_gaps += (!provision) as u32;
            y.base_iqd = basic_iqd;
            y.dividend_iqd = dividend_iqd;
            y.draw_bn += draw;
            y.repaid_bn += principal;
            y.interest_bn += interest;
            y.imports_bn += imports;
            y.capital_fx_bn += paid_equipment;
            y.basic_domestic_bn += current;
            y.family_bn += extra_issue;
            y.issued_iqd_tn += issued * e.iqd_per_usd / 1000.;
            y.retired_iqd_tn += retired * e.iqd_per_usd / 1000.;
            y.imports_operating_bn += trade_inputs + current * input_cost + local_payment;
            s.min_fx_bn = s.min_fx_bn.min(fx);
            s.peak_arrears_bn = s.peak_arrears_bn.max(arrears);
            if DETAIL {
                let row = Month {
                    pathway: c.pathway,
                    year,
                    month: month as u32 + 1,
                    basic: order_met as u32,
                    provision: provision as u32,
                    rate: e.iqd_per_usd,
                    opening_fx_m: opening * 1e3,
                    exports_m: sales * 1e3,
                    imports_m: imports * 1e3,
                    personal_conversion_m: other * 1e3,
                    net_financing_m: (draw - principal - interest) * 1e3,
                    reserves_m: fx * 1e3,
                    bridge_draw_m: draw * 1e3,
                    essential_draw_m: emergency * 1e3,
                    equipment_draw_m: loan * 1e3,
                    bridge_principal_m: principal * 1e3,
                    bridge_interest_m: interest * 1e3,
                    bridge_debt_m: bridge.debt * 1e3,
                    principal_due_m: principal_due * 1e3,
                    interest_due_m: interest_due * 1e3,
                    overdue_m: arrears * 1e3,
                    deferral_m: (1. - fraction_invest) * (fixed_domestic + fx_quote) * 1e3 / 12.,
                    issue_open_m: prior_stock * 1e3,
                    issued_m: issued * 1e3,
                    retired_m: retired * 1e3,
                    current_issue_m: current * 1e3,
                    family_issue_m: extra_issue * 1e3,
                    issue_stock_m: stock * 1e3,
                    domestic_order_m: current * 1e3,
                    imported_order_m: imported * 1e3,
                    base_iqd: basic_iqd,
                    dividend_iqd,
                    attainment_m: service * 1e3,
                    science_m: programme * 1e3 / 12.,
                    partnership_local_m: public * 1e3 / 12.,
                    ..Default::default()
                };
                ledger.funding.months.push(Cash::from(&row));
                ledger.months.push(row);
            }
        }
        y.budget_m = programme * 1000. * min_service;
        y.wallet_bn = paid_wallet;
        y.household_bn = y.basic_domestic_bn + imported_basic + y.family_bn + paid_wallet;
        y.purchases_per_person = y.household_bn * 1e3 / residents;
        savings = (savings + income - paid_wallet).max(0.);
        y.savings_bn = savings;
        y.closing_fx_bn = fx;
        y.debt_bn = bridge.debt;
        y.overdue_bn = bridge.overdue;
        y.interest_unpaid_bn = bridge.interest_unpaid;
        y.investment_bn = funded * fixed_domestic + y.capital_fx_bn;
        y.capital_iqd_tn = funded * fixed_domestic * e.iqd_per_usd / 1e3;
        y.deferred_capital_bn = (1. - funded).max(0.) * (fixed_domestic + fx_quote);
        y.supplier_deliveries_bn = paid_wallet + y.family_bn + y.basic_domestic_bn + imported_basic
            - y.imports_household_bn;
        let tech_fx = q.tech_fx * funded * e.imported_price;
        let tech_iqd = (q.tech_cost - q.tech_fx) * funded * e.iqd_per_usd / 1e3;
        y.ai_local_iqd_tn = tech_iqd * (1. - e.robotics_share);
        y.ai_fx_bn = tech_fx * (1. - e.robotics_share);
        y.robotics_local_iqd_tn = tech_iqd * e.robotics_share;
        y.robotics_fx_bn = tech_fx * e.robotics_share;
        y.real_gdp_bn =
            y.household_bn + y.public_bn + y.investment_bn + y.oil_bn + y.exports_bn - y.imports_bn;
        gdp = y.real_gdp_bn;
        // Investment is excluded from distributable revenue. Reserve maintenance,
        // replacement and debt service before carrying a dividend into next year.
        let net = y.supplier_deliveries_bn + y.exports_bn
            - y.imports_operating_bn
            - wages
            - y.interest_bn
            - y.repaid_bn
            - (e.annual_maintenance + e.depreciation) * capital.purchased
            - y.overdue_bn
            - y.interest_unpaid_bn;
        y.distributable_bn = net.max(0.);
        dividend = y.distributable_bn * share;
        surplus = y.distributable_bn - dividend;
        y.care_pct = 100. * care;
        y.health = residents * health * min_service;
        y.places = reach * d.sites.iter().find(|s| s.id == "schools").unwrap().quantity * 900.
            / 1e6
            * min_service;
        let a = &d.dev.iraq;
        let goal = &d.dev.reference_outcomes;
        y.life_years = a.life_years + (goal.life_years - a.life_years) * health_progress;
        y.mean_school_years =
            a.mean_school_years + (goal.mean_school_years - a.mean_school_years) * adult_progress;
        y.expected_school_years = a.expected_school_years
            + (goal.expected_school_years - a.expected_school_years) * school_progress;
        y.gni_ppp_proxy =
            a.gni_ppp * (gdp - y.interest_bn).max(0.) / residents / (open.gdp / open.pop);
        let r = history.next(&y, c, overhead, travel);
        health_progress += health * min_service / YEARS as f64;
        school_progress += reach * min_service / YEARS as f64;
        education[t] = reach * min_service;
        if t >= 2 {
            adult_progress += education[t - 2] / YEARS as f64;
        }
        skilled = skilled * retention + (r.completed_m + r.youth_m) * e.specialist_share;
        y.reference_hdi = r.hdi;
        y.reference_life = r.life;
        y.reference_assigned = r.assigned_m;
        y.reference_completed = r.completed_m;
        y.reference_stock = r.stock_m;
        s.basic += y.short_months;
        s.wider += y.provision_gaps;
        s.household_bn += y.household_bn;
        s.hdi = r.hdi;
        s.health_years_m += r.health_m;
        s.completed_m += r.completed_m;
        s.logistics_bn += r.logistics_m / 1000.;
        s.unassigned_bn += r.unassigned_m / 1000.;
        s.deferred_capital_bn += y.deferred_capital_bn;
        s.exports_bn += exports;
        s.closing_debt_bn = bridge.debt;
        s.net_fx_bn = fx - bridge.debt - bridge.interest_unpaid;
        backlog = (desired_wallet - paid_wallet).max(0.);
        need_local = basic + desired_wallet + y.family_bn;
        capital.settle::<DETAIL>(d, e, &context, &q, funded, ledger);
        if DETAIL {
            ledger.funding.interest_bn += y.interest_bn;
            ledger.years.push(y);
            ledger.services.push(r);
        }
    }
    s
}

pub fn reconcile(country: &Country, ledger: &Ledger) -> Result<()> {
    let d = &country.inputs;
    let e = &country.grid.economy;
    ensure!(
        ledger.lines.len() == YEARS * d.lines.len()
            && ledger.months.len() == YEARS * 12
            && ledger.years.len() == YEARS,
        "incomplete ledger"
    );
    ensure!(
        ledger.works.len() == YEARS * d.sites.len(),
        "incomplete construction ledger"
    );
    let mut last_surplus = 0.;
    let mut saved = 0.;
    for ((y, lines), r) in ledger
        .years
        .iter()
        .zip(ledger.lines.chunks_exact(d.lines.len()))
        .zip(&ledger.services)
    {
        let eq = |x: f64, y: f64| (x - y).abs() < 1e-7;
        let mut exports = if e.existing_input_share * e.imported_price < 1. {
            d.design.opening.x * e.existing_exports_fraction
        } else {
            0.
        };
        let mut services = 0.;
        for (line, p) in lines.iter().zip(&d.lines) {
            ensure!(
                line.year == y.year
                    && line.product == p.name
                    && line.delivered_bn >= -1e-9
                    && line.delivered_bn <= line.capacity_bn + 1e-9
                    && line.delivered_bn <= line.eligible_orders_bn + 1e-9
                    && line.repeat_bn <= line.receipts_bn + 1e-9
                    && eq(line.net_fx_bn, line.receipts_bn - line.imported_inputs_bn),
                "invalid production {} in {}",
                p.name,
                y.year
            );
            exports += line.receipts_bn;
            if p.service {
                services += line.receipts_bn;
            }
        }
        saved +=
            y.wages_bn + y.protection_bn + y.dividend_bn + e.resident_fx_sales_bn - y.wallet_bn;
        ensure!(
            eq(y.exports_bn, exports)
                && eq(services, y.service_exports_bn)
                && eq(
                    y.investment_bn,
                    y.capital_fx_bn + y.capital_iqd_tn * 1000. / e.iqd_per_usd
                )
                && eq(
                    y.household_bn,
                    y.supplier_deliveries_bn + y.imports_household_bn
                )
                && eq(
                    y.imports_bn,
                    y.imports_operating_bn + y.imports_household_bn + y.capital_fx_bn
                )
                && eq(
                    y.issued_iqd_tn,
                    (y.basic_domestic_bn + y.family_bn) * e.iqd_per_usd / 1e3
                )
                && eq(saved, y.savings_bn)
                && y.dividend_bn + y.protection_bn <= last_surplus + 1e-7
                && r.assigned_m <= y.budget_m + 1e-7
                && r.completed_m <= y.adults + 1e-7
                && r.health_m <= y.health + 1e-7
                && eq(r.assigned_m + r.unassigned_m, r.paid_m),
            "unreconciled product, household, currency or service ledger in {}",
            y.year
        );
        last_surplus = y.distributable_bn;
    }
    Ok(())
}
