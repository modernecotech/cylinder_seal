//! Domestic tenders, staffed local repair offers and machine-tool vintages.
//! Money in constant USD bn except where a field specifies another unit.
use crate::{
    data,
    engine::{Ledger, Year},
    industry::Bids,
    inputs::{Economy, Inputs, Supplier},
    production::{Capital, fill},
    utilities::{Dispatch, Month},
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap as Map, path::Path};
const N: usize = 15;
const MODES: [&str; 4] = ["import", "assemble", "manufacture", "independent"];
const TOOLS: &str = "Precision machine tools";
const DRIVES: &str = "Electrical drives and cooling";
#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Default)]
#[serde(rename_all = "snake_case")]
pub enum Procurement {
    Import,
    Assembly,
    #[default]
    Managed,
}
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(default, deny_unknown_fields)]
pub struct Policy {
    pub procurement: Procurement,
    pub anticipate: bool,
    pub priority: bool,
    pub machining: f64,
    pub rival_price: f64,
    pub parts: f64,
    pub chips: f64,
    pub software: f64,
}
impl Default for Policy {
    fn default() -> Self {
        Self {
            procurement: Default::default(),
            anticipate: true,
            priority: true,
            machining: 1.,
            rival_price: 1.,
            parts: 1.,
            chips: 1.,
            software: 1.,
        }
    }
}
#[derive(Deserialize)]
pub struct Profile {
    name: String,
    products: Vec<String>,
    terms: [f64; 8],
}
#[derive(Deserialize)]
struct Rules {
    screen_exports: bool,
    irrigation_share: f64,
    power_cost: f64,
    freight_cost: f64,
}
#[derive(Deserialize)]
struct Entry(
    String,
    String,
    f64,
    String,
    Option<String>,
    String,
    f64,
    f64,
);
#[derive(Deserialize)]
struct Offers {
    profiles: Vec<Profile>,
    policy: Rules,
    domestic: Vec<Entry>,
    recipes: Vec<Map<String, f64>>,
}
#[derive(Deserialize)]
struct Equipment {
    products: Products,
    routes: Map<String, Route>,
}
#[derive(Deserialize)]
struct Products {
    machinery: Spec,
}
#[derive(Deserialize)]
struct Spec {
    quantity: f64,
    capital_m: f64,
    life: f64,
    gwh: f64,
    mm3: f64,
    dependencies: Map<String, f64>,
}
#[derive(Deserialize)]
struct Route {
    life: f64,
    power: f64,
    availability: f64,
    parts: f64,
    chips: f64,
    software: f64,
}
struct Product {
    quote: Supplier,
    area: String,
    parent: String,
    resource: String,
    machine: bool,
    price: f64,
    water: f64,
    terms: [f64; 8],
    food: bool,
}
pub struct Catalogue {
    profiles: Vec<Profile>,
    lines: Vec<Product>,
    recipes: [[f64; N]; 10],
    split: [f64; 2],
    policy: Rules,
    spec: Spec,
    years: [u32; 4],
    factor: [f64; 4],
    power: [f64; 4],
    tools: usize,
    drives: usize,
    tool_bill: f64,
    drive_bill: f64,
    hours: f64,
}
impl Catalogue {
    pub fn read(root: &Path, e: &Economy) -> Result<Self> {
        let v = &e.machines;
        ensure!(
            v.machining > 0.
                && v.machining.is_finite()
                && v.rival_price > 0.
                && v.rival_price.is_finite()
                && [v.parts, v.chips, v.software]
                    .iter()
                    .all(|k| (0.0..=1.).contains(k)),
            "invalid machine terms"
        );
        let o: Offers = serde_json::from_slice(&data::read(root.join("competition.json"))?)?;
        let a: Equipment = serde_json::from_slice(&data::read(root.join("machine_routes.json"))?)?;
        let mut quotes = data::load::<Supplier>(root, "supplier_bids")?;
        ensure!(
            quotes.len() == N && o.domestic.len() == N && o.recipes.len() == 10,
            "incomplete supplier offers"
        );
        let mut split = [0.; 2];
        let mut lines = Vec::new();
        for Entry(name, channel, pct, parent, resource, area, price, water) in &o.domestic {
            let key = quotes
                .iter()
                .position(|q| q.line == *name)
                .context("missing service offer")?;
            let quote = quotes.swap_remove(key);
            ensure!(
                quote.lot_usd > 0.
                    && quote.fee_usd > 0.
                    && (0.0..=1.).contains(&quote.input_share)
                    && *price > 0.
                    && *water >= 0.
                    && *pct > 0.
                    && matches!(channel.as_str(), "machines" | "household"),
                "invalid supplier terms"
            );
            let profile = o
                .profiles
                .iter()
                .find(|p| p.products.contains(parent))
                .context("missing cost profile")?;
            let machine = channel == "machines";
            split[machine as usize] += pct / 100.;
            lines.push(Product {
                quote,
                area: area.clone(),
                parent: parent.clone(),
                resource: resource.clone().unwrap_or_default(),
                machine,
                price: *price,
                water: *water,
                terms: profile.terms,
                food: profile.name == "Food and growing systems",
            });
        }
        let mut recipes = [[0.; N]; 10];
        for (k, r) in o.recipes.iter().enumerate() {
            let mut total = [0.; 2];
            for (name, &value) in r {
                let i = lines
                    .iter()
                    .position(|l| l.quote.line == *name)
                    .context("unknown supplier in purchase recipe")?;
                ensure!(value > 0., "negative recipe");
                recipes[k][i] = value;
                total[lines[i].machine as usize] += value;
            }
            for (i, l) in lines.iter().enumerate() {
                let j = l.machine as usize;
                ensure!(
                    total[j] > 0. && split[j] <= 1.,
                    "missing or overlapping bids"
                );
                recipes[k][i] *= split[j] / total[j];
            }
        }
        let tools = lines
            .iter()
            .position(|l| l.quote.line == TOOLS)
            .context("no precision line")?;
        let drives = lines
            .iter()
            .position(|l| l.quote.line == DRIVES)
            .context("no drive line")?;
        let kit = e.capital_import_share;
        let tool_bill = 1.5 * kit * o.domestic[tools].2 / 100. * v.machining;
        let drive_bill = 1.5 * kit * o.domestic[drives].2 / 100.;
        let spec = a.products.machinery;
        let hours = tool_bill * spec.quantity * 1e6 / spec.capital_m;
        let (mut years, mut factor, mut power) = ([0; 4], [0.; 4], [0.; 4]);
        for (i, mode) in MODES.iter().enumerate() {
            let r = a.routes.get(*mode).context("missing machine route")?;
            years[i] = (spec.life * r.life).round_ties_even() as u32;
            power[i] = r.power;
            let mut loss: f64 = 0.;
            for (name, route, available) in [
                ("parts", r.parts, v.parts),
                ("chips", r.chips, v.chips),
                ("software", r.software, v.software),
            ] {
                loss = loss.max(spec.dependencies[name] * route * (1. - available));
            }
            factor[i] = r.availability * (1. - loss).max(0.);
        }
        Ok(Self {
            lines,
            recipes,
            split,
            policy: o.policy,
            profiles: o.profiles,
            spec,
            years,
            factor,
            power,
            tools,
            drives,
            tool_bill,
            drive_bill,
            hours,
        })
    }
}
#[derive(Serialize, Default, Clone)]
pub struct Bid {
    pub year: u32,
    pub line: String,
    pub area: String,
    pub resource: String,
    pub channel: &'static str,
    pub parent: String,
    pub ratio: f64,
    pub decision: &'static str,
    pub requested_bn: f64,
    pub open_bn: f64,
    pub filled_bn: f64,
    pub saved_fx_bn: f64,
    pub water_mm3: f64,
    pub capital_bn: f64,
    pub premium_bn: f64,
    pub installed_next_bn: f64,
    pub due_year: u32,
    pub lot_usd: f64,
    pub foreign_usd: f64,
    pub iraqi_usd: f64,
    pub fee_usd: f64,
    pub foreign_total_usd: f64,
    pub direct_total_usd: f64,
    pub supported_total_usd: f64,
    pub paperwork_hours: f64,
    pub downtime_days: f64,
    pub direct_share: f64,
    pub extra_share: f64,
    pub extra_benefit_usd: f64,
    pub break_even_usd: f64,
    pub local_inputs_bn: f64,
    pub direct_value_bn: f64,
    pub booked_bn: f64,
    pub called_bn: f64,
    pub supported_bn: f64,
    pub buyer_benefit_bn: f64,
    pub next_booked_bn: f64,
    pub desk_paid_bn: f64,
}
#[derive(Serialize, Default, Clone)]
pub struct Machine {
    pub year: u32,
    pub line: String,
    pub area: String,
    pub requested_bn: f64,
    pub delivered_bn: f64,
    pub made_on_iraqi_tools_bn: f64,
    pub hours_per_m: f64,
    pub available_bn: f64,
    pub available_h: f64,
    pub full_gwh: f64,
    pub full_mm3: f64,
    pub import_capacity_bn: f64,
    pub assemble_capacity_bn: f64,
    pub manufacture_capacity_bn: f64,
    pub independent_capacity_bn: f64,
    pub tool_h: f64,
    pub power_gwh: f64,
    pub water_mm3: f64,
    pub utility_short_bn: f64,
    pub retired_bn: f64,
    pub forecast_bn: f64,
    pub capital_bn: f64,
    pub installed_next_bn: f64,
    pub hardware_bn: f64,
    pub hardware_fx_bn: f64,
    pub tool_orders_bn: f64,
    pub tool_local_bn: f64,
    pub tool_import_bn: f64,
    pub tool_parts_bn: f64,
    pub tool_fx_bn: f64,
    pub drive_orders_bn: f64,
    pub drive_local_bn: f64,
    pub import_next_bn: f64,
    pub assemble_next_bn: f64,
    pub manufacture_next_bn: f64,
    pub independent_next_bn: f64,
}
struct Lot {
    year: u32,
    mode: usize,
    rated: f64,
}
#[derive(Default)]
struct Line {
    rate: f64,
    stock: f64,
    prior: Option<f64>,
    lots: Vec<Lot>,
    sale: Bid,
    plant: Machine,
}
#[derive(Clone, Copy, Default)]
pub struct Site {
    pub(crate) route: f64,
    pub(crate) outage: f64,
    pub(crate) solar: f64,
    pub(crate) scarcity: f64,
    pub(crate) digital: f64,
    pub(crate) cold: f64,
}
#[derive(Clone, Copy, Default)]
pub struct Terms {
    pub fixed: f64,
    pub external: f64,
    pub freight: f64,
    pub power: f64,
    pub water: f64,
    pub saving: f64,
    pub rival: f64,
}
impl Terms {
    pub fn delivered(self, base: f64) -> f64 {
        ((1. - self.fixed) * base
            + self.fixed * self.external
            + self.freight
            + self.power
            + self.water
            - self.saving)
            .max(0.)
            / self.rival
    }
}
impl Catalogue {
    pub fn terms(&self, product: &str) -> Option<usize> {
        self.profiles
            .iter()
            .position(|profile| profile.products.iter().any(|s| s == product))
    }
    pub fn screen(&self) -> bool {
        self.policy.screen_exports
    }
    pub fn quote(&self, profile: Option<usize>, s: Site, rival: f64, prior: f64) -> Terms {
        let Some(i) = profile else {
            return Terms {
                rival: 1.,
                ..Terms::default()
            };
        };
        let p = &self.profiles[i];
        let [
            fixed,
            external,
            freight,
            energy,
            water,
            local,
            corridor,
            tech,
        ] = p.terms;
        Terms {
            fixed,
            external,
            rival,
            freight: (freight * self.policy.freight_cost - corridor * s.route).max(0.),
            power: energy * (self.policy.power_cost * (1. + 2. * s.outage - 0.25 * s.solar) - 1.),
            water: water * s.scarcity,
            saving: local * prior
                + tech * s.digital
                + if p.name == "Food and growing systems" {
                    0.06 * s.cold
                } else {
                    0.
                },
        }
    }
}
pub struct Industry {
    pub site: Site,
    lines: Vec<Line>,
    sequence: [usize; N],
    water: f64,
    desk: bool,
}
#[derive(Default)]
pub struct Delivery {
    pub reserved: Bids,
    pub made: Bids,
    pub requested: f64,
    pub gwh: f64,
    pub mm3: f64,
    pub hours: f64,
    pub farm: f64,
    pub power: f64,
    pub water: f64,
}
fn interval(premium: f64, advantage: f64) -> (f64, f64) {
    if advantage == 0. {
        return (0., if premium <= 0. { 2. } else { 0. });
    }
    let x = (premium / advantage).clamp(0., 2.);
    if advantage > 0. { (x, 2.) } else { (0., x) }
}
fn quote(s: &Supplier, r: f64, rival: f64, route: f64, network: f64, desk: bool) -> Bid {
    let hours = s.local_hours + network * (s.desk_hours - s.local_hours);
    let days = s.local_days + route * (s.covered_days - s.local_days);
    let abroad = s.foreign_hours * 10. + s.foreign_days * s.day_usd;
    let local = s.local_hours * 10. + s.local_days * s.day_usd;
    let covered = hours * 10. + days * s.day_usd;
    let foreign = s.lot_usd * rival;
    let premium = foreign * (r - 1.);
    let (a, b) = interval(premium, abroad - local);
    let (c, d) = interval(premium + s.fee_usd, abroad - covered);
    let (low, high) = (a.max(c), b.min(d));
    let overlap = (high - low).max(0.);
    let length = if desk { (d - c - overlap).max(0.) } else { 0. };
    let mean = if length > 1e-12 {
        ((d - c) * (d + c) - overlap * (low + high)) / (2. * length)
    } else {
        0.
    };
    Bid {
        lot_usd: s.lot_usd,
        ratio: r,
        foreign_usd: foreign,
        iraqi_usd: foreign * r,
        fee_usd: s.fee_usd,
        foreign_total_usd: foreign + abroad,
        direct_total_usd: foreign * r + local,
        supported_total_usd: foreign * r + s.fee_usd + covered,
        paperwork_hours: hours,
        downtime_days: days,
        direct_share: (b - a) / 2.,
        extra_share: length / 2.,
        extra_benefit_usd: ((abroad - covered) * mean - premium - s.fee_usd).max(0.),
        break_even_usd: foreign + abroad - covered - s.fee_usd,
        ..Default::default()
    }
}
impl Industry {
    pub fn new(desk: bool) -> Self {
        Self {
            lines: (0..N).map(|_| Line::default()).collect(),
            sequence: std::array::from_fn(|i| i),
            water: 0.,
            site: Site::default(),
            desk,
        }
    }
    pub fn link(&self, d: &crate::inputs::Inputs, capital: &mut crate::production::Capital) {
        for (l, p) in self.lines.iter().zip(&d.suppliers.lines) {
            if let Some(index) = d.lines.iter().position(|x| x.name == p.parent) {
                capital.supplier_experience(index, l.sale.requested_bn, l.sale.filled_bn);
            }
        }
    }
    pub fn open(
        &mut self,
        d: &Inputs,
        e: &Economy,
        capital: &Capital,
        dispatch: &Dispatch,
        year: u32,
        mix: &[f64; 10],
    ) {
        let c = &d.suppliers;
        let ready = |k| {
            let i = d.sites.iter().position(|s| s.id == k).unwrap();
            let site = &capital.sites.assets[i];
            fill(site.installed, site.target)
        };
        let route = (ready("roads") + ready("rail")) / 2.;
        let digital = ready("digital");
        let cold = ready("food");
        let sum = |f: fn(&Month) -> f64| dispatch.months.iter().map(f).sum::<f64>();
        // Quote against the network when the tender opens. It already runs
        // task machinery. Later shift purchases cannot improve this quote.
        let load = sum(|m| m.initial_load_gwh + m.task_surplus_gwh);
        let outage = 1. - fill(sum(|m| m.initial_served_gwh + m.task_gwh), load);
        let solar = fill(
            sum(|m| {
                (m.programme_solar_gwh + m.commissioned_gwh - m.curtailed_gwh - m.shifted_gwh)
                    .max(0.)
            }),
            load,
        );
        // Water pressure compares demand before rationing to the accessible
        // flow after ecological releases and the seasonal abstraction plan.
        let scarcity = ((sum(|m| {
            let accessible = (m.fresh_mm3 - m.eco_mm3).min(m.water_schedule_mm3);
            let net = m.municipal_need_mm3 + m.process_need_mm3 + m.farm_need_mm3
                - m.reused_mm3
                - m.programme_desal_mm3;
            if accessible > 0. {
                net / accessible
            } else if net > 0. {
                f64::INFINITY
            } else {
                0.
            }
        }) / 12.
            - 0.75)
            * 4.)
            .clamp(0., 1.);
        self.site = Site {
            route,
            outage,
            solar,
            scarcity,
            digital,
            cold,
        };
        self.water = 0.;
        for (i, l) in self.lines.iter_mut().enumerate() {
            let q = &c.lines[i];
            let [_, _, freight, energy, water, local, corridor, tech] = q.terms;
            let prior = if l.sale.requested_bn > 0. {
                l.sale.filled_bn / l.sale.requested_bn
            } else {
                0.
            };
            let cost = q.price + freight * (c.policy.freight_cost - 1.) / 2.
                - corridor * route / 2.
                + energy * (c.policy.power_cost * (1. + 2. * outage - 0.25 * solar) - 1.)
                + water * scarcity
                - local * prior
                - tech * digital
                - if q.food { 0.06 * cold } else { 0. };
            let ratio = cost.max(0.) / e.machines.rival_price
                + if q.machine {
                    (e.machines.machining - 1.) * c.tool_bill / e.machines.machining / 1.5
                } else {
                    0.
                };
            let booked = l.sale.next_booked_bn;
            l.sale = quote(
                &q.quote,
                ratio,
                e.machines.rival_price,
                route,
                digital,
                self.desk,
            );
            l.sale.booked_bn = booked;
            l.sale.open_bn = l.stock;
            l.rate = c.recipes.iter().zip(mix).map(|(r, w)| r[i] * w).sum();
            if q.machine {
                let m = &mut l.plant;
                *m = Machine {
                    year,
                    hours_per_m: c.hours,
                    ..Default::default()
                };
                let mut capacity = [0.; 4];
                for lot in &l.lots {
                    let j = lot.mode;
                    let productive =
                        lot.rated * c.factor[j] * (1. - 0.012 * (year - lot.year - 1) as f64);
                    let units = productive * c.tool_bill * 1000. / c.spec.capital_m;
                    capacity[j] += productive;
                    m.full_gwh += units * c.spec.gwh * c.power[j];
                    m.full_mm3 += units * c.spec.mm3;
                }
                m.available_bn = capacity.iter().sum();
                m.available_h = m.available_bn * c.hours * 1000.;
                [
                    m.import_capacity_bn,
                    m.assemble_capacity_bn,
                    m.manufacture_capacity_bn,
                    m.independent_capacity_bn,
                ] = capacity;
            }
        }
        self.sequence.sort_by(|&a, &b| {
            self.lines[a]
                .sale
                .ratio
                .total_cmp(&self.lines[b].sale.ratio)
                .then_with(|| c.lines[a].quote.line.cmp(&c.lines[b].quote.line))
        });
    }

