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
    pub(crate) fn use_imports(&self) -> f64 {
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
    let mut processors = crate::materials::Fleet::default();
    if DETAIL {
        capital.sites.begin(d, e, 0);
        capital.sites.record(d, e, 0, 0., ledger);
        crate::participation::opening(ledger, d, e, &capital, &mut processors);
    }
    crate::participation::signal(d, &mut capital, open.pop, 0., 0.);
    let mut unused = e.industry.line_bn * e.equipment_financed;
    let mut shifted_km = 0.;
    let mut supplier_tools: f64 = 0.;
    let mut supplier_experience: f64 = 0.;
    let mut trial: f64 = 0.;
    let mut prior_supplier_sales = 0.;
    let mut producer_reserve = 0.;
    let mut fx_cover = 0.;
    let mut credit = 0.;
    let mut joint_months = 0u32;
    // Opening wage negotiations use the prior month's domestic sales.
    let mut previous_sales = crate::participation::opening_consumption(open.gdp) * 0.69 / 12.;
    let mut tools_due = 0.;
    // Each food machine produces for ten years beginning the year
    // after the invoice. Keep purchase years separate for retirement.
    let mut food_vintages = [0.; YEARS];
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
        service_fx_gap_bn: 0.,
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
    let mut holdings = crate::wallets::Holdings::new(terms, e);
    let mut tagged = 0.;
    let mut demand_history = crate::settlement::Demand::default();
    let mut gdp = open.gdp;
    let mut unmet_work = 0.;
    let mut unpaid_sites: f64 = 0.;
    let rules = e.response.as_ref();

    let mut surplus: f64 = 0.;
    let mut dividend = 0.;
    let mut wallet_due = 0.;
    let mut maintained = 1.;
    let mut prior_local_machines = 0.;
    let mut retained_due = 0.;
    let mut owner_due = 0.;
    let mut tax_payable = 0.;
    let mut mature = false;

    let mut health_progress = 0.;
    let mut school_progress = 0.;
    let mut adult_progress = 0.;
    let mut education = [0.; YEARS];
    let mut backlog = 0.;
    let mut stations = crate::power::Fleet::default();
    let plant = &d.utilities.stations;
    let unit = plant.quote(e);
    let mut incumbent: Option<f64> = None;
    let mut previous_peak = None;
    let mut previous_care = 0.;
    let mut previous_shop = 0.;
    let mut need_local: f64 = open.gdp - open.oil;
    let mut staff_pool = crate::services::Staff::default();
    let mut supply = d.basket.start;
    let mut price = 1.;
    let mut mutual = crate::residents::Mutual::default();
    let mut private_fx = e.opening_private_fx_bn;
    let mut fleet = crate::automation::Fleet::default();
    let mut hour_yield = 1.;
    let mut prior_work = opening_jobs - civil_jobs;
    let mut displaced: f64 = 0.;
    let mut benchmark = crate::residents::Benchmark::default();
    let mut insured_real = 0.;
    let mut prior_price = 1.;
    let mut prior_care = 0.;
    let mut prior_pay = 0.;
    let mature_share = if c.pathway & 16 != 0 { 0.5 } else { 0.30 };
    let mut suppliers = crate::suppliers::Industry::new(c.pathway & 2 != 0);
    let equipment_terms = &d.services.equipment;
    let mut facility = crate::grid_finance::Facility::new(e.grid_finance);
    let mut projects = crate::projects::Programme::new();
    let mut levy = 0.;
    let mut prior_housing_gap =
        (open.pop * 1e6 / crate::construction::size(d, e, 0) - capital.sites.adequate).max(0.);
    let managed = c.pathway & 4 != 0;
    for t in 0..YEARS {
        let previous = &d.pop[t];
        let pop = &d.pop[t + 1];
        let year = pop.year;
        // An explicit share applies from the first settled surplus, across all
        // sectors. The dividend still clears after prior claims, one month later.
        let share = e
            .resident_dividend_share
            .unwrap_or(if mature { mature_share } else { 0.14 });
        let residents = pop.total / 1e6;
        let rail_bid = e.make_local.rail_bid_bn(residents, shifted_km);
        let fleet_bid = e.make_local.fleet_month_bn(residents);
        let adults = pop.age_25_plus / 1e6;
        let retention =
            ((pop.age_25_plus - pop.age_20_24 / 5.) / previous.age_25_plus).clamp(0., 1.);
        let age = (t + 1) as f64 / YEARS as f64;
        let size = crate::construction::size(d, e, t + 1);
        let upgrades = capital.units(d, "upgrades");
        let commissioned = capital.open(t, d, e);
        let mut equipment = equipment_terms.quote(
            year,
            crate::residents::population(terms, year, pop.total),
            projects.places,
            e.imported_price,
        );

        // Only paid domestic tooling and launched factories can qualify to
        // replace imports. Use the study's 1.5 capital/output convention.
        capital.domestic += factories_due[t];
        supplier_tools += tools_due + factories_due[t] * build.ratio * build.tooling / 100. / 1.5;

        let housing_gap = (pop.total / size - capital.sites.adequate).max(0.);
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

            new_load: capital.purchased / open.gdp * e.grid_load_per_investment,
            // Bids for faster coordination affect the qualified fraction only.
            installed_bn: capital.domestic,
        };
        let initial = d.utilities.dispatch(e, &power_plan);
        let (authority, obligations) = treasury.authority(
            terms,
            oil * 920. * e.oil_share + 12. * (tax_payable * 1e3 + levy),
            terms.service_order(pop.total) * e.public_service_scale,
        );
        let inherited = open.legacy(year, e);
        let recurring = oil * 0.92 + inherited * (1. - e.existing_input_share * e.imported_price);
        let plan_open = crate::projects::Opening {
            year,
            index: pop.total / d.pop[0].total,
            reserves: fx * 1e3,
            bank: treasury.bank_cash(),
            fiscal: authority,
            arrears: obligations,
            wage,
            oil: oil_at(year),
            buyers: e.new_orders_factor,
            net_recurring_fx_m: recurring * 1e3,
        };
        let project =
            projects.book::<DETAIL>(&d.projects, &plan_open, &initial, &mut facility, ledger);
        let grid = project.grid;
        let grid_net = (grid.infra_capital_m - grid.service()) / 12000.;
        let project_work = (project.training + project.overlap + project.contract) / 12.;
        let project_receipt = project_work + project.capital / 12.;
        let operator_net = (project.renewal + project.draw
            - project.interest
            - project.reserve
            - project.dividends
            - project.deposit)
            / 12.;
        let project_support = project.protection / 12.;
        let project_invest = (project.capital + project.renewal) / 12000.;
        let project_kit = project.imports / 12000.;
        let project_local = project_invest - project_kit;
        let project_exports = (project.visits + project.digital) / 1000.;
        let project_operations = project.operations / 12000.;
        let mut dispatch = d.utilities.supply(e, &power_plan, &project.power);
        let workers = adults + pop.age_20_24 / 1e6;
        let civil = civil_jobs.min(workers);
        // Conventional offers and the hours required for current output
        // are distinct. Record the former even as productivity changes.
        // Existing employers schedule shifts against the grid available before
        // this year's programme dispatch. Later generation can serve homes
        // without restoring work already lost in the opening schedule.
        let opening_essential = initial
            .months
            .iter()
            .map(|m| fill(m.initial_served_gwh, m.essential_gwh))
            .sum::<f64>()
            / 12.;
        let base_jobs =
            (opening_jobs * 1.013_f64.powi(t as i32)).min(workers * terms.participation);
        let outage_jobs = base_jobs * 1e6 * 0.08 * (1. - opening_essential);
        let net_jobs = project.net_jobs() - outage_jobs;
        projects.wage_cover = fill(
            project.jobs + project.protection * 1e6 / wage,
            project.displaced + outage_jobs,
        );
        let offers = (base_jobs + net_jobs / 1e6).max(0.);
        let workload = (opening_jobs * (gdp + unmet_work) / open.gdp / hour_yield).max(offers);
        let gross_private = (workload - civil).max(0.);
        // The comparison policy can fill real vacancies beyond the
        // inherited employment path. Reuse the service workforce so a
        // participant cannot supply private and care hours simultaneously.
        let shift_pool = if e.flexible_shifts {
            let child = crate::services::Catalogue::child_share(year, terms.child_share);
            let older = crate::residents::age_share(year, terms.older_share, [0.040, 0.057, 0.074]);
            let adults = residents * (1. - child);
            let enabled = d
                .projects
                .participants(project.care_places, (adults - residents * older) * 1e6);
            adults * terms.participation + enabled / 1e6
        } else {
            offers
        };
        let available_h = (shift_pool - civil).max(0.) * 1.6e9;
        // Station and automation maintenance draw on the same opening
        // reserves. Exclude funds already committed to project invoices.
        let free_imports_m = (fx * 1e3)
            .min(
                (fx + recurring) * 1e3 + grid.infra_capital_m
                    - grid.service()
                    - project.imports
                    - project.operations,
            )
            .max(0.);
        let mut station = stations.open(
            t,
            plant,
            e,
            crate::power::Budget {
                local_m: surplus.max(0.) * 1e3,
                imports_m: free_imports_m,
                hours: available_h,
                mm3: dispatch.water_room,
                gwh: 0.,
            },
        );
        dispatch.connect(&station);
        let preview = |share: f64| {
            fleet.operate(
                &d.automation,
                e,
                &crate::automation::Resources {
                    t,
                    public_h: civil * 1.6e9,
                    private_h: gross_private * share * 1.6e9,
                    hours: (available_h - station.operating_h).max(0.),
                    wage: wage / 1600.,
                    cash_m: (surplus * 1e3 - station.upkeep_local_m - station.upkeep_fx_m).max(0.),
                    fx_m: (free_imports_m - station.upkeep_fx_m).max(0.),
                    power_gwh: dispatch.power_room,
                    water_mm3: (dispatch.water_room - station.cooling_mm3).max(0.),
                },
            )
        };
        // Retain public services and maintenance. A smaller private run
        // can still use the whole installed fleet, so recompute its hours
        // instead of scaling the original labour requirement linearly.
        let required_h = |share: f64, tasks: &crate::automation::Offer| {
            gross_private * share * (1. - tasks.private) * 1.6e9
                + tasks.support_h
                + station.operating_h
        };
        let mut tasks = preview(1.);
        let requested_h = required_h(1., &tasks);
        let mut work_share = 1.;
        if requested_h > available_h {
            let mut high = 1.;
            work_share = 0.;
            tasks = preview(0.);
            while high - work_share > 1e-15 {
                let trial = (high + work_share) / 2.;
                let offer = preview(trial);
                if required_h(trial, &offer) <= available_h {
                    work_share = trial;
                    tasks = offer;
                } else {
                    high = trial;
                }
            }
            tasks.unscheduled_private_h = (1. - work_share) * gross_private * 1.6e9;
        }
        let gross_private = gross_private * work_share;
        dispatch.operate(&d.utilities, e, tasks.power_gwh, tasks.water_mm3);
        let technology = tasks.active_bn;
        let local = tasks.share;
        let mut research = 0.;
        let mut overseas_research = 0.;
        let mut programme_total = 0.;
        let mut household_activity = 0.;
        // Operating approval checks annual inputs. Only the current invoice
        // falls due this month. Future bills cannot trigger an early loan.
        let support_h = tasks.support_h + station.operating_h;
        let task_fx = (tasks.imports_m + station.upkeep_fx_m) / 12000.;
        let task_grid = tasks.grid_m / 12000.;
        let task_local = (tasks.cash_m - tasks.imports_m) / 12000.;
        let essential_power = dispatch.essential;
        let municipal = dispatch.municipal;
        let power = dispatch.power;
        let water = dispatch.water;
        let utilities = dispatch.uptime;
        let capacity = dispatch.capacity_bn;
        let mut care = 0.;
        let clinic = capital.reach(d, "clinics").min(capital.reach(d, "beds"));
        let school = capital
            .reach(d, "schools")
            .min(capital.reach(d, "campuses"));
        let health = clinic * utilities;
        let reach = school * utilities;
        let service_target = terms.service_order(pop.total) * e.public_service_scale;
        let connected = (terms.connection + upgrades * size / pop.total).min(1.);
        let offer = d.services.quote(
            e,
            &crate::services::Request {
                year,
                route_km: [
                    if e.networks.city_rail {
                        d.layout.active(capital.units(d, "transit"))
                    } else {
                        capital.units(d, "transit")
                    },
                    capital.units(d, "rail"),
                ],
                residents_m: residents,
                opening_child_share: terms.child_share,
                connection: if service_target > 0. {
                    connected * essential_power * municipal
                } else {
                    0.
                },
                accessible_m: service_target * connected * essential_power * municipal,
                automation: tasks.service,
                specialist: tasks.saved_fractions().map(|v| v * tasks.scope),
                installed: tasks.controlled(),
                power: essential_power,
                water: municipal,
            },
        );
        let mut contracts = crate::services::Delivered::default();
        let older =
            residents * crate::residents::age_share(year, terms.older_share, [0.040, 0.057, 0.074]);
        let participants = d
            .projects
            .participants(project.care_places, (offer.care.adults_m - older) * 1e6);
        let workforce = offer.care.adults_m * terms.participation + participants / 1e6;
        let private = (gross_private * (1. - tasks.private) + support_h / 1.6e9)
            .min((workforce - civil).max(0.));
        let willing = (workforce - civil - private).max(0.) * e.care_take_up;
        let salary_order = civil * wage / 12.;
        let service_order = terms.service_order(pop.total) * e.public_service_scale;

        // Opening invitation only. Monthly settlement uses live bids below.
        let earned = private * wage / 1000.;
        let income = earned
            + dividend * 12.
            + (salary_order + terms.pensions + terms.transfers) * 12. / 1000.;
        let draws = if year >= e.withdrawal_from {
            1. - (1. - e.withdrawal_rate).powi(12)
        } else {
            0.
        };
        let desired_wallet = income * (1. - e.savings_rate) + savings * draws;
        let family_orders =
            demand_history.requested(e, residents, desired_wallet * (1. - open.use_imports()));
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
        suppliers.open(d, e, &capital, &dispatch, year, &orders.wants);
        let basic = orders.due;
        let input_cost = e.domestic_inputs_share * (1. - local) * e.imported_price;
        // A public wage is already included in the fiscal appropriation.
        let lost = if t == 0 {
            0.
        } else {
            (prior_work - private)
                .max(0.)
                .min((gross_private * tasks.private - support_h / 1.6e9).max(0.))
        };
        let previous_private = prior_work;
        let exposed_open = displaced;
        let prior_loss = insured_real;
        let returned = displaced.min((private - prior_work).max(0.) * e.transfer_uptake);
        if exposed_open > 0. {
            insured_real *= (exposed_open - returned) / exposed_open;
        }
        let new_loss = if prior_work > 0. {
            lost * prior_pay / prior_work / prior_price
        } else {
            0.
        };
        insured_real += new_loss;
        displaced += lost - returned;
        benchmark.release(displaced, lost);
        prior_work = private;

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
        let task_peak = dispatch
            .months
            .iter()
            .map(|m| m.task_gwh)
            .fold(0., f64::max);
        let legacy_power = dispatch
            .months
            .iter()
            .map(|m| m.generation_gwh - m.network_loss_gwh)
            .sum::<f64>();
        let decline = (incumbent.unwrap_or(legacy_power) - legacy_power).max(0.) * 2.;
        let growth = d.pop[(t + 3).min(YEARS)].total / pop.total;
        let peak_growth = 2. * (task_peak - previous_peak.unwrap_or(task_peak)).max(0.);
        let extra = peak_growth + (previous_care + previous_shop) * growth;
        let mut shop_peak: f64 = 0.;
        previous_peak = Some(task_peak);
        incumbent = Some(legacy_power);
        let needed = (dispatch.target(growth) + 12. * extra + decline) / plant.per_mw();
        let station_bid = stations.request(plant, t, needed, &mut station, unit, e) / 1000.;
        let context = Context {
            export_liquidity_bn: (fx - fx_cover).min(surplus - producer_reserve).max(0.),
            site: suppliers.site,
            qualified: trial >= 1. - 1e-8,
            t,
            choice: c,

            capacity_ratio: utilities,
            work_share,
            health,
            budget: annual_capital,
            homes_needed: housing_gap + capital.units(d, "homes"),
            demand: need_local.max(basic + desired_wallet + orders.optional_total + backlog),
            local_fraction: local,
            station_bid,
        };
        capital.credentials.prepare(d, e, &capital.sites, &tasks);
        let manufacturing = crate::automation::TASKS
            .iter()
            .position(|k| *k == "manufacturing")
            .unwrap();
        let gateway_reduction =
            tasks.saved_fractions()[manufacturing] * prior_local_machines * e.service_pass_through;
        let gateway_maintenance = 12. * (1. - gateway_reduction);
        let wallet_choice = crate::wallets::choose(e, gateway_maintenance);
        let mut q = capital.orders(d, e, &context);
        let operating = inherited * e.existing_input_share * e.imported_price + q.inputs + q.fees;
        let exports = inherited + q.receipts + project_exports;
        let domestic_share = 1. - e.tool_raw_share - e.tool_advanced_share;
        let source_factor = libm::pow(
            1. + supplier_experience / e.supplier_experience_bn,
            e.supplier_elasticity,
        );
        // The opening quote can use cash after operating costs and
        // recurring crude and inherited export receipts. Exclude future
        // orders and undrawn credit. This preview never buys equipment.
        let system_open_bid_bn = if DETAIL || !managed {
            let bid = tasks.bid(&d.automation, &fleet, e, wage / 1600., 1.);
            let available =
                surplus * 1e3 - station.upkeep_local_m - station.upkeep_fx_m - tasks.cash_m;
            let imports = (fx + recurring).max(0.) * 1e3;
            let staffed = ((workers - civil) * 1.6e9 - support_h).max(0.);
            let fraction = fill(available, bid.total_m)
                .min(fill(
                    imports - station.upkeep_fx_m - tasks.imports_m,
                    bid.equipment_m,
                ))
                .min(fill(staffed, bid.installers_h));
            fraction * bid.equipment_m / 1e3
        } else {
            0.
        };
        let mut y = Year {
            opening_essential,
            outage_jobs,
            system_open_bid_bn,
            source_experience_bn: supplier_experience,
            source_factor,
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
            service_exports_bn: q.services + project_exports,
            visitor_trips_m: q.trips,
            grid_mw: e.initial_grid_mw * (1. - e.depreciation).powi(t as i32) + station.online_mw,
            commissioned_mw: station.commissioned_mw,
            supplier_capacity_bn: capacity,
            automation_stock_bn: technology,
            task_public_rate: tasks.public,
            task_private_rate: tasks.private,
            task_work_h: workload * 1.6e9 - tasks.unscheduled_private_h,
            task_public_h: civil * 1.6e9,
            task_saved_h: (gross_private * tasks.private + civil * tasks.public) * 1.6e9,
            task_support_h: support_h,
            task_service_bn: tasks.cash_m / 1e3,
            task_service_fx_bn: tasks.imports_m / 1e3,
            eligible_share: tasks.scope,
            task_service_rate: tasks.service,
            conventional_scope: e.automation_efficiency,
            task_eligible_h: (workload * 1.6e9 - tasks.unscheduled_private_h) * tasks.scope,
            task_build_pool_h: gross_private * 1.6e9 * 0.15 * (1. - tasks.build),
            private_offered_h: (offers - civil).max(0.) * 1.6e9,
            private_available_h: available_h,
            private_needed_h: requested_h,
            task_requested_h: workload * 1.6e9,
            grid_decline_gwh: decline,
            task_peak_growth_gwh: peak_growth,
            grid_demand_gwh: (needed + station.advance_replacement_mw) * plant.per_mw(),
            gateway_reduction,
            gateway_maintenance,
            grid_stage_h_per_mw: unit.hours,

            deferred_programme_m: project.deferred,
            site_route: context.site.route,
            site_outage: context.site.outage,
            site_solar: context.site.solar,
            site_scarcity: context.site.scarcity,
            site_digital: context.site.digital,
            site_cold: context.site.cold,
            supplier_bn: supplier_tools,
            utilisation_limit: dispatch.uptime,
            output_usd_h: if opening_jobs > 0. {
                open.gdp * hour_yield / (opening_jobs * 1.6)
            } else {
                0.
            },
            managed_share: tasks.share,
            housing_gap,
            legacy_bn: inherited,
            oil_cost_bn: oil * 0.08,
            released_fte_m: lost,
            exposed_fte_m: displaced,

            power_ratio: power,
            water_ratio: water,

            ..Default::default()
        };
        y.private_assigned_h = gross_private * (1. - tasks.private) * 1.6e9 + support_h;
        y.private_work_share = work_share;
        y.task_unserved_h = tasks.unscheduled_private_h;
        y.staff_export_gap_bn = q.staff_export_gap_bn;
        let mut ordinary_local = 0.;
        let mut paid_wallet = 0.;
        let mut paid_ordinary = 0.;
        let food_capacity = food_vintages[t.saturating_sub(10)..t].iter().sum::<f64>() * 2. / 12.;
        let mut import_orders_m = [0.; 12];
        let mut dedicated_machines = 0.;
        let mut wallet_orders = 0.;
        let mut shortages = crate::residents::Shortages::default();

        let mut wallet_debit = 0.;
        let mut imported_basic = 0.;
        let mut care_draw = [0.; 12];
        let mut min_service: f64 = 1.;
        let fx_quote = q.fx() * e.imported_price;
        let fixed_domestic = q.total() - q.fx();
        let progress = 1. - libm::pow(1. - age, build.early);
        let machinery = 0.5 + (e.capital_import_share - 0.5) * progress;
        let deflator = 1. - machinery + machinery * e.imported_price;
        let kit = machinery * e.imported_price / deflator;
        let renewal = ((e.annual_maintenance + e.depreciation) * (capital.domestic + 0.92 * oil)
            + q.upkeep)
            / 12.;
        // The annual service bid uses commissioned sites. Actual providers,
        // travel costs and classroom rotations determine how far it goes.
        let school_seats =
            school * d.sites.iter().find(|s| s.id == "schools").unwrap().quantity * 900. / 1e6;
        let youth_need = y.students * (18. - d.dev.iraq.expected_school_years).max(0.) / 20.;
        let tender = (residents * clinic * 80.
            + (school_seats * c.shifts as f64).min(youth_need + adults * c.uptake) * 700.)
            * e.attainment_share
            / 12000.;
        let requested = if e.investment_share > 0. {
            e.industry.ask(year)
        } else {
            0.
        };
        let local_share = 1. - e.industry.import_share;
        let cost_index = local_share + e.industry.import_share * e.imported_price;
        let mut bills = crate::materials::Bills::default();
        let mut december_met = false;
        let mut reserve_path = [0.; 12];
        let mut industrial_local = 0.;
        let mut investments_m = [0.; 12];
        let mut industrial_m = [0.; 12];
        let mut denied = 0.;
        let mut deferred = 0.;
        for (month, utility) in dispatch.months.iter_mut().enumerate() {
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

            fx += sales + other - task_fx + grid_net;
            let mut budget = crate::treasury::Budget {
                year,
                month: month as u32 + 1,
                crude_m: oil * 1e3 / 12.,
                net_exports_m: (exports - project_exports - operating) * 1e3 / 12.,
                upkeep_m: q.upkeep * 1e3 / 12.,
                tax_due_m: tax_payable * 1e3,
                programme_tax_m: project.taxes / 12.,
                new_credit_m: project.credit / 12.,
                repaid_credit_m: project.principal / 12.,
                impairment_m: project.impairment / 12.,
                commitments_m: project_receipt + project_support - grid_net * 1e3,
                salary_m: salary_order,
                services_m: service_order,
                redeemable_m: (stock - tagged) * 1e3,
            };
            let extra_room = treasury.uncommitted(terms, e, &budget);
            let care_order = &offer.care;
            let qualified = staff_pool.qualified;
            // The annual programme settles in twelve instalments. Hold only
            // the net shortfall on future scheduled bills, then restore this
            // earmark to closing reserves. It is neither an import nor a loan.
            let scheduled =
                (operating + oil * 0.08) / 12. + project_kit + project_operations + task_fx
                    - sales
                    - grid_net;
            let committed_fx = scheduled.max(0.) * (11 - month) as f64;
            fx -= committed_fx;
            let care_fx_available =
                (fx - (operating + oil * 0.08) / 12. - project_kit - project_operations) * 1000.
                    - offer.imports_m;
            let paid_hours = salary_order * 1600. / wage;
            let baseline = paid_hours * (1. - tasks.public);
            let released = paid_hours * tasks.public * e.public_redeployment;
            let free_hours = (released - (offer.staff_h_m - baseline).max(0.)).max(0.);
            let spare_power = utility.care_spare();
            let (supplement, extra_care_limit) =
                if care_fx_available >= 0. && offer.staff_h_m <= baseline + released {
                    care_order.purchase(
                        extra_room,
                        wage,
                        willing.min(qualified),
                        care_fx_available,
                        free_hours,
                        utility.care_spare(),
                    )
                } else {
                    (0., "opening")
                };
            let new_hours = (supplement * care_order.staff - free_hours).max(0.);
            // Existing staff retain their hours. A newly displaced worker can
            // only take a funded opening in a subsequent settlement.
            let posts = new_hours * 12. / 1600.;
            let openings = (posts - prior_care * libm::pow(e.care_retention, 1. / 12.)).max(0.);
            let incumbent = if month == 0 { exposed_open } else { displaced };
            let previous_loss = if month == 0 { prior_loss } else { insured_real };
            let candidates =
                (incumbent - if month == 0 { returned } else { 0. }).max(0.) * e.transfer_uptake;
            let insured_pay = if incumbent > 0. {
                previous_loss * price * 1000. / incumbent
            } else {
                0.
            };
            let base_pay = new_hours * wage / 1600.;
            let premium = (insured_pay - wage / 12.).max(0.);
            let mut matched = openings.min(candidates);
            if premium > 0. {
                matched = matched.min(
                    (extra_room - supplement * care_order.inputs - base_pay).max(0.) / premium,
                );
            }
            prior_care = posts - matched;
            let care_pay = base_pay + matched * premium;
            care_draw[month] = care_order.grid(supplement);
            let care_cost = supplement * care_order.inputs;
            let care_imports = supplement * care_order.fx;
            budget.salary_m += care_pay;
            budget.services_m += care_cost;
            let fiscal = treasury.settle(terms, e, budget);
            levy = fiscal.export_tax_m;
            let public = (fiscal.salary_m + fiscal.services_m + project_work) / 1e3;
            y.public_bn += public;

            y.pensions_bn += fiscal.pensions_m / 1e3;
            y.transfers_bn += (fiscal.transfers_m + project_support) / 1e3;
            y.prior_support_bn += fiscal.prior_support_m / 1e3;
            y.treasury_debt_bn = fiscal.debt_m / 1e3;
            y.treasury_arrears_bn = fiscal.arrears_m / 1e3;
            y.treasury_revenue_bn += fiscal.revenue_m / 1e3;
            let trade_inputs = operating / 12. + fiscal.oil_cost_m / 1e3;
            fx -= trade_inputs + project_kit + project_operations;
            // Staffed contracts are inside the paid public invoice. Pay
            // the foreign portion once, before pricing residual needs.
            let staff = fill(fiscal.salary_m, salary_order)
                .min(fill(baseline + released, offer.staff_h_m))
                .min(fill(fiscal.services_m, service_order));
            let service_quote = (offer.imports_m + care_imports) / 1e3;
            let served = staff.min(fill(fx.max(0.), service_quote));
            let service_gross = served * service_quote;
            let service_fx_gap = (staff - served).max(0.) * service_quote;
            s.service_fx_gap_bn += service_fx_gap;
            let direct = served * offer.cost_m;
            // Salary rights survive automation. Count actual public shifts
            // only where there is retained work, a reassignment or a care post.
            let reassigned_h = ((offer.staff_h_m * served - baseline).max(0.)
                + supplement * care_order.staff
                - new_hours)
                .max(0.)
                * 1e6;
            let payroll_cover = fill(fiscal.salary_m, fiscal.salary_m + fiscal.salary_gap_m);
            let public_base = civil * 1e6 * (1. - tasks.public) + posts * 1e6;
            let public_paid = public_base * payroll_cover + reassigned_h * 12. / 1600.;
            let public_offer = if payroll_cover > 0. {
                public_paid / payroll_cover
            } else {
                public_base
            };
            y.paid_fte_m += (private + public_paid / 1e6) / 12.;
            let offer_staff = served * offer.staff_h_m + supplement * care_order.staff;
            let training = staff_pool.train(
                i,
                care_order.mentors * served,
                (care_order.staff - free_hours).max(0.) * 12. / 1600.,
                willing,
                e,
            );
            let met = fill(
                care_order.base * served + care_order.gap * supplement,
                care_order.need,
            );
            care += met / 12.;
            contracts.extra += supplement;
            contracts.requests += 1.;
            contracts.months += served;
            let tool_bid = (served * offer.tool_m + supplement * care_order.tools) / 1e3;
            fx -= service_gross;

            // Public administration is already paid by salary. Reserve
            // plant only for suppliers delivering the domestic service bill.
            let public_plant = ((fiscal.services_m + project_work) / 1e3 - service_gross
                + project_local)
                .max(0.)
                .min(capacity / 12.);
            let unstaffed = (capacity / 12. - public_plant).max(0.) * (1. - work_share);
            y.unstaffed_capacity_bn += unstaffed;
            let capacity = capacity - unstaffed * 12.;
            let remaining_plant = (capacity / 12. - public_plant).max(0.);
            // A protected order competes for available plant only after
            // local operating renewals. Wallet and family deliveries below
            // use the actual remaining plant once renewals have cleared.
            let basket_pool = (remaining_plant - renewal * (1. - kit)).max(0.);
            let orders = basket(direct, price, remaining_plant * 12.);
            let basic = orders.due;
            let domestic_basic = orders.local_total;
            // If every line is filled there is no import invoice. Summing
            // weighted lines can leave a rounding residue against the order
            // total, which would otherwise cancel all goods at zero FX.
            // Retain the archived aggregate subtraction for study replication.
            let missing = if !e.replicate_study && orders.local == orders.requested {
                0.
            } else {
                (basic - domestic_basic).max(0.)
            };
            let protected = (domestic_basic * input_cost + missing * e.imported_price) / 12.;
            // The household maintenance contract is signed before the
            // discretionary order book opens, even though paid at checkout.
            let order_fx = (fx
                - equipment.foreign_bn
                - ((scheduled + equipment.foreign_bn).max(0.) - scheduled.max(0.))
                    * (11 - month) as f64)
                .max(0.);
            let window = rules.and_then(|r| r.credit_for(year, month as u32 + 1));
            let emergency = ((protected - fx).max(0.) * e.essential_shortfall_financed)
                .min(window.map_or(f64::INFINITY, |c| c.1));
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
            // Wage negotiations draw on collected sales. Paid shifts set the
            // funded top-up, never an upper bound on negotiated pay.
            let foreign_pay = (exports - project_exports - operating).max(0.) / 12. * 0.25;
            let negotiated =
                (previous_sales * 0.32 + prior_supplier_sales * 0.25 + net_jobs * wage / 12e9)
                    .max(0.)
                    + foreign_pay;
            // Negotiate against the original offer. Re-dispatching a
            // smaller run does not turn refused shifts into paid work.
            let shifts = requested_h / 1.6e9;
            // A zero-sized order can be fully covered, but zero accepted
            // shifts cannot earn a share of last month's sales or convert FX.
            let offered = if shifts > 0. {
                negotiated * fill(private, shifts)
            } else {
                0.
            };
            // Equipment orders have first call on this cash. The invoice
            // itself is settled once, in the household import account below.
            let available_pay = (opening_producer + sales - trade_inputs - equipment.foreign_bn
                + (fiscal.services_m + project_receipt + operator_net
                    - 1000. * (project_kit + project_operations)
                    + fiscal.old_services_settled_m
                    + fiscal.new_credit_m
                    - fiscal.repaid_credit_m
                    - fiscal.oil_allocated_m
                    - fiscal.export_tax_m)
                    / 1e3
                - service_gross
                - task_fx
                - task_local
                - station.upkeep_local_m / 12000.
                - utility.shift_invoice_m / 1e3)
                .max(0.);
            let wages = 12.
                * offered
                    .min(available_pay)
                    .max((earned / 12.).min(available_pay + current * price * (1. - e.sales_tax)));
            y.wages_bn += wages / 12. + fiscal.salary_m / 1e3;
            let per_resident = 1000. * e.iqd_per_usd / residents;
            let eligibility = fill(current, basic / 12.);
            let special = eligibility * e.care_cost_iqd * e.care_supplement_share;
            let basic_iqd = (current * per_resident - special).max(0.) * price;
            let due_iqd =
                (basic / 12. * per_resident - e.care_cost_iqd * e.care_supplement_share).max(0.);
            let (improved, shortfall) = benchmark.value(
                country,
                basic_iqd,
                due_iqd,
                direct * per_resident / 1000.,
                price,
            );
            let gross_loss = insured_real * price;
            let replaced = gross_loss.min(matched * insured_pay / 1000.);
            let loss = (gross_loss - replaced).max(0.);
            let outstanding = if gross_loss > 0. {
                loss / gross_loss
            } else {
                1.
            };
            let offset = outstanding * improved * displaced / (1000. * e.iqd_per_usd);
            let gap = outstanding * shortfall * displaced / (1000. * e.iqd_per_usd);
            let due = loss.min(gap.max(loss * e.replacement_rate - e.taper * offset));
            // Reserve the assessment for the investment bid. It is neither
            // spendable income nor a payment until senior invoices clear.
            let assessment = mutual.assessment(due, e).min(surplus.max(0.));
            let paid_dividend = dividend;
            let retained_paid = retained_due;
            y.retained_paid_bn += retained_paid;
            let equity = owner_due;
            // Repair workers have already been paid by the technology provider.
            // Only its contracted resident share returns to the household.
            let technology_return = tasks.repair_m() * e.repair_distribution / 12000.;
            let wallet_paid = wallet_due;
            y.wallet_paid_bn += wallet_paid;
            y.technology_return_bn += technology_return;
            y.common_dividend_bn += equity;
            y.dividend_bn += paid_dividend;
            y.programme_dividends_bn += project.dividends / 12000.;
            let receipts = wages / 12.
                + (fiscal.household_m() + project_support + project.dividends / 12.) / 1e3
                + equity
                + paid_dividend
                + retained_paid
                + wallet_paid
                + technology_return
                + other;
            let opening_wallet = savings;
            // Protected imports have already cleared separately. Only unfilled
            // cash needs could be ordered again through the household wallet.
            let (nominal, withdrawal) = crate::settlement::Wallet {
                opening: savings,
                received: receipts - other,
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
            // Compare the same optional order across two suppliers. Declining
            // leaves the money in the wallet. Neither route issues new IQD.
            use crate::inputs::WalletChoice;
            let contest = (wallet_paid * (1. - e.savings_rate)).min(nominal);
            let declined = if wallet_choice == WalletChoice::Decline {
                contest
            } else {
                0.
            };
            let nominal = nominal - declined;
            let desired_wallet = nominal * 12. / price;
            let paired = ((contest - declined) * 12. / price)
                .min((desired_wallet - equipment.foreign_bn * 12.).max(0.));
            let chosen = paired
                * match wallet_choice {
                    WalletChoice::Foreign => 1.,
                    WalletChoice::Split => 0.5,
                    _ => 0.,
                };
            let regular = desired_wallet - paired;
            wallet_orders += nominal;
            let scale = 1. - libm::pow(1. - age, build.early);
            let imported_need = open.use_imports();
            // Qualification tracks commissioned tools. Electricity and
            // water already reduce this month's staffed plant and therefore
            // the room for orders below. Derating tools here as well would
            // withdraw qualified bids a second time.
            let replacement = (regular * (imported_need - build.domestic / 100.).max(0.) * scale)
                .min(supplier_tools);
            // Give the launch and confirmed construction bids first call on
            // installation capacity after essentials. Apply the national
            // import fallback only to unfilled local orders.
            // A maintenance contract is inside the household order. Reserve
            // its foreign portion before reallocating the remaining wallet.
            let ordinary_need = (regular * imported_need - replacement - project.repair / 1000.)
                .max(equipment.foreign_bn.min(desired_wallet / 12.) * 12.)
                + chosen;
            // A different order within the same wallet. Never divert a
            // selected import, an equipment contract or a protected order.
            let shifted =
                rail_bid.min((ordinary_need - chosen - equipment.foreign_bn * 12.).max(0.));
            y.car_redirect_bn += shifted / 12.;
            let ordinary_need = ordinary_need - shifted;
            let local_demand = (desired_wallet - ordinary_need).max(0.);
            let booked_plant = (remaining_plant - domestic_basic / 12.).max(0.);
            let launch = requested * local_share;

            let invest = |value| {
                crate::industry::investment_target(
                    value + project_local - project_operations - task_fx,
                    target,
                    project_invest,
                    kit,
                )
            };
            let sales_base =
                public - service_gross + sales - trade_inputs - paid_basic + prior_supplier_sales;
            let planned = if launch > 0. {
                invest(sales_base + current)
            } else {
                0.
            };
            let local_room = (booked_plant - renewal.max(planned) * (1. - kit) - launch).max(0.);
            let wallet_lines = orders.wallet(local_demand.min(12. * local_room));
            let wallet = wallet_lines.iter().sum::<f64>();
            let fallback = (local_demand - wallet).max(0.) * e.import_fallback;
            let wallet_imports = ordinary_need + fallback;
            let household_inputs = (wallet * input_cost + wallet_imports) / 12.;
            // A rolling reserve for the next settlement uses today's protected bill.
            // Keep the balance in FX. The next month may spend it, and neither
            // a draw nor a second household order is posted for the reserve.
            let reserved_fx = if rules.is_some_and(|r| r.protect_inputs) && i + 1 < YEARS * 12 {
                protected.min((fx - wallet * input_cost / 12. - equipment.foreign_bn).max(0.))
            } else {
                0.
            };
            let available = (fx - household_inputs - reserved_fx).max(0.);

            // Only settled receipts finance the bid. Working credit and
            // loans must subsequently be excluded from owner returns.
            let shift = utility.shift_invoice_m / 1000.;
            let base_cash = sales
                + (fiscal.services_m + project_receipt + operator_net
                    - 1000. * (project_kit + project_operations)
                    + fiscal.old_services_settled_m
                    + fiscal.new_credit_m
                    - fiscal.repaid_credit_m
                    - fiscal.oil_allocated_m
                    - fiscal.export_tax_m)
                    / 1000.
                - service_gross
                - trade_inputs
                - shift
                - task_local
                - station.upkeep_local_m / 12000.
                - task_fx
                - wages / 12.
                - principal
                - interest
                - paid_basic;
            let local_inputs = wallet * input_cost / 12.;
            let local_payment = fx.max(0.).min(local_inputs);
            let delivered = fill(local_payment, local_inputs);
            let projected_wallet =
                (wallet_imports / 12.).min((fx - local_payment - reserved_fx).max(0.));
            let replacements = crate::input_orders::Tender {
                year,
                month: month as u32 + 1,
                requested_bn: (wallet_imports / 12. - equipment.foreign_bn).max(0.),
                imported_bn: (projected_wallet - equipment.foreign_bn).max(0.),
                spare_bn: (local_room - wallet / 12.).max(0.),
            }
            .award::<DETAIL>(country, ledger);
            let substituted = replacements.iter().sum::<f64>();
            let gross_local = wallet * delivered / 12. + substituted;
            // Equal-quality processing saves 16 cents per dollar of
            // accepted output less six cents of servicing and replacement.
            // Only the paid wallet order earns a rebate. No IQD is issued.
            let food = gross_local * orders.wants[0];
            let uptime = utility
                .process_water_ratio
                .min(fill(utility.served_gwh, utility.initial_load_gwh));
            let processed = food.min(food_capacity * uptime);
            let gain = processed * 0.10;
            let rebate = gain * 0.75;
            let paid_local = gross_local - rebate;
            let net_receipts = |local: f64, imported: f64| {
                base_cash + local * price * (1. - e.sales_tax) + imported * (price - 1.)
                    - local_payment
            };
            let funds = (opening_producer - assessment
                + net_receipts(current + paid_local, projected_wallet))
            .max(0.);
            let value = sales_base + paid_local - local_payment;
            let wanted = invest(value);
            // Physical installation room includes displaced local projects only once.
            let idle = (booked_plant - wallet / 12. - substituted).max(0.);
            let ordinary = wanted
                .min(funds)
                .min(idle / (1. - kit))
                .min(available / kit);
            let purchase = crate::industry::Resources {
                ordinary,
                renewal,
                kit,
                room: idle,
                fx: available,
                cash: funds,
                cover: (protected
                    + household_inputs
                    + trade_inputs
                    + service_gross
                    + project_kit
                    + project_operations
                    + task_fx)
                    * e.industry.cover_months,
                unused: if arrears > 1e-9 {
                    0.
                } else {
                    unused.min(window.map_or(f64::INFINITY, |c| c.0))
                },
            }
            .buy(
                requested * cost_index,
                e.industry.import_share * e.imported_price / cost_index,
            );

            let paid_equipment = purchase.ordinary * kit + purchase.imported;
            let loan = purchase.draw;
            unused -= loan;
            let launch = t + e.equipment_build_years as usize;
            if launch < YEARS {
                factories_due[launch] += purchase.industry / cost_index / d.design.build.ratio;
            }
            industrial_local += purchase.industry - purchase.imported;
            industrial_m[month] = purchase.industry * 1e3;
            let delayed = (requested * cost_index - purchase.industry).max(0.);
            deferred += delayed;
            if DETAIL {
                ledger.industrial.push(crate::industry::Funding {
                    year,
                    month: month as u32 + 1,
                    opens: year + e.equipment_build_years,
                    requested_m: requested * cost_index * 1e3,
                    bought_m: purchase.industry * 1e3,
                    imports_m: purchase.imported * 1e3,
                    domestic_m: (purchase.industry - purchase.imported) * 1e3,
                    credit_m: loan * 1e3,
                    unused_m: unused * 1e3,
                    deferred_m: delayed * 1e3,
                    ordinary_m: purchase.ordinary * 1e3,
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
            fx -= local_payment;

            y.food_orders_bn += food;
            y.automated_bn += processed;
            y.food_rebate_bn += rebate;
            y.food_cost_gain_bn += gain;
            let foreign_wallet = (wallet_imports / 12.).min((fx - reserved_fx).max(0.));
            fx -= foreign_wallet;
            let (equipment_fx, equipment_gap) = equipment.settle(paid_local, foreign_wallet);
            paid_wallet += paid_local + foreign_wallet;
            paid_ordinary += paid_local;

            let debit = (paid_local + foreign_wallet) * price;
            let movement = crate::settlement::Circulation {
                opening: stock,
                saved: tagged,
                payroll: wages / 12.,
                wallet: opening_wallet + receipts,
                purchases: debit,
                local: paid_local * price,
                treasury_room: fiscal.public_retired_m / 1e3,
                retained: 0.,
                family: 0.,
            };
            let recirculated = holdings.clear(crate::wallets::Month {
                payroll: wages / 12. + (fiscal.salary_m + fiscal.salary_catchup_m) / 1e3,
                income: receipts - other,
                tagged: movement.trace(e).wages,
                order: nominal,
                declined,
                spent: debit,
                draw_rate: if opening_wallet > 0. {
                    withdrawal / opening_wallet
                } else {
                    0.
                },
                spend: 1. - e.savings_rate,
            });
            let merchant = movement.trace_with_returns(e, Some(recirculated)).merchant;

            wallet_debit += debit + rebate * price;

            y.imports_household_bn += foreign_wallet + imported * e.imported_price;
            let consumed = current + paid_local;
            let operating_inputs =
                current * input_cost + local_payment + task_fx + project_operations;
            let existing = purchase.industry + purchase.ordinary;
            let domestic_build = existing - paid_equipment;
            let idle = (remaining_plant - consumed - domestic_build).max(0.);
            let ready_local = idle + current;
            // Reopen only the increment justified by delivered sales.
            // Dedicated industrial plant is a separate funded programme.
            let receipts_net = net_receipts(consumed, foreign_wallet);
            let flexible_cash = opening_producer + receipts_net - assessment - existing + loan;
            let revised = invest(value + current);
            let extra = (revised - wanted)
                .max(0.)
                .min(flexible_cash.max(0.))
                .min((fx - reserved_fx).max(0.) / kit)
                .min(idle / (1. - kit));
            let extra_kit = extra * kit;
            let local_extra = extra - extra_kit;
            let slack = (idle - local_extra).max(0.);
            // Reassign only uncommitted construction after maintenance.
            // Domestic contracts return to firms as service receipts.
            // Domestic installation is paid back to the construction firms.
            // The mutual collects contributions after the joint programme.
            let joint_cash = flexible_cash + assessment + purchase.industry
                - purchase.imported
                - merchant
                - extra;
            let liquid = opening_producer.min(joint_cash).max(0.);
            let space = liquid.min(capacity / 12. * e.partnership_capacity_share);
            let flexible = (purchase.ordinary - renewal).max(0.) * (1. - kit);
            let local_work = space.min(flexible * e.partnership_local_share);
            let programme = tender.min((space.min(slack + flexible) - local_work).max(0.));
            let domestic_contract = local_work + programme;

            let reassigned = if kit < 1. {
                (domestic_contract - slack).max(0.) / (1. - kit)
            } else {
                0.
            };
            // Joint research, environmental and cultural work draws on cash
            // remaining after signed imports and domestic contracts. Loans
            // cannot pay for the programme or build prior experience.
            let bills_due = paid_basic
                + project_kit
                + project_operations
                + trade_inputs
                + task_fx
                + staff * service_quote
                + local_payment
                + (purchase.ordinary + extra) * kit
                + purchase.imported
                + foreign_wallet;
            let protected_fx = bills_due * 6. + bridge.debt;
            let fx_room = (fx - extra_kit - reserved_fx).max(0.);
            let permitted = draw == 0.
                && service_fx_gap < 1e-10
                && wallet_imports / 12. - foreign_wallet - substituted < 1e-10
                && arrears < 1e-10
                && paid_basic + 1e-10 >= protected;
            let ramp = ((joint_months + 1) as f64 / 60.).min(1.);
            let ready = (slack - domestic_contract).max(0.).min(
                (capacity / 12. * e.partnership_capacity_share - domestic_contract).max(0.) * ramp,
            );
            let foreign_share = d.dev.foreign_share;
            let joint_offer = country.joint_bids.as_ref().map(|bids| bids[i]);
            let joint = if permitted {
                (liquid - domestic_contract)
                    .max(0.)
                    .min(ready / (1. - foreign_share))
                    .min((fx_room - protected_fx).max(0.) / foreign_share)
                    .min(joint_offer.unwrap_or(f64::INFINITY))
            } else {
                0.
            };
            let partner_fx = joint * foreign_share;
            let partnership = domestic_contract + joint - partner_fx;
            let experience = joint_months;
            if partner_fx > 1e-10 {
                joint_months += 1;
            }
            fx -= partner_fx;
            research += partnership - programme;
            overseas_research += partner_fx;
            programme_total += partnership + partner_fx;
            let public = public + partnership + partner_fx;
            y.public_bn += partnership + partner_fx;
            let other_paid = purchase.ordinary + extra - reassigned;
            fx += reassigned * kit - extra_kit;

            // The five import books compete for the same remaining plant.
            // No subsequent bid can reuse installed throughput, a supplier
            // invoice or the FX portion already redirected to local firms.
            let spare = (slack - partnership).max(0.);
            let qualified_tools = (supplier_tools * source_factor - replacement).max(0.) / 12.;
            // A resident who elected the imported offer has already selected
            // its supplier. This invoice cannot also support a replacement bid.
            let selected_imports = chosen / 12.
                * fill(
                    (foreign_wallet - equipment_fx).max(0.),
                    (wallet_imports / 12. - equipment.foreign_bn).max(0.),
                );
            let bids = crate::industry::Bids {
                machines: other_paid * kit,
                factory: (q.inputs - q.service_inputs).max(0.) / 12.,
                service: tool_bid,
                household: (foreign_wallet - equipment_fx - selected_imports).max(0.),
                business: q.service_inputs / 12.,
            };
            let specific = suppliers.supply(
                &d.suppliers,
                e.local_bids.invite(bids),
                spare / domestic_share,
                utility,
                care_draw[month],
            );
            let reserved = specific.made.total();
            // Finished foreign systems compete only for unassigned machine
            // orders. Keep dedicated components with the original suppliers.
            // The lot is inside this invoice, never an additional FX payment.
            let unassigned = (bids.machines - specific.reserved.machines).max(0.);
            let foreign_bid = if managed {
                0.
            } else {
                system_open_bid_bn / 12.
            };
            let foreign_lot = foreign_bid.min(unassigned);
            y.system_import_lots_bn += foreign_lot;
            let generic = crate::industry::Bids {
                machines: unassigned - foreign_lot,
                household: (bids.household - specific.reserved.household).max(0.),
                ..bids
            };
            let fleet_order = fleet_bid.min(generic.machines);
            let (mut made, fleet_made) = e.local_bids.invite(generic).prioritise(
                qualified_tools,
                (spare - reserved * domestic_share).max(0.),
                domestic_share,
                e.make_local.resident_first,
                fleet_order,
            );
            y.fleet_orders_bn += fleet_order;
            y.fleet_delivered_bn += fleet_made;
            made.household += specific.made.household;
            made.machines += specific.made.machines;
            let qualified_tools = qualified_tools + reserved;
            utility.shop_gwh = specific.gwh;
            shop_peak = shop_peak.max(specific.requested);
            utility.shop_surplus_gwh = (utility.curtailed_gwh - care_draw[month])
                .max(0.)
                .min(specific.gwh);
            utility.curtailed_gwh -= utility.shop_surplus_gwh;
            // The farm contract uses already allocated irrigation.
            // Only workshop water is an additional withdrawal.
            utility.shop_mm3 = specific.mm3;
            utility.spill_mm3 -= utility.shop_mm3;
            utility.withdrawn_mm3 += utility.shop_mm3;
            utility.consumed_mm3 += utility.shop_mm3;
            let uncommitted = ((revised.min(funds) - other_paid).max(0.))
                .min((flexible_cash - extra + reassigned).max(0.));
            let parts_share = kit * (1. - domestic_share);
            let added = (if e.local_bids.machines {
                uncommitted
            } else {
                0.
            })
            .min((qualified_tools - made.total()).max(0.) / kit)
            .min((spare - made.total() * domestic_share).max(0.) / (1. - parts_share))
            .min(if parts_share > 0. {
                (fx - reserved_fx + made.total() * domestic_share).max(0.) / parts_share
            } else {
                f64::INFINITY
            });
            made.machines += added * kit;
            let other_paid = other_paid + added;
            let saved = made.total() * domestic_share;
            let machines = made.machines * domestic_share;
            let household = made.household * domestic_share;
            let export_saving = (made.factory + made.business) * domestic_share;
            let saving = made.service * domestic_share;
            let service_fx = service_gross - saving + partner_fx;
            let public_plant = public_plant + partnership + saved;
            let trade_inputs = trade_inputs - export_saving;
            let existing = existing - reassigned + added;
            let gross_equipment = other_paid * kit + purchase.imported;
            bills.capital[month] = (other_paid * kit - made.machines).max(0.);
            // Match replacement to each order. Subtracting the distribution fee
            // from an aggregated bill can leave a phantom supplier invoice.
            bills.inputs[month] = inherited * e.existing_input_share * e.imported_price / 12.
                + (bids.factory - made.factory).max(0.)
                + (bids.business - made.business).max(0.);
            let domestic_build = existing + extra - gross_equipment;
            let expansion_charge = gross_equipment - machines + project_kit;
            fx += saved - added * kit;
            y.source_machines_orders_bn += other_paid * kit;
            y.source_machines_bn += made.machines;
            dedicated_machines += specific.made.machines;
            y.source_household_bn += made.household;
            y.source_service_bn += made.service;
            y.source_factory_bn += made.factory;
            y.source_business_bn += made.business;
            y.net_non_crude_bn += export_saving;
            y.imports_household_bn -= household;
            y.service_imports_bn += service_fx;
            if DETAIL && tool_bid > 0. {
                // Attribute only this month's award to the services delivered
                // in this month. The FX saving was booked once above.
                let share = made.service / tool_bid;
                contracts.local_months += served * share;
                contracts.local_extra += supplement * share;
            }
            ordinary_local += other_paid * (1. - kit);
            import_orders_m[month] =
                expansion_charge * 1e3 - project_kit * 1e3 - purchase.imported * 1e3
                    + machines * 1e3;

            // The common order was settled first. Optional new issue can
            // buy only the remaining goods, with their inputs paid once.
            let idle = (spare - saved - added * (1. - kit)).max(0.);
            // In the local option households also request Iraqi alternatives
            // to their ordinary import lines. This is a separate order,
            // settled solely on additional production after wallet deliveries.
            let additional_base = if e.make_local.resident_first {
                local_demand + (ordinary_need - chosen - equipment.foreign_bn * 12.).max(0.)
            } else {
                local_demand
            };
            let family_orders = demand_history.requested(e, residents, additional_base * price);
            let optional = if e.replicate_study {
                orders.study_additional(
                    supply,
                    ready_local * 12.,
                    idle * 12.,
                    family_orders / price,
                    fraction,
                )
            } else {
                let used = std::array::from_fn(|j| {
                    // Reserve the finished consumer lines already taken
                    // by the local tender before requesting extras.
                    let tender = if e.make_local.resident_first {
                        made.household * orders.wants[j] * 12.
                    } else {
                        0.
                    };
                    wallet_lines[j] * delivered + replacements[j] * 12. + tender
                });
                let reserved = domestic_basic * (1. - fraction);
                orders.additional(used, (idle * 12. - reserved).max(0.), family_orders / price)
            };
            let eligible = optional.iter().sum::<f64>() / 12.;
            let extra_issue = idle.min(eligible).min(if input_cost > 0. {
                (fx - reserved_fx).max(0.) / input_cost
            } else {
                f64::INFINITY
            });
            let family_fill = fill(extra_issue, eligible);
            shortages.settle(
                &orders,
                fraction,
                optional,
                family_fill,
                family_orders / price,
                basket_pool * 12.,
                e.replicate_study,
            );
            let family_inputs = extra_issue * input_cost;
            fx -= family_inputs;
            let operating_inputs = operating_inputs + family_inputs;
            let consumed = consumed + extra_issue;
            // Only actual unmet orders can justify another year of
            // automation demand. Idle capacity alone creates no income.
            let unfunded_home = (desired_wallet / 12. - gross_local - foreign_wallet).max(0.)
                + (basic / 12. - current).max(0.)
                + (family_orders / 12. / price - extra_issue).max(0.);
            y.staff_home_gap_bn += unstaffed.min(unfunded_home);
            // Commit only remaining FX and existing producer cash, after
            // equipment, resident orders and prior obligations. The earmarked
            // Iraqi portion reuses a paid public contract without a new issue.
            // Builders have paid local suppliers by this point. Deduct net
            // imports and exclude this month's loan from commercial cash.
            let settled_margin =
                receipts_net - partner_fx + saved + extra_issue * price * (1. - e.sales_tax)
                    - family_inputs
                    - gross_equipment;
            let market_cash = opening_producer
                .min((fx - reserved_fx).max(0.))
                .min(opening_producer + settled_margin - merchant)
                // Overseas work is quoted before machinery and input
                // savings can be released. Household substitution has cleared.
                .min(fx - saved + made.household * domestic_share + family_inputs)
                .max(0.);
            let outreach = capital.outreach.commission::<DETAIL>(
                &d.markets,
                e,
                crate::markets::Terms {
                    index: i,
                    local_bn: partnership,
                    available_bn: market_cash,
                },
                ledger,
            );
            let market_fx = outreach.fx_m / 1000.;
            fx -= market_fx;
            y.net_non_crude_bn -= market_fx;
            let trade_inputs = trade_inputs + market_fx;
            let margin = settled_margin - market_fx;
            let prior_maintenance = maintained;
            maintained = fill(other_paid, renewal);
            let renewal_gap = (renewal - other_paid).max(0.);
            let imports = trade_inputs
                + project_operations
                + task_fx
                + service_fx
                + paid_basic
                + expansion_charge
                + local_payment
                + family_inputs
                + foreign_wallet
                - household;
            // Stock is an issuer liability. Redemption uses retained supplier
            // receipts. No further issue for wallet spending or a conversion.
            credit += (fiscal.new_credit_m - fiscal.repaid_credit_m) / 1e3;
            producer_reserve = wages / 12. + credit;
            fx_cover = imports + bridge.debt + bridge.interest_unpaid;
            let quote = price;
            price = crate::residents::next_price(
                quote,
                desired_wallet * quote / 12.,
                debit + rebate * quote,
                consumed + public_plant + domestic_build,
                capacity / 12.,
                e,
            );
            let issued = (current + extra_issue) * quote;
            let mut movement = crate::settlement::Circulation {
                family: extra_issue * quote,
                ..movement
            };
            // Reserve a dividend on settled proceeds for the next month.
            // Senior obligations always take precedence over an owner return.
            // Working credit is not operating income. Reserve owners' claims
            // before tuition and the independent resident distribution.
            let free = margin + draw + partner_fx
                - merchant
                - (fiscal.new_credit_m + project.draw / 12.) / 1e3;
            owner_due = free.max(0.).min(q.export_margin.max(0.) / 12.)
                * e.export_payout
                * e.export_common_share;
            y.owner_accrual_bn += owner_due;
            let opening_available =
                opening_producer + (free - owner_due - partner_fx - draw).min(0.);
            let worker_liquidity = (opening_available - producer_reserve).max(0.);
            let mut support = mutual.pay(year, month as u32 + 1, due, worker_liquidity, e);
            support.people = residents * 1e6;
            support.loss_m = loss * 1e3;
            support.replaced_m = replaced * 1e3;
            support.offset_m = offset * 1e3;
            support.floor_gap_m = gap * 1e3;
            let contribution = support.contribution_m / 1000.;

            let insurance = support.paid_m / 1000.;
            y.protection_bn += insurance;
            y.contribution_bn += contribution;
            holdings.credit_transition(insurance);
            let receipts = receipts + insurance;
            savings = (opening_wallet + receipts - debit).max(0.);
            let deduction = draw + partner_fx + renewal_gap + contribution;
            let available_for_course =
                if opening_producer < 0. || arrears > 1e-10 || mutual.outstanding > 1e-10 {
                    0.
                } else {
                    (free - owner_due - deduction).max(0.)
                };
            let (specialist_bid_m, specialist_paid_m) =
                capital.credentials.pay(month, available_for_course * 1e3);
            let margin = margin - specialist_paid_m / 1e3;
            let cash_before_returns = margin + draw - contribution - merchant - owner_due;
            let deduction = deduction + specialist_paid_m / 1e3;
            let net = free - owner_due - deduction;
            let distributable =
                if opening_producer < 0. || arrears > 1e-10 || mutual.outstanding > 1e-10 {
                    0.
                } else {
                    net.max(0.)
                };
            dividend = distributable * share;
            y.distributable_bn += distributable;
            // A previous operating surplus is already in circulation. Offer
            // it only against unclaimed domestic stock after payroll, debt,
            // protection and import cover. This payable creates no new IQD.
            let producer_available = opening_available - contribution;
            let release_space = ((idle - extra_issue).max(0.) * quote)
                .min(ready_local * quote - issued)
                .max(0.);
            let release_queue =
                (desired_wallet / 12. - gross_local - foreign_wallet).max(0.) * quote;
            let senior = mutual.outstanding + bridge.interest_unpaid;
            let release_target = if e.release_retained_cash
                && senior < 1e-10
                && arrears < 1e-10
                && fraction >= 1. - 1e-10
            {
                (release_space - release_queue).max(0.)
            } else {
                0.
            };
            let release_fx_room = if open.use_imports() > 0. {
                (fx - fx_cover).max(0.) / open.use_imports()
            } else {
                f64::INFINITY
            };
            retained_due = release_target
                .min(release_fx_room)
                .min((producer_available - producer_reserve).max(0.));
            movement.retained = net + renewal_gap - dividend - retained_due;
            let mut movement = movement.trace_with_returns(e, Some(recirculated));
            // Split the same eligible old supplier receipts between retirement
            // and a payable. Retained cash is debited only once.
            wallet_due = movement.supplier * e.wallet_share;
            let change = cash_before_returns - dividend - retained_due - movement.supplier;
            movement.supplier -= wallet_due;
            surplus = opening_producer + change;
            let prior_tagged = tagged;
            tagged = movement.saved;
            previous_sales = consumed * quote;
            tax_payable = previous_sales * e.sales_tax;
            let retired = movement.retired();
            stock += issued - retired;
            let order_met = fraction >= 1. - 1e-10;
            // December can use completions certified at year-end, earlier
            // months have only the preceding year's housing stock.
            let provision = order_met
                && (month == 11 || prior_housing_gap <= 1e-6)
                && utility.municipal_short_mm3 <= 1e-6
                && utility.process_short_mm3 <= 1e-6
                && utility.farm_need_mm3 - utility.farm_mm3 <= 1e-6
                && utility.essential_short_gwh <= 1e-6
                && (care_order.need - care_order.base * served - care_order.gap * supplement) * 1e6
                    <= 1e-6
                && service_target - direct <= 1e-6
                && fiscal.service_gap_m <= 1e-6;
            prior_price = quote;
            prior_pay = wages / 12.;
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
            december_met = provision;
            y.provision_gaps += (!provision) as u32;
            y.base_iqd = basic_iqd;
            y.dividend_iqd = dividend_iqd;
            y.draw_bn += draw;
            y.repaid_bn += principal;
            y.interest_bn += interest;
            y.imports_bn += imports;
            y.capital_fx_bn += expansion_charge;
            investments_m[month] = (existing + extra + project_invest) * 1e3;
            household_activity += (orders.local[8] * fraction + optional[8] * family_fill) / 12.;
            y.basic_domestic_bn += current;
            y.family_bn += extra_issue;
            y.issued_iqd_tn += issued * e.iqd_per_usd / 1000.;
            y.retired_iqd_tn += retired * e.iqd_per_usd / 1000.;
            y.imports_operating_bn += trade_inputs + operating_inputs;
            fx += committed_fx;
            reserve_path[month] = fx;
            s.peak_arrears_bn = s.peak_arrears_bn.max(arrears);
            // Count only orders that could have been built with available
            // domestic capacity and cash. Deduct purchases already funded by
            // local machinery suppliers or the industrial credit line.
            let available_industry = (available - purchase.ordinary * kit).max(0.);
            let imported_fraction = e.industry.import_share * e.imported_price / cost_index;
            let industry_denied = (delayed * imported_fraction).min(
                (requested * cost_index * imported_fraction - available_industry - loan).max(0.),
            );
            let build_room = (remaining_plant - consumed + extra_issue
                - (purchase.industry - purchase.imported))
                .max(0.);
            let feasible = revised.min(funds).min((build_room / (1. - kit)).max(0.));
            let construction_denied =
                ((feasible - added) * kit - (available + loan - purchase.imported)).max(0.);
            let unfilled_imports = (wallet_imports / 12. - foreign_wallet - substituted).max(0.)
                + service_fx_gap
                + industry_denied
                + construction_denied;
            denied += unfilled_imports;
            if DETAIL {
                let fx_fraction = fill(foreign_wallet, wallet_imports / 12.);
                for (j, paid) in wallet_lines.iter().enumerate() {
                    let local = orders.local[j] * fraction / 12.;
                    let imported = (orders.requested[j] - orders.local[j]) * fraction / 12.;
                    let extra = optional[j] * family_fill / 12.;
                    let (minimum, unit_price) = d.basket.terms(e, year, j);
                    let units = |value: f64| {
                        (unit_price > 0.).then(|| value * 1000. / residents / unit_price)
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
                        wallet_local_m: (paid * delivered / 12. + replacements[j])
                            * 1000.
                            * fill(paid_local, gross_local),
                        wallet_imported_m: (orders.wants[j] * ordinary_need
                            + (orders.wants[j] * local_demand - paid).max(0.) * e.import_fallback)
                            * fx_fraction
                            * 1000.
                            / 12.,
                        required_units: (minimum > 0.).then_some(minimum),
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

                // Attribute only non-crude collections remaining after the
                // exporter's own invoices. Payroll is already a paid flow.
                let seller_collected_m = (exports - project_exports) * 1e3 / 12.;
                let seller_inputs_m = ((operating - q.fees) / 12. - export_saving) * 1e3;
                let seller_fees_m = q.fees * 1e3 / 12.;
                let seller_balance = seller_collected_m - seller_inputs_m - seller_fees_m;
                let seller_net_fx_m = seller_balance.max(0.);
                let private_earnings_m = wages * 1e3 / 12.;
                let export_payroll_exchange_m = private_earnings_m.min(seller_net_fx_m);
                // Reconstruct the payroll quote before invoice netting. The
                // conservative first quote assumes no complementary imports.
                let unit_pay = wage / 12e6;
                let payroll_posts = public_offer + private * 1e6;
                let initial_jobs =
                    public_paid + (offered.min(available_pay) * 1e3 / unit_pay).min(private * 1e6);
                let staffing = |jobs| {
                    if payroll_posts > 0. {
                        fill(jobs, payroll_posts)
                    } else {
                        0.
                    }
                };
                let initial_ready = staffing(initial_jobs).min(0.70).min(prior_maintenance);
                let payroll_certified = basket(direct, quote, basket_pool * 12. * initial_ready)
                    .local_total
                    * quote
                    * 1e3
                    / 12.;
                let staff_capacity =
                    staffing(public_paid + (private_earnings_m / unit_pay).min(private * 1e6));
                let pre_support = (receipts - insurance - other).max(0.);
                let max_orders = (opening_wallet + pre_support).min(
                    basic * quote / 12.
                        + pre_support * (1. - e.savings_rate)
                        + if year >= e.withdrawal_from {
                            e.withdrawal_rate * opening_wallet
                        } else {
                            0.
                        },
                ) / quote
                    * (imported_need + (1. - imported_need) * e.import_fallback);
                let basket_ready = staff_capacity
                    .min(1. - 0.30 * (1. - fill(order_fx, max_orders)))
                    .min(prior_maintenance);
                let input_capacity = 1.
                    - 0.30
                        * (1.
                            - fill(
                                (foreign_wallet - equipment_fx).max(0.) + substituted,
                                (wallet_imports / 12. - equipment.foreign_bn).max(0.),
                            ));
                let readiness = staff_capacity.min(input_capacity).min(prior_maintenance);
                let row = Month {
                    payroll_initial_jobs: initial_jobs,
                    payroll_initial_ready: initial_ready,
                    payroll_certified_m: payroll_certified,
                    staff_capacity,
                    input_capacity,
                    maintained_capacity: prior_maintenance,
                    ready_fraction: readiness,
                    basket_ready,
                    brine_mm3: project.power.brine[month],
                    intake_mm3: project.power.intake[month],
                    pipe_loss_mm3: project.power.pipe_loss[month],
                    desal_gwh: project.power.desal_gwh[month],
                    local_return_m: movement.returned * 1e3,
                    ceiling_m: project.ceiling / 12.,
                    legacy_m: project.legacy / 12.,
                    recurring_room_m: (fiscal.tax_m - fiscal.obligations_m
                        + fiscal.public_retired_m
                        - fiscal.opening_arrears_m)
                        .max(0.),
                    investment_rate: target,
                    service_target_m: service_target,
                    service_order_m: service_order + care_cost - terms.services,
                    extra_paid_m: (fiscal.services_m - terms.services).max(0.),
                    substitution_m: project
                        .repair
                        .min((regular * imported_need - replacement).max(0.) * 1e3)
                        / 12.,
                    household_order_m: (wallet_imports / 12. - equipment.foreign_bn).max(0.) * 1e3,
                    household_unmet_m: (wallet_imports / 12. - foreign_wallet - substituted)
                        .max(0.)
                        * 1e3,
                    digital_exports_m: project.digital / 12.,
                    oil_volume: oil_at(year),
                    care_connection: connected,
                    care_workforce_fte: workforce * 1e6,
                    care_spare_gwh: spare_power,
                    care_hour_usd: wage / 1600.,
                    care_input_quote_m: care_order.inputs,
                    care_required_staff_h: care_order.staff * 1e6,
                    household_imports_m: (foreign_wallet - equipment_fx - household).max(0.) * 1e3,
                    family_retained_m: (cash_before_returns
                        - dividend
                        - retained_due
                        - (fiscal.new_credit_m + project.draw / 12.) / 1e3
                        - draw)
                        .max(0.)
                        * 1e3,
                    payroll_open_cash_m: available_pay * 1e3,
                    payroll_unit_m: wage / 12e6,
                    payroll_netted_m: (private_earnings_m - available_pay * 1e3).max(0.),
                    wage_short_m: (offered * 1e3 - private_earnings_m).max(0.),
                    payroll_topup_m: (wages / 12. - offered.min(available_pay)).max(0.) * 1e3,
                    basket_booked_m: domestic_basic * quote * 1e3 / 12.,
                    basket_reserved_m: if basket_ready > 0. {
                        domestic_basic * 1e3 / 12. / basket_ready
                    } else {
                        0.
                    },
                    deferred_investment_m: (revised - other_paid).max(0.) * 1e3,
                    net_gain_m: ((gain - rebate) * quote)
                        .min((free - owner_due - draw - partner_fx).max(0.))
                        * 1e3,
                    environment_m: (partnership + partner_fx - programme) * 500.,
                    technology_m: (partnership + partner_fx - programme) * 150.,
                    culture_m: (partnership + partner_fx - programme) * 150.,
                    replaced_m: replacement * 1000. / 12.,
                    credit_m: terms.opening_credit_m + credit * 1000.,
                    protected_m: (trade_inputs - market_fx
                        + task_fx
                        + project_kit
                        + project_operations
                        + equipment_fx)
                        * 1e3,
                    programme_capital_m: (project.capital + project.renewal) / 12.,
                    capital_m: project.capital / 12.,
                    programme_renewal_m: project.renewal / 12.,
                    programme_machinery_m: project_kit * 1e3,
                    programme_operations_m: project_operations * 1e3,
                    programme_exports_m: project_exports * 1e3 / 12.,
                    contract_paid_m: project.contract / 12.,
                    programme_training_m: project.training / 12.,
                    programme_overlap_m: project.overlap / 12.,
                    programme_protection_m: project_support,
                    programme_net_jobs: net_jobs,
                    programme_dividend_m: project.dividends / 12.,
                    programme_reserve_m: project.reserve / 12.,
                    programme_draw_m: project.draw / 12.,
                    programme_deposit_m: project.deposit / 12.,
                    project_interest_m: project.interest / 12.,
                    task_local_service_m: task_local * 1000.,
                    specialist_bid_m,
                    specialist_paid_m,
                    equipment_imports_m: equipment_fx * 1e3,
                    equipment_gap_m: equipment_gap * 1e3,
                    seller_collected_m,
                    seller_inputs_m,
                    seller_fees_m,
                    seller_net_fx_m,
                    seller_shortfall_m: (-seller_balance).max(0.),
                    export_payroll_exchange_m,
                    export_payroll_iqd_m: export_payroll_exchange_m * e.iqd_per_usd,
                    seller_other_fx_m: seller_net_fx_m - export_payroll_exchange_m,
                    free_operating_m: free * 1e3,
                    producer_reserve_m: producer_reserve * 1e3,
                    producer_fx_cover_m: fx_cover * 1e3,
                    working_credit_m: credit * 1e3,
                    export_dispatch: q.dispatch,
                    export_loss_bn: q.export_loss_bn,
                    export_risk_cash_bn: context.export_liquidity_bn,
                    worker_cash_m: contribution * 1e3,
                    owner_due_m: owner_due * 1e3,
                    common_dividend_m: equity * 1e3,
                    dividend_rate: share,
                    net_productive_m: distributable * 1e3,
                    dividend_reserved_m: dividend * 1e3,
                    worker_liquidity_m: worker_liquidity * 1e3,
                    producer_available_m: producer_available * 1e3,
                    retained_release_m: retained_due * 1e3,
                    release_space_m: release_space * 1e3,
                    release_target_m: release_target * 1e3,
                    release_queue_m: release_queue * 1e3,
                    senior_unpaid_m: senior * 1e3,
                    eligible_margin_m: free.max(0.).min(q.export_margin.max(0.) / 12.) * 1e3,
                    retained_paid_m: retained_paid * 1e3,
                    resident_distribution_m: (paid_dividend + wallet_paid + retained_paid) * 1e3,
                    dividend_paid_m: paid_dividend * 1e3,
                    technology_return_m: technology_return * 1e3,
                    wallet_due_m: wallet_due * 1e3,
                    wallet_paid_m: wallet_paid * 1e3,
                    wallet_share: e.wallet_share,
                    wallet_choice,
                    wallet_paired_m: paired * 1e3 / 12.,
                    wallet_import_order_m: chosen * 1e3 / 12.,
                    wallet_import_paid_m: selected_imports * 1e3,
                    wallet_declined_m: declined * 1e3 / quote,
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
                    private_earnings_m,
                    savings_m: savings * 1e3,
                    private_use_m: (consumed + foreign_wallet + imported * e.imported_price) * 1e3,
                    consumer_imports_m: (foreign_wallet - household + imported * e.imported_price)
                        * 1e3,
                    public_use_m: public * 1e3,
                    service_imports_m: service_fx * 1e3,
                    domestic_capacity_m: capacity * 1e3 / 12.,
                    unstaffed_capacity_m: unstaffed * 1e3,
                    domestic_used_m: (public_plant + consumed + domestic_build) * 1e3,
                    idle_m: (idle - extra_issue).max(0.) * 1e3,
                    ordinary_orders_m: desired_wallet * 1e3 / 12.,
                    local_order_m: substituted * 1e3,
                    ordinary_filled_m: (gross_local + foreign_wallet) * 1e3,
                    food_capacity_m: food_capacity * 1e3,
                    food_orders_m: food * 1e3,
                    automated_m: processed * 1e3,
                    food_cost_gain_m: gain * 1e3,
                    food_rebate_m: rebate * 1e3,
                    basket_fallback_m: fallback * 1e3 / 12.,
                    direct_service_m: direct,
                    basket_pool_m: basket_pool * 1e3,
                    ready_local_m: ready_local * 1e3,
                    guarantee_due_m: basic * quote * 1e3 / 12.,
                    care_need_h: care_order.need * 1e6,
                    base_care_h: care_order.base * served * 1e6,
                    extra_care_h: care_order.gap * supplement * 1e6,
                    care_gap_h: (care_order.need
                        - care_order.base * served
                        - care_order.gap * supplement)
                        .max(0.)
                        * 1e6,
                    care_willing_fte: willing * 1e6,
                    care_qualified_fte: qualified * 1e6,
                    care_next_fte: staff_pool.qualified * 1e6,
                    care_mentor_h: care_order.mentors * served * 1e6,
                    care_training_h: training * 1e6,
                    care_graduated_fte: training * 1e6 * e.care_completion / e.care_mentor_hours,
                    care_room_m: extra_room,
                    care_hire_pay_m: care_pay,
                    care_posts_fte: posts * 1e6,
                    care_transfer_fte: matched * 1e6,
                    care_openings_fte: openings * 1e6,
                    care_candidates_fte: candidates * 1e6,
                    care_premium_m: matched * premium,
                    care_hire_h: new_hours * 1e6,
                    care_spare_h: free_hours * 1e6,
                    available_service_h: released * 1e6,
                    care_grid_gwh: care_order.grid(supplement),
                    care_requested_gwh: care_order.grid(1.),
                    reassigned_h,
                    task_gwh: utility.task_gwh,
                    task_water_mm3: utility.task_water_mm3,
                    task_imports_m: task_fx * 1e3,
                    station_local_m: station.upkeep_local_m / 12.,
                    station_imports_m: station.upkeep_fx_m / 12.,
                    fees_m: seller_fees_m + outreach.fx_m,
                    market_local_m: outreach.local_m,
                    market_fx_m: outreach.fx_m,
                    market_local_available_m: outreach.domestic_room_m,
                    market_fx_available_m: outreach.foreign_room_m,
                    task_grid_invoice_m: task_grid * 1e3,
                    extra_care_m: care_cost,
                    extra_care_fx_m: (care_imports
                        - supplement
                            * care_order.tools
                            * fill(made.service, tool_bid)
                            * domestic_share)
                        .max(0.),
                    extra_care_staff_h: care_order.staff * supplement * 1e6,
                    extra_care_gwh: care_order.energy * supplement,
                    extra_care_mm3: care_order.wet * supplement,
                    extra_care_limit,
                    service_allocation_gwh: offer.allocation_gwh,
                    care_reachable_h: (care_order.base + care_order.gap) * 1e6,
                    extra_care_bid_m: care_order.inputs,
                    extra_care_material_t: supplement * care_order.material_t,
                    contract_cost_m: direct + care_cost,
                    contract_fx_m: (service_gross - saving) * 1e3,
                    contract_voluntary_h: served * offer.volunteer_h,
                    contract_gwh: served * offer.power_gwh + supplement * care_order.energy,
                    contract_mm3: served * offer.water_mm3 + supplement * care_order.wet,
                    contract_material_t: served * offer.material_t
                        + supplement * care_order.material_t,
                    contract_material_fx_m: (served * offer.material_t
                        + supplement * care_order.material_t)
                        * 0.30
                        * e.imported_price
                        / 1000.,
                    care_training_target_fte: staff_pool.training_target * 1e6,
                    care_completed_upgrades: upgrades,
                    service_tools_m: served * offer.tools_m + supplement * care_order.tools_m,
                    service_routine_h: served * offer.routine_h + supplement * care_order.routine_h,
                    contract_paid_h: offer_staff * 1e6,
                    service_fx_gap_m: service_fx_gap * 1e3,
                    contract_bid_fx_m: staff * service_quote * 1e3,
                    service_tool_bid_m: tool_bid * 1e3,
                    source_service_m: made.service * 1e3,
                    source_qualified_m: qualified_tools * 1e3,
                    source_spare_m: spare * 1e3,
                    source_saved_m: saved * 1e3,
                    source_delivered_m: made.total() * 1e3,
                    source_raw_m: made.total() * e.tool_raw_share * 1e3,
                    source_advanced_m: made.total() * e.tool_advanced_share * 1e3,
                    foreign_system_bid_m: foreign_bid * 1e3,
                    foreign_system_lot_m: foreign_lot * 1e3,
                    source_machines_orders_m: other_paid * kit * 1e3,
                    source_machines_m: made.machines * 1e3,
                    source_machine_saving_m: machines * 1e3,
                    source_household_m: made.household * 1e3,
                    source_household_saving_m: household * 1e3,
                    source_service_orders_m: tool_bid * 1e3,
                    source_household_orders_m: bids.household * 1e3,
                    source_factory_orders_m: bids.factory * 1e3,
                    source_business_orders_m: bids.business * 1e3,
                    source_factory_m: made.factory * 1e3,
                    source_business_m: made.business * 1e3,
                    source_export_saving_m: export_saving * 1e3,
                    source_extra_capital_m: added * 1e3,
                    source_prior_sales_m: prior_supplier_sales * 1e3,
                    source_factor,
                    source_service_saving_m: saving * 1e3,
                    operating_imports_m: operating_inputs * 1e3,
                    investment_m: investments_m[month],
                    capital_imports_m: (expansion_charge) * 1e3,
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
                    net_financing_m: (draw - principal - interest + grid_net) * 1e3,
                    grid_grant_m: grid.infra_grant_m / 12.,
                    grid_loan_m: grid.infra_new_m / 12.,
                    grid_principal_m: grid.infra_paid_m / 12.,
                    grid_interest_m: grid.infra_interest_m / 12.,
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
                    deferral_m: ((wanted - purchase.ordinary + reassigned).max(0.) + delayed) * 1e3,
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
                    attainment_bid_m: tender * 1e3,
                    attainment_m: service * 1e3,
                    science_m: (programme + (partnership + partner_fx - programme) * 0.2) * 1e3,
                    partnership_local_m: partnership * 1e3,
                    partnership_displaced_m: reassigned * 1e3,
                    shift_invoice_m: utility.shift_invoice_m,
                    shop_requested_gwh: specific.requested,
                    shop_tool_h: specific.hours,
                    shop_available_gwh: specific.power,
                    shop_available_mm3: specific.water,
                    shop_power_gwh: specific.gwh,
                    shop_water_mm3: specific.mm3,
                    dedicated_water_mm3: specific.farm,
                    dedicated_household_m: specific.made.household * 1e3,
                    dedicated_machines_m: specific.made.machines * 1e3,
                    dedicated_household_orders_m: specific.reserved.household * 1e3,
                    dedicated_machines_orders_m: specific.reserved.machines * 1e3,
                    machinery_share: kit,
                    firm_cash_m: surplus * 1e3,
                    firm_cash_change_m: change * 1e3,
                    renewal_reserve_m: renewal_gap * 1e3,
                    return_deduction_m: deduction * 1e3,
                    other_investment_m: other_paid * 1e3,
                    ..Default::default()
                };
                ledger
                    .domestic
                    .push(crate::settlement::Domestic::statement(&row));
                ledger.foreign.push(crate::settlement::Foreign {
                    partnership_m: (domestic_contract + joint) * 1e3,
                    partnership_domestic_m: domestic_contract * 1e3,
                    partnership_displaced_m: row.partnership_displaced_m,
                    partnership_bills_m: bills_due * 1e3,
                    partnership_local_m: row.partnership_local_m,
                    partnership_foreign_m: partner_fx * 1e3,
                    partnership_floor_m: protected_fx * 1e3,
                    partnership_ready_m: ready * 1e3,
                    partnership_experience: experience,
                    partnership_cash_m: liquid * 1e3,
                    partnership_fx_m: fx_room * 1e3,
                    partnership_open: permitted as u32,
                    joint_bid_m: joint_offer.map(|v| v * 1000.),
                    processor_pending_m: 0.,
                    processor_returns_m: 0.,
                    local_export_saving_m: 0.,
                    local_capital_saving_m: 0.,
                    year,
                    month: month as u32 + 1,
                    source_service_m: row.source_service_m,
                    source_qualified_m: row.source_qualified_m,
                    source_spare_m: row.source_spare_m,
                    source_saved_m: row.source_saved_m,
                    source_raw_m: row.source_raw_m,
                    source_advanced_m: row.source_advanced_m,
                    source_delivered_m: row.source_delivered_m,
                    source_machines_orders_m: row.source_machines_orders_m,
                    source_machines_m: row.source_machines_m,
                    source_machine_saving_m: row.source_machine_saving_m,
                    source_household_m: row.source_household_m,
                    source_household_saving_m: row.source_household_saving_m,
                    source_service_orders_m: row.source_service_orders_m,
                    source_household_orders_m: row.source_household_orders_m,
                    source_factory_orders_m: row.source_factory_orders_m,
                    source_business_orders_m: row.source_business_orders_m,
                    source_factory_m: row.source_factory_m,
                    source_business_m: row.source_business_m,
                    source_export_saving_m: row.source_export_saving_m,
                    source_extra_capital_m: row.source_extra_capital_m,
                    source_prior_sales_m: row.source_prior_sales_m,
                    source_factor: row.source_factor,
                    source_service_saving_m: row.source_service_saving_m,
                    seller_collected_m: row.seller_collected_m,
                    seller_inputs_m: row.seller_inputs_m,
                    seller_fees_m: row.seller_fees_m,
                    seller_shortfall_m: row.seller_shortfall_m,
                    seller_net_fx_m: row.seller_net_fx_m,
                    export_payroll_exchange_m: row.export_payroll_exchange_m,
                    seller_other_fx_m: row.seller_other_fx_m,
                    export_payroll_iqd_m: row.export_payroll_iqd_m,
                    denied_m: unfilled_imports * 1e3,
                    opening_fx_m: row.opening_fx_m,
                    crude_m: oil * 1e3 / 12.,
                    other_exports_m: seller_collected_m + row.programme_exports_m,
                    oil_cost_m: fiscal.oil_cost_m,
                    fees_m: row.fees_m,
                    imported_inputs_m: seller_inputs_m,
                    net_export_fx_m: (sales - trade_inputs) * 1e3,
                    personal_fx_sold_m: row.personal_conversion_m,
                    personal_conversion_m: row.personal_conversion_m,
                    consumer_imports_m: row.consumer_imports_m,
                    service_imports_m: row.service_imports_m,
                    operating_imports_m: row.operating_imports_m,
                    capital_imports_m: row.capital_imports_m,
                    foreign_returns_m: row.foreign_returns_m,
                    industrial_requested_m: requested * cost_index * 1e3,
                    industrial_order_m: purchase.industry * 1e3,
                    industrial_imports_m: purchase.imported * 1e3,
                    industrial_deferred_m: delayed * 1e3,
                    industrial_reallocated_m: (ordinary - purchase.ordinary) * 1e3,
                    industrial_available_m: (available - purchase.ordinary * kit).max(0.) * 1e3,
                    industrial_cover_m: (protected
                        + project_kit
                        + project_operations
                        + task_fx
                        + household_inputs
                        + trade_inputs
                        - market_fx
                        + export_saving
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
                let prev = if month == 0 {
                    previous_private
                } else {
                    private
                };
                let incumbent = if month == 0 { exposed_open } else { displaced };
                let paid = public_paid;
                let private_fte = private * 1e6;

                let paid_fte = paid + private_fte;
                ledger.work.push(crate::residents::Work {
                    year,
                    month: row.month,
                    people: residents * 1e6,
                    conventional_fte: offers * 1e6,
                    public_offered_fte: public_offer,
                    public_paid_fte: paid,
                    public_retained_fte: (released * 1e6 - row.reassigned_h).max(0.) * 12. / 1600.,
                    private_accepted_fte: private_fte,
                    private_paid_fte: private_fte,
                    declined_fte: (requested_h / 1.6e9 - private).max(0.) * 1e6,
                    paid_fte,
                    paid_h: paid_fte * 1600. / 12.,
                    full_time_month_h: 1600. / 12.,
                    price: quote,
                    work_h: y.task_work_h / 12.,
                    saved_h: y.task_saved_h / 12.,
                    operation_h: y.task_support_h / 12.,
                    reassigned_h: row.reassigned_h,
                    prior_paid_fte: if i == 0 { 0. } else { prev * 1e6 },
                    opening_exposed_fte: incumbent * 1e6,
                    released_fte: if month == 0 { lost * 1e6 } else { 0. },
                    returning_fte: if month == 0 { returned * 1e6 } else { 0. },
                    exposed_fte: displaced * 1e6,
                    new_lost_real_m: if month == 0 { new_loss * 1e3 } else { 0. },
                    insured_real_m: insured_real * 1e3,
                    private_pay_m: row.private_earnings_m,
                    public_pay_m: fiscal.salary_m,
                    payroll_m: row.private_earnings_m + fiscal.salary_m,
                    salary_arrears_m: fiscal.salary_arrears_m,
                    salary_repaid_m: fiscal.salary_catchup_m,
                    pensions_m: fiscal.pensions_m,
                    pension_arrears_m: fiscal.pension_arrears_m,
                    private_pay_gap_m: 0.,
                    care_posts_fte: row.care_posts_fte,
                    care_transfer_fte: matched * 1e6,
                });
                ledger.treasury.push(fiscal);
                let mut metered = *utility;
                metered.care_grid_gwh = row.care_grid_gwh;
                metered.curtailed_gwh -= row.care_grid_gwh;
                ledger.utilities.push(metered);
                ledger.sourcing.push((&row).into());
                ledger.months.push(row);
            }
            prior_supplier_sales = saved;
        }
        if e.make_local.km_per_car.is_some() {
            shifted_km = e
                .transit
                .iter()
                .filter(|a| a.network == crate::services::Network::UrbanRail)
                .filter_map(|a| d.services.index(&format!("transit_{}", a.id)))
                .map(|j| d.services.quantity(j, &offer, &contracts))
                .sum::<f64>()
                * e.networks.travel.load
                * e.networks.travel.road_share;
        }
        q.made_fraction = [
            fill(y.source_factory_bn, q.inputs - q.service_inputs),
            fill(y.source_business_bn, q.service_inputs),
        ];
        supplier_experience += q.receipts - q.services
            + y.source_machines_bn
            + y.source_household_bn
            + y.source_service_bn;
        y.budget_m = service_budget;
        y.paid_h_per_resident = y.paid_fte_m * 1600. / residents;
        y.wallet_bn = paid_wallet;
        y.experiences_bn = (paid_wallet + y.food_rebate_bn) * e.experience_share;
        y.household_bn = y.basic_domestic_bn + imported_basic + y.family_bn + paid_wallet;
        y.purchases_per_person = y.household_bn * 1e3 / residents;
        demand_history.close(y.basic_domestic_bn, paid_ordinary, residents);
        y.savings_bn = savings;
        y.closing_fx_bn = fx;
        y.debt_bn = bridge.debt;
        y.overdue_bn = bridge.overdue;
        y.interest_unpaid_bn = bridge.interest_unpaid;
        // Local and imported components are complements. A bid opens
        // only to the extent both legs were actually purchased.
        // Only new investment can open new capacity. The project
        // registers share both the domestic and foreign invoice pools.
        // Derive expansion from the same twelve invoices as the paid
        // investment account, net of separately commissioned programmes.
        y.industrial_order_bn = crate::residents::accurate_sum(industrial_m) / 1e3;
        y.investment_bn = crate::residents::accurate_sum(investments_m) / 1e3;
        let programme = project_invest * 12.;
        let invoices = (y.investment_bn - programme - y.industrial_order_bn).max(0.) * 1e3;
        let foreign_invoices = crate::residents::accurate_sum(import_orders_m).max(0.);
        let ordinary_imports = foreign_invoices / 1e3;
        let ordinary_total = invoices / 1e3;
        y.upkeep_bn = renewal * 12.;
        y.renewal_paid_bn = ordinary_total.min(y.upkeep_bn);
        let coverage = fill(y.renewal_paid_bn, y.upkeep_bn);
        let wear = 1. - 0.05 * (1. - coverage);
        let expansion =
            (y.investment_bn - y.renewal_paid_bn - programme - y.industrial_order_bn).max(0.);
        if build.lead > 0 {
            y.qualification_bn = (1. - trial).min(0.05 * expansion);
            trial += y.qualification_bn;
        }
        y.growth_capital_bn = expansion - y.qualification_bn;
        let fraction = if ordinary_total > 0. {
            y.growth_capital_bn / ordinary_total
        } else {
            0.
        };
        let capital_local = ordinary_local
            + industrial_local
            + y.source_machines_bn * domestic_share
            + project_local * 12.;
        debug_assert!((y.investment_bn - capital_local - y.capital_fx_bn).abs() < 1e-7);
        y.capital_iqd_tn = capital_local * e.iqd_per_usd / 1e3;
        y.supplier_deliveries_bn = paid_wallet + y.family_bn + y.basic_domestic_bn + imported_basic
            - y.imports_household_bn;
        y.real_gdp_bn =
            y.household_bn + y.public_bn + y.investment_bn + y.oil_bn + y.exports_bn - y.imports_bn;
        gdp = y.real_gdp_bn;
        y.staffing_gap_bn = y.staff_home_gap_bn + y.staff_export_gap_bn;
        unmet_work = y.staffing_gap_bn;
        y.task_order_scale = if workload > 0. {
            ((gdp + unmet_work) / open.gdp * opening_jobs / workload / hour_yield).max(1.)
        } else {
            1.
        };
        let award = tasks.bid(&d.automation, &fleet, e, wage / 1600., y.task_order_scale);
        // Rebid the fleet at actual volume before allocating the remaining
        // civil, grid and export invoices. Only the paid fraction installs.
        // An explicit allocation replaces both the study bid and its early minimum.
        let bid_share = if year <= 2031 && e.portfolio.automation_investment_share.is_none() {
            e.technology_share.max(build.robot / 100.)
        } else {
            build.robot / 100.
        };
        let room = dispatch.build_room(&care_draw);
        // The next bid sees unmet demand too. Only metered deliveries
        // reduce the power still available for construction this year.
        previous_care = offer.care.grid(1.);
        previous_shop = shop_peak;
        let mut purse = crate::power::Budget {
            local_m: (invoices - foreign_invoices).max(0.) * fraction,
            imports_m: foreign_invoices * fraction,
            hours: (private * 1.6e9 - support_h).max(0.),
            gwh: room.0,
            mm3: room.1,
        };
        // Ring-fence the affordable work remaining on earlier stations.
        let prior = purse.units(unit, station.prior_due_m / (unit.local_m + unit.imports_m));
        // At award, a complete imported system must fit inside the
        // year's paid finished imports after domestic sourcing.
        let mut foreign_room = (purse.imports_m - prior * unit.imports_m).max(0.);
        if !managed {
            foreign_room = foreign_room
                .min((y.source_machines_orders_bn - y.source_machines_bn).max(0.) * 1e3);
        }
        // A rejected staffing order can justify repricing the actual unfunded
        // machinery bid. Existing installation and prior-station claims stand.
        let normal_task_bid = y.growth_capital_bn * bid_share * 1000.;
        let task_bid = if rules.is_some_and(|r| r.rebid_tools) {
            normal_task_bid
                + (award.total_m - normal_task_bid)
                    .max(0.)
                    .min(y.staffing_gap_bn * 1000.)
        } else {
            normal_task_bid
        };
        let potential = fill(task_bid, award.total_m)
            .min(fill(foreign_room, award.equipment_m))
            .min(fill(
                purse.local_m - prior * unit.local_m,
                award.total_m - award.equipment_m,
            ))
            .min(fill(purse.hours - prior * unit.hours, award.installers_h));
        y.task_install_h = award.installers_h * potential;
        y.task_capital_bn = award.total_m * potential / 1e3;
        purse.local_m = (purse.local_m - (award.total_m - award.equipment_m) * potential).max(0.);
        purse.imports_m = (purse.imports_m - award.equipment_m * potential).max(0.);
        purse.hours = (purse.hours - y.task_install_h).max(0.);
        let eligible_pool = if managed {
            ordinary_imports
        } else {
            ordinary_imports - award.equipment_m * potential / 1e3
        };
        let saving = if eligible_pool > 0. {
            y.source_machines_bn * domestic_share / eligible_pool
        } else {
            0.
        };
        stations.build(plant, &mut station, purse, unit, saving);
        y.grid_renewal_m =
            (station.online_mw + station.completed_mw) * (unit.local_m + unit.imports_m);
        let commissioned_grid = station.online_mw;
        let completed = if station.online_mw > 0. {
            station.completed_mw * station.supply_gwh / station.online_mw
        } else {
            0.
        };
        let next = &d.pop[(t + 2).min(YEARS)];
        let growth_water = d
            .utilities
            .water_growth((next.total - pop.total) / terms.census);
        projects.lab_m = (research + overseas_research) * 1000. * 0.15;
        // Next year's tenders use demonstrated rates on the programme's
        // original eligible tasks, before broadening the fleet's scope.
        let tender_scope = if tasks.scope > 0. {
            e.automation_efficiency / tasks.scope
        } else {
            0.
        };
        projects.automation = [tasks.build * tender_scope, tasks.operating * tender_scope];
        projects.access = connected * essential_power * municipal * contracts.months / 12.;
        projects.availability = fill(y.household_bn, y.household_bn + denied);
        // Settle each invoice once before estimating next year's service
        // demand. Charges increase the basket cost, savings reduce it.
        let equipment = equipment.finish();
        let relief = project.relief.total() + equipment.saved_m + y.food_rebate_bn * 1e3;
        let counterfactual = residents * terms.spending_usd - relief;
        projects.consumption =
            projects.availability * y.household_bn * 1e3 / counterfactual.max(1.);
        let remaining_local =
            (purse.local_m - station.capital_m + station.machinery_m).max(0.) / 1000.;
        let remaining_kit = (purse.imports_m - station.machinery_m).max(0.) / 1000.;
        capital.purchased += station.capital_m / 1e3;
        let site_hours = (gross_private * 1.6e9 * 0.15 * (1. - tasks.build)
            - y.task_install_h
            - station.installation_h)
            .max(0.);
        let other_kit = (station.machinery_m + award.equipment_m * potential) / 1e3;
        let unpaid_grid = (station_bid - station.capital_m / 1e3).max(0.);
        if DETAIL {
            crate::power::meter(ledger, t, &station, room);
        }
        let kit_revaluation = remaining_kit / e.imported_price - remaining_kit;
        let total = ((y.growth_capital_bn * 1e3 - award.total_m * potential - station.capital_m)
            / 1e3
            + kit_revaluation)
            .max(0.);
        y.deferred_capital_bn = deferred
            + unpaid_grid
            + (fixed_domestic + fx_quote - remaining_local - remaining_kit).max(0.);
        let upgrade = (y.growth_capital_bn * build.robot / 100. - y.task_capital_bn).max(0.);
        let continuing = food_vintages[t.saturating_sub(9)..t].iter().sum::<f64>();
        if t + 1 < YEARS {
            y.food_tools_bn = (y.food_orders_bn / 2. - continuing).max(0.);
        }
        y.retrofit_bn = capital.domestic * (build.eff / 100. - 0.005).max(0.) * coverage / 1.2;
        y.works_share_pct = if year < e.works_from {
            build.build_share
        } else if shortages.basic.iter().sum::<f64>() > 1e-9 {
            e.shortage_works_share * 100.
        } else {
            e.fulfilled_works_share * 100.
        };
        // Bring unpaid work back to tender from the flexible civil pool.
        // This changes priority, never the total budget or the project backlog.
        if rules.is_some_and(|r| r.rebid_sites) && total > 0. {
            y.works_share_pct += (100. - y.works_share_pct).min(100. * unpaid_sites / total);
        }
        q.export_cost = capital.rebid(d, e, &context);
        let allocation = capital.sites.award(
            d,
            e,
            crate::construction::Tender {
                year: t + 1,
                renewal: coverage,
                budget: total,
                grid: station.capital_m / 1e3,
                kit_revaluation,
                hours: site_hours,
                technology: tasks.build,
                upgrade,
                export: q.export_cost,
            },
            &mut y,
        );
        unpaid_sites = (y.network_bid_bn - y.network_paid_bn).max(0.);
        prior_housing_gap = y.housing_gap;
        if y.housing_gap > 1e-6 && december_met {
            y.provision_gaps += 1;
            if DETAIL {
                ledger.months[t * 12 + 11].provision = 0;
            }
        }
        food_vintages[t] = y.food_tools_bn;
        capital.scale_exports(d, e, year, allocation.exports, coverage);
        q.site_cost = y.programmes_bn;
        q.export_cost = allocation.exports;
        q.local_cost = allocation.domestic;
        let funded = 1.;

        y.annual_building_works_bn = allocation.civil
            + 0.35 * y.tooling_bn
            + 0.2 * (q.local_cost - y.tooling_bn)
            + 0.25 * q.export_cost
            + 0.2 * y.renewal_paid_bn
            + industrial_local;
        // Trace the paid operating and household invoices directly. Trade
        // expenses and capital purchases have separate exposure accounts.
        let use_bills = if DETAIL {
            ledger
                .months
                .iter()
                .rev()
                .take(12)
                .map(|m| {
                    m.operating_imports_m
                        + m.service_imports_m
                        + m.equipment_imports_m
                        + m.household_imports_m
                })
                .sum::<f64>()
                / 1e3
        } else {
            0.
        };
        let market = crate::materials::Market {
            year: &y,
            data: d,
            economy: e,
            capital: &capital,
            funded,
            tooling: y.tooling_bn,
            made: q.made_fraction,
            use_fraction: if y.household_bn + y.public_bn > 0. {
                use_bills.max(0.) / (y.household_bn + y.public_bn)
            } else {
                0.
            },
        };
        let process = processors.clear::<DETAIL>(&market, bills, ledger);
        // Settlement reclassifies the replaced invoices in the months of
        // delivery. Use the same closing balances for the search objective.
        let mut pending = 0.;
        for (closing, saved) in reserve_path.into_iter().zip(process.monthly_saving_m) {
            pending += saved;
            s.min_fx_bn = s.min_fx_bn.min(closing + pending / 1e3);
        }
        q.processors = process.paid;
        // Pay for outstanding household orders first, then dedicated equipment.
        // Only the residual can pre-build capacity or enter general tooling.
        let free_tools = (y.tooling_bn - process.paid).max(0.);
        let claims = shortages.retarget(t, &d.basket, supply, free_tools, capacity);
        // Only shortfalls on protected lines precede named supplier bids.
        let earmarked = claims.basic.iter().sum::<f64>();
        let mut awards = crate::suppliers::Awards::default();
        suppliers.invest::<DETAIL>(
            &d.suppliers,
            e,
            &y,
            &mut awards,
            wear,
            (free_tools - earmarked).max(0.),
            research * (0.15 - 0.15 * 0.25),
            other_kit,
            ledger,
        );
        q.processors += awards.dedicated_bn;
        let resourced = shortages.retarget(
            t,
            &d.basket,
            supply,
            (y.tooling_bn - q.processors).max(0.),
            (capacity - y.unstaffed_capacity_bn).max(0.),
        );
        q.forward_tools = resourced.forward.iter().sum::<f64>();
        q.processors += q.forward_tools;
        supply = resourced.supply;
        if DETAIL {
            crate::participation::allocate(ledger, &market, &resourced);
        }
        y.forward_tools_bn = q.forward_tools;
        y.design_contracts_bn = research * 0.15 * 0.25;
        y.commissioned_output_bn = commissioned
            + y.finishing_bn * d.sites.iter().find(|s| s.id == "homes").unwrap().output;
        y.home_bn = q.site_cost + q.local_cost;
        y.automation_bn = y.retrofit_bn + y.food_tools_bn + y.task_capital_bn;
        awards.post(&mut y);
        process.adjust(&mut y, e.iqd_per_usd);
        // Only the remaining foreign invoices create pressure for next year’s bids.
        projects.signals(
            &dispatch,
            &d.utilities.heat,
            growth_water,
            completed,
            station.construction_gwh,
            fill(y.oil_bn + y.exports_bn, y.imports_bn + denied),
            contracts.months / 12.,
        );
        if DETAIL {
            ledger.power_stations.push(station);
        }
        fx += process.saved();
        surplus += process.saved();
        gdp = y.real_gdp_bn;
        if DETAIL {
            crate::participation::prices(ledger, &y, 0., 0.);
        }
        hour_yield *= 1.
            + 0.005 * coverage
            + if capital.domestic > 0. {
                y.retrofit_bn * 1.2 / capital.domestic
            } else {
                0.
            };
        capital.domestic = capital.domestic * (1. + 0.005 * coverage) * wear
            + y.retrofit_bn * 1.2
            + commissioned
            + y.finishing_bn * d.sites.iter().find(|s| s.id == "homes").unwrap().output;
        supplier_tools *= wear;
        let made = if managed && ordinary_imports > 0. {
            y.source_machines_bn / ordinary_imports
        } else {
            0.
        };
        y.machinery_pool_bn = ordinary_imports;
        y.qualification_stock_bn = fleet.design_m / 1e3;
        y.integration_orders_bn = (y.source_machines_bn - dedicated_machines).max(0.);
        let totals = tasks.commit::<DETAIL>(
            &d.automation,
            &mut fleet,
            e,
            crate::automation::Funding {
                funded: potential,
                sourced: made,
                general_m: (y.source_machines_bn - dedicated_machines).max(0.) * 1e3,
                control: if managed {
                    e.local_technology_share
                } else {
                    0.
                },
                design_m: research * 1e3 * 0.15 * 0.25,
            },
            ledger,
        );
        y.ai_local_iqd_tn = totals[0][0] * e.iqd_per_usd / 1e6;
        y.ai_fx_bn = totals[0][1] / 1000.;
        y.robotics_local_iqd_tn = totals[1][0] * e.iqd_per_usd / 1e6;
        y.robotics_fx_bn = totals[1][1] / 1000.;
        y.reserve_bn = mutual.reserve;
        y.outstanding_claims_bn = mutual.outstanding;
        // Mature terms require a completed year of actual machine deliveries.
        prior_local_machines = if y.source_machines_orders_bn > 0. {
            y.source_machines_bn / y.source_machines_orders_bn
        } else {
            0.
        };
        mature = y.source_machines_orders_bn > 0.
            && y.source_machines_orders_bn <= 2. * y.source_machines_bn
            && y.draw_bn <= 1e-9
            && y.short_months == 0;
        y.care_pct = 100. * care;
        let care_delivery = d.services.care_delivery(&offer, &contracts);
        y.health = residents * clinic * min_service.min(care_delivery).min(care);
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
        health_progress += clinic * min_service.min(care_delivery) / YEARS as f64;
        school_progress += reach * min_service / YEARS as f64;
        education[t] = reach * min_service;
        if t >= 2 {
            adult_progress += education[t - 2] / YEARS as f64;
        }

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

        // These local plant orders open next year. Carry the qualification
        // cost through the same commissioning boundary as the paid assets.
        tools_due = (y.tooling_bn - q.processors).max(0.) / 1.5;
        y.owner_due_bn = owner_due;
        y.export_margin_bn = q.export_margin;
        q.owner_ratio = if q.positive_margin > 0. {
            y.owner_accrual_bn / q.positive_margin
        } else {
            0.
        };
        capital.credentials.adult_completion_share = if e.adult_tutorials && adults > 0. {
            r.completed_m / adults
        } else {
            0.
        };
        let mix = &d.design.shares;
        let civic = (mix.public_start[3]
            + (t + 1) as f64 / YEARS as f64 * (mix.public_end[3] - mix.public_start[3]))
            / 100.;
        let ordinary = paid_wallet + imported_basic;
        let outings = y.experiences_bn.min(ordinary);
        household_activity += outings + (ordinary - outings) * orders.wants[8];
        crate::participation::signal(
            d,
            &mut capital,
            residents,
            household_activity,
            (y.public_bn - programme_total) * civic,
        );
        suppliers.link(d, &mut capital);
        capital.settle::<DETAIL>(d, e, &context, &q, &process, ledger);
        if DETAIL {
            // The residual construction pool excludes programme machinery,
            // ring-fenced industrial orders, task equipment and power stations.
            let pool_share = {
                let grid = &ledger.power_stations[t];
                let months = &ledger.months[12 * t..];
                let pool = months.iter().map(|m| m.other_investment_m).sum::<f64>()
                    - y.task_capital_bn * 1e3
                    - grid.capital_m;
                let imports = months
                    .iter()
                    .zip(&ledger.foreign[12 * t..])
                    .map(|(m, f)| {
                        m.capital_imports_m - m.programme_machinery_m - f.industrial_imports_m
                    })
                    .sum::<f64>()
                    - grid.imported_m
                    - (y.ai_fx_bn + y.robotics_fx_bn) * 1e3;
                if pool > 0. {
                    fill(imports.max(0.), pool)
                } else {
                    0.
                }
            };
            // Apply the same import mix to each route's share of the funded
            // pool. These are attributions, never another call on reserves.
            for v in ledger
                .visitor_routes
                .iter_mut()
                .rev()
                .take_while(|v| v.year == year)
            {
                v.build_fx_bn = v.capital_bn * pool_share;
                v.build_local_iqd_m = (v.capital_bn - v.build_fx_bn) * e.iqd_per_usd * 1e3;
            }
            capital.sites.record(d, e, t + 1, pool_share, ledger);
        }
        capital.purchased += requested * 12. - deferred / cost_index
            + y.retrofit_bn
            + y.food_tools_bn
            + y.task_capital_bn;

        if DETAIL {
            ledger.equipment.push(equipment);
            crate::projects::supply(ledger, &d.projects);
            d.services.close(
                year,
                &offer,
                &contracts,
                domestic_share,
                &mut ledger.public_services,
            );
        }
        capital.referrals::<DETAIL>(d, e, year, commissioned_grid, &offer, &contracts, ledger);
        if DETAIL {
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
    if DETAIL {
        ledger.grid_runoff = facility.runoff(d.pop[YEARS].year);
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
        ledger.works.len() == (YEARS + 1) * d.sites.len(),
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
    crate::projects::audit(ledger, &d.projects)?;
    crate::input_orders::audit(country, ledger)?;
    crate::grid_finance::audit(ledger, e.grid_finance)?;
    crate::makers::audit(d, e, ledger)?;
    crate::automation::audit(&d.automation, ledger)?;
    crate::industry::audit(ledger, e)?;
    crate::suppliers::audit(&d.suppliers, e, ledger)?;
    crate::services::audit_care(ledger, e, e.annual_wage_usd.unwrap_or(d.fiscal.wage))?;
    let mut saved = d.fiscal.savings / 1000.;
    for ((y, lines), r) in ledger
        .years
        .iter()
        .zip(ledger.lines.chunks_exact(d.lines.len()))
        .zip(&ledger.services)
    {
        let eq = |x: f64, y: f64| (x - y).abs() < 1e-7;
        let mut exports = d.design.opening.legacy(y.year, e);
        let mut services = ledger
            .firms
            .iter()
            .filter(|f| f.year == y.year)
            .map(|f| f.visitor_exports + f.digital_exports)
            .sum::<f64>()
            / 1e3;
        exports += services;
        for (line, p) in lines.iter().zip(&d.lines) {
            ensure!(
                line.year == y.year
                    && line.product == p.name
                    && line.delivered_bn >= -1e-9
                    && line.delivered_bn <= line.capacity_bn + 1e-9
                    && line.delivered_bn <= line.eligible_orders_bn + 1e-9
                    && line.repeat_bn <= line.receipts_bn + 1e-9
                    && eq(
                        line.net_fx_bn,
                        line.receipts_bn - line.imported_inputs_bn - line.fees_bn
                    ),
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
            + y.common_dividend_bn
            + y.retained_paid_bn
            + y.wallet_paid_bn
            + y.technology_return_bn
            + y.programme_dividends_bn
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
