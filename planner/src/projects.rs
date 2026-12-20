//! National programme of public installations, operators and renewals.
//! One vintage per funded line and year. USD m unless a unit is specified.
//! The integrated plan has no independent workshop, private-equity offer,
//! merchant credit. Optional grid finance settles delivered work. Household equipment
//! credit remains in the separate monthly industrial ledger.
use crate::{data, engine::Ledger, production::fill, utilities::Dispatch};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap as Map, path::Path};

const IDS: [&str; 13] = [
    "water", "desal", "crops", "roof", "repair", "solar", "grid", "gas", "college", "digital",
    "tourism", "care", "customs",
];
const N: usize = IDS.len();
const WATER: usize = 0;
const DESAL: usize = 1;
const CROPS: usize = 2;
const ROOF: usize = 3;
const REPAIR: usize = 4;
const SOLAR: usize = 5;
const GRID: usize = 6;
const GAS: usize = 7;
const COLLEGE: usize = 8;
const DIGITAL: usize = 9;
const TOURISM: usize = 10;
const CARE: usize = 11;
const CUSTOMS: usize = 12;
const INPUTS: [&str; 6] = [
    "technicians",
    "lab",
    "seats",
    "port",
    "credit",
    "available currency",
];
const ROOF_PATH: &str = "repaired insulated cool roof";
#[derive(Deserialize)]
struct Freight {
    road_usd_tkm: f64,
    rail_usd_tkm: f64,
    port_usd_t: f64,
    import_capacity_t: f64,
}
#[derive(Deserialize)]
struct Extensions {
    care_uptake: f64,
    female_share: f64,
    paid_care_pp: f64,
}
#[derive(Deserialize)]
struct Policy {
    extensions: Extensions,
    kri_local_revenue_m: f64,
    freight: Freight,
    training_share: f64,
    overlap_share: f64,
    protection_share: f64,
    technicians: f64,
    lab_hours: f64,
    apprentice_places: f64,
    qualified_rate: f64,
    public_tax: f64,
    reinvestment: f64,
    reserve_share: f64,
    credit_fraction: f64,
    credit_rate: f64,

    care_grant_usd: f64,
    legacy_jobs_m: f64,
    commissioning: f64,
    water_usd_m3: f64,
    vulnerability_weight: f64,
    visitor_peak_share: f64,
    peak_capacity_share: f64,
    resident_reservation: f64,
}
#[derive(Deserialize)]
struct Product {
    id: String,
    group: String,
    unit: String,
    skill: String,
    units_m: f64,
    life_y: u32,
    import_share: f64,
    build_jobs_m: f64,
    service_jobs_m: f64,
    lab_h_m: f64,
    training_y: u32,
    fee_share: f64,
    upkeep_share: f64,
    gwh_m: f64,
    water_m3_m: f64,
    mass_t_m: f64,
    recovery: f64,
}
#[derive(Deserialize)]
struct Tech {
    generator_share: f64,
    generator_usd_kwh: f64,
    grid_usd_kwh: f64,
    kri_twh: f64,
    priority: Map<String, f64>,
    takeback_usd_t: f64,
    recovery_kwh_t: f64,
    recovery_water_m3_t: f64,
    process_usd_t: f64,
    zones: Map<String, f64>,
    buildings: Map<String, f64>,
    dust_loss: f64,
    cooling_columns: Vec<String>,
    cooling: Map<String, Vec<f64>>,
    resin_quality: Map<String, f64>,
}
#[derive(Deserialize)]
struct Area {
    account: String,
    #[serde(skip)]
    vulnerability: f64,
    area: String,
    residents: f64,
    rural: f64,
    heat: String,
    road_km: f64,
    rail_share: f64,
    visitor_index: f64,
}
#[derive(Deserialize)]
struct Climate {
    area: String,
    cvi: f64,
}
#[derive(Deserialize)]
struct Digital {
    opens: u32,
    expiry: u32,
    foreign_share: f64,
    users_per_place: f64,
    annual_competitor_gain: f64,
}
#[derive(Deserialize)]
struct Water {
    availability: f64,
    loss: f64,
    kwh_m3: f64,
    recovery: f64,
    brine_limit_mm3: f64,
}
#[derive(Deserialize)]
struct Design {
    annual_budget_m: f64,
    service_reserve: f64,
    plans: Map<String, Map<String, f64>>,
    desal: Product,
    digital: Digital,
    water: Water,
    repair: Map<String, f64>,
}
struct Line {
    weights: Vec<f64>,
    product: Product,
    weight: f64,
    price: f64,
    freight: f64,
    disposal: f64,
    comfort: f64,
    priority: f64,
}
pub struct Catalogue {
    areas: Vec<Area>,
    pub energy_cost: f64,
    pub cereal_t: f64,
    lines: [Line; N],
    policy: Policy,
    digital: Digital,
    water: Water,
    repair: f64,
    grid_usd: f64,
    takeback: f64,
    recovery_kwh_t: f64,
    recovery_water_m3_t: f64,
    sorting_priority: f64,
    base_m: f64,
    generation_mwh: f64,
    share: f64,
}

impl Catalogue {
    /// The map reuses the regional accounts' installation weights. Key both
    /// sides by name so area and product order need not match the GIS files.
    #[cfg(any(target_arch = "wasm32", test))]
    pub fn area_weights(&self) -> Map<&str, Map<&str, f64>> {
        self.lines
            .iter()
            .map(|line| {
                let by_area = self
                    .areas
                    .iter()
                    .zip(&line.weights)
                    .map(|(area, &weight)| (area.area.as_str(), weight))
                    .collect();
                (line.product.id.as_str(), by_area)
            })
            .collect()
    }

