//! National orders for city rail, computing and material recovery. All
//! service bids settle in the existing public and industrial accounts.
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Plan {
    pub city_rail: bool,
    pub extension_scale: f64,
    pub rail_weight: f64,
    pub pue: f64,
    pub resin_share: f64,
    pub local_service_tools: bool,
    pub travel: Travel,
}
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, Default)]
#[serde(default, deny_unknown_fields)]
pub struct Travel {
    pub load: f64,
    pub trip_km: f64,
    pub road_share: f64,
    pub facility_share: f64,
    pub fare_usd: f64,
    pub road_cost_usd: Option<f64>,
    pub road_minutes: Option<f64>,
    pub rail_minutes: Option<f64>,
    pub road_injuries_per_million: Option<f64>,
    pub rail_injuries_per_million: Option<f64>,
}
impl Default for Plan {
    fn default() -> Self {
        Self {
            city_rail: false,
            extension_scale: 1.,
            rail_weight: 1.,
            pue: 1.35,
            resin_share: 0.,
            local_service_tools: true,
            travel: Travel {
                trip_km: 10.,
                fare_usd: 0.25,
                ..Default::default()
            },
        }
    }
}
impl Plan {
    pub fn validate(&self) -> Result<()> {
        let t = &self.travel;
        ensure!(
            [self.resin_share, t.load, t.road_share, t.facility_share]
                .iter()
                .all(|x| (0. ..=1.).contains(x))
                && self.extension_scale > 0.
                && self.extension_scale.is_finite()
                && self.pue >= 1.
                && self.pue.is_finite()
                && self.rail_weight >= 0.
                && self.rail_weight.is_finite()
                && t.trip_km > 0.
                && t.trip_km.is_finite()
                && t.fare_usd >= 0.
                && t.fare_usd.is_finite()
                && [
                    t.road_cost_usd,
                    t.road_minutes,
                    t.rail_minutes,
                    t.road_injuries_per_million,
                    t.rail_injuries_per_million
                ]
                .into_iter()
                .flatten()
                .all(|n| n >= 0. && n.is_finite()),
            "invalid rail, computing or material recovery inputs"
        );
        Ok(())
    }
}
#[derive(Deserialize)]
struct Outline {
    km: f64,
    lines: usize,
    stations: usize,
    trains: usize,
    annual_train_km: f64,
    installed_usd: f64,
}
#[derive(Deserialize)]
struct City {
    id: u32,
    name: String,
    area: f64,
    lat: f64,
    lon: f64,
    population: [Option<u32>; 24],
    outline: Option<Outline>,
}
#[derive(Deserialize)]
pub struct Resin {
    pet_feed_t_y: f64,
    hdpe_feed_t_y: f64,
    resin_quality: std::collections::BTreeMap<String, f64>,
    #[serde(rename = "yield")]
    process_yield: f64,
    pub process_usd_t: f64,
    pub recovery_kwh_t: f64,
    pub recovery_water_m3_t: f64,
}
struct Route {
    city: City,
    km: f64,
    ends: Vec<f64>,
}
pub struct Layout {
    routes: Vec<Route>,
    ends: Vec<f64>,
    pub km: f64,
    pub resin: Resin,
}
impl Layout {
    pub fn read(root: &Path, p: &Plan) -> Result<Self> {
        let resin: Resin =
            serde_json::from_slice(&crate::data::read(root.join("technology.json"))?)?;
        ensure!(
            resin.pet_feed_t_y + resin.hdpe_feed_t_y > 0.
                && ["pet", "hdpe"].iter().all(|&k| resin
                    .resin_quality
                    .get(k)
                    .is_some_and(|q| (0. ..=1.).contains(q)))
                && (0. ..=1.).contains(&resin.process_yield),
            "invalid EcoCollect quality terms"
        );
        let cities: Vec<City> = serde_json::from_str(include_str!("cities.json"))?;
        let mut ratios: Vec<f64> = cities
            .iter()
            .filter_map(|c| c.outline.as_ref().map(|o| o.km / c.area.sqrt()))
            .collect();
        ratios.sort_by(f64::total_cmp);
        let density = (ratios[8] + ratios[9]) / 2.;
        let mut routes = vec![];
        let mut jobs = vec![];
        for (i, c) in cities.into_iter().enumerate() {
            let (km, n) = c
                .outline
                .as_ref()
                .map_or((density * c.area.sqrt() * p.extension_scale, 1), |o| {
                    (o.km, o.lines)
                });
            let reach = c.population[23].context("missing projected city population")? as f64 / km;
            // Offer one line per city before second lines. Within each round
            // take earlier urban entries, then more projected people per km.
            for line in 0..n {
                jobs.push((
                    line,
                    c.population.iter().position(Option::is_some),
                    reach,
                    i,
                    km / n as f64,
                ));
            }
            routes.push(Route {
                city: c,
                km,
                ends: vec![],
            });
        }
        jobs.sort_by(|a, b| {
            a.0.cmp(&b.0)
                .then(a.1.cmp(&b.1))
                .then(b.2.total_cmp(&a.2))
                .then(a.3.cmp(&b.3))
        });
        let mut km = 0.;
        let mut ends = vec![];
        for (_, _, _, i, part) in jobs {
            km += part;
            routes[i].ends.push(km);
            ends.push(km);
        }
        ensure!(km.is_finite(), "invalid city route length");
        Ok(Self {
            routes,
            ends,
            km,
            resin,
        })
    }
    pub fn active(&self, commissioned: f64) -> f64 {
        let n = self.ends.partition_point(|&x| x <= commissioned + 1e-8);
        if n == 0 {
            0.
        } else {
            self.ends[n - 1].min(commissioned)
        }
    }
}

