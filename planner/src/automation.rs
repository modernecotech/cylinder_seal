//! Dedicated equipment. Each order serves the following years of its own
//! operating life. Count errors, review, installation and support separately.
use crate::{
    data::read,
    engine::{Ledger, YEARS},
    inputs::Economy,
    production::fill,
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap as Map, path::Path};

const N: usize = 12;
pub const TASKS: [&str; N] = [
    "administration",
    "accounting",
    "law",
    "design",
    "teaching",
    "research",
    "management",
    "manufacturing",
    "construction",
    "transport",
    "farming",
    "care",
];
#[derive(Deserialize, Default, Clone, Copy)]
struct Profile {
    adoption: f64,
    capital_factor: f64,
    energy_factor: f64,
    quality_factor: f64,
    #[serde(default)]
    potential: f64,
}
#[derive(Deserialize)]
struct Spec {
    unit: String,
    units: f64,
    capital: f64,
    it_kwh: f64,
    drive_kwh: f64,
    error: f64,
    review: f64,
    life: Option<usize>,
}
#[derive(Deserialize)]
struct Defaults {
    offline: f64,
    offline_cost: f64,
    maintenance: f64,
    fx_share: f64,
    litres: f64,
    pue: f64,
    setup: f64,
    support: f64,
    downtime: f64,
    life: usize,
}
#[derive(Deserialize)]
struct Data {
    profiles: Map<String, Profile>,
    defaults: Defaults,
    tasks: Map<String, Spec>,
    uses: Map<String, Map<String, f64>>,
    potential: Map<String, Map<String, f64>>,
}
#[derive(Deserialize)]
struct World {
    kwh: f64,
}
#[derive(Deserialize)]
struct Scope {
    public_mix: Map<String, f64>,
    private_mix: Map<String, f64>,
}
struct Task {
    key: &'static str,
    spec: Spec,
    life: usize,
    public: f64,
    private: f64,
    build: f64,
    operating: f64,
    service: f64,
    offers: [Profile; YEARS],
}
pub struct Catalogue {
    tasks: Vec<Task>,
    defaults: Defaults,
    kwh: f64,
}
impl Catalogue {
    pub fn with_pue(mut self, pue: f64) -> Self {
        self.defaults.pue = pue;
        self
    }
    pub fn read(root: &Path) -> Result<Self> {
        let mut d: Data = serde_json::from_slice(&read(root.join("tasks.json"))?)?;
        let network: serde_json::Value = serde_json::from_slice(&read(root.join("network.json"))?)?;
        let scope: Scope = serde_json::from_value(network["policy"]["scope"].clone())?;
        let world: serde_json::Value = serde_json::from_slice(&read(root.join("worlds.json"))?)?;
        let w: World = serde_json::from_value(world["defaults"].clone())?;
        let mut tasks = Vec::with_capacity(N);
        let p = &d.defaults;
        ensure!(
            w.kwh >= 0.
                && p.pue >= 1.
                && p.litres >= 0.
                && p.maintenance >= 0.
                && p.support >= 0.
                && p.setup >= 0.
                && p.offline_cost >= 0.
                && [p.fx_share, p.offline, p.downtime]
                    .iter()
                    .all(|x| (0.0..=1.).contains(x)),
            "invalid task operating terms"
        );
        for row in d.uses.values() {
            ensure!(
                row.iter()
                    .all(|(k, v)| TASKS.contains(&k.as_str()) && *v >= 0.)
                    && (row.values().sum::<f64>() - 100.).abs() < 1e-8,
                "invalid use shares"
            );
        }
        for mix in [&scope.public_mix, &scope.private_mix] {
            ensure!(
                (mix.values().sum::<f64>() - 1.).abs() < 1e-8
                    && mix.iter().all(|(k, v)| *v >= 0. && d.uses.contains_key(k)),
                "unbalanced workload"
            );
        }
        ensure!(d.uses.contains_key("service"), "missing service mix");
        for key in TASKS {
            let spec = d.tasks.remove(key).context("missing task")?;
            let life = spec.life.unwrap_or(p.life);
            ensure!(
                life > 0
                    && spec.units > 0.
                    && spec.capital > 0.
                    && spec.it_kwh >= 0.
                    && spec.drive_kwh >= 0.
                    && [spec.error, spec.review]
                        .iter()
                        .all(|x| (0.0..=1.).contains(x)),
                "invalid task terms"
            );
            let weight = |id: &str| d.uses[id].get(key).copied().unwrap_or_default() / 100.;
            let mix = |r: &Map<String, f64>| r.iter().map(|(id, v)| v * weight(id)).sum();
            let terms = |name: &str| -> Result<Profile> {
                let mut a = *d.profiles.get(name).context("missing task profile")?;
                a.potential = *d
                    .potential
                    .get(name)
                    .and_then(|r| r.get(key))
                    .context("missing task scope")?;
                ensure!(
                    [a.potential, a.adoption, a.quality_factor]
                        .iter()
                        .all(|x| (0.0..=1.).contains(x))
                        && a.capital_factor > 0.
                        && a.energy_factor >= 0.,
                    "invalid task profile"
                );
                Ok(a)
            };
            let (a, b) = (terms("extensive")?, terms("near")?);
            // Accelerated procurement comparison in the machine tools study.
            let horizon = if spec.drive_kwh > 0. { 10. } else { 5. };
            let offers = std::array::from_fn(|t| {
                let s = (t as f64 / horizon).min(1.);
                let f = |x, y| x + s * (y - x);
                Profile {
                    adoption: f(a.adoption, b.adoption),
                    potential: f(a.potential, b.potential),
                    energy_factor: f(a.energy_factor, b.energy_factor),
                    capital_factor: f(a.capital_factor, b.capital_factor),
                    quality_factor: f(a.quality_factor, b.quality_factor),
                }
            });
            tasks.push(Task {
                key,
                spec,
                life,
                private: mix(&scope.private_mix),
                build: weight("build"),
                operating: weight("operating"),
                public: mix(&scope.public_mix),
                service: weight("service"),
                offers,
            });
        }
        ensure!(d.tasks.is_empty(), "unrecognised automation line");
        Ok(Self {
            tasks,
            defaults: d.defaults,
            kwh: w.kwh,
        })
    }
}