    pub fn supply(&mut self, c: &Catalogue, b: Bids, idle: f64, u: &Month, care: f64) -> Delivery {
        let power = (u.task_room_gwh - u.task_gwh - u.shifted_gwh - care).max(0.);
        let water = (u.task_room_mm3 - u.task_water_mm3)
            .min(u.spill_mm3)
            .max(0.);
        let farm = u.farm_mm3 * c.policy.irrigation_share;
        let mut z = Delivery {
            reserved: Bids {
                household: b.household * c.split[0],
                machines: b.machines * c.split[1],
                ..Default::default()
            },
            power,
            water,
            ..Default::default()
        };
        let mut room = idle.max(0.);
        self.water += farm;
        for i in self.sequence {
            let l = &mut self.lines[i];
            let q = &c.lines[i];
            let s = &mut l.sale;
            let order = if q.machine { b.machines } else { b.household } * l.rate;
            s.requested_bn += order;
            let direct = order * s.direct_share;
            let assisted = (order * s.extra_share).min(s.booked_bn / 12.);
            s.called_bn += assisted;
            let mut qty = (direct + assisted).min(room).min(l.stock / 12.);
            if q.machine {
                let m = &mut l.plant;
                qty = qty.min(m.available_bn / 12.);
                if qty > 0. {
                    let part = qty / m.available_bn;
                    z.requested += m.full_gwh * part;
                    let f = part
                        .min(fill(power - z.gwh, m.full_gwh))
                        .min(fill(water - z.mm3, m.full_mm3));
                    z.gwh += f * m.full_gwh;
                    z.mm3 += f * m.full_mm3;
                    z.hours += f * m.available_h;
                    m.power_gwh += f * m.full_gwh;
                    m.water_mm3 += f * m.full_mm3;
                    m.tool_h += f * m.available_h;
                    m.utility_short_bn += (qty - f * m.available_bn).max(0.);
                    qty = f * m.available_bn;
                }
                z.made.machines += qty;
            } else {
                if q.water > 0. {
                    qty = qty.min((farm - z.farm).max(0.) / (q.water * 1000.));
                    z.farm += qty * q.water * 1000.;
                }
                z.made.household += qty;
            }
            room = (room - qty).max(0.);
            s.filled_bn += qty;
            s.supported_bn += (qty - direct).max(0.).min(assisted);
        }
        z
    }
    #[allow(clippy::too_many_arguments)]
    pub fn invest<const DETAIL: bool>(
        &mut self,
        c: &Catalogue,
        e: &Economy,
        y: &Year,
        awards: &mut Awards,
        wear: f64,
        budget: f64,
        service_budget: f64,
        other_kit: f64,
        b: &mut Ledger,
    ) {
        let year = y.year;
        let mut left = budget;
        let mut service = if self.desk {
            service_budget.max(0.)
        } else {
            0.
        };
        awards.desk_available_bn = service;
        awards.water_allocation_mm3 = self.water;
        let local = 1. - e.tool_raw_share - e.tool_advanced_share;
        let mut water = self.water;
        for (i, l) in self.lines.iter_mut().enumerate() {
            l.stock *= wear;
            water -= l.stock * c.lines[i].water * 1000.;
            if c.lines[i].machine {
                let m = &mut l.plant;
                l.stock = 0.;
                l.lots.retain_mut(|v| {
                    v.rated *= wear;
                    if v.year + c.years[v.mode] == year {
                        m.retired_bn += v.rated;
                        false
                    } else {
                        l.stock += v.rated;
                        true
                    }
                });
                let current = l.sale.requested_bn;
                m.forecast_bn = if e.machines.anticipate {
                    (2. * current - l.prior.unwrap_or(current)).max(0.)
                } else {
                    current
                };
                l.prior = Some(current);
            }
        }
        let free = if y.source_machines_orders_bn > 0. {
            (1. - other_kit / y.source_machines_orders_bn).max(0.)
        } else {
            0.
        };
        let mut fit_kit = if c.tool_bill > 0. && c.drive_bill > 0. {
            free * (self.lines[c.tools].sale.requested_bn / c.tool_bill)
                .min(self.lines[c.drives].sale.requested_bn / c.drive_bill)
        } else {
            0.
        };
        if e.machines.priority {
            self.sequence
                .sort_by_key(|&i| i != c.tools && i != c.drives);
        }
        for i in self.sequence {
            let q = &c.lines[i];
            let l = &mut self.lines[i];
            let s = &mut l.sale;
            let orders = if q.machine {
                l.plant.forecast_bn
            } else {
                s.requested_bn
            };
            let direct = orders * s.direct_share;
            let additional = (orders * s.extra_share).min(service * s.lot_usd / s.fee_usd);
            let target = direct + additional;
            let demand = (target - l.stock).max(0.);
            let cost = 1.5 * s.ratio;
            let mut cap = 0.;
            s.decision = if target <= 0. {
                "No winning order or service budget"
            } else if year >= 2050 && !q.machine {
                "Beyond horizon"
            } else if q.machine
                && (fit_kit <= 0.
                    || c.tool_bill + c.drive_bill > cost
                    || (i == c.tools && e.machines.procurement == Procurement::Import))
            {
                "No domestic tooling bid"
            } else if demand < 1e-10 {
                "No uncovered order"
            } else if q.water > 0. && water < 1e-8 {
                "Water committed"
            } else if left < 1e-10 {
                "Budget committed"
            } else {
                cap = demand.min(left / cost);
                if q.machine {
                    cap = cap.min(fit_kit);
                    fit_kit = (fit_kit - cap).max(0.)
                }
                if q.water > 0. {
                    cap = cap.min(water / (1000. * q.water))
                }
                if self.desk {
                    if l.stock + cap > direct + 1e-10 {
                        "Competitive with support"
                    } else {
                        "Direct bid"
                    }
                } else if s.ratio > 1. {
                    "Domestic allowance"
                } else {
                    "At or below parity"
                }
            };
            l.stock += cap;
            water = (water - cap * 1000. * q.water).max(0.);
            s.capital_bn = cap * cost;
            left = (left - s.capital_bn).max(0.);
            s.installed_next_bn = cap;
            s.saved_fx_bn = s.filled_bn * local;
            s.premium_bn = (s.capital_bn - 1.5 * cap).max(0.);
            s.water_mm3 = s.filled_bn * q.water * 1000.;
            s.next_booked_bn = additional.min((l.stock - direct).max(0.));
            s.desk_paid_bn = s.next_booked_bn * s.fee_usd / s.lot_usd;
            service = (service - s.desk_paid_bn).max(0.);
            s.buyer_benefit_bn = s.supported_bn * s.extra_benefit_usd / s.lot_usd;
            s.local_inputs_bn = s.saved_fx_bn * q.quote.input_share;
            s.direct_value_bn = s.saved_fx_bn - s.local_inputs_bn;
            awards.dedicated_water_mm3 += s.water_mm3;
            awards.dedicated_bn += s.capital_bn;
            awards.dedicated_premium_bn += s.premium_bn;
            awards.dedicated_fx_bn += s.saved_fx_bn;
            awards.desk_paid_bn += s.desk_paid_bn;
            if DETAIL {
                s.year = year;
                s.due_year = year + 1;
                s.line = q.quote.line.clone();
                s.area = q.area.clone();
                s.resource = q.resource.clone();
                s.parent = q.parent.clone();
                s.channel = if q.machine { "machines" } else { "household" };
                b.domestic_bids.push(s.clone());
            }
        }
        let ratio = |i: usize| {
            let s = &self.lines[i].sale;
            if s.requested_bn > 0. {
                (s.filled_bn / s.requested_bn).min(1.)
            } else {
                0.
            }
        };
        let tools = ratio(c.tools);
        let drives = ratio(c.drives);
        let paired = if e.machines.procurement == Procurement::Managed {
            tools.min(drives)
        } else {
            0.
        };
        let modes = [
            1. - tools,
            tools - paired,
            paired * (1. - y.managed_share),
            paired * y.managed_share,
        ];
        for (i, q) in c.lines.iter().enumerate().filter(|(_, q)| q.machine) {
            let l = &mut self.lines[i];
            let s = &l.sale;
            let m = &mut l.plant;
            let installed = s.installed_next_bn;
            for (mode, share) in modes.iter().enumerate() {
                let rated = installed * share;
                if rated > 0. {
                    l.lots.push(Lot { year, mode, rated });
                }
            }
            if DETAIL {
                m.line = q.quote.line.clone();
                m.area = q.area.clone();
                m.requested_bn = s.requested_bn;
                m.delivered_bn = s.filled_bn;
                m.made_on_iraqi_tools_bn = if m.available_bn > 0. {
                    s.filled_bn * (m.available_bn - m.import_capacity_bn).max(0.) / m.available_bn
                } else {
                    0.
                };
                m.capital_bn = s.capital_bn;
                m.installed_next_bn = installed;
                m.tool_orders_bn = installed * c.tool_bill;
                m.drive_orders_bn = installed * c.drive_bill;
                m.tool_local_bn = m.tool_orders_bn * tools;
                m.drive_local_bn = m.drive_orders_bn * drives;
                m.hardware_bn = m.tool_orders_bn + m.drive_orders_bn;
                m.hardware_fx_bn = m.hardware_bn - (m.tool_local_bn + m.drive_local_bn) * local;
                m.tool_import_bn = m.tool_orders_bn - m.tool_local_bn;
                m.tool_parts_bn = m.tool_local_bn * (1. - local);
                m.tool_fx_bn = m.tool_import_bn + m.tool_parts_bn;
                [
                    m.import_next_bn,
                    m.assemble_next_bn,
                    m.manufacture_next_bn,
                    m.independent_next_bn,
                ] = modes.map(|v| v * installed);
                b.machine_tools.push(m.clone());
            }
        }
    }
}

