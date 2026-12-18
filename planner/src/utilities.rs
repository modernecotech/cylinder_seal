//! Monthly Iraqi utility dispatch. All flows are GWh or million cubic metres.
//! Annual unmetered production uses the study's mean uptime. Moving a flexible
//! load can improve that month's offer only, subject to remaining process water.
use crate::{data, engine::Ledger, inputs::Economy, production::fill};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Deserialize)]
struct Water {
    renewable_km3: f64,
    municipal_km3: f64,
    industry_km3: f64,
    agriculture_km3: f64,
    reuse_km3: f64,
}
#[derive(Deserialize)]
struct Energy {
    federal_2023_twh: f64,
    imports_2023_twh: f64,
}
#[derive(Deserialize)]
struct Resources {
    water: Water,
    energy: Energy,
}
#[derive(Deserialize)]
struct Technology {
    essential_fraction: f64,
    kri_twh: f64,
    grid_growth: f64,
    grid_usd_kwh: f64,
    load_twh_y: f64,
    grid_loss: f64,
    environment_km3: f64,
    abstraction_cap_km3: f64,
    return_share: f64,
    offpeak_gwh_y: f64,
}
#[derive(Deserialize)]
struct Terms {
    oil_linked_power_share: f64,
}
#[derive(Deserialize, Serialize)]
pub struct District {
    year: u32,
    city_records_host_kwh: f64,
    district_freshwater_m3: f64,
}
pub struct System {
    district: Vec<District>,
    a: Resources,
    t: Technology,
    oil_share: f64,
    heat: [f64; 12],
}
pub struct Year {
    pub t: usize,
    pub population_ratio: f64,
    pub oil_volume: f64,
    pub grid_mw: f64,
    pub new_load: f64,
    pub installed_bn: f64,
}
#[derive(Default, Serialize, Clone, Copy)]
pub struct Month {
    pub year: u32,
    pub month: u32,
    pub installed_plant_m: f64,
    pub uptime: f64,
    pub shifted_capacity_m: f64,
    pub generation_gwh: f64,
    pub power_imports_gwh: f64,
    pub network_loss_gwh: f64,
    pub commissioned_gwh: f64,
    pub initial_load_gwh: f64,
    pub initial_served_gwh: f64,
    pub essential_short_gwh: f64,
    pub reserved_gwh: f64,
    pub offpeak_gwh: f64,
    pub task_gwh: f64,
    pub task_surplus_gwh: f64,
    pub task_water_mm3: f64,
    pub care_grid_gwh: f64,
    pub shifted_gwh: f64,
    pub shift_invoice_m: f64,
    pub served_gwh: f64,
    pub unserved_gwh: f64,
    pub curtailed_gwh: f64,
    pub fresh_mm3: f64,
    pub eco_mm3: f64,
    pub eco_gap_mm3: f64,
    pub water_schedule_mm3: f64,
    pub withdrawn_mm3: f64,
    pub reused_mm3: f64,
    pub spill_mm3: f64,
    pub consumed_mm3: f64,
    pub returns_mm3: f64,
    pub municipal_need_mm3: f64,
    pub municipal_short_mm3: f64,
    pub process_need_mm3: f64,
    pub process_short_mm3: f64,
    pub process_water_ratio: f64,
    pub farm_need_mm3: f64,
    pub farm_mm3: f64,
}
impl Month {
    pub fn flexible_gwh(&self) -> f64 {
        (self.served_gwh - self.reserved_gwh + self.curtailed_gwh).max(0.)
    }
    pub fn care_spare(&self) -> f64 {
        (self.curtailed_gwh - (self.offpeak_gwh - self.shifted_gwh - self.task_surplus_gwh).max(0.))
            .max(0.)
    }
    pub fn attend(&mut self, power: f64, water: f64) {
        self.task_gwh = power;
        self.task_surplus_gwh = self.curtailed_gwh.min(power);
        self.curtailed_gwh -= self.task_surplus_gwh;
        self.task_water_mm3 = water;
        self.farm_mm3 -= water;
    }
    pub fn capacity(&self) -> f64 {
        self.installed_plant_m * self.uptime + self.shifted_capacity_m
    }
}
pub struct Dispatch {
    pub months: [Month; 12],
    pub power: f64,
    pub water: f64,
    pub essential: f64,
    pub municipal: f64,
    pub uptime: f64,
    pub capacity_bn: f64,
}
impl System {
    pub fn read(root: &Path) -> Result<Self> {
        let district = data::load::<District>(root, "district_loads")?;
        ensure!(
            district.len() >= crate::engine::YEARS
                && district
                    .iter()
                    .enumerate()
                    .all(|(i, d)| d.year == 2027 + i as u32
                        && d.city_records_host_kwh >= 0.
                        && d.district_freshwater_m3 >= 0.),
            "missing district loads"
        );
        let a: Resources = serde_json::from_slice(&data::read(root.join("anchors.json"))?)?;
        let t: Technology = serde_json::from_slice(&data::read(root.join("technology.json"))?)?;
        let oil_share =
            serde_json::from_slice::<Terms>(&data::read(root.join("national_terms.json"))?)?
                .oil_linked_power_share;
        let weather: serde_json::Value =
            serde_json::from_slice(&data::read(root.join("weather.json"))?)?;
        let temp = &weather["properties"]["parameter"]["T2M"];
        let mut heat = [0.; 12];
        for (i, h) in heat.iter_mut().enumerate() {
            let mut total = 0.;
            for year in 2023..=2025 {
                let reading = temp[format!("{year}{:02}", i + 1)]
                    .as_f64()
                    .context("missing monthly temperature")?;
                ensure!(reading != -999., "weather observation marked missing");
                total += reading;
            }
            *h = (total / 3. - 18.).max(1.);
        }
        let sum = heat.iter().sum::<f64>();
        for h in &mut heat {
            *h *= 12. / sum;
        }
        ensure!(
            [oil_share, t.grid_loss, t.essential_fraction, t.return_share]
                .iter()
                .all(|v| (0.0..=1.).contains(v))
                && t.grid_loss < 1.
                && t.load_twh_y > 0.
                && t.grid_growth > -1.
                && a.energy.federal_2023_twh + t.kri_twh > 0.
                && a.water.municipal_km3 > 0.
                && [
                    a.water.renewable_km3,
                    a.water.agriculture_km3,
                    a.water.industry_km3,
                    a.water.reuse_km3,
                    a.energy.imports_2023_twh,
                    t.environment_km3,
                    t.abstraction_cap_km3,
                    t.offpeak_gwh_y
                ]
                .iter()
                .all(|v| *v >= 0.),
            "invalid national utility inputs"
        );
        Ok(Self {
            a,
            t,
            district,
            oil_share,
            heat,
        })
    }
    fn generation(&self, e: &Economy, t: usize, oil: f64) -> (f64, f64) {
        let supply = (self.a.energy.federal_2023_twh + self.t.kri_twh) * 1000. / 12.;
        // Existing national fleet and additional paid stations are distinct.
        let inherited =
            supply * (1. + self.t.grid_growth).powi(t as i32) * (1. - self.oil_share * (1. - oil));
        let gwh_per_mw = supply * (1. - self.t.grid_loss) / e.initial_grid_mw;
        (inherited, gwh_per_mw)
    }
    // Bid the residual peak requirement, including the retiring fleet. The
    // capital queue subtracts commissioned and already-ordered MW once.
    pub fn target(&self, e: &Economy, y: &Year) -> f64 {
        let (incumbent, per_mw) = self.generation(e, y.t, y.oil_volume);
        let peak = self.heat.iter().copied().fold(0., f64::max);
        let demand = self.demand(e, y, peak);
        let delivered =
            (incumbent + self.a.energy.imports_2023_twh * 1000. / 12.) * (1. - self.t.grid_loss);
        let baseline = e.initial_grid_mw * (1. - e.depreciation).powi(y.t as i32);
        baseline + (demand + self.t.offpeak_gwh_y / 12. - delivered).max(0.) / per_mw
    }
    fn demand(&self, e: &Economy, y: &Year, heat: f64) -> f64 {
        self.t.load_twh_y * 1000. / 12.
            * (y.population_ratio * (0.72 + 0.28 * heat * e.cooling_demand) + y.new_load)
            + self.district[y.t.min(crate::engine::YEARS - 1)].city_records_host_kwh / 12e6
    }
    pub fn dispatch(&self, e: &Economy, y: &Year) -> Dispatch {
        let w = &self.a.water;
        let t = &self.t;
        let unit = 1000. / 12.;
        let fresh = w.renewable_km3 * e.river_inflow * unit;
        let eco = fresh.min(t.environment_km3 * unit);
        let municipal = w.municipal_km3 * y.population_ratio;
        let process_need = w.industry_km3 * unit + self.district[y.t].district_freshwater_m3 / 12e6;
        let fixed = (municipal + w.industry_km3 - w.reuse_km3).max(0.);
        let swing = fill((t.abstraction_cap_km3 - fixed).max(0.), w.agriculture_km3);
        let (generation, per_mw) = self.generation(e, y.t, y.oil_volume);
        let inherited = e.initial_grid_mw * (1. - e.depreciation).powi(y.t as i32);
        let additional = (y.grid_mw - inherited).max(0.) * per_mw;
        let imports = self.a.energy.imports_2023_twh * unit;
        let loss = (generation + imports) * t.grid_loss;
        let grid = generation + imports - loss;
        let offpeak = grid.min(t.offpeak_gwh_y / 12.);
        let mut months = [Month::default(); 12];
        let (mut uptime, mut power, mut water, mut essential, mut local) =
            (0., 0., 0., 1_f64, 1_f64);
        for (i, m) in months.iter_mut().enumerate() {
            let h = self.heat[i];
            let farm = w.agriculture_km3 * (0.8 + 0.2 * h);
            let schedule = (t.abstraction_cap_km3 + swing * (farm - w.agriculture_km3)) * unit;
            let demand = (municipal + farm) * unit + process_need;
            let reuse = w.reuse_km3 * unit;
            let available = (fresh - eco).min(schedule) + reuse;
            let served = available.min(demand);
            let withdrawal = (served - reuse).max(0.);
            let municipal_short = (municipal * unit - served).max(0.);
            let remaining = (served - municipal * unit).max(0.);
            let process = process_need.min(remaining);
            let wet = fill(process, process_need);
            let load = self.demand(e, y, h);
            let first = load.min(grid - offpeak + additional);
            let reserved = load * t.essential_fraction
                + self.district[y.t].city_records_host_kwh / 12e6 * (1. - t.essential_fraction);
            let short = (reserved - first).max(0.);
            let shift = (offpeak * e.flexible_power)
                .min((load - first - short).max(0.))
                .min((first - reserved).max(0.));
            *m = Month {
                year: 2027 + y.t as u32,
                month: i as u32 + 1,
                installed_plant_m: y.installed_bn * unit,
                generation_gwh: generation,
                power_imports_gwh: imports,
                network_loss_gwh: loss,
                commissioned_gwh: additional,
                initial_load_gwh: load,
                initial_served_gwh: first,
                essential_short_gwh: short,
                reserved_gwh: reserved.min(first),
                offpeak_gwh: offpeak,
                shifted_gwh: shift,
                shift_invoice_m: shift * t.grid_usd_kwh,
                served_gwh: first + shift,
                unserved_gwh: (load - first - shift).max(0.),
                curtailed_gwh: (grid + additional - first - shift).max(0.),
                fresh_mm3: fresh,
                eco_mm3: eco,
                eco_gap_mm3: t.environment_km3 * unit - eco,
                water_schedule_mm3: schedule,
                withdrawn_mm3: withdrawal,
                reused_mm3: reuse,
                spill_mm3: fresh - eco - withdrawal,
                returns_mm3: served * t.return_share,
                consumed_mm3: served * (1. - t.return_share),
                municipal_need_mm3: municipal * unit,
                municipal_short_mm3: municipal_short,
                process_need_mm3: process_need,
                process_short_mm3: process_need - process,
                process_water_ratio: wet,
                farm_need_mm3: farm * unit,
                farm_mm3: remaining - process,
                ..Default::default()
            };
            water += wet / 12.;
            uptime += wet.min(fill(first, load)) / 12.;
            power += (first + shift) / load / 12.;
            essential = essential.min(fill(first, reserved));
            local = local.min(fill(served, municipal * unit));
        }
        let mut capacity_bn = 0.;
        for m in &mut months {
            m.uptime = uptime;
            let gap = (m.process_water_ratio
                - uptime.max(m.initial_served_gwh / m.initial_load_gwh))
            .max(0.);
            m.shifted_capacity_m =
                m.installed_plant_m * gap.min(m.shifted_gwh / m.initial_load_gwh);
            capacity_bn += m.capacity() / 1e3;
        }
        Dispatch {
            months,
            power,
            water,
            essential,
            municipal: local,
            uptime,
            capacity_bn,
        }
    }
}

