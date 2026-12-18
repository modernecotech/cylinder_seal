//! Stock-flow projection. Real orders are tendered annually and settled in twelve
//! instalments. Only funded amounts enter the subsequent commissioning queues.
//! Internal money is billions of constant 2024 USD equivalent, people in millions.
use crate::{
    engine::*,
    places::HUB_COUNTS,
    production::{Capital, Context, fill},
};
use anyhow::{Result, ensure};

impl crate::inputs::Opening {
    pub fn plant(&self) -> f64 {
        self.gdp - 0.92 * self.oil - 0.72 * self.x
    }
    // Carry the opening year's paid renewal and domestic expansion across
    // the boundary once, before the first forward month (accounts.trajectory).
    pub fn commissioned_plant(&self, factor: f64) -> f64 {
        let base = self.plant();
        let renewal = 0.07 * (base + 0.92 * self.oil);
        let coverage = fill(self.i, renewal);
        (base * (1. + 0.005 * coverage) * (1. - 0.05 * (1. - coverage))
            + (self.i - renewal).max(0.) / 3.)
            * factor
    }
    fn use_imports(&self) -> f64 {
        1. - (self.plant() - 0.5 * self.i) / (self.gdp - self.i - self.oil - self.x + self.imp)
    }
    // Only the inherited non-crude portfolio runs off on the original
    // trade schedule. New receipts always come from commissioned lines.
    fn legacy(&self, year: u32, e: &crate::inputs::Economy) -> f64 {
        if e.existing_input_share * e.imported_price >= 1. {
            return 0.;
        }
        let t = year - self.year;
        let milestones = [
            (1, 12.9),
            (4, 40.),
            (9, 130.),
            (14, 325.),
            (19, 620.),
            (24, 1000.),
        ];
        for pair in milestones.windows(2) {
            let [(start, x), (end, y)] = [pair[0], pair[1]];
            if t <= end {
                let position = x + (y - x) * t.saturating_sub(start) as f64 / (end - start) as f64;
                return self.x * e.existing_exports_fraction * (1000. - position) / (1000. - 12.9);
            }
        }
        0.
    }
}