    /// Paid places free some people's time for voluntary participation.
    /// Apply the participation assumption only to delivered places.
    pub fn installed_t(&self, row: &Application) -> f64 {
        let l = &self.lines[IDS.iter().position(|k| *k == row.id).unwrap()];
        row.delivered_m / l.price * l.product.mass_t_m
    }
    pub fn grants(&self, protection_m: f64) -> f64 {
        (protection_m * 0.2 * 1e6 / self.policy.care_grant_usd).floor()
    }
    pub fn participants(&self, places: f64, working_age: f64) -> f64 {
        let p = &self.policy.extensions;
        (places * p.care_uptake).min(working_age * p.female_share * p.paid_care_pp / 100.)
    }
    pub fn read(root: &Path) -> Result<Self> {
        let p: Policy = serde_json::from_slice(&data::read(root.join("policy.json"))?)?;
        let t: Tech = serde_json::from_slice(&data::read(root.join("technology.json"))?)?;
        let d: Design = serde_json::from_slice(&data::read(root.join("national_terms.json"))?)?;
        let a: serde_json::Value = serde_json::from_slice(&data::read(root.join("anchors.json"))?)?;
        ensure!(p.care_grant_usd > 0., "invalid care grant");
        let generation_mwh = (a["energy"]["federal_2023_twh"]
            .as_f64()
            .context("missing generation")?
            + t.kri_twh)
            * 1e6;
        let mut areas: Vec<Area> = data::load(root, "governorates")?;
        let climate: Vec<Climate> = data::load(root, "climate")?;
        for area in &mut areas {
            area.vulnerability = climate
                .iter()
                .filter(|c| c.area == area.area)
                .map(|c| c.cvi)
                .reduce(f64::max)
                .context("missing area vulnerability")?;
        }
        let mut products: Vec<Product> = data::load(root, "industry_inputs")?;
        products.push(d.desal);
        let weights = d
            .plans
            .get("integrated")
            .context("missing integrated programme")?;
        let sum = weights.values().sum::<f64>();
        let share = 1. - p.training_share - p.overlap_share - p.protection_share;
        ensure!(
            sum > 0.
                && share > 0.
                && areas.len() == 18
                && weights.keys().all(|k| IDS.contains(&k.as_str())),
            "invalid programme specification"
        );
        let mut lines = Vec::new();
        for (i, id) in IDS.iter().enumerate() {
            let j = products
                .iter()
                .position(|r| r.id == *id)
                .context("missing programme industry")?;
            let mut x = products.swap_remove(j);
            let f = &p.freight;
            let (mut total, mut transport, mut heat) = (0., 0., 0.);
            let mut distribution = Vec::with_capacity(areas.len());
            for r in &areas {
                let rural = r.rural / r.residents;
                let km = r.road_km
                    * ((1. - r.rail_share) * f.road_usd_tkm + r.rail_share * f.rail_usd_tkm);
                let zone = *t.zones.get(&r.heat).context("unknown climate zone")?;
                let mut scale = match x.group.as_str() {
                    "cooling" => zone * (1. - rural / 2.),
                    "food" => 0.2 + rural,
                    "storage" => 1. - rural / 3.,
                    _ => 1.,
                };
                if matches!(x.group.as_str(), "cooling" | "food") {
                    scale *= 1. + p.vulnerability_weight * r.vulnerability;
                }
                if i == TOURISM {
                    scale *= r.visitor_index;
                }
                let w = if i == DESAL {
                    f64::from(r.area == "Basra")
                } else {
                    r.residents * scale / (1. + (km + f.port_usd_t) / 200.)
                };
                distribution.push(w);
                total += w;
                transport += w * (km + f.port_usd_t);
                heat += w * zone;
            }
            let mut comfort = 0.;
            if i == ROOF {
                let roof: Map<_, _> = t
                    .cooling_columns
                    .iter()
                    .map(String::as_str)
                    .zip(t.cooling[ROOF_PATH].iter().copied())
                    .collect();
                let area = 1e6 / roof["usd_m2"];
                let factor =
                    t.zones["central"] * (1. - t.dust_loss) * t.buildings["home"] * heat / total;
                x.units_m = area;
                x.gwh_m = -area * roof["avoided_kwh_m2_y"] * factor / 1e6;
                x.water_m3_m = area * roof["wash_l_m2_y"] / 1000.;
                x.mass_t_m = area * roof["kg_m2"] / 1000.;
                x.life_y = roof["life_y"] as u32;
                x.recovery = roof["recovery"];
                x.import_share = roof["import_share"];
                x.upkeep_share = roof["annual_upkeep"];
                comfort = area * roof["comfort_h_y"] * factor;
            }
            ensure!(
                total > 0.
                    && x.life_y > 0
                    && x.units_m > 0.
                    && (0.0..=1.).contains(&x.import_share)
                    && !t.resin_quality.contains_key(*id),
                "invalid installation or unmodelled resin buyer for {id}"
            );
            let freight = x.mass_t_m * x.import_share * transport / total / 1e6;
            let disposal = x.mass_t_m * (t.takeback_usd_t + t.process_usd_t * x.recovery) / 1e6;
            lines.push(Line {
                weights: distribution.into_iter().map(|v| v / total).collect(),
                product: x,
                weight: weights.get(*id).copied().unwrap_or(0.) / sum,
                price: 1. + freight + disposal,
                freight,
                disposal,
                comfort,
                priority: t.priority.get(*id).copied().unwrap_or(0.),
            });
        }
        Ok(Self {
            lines: lines.try_into().ok().context("invalid industry count")?,
            areas,
            energy_cost: t.generator_share * t.generator_usd_kwh
                + (1. - t.generator_share) * t.grid_usd_kwh,
            policy: p,
            water: d.water,
            digital: d.digital,
            repair: d.repair["replacement_usd"],
            share,
            cereal_t: a["food"]["cereal_2024_t"]
                .as_f64()
                .context("missing cereal output")?,
            base_m: d.annual_budget_m * share * (1. - d.service_reserve),
            grid_usd: t.grid_usd_kwh,
            generation_mwh,
            takeback: t.takeback_usd_t,
            recovery_kwh_t: t.recovery_kwh_t,
            recovery_water_m3_t: t.recovery_water_m3_t,
            sorting_priority: t.priority.get("sorting").copied().unwrap_or(0.),
        })
    }
}

#[derive(Default, Serialize, Debug)]
pub struct Application {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub id: &'static str,
    pub path: String,
    pub request_m: f64,
    pub capital_m: f64,
    pub renewal_cash_m: f64,
    pub delivered_m: f64,
    pub takeback_m: f64,
    pub limit: &'static str,
    pub commissioned_units: f64,
    pub unit: String,
    pub freight_m: f64,
    pub skill: String,
    pub technicians: f64,
    pub lab: f64,
    pub fx: f64,
    pub credit: f64,
    pub port: f64,
    pub seats: f64,
    pub crew_hold: f64,
    pub opening_reserves_m: f64,
    pub reserve_floor_m: f64,
    pub project_fx_m: f64,
    pub held_fx_m: f64,
    pub national_fx_m: f64,
    pub imports_m: f64,
    pub infrastructure_m: f64,
    pub grid_offer_m: f64,
    pub prior_access: f64,
    pub prior_wage_cover: f64,
    pub prior_arrears_m: f64,
    pub private_m: f64,
    pub proposed_m: f64,
    pub unfilled_m: f64,
    pub cause: &'static str,
    pub detail: &'static str,
    pub opening_renewal_m: f64,
    pub expiring_m: f64,
    pub expected_unit_margin: f64,
    pub access_veto: f64,
    pub wage_veto: f64,
    pub payment_exposure: f64,
    pub need_m: f64,
    pub feedback_bid_m: f64,
    pub feedback_paid_m: f64,
    pub funding_gap_m: f64,
    pub technicians_needed: f64,
    pub technicians_available: f64,
    pub lab_needed: f64,
    pub lab_available: f64,
    pub seats_needed: f64,
    pub seats_available: f64,
    pub port_needed: f64,
    pub port_available: f64,
    pub prior_constraint: String,
    pub target_fill: f64,
    pub opening_fill: f64,
    pub support_annual_m: f64,
    pub recoverable_m: f64,
    pub response: String,
    pub total_need_m: f64,
    pub fiscal_room_m: f64,
    pub core_order_m: f64,
    pub blocked_core_m: f64,
    pub prior_blocked_m: f64,
    pub trainees_pending: f64,
    pub rights: &'static str,
    pub ownership: f64,
}

#[derive(Default, Serialize, Debug)]
pub struct Firm {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub id: &'static str,
    pub jobs: f64,
    pub installed: f64,
    pub maintenance_due: f64,
    pub commission: f64,
    pub capital_stock_m: f64,
    pub capacity: f64,
    pub fee: f64,
    pub upkeep: f64,
    pub wages: f64,
    pub replacements: f64,
    pub charge: f64,
    pub discharge: f64,
    pub solar: f64,
    pub process: f64,
    pub saving: f64,
    pub comfort: f64,
    pub wash: f64,
    pub water_saved: f64,
    pub operating_fx: f64,
    pub stock_t: f64,
    pub food_saved_t: f64,
    pub install_jobs: f64,
    pub committed_m: f64,
    pub capital_fx: f64,
    pub credit_service: f64,
    pub utility: f64,
    pub desal: f64,
    pub brine: f64,
    pub intake: f64,
    pub pipe_loss: f64,
    pub digital_exports: f64,
    pub digital_units: f64,
    pub substitution: f64,
    pub leaks: f64,
    pub reuse: f64,
    pub peak_visits: f64,
    pub visitor_nights: f64,
    pub visitor_exports: f64,
    pub cultural_visits: f64,
    pub places: f64,
    pub gas: f64,
    pub loss_cut: f64,
    pub private_renewal: f64,
    pub activity: f64,
    pub resource_limit: f64,
    pub paid_limit: f64,
    pub delivered: f64,
    pub deferred_upkeep: f64,
    pub impairment: f64,
    pub margin: f64,
    pub tax: f64,
    pub cash_cost: f64,
    pub operating_gap: f64,
    pub unsubsidised: f64,
    pub contract: f64,
    pub held: f64,
    pub draw: f64,
    pub opening_reserve: f64,
    pub reserve: f64,
    pub closing_reserve: f64,
    pub opening_fund: f64,
    pub renewal_paid: f64,
    pub renewal_deposit: f64,
    pub closing_fund: f64,
    pub renewal_due: f64,
    pub public_renewal: f64,
    pub lapsed: f64,
    pub unprovided: f64,
    pub reinvest: f64,
    pub worker: f64,
    pub citizen: f64,
    pub retained_profit: f64,
    pub rights: &'static str,
    pub ownership: f64,
    // Only tourism sells visits. Other operators have no such field in the JSON study.
    #[cfg_attr(target_arch = "wasm32", serde(skip_serializing_if = "Option::is_none"))]
    pub denied_visits: Option<f64>,
}