#[derive(Serialize)]
pub struct CityYear {
    pub year: u32,
    pub code: u32,
    pub name: String,
    pub latitude: f64,
    pub longitude: f64,
    pub un_population: Option<u32>,
    pub outline: bool,
    pub planned_km: f64,
    pub lines: usize,
    pub reference_stations: Option<usize>,
    pub reference_trainsets: Option<usize>,
    pub reference_train_km: Option<f64>,
    pub reference_installed_usd: Option<f64>,
    pub open_lines: usize,
    pub open_km: f64,
    pub offered_m_km: f64,
}
#[derive(Serialize, Default)]
pub struct Year {
    pub year: u32,
    pub proposed_km: f64,
    pub funded_km: f64,
    pub commissioned_km: f64,
    pub active_km: f64,
    pub cities: usize,
    pub cities_complete: usize,
    pub urban_m_km: f64,
    pub intercity_m_km: f64,
    pub rail_cost_m: f64,
    pub rail_power_gwh: f64,
    pub rail_local_m: f64,
    pub rail_imports_m: f64,
    pub works_fx_m: f64,
    pub trips_m: f64,
    pub shifted_m: f64,
    pub facility_trips_m: f64,
    pub net_travel_m: Option<f64>,
    pub time_saved_m_h: Option<f64>,
    pub injuries_avoided: Option<f64>,
    pub machines_m: f64,
    pub finished_m: f64,
    pub components_m: f64,
    pub machines_fx_m: f64,
    pub avoided_m: f64,
    pub cumulative_avoided_m: f64,
    pub ai_capital_m: f64,
    pub ai_fx_m: f64,
    pub robot_capital_m: f64,
    pub robot_fx_m: f64,
    pub system_finished_m: f64,
    pub system_parts_m: f64,
    pub support_fx_m: f64,
    pub local_repair_m: f64,
    pub compute_gwh: f64,
    pub drive_gwh: f64,
    pub cooling_mm3: f64,
    pub digital_hubs: f64,
    pub digital_cost_m: f64,
    pub digital_imports_m: f64,
    pub sanitation_districts: f64,
    pub circular_cost_m: f64,
    pub circular_imports_m: f64,
    pub collected_t: f64,
    pub processed_t: f64,
    pub qualified_t: f64,
    pub rejected_t: f64,
    pub processing_m: f64,
    pub washing_mm3: f64,
    pub processing_gwh: f64,
    pub repairs: f64,
    pub trades: u32,
}
pub struct Report {
    pub years: Vec<Year>,
    pub cities: Vec<CityYear>,
}