#[derive(Clone, Copy, Default)]
struct Lot {
    hours: f64,
    managed: f64,
    cost: f64,
}
#[derive(Default)]
pub struct Fleet {
    lots: [[Lot; N]; YEARS],
    experience: [f64; N],
    reference: [f64; N],
    pub(crate) design_m: f64,
}
#[derive(Default, Clone, Copy)]
struct Quote {
    installed: f64,
    retired: f64,
    managed: f64,
    run: Profile,
    target: f64,
    gross: f64,
    attempt: f64,
    error: f64,
    review: f64,
    upkeep: f64,
    parts: f64,
    repair: f64,
    support: f64,
    effort: f64,
    gwh: f64,
    mm3: f64,
    order: f64,
    capital: f64,
    fx: f64,
}
#[derive(Default)]
pub struct Offer {
    t: usize,
    pub unscheduled_private_h: f64,
    rows: [Quote; N],
    pub cash_m: f64,
    pub imports_m: f64,
    pub power_gwh: f64,
    pub water_mm3: f64,
    pub support_h: f64,
    pub public: f64,
    pub private: f64,
    pub build: f64,
    pub operating: f64,
    pub service: f64,
    pub grid_m: f64,
    pub active_bn: f64,
    pub share: f64,
    pub scope: f64,
}
impl Offer {
    pub fn repair_m(&self) -> f64 {
        self.rows.iter().map(|q| q.repair).sum()
    }
    pub fn controlled(&self) -> [f64; N] {
        self.rows.map(|q| {
            if q.installed > 0. {
                q.managed / q.installed
            } else {
                0.
            }
        })
    }
    pub fn saved_fractions(&self) -> [f64; N] {
        self.rows.map(|q| {
            if q.gross > 0. {
                ((q.attempt - q.error - q.review) / q.gross).clamp(0., 1.)
            } else {
                0.
            }
        })
    }
}
pub struct Resources {
    pub t: usize,
    pub public_h: f64,
    pub private_h: f64,
    pub wage: f64,
    pub hours: f64,
    pub cash_m: f64,
    pub fx_m: f64,
    pub power_gwh: f64,
    pub water_mm3: f64,
}
impl Fleet {
    pub fn operate(&self, c: &Catalogue, e: &Economy, r: &Resources) -> Offer {
        let t = r.t;
        let p = &c.defaults;
        let mut a = Offer {
            t,
            ..Default::default()
        };
        let mut total = 0.;
        for (j, item) in c.tasks.iter().enumerate() {
            let q = &mut a.rows[j];
            let start = t.saturating_sub(item.life);
            if start > 0 {
                q.retired = self.lots[start - 1][j].hours;
            }
            for k in start..t {
                let lot = self.lots[k][j];
                let bid = item.offers[k];
                q.installed += lot.hours;
                q.managed += lot.managed;
                q.run.potential += bid.potential * lot.hours;
                q.run.energy_factor += bid.energy_factor * lot.hours;
                q.run.quality_factor += bid.quality_factor * lot.hours;
                q.run.capital_factor += bid.capital_factor * lot.hours;
                a.active_bn += lot.cost / 1000.;
            }
            if q.installed > 0. {
                q.run.potential /= q.installed;
                q.run.energy_factor /= q.installed;
                q.run.quality_factor /= q.installed;
                q.run.capital_factor /= q.installed;
            } else {
                q.run = item.offers[t];
            }
            total += q.installed;
            a.share += q.managed;
        }
        a.share = if total > 0. { a.share / total } else { 0. };
        a.scope = e.automation_efficiency + (1. - e.automation_efficiency) * a.share;
        let mut hours = 0.;
        let mut fx = 0.;
        let mut cash = 0.;
        for (j, item) in c.tasks.iter().enumerate() {
            let s = &item.spec;
            let q = &mut a.rows[j];
            q.gross = (r.public_h * item.public + r.private_h * item.private) * a.scope;
            q.target = q.gross * q.run.potential;
            let managed = if q.installed > 0. {
                q.managed / q.installed
            } else {
                0.
            };
            q.effort = if self.reference[j] > 0. {
                libm::pow(1. + self.experience[j] / self.reference[j], libm::log2(0.9))
            } else {
                1.
            };
            q.support = p.support * ((1. - managed) + 1.25 * managed * q.effort);
            q.attempt = q.installed.min(q.target) * (1. - p.downtime * q.run.quality_factor);
            q.error = q.attempt * s.error * q.run.quality_factor;
            q.review = (q.attempt - q.error) * s.review * q.run.quality_factor;
            q.gwh = q.attempt * (s.drive_kwh + s.it_kwh * p.pue) * q.run.energy_factor / 1e6;
            q.mm3 = q.attempt * s.it_kwh * q.run.energy_factor * p.litres / 1e9;
            let maintain = q.installed
                * s.capital
                * q.run.capital_factor
                * (1. + p.offline * p.offline_cost)
                * p.maintenance
                / 1e6;
            q.repair =
                maintain * p.fx_share * managed * (1. - e.tool_advanced_share - e.tool_raw_share);
            q.parts = (maintain * p.fx_share - q.repair) * e.imported_price;
            q.upkeep = maintain * (1. - p.fx_share)
                + q.repair
                + q.parts
                + q.installed * q.support * r.wage / 1e6
                + q.gwh * c.kwh;
            hours += q.installed * q.support;
            fx += q.parts;
            cash += q.upkeep;
            a.power_gwh += q.gwh;
            a.water_mm3 += q.mm3;
        }
        let fraction = fill(r.hours, hours)
            .min(fill(r.cash_m, cash))
            .min(fill(r.fx_m, fx))
            .min(fill(r.power_gwh, a.power_gwh))
            .min(fill(r.water_mm3, a.water_mm3));
        a.power_gwh *= fraction;
        a.water_mm3 *= fraction;
        a.grid_m = a.power_gwh * c.kwh;
        a.imports_m = fx * fraction;
        a.cash_m = cash * fraction;
        a.support_h = hours * fraction;
        for (item, q) in c.tasks.iter().zip(&mut a.rows) {
            q.attempt *= fraction;
            q.review *= fraction;
            q.error *= fraction;
            q.upkeep *= fraction;
            q.parts *= fraction;
            q.repair *= fraction;
            q.gwh *= fraction;
            q.mm3 *= fraction;
            let rate = if q.gross > 0. {
                (q.attempt - q.error - q.review) / q.gross
            } else {
                0.
            };
            a.private += rate * item.private * a.scope;
            a.build += rate * item.build * a.scope;
            a.operating += rate * item.operating * a.scope;
            a.public += rate * item.public * a.scope;
            a.service += rate * item.service * a.scope;
        }
        a
    }
}