#[derive(Default, Serialize, Debug)]
pub struct Funding {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub bank_opening_m: f64,
    pub bank_new_m: f64,
    pub bank_revaluation_m: f64,
    pub bank_interest_due_m: f64,
    pub bank_interest_m: f64,
    pub bank_due_m: f64,
    pub bank_paid_m: f64,
    pub bank_closing_m: f64,
    pub foreign_opening_m: f64,
    pub foreign_new_m: f64,
    pub foreign_revaluation_m: f64,
    pub foreign_interest_due_m: f64,
    pub foreign_interest_m: f64,
    pub foreign_due_m: f64,
    pub foreign_paid_m: f64,
    pub foreign_closing_m: f64,
    pub customer_purchases_m: f64,
    pub operating_cost_m: f64,
    pub operating_reserve_draw_m: f64,
    pub reserve_deposit_m: f64,
    pub renewal_deposit_m: f64,
    pub renewal_spent_m: f64,
    pub equity_cure_m: f64,
    pub equity_m: f64,
    pub remaining_equity_m: f64,
    pub prior_cash_m: f64,
    pub retained_used_m: f64,
    pub prior_tax_m: f64,
    pub earmark_used_m: f64,
    pub tax_saved_m: f64,
    pub closing_tax_m: f64,
    pub closing_cash_m: f64,
    pub profit_m: f64,
    pub owner_distribution_m: f64,
    pub opening_overdue_m: f64,
    pub overdue_m: f64,
    pub expansion_m: f64,
    pub orders: f64,
    pub sales_m: f64,
    pub productivity: f64,
    pub wage_factor: f64,
    pub price_factor: f64,
    pub workshop_tax_m: f64,
    pub activity: f64,
    pub markup: f64,
    pub service_jobs: f64,
    pub workshop_power_gwh: f64,
    pub workshop_water_mm3: f64,
    pub held_open_m: f64,
    pub held_used_m: f64,
    pub held_converted_m: f64,
    pub held_close_m: f64,
    pub working_open_m: f64,
    pub working_tied_m: f64,
    pub working_returned_m: f64,
    pub working_close_m: f64,
    pub infra_available_m: f64,
    pub infra_capital_m: f64,
    pub infra_grant_m: f64,
    pub infra_new_m: f64,
    pub infra_opening_m: f64,
    pub infra_revaluation_m: f64,
    pub infra_paid_m: f64,
    pub infra_interest_m: f64,
    pub infra_closing_m: f64,
    pub infra_unused_grant_m: f64,
    pub infra_unused_loan_m: f64,
    pub opening_reserves_m: f64,
    pub reserve_floor_m: f64,
    pub national_fx_m: f64,
    pub direct_fx_m: f64,
    pub purchase_imports_m: f64,
    pub rights: &'static str,
    pub ownership: f64,
}

#[derive(Default, Serialize, Debug)]
pub struct Supply {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub product: String,
    pub unit: String,
    pub capacity: f64,
    pub domestic: f64,
    pub imported: f64,
    pub home_use: f64,
    pub exports: f64,
    pub inventory_change: f64,
    pub need: Option<f64>,
    pub unmet: Option<f64>,
    pub rights: &'static str,
    pub ownership: f64,
}

#[derive(Default, Serialize, Debug)]
pub struct Retirement {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub id: &'static str,
    pub installed: u32,
    pub buyer: &'static str,
    pub prepaid_m: f64,
    pub retired_t: f64,
    pub qualified_t: f64,
    pub processed_t: f64,
    pub substitute_t: f64,
    pub reject_t: f64,
    pub cost_m: f64,
    pub wash_mm3: f64,
    pub power_gwh: f64,
    pub rights: &'static str,
    pub ownership: f64,
}

// Coefficients of the college and customs offers in engine/feedback.
const LAB: f64 = 9.;
const SEATS: f64 = 7.;
const PORT: f64 = 15.;
type Resources = [f64; 6];

#[derive(Default)]
struct Lot {
    line: usize,
    year: u32,
    scale: f64,
    paid: f64,
    jobs: f64,
}
#[derive(Default, Clone, Copy)]
struct Operator {
    reserve: f64,
    fund: f64,
    damage: f64,
    performance: Option<f64>,
    operating: f64,
}
#[derive(Default, Clone, Copy)]
struct Bid {
    request: f64,
    qty: f64,
    protected: f64,
    renewal: f64,
    demand: Resources,
    build: f64,
    staff: f64,
    awarded: f64,
    owner: f64,
    expired: f64,
}
#[derive(Default)]
struct Signal {
    inputs: Resources,
    core: f64,
    blocked: f64,
}
#[derive(Default)]
struct Correction {
    offers: [f64; N],
    low: f64,
    target: f64,
    annual: f64,
    unlocked: f64,
    response: &'static str,
    bind: [bool; 4],
}
impl Signal {
    fn correction(&self, c: &Catalogue, room: Resources, pending: f64) -> Correction {
        let mut r = Correction {
            response: "no blocked work",
            ..Default::default()
        };
        if self.blocked <= 1e-6 {
            return r;
        }
        let ratio: [f64; 4] = std::array::from_fn(|i| {
            if self.inputs[i] > 0. {
                room[i] / self.inputs[i]
            } else {
                f64::INFINITY
            }
        });
        let low = ratio.into_iter().fold(1., f64::min);
        if low >= 1. {
            r.response = "capacity now sufficient";
            return r;
        }
        r.low = low;
        r.target = ratio
            .into_iter()
            .filter(|&v| v > low + 1e-9)
            .fold(1., f64::min);
        r.bind = ratio.map(|v| v <= low + 1e-9);
        let gap = |i: usize| (r.target * self.inputs[i] - room[i]).max(0.);
        let train = if c.policy.qualified_rate > 0. {
            (gap(0) - pending).max(0.) / c.policy.qualified_rate
        } else {
            0.
        };
        let college = (gap(1) / LAB).max(gap(2).max(train - room[2]) / SEATS);
        let port = gap(3) / PORT;
        for (i, v) in [(COLLEGE, college), (CUSTOMS, port)] {
            let x = &c.lines[i].product;
            r.annual += v * (1. / f64::from(x.life_y) + x.upkeep_share);
        }
        r.unlocked = self.blocked.min(self.core * (r.target - low));
        r.response = if r.annual > r.unlocked {
            "cost exceeds recoverable work"
        } else if r.annual == 0. {
            "use existing training places or pipeline"
        } else {
            r.offers[COLLEGE] = college;
            r.offers[CUSTOMS] = port;
            if port == 0. {
                "bid to expand college"
            } else if college == 0. {
                "bid to expand customs"
            } else {
                "bid to expand college and customs"
            }
        };
        r
    }
}
#[derive(Default)]
pub struct Programme {
    assets: Vec<Lot>,
    training: [f64; 32],
    operators: [Operator; N],
    signal: Signal,
    pub places: f64,
    pub automation: [f64; 2],
    pub lab_m: f64,
    pub access: f64,
    pub availability: f64,
    pub consumption: f64,
    pub wage_cover: f64,
    pressure: [f64; 4],
    contract: f64,
    solar: f64,
    water: f64,
}
pub struct Opening {
    pub year: u32,
    pub index: f64,
    pub reserves: f64,
    pub bank: f64,
    pub fiscal: f64,
    pub arrears: f64,
    pub oil: f64,
    pub buyers: f64,
    pub wage: f64,
    pub net_recurring_fx_m: f64,
}
#[derive(Default, Debug)]
pub struct Order {
    pub(crate) relief: crate::wallets::Relief,
    pub grid: crate::grid_finance::Payment,
    pub jobs: f64,
    pub displaced: f64,
    pub care_places: f64,
    pub ceiling: f64,
    pub deferred: f64,
    pub legacy: f64,
    pub capital: f64,
    pub imports: f64,
    pub renewal: f64,
    pub contract: f64,
    pub protection: f64,
    pub training: f64,
    pub overlap: f64,
    pub operations: f64,
    pub taxes: f64,
    pub visits: f64,
    pub digital: f64,
    pub dividends: f64,
    pub reserve: f64,
    pub draw: f64,
    pub deposit: f64,
    pub repair: f64,
    pub credit: f64,
    pub principal: f64,
    pub interest: f64,
    pub impairment: f64,
    pub power: crate::utilities::Effects,
}
impl Order {
    pub fn net_jobs(&self) -> f64 {
        self.jobs - self.displaced
    }
}
fn ratio(a: f64, b: f64) -> f64 {
    if b > 0. { a / b } else { 0. }
}