pub fn audit(b: &Ledger) -> Result<()> {
    ensure!(
        b.months.len() == b.utilities.len(),
        "missing monthly dispatch"
    );
    let eq = |a: f64, b: f64| (a - b).abs() < 1e-6 + 1e-12 * b.abs();
    for (m, u) in b.months.iter().zip(&b.utilities) {
        ensure!(
            (m.year, m.month) == (u.year, u.month)
                && eq(u.capacity(), m.domestic_capacity_m)
                && eq(u.initial_load_gwh, u.served_gwh + u.unserved_gwh)
                && eq(u.initial_served_gwh + u.shifted_gwh, u.served_gwh)
                && eq(
                    u.generation_gwh + u.power_imports_gwh + u.commissioned_gwh,
                    u.network_loss_gwh
                        + u.served_gwh
                        + u.curtailed_gwh
                        + u.task_surplus_gwh
                        + u.care_grid_gwh
                )
                && eq(
                    u.fresh_mm3 + u.reused_mm3,
                    u.eco_mm3 + u.spill_mm3 + u.returns_mm3 + u.consumed_mm3
                )
                && eq(
                    u.withdrawn_mm3 + u.reused_mm3,
                    u.municipal_need_mm3 - u.municipal_short_mm3 + u.process_need_mm3
                        - u.process_short_mm3
                        + u.farm_mm3
                        + u.task_water_mm3
                )
                && u.withdrawn_mm3 <= u.water_schedule_mm3 + 1e-6
                && u.farm_mm3 <= u.farm_need_mm3 + 1e-6
                && u.spill_mm3 >= -1e-6
                && eq(m.task_gwh, u.task_gwh)
                && eq(m.task_water_mm3, u.task_water_mm3)
                && eq(m.shift_invoice_m, u.shift_invoice_m)
                && eq(m.care_grid_gwh, u.care_grid_gwh)
                && u.task_gwh - u.task_surplus_gwh <= u.served_gwh - u.reserved_gwh + 1e-6
                && u.farm_mm3 >= -1e-6
                && u.curtailed_gwh >= -1e-6
                && u.shifted_gwh >= 0.
                && u.capacity() <= u.installed_plant_m + 1e-6,
            "utility reconciliation failed at {}-{}",
            u.year,
            u.month
        );
    }
    Ok(())
}
