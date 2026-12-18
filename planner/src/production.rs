//! Capacity is ordered, settled and commissioned in different periods.
//! Quantities on export lines are annual constant-price USD bn equivalents.
use crate::{
    engine::{Choice, Line, YEARS},
    inputs::{Economy, Inputs, Source},
};

#[derive(Default, Clone)]
struct Asset {
    installed: f64,
    pending: f64,
    ask: f64,
    delivered: f64,
    orders: f64,
    skill_gap: f64,
    network_gap: f64,
    repeat: f64,
}
struct Queue {
    assets: Vec<Asset>,
    deliveries: Vec<f64>,
    width: usize,
}
impl Queue {
    fn new(n: usize, lag: usize) -> Self {
        let width = lag.min(YEARS) + 1;
        Self {
            assets: vec![Asset::default(); n],
            deliveries: vec![0.; width * n],
            width,
        }
    }
    fn open(&mut self, t: usize, decay: f64) {
        for (a, slots) in self
            .assets
            .iter_mut()
            .zip(self.deliveries.chunks_exact_mut(self.width))
        {
            let ready = std::mem::take(&mut slots[t % self.width]);
            a.pending = (a.pending - ready).max(0.);
            a.installed = a.installed * (1. - decay) + ready;
        }
    }
    fn buy(&mut self, i: usize, t: usize, lag: usize, amount: f64) {
        self.assets[i].pending += amount;
        if lag < YEARS - t {
            self.deliveries[i * self.width + (t + lag) % self.width] += amount;
        }
    }
}
pub struct Capital {
    sites: Queue,
    lines: Queue,
    pub grid: f64,
    pub domestic: f64,
    pub technology: f64,
    grid_orders: [f64; YEARS],
    local_orders: [f64; YEARS],
    tech_orders: [f64; YEARS],
    pub purchased: f64,
    pub operating: f64,
}
#[derive(Default)]
pub struct Orders {
    pub receipts: f64,
    pub upkeep: f64,
    pub inputs: f64,
    pub services: f64,
    pub trips: f64,
    pub export_cost: f64,
    pub site_cost: f64,
    pub grid_cost: f64,
    pub tech_cost: f64,
    pub local_cost: f64,
    pub site_fx: f64,
    pub export_fx: f64,
    pub grid_fx: f64,
    pub tech_fx: f64,
    pub local_fx: f64,
}
impl Orders {
    pub fn total(&self) -> f64 {
        self.export_cost + self.site_cost + self.grid_cost + self.tech_cost + self.local_cost
    }
    pub fn fx(&self) -> f64 {
        self.site_fx + self.export_fx + self.grid_fx + self.tech_fx + self.local_fx
    }
}
pub struct Context {
    pub t: usize,
    pub choice: Choice,
    pub specialists_m: f64,
    pub capacity_ratio: f64,
    pub health: f64,
    pub budget: f64,
    pub homes_needed: f64,
    pub demand: f64,
    pub local_fraction: f64,
    pub power_need: f64,
}
impl Capital {
    pub fn new(d: &Inputs, e: &Economy) -> Self {
        Self {
            sites: Queue::new(d.sites.len(), d.sites.iter().map(|s| s.lag).max().unwrap()),
            lines: Queue::new(d.lines.len(), d.lines.iter().map(|s| s.lag).max().unwrap()),
            grid: e.initial_grid_mw,
            domestic: d
                .design
                .opening
                .commissioned_plant(e.opening_non_oil_factor),
            technology: 0.,
            grid_orders: [0.; YEARS],
            local_orders: [0.; YEARS],
            tech_orders: [0.; YEARS],
            purchased: 0.,
            operating: 0.,
        }
    }
    pub fn open(&mut self, t: usize, d: &Inputs, e: &Economy) {
        self.sites.open(t, 0.);
        self.lines.open(t, e.depreciation);
        if t > 0 {
            self.grid *= 1. - e.depreciation;
        }
        self.grid += self.grid_orders[t];
        if t > 0 {
            self.domestic = self.domestic * (1. - e.depreciation) + self.local_orders[t];
        }
        self.technology = self.technology * (1. - e.depreciation) + self.tech_orders[t];
        self.operating = self
            .sites
            .assets
            .iter()
            .zip(&d.sites)
            .map(|(a, s)| a.installed * s.cost * s.operations / 1e9)
            .sum();
    }
    pub fn units(&self, d: &Inputs, key: &str) -> f64 {
        self.sites.assets[d.sites.iter().position(|s| s.id == key).unwrap()].installed
    }
    pub fn reach(&self, d: &Inputs, key: &str) -> f64 {
        let index = d.sites.iter().position(|s| s.id == key).unwrap();
        self.sites.assets[index].installed / d.sites[index].quantity
    }
    pub fn orders(&mut self, d: &Inputs, e: &Economy, c: &Context) -> Orders {
        let t = c.t;
        let mut q = Orders::default();
        let mut skills = [0.; 15];
        let mut networks = vec![0.; d.sites.len()];
        let mut bids = 0.;
        let year = 2027 + t as u32;
        let experience = self.technology / d.design.opening.i;
        let freight = (1. + d.freight_growth).powi(t as i32);
        let market = (1. + e.annual_market_growth).powi(t as i32);
        let processing = c.choice.pathway & 1 != 0;
        let expand = c.choice.pathway & 8 != 0;
        // Source units are last year's delivered units. Finish discovering orders
        // before overwriting any parent's volume.
        for (i, p) in d.lines.iter().enumerate() {
            let old = &self.lines.assets[i];
            let units = |j: usize| self.lines.assets[j].delivered / d.lines[j].price;
            let potential = match p.source {
                Source::Market {
                    pool,
                    advantage,
                    gain,
                    medical,
                } => {
                    let quality = advantage * (1. + gain * (t as f64 + experience));
                    let reach = quality / (1. + quality);
                    pool * market * reach * if medical { c.health } else { 1. }
                }
                Source::Route {
                    share,
                    annual_slots,
                } => (share * market).min(
                    annual_slots
                        * if expand {
                            1. + self.reach(d, "transit")
                        } else {
                            1.
                        },
                ),
                Source::Freight { loads } => loads * freight * p.price / 1e9,
                Source::Workshop { parent, share } => {
                    if processing {
                        units(parent) * share * p.price
                    } else {
                        0.
                    }
                }
                Source::Venture { parent, conversion } => units(parent) * conversion * p.price,
                Source::Local { site, conversion } => {
                    self.sites.assets[site].installed * conversion * p.price / 1e9
                }
            };
            // A repeat occupies a place in the same book. Only collected prior
            // business can renew. New awards depend on unserved demand.
            let book = potential * e.new_orders_factor;
            let repeat = (old.delivered * e.collections * p.renew).min(book);
            let trials = (book - repeat) * (1. + experience)
                / (1. + experience + (p.opens.saturating_sub(year) as f64) + p.cost);
            let orders = repeat + trials;
            let a = &mut self.lines.assets[i];
            a.ask = if p.opens <= year.saturating_add(p.lag as u32)
                && e.collections > p.inputs * e.imported_price
            {
                (orders - a.installed * (1. - e.depreciation) - a.pending).max(0.) * p.cost
            } else {
                0.
            };
            bids += a.ask;
            a.orders = if year >= p.opens { orders } else { 0. };
            a.repeat = repeat;
            a.delivered = a.orders.min(a.installed);
            let sector = &d.industries[p.sector];
            skills[p.sector] += a.delivered * sector.specialists_per_bn;
            networks[d.network[p.sector]] += a.delivered * sector.units_per_bn;
        }
        let staff_weight = d.industries.iter().map(|s| s.employed_2021).sum::<f64>();
        // Additional qualified staff are shared across the actual requests.
        let demand = skills.iter().sum::<f64>();
        for (k, request) in skills.iter_mut().enumerate() {
            let available = e.specialist_share * d.industries[k].employed_2021
                + c.specialists_m
                    * 1e6
                    * if demand > 0. {
                        *request / demand
                    } else {
                        d.industries[k].employed_2021 / staff_weight
                    };
            *request = fill(available, *request);
        }
        for (i, n) in networks.iter_mut().enumerate() {
            *n = fill(self.sites.assets[i].installed, *n);
        }
        let export_fraction = fill(c.budget * e.export_share, bids);
        for (a, p) in self.lines.assets.iter_mut().zip(&d.lines) {
            a.ask *= export_fraction;
            a.skill_gap = a.delivered * (1. - skills[p.sector]);
            a.delivered -= a.skill_gap;
            a.network_gap =
                a.delivered * (1. - networks[d.network[p.sector]].min(c.capacity_ratio));
            a.delivered -= a.network_gap;
            a.repeat = a.repeat.min(a.delivered);
            let receipts = a.delivered * e.collections;
            q.upkeep += 0.05 * p.cost * a.installed;
            q.receipts += receipts;
            q.inputs += a.delivered * p.inputs * e.imported_price;
            if p.service {
                q.services += receipts;
            }
            if matches!(p.source, Source::Route { .. }) {
                q.trips += a.delivered * 1000. / p.price;
            }
            q.export_cost += a.ask;
        }
        let mut sites = 0.;
        for (a, s) in self.sites.assets.iter_mut().zip(&d.sites) {
            let target = if s.id == "homes" {
                c.homes_needed
            } else {
                s.quantity
            };
            let remaining = (target - a.installed - a.pending).max(0.);
            a.ask = remaining * s.cost / 1e9;
            sites += a.ask;
        }
        let tech = c.budget * e.technology_share;
        let local = (c.demand - self.domestic).max(0.) * d.design.build.ratio
            + self.domestic * e.depreciation * d.design.build.ratio;
        let grid = (c.power_need
            - self.grid * (1. - e.depreciation).powi(2)
            - self.grid_orders.iter().skip(t + 1).sum::<f64>() * (1. - e.depreciation))
            .max(0.)
            * e.usd_per_kw
            / 1e6;
        let flexible = (c.budget - q.export_cost).max(0.);
        // Compare annual instalments on the outstanding site programme with
        // immediate orders. Rebid any unpaid share next year.
        let years = (YEARS - t) as f64;
        let annual_sites = sites / years.sqrt();
        // Close the forward grid deficit before allocating the residual budget.
        q.grid_cost = grid.min(flexible);
        let ratio = fill(flexible - q.grid_cost, annual_sites + tech + local);
        q.tech_cost = tech * ratio;

        q.local_cost = local * ratio;
        let site_fraction = fill(
            (flexible - q.tech_cost - q.grid_cost - q.local_cost).max(0.),
            sites,
        );
        let progress = 1. - (1. - (t + 1) as f64 / YEARS as f64).powf(d.design.build.early);
        let share = (0.5 + (e.capital_import_share - 0.5) * progress) * (1. - c.local_fraction);
        for (a, s) in self.sites.assets.iter_mut().zip(&d.sites) {
            a.ask *= site_fraction;
            q.site_cost += a.ask;
            q.site_fx += a.ask * (1. - s.civil) * (1. - c.local_fraction);
        }
        q.export_fx = q.export_cost * share;
        q.local_fx = q.local_cost * share;
        q.grid_fx = q.grid_cost * share;
        q.tech_fx = q.tech_cost * (1. - c.local_fraction);
        q
    }
    pub fn settle<const DETAIL: bool>(
        &mut self,
        d: &Inputs,
        e: &Economy,
        c: &Context,
        q: &Orders,
        f: f64,
        ledger: &mut crate::engine::Ledger,
    ) {
        let t = c.t;
        for (i, p) in d.lines.iter().enumerate() {
            let a = &self.lines.assets[i];
            let investment = a.ask * f;
            if DETAIL {
                let collected = a.delivered * e.collections;
                let imports = a.delivered * p.inputs * e.imported_price;
                ledger.lines.push(Line {
                    pathway: c.choice.pathway,
                    year: 2027 + t as u32,
                    product: p.name.clone(),
                    industry: d.industries[p.sector].industry.clone(),
                    eligible_orders_bn: a.orders,
                    capacity_bn: a.installed,
                    delivered_bn: a.delivered,
                    receipts_bn: collected,
                    net_fx_bn: collected - imports,
                    repeat_bn: a.repeat * e.collections,
                    investment_bn: investment,
                    imported_inputs_bn: imports,
                    skills_gap_bn: a.skill_gap,
                    network_gap_bn: a.network_gap,
                });
            }
            self.lines.buy(i, t, p.lag, investment / p.cost);
        }
        for (i, s) in d.sites.iter().enumerate() {
            let quantity = self.sites.assets[i].ask * f * 1e9 / s.cost;
            if DETAIL {
                let spend = self.sites.assets[i].ask * f;
                let fx = spend * (1. - s.civil) * (1. - c.local_fraction);
                ledger.works.push(crate::engine::Works {
                    year: 2027 + t as u32,
                    site: s.id.clone(),
                    ordered: quantity,
                    commission_year: (2027 + t + s.lag) as u32,
                    available: self.sites.assets[i].installed,
                    capital_iqd_tn: (spend - fx) * e.iqd_per_usd / 1e3,
                    capital_fx_bn: fx * e.imported_price,
                });
            }
            self.sites.buy(i, t, s.lag, quantity);
        }
        if t + 1 < YEARS {
            self.tech_orders[t + 1] = q.tech_cost * f;
            self.local_orders[t + 1] = q.local_cost * f / d.design.build.ratio;
        }
        if t + 2 < YEARS {
            self.grid_orders[t + 2] = q.grid_cost * f * 1e6 / e.usd_per_kw;
        }
        self.purchased = self.purchased * (1. - e.depreciation) + q.total() * f;
    }
}
pub fn fill(available: f64, requested: f64) -> f64 {
    if requested > 0. {
        (available / requested).clamp(0., 1.)
    } else {
        1.
    }
}