impl Programme {
    pub fn new() -> Self {
        Self {
            availability: 1.,
            access: 1.,
            wage_cover: 1.,
            consumption: 1.,
            ..Default::default()
        }
    }
    #[allow(clippy::too_many_arguments)]
    pub fn signals(
        &mut self,
        grid: &Dispatch,
        heat: &[f64; 12],
        growth: f64,
        completed: f64,
        construction: f64,
        trade: f64,
        service: f64,
    ) {
        let mut unserved: f64 = 0.;
        let mut shortage: f64 = 0.;
        let (mut load, mut served, mut needs, mut short) = (0., 0., 0., 0.);
        for (m, h) in grid.months.iter().zip(heat) {
            let water = m.farm_need_mm3 - m.farm_mm3 + m.municipal_short_mm3 + m.process_short_mm3;
            let spare = m
                .spill_mm3
                .min(m.water_schedule_mm3 - m.withdrawn_mm3)
                .max(0.);
            shortage = shortage.max(12. * (water - spare) + growth);
            unserved = unserved.max(12. * m.unserved_gwh / (0.8 + 0.2 * h));
            // Count power that would otherwise have been curtailed only once.
            let incremental = m.task_surplus_gwh + m.shop_surplus_gwh + m.care_grid_gwh;
            load += m.initial_load_gwh + incremental;
            served += m.served_gwh + incremental;
            needs += m.farm_need_mm3 + m.process_need_mm3 + m.municipal_need_mm3;
            short += water;
        }
        self.water = shortage;
        self.solar = (unserved - completed).max(0.);
        self.pressure = [
            1. - fill(served + construction, load + construction),
            1. - service,
            ratio(short, needs),
            (1. - trade).max(0.),
        ];
    }
    pub fn book<const DETAIL: bool>(
        &mut self,
        c: &Catalogue,
        o: &Opening,
        base: &Dispatch,
        facility: &mut crate::grid_finance::Facility,
        ledger: &mut Ledger,
    ) -> Order {
        let p = &c.policy;
        let year = o.year;
        let t = (year - 2027) as usize;
        let mut bids = [Bid::default(); N];
        let mut capacity = [0.; N];
        let mut employed = 0.;

        let mut retired_t = 0.;
        self.assets.retain(|lot| {
            let i = lot.line;
            let x = &c.lines[i].product;
            if lot.year + x.life_y > year {
                capacity[i] += lot.scale;
                employed += lot.jobs;

                return true;
            }
            bids[i].expired += lot.paid;
            let tons = lot.scale * x.mass_t_m;
            retired_t += tons;
            if DETAIL {
                // The programme specifies a same-resin market only for PET and HDPE.
                // No such buyer is in this integrated mix. Retire the whole mass.
                ledger.retirements.push(Retirement {
                    year,
                    package: "integrated",
                    scenario: "reference",
                    rights: "limited",
                    ownership: 1.,
                    id: IDS[i],
                    installed: lot.year,
                    buyer: "none",
                    prepaid_m: lot.scale * c.lines[i].disposal,
                    retired_t: tons,
                    reject_t: tons,
                    cost_m: tons * c.takeback / 1e6,
                    ..Default::default()
                });
            }
            false
        });
        let pending = self.training[t + 1..].iter().sum::<f64>();
        let graduates = self.training[t.saturating_sub(7)..=t].iter().sum::<f64>();
        let college = self.operators[COLLEGE].operating;
        let room = [
            (p.technicians + graduates - employed).max(0.),
            p.lab_hours + LAB * (college + self.lab_m),
            p.apprentice_places + SEATS * college,
            p.freight.import_capacity_t + PORT * self.operators[CUSTOMS].operating,
            o.bank.max(0.),
            o.reserves.max(0.),
        ];
        let response = self.signal.correction(c, room, pending);
        let mut wants: [f64; N] = std::array::from_fn(|i| {
            let shortage = match i {
                WATER | DESAL | CROPS => 2,
                GRID | GAS | ROOF | SOLAR => 0,
                CARE => 1,
                _ => 3,
            };
            c.lines[i].weight * (1. + self.pressure[shortage])
        });
        let weight = wants.iter().sum::<f64>();
        for (i, v) in wants.iter_mut().enumerate() {
            *v = *v / weight * c.base_m * o.index * self.operators[i].performance.unwrap_or(1.)
                + response.offers[i];
        }
        let w = &c.water;
        let gross = c.lines[DESAL].product.units_m * w.availability / 1e6;
        let delivered = gross * (1. - w.loss);
        let brine = gross * (1. / w.recovery - 1.);
        let gap = self.water / p.commissioning;
        wants[DESAL] = (gap / delivered).min((w.brine_limit_mm3 / brine - capacity[DESAL]).max(0.));
        wants[WATER] =
            (gap - wants[DESAL] * delivered).max(0.) * 1e6 / c.lines[WATER].product.units_m;
        wants[SOLAR] =
            (self.solar + wants[DESAL] * gross * w.kwh_m3) / -c.lines[SOLAR].product.gwh_m;
        let grid_offer = facility.quote();
        let wanted = wants.iter().sum::<f64>();
        let total = self.contract + wanted / c.share;
        let funds = total.min(o.fiscal.max(0.));
        let finance = fill((funds - self.contract).max(0.) * c.share, wanted);
        let (mut need, mut first) = ([0.; 6], [0.; 6]);
        for (i, b) in bids.iter_mut().enumerate() {
            let l = &c.lines[i];
            let x = &l.product;
            b.request = wants[i] * finance + if i == GRID { grid_offer } else { 0. };
            b.renewal = b.expired.min(self.operators[i].fund);
            b.qty = (b.request + b.renewal) / l.price;
            b.protected = b.qty.min(b.expired / l.price);
            b.build = x.build_jobs_m * (1. - self.automation[0]);
            b.staff = x.service_jobs_m * (1. - self.automation[1]);
            b.demand = [
                b.build + b.staff,
                x.lab_h_m,
                b.build * 0.13,
                x.mass_t_m * x.import_share,
                p.credit_fraction * l.price,
                x.import_share * l.price,
            ];
            for j in 0..6 {
                need[j] += b.qty * b.demand[j];
                first[j] += b.protected * b.demand[j];
            }
        }
        // Renewals reserve the same resources as expansion before any new award.
        let fraction = |required: Resources, free: Resources| {
            let mut low = 1.;
            let mut name = "request";
            for j in 0..6 {
                if required[j] > 1e-9 && free[j] < low * required[j] {
                    low = free[j] / required[j];
                    name = INPUTS[j];
                }
            }
            (low, name)
        };
        let (protected, binding) = fraction(first, room);
        let (expansion, limit) = fraction(
            std::array::from_fn(|j| need[j] - first[j]),
            std::array::from_fn(|j| (room[j] - protected * first[j]).max(0.)),
        );
        let (mut seats, mut optional) = (0., 0.);
        for (i, b) in bids.iter_mut().enumerate() {
            b.awarded = b.protected * protected + (b.qty - b.protected) * expansion;
            let l = &c.lines[i];
            b.owner = b.renewal.min(b.awarded * l.price);
            seats += b.awarded * b.demand[2];
            optional += b.awarded
                * (l.price * p.training_share / c.share * c.lines[COLLEGE].product.units_m
                    - b.demand[2])
                    .max(0.);
        }
        let entrants = ratio((need[0] - room[0] - pending).max(0.), p.qualified_rate);
        let extra = fill((room[2].min(entrants) - seats).max(0.), optional);
        let mut order = Order {
            ceiling: funds,
            deferred: total - funds,
            ..Order::default()
        };
        let mut signal = Signal::default();
        for (i, b) in bids.iter().enumerate() {
            let l = &c.lines[i];
            let x = &l.product;
            let paid = b.awarded * l.price;
            let public = paid - b.owner;
            let extra_grid = if i == GRID {
                grid_offer.min(public.max(0.))
            } else {
                0.
            };
            let seats = b.awarded
                * (b.demand[2]
                    + extra
                        * (l.price * p.training_share / c.share
                            * c.lines[COLLEGE].product.units_m
                            - b.demand[2])
                            .max(0.));
            let relief = ratio(response.offers[i], wants[i]);
            let core =
                b.qty - (b.qty * l.price - b.renewal).max(0.).min(b.request) * relief / l.price;
            for j in 0..4 {
                signal.inputs[j] += core * b.demand[j];
            }
            signal.core += core * l.price;
            signal.blocked += core * l.price - paid + public * relief;
            order.jobs += b.awarded * b.build;
            if i == GRID {
                order.grid = facility.settle(year, extra_grid);
            }
            order.capital += public;
            order.renewal += b.owner;
            order.principal += b.expired * p.credit_fraction;
            order.credit += paid * p.credit_fraction;
            order.imports += paid * x.import_share;
            if b.awarded > 0. {
                self.assets.push(Lot {
                    line: i,
                    year,
                    scale: b.awarded,
                    paid,
                    jobs: b.awarded * b.staff,
                });
                if let Some(due) = self.training.get_mut(t + x.training_y as usize) {
                    *due += seats * p.qualified_rate;
                }
            }
            if DETAIL {
                let reason = if b.awarded < b.qty - 1e-8 {
                    if b.protected * protected + 1e-8 < b.protected {
                        binding
                    } else {
                        limit
                    }
                } else if b.qty == 0. {
                    "prior performance or continuity floor"
                } else {
                    "request"
                };
                let proposed = b.request + b.renewal;
                let unfilled = (proposed - paid).max(0.);
                let (cause, detail) = if unfilled < 1e-6 {
                    ("met", "order filled")
                } else {
                    match reason {
                        "credit" => ("finance", "bank cash"),
                        "available currency" => ("finance", reason),
                        _ => ("resources", reason),
                    }
                };
                ledger.applications.push(Application {
                    package: "integrated",
                    scenario: "reference",
                    year,
                    id: IDS[i],
                    path: if i == ROOF { ROOF_PATH } else { IDS[i] }.into(),
                    rights: "limited",
                    ownership: 1.,
                    unit: x.unit.clone(),
                    skill: x.skill.clone(),
                    request_m: b.request,
                    delivered_m: paid,
                    capital_m: public,
                    renewal_cash_m: b.owner,
                    takeback_m: b.awarded * l.disposal,
                    limit: reason,
                    commissioned_units: b.awarded * x.units_m * p.commissioning,
                    freight_m: b.awarded * l.freight,
                    technicians: b.awarded * b.demand[0],
                    lab: b.awarded * b.demand[1],
                    seats,
                    port: b.awarded * b.demand[3],
                    credit: b.awarded * b.demand[4],
                    fx: paid * x.import_share,
                    imports_m: paid * x.import_share,
                    infrastructure_m: extra_grid,
                    grid_offer_m: if i == GRID { grid_offer } else { 0. },
                    project_fx_m: extra_grid * x.import_share,
                    national_fx_m: (paid - extra_grid) * x.import_share,
                    opening_reserves_m: o.reserves,
                    prior_access: self.access,
                    prior_wage_cover: self.wage_cover,
                    prior_arrears_m: o.arrears,
                    opening_renewal_m: self.operators[i].fund,
                    expiring_m: b.expired,
                    proposed_m: proposed,
                    unfilled_m: unfilled,
                    cause,
                    detail,
                    need_m: wants[i] + if i == GRID { grid_offer } else { 0. },
                    feedback_bid_m: response.offers[i],
                    feedback_paid_m: public * relief,
                    funding_gap_m: (wants[i] - b.request).max(0.),
                    technicians_available: room[0],
                    lab_available: room[1],
                    port_available: room[3],
                    seats_available: room[2],
                    prior_constraint: if response.bind.iter().any(|v| *v) {
                        (0..4)
                            .filter(|&j| response.bind[j])
                            .map(|j| INPUTS[j])
                            .collect::<Vec<_>>()
                            .join("+")
                    } else {
                        "none".into()
                    },
                    response: response.response.into(),
                    target_fill: response.target,
                    opening_fill: response.low,
                    support_annual_m: response.annual,
                    recoverable_m: response.unlocked,
                    total_need_m: total,
                    fiscal_room_m: o.fiscal.max(0.),
                    prior_blocked_m: self.signal.blocked,
                    trainees_pending: pending,
                    ..Default::default()
                });
            }
        }
        signal.blocked = signal.blocked.max(0.);
        if DETAIL {
            for r in ledger.applications.iter_mut().rev().take(N) {
                [
                    r.technicians_needed,
                    r.lab_needed,
                    r.seats_needed,
                    r.port_needed,
                ] = signal.inputs[..4].try_into().unwrap();
                r.core_order_m = signal.core;
                r.blocked_core_m = signal.blocked;
            }
            ledger.project_funding.push(Funding {
                package: "integrated",
                scenario: "reference",
                year,
                rights: "limited",
                ownership: 1.,
                productivity: 1.,
                wage_factor: 1.,
                price_factor: 1.,
                opening_reserves_m: o.reserves,
                infra_available_m: order.grid.infra_available_m,
                infra_capital_m: order.grid.infra_capital_m,
                infra_grant_m: order.grid.infra_grant_m,
                infra_new_m: order.grid.infra_new_m,
                infra_opening_m: order.grid.infra_opening_m,
                infra_revaluation_m: order.grid.infra_revaluation_m,
                infra_paid_m: order.grid.infra_paid_m,
                infra_interest_m: order.grid.infra_interest_m,
                infra_closing_m: order.grid.infra_closing_m,
                infra_unused_grant_m: order.grid.infra_unused_grant_m,
                infra_unused_loan_m: order.grid.infra_unused_loan_m,
                direct_fx_m: order.grid.infra_capital_m * c.lines[GRID].product.import_share,
                national_fx_m: order.imports
                    - order.grid.infra_capital_m * c.lines[GRID].product.import_share,
                purchase_imports_m: order.imports,
                ..Default::default()
            });
        }
        self.signal = signal;
        let gross = (order.capital - order.grid.infra_capital_m) / c.share;
        order.training = gross * p.training_share;
        order.overlap = gross * p.overlap_share;
        order.protection = gross * p.protection_share;
        let support = (funds - gross).max(0.);
        self.operate::<DETAIL>(c, o, base, &bids, support, retired_t, &mut order, ledger);
        order.legacy = (support - order.contract).max(0.);
        order.displaced = (gross + order.contract) * p.legacy_jobs_m;
        order
    }