pub fn report(b: &crate::engine::Ledger, c: &crate::engine::Country) -> Result<Report> {
    let e = &c.grid.economy;
    let layout = &c.inputs.layout;
    let p = &e.networks;
    let t = &p.travel;
    let mut cities = vec![];
    let mut years = vec![];
    let mut cumulative = 0.;
    let mut funded = 0.;
    let resin = &layout.resin;
    let pet = resin.pet_feed_t_y / (resin.pet_feed_t_y + resin.hdpe_feed_t_y);
    let recover = (pet * resin.resin_quality["pet"] + (1. - pet) * resin.resin_quality["hdpe"])
        * resin.process_yield;
    for (i, y) in b.years.iter().enumerate() {
        let year = y.year;
        let works = |name: &str| {
            b.works
                .iter()
                .find(|r| r.year == year && r.id == name)
                .context("missing shared works")
        };
        let urban = works("transit")?;
        funded += urban.starts;
        let mut row = Year {
            year,
            proposed_km: layout.km,
            commissioned_km: urban.operational,
            funded_km: funded,
            active_km: if p.city_rail {
                layout.active(urban.operational)
            } else {
                urban.operational
            },
            works_fx_m: 1000. * (urban.capital_fx_bn + works("rail")?.capital_fx_bn),
            digital_hubs: works("digital")?.operational,
            sanitation_districts: works("sanitation")?.operational,
            trades: b.gateway_skills.iter().filter(|r| r.year == year).count() as u32,
            ..Default::default()
        };
        for a in b.public_services.iter().filter(|a| a.year == year) {
            match a.family.as_str() {
                "public_transport" => {
                    let mode = e
                        .transit
                        .iter()
                        .find(|z| a.activity.strip_prefix("transit_") == Some(z.id.as_str()))
                        .context("missing vehicle")?;
                    match mode.network {
                        crate::services::Network::Road => continue,
                        crate::services::Network::UrbanRail => row.urban_m_km += a.delivered / 1e6,
                        crate::services::Network::IntercityRail => {
                            row.intercity_m_km += a.delivered / 1e6
                        }
                    }
                    row.rail_cost_m += a.cost_m;
                    row.rail_power_gwh += a.power_gwh;
                    row.rail_local_m += a.tool_local_m;
                    row.rail_imports_m += a.imports_m;
                }
                "digital" => {
                    row.digital_cost_m += a.cost_m;
                    row.digital_imports_m += a.imports_m;
                }
                "circular" => {
                    row.circular_cost_m += a.cost_m;
                    row.circular_imports_m += a.imports_m;
                    if a.activity == "circular_collection" {
                        row.collected_t = a.delivered * 0.01;
                    }
                    if a.activity == "circular_repair" {
                        row.repairs = a.delivered;
                    }
                }
                _ => {}
            }
        }
        row.processed_t = row.collected_t * p.resin_share;
        row.qualified_t = row.processed_t * recover;
        row.rejected_t = row.processed_t - row.qualified_t;
        row.processing_m = row.processed_t * resin.process_usd_t / 1e6;
        row.washing_mm3 = row.processed_t * resin.recovery_water_m3_t / 1e6;
        row.processing_gwh = row.processed_t * resin.recovery_kwh_t / 1e6;
        let mut allocated = 0.;
        for r in &layout.routes {
            let n = if p.city_rail {
                r.ends.partition_point(|&k| k <= urban.operational + 1e-8)
            } else {
                0
            };
            let open = r.km * n as f64 / r.ends.len() as f64;
            let offered = if row.active_km > 0. {
                row.urban_m_km * open / row.active_km
            } else {
                0.
            };
            allocated += offered;
            if offered > 0. {
                row.cities += 1;
                if n == r.ends.len() {
                    row.cities_complete += 1
                }
            }
            let city = &r.city;
            let outline = city.outline.as_ref();
            cities.push(CityYear {
                year,
                code: city.id,
                name: city.name.clone(),
                latitude: city.lat,
                longitude: city.lon,
                un_population: city.population[i],
                outline: outline.is_some(),
                planned_km: r.km,
                lines: r.ends.len(),
                reference_stations: outline.map(|o| o.stations),
                reference_trainsets: outline.map(|o| o.trains),
                reference_train_km: outline.map(|o| o.annual_train_km),
                reference_installed_usd: outline.map(|o| o.installed_usd),
                open_lines: n,
                open_km: open,
                offered_m_km: offered,
            })
        }
        ensure!(
            !p.city_rail || (allocated - row.urban_m_km).abs() < 1e-6 + 1e-10 * allocated,
            "urban service overlap"
        );
        // The same number of comparable trips in both alternatives. Other rail
        // trips may represent new access and still incur fares and exposure.
        row.trips_m = row.urban_m_km * t.load / t.trip_km;
        row.shifted_m = row.trips_m * t.road_share;
        row.facility_trips_m = row.trips_m * t.facility_share;
        row.net_travel_m = t
            .road_cost_usd
            .map(|cost| cost * row.shifted_m - t.fare_usd * row.trips_m);
        row.time_saved_m_h = t
            .road_minutes
            .zip(t.rail_minutes)
            .map(|(road, rail)| row.shifted_m * (road - rail) / 60.);
        row.injuries_avoided = t
            .road_injuries_per_million
            .zip(t.rail_injuries_per_million)
            .map(|(road, rail)| row.shifted_m * road - row.trips_m * rail);
        row.machines_m = 1000. * y.source_machines_orders_bn;
        row.finished_m = (row.machines_m - 1000. * y.source_machines_bn).max(0.);
        row.components_m =
            1000. * y.source_machines_bn * (e.tool_raw_share + e.tool_advanced_share);
        row.machines_fx_m = row.finished_m + row.components_m;
        row.avoided_m = row.machines_m - row.machines_fx_m;
        cumulative += row.avoided_m;
        row.cumulative_avoided_m = cumulative;
        for a in b.automation.iter().filter(|a| a.year == year) {
            if a.family == "ai" {
                row.ai_capital_m += a.capital_m;
                row.ai_fx_m += a.system_fx_m
            } else {
                row.robot_capital_m += a.capital_m;
                row.robot_fx_m += a.system_fx_m
            }
            row.compute_gwh += a.facility_gwh;
            row.drive_gwh += a.gwh - a.facility_gwh;
            row.cooling_mm3 += a.mm3;
            row.system_finished_m += a.finished_import_m;
            row.system_parts_m += a.parts_import_m;
            row.support_fx_m += a.service_fx_m;
            row.local_repair_m += a.repair_local_m;
        }
        ensure!(
            (row.ai_fx_m + row.robot_fx_m - row.system_finished_m - row.system_parts_m).abs()
                < 1e-6
                && row.qualified_t <= row.processed_t
                && row.processed_t <= row.collected_t
                && row.drive_gwh >= -1e-7
                && row.avoided_m >= -1e-6
                && [
                    row.trips_m,
                    row.net_travel_m.unwrap_or_default(),
                    row.time_saved_m_h.unwrap_or_default(),
                    row.injuries_avoided.unwrap_or_default()
                ]
                .iter()
                .all(|v| v.is_finite()),
            "network reconciliation failed in {year}"
        );
        years.push(row);
    }
    Ok(Report { years, cities })
}