#[derive(Default)]
pub struct Awards {
    pub dedicated_bn: f64,
    pub dedicated_fx_bn: f64,
    pub dedicated_premium_bn: f64,
    pub dedicated_water_mm3: f64,
    pub water_allocation_mm3: f64,
    pub desk_available_bn: f64,
    pub desk_paid_bn: f64,
}
impl Awards {
    pub fn post(self, y: &mut Year) {
        y.dedicated_bn = self.dedicated_bn;
        y.dedicated_fx_bn = self.dedicated_fx_bn;
        y.dedicated_premium_bn = self.dedicated_premium_bn;
        y.dedicated_water_mm3 = self.dedicated_water_mm3;
        y.water_allocation_mm3 = self.water_allocation_mm3;
        y.desk_available_bn = self.desk_available_bn;
        y.desk_paid_bn = self.desk_paid_bn;
    }
}

pub fn audit(c: &Catalogue, e: &Economy, b: &Ledger) -> Result<()> {
    let eq = |x: f64, y: f64| (x - y).abs() < 1e-6 + 1e-11 * y.abs();
    let fits = |x: f64, y: f64| x >= -1e-7 && (x <= y || eq(x, y));
    ensure!(
        b.domestic_bids.len() == b.years.len() * N && b.machine_tools.len() == b.years.len() * 6,
        "incomplete supplier accounts"
    );
    let share = 1. - e.tool_raw_share - e.tool_advanced_share;
    let mut stocks = [0.; N];
    let mut booked = [0.; N];
    let mut vintages: Vec<Vec<Lot>> = (0..N).map(|_| Vec::new()).collect();
    for (t, y) in b.years.iter().enumerate() {
        let year = y.year;
        let bids = &b.domestic_bids[t * N..(t + 1) * N];
        let plants = &b.machine_tools[t * 6..(t + 1) * 6];
        let period = &b.months[t * 12..(t + 1) * 12];
        let sum = |f: fn(&crate::engine::Month) -> f64| period.iter().map(f).sum::<f64>();
        let total = |f: fn(&Bid) -> f64| bids.iter().map(f).sum::<f64>();
        let machines = |f: fn(&Machine) -> f64| plants.iter().map(f).sum::<f64>();
        let wear = 1. - 0.05 * (1. - fill(y.renewal_paid_bn, y.upkeep_bn));
        let (mut domestic, mut orders) = ([0.; 2], [0.; 2]);
        for (i, l) in c.lines.iter().enumerate() {
            let r = bids
                .iter()
                .find(|r| r.line == l.quote.line)
                .context("missing domestic line")?;
            ensure!(
                r.year == year
                    && r.due_year == year + 1
                    && eq(r.open_bn, stocks[i])
                    && eq(r.booked_bn, booked[i])
                    && fits(r.filled_bn, r.open_bn.min(r.requested_bn))
                    && fits(r.supported_bn, r.called_bn)
                    && fits(r.called_bn, r.booked_bn)
                    && fits(r.direct_share + r.extra_share, 1.)
                    && eq(r.desk_paid_bn, r.next_booked_bn * r.fee_usd / r.lot_usd)
                    && eq(r.saved_fx_bn, r.filled_bn * share)
                    && eq(r.local_inputs_bn + r.direct_value_bn, r.saved_fx_bn)
                    && eq(r.capital_bn, r.installed_next_bn * r.ratio * 1.5),
                "supplier finance {} {year}",
                r.line
            );
            let slot = l.machine as usize;
            domestic[slot] += r.filled_bn;
            orders[slot] += r.requested_bn;
            booked[i] = r.next_booked_bn;
            stocks[i] = stocks[i] * wear + r.installed_next_bn;
            if !l.machine {
                continue;
            }
            let m = plants
                .iter()
                .find(|m| m.line == r.line)
                .context("missing machine contract")?;
            let mut capacity = [0.; 4];
            let mut retired = 0.;
            vintages[i].retain_mut(|v| {
                let j = v.mode;
                capacity[j] += v.rated * c.factor[j] * (1. - 0.012 * (year - v.year - 1) as f64);
                v.rated *= wear;
                if v.year + c.years[j] == year {
                    retired += v.rated;
                    false
                } else {
                    true
                }
            });
            stocks[i] -= retired;
            for (j, part) in [
                m.import_next_bn,
                m.assemble_next_bn,
                m.manufacture_next_bn,
                m.independent_next_bn,
            ]
            .into_iter()
            .enumerate()
            {
                ensure!(
                    fits(part, r.installed_next_bn)
                        && eq(
                            capacity[j],
                            [
                                m.import_capacity_bn,
                                m.assemble_capacity_bn,
                                m.manufacture_capacity_bn,
                                m.independent_capacity_bn
                            ][j]
                        ),
                    "tool commissioning {} {year}",
                    r.line
                );
                if part > 0. {
                    vintages[i].push(Lot {
                        year,
                        mode: j,
                        rated: part,
                    })
                }
            }
            ensure!(
                m.year == year
                    && eq(m.requested_bn, r.requested_bn)
                    && eq(m.capital_bn, r.capital_bn)
                    && eq(m.installed_next_bn, r.installed_next_bn)
                    && eq(
                        m.import_next_bn
                            + m.assemble_next_bn
                            + m.manufacture_next_bn
                            + m.independent_next_bn,
                        r.installed_next_bn
                    )
                    && eq(m.retired_bn, retired)
                    && eq(m.available_bn, capacity.iter().sum())
                    && eq(m.available_h, m.available_bn * c.hours * 1000.)
                    && eq(m.delivered_bn, r.filled_bn)
                    && fits(m.delivered_bn, m.available_bn)
                    && fits(m.made_on_iraqi_tools_bn, m.delivered_bn)
                    && eq(m.tool_h, m.delivered_bn * c.hours * 1000.),
                "tool production {} {year}",
                r.line
            );
            ensure!(
                eq(m.hardware_bn, m.tool_orders_bn + m.drive_orders_bn)
                    && fits(m.hardware_bn, m.capital_bn)
                    && eq(m.tool_import_bn + m.tool_local_bn, m.tool_orders_bn)
                    && eq(m.tool_fx_bn, m.tool_import_bn + m.tool_parts_bn)
                    && eq(
                        m.hardware_fx_bn,
                        m.hardware_bn - share * (m.drive_local_bn + m.tool_local_bn)
                    )
                    && fits(m.power_gwh, m.full_gwh)
                    && fits(m.water_mm3, m.full_mm3),
                "machine invoices {} {year}",
                r.line
            );
        }
        for (i, tool) in [(c.tools, true), (c.drives, false)] {
            let tender = bids
                .iter()
                .find(|r| r.line == c.lines[i].quote.line)
                .unwrap();
            let (needed, local) = if tool {
                (
                    machines(|r| r.tool_orders_bn),
                    machines(|r| r.tool_local_bn),
                )
            } else {
                (
                    machines(|r| r.drive_orders_bn),
                    machines(|r| r.drive_local_bn),
                )
            };
            ensure!(
                fits(needed, tender.requested_bn)
                    && fits(local, tender.filled_bn)
                    && fits(needed - local, tender.requested_bn - tender.filled_bn),
                "duplicate machine invoice {year}"
            );
        }
        ensure!(
            eq(total(|r| r.capital_bn), y.dedicated_bn)
                && fits(y.dedicated_bn, y.tooling_bn)
                && eq(total(|r| r.saved_fx_bn), y.dedicated_fx_bn)
                && eq(total(|r| r.desk_paid_bn), y.desk_paid_bn)
                && fits(y.desk_paid_bn, y.desk_available_bn)
                && eq(total(|r| r.water_mm3), sum(|m| m.dedicated_water_mm3))
                && eq(domestic[0] * 1e3, sum(|m| m.dedicated_household_m))
                && eq(domestic[1] * 1e3, sum(|m| m.dedicated_machines_m))
                && eq(orders[0] * 1e3, sum(|m| m.dedicated_household_orders_m))
                && eq(orders[1] * 1e3, sum(|m| m.dedicated_machines_orders_m))
                && eq(machines(|m| m.power_gwh), sum(|m| m.shop_power_gwh))
                && eq(machines(|m| m.water_mm3), sum(|m| m.shop_water_mm3))
                && eq(machines(|m| m.tool_h), sum(|m| m.shop_tool_h)),
            "supplier annual settlement {year}"
        );
        for m in period {
            ensure!(
                fits(
                    m.shop_power_gwh,
                    m.shop_available_gwh.min(m.shop_requested_gwh)
                ) && fits(m.shop_water_mm3, m.shop_available_mm3)
                    && fits(
                        m.dedicated_water_mm3,
                        m.farm_mm3 * c.policy.irrigation_share
                    )
                    && fits(
                        m.source_household_m - m.dedicated_household_m,
                        m.source_household_orders_m - m.dedicated_household_orders_m
                    )
                    && fits(
                        m.source_machines_m - m.dedicated_machines_m,
                        m.source_machines_orders_m - m.dedicated_machines_orders_m
                    ),
                "supplier double allocation {year}/{}",
                m.month
            );
        }
    }
    Ok(())
}
