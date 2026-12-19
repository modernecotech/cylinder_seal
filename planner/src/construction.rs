//! Commissioned Iraqi works. One stock per catalogue entry and separate
//! handovers of inherited projects. All invoices are 2024 USD billions.
use crate::{
    engine::{Ledger, Works, YEARS, Year},
    inputs::{Economy, Inputs, Site},
    production::fill,
};
use anyhow::{Result, ensure};
const HOME: &str = "homes";
pub fn size(d: &Inputs, e: &Economy, t: usize) -> f64 {
    let base = e
        .people_per_home
        .unwrap_or(d.design.population.census / d.design.population.households);
    base + (d.design.build.size - base) * (t.min(YEARS) as f64 / YEARS as f64)
}
pub(crate) fn stock(d: &Inputs, e: &Economy) -> f64 {
    let gross = e
        .opening_homes_m
        .unwrap_or(d.design.opening.pop / size(d, e, 0));
    ((gross - d.design.build.gap).max(0.) + e.inherited_ready_m) * 1e6
}
#[derive(Default)]
pub struct Project {
    pub installed: f64,
    pub ask: f64,
    pub value: f64,
    pub started: f64,
    ready: f64,
    pub price: f64,
    pub target: f64,
    pub due: usize,
    queue: [(f64, f64); YEARS + 5],
}
pub struct Sites {
    pub assets: Vec<Project>,
    pub adequate: f64,
    pub rail_rehab_bn: f64,
    pub rail_replaced_km: f64,
    unpaid: f64,
    repairable: f64,
    completed: f64,
    finishing: f64,
}
pub struct Tender {
    pub year: usize,
    pub renewal: f64,
    pub budget: f64,
    pub grid: f64,
    pub kit_revaluation: f64,
    pub hours: f64,
    pub technology: f64,
    pub upgrade: f64,
    pub export: f64,
}
pub struct Award {
    pub exports: f64,
    pub domestic: f64,
    pub civil: f64,
}
fn network(id: &str) -> bool {
    matches!(
        id,
        "roads" | "rail" | "transit" | "sanitation" | "factories" | "food" | "digital"
    )
}
fn social(id: &str) -> bool {
    matches!(id, "schools" | "clinics" | "campuses" | "beds")
}
fn bid(s: &Site, t: usize, d: &Inputs, e: &Economy) -> (f64, usize) {
    if s.id == HOME && t >= 4 {
        return (e.serviced_home_usd, 1);
    }
    let base = if s.id == HOME {
        d.design.build.price * 1000.
    } else {
        s.cost
    };
    let factor = 1. - d.design.build.learning / 100. * (d.design.build.robot / 12.).min(1.);
    (base * factor.powi(t.saturating_sub(1) as i32), s.lag)
}
impl Sites {
    pub fn new(d: &Inputs, e: &Economy) -> Self {
        let p = &d.design.build;
        Self {
            assets: d
                .sites
                .iter()
                .map(|s| Project {
                    target: s.quantity,
                    ..Project::default()
                })
                .collect(),
            adequate: stock(d, e),
            rail_rehab_bn: 0.,
            rail_replaced_km: 0.,
            unpaid: e.inherited_unfinished_m * 1e6,
            completed: 0.,
            finishing: 0.,
            repairable: p.recover.min((p.gap - e.inherited_ready_m).max(0.)) * 1e6,
        }
    }
    pub fn begin(&mut self, d: &Inputs, e: &Economy, t: usize) -> f64 {
        let mut output = 0.;
        for (s, a) in d.sites.iter().zip(&mut self.assets) {
            let (units, value) = a.queue[t];
            if s.id == "rail" && value > 0. {
                // Rehabilitation buys existing track first. Deduct the
                // new-build equivalent at the actual paid price of each lot.
                let renewal =
                    value.min((crate::transport::RAIL_REHAB_BN - self.rail_rehab_bn).max(0.));
                self.rail_rehab_bn += renewal;
                self.rail_replaced_km += units * renewal / value;
            }
            a.installed += units;
            a.ready = units;
            a.value += value;
            a.ask = 0.;
            output += value * s.output;
            let (price, lag) = bid(s, t, d, e);
            a.price = price;
            a.due = t + lag;
        }
        output
    }
    pub fn award(&mut self, d: &Inputs, e: &Economy, b: Tender, y: &mut Year) -> Award {
        let t = b.year;
        let p = &d.design.build;
        let survival = 1. - p.retire / 100.;
        let home = d.sites.iter().position(|s| s.id == HOME).unwrap();
        let repair = d.sites.iter().position(|s| s.id == "repairs").unwrap();
        let end = self.assets[home].due;
        let through = end.max((end + 2).min(YEARS));
        let retired = self.adequate * (1. - survival + (1. - b.renewal) * 0.01);
        self.repairable += retired * p.recover / p.gap;
        self.adequate += self.assets[home].ready + self.assets[repair].ready - retired;
        let mut stock = self.adequate + self.unpaid;
        let mut builds: f64 = 0.;
        let mut repairs = 0.;
        for k in t..=through {
            if k > t {
                stock = stock * survival
                    + self.assets[home].queue[k].0
                    + self.assets[repair].queue[k].0;
            }
            // A start may finish after 2050. Continue the slope between
            // the last demographic anchors for pricing that order only.
            let total = d.pop[k.min(YEARS)].total
                + k.saturating_sub(YEARS) as f64 * (d.pop[YEARS].total - d.pop[YEARS - 1].total);
            let demand = total / size(d, e, k);
            if k == self.assets[repair].due {
                repairs = (demand - stock)
                    .max(0.)
                    .min((self.repairable - self.assets[repair].started).max(0.));
                stock += repairs;
            }
            if k >= end {
                builds = builds.max((demand - stock) / survival.powi((k - end) as i32));
            }
        }
        let mut other = 0.;
        let mut shared = 0.;
        let mut civil = 0.;
        for (i, (s, a)) in d.sites.iter().zip(&mut self.assets).enumerate() {
            let critical = network(&s.id) || social(&s.id);
            // For works commissioned after the planning horizon the study
            // prices the additional service catchment at the date of delivery.
            // Housing and reserved network bids use their own demand schedules.
            let stretch = if critical || matches!(s.id.as_str(), "upgrades" | "repairs") {
                1.
            } else {
                1. + 0.025 * a.due.saturating_sub(YEARS) as f64
            };
            let backlog = (a.target * stretch - a.started).max(0.);
            let qty = if i == home {
                builds
            } else if i == repair {
                repairs
            } else if critical {
                // During front loading, spread the remaining network work
                // over the earlier completion schedule, including lead time.
                let completion = if social(&s.id) {
                    5
                } else if y.year <= e.works_advance_through {
                    YEARS.saturating_sub(e.works_advance_years)
                } else {
                    YEARS
                };
                let slots = (completion + 1).saturating_sub(a.due).max(1);
                backlog / slots as f64 * (t as f64 / s.lag as f64).min(1.)
            } else {
                backlog
            };
            a.ask = qty * a.price / 1e9;
            if critical {
                shared += a.ask;
                civil += a.ask * s.civil
            } else if i != home && i != repair {
                other += a.ask
            }
        }
        let share = y.works_share_pct / 100.;
        let tools = p.tooling / 100. * if t <= 9 { 1. } else { e.tooling_retention };
        // The pool is what is left after grid and task equipment invoices.
        let site_budget = share * (1. - tools) * b.budget;
        y.finishing_bid_bn = self.unpaid * e.finishing_usd / 1e9;
        y.home_bid_bn = self.assets[home].ask;
        y.repair_bid_bn = self.assets[repair].ask;
        y.network_bid_bn = shared + y.finishing_bid_bn + y.home_bid_bn + y.repair_bid_bn;
        let mut cash = y.network_bid_bn * fill(site_budget, y.network_bid_bn);
        let mut hours = b.hours;
        let unit = 20000. * 1000. * (1. - b.technology);
        let mut pay = |cost: f64, ratio: f64| {
            let price = ratio * unit;
            let amount = cash
                .min(cost)
                .min(if price > 0. { hours / price } else { cost });
            cash = (cash - amount).max(0.);
            hours = (hours - amount * price).max(0.);
            amount
        };
        // Size the following grid stage against the initial affordable
        // civil mix, before assigning priority to completion and repairs.
        let requested_h = unit
            * (civil
                + (y.home_bid_bn + y.finishing_bid_bn) * d.sites[home].civil
                + y.repair_bid_bn * d.sites[repair].civil);
        y.network_reserved_h =
            (requested_h * fill(b.budget * share * (1. - tools), y.network_bid_bn)).min(b.hours);
        self.finishing = pay(self.unpaid * e.finishing_usd / 1e9, d.sites[home].civil);
        let ready = self.unpaid.min(self.finishing * 1e9 / e.finishing_usd);
        self.unpaid = (self.unpaid - ready).max(0.);
        self.completed += ready;
        self.adequate += ready;
        for i in [repair, home] {
            self.assets[i].ask = pay(self.assets[i].ask, d.sites[i].civil);
        }
        let network_paid = pay(shared, if shared > 0. { civil / shared } else { 0. });
        let housing = self.finishing + self.assets[repair].ask + self.assets[home].ask;
        y.network_paid_bn = housing + network_paid;
        y.network_fill = if y.network_bid_bn > 0. {
            y.network_paid_bn / y.network_bid_bn
        } else {
            0.
        };
        y.network_site_h = b.hours - hours;
        // The investment account holds paid values. Use the same claim
        // order for the remaining bids, including the repriced kit budget.
        let growth = y.growth_capital_bn + b.kit_revaluation;
        let free = (growth - b.grid - y.network_paid_bn).max(0.);
        // Food automation has first call on the remaining technology
        // allocation. Its equipment cannot also pay for plant retrofits.
        let tools_left = (free.min(b.upgrade + y.task_capital_bn) - y.task_capital_bn).max(0.);
        y.food_tools_bn = y.food_tools_bn.min(tools_left);
        y.retrofit_bn = y.retrofit_bn.min(tools_left - y.food_tools_bn);
        let technology = y.task_capital_bn + y.food_tools_bn + y.retrofit_bn;
        let room = (growth - technology - b.grid - y.network_paid_bn).max(0.);
        let exports = b.export.min(room * e.export_fraction(2026 + t as u32));
        let local = room - exports;
        y.tooling_bn = local * tools;
        let extras = (local - y.tooling_bn) * share;
        let mut civil_paid = self.finishing * d.sites[home].civil;
        let mut paid = self.finishing;
        for (i, (a, s)) in self.assets.iter_mut().zip(&d.sites).enumerate() {
            if network(&s.id) || social(&s.id) {
                a.ask *= fill(network_paid, shared)
            } else if i != home && i != repair {
                a.ask *= fill(extras, other)
            }
            paid += a.ask;
            civil_paid += a.ask * s.civil;
            let starts = a.ask * 1e9 / a.price;
            a.started += starts;
            a.queue[a.due].0 += starts;
            a.queue[a.due].1 += a.ask;
        }
        self.assets[home].ask += self.finishing;
        self.assets[home].value += self.finishing;
        y.programmes_bn = paid;
        y.retired_homes = retired;
        y.finishing_bn = self.finishing;
        y.housing_paid_bn = housing;
        y.adequate_homes_stock = self.adequate;
        y.housing_gap = (d.pop[t].total / size(d, e, t) - self.adequate).max(0.);
        Award {
            exports,
            domestic: (b.budget - paid - exports - y.retrofit_bn - y.food_tools_bn).max(0.),
            civil: civil_paid,
        }
    }
    pub fn record(&self, d: &Inputs, e: &Economy, t: usize, fx_share: f64, b: &mut Ledger) {
        for (s, a) in d.sites.iter().zip(&self.assets) {
            let homes = t > 0 && s.id == HOME;
            let ready = if homes {
                self.finishing * 1e9 / e.finishing_usd
            } else {
                0.
            };
            let starts = (a.ask - if homes { self.finishing } else { 0. }) * 1e9 / a.price;
            let units = a.installed + if homes { self.completed } else { 0. };
            let fx = a.ask * fx_share;
            b.works.push(Works {
                year: 2026 + t as u32,
                site: s.id.clone(),
                ordered: starts,
                commission_year: 2026 + a.due as u32,
                available: a.installed,
                capital_iqd_tn: (a.ask - fx) * e.iqd_per_usd / 1e3,
                capital_fx_bn: fx,
                population_case: "wpp2024",
                package: "build",
                currency: "2024 USD",
                id: s.id.clone(),
                asset: s.name.clone(),
                unit: s.unit.clone(),
                price_usd: a.price,
                starts,
                due_year: 2026 + a.due as u32,
                ready: a.ready + ready,
                cumulative: units,
                operational: units,
                investment_bn: a.ask,
                civil_bn: a.ask * s.civil,
                operating_screen_bn: a.value * s.operations,
                uncovered_bn: 0.,
                finishing_bn: homes.then_some(self.finishing),
                pipeline_ready: homes.then_some(ready),
                after_december_service: homes.then_some(ready),
                pipeline_unfunded: homes.then_some(self.unpaid),
                pipeline_waiting: homes.then_some(0.),
            })
        }
    }
}
pub fn audit(b: &Ledger, d: &Inputs, e: &Economy) -> Result<()> {
    let mut unpaid = e.inherited_unfinished_m * 1e6;
    let mut adequate = stock(d, e);
    let mut total = vec![0.; d.sites.len()];
    let eq = |a: f64, c: f64| (a - c).abs() <= 1e-7 * (1. + c.abs());
    ensure!(
        b.works.len() == d.sites.len() * (YEARS + 1),
        "missing construction years"
    );
    for (t, rows) in b.works.chunks_exact(d.sites.len()).enumerate() {
        let mut paid = 0.;
        for (i, a) in rows.iter().enumerate() {
            let ready = a.pipeline_ready.unwrap_or_default();
            let finishing = a.finishing_bn.unwrap_or_default();
            unpaid -= ready;
            total[i] += a.ready;
            ensure!(
                eq(ready * e.finishing_usd / 1e9, finishing)
                    && eq(a.investment_bn, finishing + a.starts * a.price_usd / 1e9)
                    && eq(
                        a.investment_bn,
                        a.capital_fx_bn + a.capital_iqd_tn * 1000. / e.iqd_per_usd
                    )
                    && eq(a.cumulative, total[i])
                    && a.pipeline_unfunded.is_none_or(|v| eq(v, unpaid.max(0.)))
                    && unpaid >= -1e-6,
                "invalid handover of {} in {}",
                a.id,
                a.year
            );
            paid += a.investment_bn;
            if a.id == HOME || a.id == "repairs" {
                adequate += a.ready;
            }
        }
        if t > 0 {
            let y = &b.years[t - 1];
            adequate -= y.retired_homes;
            ensure!(
                eq(paid, y.programmes_bn)
                    && eq(adequate, y.adequate_homes_stock)
                    && eq(
                        y.housing_gap,
                        (d.pop[t].total / size(d, e, t) - adequate).max(0.)
                    ),
                "invalid building stock in {}",
                y.year
            );
        }
    }
    Ok(())
}
