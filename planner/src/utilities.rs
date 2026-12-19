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
    unallocated_city_usd: f64,
    pub city_records_host_cost_usd: f64,
    pub citywide_collected_t: f64,
    pub citywide_recovered_output_t: f64,
    pub citywide_disposed_t: f64,
    pub process_loss_t: f64,
    replacement_district_public_cash_usd: f64,
    year: u32,
    city_records_host_kwh: f64,
    district_freshwater_m3: f64,
}
pub struct System {
    pub stations: crate::power::Terms,
    pub district: Vec<District>,
    a: Resources,
    t: Technology,
    oil_share: f64,
    pub heat: [f64; 12],
}
#[derive(Default, Debug)]
pub struct Effects {
    pub gas: f64,
    pub loss_cut: f64,
    pub solar: f64,
    pub savings: f64,
    pub wash: f64,
    pub leaks: f64,
    pub reuse: f64,
    pub farm: f64,
    pub process: [f64; 12],
    pub reserved: [f64; 12],
    pub desal: [f64; 12],
    pub brine: [f64; 12],
    pub pipe_loss: [f64; 12],
    pub intake: [f64; 12],
    pub desal_gwh: [f64; 12],
}
pub struct Year {
    pub t: usize,
    pub population_ratio: f64,
    pub oil_volume: f64,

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
    pub programme_solar_gwh: f64,
    pub programme_process_gwh: f64,
    pub water_authorised_mm3: f64,
    pub programme_gas_gwh: f64,
    pub programme_desal_mm3: f64,
    pub power_imports_gwh: f64,
    pub network_loss_gwh: f64,
    pub commissioned_gwh: f64,
    pub initial_load_gwh: f64,
    pub initial_served_gwh: f64,
    pub essential_short_gwh: f64,
    pub essential_gwh: f64,
    pub water_stress: f64,
    pub host_gwh: f64,
    pub avoided_gwh: f64,
    pub initial_curtailment_gwh: f64,
    pub flexible_offer_gwh: f64,
    pub reserved_gwh: f64,
    pub offpeak_gwh: f64,
    pub task_room_gwh: f64,
    pub task_room_mm3: f64,
    pub build_gwh: f64,
    pub build_mm3: f64,
    pub build_surplus_gwh: f64,
    pub cooling_mm3: f64,
    pub task_gwh: f64,
    pub task_surplus_gwh: f64,
    pub task_water_mm3: f64,
    pub care_grid_gwh: f64,
    pub shop_gwh: f64,
    pub shop_surplus_gwh: f64,
    pub shop_mm3: f64,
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
    pub fn care_spare(&self) -> f64 {
        (self.curtailed_gwh - (self.offpeak_gwh - self.shifted_gwh - self.task_surplus_gwh).max(0.))
            .max(0.)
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
    pub power_room: f64,
    pub water_room: f64,
}
impl Dispatch {
    pub fn connect(&mut self, a: &crate::power::Account) {
        let net = a.supply_gwh / 12.;
        let share = if self.water_room > 0. {
            a.cooling_mm3 / self.water_room
        } else {
            0.
        };
        self.essential = 1.;
        for m in &mut self.months {
            let used = net.min((m.initial_load_gwh - m.initial_served_gwh).max(0.));
            let priority = used.min(m.essential_short_gwh);
            m.commissioned_gwh = net;
            m.initial_served_gwh += used;
            m.curtailed_gwh += net - used;
            m.reserved_gwh += priority;
            m.essential_short_gwh -= priority;
            self.essential = self
                .essential
                .min(fill(m.reserved_gwh, m.essential_short_gwh + m.reserved_gwh));
            self.power_room += net - priority;
            m.task_room_gwh += net - priority;
            m.cooling_mm3 = m.task_room_mm3 * share;
        }
    }
    /// Project the metered peak to the earliest possible opening date.
    /// Count current task demand once and exclude off-peak surplus from firm supply.
    pub fn target(&self, growth: f64) -> f64 {
        12. * self
            .months
            .iter()
            .map(|m| {
                let spare = (m.curtailed_gwh + m.shifted_gwh
                    - (m.offpeak_gwh - m.task_surplus_gwh).max(0.))
                .max(0.);
                m.initial_load_gwh * growth + m.task_surplus_gwh - m.initial_served_gwh - spare
                    + m.commissioned_gwh
            })
            .fold(0., f64::max)
    }
    pub fn build_room(&self, care: &[f64; 12]) -> (f64, f64) {
        self.months
            .iter()
            .zip(care)
            .fold((0., 0.), |(p, w), (m, c)| {
                (
                    p + (m.task_room_gwh - m.task_gwh - m.shifted_gwh - c - m.shop_gwh).max(0.),
                    w + (m.task_room_mm3 - m.task_water_mm3 - m.shop_mm3).max(0.),
                )
            })
    }
    /// Meter annual task orders across the months that can actually run them.
    /// A month without water does not close the rest of the year. These are
    /// separate resource bills, allocated on the national study's two profiles.
    pub fn operate(&mut self, system: &System, e: &Economy, energy: f64, water: f64) {
        let power_share = if self.power_room > 0. {
            energy / self.power_room
        } else {
            0.
        };
        let water_share = if self.water_room > 0. {
            water / self.water_room
        } else {
            0.
        };
        let mut uptime = 0.;
        self.power = 0.;
        for m in &mut self.months {
            m.task_gwh = m.task_room_gwh * power_share;
            m.task_surplus_gwh = m.curtailed_gwh.min(m.task_gwh);
            m.curtailed_gwh -= m.task_surplus_gwh;
            let displaced = m.task_gwh - m.task_surplus_gwh;
            m.initial_served_gwh -= displaced;
            m.task_water_mm3 = m.task_room_mm3 * water_share + m.cooling_mm3;
            m.spill_mm3 -= m.task_water_mm3;
            m.withdrawn_mm3 += m.task_water_mm3;
            m.consumed_mm3 += m.task_water_mm3;
            uptime += m
                .process_water_ratio
                .min(fill(m.initial_served_gwh, m.initial_load_gwh))
                / 12.;
            let window = (m.offpeak_gwh - m.task_surplus_gwh)
                .max(0.)
                .min(m.curtailed_gwh);
            m.initial_curtailment_gwh = m.curtailed_gwh;
            m.flexible_offer_gwh = window * e.flexible_power;
            let shift = m
                .flexible_offer_gwh
                .min(
                    (m.initial_load_gwh - m.initial_served_gwh - m.essential_short_gwh - displaced)
                        .max(0.),
                )
                .min((m.task_room_gwh - m.task_gwh).max(0.));
            m.shifted_gwh = shift;
            m.shift_invoice_m = shift * system.t.grid_usd_kwh;
            m.served_gwh = m.initial_served_gwh + shift;
            m.unserved_gwh = (m.initial_load_gwh - m.served_gwh).max(0.);
            m.curtailed_gwh -= shift;
            self.power += m.served_gwh / m.initial_load_gwh / 12.;
        }
        self.uptime = uptime;
        self.capacity_bn = 0.;
        for m in &mut self.months {
            m.uptime = uptime;
            let gap = (m.process_water_ratio
                - uptime.max(m.initial_served_gwh / m.initial_load_gwh))
            .max(0.);
            m.shifted_capacity_m =
                m.installed_plant_m * gap.min(m.shifted_gwh / m.initial_load_gwh);
            self.capacity_bn += m.capacity() / 1e3;
        }
    }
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
                        && [
                            d.citywide_collected_t,
                            d.citywide_recovered_output_t,
                            d.citywide_disposed_t,
                            d.process_loss_t
                        ]
                        .iter()
                        .all(|v| *v >= 0.)
                        && (d.citywide_collected_t
                            - d.citywide_recovered_output_t
                            - d.citywide_disposed_t
                            - d.process_loss_t)
                            .abs()
                            < 1e-6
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
            stations: crate::power::Terms::read(root)?,
            a,
            t,
            district,
            oil_share,
            heat,
        })
    }
    fn generation(&self, t: usize, oil: f64) -> f64 {
        let supply = (self.a.energy.federal_2023_twh + self.t.kri_twh) * 1000. / 12.;
        supply * (1. + self.t.grid_growth).powi(t as i32) * (1. - self.oil_share * (1. - oil))
    }
    fn demand(&self, e: &Economy, y: &Year, heat: f64) -> f64 {
        self.t.load_twh_y * 1000. / 12.
            * (y.population_ratio * (0.72 + 0.28 * heat * e.cooling_demand) + y.new_load)
            + self.district[y.t.min(crate::engine::YEARS - 1)].city_records_host_kwh / 12e6
    }
    pub fn city_cash_m(&self, t: usize) -> f64 {
        let x = &self.district[t];
        (x.unallocated_city_usd
            + x.city_records_host_cost_usd
            + x.replacement_district_public_cash_usd)
            / 1e6
    }
    pub fn water_growth(&self, change: f64) -> f64 {
        self.a.water.municipal_km3 * 1000. * change
    }
    pub fn dispatch(&self, e: &Economy, y: &Year) -> Dispatch {
        self.supply(e, y, &Effects::default())
    }
    pub fn supply(&self, e: &Economy, y: &Year, x: &Effects) -> Dispatch {
        let w = &self.a.water;
        let t = &self.t;
        let unit = 1000. / 12.;
        let fresh = w.renewable_km3 * e.river_inflow * unit;
        let eco = fresh.min(t.environment_km3 * unit);
        let municipal = w.municipal_km3 * y.population_ratio;
        let process_need = w.industry_km3 * unit + self.district[y.t].district_freshwater_m3 / 12e6;
        let fixed = (municipal + w.industry_km3 - w.reuse_km3).max(0.);
        let swing = fill((t.abstraction_cap_km3 - fixed).max(0.), w.agriculture_km3);
        let generation = self.generation(y.t, y.oil_volume) + x.gas / 12.;
        let imports = self.a.energy.imports_2023_twh * unit;
        let loss = (generation + imports) * (t.grid_loss - x.loss_cut).max(0.);
        let grid = generation + imports - loss;
        let municipal = (municipal - x.leaks / 1000.).max(0.);
        let process_need = process_need + x.wash / 12.;
        let mut months = [Month::default(); 12];
        let (mut power_room, mut water_room, mut water, mut essential, mut local) =
            (0., 0., 0., 1_f64, 1_f64);
        for (i, m) in months.iter_mut().enumerate() {
            let h = self.heat[i];
            let farm = w.agriculture_km3 * (0.8 + 0.2 * h);
            let solar = x.solar * (0.8 + 0.2 * h) / 12.;
            let grid = grid + solar;
            let offpeak = grid.min(t.offpeak_gwh_y / 12.);
            let schedule = (t.abstraction_cap_km3 + swing * (farm - w.agriculture_km3)) * unit;
            let farm = (farm - x.farm * (0.8 + 0.2 * h) / 1000.).max(0.);
            let demand = (municipal + farm) * unit + process_need;
            let reuse = w.reuse_km3 * unit + x.reuse / 12. + x.desal[i];
            let available = (fresh - eco).min(schedule) + reuse;
            let served = available.min(demand);
            let withdrawal = (served - reuse).max(0.);
            let municipal_short = (municipal * unit - served).max(0.);
            let remaining = (served - municipal * unit).max(0.);
            let process = process_need.min(remaining);
            let wet = fill(process, process_need);
            let baseline = self.demand(e, y, h);
            let load = baseline + x.process[i] - x.savings * h / 12.;
            let first = load.min(grid - offpeak);
            let essential_load = baseline * t.essential_fraction
                + self.district[y.t].city_records_host_kwh / 12e6 * (1. - t.essential_fraction);
            let short = (essential_load - first).max(0.);
            let reserved = essential_load + x.reserved[i];
            let curtailed = (grid - first).max(0.);
            let task_room_gwh = (first - reserved).max(0.) + curtailed;
            let task_room_mm3 = (fresh - eco - withdrawal)
                .min(schedule - withdrawal)
                .max(0.);
            power_room += task_room_gwh;
            water_room += task_room_mm3;
            *m = Month {
                task_room_gwh,
                task_room_mm3,
                year: 2027 + y.t as u32,
                month: i as u32 + 1,
                installed_plant_m: y.installed_bn * unit,
                // Track distributed solar separately from incumbent plant.
                generation_gwh: generation,
                programme_solar_gwh: solar,
                programme_process_gwh: x.process[i],
                water_authorised_mm3: t.abstraction_cap_km3 * 1000.,
                programme_gas_gwh: x.gas / 12.,
                power_imports_gwh: imports,
                network_loss_gwh: loss,

                initial_load_gwh: load,
                initial_served_gwh: first,
                essential_short_gwh: short,
                reserved_gwh: reserved.min(first),
                essential_gwh: essential_load,
                water_stress: (demand - reuse) / (fresh - eco).min(schedule).max(1e-9),
                host_gwh: self.district[y.t].city_records_host_kwh / 12e6,
                avoided_gwh: x.savings * h / 12.,
                offpeak_gwh: offpeak,
                curtailed_gwh: curtailed,
                fresh_mm3: fresh,
                eco_mm3: eco,
                eco_gap_mm3: t.environment_km3 * unit - eco,
                water_schedule_mm3: schedule,
                withdrawn_mm3: withdrawal,
                reused_mm3: reuse.min(served) - x.desal[i].min(served),
                programme_desal_mm3: x.desal[i].min(served),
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
            essential = essential.min(fill(first, essential_load));
            local = local.min(fill(served, municipal * unit));
        }
        Dispatch {
            months,
            power: 0.,
            water,
            essential,
            municipal: local,
            uptime: 0.,
            capacity_bn: 0.,
            power_room,
            water_room,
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
                && eq(u.capacity(), m.domestic_capacity_m + m.unstaffed_capacity_m)
                && eq(u.initial_load_gwh, u.served_gwh + u.unserved_gwh)
                && eq(u.initial_served_gwh + u.shifted_gwh, u.served_gwh)
                && eq(
                    u.generation_gwh
                        + u.programme_solar_gwh
                        + u.power_imports_gwh
                        + u.commissioned_gwh,
                    u.network_loss_gwh
                        + u.served_gwh
                        + u.curtailed_gwh
                        + u.shop_surplus_gwh
                        + u.build_surplus_gwh
                        + u.task_gwh
                        + u.care_grid_gwh
                )
                && eq(
                    u.fresh_mm3 + u.reused_mm3 + u.programme_desal_mm3,
                    u.eco_mm3 + u.spill_mm3 + u.returns_mm3 + u.consumed_mm3
                )
                && eq(
                    u.withdrawn_mm3 + u.reused_mm3 + u.programme_desal_mm3,
                    u.municipal_need_mm3 - u.municipal_short_mm3 + u.process_need_mm3
                        - u.process_short_mm3
                        + u.farm_mm3
                        + u.shop_mm3
                        + u.task_water_mm3
                )
                && u.withdrawn_mm3 <= u.water_schedule_mm3 + 1e-6
                && u.farm_mm3 <= u.farm_need_mm3 + 1e-6
                && u.spill_mm3 >= -1e-6
                && eq(m.task_build_gwh, u.build_gwh)
                && eq(m.task_gwh, u.task_gwh)
                && eq(m.task_water_mm3, u.task_water_mm3)
                && eq(m.shift_invoice_m, u.shift_invoice_m)
                && eq(m.care_grid_gwh, u.care_grid_gwh)
                && u.task_gwh <= u.task_room_gwh + 1e-6
                && eq(m.shop_water_mm3, u.shop_mm3)
                && m.dedicated_water_mm3 <= u.farm_mm3 + 1e-6
                && eq(m.shop_power_gwh, u.shop_gwh)
                && u.shop_surplus_gwh <= u.shop_gwh + 1e-6
                && u.task_water_mm3 + u.shop_mm3 <= u.task_room_mm3 + 1e-6
                && u.task_surplus_gwh <= u.task_gwh + 1e-6
                && u.initial_served_gwh + 1e-6 >= u.reserved_gwh
                && u.spill_mm3 >= -1e-6
                && u.shifted_gwh + u.task_gwh + u.care_grid_gwh + u.shop_gwh + u.build_gwh
                    <= u.task_room_gwh + 1e-6
                && u.build_surplus_gwh <= u.build_gwh + 1e-6
                && u.shifted_gwh <= (u.offpeak_gwh - u.task_surplus_gwh).max(0.) + 1e-6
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