    #[allow(clippy::too_many_arguments)]
    fn operate<const DETAIL: bool>(
        &mut self,
        c: &Catalogue,
        o: &Opening,
        base: &Dispatch,
        bids: &[Bid; N],
        support: f64,
        retired_t: f64,
        order: &mut Order,
        ledger: &mut Ledger,
    ) {
        let p = &c.policy;
        let year = o.year;
        let mut firms: [Firm; N] = std::array::from_fn(|_| Firm::default());
        let mut sequence = Vec::with_capacity(N);
        for lot in &self.assets {
            let i = lot.line;
            let l = &c.lines[i];
            let x = &l.product;
            let s = &mut firms[i];
            if s.installed == 0. {
                sequence.push(i);
            }
            let first = lot.year == year;
            let scale = lot.scale;
            let damage = self.operators[i].damage;
            let output = scale * if first { p.commissioning } else { 1. } * (1. - damage).max(0.5);
            let service = output * x.units_m;
            s.jobs += lot.jobs;
            s.installed += scale;
            s.capital_stock_m += lot.paid;
            s.maintenance_due += lot.paid * x.upkeep_share * (1. + damage);
            s.capacity += service;
            s.fee += output * x.fee_share;
            s.wages += lot.jobs * o.wage / 1e6;
            s.replacements += lot.paid / f64::from(x.life_y);
            s.process += scale * x.gwh_m.max(0.);
            if i == SOLAR {
                s.solar += output * (-x.gwh_m).max(0.);
            } else {
                s.saving += output * (-x.gwh_m).max(0.);
            }
            s.comfort += output * l.comfort;
            s.wash += scale * x.water_m3_m.max(0.) / 1e6;
            s.water_saved += output * (-x.water_m3_m).max(0.) / 1e6;
            s.stock_t += scale * x.mass_t_m;
            s.credit_service +=
                lot.paid * p.credit_fraction * p.credit_rate * if first { 11. / 24. } else { 1. };
            if first {
                s.install_jobs += scale * bids[i].build;
                s.committed_m += lot.paid - bids[i].owner;
                s.capital_fx += lot.paid * x.import_share;
            }
        }
        // Reserve a sorting slot for all returns before the material
        // inspection. Rejected loads create no recovery output or water bill.
        let mut request = retired_t * c.recovery_kwh_t / 1e6;
        let mut floor = request * c.sorting_priority;
        let mut wash = retired_t * c.recovery_water_m3_t / 1e6;
        for (i, b) in bids.iter().enumerate() {
            let s = &mut firms[i];
            if s.installed == 0. {
                if b.expired == 0. {
                    continue;
                }
                sequence.push(i);
            }
            s.id = IDS[i];
            s.package = "integrated";
            s.scenario = "reference";
            s.year = year;
            s.rights = "limited";
            s.ownership = 1.;
            s.operating_fx = s.maintenance_due * c.lines[i].product.import_share;
            s.upkeep = s.maintenance_due;
            if matches!(i, WATER | ROOF | CROPS) {
                s.fee *= 0.74 + 0.26 * self.consumption;
            }
            match i {
                WATER => {
                    s.reuse = s.water_saved * 0.15;
                    s.water_saved -= s.reuse;
                    s.leaks = s.water_saved;
                }
                DESAL => {
                    let treatment = s.capacity * c.water.availability / 1e6;
                    s.desal = treatment * (1. - c.water.loss);
                    s.pipe_loss = treatment * c.water.loss;
                    s.intake = treatment / c.water.recovery;
                    s.brine = s.intake - treatment;
                    s.process = treatment * c.water.kwh_m3;
                    s.capacity = s.desal * 1e6;
                }
                CROPS => s.food_saved_t = s.capacity * 0.08,
                REPAIR => s.substitution = s.capacity * c.repair / 1e6,
                GRID => s.loss_cut = s.capacity / c.generation_mwh,
                GAS => {
                    s.capacity *= o.oil;
                    s.gas = s.capacity / 1e3;
                    s.fee *= o.oil;
                }
                COLLEGE => s.places = s.capacity,
                DIGITAL => {
                    let d = &c.digital;
                    let foreign_slots = d.foreign_share * s.capacity;
                    let qualified = (foreign_slots * o.buyers).min(self.places * d.users_per_place);
                    if (d.opens..d.expiry).contains(&year) {
                        s.digital_units = qualified.min(foreign_slots)
                            / (1. + d.annual_competitor_gain).powi((year - d.opens) as i32);
                    }
                    let portion = ratio(s.digital_units, s.capacity);
                    s.digital_exports = s.fee * portion;
                    let mix = 1. - d.foreign_share + portion;
                    s.capacity *= mix;
                    s.fee *= mix;
                    s.process *= mix;
                }
                TOURISM => {
                    let demand = 0.52 + 0.48 * o.buyers;
                    let peak = (p.visitor_peak_share * demand)
                        .min(p.peak_capacity_share * (1. - p.resident_reservation));
                    s.peak_visits = s.capacity * peak;
                    let occupancy = ((1. - p.visitor_peak_share) * demand + peak).min(1.);
                    s.visitor_nights = s.capacity * occupancy;
                    s.denied_visits = Some(s.capacity * (demand - occupancy));
                    s.wash *= occupancy;
                    s.process *= occupancy;
                    s.fee *= occupancy;
                    s.visitor_exports = s.fee * 0.48 * o.buyers / demand;
                    s.commission = s.fee * 0.075;
                    s.operating_fx += s.commission;
                }
                CARE => {
                    s.capacity *= self.consumption;
                    s.fee *= self.consumption;
                }
                _ => {}
            }
            // The slot reservation precedes new generation. Software sold abroad
            // cannot release the original installation's reserved testing load.
            wash += s.wash;
            s.process += s.installed
                * match i {
                    WATER => 0.08,
                    DESAL => 0.,
                    REPAIR => 0.04,
                    _ => 0.012,
                };
            request += s.process;
            floor += s.process * c.lines[i].priority;
            s.utility = s.process * c.grid_usd + s.wash * p.water_usd_m3;
        }
        let slots = base.months.map(|m| {
            let available = (m.initial_served_gwh - m.reserved_gwh).max(0.) * 12.;
            let ordinary =
                (m.initial_load_gwh - m.reserved_gwh - m.essential_short_gwh).max(0.) * 12.;
            let spare = (m.fresh_mm3 - m.eco_mm3).min(m.water_schedule_mm3) + m.reused_mm3;
            let after_homes = (spare - m.municipal_need_mm3).max(0.);
            let process = m.process_need_mm3 + wash / 12.;
            [
                fill(available, floor),
                fill((available - floor).max(0.), request + ordinary - floor),
                fill(after_homes, process),
                fill((after_homes - process).max(0.), m.farm_need_mm3),
            ]
        });
        // Reserve the paid production slots against the unmodified load
        // before a new project can claim any of its own savings or output.
        for (k, v) in slots.iter().enumerate() {
            order.power.reserved[k] = (floor * v[0] + (request - floor) * v[1]) / 12.;
        }
        let mut need = [0.; N];
        let mut schedule = [[0.; 12]; N];
        self.contract = 0.;
        for &i in &sequence {
            let s = &mut firms[i];
            let priority = c.lines[i].priority;
            for (k, v) in slots.iter().enumerate() {
                let slot = if s.process > 0. {
                    v[0] * priority + v[1] * (1. - priority)
                } else {
                    1.
                };
                schedule[i][k] = slot;
                s.resource_limit += slot
                    .min(if i == CROPS { v[3] } else { 1. })
                    .min(if s.wash > 0. { v[2] } else { 1. })
                    / 12.;
            }
            if i == DIGITAL {
                s.resource_limit *= self.availability;
            }
            if i == DESAL {
                s.resource_limit = s.resource_limit.min(fill(c.water.brine_limit_mm3, s.brine));
            }
        }
        // A positive balance cannot fund every operator. Share the uncommitted
        // FX in proportion to feasible maintenance and distribution invoices.
        // Keep domestic-only operations independent of the foreign bill.
        let required: f64 = firms
            .iter()
            .map(|s| s.operating_fx * s.resource_limit)
            .sum();
        let available = o.reserves + o.net_recurring_fx_m + order.grid.infra_capital_m
            - order.grid.service()
            - order.imports;
        let covered = fill(available.max(0.), required);
        for &i in &sequence {
            let s = &mut firms[i];
            if s.operating_fx > 0. {
                s.resource_limit *= covered;
            }
            let net = (s.fee - s.utility - s.upkeep - s.commission - s.wages - s.credit_service)
                * s.resource_limit;
            need[i] =
                (s.replacements * s.resource_limit - net + net.max(0.) * p.public_tax).max(0.);
            self.contract += need[i];
        }
        let share = fill(support, self.contract);
        self.places = 0.;
        for op in &mut self.operators {
            op.operating = 0.;
        }
        for i in sequence {
            let mut s = std::mem::take(&mut firms[i]);
            let b = bids[i];
            let op = &mut self.operators[i];
            s.contract = need[i] * share;
            let costs = s.utility + s.upkeep + s.wages + s.commission + s.credit_service;
            let gap = (costs - s.fee).max(0.);
            s.draw = op
                .reserve
                .min((s.resource_limit * gap - s.contract).max(0.));
            s.paid_limit = s.resource_limit;
            let activity = s.resource_limit.min(fill(s.contract + s.draw, gap));
            s.activity = activity;
            s.impairment = (1. - activity) * s.credit_service;
            for v in [
                &mut s.desal,
                &mut s.brine,
                &mut s.intake,
                &mut s.pipe_loss,
                &mut s.digital_exports,
                &mut s.digital_units,
                &mut s.substitution,
                &mut s.fee,
                &mut s.utility,
                &mut s.upkeep,
                &mut s.commission,
                &mut s.credit_service,
                &mut s.jobs,
                &mut s.wages,
                &mut s.process,
                &mut s.saving,
                &mut s.solar,
                &mut s.food_saved_t,
                &mut s.wash,
                &mut s.water_saved,
                &mut s.leaks,
                &mut s.reuse,
                &mut s.comfort,
                &mut s.peak_visits,
                &mut s.visitor_nights,
                &mut s.visitor_exports,
                &mut s.places,
                &mut s.operating_fx,
                &mut s.gas,
                &mut s.loss_cut,
            ] {
                *v *= activity;
            }
            s.cash_cost = costs * activity;
            s.margin = s.fee - s.cash_cost;
            s.tax = s.margin.max(0.) * p.public_tax;
            let cash = (s.margin - s.tax + s.contract + s.draw).max(0.);
            s.renewal_deposit = s.replacements.min(cash);
            let surplus = (cash - s.renewal_deposit).max(0.);
            s.reserve = surplus * p.reserve_share;
            s.reinvest = surplus * p.reinvestment;
            let available = surplus - s.reserve - s.reinvest;
            if s.contract + s.draw < 1e-7 && o.arrears < 1e-6 {
                s.citizen = available;
            }
            s.retained_profit = s.reinvest + available - s.citizen;
            s.opening_reserve = op.reserve;
            s.opening_fund = op.fund;
            s.renewal_paid = b.owner;
            s.renewal_due = b.expired;
            s.public_renewal = s.committed_m.min((b.expired - b.owner).max(0.));
            s.lapsed = (b.expired - b.owner - s.public_renewal).max(0.);
            op.fund += s.renewal_deposit - b.owner;
            op.reserve += s.reserve - s.draw;
            s.closing_reserve = op.reserve;
            s.closing_fund = op.fund;
            op.damage = (op.damage + 0.2 * (1. - activity) - 0.08 * activity).clamp(0., 0.5);
            op.performance = Some(activity);
            op.operating = s.installed * activity;
            s.delivered = s.capacity * activity;
            s.deferred_upkeep = s.maintenance_due - s.upkeep;
            s.operating_gap = (gap * s.resource_limit - s.contract - s.draw).max(0.);
            s.unsubsidised = s.margin - s.tax - s.replacements;
            s.unprovided = (s.replacements - s.renewal_deposit).max(0.);
            if i == CARE {
                order.care_places += s.delivered;
            }
            order.relief.add(c.energy_cost, &s);
            order.jobs += s.jobs;
            order.interest += s.credit_service;
            order.impairment += s.impairment;
            order.contract += s.contract;
            order.operations += s.operating_fx;
            order.taxes += s.tax;
            order.visits += s.visitor_exports;
            order.digital += s.digital_exports;
            order.dividends += s.citizen;
            order.reserve += s.reserve;
            order.draw += s.draw;
            order.deposit += s.renewal_deposit;
            order.repair += s.substitution;
            self.places += s.places;
            let power = &mut order.power;
            power.solar += s.solar;
            power.gas += s.gas;
            power.loss_cut += s.loss_cut;
            power.savings += s.saving;
            power.wash += s.wash;
            power.leaks += s.leaks;
            power.reuse += s.reuse;
            power.farm += s.water_saved - s.leaks;
            let total = schedule[i].iter().sum::<f64>();
            for (k, slot) in schedule[i].iter().enumerate() {
                power.process[k] += s.process * ratio(*slot, total);
                if i == DESAL {
                    let split = ratio(*slot, total);
                    power.desal[k] += s.desal * split;
                    power.brine[k] += s.brine * split;
                    power.intake[k] += s.intake * split;
                    power.pipe_loss[k] += s.pipe_loss * split;
                    power.desal_gwh[k] += s.process * split;
                }
            }
            if DETAIL {
                ledger.firms.push(s);
            }
        }
    }
}
pub fn supply(b: &mut Ledger, c: &Catalogue) {
    let e = b.equipment.last().unwrap();
    let mut emit = |product: &str,
                    unit: &str,
                    capacity: f64,
                    domestic: f64,
                    imported: f64,
                    exports: f64,
                    need: Option<f64>| {
        let home_use = domestic + imported - exports;
        b.supply.push(Supply {
            package: "integrated",
            scenario: "reference",
            year: e.year,
            rights: "limited",
            ownership: 1.,
            product: product.into(),
            unit: unit.into(),
            capacity,
            domestic,
            imported,
            exports,
            home_use,
            inventory_change: 0.,
            need,
            unmet: need.map(|x| (x - home_use).max(0.)),
        });
    };
    emit(
        "equipment",
        "service years",
        e.domestic + e.idle_slots,
        e.domestic,
        e.imported,
        0.,
        Some(e.required),
    );
    for f in b.firms.iter().filter(|f| f.year == e.year) {
        let line = IDS.iter().position(|&id| id == f.id).unwrap();
        let foreign = if line == DIGITAL {
            f.digital_units
        } else {
            f.delivered * ratio(f.visitor_exports, f.fee)
        };
        emit(
            f.id,
            &c.lines[line].product.unit,
            f.capacity,
            f.delivered,
            0.,
            foreign,
            None,
        );
    }
}