#[derive(Serialize)]
pub struct Record {
    pub(crate) year: u32,
    task: &'static str,
    pub(crate) managed_h: f64,
    managed_order_h: f64,
    unit: String,
    pub(crate) gross_h: f64,
    pub(crate) potential_h: f64,
    pub(crate) installed_h: f64,
    retired_h: f64,
    pub(crate) orders_h: f64,
    substitute_h: f64,
    attempt_h: f64,
    review_h: f64,
    error_h: f64,
    offline_h: f64,
    interrupted_h: f64,
    saved_h: f64,
    task_count: f64,
    verified_count: f64,
    pub(crate) capital_m: f64,
    upkeep_m: f64,
    pub(crate) equipment_fx_m: f64,
    pub(crate) service_fx_m: f64,
    pub(crate) repair_local_m: f64,
    pub(crate) facility_gwh: f64,
    pub(crate) gwh: f64,
    pub(crate) mm3: f64,
    pub(crate) family: &'static str,
    bid_potential: f64,
    bid_capital_factor: f64,
    bid_energy_factor: f64,
    bid_quality_factor: f64,
    bid_adoption: f64,
    opening_local_experience_h: f64,
    local_support_factor: f64,
    support_hours_per_unit: f64,
    running_potential: f64,
    running_quality_factor: f64,
    running_energy_factor: f64,
    running_it_factor: f64,
    running_stock_capital: f64,
    local_invoice_m: f64,
    pub(crate) controlled_invoice_m: f64,
    pub(crate) finished_import_m: f64,
    pub(crate) parts_import_m: f64,
    pub(crate) system_fx_m: f64,
    system_local_m: f64,
}
#[derive(Default)]
pub struct Purchase {
    pub total_m: f64,
    pub equipment_m: f64,
    pub installers_h: f64,
}
pub struct Funding {
    pub funded: f64,
    pub sourced: f64,
    pub general_m: f64,
    pub control: f64,
    pub design_m: f64,
}
impl Offer {
    // Price against the opening fleet. Expiring orders can be replaced
    // immediately but the new units first operate in the next year.
    pub fn bid(
        &mut self,
        c: &Catalogue,
        fleet: &Fleet,
        e: &Economy,
        wage: f64,
        order_scale: f64,
    ) -> Purchase {
        let mut wanted = Purchase::default();
        let p = &c.defaults;
        for (j, (q, item)) in self.rows.iter_mut().zip(&c.tasks).enumerate() {
            let expiring = if self.t >= item.life {
                fleet.lots[self.t - item.life][j].hours
            } else {
                0.
            };
            let b = item.offers[self.t];
            q.order = ((q.gross + self.unscheduled_private_h * item.private * self.scope)
                * b.potential
                * order_scale
                - q.installed
                + expiring)
                .max(0.)
                * b.adoption;
            let cost =
                q.order * item.spec.capital * b.capital_factor * (1. + p.offline * p.offline_cost)
                    / 1e6;
            q.fx = cost * p.fx_share * e.imported_price;
            q.capital = cost * (1. - p.fx_share) + q.fx + q.order * p.setup * wage / 1e6;
            wanted.total_m += q.capital;
            wanted.equipment_m += q.fx;
            wanted.installers_h += q.order * p.setup;
        }
        wanted
    }
    pub fn commit<const DETAIL: bool>(
        &self,
        c: &Catalogue,
        fleet: &mut Fleet,
        e: &Economy,
        f: Funding,
        book: &mut Ledger,
    ) -> [[f64; 2]; 2] {
        let mut paid = [[0.; 2]; 2];
        let nominal = self.rows.iter().map(|q| q.fx * f.funded).sum::<f64>();
        let controlled = if nominal > 0. {
            // Dedicated equipment already has an end use. Local control
            // also requires qualification paid for in earlier years.
            (nominal * f.sourced)
                .min(f.general_m)
                .min(fleet.design_m / 0.2)
                / nominal
                * f.control
        } else {
            0.
        };
        let t = self.t;
        for (j, (q, item)) in self.rows.iter().zip(&c.tasks).enumerate() {
            let order = q.order * f.funded;
            let cost = q.capital * f.funded;
            let fx = q.fx * f.funded;
            let made = fx * f.sourced;
            let parts = made * (e.tool_advanced_share + e.tool_raw_share);
            let foreign = fx - made + parts;
            let local = cost - foreign;
            let managed = order * controlled;
            let robot = item.spec.drive_kwh > 0.;
            let k = robot as usize;
            paid[k][0] += local;
            paid[k][1] += foreign;
            fleet.lots[t][j] = Lot {
                hours: order,
                managed,
                cost,
            };
            if DETAIL {
                let b = item.offers[t];
                let offline = if q.installed > 0. {
                    c.defaults.offline + (1. - c.defaults.offline) * q.managed / q.installed
                } else {
                    0.
                };
                book.automation.push(Record {
                    year: 2027 + t as u32,
                    task: item.key,
                    unit: item.spec.unit.clone(),
                    managed_h: q.managed,
                    managed_order_h: managed,
                    gross_h: q.gross,
                    potential_h: q.target,
                    installed_h: q.installed,
                    retired_h: q.retired,
                    orders_h: order,
                    substitute_h: 0.,
                    attempt_h: q.attempt,
                    review_h: q.review,
                    error_h: q.error,
                    offline_h: q.attempt * offline,
                    interrupted_h: (q.target.min(q.installed) - q.attempt).max(0.),
                    saved_h: q.attempt - q.error - q.review,
                    task_count: q.attempt * item.spec.units,
                    verified_count: (q.attempt - q.error) * item.spec.units,
                    capital_m: cost,
                    upkeep_m: q.upkeep,
                    equipment_fx_m: fx,
                    service_fx_m: q.parts,
                    repair_local_m: q.repair,
                    facility_gwh: q.attempt
                        * item.spec.it_kwh
                        * c.defaults.pue
                        * q.run.energy_factor
                        / 1e6,
                    gwh: q.gwh,
                    mm3: q.mm3,
                    family: if robot { "robotics" } else { "ai" },
                    bid_potential: b.potential,
                    bid_capital_factor: b.capital_factor,
                    bid_energy_factor: b.energy_factor,
                    bid_quality_factor: b.quality_factor,
                    bid_adoption: b.adoption,
                    opening_local_experience_h: fleet.experience[j],
                    local_support_factor: q.effort,
                    support_hours_per_unit: q.support,
                    running_potential: q.run.potential,
                    running_quality_factor: q.run.quality_factor,
                    running_energy_factor: q.run.energy_factor,
                    running_it_factor: q.run.energy_factor,
                    running_stock_capital: q.run.capital_factor,
                    local_invoice_m: made,
                    controlled_invoice_m: fx * controlled,
                    finished_import_m: fx - made,
                    parts_import_m: parts,
                    system_fx_m: foreign,
                    system_local_m: local,
                });
            }
            if fleet.reference[j] == 0. {
                fleet.reference[j] = q.gross;
            }
            fleet.experience[j] += managed;
        }
        fleet.design_m = fleet.design_m * 0.8 + f.design_m;
        paid
    }
}
pub fn audit(c: &Catalogue, b: &Ledger) -> Result<()> {
    ensure!(
        b.automation.len() == YEARS * N,
        "incomplete automation register"
    );
    let eq = |a: f64, x: f64| (a - x).abs() <= 1e-6 + 1e-12 * x.abs();
    for (t, rows) in b.automation.as_chunks::<N>().0.iter().enumerate() {
        let mut equipment = 0.;
        let mut power = 0.;
        let mut water = 0.;
        let mut parts = 0.;
        for (i, (r, item)) in rows.iter().zip(&c.tasks).enumerate() {
            let mut installed = 0.;
            let mut managed = 0.;
            for k in t.saturating_sub(item.life)..t {
                let prior = &b.automation[k * N + i];
                installed += prior.orders_h;
                managed += prior.managed_order_h;
            }
            ensure!(
                r.year == 2027 + t as u32
                    && r.task == item.key
                    && eq(installed, r.installed_h)
                    && eq(managed, r.managed_h)
                    && r.attempt_h <= installed.min(r.potential_h) + 1e-6
                    && eq(r.saved_h + r.error_h + r.review_h, r.attempt_h)
                    && r.managed_order_h <= r.orders_h + 1e-6
                    && r.saved_h >= 0.
                    && eq(r.capital_m, r.system_fx_m + r.system_local_m)
                    && eq(r.equipment_fx_m, r.local_invoice_m + r.finished_import_m)
                    && eq(r.system_fx_m, r.finished_import_m + r.parts_import_m)
                    && r.controlled_invoice_m <= r.local_invoice_m + 1e-6,
                "unbacked task service for {} in {}",
                r.task,
                r.year
            );
            equipment += r.capital_m;
            power += r.gwh;
            water += r.mm3;
            parts += r.service_fx_m;
        }
        let y = &b.years[t];
        let mm = &b.months[t * 12..t * 12 + 12];
        ensure!(
            eq(equipment, y.task_capital_bn * 1000.)
                && eq(power, mm.iter().map(|x| x.task_gwh).sum())
                && eq(
                    water + b.power_stations[t].construction_mm3 + b.power_stations[t].cooling_mm3,
                    mm.iter().map(|x| x.task_water_mm3).sum()
                )
                && eq(
                    parts,
                    mm.iter()
                        .map(|x| x.task_imports_m - x.station_imports_m)
                        .sum()
                ),
            "unpaid automation inputs {}",
            y.year
        );
    }
    Ok(())
}