struct Bridge {
    debt: f64,
    overdue: f64,
    interest_unpaid: f64,
    monthly: f64,
    starts: [f64; YEARS * 12],
    expires: [f64; YEARS * 12],
}
impl Bridge {
    fn due(&mut self, i: usize, rate: f64) -> (f64, f64) {
        self.monthly = (self.monthly + self.starts[i] - self.expires[i]).max(0.);
        (
            (self.monthly + self.overdue).min(self.debt),
            self.debt * rate / 12. + self.interest_unpaid,
        )
    }
    fn draw(&mut self, start: usize, term: usize, draw: f64) {
        self.debt += draw;
        let increment = draw / term as f64;
        if start < self.starts.len() {
            self.starts[start] += increment;
            if term < self.starts.len() - start {
                self.expires[start + term] += increment;
            }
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
        starts: [0.; YEARS * 12],
        expires: [0.; YEARS * 12],
    };
    let mut capital = Capital::new(d, e);
    let mut unused = e.industry.line_bn * e.equipment_financed;
    let mut supplier_tools: f64 = 0.;
    let mut tools_due = 0.;
    let mut factories_due = [0.; YEARS];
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
    let terms = &d.fiscal;
    let wage = e.annual_wage_usd.unwrap_or(terms.wage);
    let opening_jobs = e.opening_fte_m.unwrap_or(terms.jobs_m);
    let civil_jobs = (terms.salary * 12. / wage).min(opening_jobs);
    let mut treasury = terms.open();
    let mut savings = terms.savings / 1000.;
    let mut tagged = 0.;
    let mut demand_history = crate::settlement::Demand::default();
    let mut gdp = open.gdp;

    let mut surplus: f64 = 0.;
    let mut dividend = 0.;
    let mut tax_payable = 0.;
    let mut mature = false;
    let mut skilled = 0.;
    let mut health_progress = 0.;
    let mut school_progress = 0.;
    let mut adult_progress = 0.;
    let mut education = [0.; YEARS];
    let mut backlog = 0.;
    let mut grid = capital.grid;
    let mut need_local: f64 = open.gdp - open.oil;
    let initial_residents = d.pop[0].total / 1e6;
    let mut supply = d.basket.start;
    let mut price = 1.;
    let mut mutual = crate::residents::Mutual::default();
    let mut private_fx = e.opening_private_fx_bn;
    let mut prior_work = opening_jobs - civil_jobs;
    let mut displaced: f64 = 0.;
    let mut reference_order: f64 = 0.;
    let mature_share = if c.pathway & 16 != 0 { 0.5 } else { 0.30 };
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
        let share = if mature { mature_share } else { 0.14 };
        let residents = pop.total / 1e6;
        let adults = pop.age_25_plus / 1e6;
        let retention =
            ((pop.age_25_plus - pop.age_20_24 / 5.) / previous.age_25_plus).clamp(0., 1.);
        let age = (t + 1) as f64 / YEARS as f64;
        let size = e.people_per_home + (build.size - e.people_per_home) * age;
        capital.open(t, d, e);
        capital.domestic += factories_due[t];
        // Only paid domestic tooling and launched factories can qualify to
        // replace imports. Use the study's 1.5 capital/output convention.
        supplier_tools = supplier_tools * (1. - e.depreciation)
            + tools_due
            + factories_due[t] * build.ratio * build.tooling / 100. / 1.5;
        let commissioned = capital.grid - grid * if t == 0 { 1. } else { 1. - e.depreciation };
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
        let held = open.year + build.hold;
        let oil_at = |year: u32| {
            if year >= e.oil_exit_year {
                0.
            } else if year <= held {
                e.oil_fraction
            } else {
                e.oil_fraction * (e.oil_exit_year - year) as f64 / (e.oil_exit_year - held) as f64
            }
        };
        let oil = open.oil * oil_at(year);
        let power_plan = crate::utilities::Year {
            t,
            population_ratio: pop.total / terms.census,
            oil_volume: oil_at(year),
            grid_mw: grid,
            new_load: capital.purchased / open.gdp * e.grid_load_per_investment,
            // Bids for faster coordination affect the qualified fraction only.
            installed_bn: (capital.domestic + desk * supplier_tools.min(capital.domestic))
                * productivity,
        };
        let dispatch = d.utilities.dispatch(e, &power_plan);
        let essential_power = dispatch.essential;
        let municipal = dispatch.municipal;
        let power = dispatch.power;
        let water = dispatch.water;
        let utilities = dispatch.uptime;
        let capacity = dispatch.capacity_bn;
        let care = (e.base_care_share + (1. - e.base_care_share) * capital.reach(d, "centres"))
            .min(1.)
            * utilities;
        let clinic = capital.reach(d, "clinics").min(capital.reach(d, "beds"));
        let school = capital
            .reach(d, "schools")
            .min(capital.reach(d, "campuses"));
        let health = clinic * care;
        let reach = school * utilities;
        let family_orders = demand_history.orders(residents, e.resident_orders_fraction);
        let service_target = terms.service_order(pop.total) * e.public_service_scale;
        let connected = (terms.connection + repairs * size / pop.total).min(1.);
        let offer = d.services.quote(
            e,
            &crate::services::Request {
                year,
                residents_m: residents,
                opening_child_share: terms.child_share,
                accessible_m: service_target * connected * essential_power * municipal,
                automation: 1. - 1. / productivity,
                power: essential_power,
                water: municipal,
            },
        );
        let mut contracts = crate::services::Delivered::default();
        let basket = |direct_m, price, capacity| {
            d.basket.plan(
                t,
                e,
                crate::residents::Requirement {
                    residents_m: residents,
                    annual_usd: d.services.annual_basket,
                    direct_m,
                    price,
                },
                supply,
                capacity,
                family_orders,
            )
        };
        let orders = basket(offer.cost_m, price, capacity);
        let basic = orders.due;
        let input_cost = e.domestic_inputs_share * (1. - local) * e.imported_price;
        let workers = adults + pop.age_20_24 / 1e6;
        let civil = civil_jobs.min(workers);
        let private = ((opening_jobs - civil_jobs) * (gdp / open.gdp).max(0.) / productivity)
            .min(workers - civil);
        // The opening payroll already covers current care. Cost additional
        // posts only when service capacity expands beyond that base.
        let care_jobs = (e.care_fte_m * (care * residents / initial_residents - e.base_care_share))
            .max(0.)
            .min(workers - civil - private);
        let salary_order = (civil + care_jobs) * wage / 12.;
        let service_order =
            terms.service_order(pop.total) * e.public_service_scale + capital.operating * 1e3 / 12.;
        let earned = private * wage / 1000.;
        // A public wage is already included in the fiscal appropriation.
        let lost = if t == 0 {
            0.
        } else {
            (prior_work - private)
                .max(0.)
                .min(private * (productivity - 1.))
        };
        displaced = (displaced - (private - prior_work).max(0.)).max(0.);
        let order = orders.local_total / residents;
        if lost > 0. {
            reference_order = (displaced * reference_order + lost * order) / (displaced + lost);
        }
        displaced += lost;
        prior_work = private;
        let wages = earned;
        // The invitation to tender uses opening information only.
        let income = earned
            + dividend * 12.
            + (salary_order + terms.pensions + terms.transfers) * 12. / 1000.;
        let draws = if year >= e.withdrawal_from {
            1. - (1. - e.withdrawal_rate).powi(12)
        } else {
            0.
        };
        let desired_wallet = income * (1. - e.savings_rate) + savings * draws;

        let family = orders.optional_total;
        let mut service_budget = f64::INFINITY;
        // Phase in the study's investment offer. Pull a fraction toward
        // the six-year mean without increasing the cumulative percentage.
        let ramp = (t + 1) as f64;
        let target = if e.investment_share == 0. {
            0.
        } else if t < 6 {
            0.139 + (e.investment_share - 0.139) * (ramp + e.investment_advance * (3.5 - ramp)) / 6.
        } else {
            e.mature_investment_share
        };
        let annual_capital = gdp.max(0.) * target;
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
            power_need: d.utilities.target(
                e,
                &crate::utilities::Year {
                    t: t + 2,
                    population_ratio: d.pop[(t + 3).min(YEARS)].total / terms.census,
                    new_load: (capital.purchased * (1. - e.depreciation).powi(2)
                        + annual_capital * (2. - e.depreciation))
                        / open.gdp
                        * e.grid_load_per_investment,
                    oil_volume: oil_at(year + 2),
                    ..power_plan
                },
            ),
        };
        let q = capital.orders(d, e, &context);
        let inherited = open.legacy(year, e);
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
            legacy_bn: inherited,
            oil_cost_bn: oil * 0.08,
            released_fte_m: lost,
            exposed_fte_m: displaced,