/// Rebuild the operating book from the purchase vintages. Audit realised
/// deliveries and financing against settlement, including years without bids.
pub fn audit(b: &Ledger, c: &Catalogue) -> Result<()> {
    let close = |a: f64, z: f64| (a - z).abs() <= 1e-6 + 1e-12 * a.abs();
    let p = &c.policy;
    let years = b.years.len();
    ensure!(
        b.project_funding.len() == years
            && b.applications.len() == years * N
            && b.supply.len() == years + b.firms.len()
            && b.treasury.len() == years * 12,
        "incomplete project records"
    );
    let mut funds = [0.; N];
    let mut reserves = [0.; N];
    let mut count = 0;
    let mut retired = 0;
    for (t, f) in b.project_funding.iter().enumerate() {
        let y = 2027 + t as u32;
        ensure!(f.year == y, "project funding calendar {y}");
        let mut spent = 0.;
        let mut renewal = 0.;
        let mut imports = 0.;
        let mut expired = 0.;
        let mut ops = Order::default();
        for (i, id) in IDS.into_iter().enumerate() {
            let l = &c.lines[i];
            let x = &l.product;
            let a = b.applications[t * N..(t + 1) * N]
                .iter()
                .find(|r| r.id == id)
                .context("missing programme bid")?;
            ensure!(
                a.year == y
                    && a.capital_m >= -1e-7
                    && a.renewal_cash_m >= -1e-7
                    && close(a.opening_renewal_m, funds[i])
                    && a.renewal_cash_m <= funds[i] + 1e-7
                    && close(a.delivered_m, a.capital_m + a.renewal_cash_m)
                    && close(a.imports_m, a.delivered_m * x.import_share)
                    && close(a.imports_m, a.national_fx_m + a.project_fx_m)
                    && close(a.project_fx_m, a.infrastructure_m * x.import_share)
                    && close(
                        a.commissioned_units,
                        a.delivered_m / l.price * x.units_m * p.commissioning
                    ),
                "project award {id} {y}"
            );
            spent += a.capital_m;
            renewal += a.renewal_cash_m;
            imports += a.imports_m;
            let mut stock = 0.;
            let mut due = 0.;
            for v in b.applications[..(t + 1) * N]
                .iter()
                .filter(|r| r.id == id && r.delivered_m > 0.)
            {
                match (v.year + x.life_y).cmp(&y) {
                    std::cmp::Ordering::Greater => stock += v.delivered_m,
                    std::cmp::Ordering::Equal => {
                        due += v.delivered_m;
                        retired += 1;
                        let d = b
                            .retirements
                            .iter()
                            .find(|r| r.id == id && r.installed == v.year && r.year == y)
                            .context("missing asset retirement")?;
                        ensure!(
                            close(d.prepaid_m, v.takeback_m)
                                && close(d.retired_t, v.delivered_m / l.price * x.mass_t_m)
                                && close(d.retired_t, d.reject_t + d.substitute_t)
                                && close(d.cost_m, d.retired_t * c.takeback / 1e6),
                            "project disposal {id} {y}"
                        );
                    }
                    _ => (),
                }
            }
            ensure!(close(due, a.expiring_m), "asset expiry {id} {y}");
            expired += due;
            if stock == 0. && due == 0. {
                continue;
            }
            let s = b
                .firms
                .iter()
                .find(|s| s.year == y && s.id == id)
                .context("missing commissioned operator")?;
            count += 1;
            ensure!(
                close(s.capital_stock_m, stock)
                    && close(s.committed_m, a.capital_m)
                    && close(s.capital_fx, a.imports_m)
                    && close(s.installed, stock / l.price)
                    && close(s.delivered, s.activity * s.capacity)
                    && s.activity >= 0.
                    && s.activity <= s.paid_limit + 1e-8
                    && s.activity <= s.resource_limit + 1e-8
                    && s.resource_limit <= 1. + 1e-8,
                "commissioned stock and activity {id} {y}"
            );
            let cash = (s.margin - s.tax + s.contract + s.draw).max(0.);
            ensure!(
                close(s.renewal_paid, a.renewal_cash_m)
                    && close(s.renewal_due, due)
                    && close(due, s.renewal_paid + s.public_renewal + s.lapsed)
                    && close(s.opening_fund, funds[i])
                    && close(s.opening_reserve, reserves[i])
                    && close(
                        s.closing_fund,
                        funds[i] + s.renewal_deposit - s.renewal_paid
                    )
                    && close(s.closing_reserve, reserves[i] + s.reserve - s.draw)
                    && s.draw <= reserves[i] + 1e-7
                    && close(
                        s.cash_cost,
                        s.utility + s.wages + s.upkeep + s.commission + s.credit_service
                    )
                    && close(s.margin, s.fee - s.cash_cost)
                    && close(
                        cash,
                        s.renewal_deposit + s.reserve + s.retained_profit + s.citizen + s.worker
                    ),
                "operator cash {id} {y}"
            );
            funds[i] = s.closing_fund;
            reserves[i] = s.closing_reserve;
            ops.jobs += s.install_jobs + s.jobs;
            ops.contract += s.contract;
            ops.operations += s.operating_fx;
            ops.visits += s.visitor_exports;
            ops.digital += s.digital_exports;
            ops.dividends += s.citizen;
            ops.reserve += s.reserve;
            ops.draw += s.draw;
            ops.deposit += s.renewal_deposit;
            ops.interest += s.credit_service;
            let q = b
                .supply
                .iter()
                .find(|q| q.year == y && q.product == id)
                .context("missing operator deliveries")?;
            ensure!(
                close(q.capacity, s.capacity) && close(q.domestic, s.delivered),
                "project deliveries {id} {y}"
            );
        }
        ensure!(
            close(f.purchase_imports_m, imports)
                && close(f.national_fx_m + f.direct_fx_m, imports)
                && close(
                    f.direct_fx_m,
                    f.infra_capital_m * c.lines[GRID].product.import_share
                )
                && imports <= f.opening_reserves_m.max(0.) + 1e-6,
            "public project FX {y}"
        );
        let gross = (spent - f.infra_capital_m) / c.share;
        let commitments = gross + ops.contract;
        for j in t * 12..(t + 1) * 12 {
            let m = &b.months[j];
            let r = &b.treasury[j];
            for (paid, annual) in [
                (m.capital_m, spent),
                (m.programme_machinery_m, imports),
                (m.programme_renewal_m, renewal),
                (m.programme_training_m, gross * p.training_share),
                (m.programme_overlap_m, gross * p.overlap_share),
                (m.programme_protection_m, gross * p.protection_share),
                (m.programme_operations_m, ops.operations),
                (m.programme_exports_m, ops.visits + ops.digital),
                (m.project_interest_m, ops.interest),
                (m.programme_dividend_m, ops.dividends),
                (m.programme_reserve_m, ops.reserve),
                (m.programme_draw_m, ops.draw),
                (m.programme_deposit_m, ops.deposit),
                (
                    r.commitments_m,
                    commitments + f.infra_interest_m + f.infra_paid_m,
                ),
                (r.new_credit_m, (spent + renewal) * p.credit_fraction),
                (r.repaid_credit_m, expired * p.credit_fraction),
            ] {
                ensure!(
                    close(paid * 12., annual),
                    "project settlement {y}/{} {} vs {annual}",
                    m.month,
                    paid * 12.
                );
            }
            ensure!(
                close(
                    m.programme_net_jobs,
                    ops.jobs
                        - commitments * p.legacy_jobs_m
                        - b.years[(y - 2027) as usize].outage_jobs
                ),
                "project employment {y}"
            );
        }
    }
    ensure!(
        count == b.firms.len() && retired == b.retirements.len(),
        "duplicate or orphan operator or retirement"
    );
    for s in &b.supply {
        ensure!(
            close(
                s.domestic + s.imported,
                s.home_use + s.exports + s.inventory_change
            ) && s.home_use >= -1e-7
                && s.domestic <= s.capacity + 1e-6
                && s.need.map(|n| (n - s.home_use).max(0.)) == s.unmet,
            "physical supply {} {}",
            s.product,
            s.year
        );
    }
    Ok(())
}

#[derive(Serialize, Default)]
pub struct Region {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub area: String,
    pub vulnerability: f64,
    pub account: String,
    pub residents_2024: f64,
    pub allocation_m: f64,
    pub net_jobs: f64,
    pub service_transfer_m: f64,
    pub regional_own_m: f64,
    pub contract_m: f64,
    pub incremental_tax_m: f64,
    pub water_change_mm3: f64,
    pub load_change_gwh: f64,
    pub pv_gwh: f64,
    pub city_cash_m: f64,
    pub household_change_m: f64,
    pub chain_jobs: f64,
    pub chain_capital_m: f64,
    pub infrastructure_m: f64,
    pub service_usd_person: f64,
    pub model_people: f64,
    pub model_households: f64,
    pub guarantee_paid_m: f64,
    pub joint_access: Option<f64>,
    pub rights: &'static str,
    pub ownership: f64,
}
/// Spatial incidence of the integrated programme. Municipal bills are
/// already included in public services. No separate transit order, recycling
/// chain or regional credit facility is financed under these terms. Allocated
/// payments cannot establish linked access at the household level.
pub fn regions(country: &crate::engine::Country, b: &mut Ledger) -> Result<()> {
    let d = &country.inputs;
    let c = &d.projects;
    let wage = country
        .grid
        .economy
        .annual_wage_usd
        .unwrap_or(d.fiscal.wage);
    let kri = c
        .areas
        .iter()
        .filter(|a| a.account == "KRI")
        .map(|a| a.residents)
        .sum::<f64>();
    ensure!(
        kri > 0. && b.programme_regions.is_empty(),
        "invalid geographic allocation"
    );
    let eq = |a: f64, z: f64| (a - z).abs() <= 1e-6 + 1e-12 * z.abs();
    for (t, y) in b.years.iter().enumerate() {
        let year = y.year;
        let firms = || b.firms.iter().filter(|r| r.year == year);
        let m = &b.months[12 * t..12 * (t + 1)];
        let services = b.treasury[12 * t..12 * (t + 1)]
            .iter()
            .map(|r| r.services_m)
            .sum::<f64>();
        let guarantee = m
            .iter()
            .map(|r| r.current_issue_m + r.claim_issue_m)
            .sum::<f64>();
        let legacy =
            firms().map(|r| r.jobs + r.install_jobs).sum::<f64>() - m[0].programme_net_jobs;
        let common = b.equipment[t].saved_m
            + m.iter()
                .map(|r| r.programme_protection_m + r.programme_dividend_m + r.food_rebate_m)
                .sum::<f64>()
            + crate::wallets::Relief::invoices(country, firms()).total();
        for (j, a) in c.areas.iter().enumerate() {
            let share = a.residents / d.fiscal.census;
            let mut row = Region {
                year,
                area: a.area.clone(),
                account: a.account.clone(),
                vulnerability: a.vulnerability,
                residents_2024: a.residents,
                package: "integrated",
                scenario: "reference",
                rights: "limited",
                ownership: 1.,
                net_jobs: -legacy * share,
                city_cash_m: if a.area == "Baghdad" {
                    d.utilities.city_cash_m(t)
                } else {
                    0.
                },
                service_transfer_m: services * share,
                regional_own_m: if a.account == "KRI" {
                    c.policy.kri_local_revenue_m * a.residents / kri
                } else {
                    0.
                },
                model_people: y.residents_m * 1e6 * share,
                model_households: b.provision[t * 12].households_m * 1e6 * share,
                guarantee_paid_m: guarantee * share,
                ..Default::default()
            };
            for r in firms() {
                let w = c.lines[IDS
                    .iter()
                    .position(|id| *id == r.id)
                    .context("unknown installation")?]
                .weights[j];
                row.net_jobs += w * (r.jobs + r.install_jobs);
                row.allocation_m += w * r.committed_m;
                row.incremental_tax_m += w * r.tax;
                row.contract_m += w * r.contract;
                row.water_change_mm3 += w * (r.wash - r.water_saved - r.desal);
                row.load_change_gwh += w * (r.process - r.saving);
                row.pv_gwh += w * r.solar;
                row.household_change_m += w * r.worker;
            }
            row.household_change_m += share * common + row.net_jobs * wage / 1e6;
            row.service_usd_person =
                (row.service_transfer_m + row.regional_own_m) * 1e6 / row.model_people;
            b.programme_regions.push(row);
        }
        let sum = |f: fn(&Region) -> f64| b.programme_regions[t * 18..].iter().map(f).sum::<f64>();
        ensure!(
            eq(sum(|r| r.allocation_m), m[0].capital_m * 12.)
                && eq(sum(|r| r.net_jobs), m[0].programme_net_jobs)
                && eq(sum(|r| r.contract_m), m[0].contract_paid_m * 12.)
                && eq(sum(|r| r.service_transfer_m), services)
                && eq(sum(|r| r.regional_own_m), c.policy.kri_local_revenue_m)
                && eq(sum(|r| r.guarantee_paid_m), guarantee)
                && eq(sum(|r| r.model_people), y.residents_m * 1e6)
                && eq(
                    sum(|r| r.model_households),
                    b.provision[t * 12].households_m * 1e6
                ),
            "geographic programme totals {year}"
        );
    }
    Ok(())
}