            power_ratio: power,
            water_ratio: water,

            ..Default::default()
        };
        let mut funded = 0.;
        let mut paid_wallet = 0.;
        let mut paid_ordinary = 0.;
        let mut purchased_kit = 0.;
        let mut additional_local = 0.;
        let mut wallet_orders = 0.;
        let mut wallet_filled = [0.; crate::residents::N];

        let mut wallet_debit = 0.;
        let mut imported_basic = 0.;
        let mut min_service: f64 = 1.;
        let fx_quote = q.fx() * e.imported_price;
        let fixed_domestic = q.total() - q.fx();
        let invoice = (fixed_domestic + fx_quote) / 12.;
        let kit = if invoice > 0. {
            fx_quote / (invoice * 12.)
        } else {
            0.
        };
        let requested = if e.investment_share > 0. {
            e.industry.ask(year)
        } else {
            0.
        };
        let local_share = 1. - e.industry.import_share;
        let cost_index = local_share + e.industry.import_share * e.imported_price;
        let mut industrial_local = 0.;
        let mut deferred = 0.;
        for (month, utility) in dispatch.months.iter().enumerate() {
            let capacity = utility.capacity() * 12. / 1e3;
            let exchange = crate::residents::exchange(
                year,
                month as u32 + 1,
                residents * 1e6,
                &mut private_fx,
                e,
            );
            let other = exchange.sold_usd_m / 1000.;
            y.personal_conversion_bn += other;
            let i = t * 12 + month;
            let opening = fx;
            let prior_stock = stock;
            let debt_open = bridge.debt;
            let (principal_due, interest_due) = bridge.due(i, rate);
            // Legacy and new brands settle their foreign working inputs at collection.
            let sales = (oil + exports) / 12.;

            fx += sales + other;
            let fiscal = treasury.settle(
                terms,
                e,
                crate::treasury::Budget {
                    year,
                    month: month as u32 + 1,
                    crude_m: oil * 1e3 / 12.,
                    net_exports_m: (exports - operating) * 1e3 / 12.,
                    upkeep_m: q.upkeep * 1e3 / 12.,
                    tax_due_m: tax_payable * 1e3,
                    salary_m: salary_order,
                    services_m: service_order,
                    redeemable_m: (stock - tagged) * 1e3,
                    ..Default::default()
                },
            );
            let public = (fiscal.salary_m + fiscal.services_m) / 1e3;
            y.public_bn += public;
            y.wages_bn += wages / 12. + fiscal.salary_m / 1e3;
            y.paid_fte_m += private / 12. + fiscal.salary_m / wage;
            y.pensions_bn += fiscal.pensions_m / 1e3;
            y.transfers_bn += fiscal.transfers_m / 1e3;
            y.prior_support_bn += fiscal.prior_support_m / 1e3;
            y.treasury_debt_bn = fiscal.debt_m / 1e3;
            y.treasury_arrears_bn = fiscal.arrears_m / 1e3;
            y.treasury_revenue_bn += fiscal.revenue_m / 1e3;
            let trade_inputs = operating / 12. + fiscal.oil_cost_m / 1e3;
            fx -= trade_inputs;
            // Staffed contracts are inside the paid public invoice. Pay
            // the foreign portion once, before pricing residual needs.
            let staff = fill(fiscal.salary_m, salary_order)
                .min(fill(fiscal.salary_m * 1600. / wage, offer.staff_h_m))
                .min(fill(fiscal.services_m, service_order));
            let service_quote = offer.imports_m / 1e3;
            let served = staff.min(fill(fx.max(0.), service_quote));
            let service_gross = served * service_quote;
            let direct = served * offer.cost_m;
            let offer_staff = offer.staff_h_m;
            contracts.months += served;
            let tool_bid = served * offer.tool_m * local / 1e3;
            fx -= service_gross;
            let programme = e.attainment_share * (public - service_gross).max(0.);
            // Public administration is already paid by salary. Reserve
            // plant only for suppliers delivering the domestic service bill.
            let public_plant = (fiscal.services_m / 1e3 - service_gross)
                .max(0.)
                .min(capacity / 12.);
            let remaining_plant = (capacity / 12. - public_plant).max(0.);
            let orders = basket(direct, price, remaining_plant * 12.);
            let basic = orders.due;
            let domestic_basic = orders.local_total;
            let missing = (basic - domestic_basic).max(0.);
            let family = orders.optional_total;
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
            // Wallet balances are nominal. Quote local goods again each month.
            let opening_producer = surplus;
            let loss = displaced * wage / 12000. * price;
            let offset = (current / residents - reference_order / 12.).max(0.) * displaced * price;
            let gap = ((basic / 12. - current - imported).max(0.) * displaced / residents) * price;
            let due = loss.min(gap.max(loss * e.replacement_rate - e.taper * offset));
            let mut support = mutual.pay(year, month as u32 + 1, due, surplus, e);
            support.people = residents * 1e6;
            support.loss_m = loss * 1e3;
            support.offset_m = offset * 1e3;
            support.floor_gap_m = gap * 1e3;
            let contribution = support.contribution_m / 1000.;
            surplus -= contribution;
            let insurance = support.paid_m / 1000.;
            y.protection_bn += insurance;
            y.contribution_bn += contribution;
            let paid_dividend = dividend;
            y.dividend_bn += paid_dividend;
            let receipts =
                wages / 12. + fiscal.household_m() / 1e3 + paid_dividend + insurance + other;
            let opening_wallet = savings;
            // Protected imports have already cleared separately. Only unfilled
            // cash needs could be ordered again through the household wallet.
            let (nominal, withdrawal) = crate::settlement::Wallet {
                opening: savings,
                received: receipts,
                need: 0.,
            }
            .order(
                1. - e.savings_rate,
                if year >= e.withdrawal_from {
                    e.withdrawal_rate
                } else {
                    0.
                },
            );
            let desired_wallet = nominal * 12. / price;
            wallet_orders += nominal;
            let scale = 1. - (1. - age).powf(build.early);
            let imported_need = open.use_imports();
            // Faster delivery and repairs can help commissioned suppliers replace
            // imports. Do not apply a bid saving to the entire national stock.
            let supplier_room = (supplier_tools
                * (1. + desk)
                * productivity
                * fill(capacity, power_plan.installed_bn))
            .min(capacity);
            let replacement =
                (desired_wallet * (imported_need - build.domestic / 100.).max(0.) * scale)
                    .min(supplier_room);
            // Give the launch and confirmed construction bids first call on
            // installation capacity after essentials. Apply the national
            // import fallback only to unfilled local orders.
            let ordinary_need = (desired_wallet * imported_need - replacement).max(0.);
            let local_demand = (desired_wallet - ordinary_need).max(0.);
            let booked_plant = (remaining_plant - (domestic_basic + family) / 12.).max(0.);
            let launch = requested * local_share;
            let local_room = (booked_plant - invoice * (1. - kit) - launch).max(0.);
            let wallet_lines = orders.wallet(local_demand.min(12. * local_room));
            let wallet = wallet_lines.iter().sum::<f64>();
            let fallback = (local_demand - wallet).max(0.) * e.import_fallback;
            let wallet_imports = ordinary_need + fallback;
            let household_inputs = ((family + wallet) * input_cost + wallet_imports) / 12.;
            let available = (fx - household_inputs).max(0.);
            let ordinary = invoice * fill(available, fx_quote / 12.);
            // Physical installation room includes displaced local projects only once.
            let idle = (booked_plant - wallet / 12.).max(0.);
            let offer = crate::industry::Resources {
                ordinary,
                renewal: (capital.purchased * e.annual_maintenance / 12.).min(ordinary),
                kit,
                room: idle,
                fx: available,
                // Reinvest the net domestic receipt only once. Unused
                // physical room alone is never a source of producer cash.
                cash: annual_capital / 12. + (current * (1. - e.sales_tax - input_cost)).max(0.),
                cover: (protected + household_inputs + trade_inputs + service_gross)
                    * e.industry.cover_months,
                unused: if arrears > 1e-9 { 0. } else { unused },
            }
            .buy(
                requested * cost_index,
                e.industry.import_share * e.imported_price / cost_index,
            );
            let fraction_invest = fill(offer.ordinary, invoice);
            let paid_equipment = offer.ordinary * kit + offer.imported;
            let loan = offer.draw;
            unused -= loan;
            let launch = t + e.equipment_build_years as usize;
            if launch < YEARS {
                factories_due[launch] += offer.industry / cost_index / d.design.build.ratio;
            }
            industrial_local += offer.industry - offer.imported;
            let delayed = (requested * cost_index - offer.industry).max(0.);
            deferred += delayed;
            if DETAIL {
                ledger.industrial.push(crate::industry::Funding {
                    year,
                    month: month as u32 + 1,
                    opens: year + e.equipment_build_years,
                    requested_m: requested * cost_index * 1e3,
                    bought_m: offer.industry * 1e3,
                    imports_m: offer.imported * 1e3,
                    domestic_m: (offer.industry - offer.imported) * 1e3,
                    credit_m: loan * 1e3,
                    unused_m: unused * 1e3,
                    deferred_m: delayed * 1e3,
                    ordinary_m: offer.ordinary * 1e3,
                });
            }
            let draw = loan + emergency;
            // Equipment principal starts in the scheduled opening year.
            // Emergency orders deliver now and begin repayment next month.
            bridge.draw(
                (t + e.equipment_build_years as usize) * 12,
                years as usize * 12,
                loan,
            );
            bridge.draw(i + 1, years as usize * 12, emergency);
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
            paid_ordinary += paid_local;
            for (n, v) in wallet_lines.iter().enumerate() {
                wallet_filled[n] += v * delivered / 12.;
            }
            let debit = (paid_local + foreign_wallet) * price;
            wallet_debit += debit;
            savings = (opening_wallet + receipts - debit).max(0.);
            y.imports_household_bn += foreign_wallet + imported * e.imported_price;
            let consumed = current + extra_issue + paid_local;
            let operating_inputs = current * input_cost + local_payment;
            let existing = offer.industry + offer.ordinary;
            let domestic_build = existing - paid_equipment;
            let idle = (remaining_plant - consumed - domestic_build).max(0.);
            // The original foreign bill was reserved in full. Reopen only
            // qualified tool invoices against spare capacity, preserving the
            // foreign parts and never changing the gross service bill.
            let domestic_share = 1. - e.tool_raw_share - e.tool_advanced_share;
            let qualified = (supplier_room - replacement).max(0.) / 12.;
            let made = tool_bid.min(qualified).min(idle / domestic_share);
            let saving = made * domestic_share;
            let service_fx = service_gross - saving;
            let public_plant = public_plant + saving;
            let idle = (idle - saving).max(0.);
            fx += saving;
            y.service_imports_bn += service_fx;
            contracts.bid_m += tool_bid * 1e3;
            contracts.local_m += made * 1e3;
            contracts.saving_m += saving * 1e3;
            let progress = 1. - (1. - age).powf(build.early);
            let machinery = 0.5 + (e.capital_import_share - 0.5) * progress;
            let deflator = 1. - machinery + machinery * e.imported_price;
            let imported_fraction = machinery * e.imported_price / deflator;
            // Reopen bids after realised sales. Neither unfilled demand nor
            // an FX loan counts toward domestic cash available for investment.
            let value = public - service_fx + consumed + sales - trade_inputs - operating_inputs;
            let target_order =
                crate::industry::investment_target(value, target, 0., imported_fraction);
            let expansion_charge = (existing - loan - annual_capital / 12.).max(0.);
            let renewal = (e.annual_maintenance + e.depreciation) * capital.purchased / 12.;
            let margin = consumed * price * (1. - e.sales_tax) + sales
                - (fiscal.oil_allocated_m + fiscal.export_tax_m) / 1e3
                + foreign_wallet * (price - 1.)
                - wages / 12.
                - operating_inputs
                - trade_inputs
                - principal
                - interest
                - expansion_charge
                - renewal;
            let free = margin.max(0.);
            let mut extra = (target_order - existing).max(0.).min(free);
            if imported_fraction > 0. {
                extra = extra.min(fx.max(0.) / imported_fraction);
            }
            if imported_fraction < 1. {
                extra = extra.min(idle / (1. - imported_fraction));
            }
            let extra_kit = extra * imported_fraction;
            fx -= extra_kit;
            let local_extra = extra - extra_kit;
            additional_local += local_extra;
            purchased_kit += extra / deflator;
            let imports = trade_inputs
                + service_fx
                + paid_basic
                + paid_equipment
                + extra_kit
                + local_payment
                + foreign_wallet;
            // Stock is an issuer liability. Redemption uses retained supplier
            // receipts. No further issue for wallet spending or a conversion.
            let quote = price;
            price = crate::residents::next_price(
                quote,
                desired_wallet * quote / 12.,
                debit,
                consumed + public_plant + domestic_build + local_extra,
                capacity / 12.,
                e,
            );
            let issued = (current + extra_issue) * quote;
            // Reserve a dividend on settled proceeds for the next month.
            // Senior obligations always take precedence over an owner return.
            let mut movement = crate::settlement::Circulation {
                opening: stock,
                saved: tagged,
                payroll: private * wage / 12000.,
                wallet: opening_wallet + receipts,
                purchases: debit,
                local: paid_local * quote,
                treasury_room: fiscal.public_retired_m / 1e3,
                retained: 0.,
                family: extra_issue * quote,
            };
            let merchant = movement.trace(e).merchant;
            let net = free - extra - merchant;
            let distributable = if arrears > 1e-10 || mutual.outstanding > 1e-10 {
                0.
            } else {
                net.max(0.)
            };
            dividend = distributable * share;
            y.distributable_bn += distributable;
            movement.retained = net - dividend;
            let movement = movement.trace(e);
            surplus += (net - dividend - movement.supplier).max(0.);
            let prior_tagged = tagged;
            tagged = movement.saved;
            tax_payable = consumed * quote * e.sales_tax;
            let retired = movement.retired();
            stock += issued - retired;
            let order_met = fraction >= 1. - 1e-10;
            let provision = order_met
                && housing_gap < 1e-6
                && care >= 1. - 1e-9
                && reach >= 1. - 1e-9
                && health >= 1. - 1e-9;
            let basic_iqd = current * quote * 1000. * e.iqd_per_usd / residents;
            let dividend_iqd = paid_dividend * 1000. * e.iqd_per_usd / residents;
            let available_service = utilities
                .min(fraction)
                .min(fill(service_gross, service_quote))
                .min(fill(fiscal.salary_m, salary_order))
                .min(fill(fiscal.services_m, service_order));
            let service = programme * available_service;
            service_budget = service_budget.min(service * 12000.);
            min_service = min_service.min(available_service);
            y.reference_paid += service * 1000.;
            y.short_months += (!order_met) as u32;
            y.provision_gaps += (!provision) as u32;
            y.base_iqd = basic_iqd;
            y.dividend_iqd = dividend_iqd;
            y.draw_bn += draw;
            y.repaid_bn += principal;
            y.interest_bn += interest;
            y.imports_bn += imports;
            y.capital_fx_bn += paid_equipment + extra_kit;
            y.basic_domestic_bn += current;
            y.family_bn += extra_issue;
            y.issued_iqd_tn += issued * e.iqd_per_usd / 1000.;
            y.retired_iqd_tn += retired * e.iqd_per_usd / 1000.;
            y.imports_operating_bn += trade_inputs + current * input_cost + local_payment;
            s.min_fx_bn = s.min_fx_bn.min(fx);
            s.peak_arrears_bn = s.peak_arrears_bn.max(arrears);
            if DETAIL {
                let fx_fraction = fill(foreign_wallet, wallet_imports / 12.);
                for (j, paid) in wallet_lines.iter().enumerate() {
                    let local = orders.local[j] * fraction / 12.;
                    let imported = (orders.requested[j] - orders.local[j]) * fraction / 12.;
                    let extra = orders.optional[j] * delivered / 12.;
                    let units = |value: f64| {
                        (d.basket.unit_price[j] > 0.)
                            .then(|| value * 1000. / residents / d.basket.unit_price[j])
                    };
                    ledger.deliveries.push(crate::residents::Delivery {
                        year,
                        month: month as u32 + 1,
                        category: d.basket.names[j].clone(),
                        people_m: residents,
                        protected_due_m: orders.requested[j] * 1000. / 12.,
                        domestic_m: local * 1000.,
                        imported_m: imported * 1000.,
                        optional_m: extra * 1000.,
                        wallet_local_m: paid * delivered * 1000. / 12.,
                        wallet_imported_m: (orders.wants[j] * ordinary_need
                            + (orders.wants[j] * local_demand - paid).max(0.) * e.import_fallback)
                            * fx_fraction
                            * 1000.
                            / 12.,
                        required_units: (d.basket.minimum[j] > 0.).then_some(d.basket.minimum[j]),
                        domestic_units: units(local),
                        delivered_units: units(local + imported),
                        price_index: quote,
                        issue_iqd_m: (local + extra) * 1000. * e.iqd_per_usd * quote,
                        supply_share: supply[j],
                        optional_share: orders.wants[j],
                    });
                }
                ledger.benefits.push(support);
                ledger.personal_fx.push(exchange);
                let row = Month {
                    dividend_rate: share,
                    net_productive_m: distributable * 1e3,
                    dividend_reserved_m: dividend * 1e3,
                    resident_distribution_m: paid_dividend * 1e3,
                    producer_opening_m: opening_producer * 1e3,
                    producer_close_m: surplus * 1e3,
                    renewal_provision_m: renewal * 1e3,
                    expansion_charge_m: expansion_charge * 1e3,
                    operating_loss_m: (-margin).max(0.) * 1e3,
                    redemption_shortfall_m: (-net + dividend + movement.supplier).max(0.) * 1e3,
                    family_orders_m: family_orders * 1e3 / 12.,
                    opening_wallet_m: opening_wallet * 1e3,
                    household_cash_change_m: (receipts - debit) * 1e3,
                    savings_orders_m: withdrawal * 1e3,
                    savings_draw_m: (opening_wallet - savings).max(0.) * 1e3,
                    private_earnings_m: wages * 1e3 / 12.,
                    savings_m: savings * 1e3,
                    private_use_m: (consumed + foreign_wallet + imported * e.imported_price) * 1e3,
                    consumer_imports_m: (foreign_wallet + imported * e.imported_price) * 1e3,
                    public_use_m: public * 1e3,
                    service_imports_m: service_fx * 1e3,
                    domestic_capacity_m: capacity * 1e3 / 12.,
                    domestic_used_m: (public_plant + consumed + domestic_build + local_extra) * 1e3,
                    idle_m: (idle - local_extra) * 1e3,
                    ordinary_orders_m: desired_wallet * 1e3 / 12.,
                    ordinary_filled_m: (paid_local + foreign_wallet) * 1e3,
                    basket_fallback_m: fallback * 1e3 / 12.,
                    direct_service_m: direct,
                    contract_paid_h: served * offer_staff * 1e6,
                    contract_bid_fx_m: staff * service_quote * 1e3,
                    service_tool_bid_m: tool_bid * 1e3,
                    source_service_m: made * 1e3,
                    source_service_saving_m: saving * 1e3,
                    operating_imports_m: operating_inputs * 1e3,
                    investment_m: (existing + extra) * 1e3,
                    capital_imports_m: (paid_equipment + extra_kit) * 1e3,
                    sales_investment_m: extra * 1e3,
                    sales_machinery_m: extra_kit * 1e3,
                    tracked_open_m: prior_tagged * 1e3,
                    tracked_saved_m: tagged * 1e3,
                    tracked_wages_m: movement.wages * 1e3,
                    tracked_spent_m: movement.spent * 1e3,
                    merchant_retired_m: movement.merchant * 1e3,
                    public_retired_m: movement.public * 1e3,
                    family_retired_m: movement.supplier * 1e3,
                    retail_price: quote,
                    next_price: price,
                    wallet_local_m: paid_local * 1e3,
                    wallet_imported_m: foreign_wallet * 1e3,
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
                    deferral_m: ((1. - fraction_invest) * invoice + delayed) * 1e3,
                    issue_open_m: prior_stock * 1e3,
                    issued_m: issued * 1e3,
                    retired_m: retired * 1e3,
                    current_issue_m: current * quote * 1e3,
                    family_issue_m: extra_issue * quote * 1e3,
                    issue_stock_m: stock * 1e3,
                    domestic_order_m: current * 1e3,
                    imported_order_m: imported * 1e3,
                    base_iqd: basic_iqd,
                    dividend_iqd,
                    attainment_m: service * 1e3,
                    science_m: programme * 1e3,
                    partnership_local_m: (public - service_fx) * 1e3,
                    ..Default::default()
                };
                ledger
                    .domestic
                    .push(crate::settlement::Domestic::statement(&row));
                ledger.foreign.push(crate::settlement::Foreign {
                    year,
                    month: month as u32 + 1,
                    opening_fx_m: row.opening_fx_m,
                    crude_m: oil * 1e3 / 12.,
                    other_exports_m: exports * 1e3 / 12.,
                    oil_cost_m: fiscal.oil_cost_m,
                    imported_inputs_m: operating * 1e3 / 12.,
                    net_export_fx_m: (sales - trade_inputs) * 1e3,
                    personal_fx_sold_m: row.personal_conversion_m,
                    personal_conversion_m: row.personal_conversion_m,
                    consumer_imports_m: row.consumer_imports_m,
                    service_imports_m: row.service_imports_m,
                    operating_imports_m: row.operating_imports_m,
                    capital_imports_m: row.capital_imports_m,
                    foreign_returns_m: row.foreign_returns_m,
                    industrial_requested_m: requested * cost_index * 1e3,
                    industrial_order_m: offer.industry * 1e3,
                    industrial_imports_m: offer.imported * 1e3,
                    industrial_deferred_m: delayed * 1e3,
                    industrial_reallocated_m: (ordinary - offer.ordinary) * 1e3,
                    industrial_available_m: (available - offer.ordinary * kit).max(0.) * 1e3,
                    industrial_cover_m: (protected
                        + household_inputs
                        + trade_inputs
                        + service_gross)
                        * e.industry.cover_months
                        * 1e3,
                    bridge_open_m: debt_open * 1e3,
                    bridge_draw_m: row.bridge_draw_m,
                    bridge_interest_due_m: debt_open * rate * 1e3 / 12.,
                    bridge_scheduled_m: bridge.monthly * 1e3,
                    bridge_interest_m: row.bridge_interest_m,
                    bridge_principal_m: row.bridge_principal_m,
                    bridge_debt_m: row.bridge_debt_m,
                    bridge_unused_m: unused * 1e3,
                    bridge_principal_arrears_m: bridge.overdue * 1e3,
                    bridge_interest_arrears_m: bridge.interest_unpaid * 1e3,
                    net_financing_m: row.net_financing_m,
                    reserves_m: row.reserves_m,
                    essential_gap_m: (protected - paid_basic).max(0.) * 1e3,
                });
                ledger.funding.months.push(Cash::from(&row));
                ledger.treasury.push(fiscal);
                ledger.utilities.push(*utility);
                ledger.months.push(row);
            }
        }
        y.budget_m = service_budget;
        y.paid_h_per_resident = y.paid_fte_m * 1600. / residents;
        y.wallet_bn = paid_wallet;
        y.household_bn = y.basic_domestic_bn + imported_basic + y.family_bn + paid_wallet;
        y.purchases_per_person = y.household_bn * 1e3 / residents;
        demand_history.close(y.basic_domestic_bn, paid_ordinary, residents);
        y.savings_bn = savings;
        y.closing_fx_bn = fx;
        y.debt_bn = bridge.debt;
        y.overdue_bn = bridge.overdue;
        y.interest_unpaid_bn = bridge.interest_unpaid;
        y.investment_bn =
            funded * fixed_domestic + y.capital_fx_bn + industrial_local + additional_local;
        y.capital_iqd_tn =
            (funded * fixed_domestic + industrial_local + additional_local) * e.iqd_per_usd / 1e3;
        y.deferred_capital_bn = deferred + (1. - funded).max(0.) * (fixed_domestic + fx_quote);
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
        y.reserve_bn = mutual.reserve;
        y.outstanding_claims_bn = mutual.outstanding;
        // Native technology procurement is narrower than the national
        // sourcing ledger. A completed year of orders must precede maturity.
        mature = tech_iqd > 0.
            && tech_iqd * 1e3 / e.iqd_per_usd >= tech_fx
            && y.draw_bn <= 1e-9
            && y.short_months == 0;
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
        backlog = (wallet_orders - wallet_debit).max(0.) / price;
        need_local = basic + wallet_orders + y.family_bn;
        supply = orders.retarget(
            supply,
            (q.local_cost * funded + purchased_kit) / d.design.build.ratio,
            capacity,
            wallet_orders,
            wallet_filled,
        );
        // These local plant orders open next year. Carry the qualification
        // cost through the same commissioning boundary as the paid assets.
        tools_due = q.local_cost * funded * build.tooling / 100. / 1.5;
        capital.settle::<DETAIL>(d, e, &context, &q, funded, ledger);
        capital.purchased += requested * 12. - deferred / cost_index + purchased_kit;
        if t + 1 < YEARS {
            factories_due[t + 1] += purchased_kit / d.design.build.ratio;
        }
        if DETAIL {
            d.services
                .close(year, offer, contracts, &mut ledger.public_services);
            // The integrated pathway meters AI through its dedicated fleet.
            // Reprice shared-host bids, without a second enrolment for those tasks.
            d.host.bids(
                year,
                wage,
                e.imported_price,
                y.paid_fte_m * 1e6,
                0.,
                &mut ledger.tasks,
            );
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
    let mut remaining = e.industry.line_bn * e.equipment_financed * 1e3;
    ensure!(
        ledger.industrial.len() == ledger.months.len(),
        "incomplete equipment book"
    );
    for (f, m) in ledger.industrial.iter().zip(&ledger.months) {
        remaining -= f.credit_m;
        ensure!(
            remaining >= -1e-6
                && (remaining - f.unused_m).abs() < 1e-6
                && (f.bought_m + f.deferred_m - f.requested_m).abs() < 1e-6
                && (f.imports_m + f.domestic_m - f.bought_m).abs() < 1e-6
                && (f.credit_m - m.equipment_draw_m).abs() < 1e-6
                && f.credit_m <= f.imports_m + 1e-6,
            "industrial contract imbalance"
        );
    }
    let mut saved = d.fiscal.savings / 1000.;
    for ((y, lines), r) in ledger
        .years
        .iter()
        .zip(ledger.lines.chunks_exact(d.lines.len()))
        .zip(&ledger.services)
    {
        let eq = |x: f64, y: f64| (x - y).abs() < 1e-7;
        let mut exports = d.design.opening.legacy(y.year, e);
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
        saved += y.wages_bn
            + y.pensions_bn
            + y.transfers_bn
            + y.prior_support_bn
            + y.protection_bn
            + y.dividend_bn
            + y.personal_conversion_bn
            - ledger.months.as_chunks::<12>().0[(y.year - 2027) as usize]
                .iter()
                .map(|m| (m.wallet_local_m + m.wallet_imported_m) * m.retail_price)
                .sum::<f64>()
                / 1e3;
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
                    y.imports_operating_bn
                        + y.imports_household_bn
                        + y.capital_fx_bn
                        + y.service_imports_bn
                )
                && eq(
                    y.issued_iqd_tn,
                    ledger
                        .deliveries
                        .as_chunks::<{ 12 * crate::residents::N }>()
                        .0[(y.year - 2027) as usize]
                        .iter()
                        .map(|d| d.issue_iqd_m)
                        .sum::<f64>()
                        / 1e6
                )
                && eq(saved, y.savings_bn)
                && r.assigned_m <= y.budget_m + 1e-7
                && r.completed_m <= y.adults + 1e-7
                && r.health_m <= y.health + 1e-7
                && eq(r.assigned_m + r.unassigned_m, r.paid_m),
            "unreconciled product, household, currency or service ledger in {}",
            y.year
        );
    }
    Ok(())
}

#[cfg(test)]
mod contract {
    use super::*;
    use serde::Deserialize;
    #[derive(Deserialize)]
    struct Observation {
        year: u32,
        month: u32,
        ordinary_orders_m: f64,
        ordinary_filled_m: f64,
        idle_m: f64,
        domestic_capacity_m: f64,
        next_retail_price: f64,
        bridge_draw_m: f64,
        bridge_interest_m: f64,
        bridge_principal_m: f64,
        bridge_debt_m: f64,
        due_m: f64,
        contribution_m: f64,
        paid_m: f64,
        closing_reserve_m: f64,
        outstanding_m: f64,
        closing_usd_m: f64,
    }
    #[test]
    fn component_equations_on_every_national_month() {
        use crate::residents::{Mutual, exchange, next_price};
        let e = crate::inputs::Economy::default();
        let mut loan = Bridge {
            debt: 0.,
            overdue: 0.,
            interest_unpaid: 0.,
            monthly: 0.,
            starts: [0.; YEARS * 12],
            expires: [0.; YEARS * 12],
        };
        let mut fund = Mutual::default();
        let mut fx = 0.;
        let mut price = 1.;
        let mut rows =
            csv::Reader::from_reader(&include_bytes!("../tests/reference/monthly.csv")[..]);
        let mut count = 0;
        for (i, row) in rows.deserialize::<Observation>().enumerate() {
            let r = row.unwrap();
            count += 1;
            let check = |x: f64, y: f64| {
                assert!(
                    (x - y).abs() < 1e-6,
                    "{}-{} expected {x}, got {y}",
                    r.year,
                    r.month
                )
            };
            price = next_price(
                price,
                r.ordinary_orders_m,
                r.ordinary_filled_m,
                r.domestic_capacity_m - r.idle_m,
                r.domestic_capacity_m,
                &e,
            );
            check(r.next_retail_price, price);
            let record = exchange(r.year, r.month, 0., &mut fx, &e);
            check(r.closing_usd_m, record.closing_usd_m);
            let insurance = fund.pay(r.year, r.month, r.due_m / 1000., f64::INFINITY, &e);
            check(r.contribution_m, insurance.contribution_m);
            check(r.paid_m, insurance.paid_m);
            check(r.closing_reserve_m, insurance.closing_reserve_m);
            check(r.outstanding_m, insurance.outstanding_m);
            let (principal, interest) = loan.due(i, e.reference_interest);
            check(r.bridge_interest_m, interest);
            check(r.bridge_principal_m, principal);
            loan.debt -= principal;
            loan.draw(
                (i / 12 + e.equipment_build_years as usize) * 12,
                e.reference_term_years as usize * 12,
                r.bridge_draw_m,
            );
            check(r.bridge_debt_m, loan.debt);
        }
        assert_eq!(count, 288);
    }
}
