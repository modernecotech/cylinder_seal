//! National service tenders. The bill is part of the existing services
//! appropriation. Only the imported portion uses FX. Units are priced in USD,
//! quantities in millions up to the statement boundary.
use crate::{data, inputs::Economy, production::fill};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, path::Path};

#[derive(Deserialize, Serialize, Debug, Clone, PartialEq)]
pub struct Activity {
    #[serde(skip)]
    weight: f64,
    #[serde(skip)]
    first_year: u32,
    #[serde(skip)]
    route: Option<(usize, f64)>,
    id: String,
    family: String,
    title: String,
    unit: String,
    #[serde(default)]
    reference_only: bool,
    paid_h: f64,
    volunteer_h: f64,
    power_kwh: f64,
    water_l: f64,
    material_kg: f64,
    capital_usd: f64,
    maintenance_usd: f64,
    life_y: f64,
    automation: f64,
}
#[derive(Deserialize, Serialize, Debug, Clone, Copy, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum Network {
    Road,
    UrbanRail,
    IntercityRail,
}

/// Conditional operating tenders per vehicle-km (train-km for rail).
/// One place-km is an offered place carried one km, even if no one boards.
/// A bid includes rolling stock. Track has its own construction
/// account and cannot be assumed ready on the procurement date.
#[derive(Deserialize, Serialize, Debug, Clone, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct TransitBid {
    pub id: String,
    pub mode: String,
    pub network: Network,
    pub first_year: u32,
    pub places: u32,
    pub staffed_hours_per_km: f64,
    pub kwh_per_km: f64,
    pub lease_usd_per_km: f64,
    pub upkeep_usd_per_km: f64,
    pub weight: f64,
}

pub fn transit_offers() -> Vec<TransitBid> {
    serde_json::from_str(include_str!("transit.json")).expect("packaged public transport bids")
}

impl TransitBid {
    fn activity(&self) -> Result<Activity> {
        ensure!(
            !self.mode.trim().is_empty()
                && !self.id.trim().is_empty()
                && self.places > 0
                && self.first_year >= 2027
                && self.weight.is_finite()
                && self.weight >= 0.
                && [
                    self.staffed_hours_per_km,
                    self.kwh_per_km,
                    self.lease_usd_per_km,
                    self.upkeep_usd_per_km
                ]
                .iter()
                .all(|v| v.is_finite() && *v > 0.),
            "invalid transit bid {}",
            self.id
        );
        let places = self.places as f64;
        Ok(Activity {
            id: format!("transit_{}", self.id),
            title: self.mode.clone(),
            family: "public_transport".into(),
            unit: "place-km".into(),
            first_year: self.first_year,
            route: match self.network {
                Network::Road => None,
                Network::UrbanRail => Some((0, places)),
                Network::IntercityRail => Some((1, places)),
            },
            weight: self.weight,
            reference_only: false,
            paid_h: self.staffed_hours_per_km / places,
            volunteer_h: 0.,
            automation: 0.,
            power_kwh: self.kwh_per_km / places,
            material_kg: 0.,
            water_l: 0.,
            capital_usd: self.lease_usd_per_km / places,
            life_y: 1.,
            maintenance_usd: self.upkeep_usd_per_km / places,
        })
    }
}

#[derive(Deserialize)]
struct Society {
    defaults: Defaults,
}
#[derive(Deserialize)]
struct Defaults {
    formation: f64,
    care: f64,
    volunteering: f64,
    local: f64,
    maintenance: f64,
    green: f64,
    equipment_cost: f64,
    energy: f64,
    water: f64,
}
#[derive(Deserialize)]
struct Desert {
    uses: Vec<Alternative>,
}
#[derive(Deserialize)]
struct Alternative {
    activity: String,
    method: String,
}
#[derive(Deserialize)]
struct National {
    equipment: crate::equipment::Terms,
    annual_basket_usd_resident: f64,
}

pub struct Catalogue {
    pub equipment: crate::equipment::Terms,
    lines: Vec<Activity>,
    alternatives: BTreeMap<String, String>,
    rules: Defaults,
    pub annual_basket: f64,
}
#[derive(Default, Serialize)]
pub struct Service {
    pub year: u32,
    pub activity: String,
    pub family: String,
    pub title: String,
    pub method: String,
    pub standard_lease_usd: f64,
    pub lease_and_coordination_usd: f64,
    pub unit: String,
    pub ordered: f64,
    pub delivered: f64,
    pub paid_h: f64,
    pub voluntary_h: f64,
    pub cost_m: f64,
    pub imports_m: f64,
    pub power_gwh: f64,
    pub water_mm3: f64,
    pub material_t: f64,
    pub upkeep_m: f64,
    pub lease_m: f64,
    pub tool_order_m: f64,
    pub tool_bid_m: f64,
    pub tool_local_m: f64,
    pub routine_h: f64,
    pub automation_m: f64,
    pub machine_h: f64,
}
#[derive(Default)]
struct Unit {
    lease: f64,
    equipment: f64,
    standard: f64,
    upkeep: f64,
    coordination: f64,
    paid: f64,
    voluntary: f64,
    machine: f64,
    routine: f64,
    kwh: f64,
    cost: f64,
    fx: f64,
    quantity: f64,
    requested: f64,
    reported: bool,
    ordered: f64,
    extra_units: f64,
    extra_cost: f64,
    extra_staff: f64,
    extra_fx: f64,
    extra_kwh: f64,
    extra_machine: f64,
    extra_routine: f64,
    installed: f64,
}
#[derive(Default)]
pub struct Offer {
    items: Vec<Unit>,
    pub cost_m: f64,
    pub imports_m: f64,
    pub staff_h_m: f64,
    pub tool_m: f64,
    pub allocation_gwh: f64,
    pub power_gwh: f64,
    pub water_mm3: f64,
    pub material_t: f64,
    pub volunteer_h: f64,
    pub tools_m: f64,
    pub routine_h: f64,
    pub care: CareQuote,
}
// Meter only the support routines eligible for additional paid cover in
// service_tools. Direct care and remaining voluntary hours stay human.
fn specialist(a: &Activity) -> (usize, bool) {
    let job = match a.id.as_str() {
        "care_meals" | "mobility_dispatch" | "circular_collection" => "transport",
        "care_aids" | "food_grading" => "manufacturing",
        "care_directory" | "food_order" | "digital_translation" | "civic_notice" => {
            "administration"
        }
        "learning_caption" => "teaching",
        "energy_audit" => "accounting",
        "heritage_archive" => "design",
        _ => "",
    };
    let task = if job.is_empty() {
        match a.family.as_str() {
            "care" => "care",
            "learning" => "teaching",
            "culture" | "heritage" => "design",
            "ecology" | "food" => "farming",
            "cooling" => "construction",
            "circular" | "energy" => "manufacturing",
            "mobility" | "public_transport" => "transport",
            _ => "administration",
        }
    } else {
        job
    };
    (
        crate::automation::TASKS
            .iter()
            .position(|k| *k == task)
            .unwrap(),
        !job.is_empty(),
    )
}
#[derive(Default)]
pub struct Delivered {
    pub months: f64,
    pub extra: f64,
    pub requests: f64,
    // Volume covered by that month's Iraqi award. A care expansion
    // and the base contract need not follow the same monthly schedule.
    pub local_months: f64,
    pub local_extra: f64,
}
pub struct Request {
    pub route_km: [f64; 2],
    pub year: u32,
    pub residents_m: f64,
    pub opening_child_share: f64,
    pub accessible_m: f64,
    pub connection: f64,
    pub automation: f64,
    pub specialist: [f64; 12],
    pub installed: [f64; 12],
    pub power: f64,
    pub water: f64,
}

impl Catalogue {
    pub fn read(
        root: &Path,
        portfolio: &crate::portfolio::Portfolio,
        transit: &[TransitBid],
        replicate_study: bool,
    ) -> Result<Self> {
        let mut lines = data::load::<Activity>(root, "activities")?;
        // Keep the retired reservation account only in frozen study replays.
        lines.retain(|a| !a.reference_only && (replicate_study || a.id != "mobility_dispatch"));
        for a in &portfolio.services {
            ensure!(
                !a.id.trim().is_empty()
                    && a.id != "mobility_dispatch"
                    && !a.family.trim().is_empty()
                    && !a.title.trim().is_empty()
                    && !a.unit.trim().is_empty()
                    && !a.reference_only
                    && a.family != "public_transport"
                    && [
                        a.paid_h,
                        a.power_kwh,
                        a.water_l,
                        a.capital_usd,
                        a.material_kg,
                        a.maintenance_usd
                    ]
                    .iter()
                    .any(|v| *v > 0.),
                "new public services need identity, a unit and priced inputs"
            );
            lines.push(a.clone());
        }
        for a in &mut lines {
            a.weight = 1.;
        }
        for bid in transit {
            lines.push(bid.activity()?);
        }
        for (family, &v) in &portfolio.service_weights {
            ensure!(
                !matches!(family.as_str(), "care" | "ecology")
                    && lines.iter().any(|a| a.family == *family)
                    && v >= 0.
                    && v.is_finite(),
                "invalid discretionary service weight for {family}"
            );
        }
        for a in &mut lines {
            a.weight *= portfolio
                .service_weights
                .get(&a.family)
                .copied()
                .unwrap_or(1.);
            ensure!(a.weight.is_finite(), "invalid service weight");
        }
        let mut rules =
            serde_json::from_slice::<Society>(&data::read(root.join("society.json"))?)?.defaults;
        if let Some(v) = portfolio.ecology_share {
            ensure!((0.0..=1.).contains(&v), "invalid ecology share");
            rules.green = v;
        }
        let national =
            serde_json::from_slice::<National>(&data::read(root.join("national_terms.json"))?)?;
        let desert = serde_json::from_slice::<Desert>(&data::read(root.join("desert.json"))?)?;
        // National shared-facility alternatives in everyday, plus desert uses.
        let mut alternatives: BTreeMap<_, _> = desert
            .uses
            .into_iter()
            .map(|a| (a.activity, a.method))
            .collect();
        for (id, method) in [
            ("cooling_roof", "Travelling roof treatment crew"),
            ("food_kitchen", "School kitchens after class"),
            (
                "learning_tutoring",
                "Evening classrooms in existing buildings",
            ),
            ("circular_swap", "Garment exchange at market halls"),
            ("cooling_room", "Library as a heat refuge"),
            ("digital_access", "Evening access to school computers"),
            ("culture_cinema", "Mobile projection circuit"),
            ("circular_furniture", "Shared carpentry and repair benches"),
            ("heritage_tours", "Shared interpretation equipment"),
            ("digital_creative", "Community recording studio after hours"),
        ] {
            alternatives.insert(id.to_string(), method.to_string());
        }
        if replicate_study {
            alternatives.insert(
                "mobility_dispatch".into(),
                "Shared neighbourhood dispatch desk".into(),
            );
        }
        let unique = lines
            .iter()
            .map(|a| &a.id)
            .collect::<std::collections::BTreeSet<_>>();
        ensure!(
            lines.len() == unique.len()
                && alternatives.keys().all(|k| unique.contains(k))
                && lines.iter().all(|a| a.life_y > 0.
                    && (0.0..=1.).contains(&a.automation)
                    && [
                        a.paid_h,
                        a.volunteer_h,
                        a.power_kwh,
                        a.water_l,
                        a.material_kg,
                        a.capital_usd,
                        a.maintenance_usd
                    ]
                    .iter()
                    .all(|v| *v >= 0.)
                    && (a.family != "care" || a.paid_h + a.volunteer_h > 0.)),
            "invalid service offer"
        );
        Ok(Self {
            lines,
            alternatives,
            rules,
            annual_basket: national.annual_basket_usd_resident,
            equipment: national.equipment.load(root)?,
        })
    }
    pub(crate) fn reference_hours(&self, service: &Service) -> f64 {
        let r = &self.lines[self.index(&service.activity).expect("audited service")];
        r.paid_h + r.volunteer_h
    }
    pub(crate) fn care_hours(&self, child: f64) -> f64 {
        (6. * 0.175 + 20. * 0.15 + 5. * 0.475 + 4. * 0.20)
            * (0.75 + 0.5 * child / (1. - child))
            * self.rules.formation
    }
    pub(crate) fn child_share(year: u32, opening: f64) -> f64 {
        crate::residents::age_share(year, opening, [0.329, 0.301, 0.274])
    }
    pub fn networks(
        &mut self,
        p: &crate::networks::Plan,
        resin: &crate::networks::Resin,
    ) -> Result<()> {
        for a in &mut self.lines {
            if a.route.is_some() {
                a.weight *= p.rail_weight;
                ensure!(a.weight.is_finite(), "invalid rail tender weight");
            }
            // Existing collection contracts pay for pickup. Charge the extra
            // processing, power and washing on each tendered 10 kg load.
            if a.id == "circular_collection" && p.resin_share > 0. {
                ensure!(
                    a.unit == "ten kilograms collected",
                    "check EcoCollect order unit"
                );
                let tonnes = 0.01 * p.resin_share;
                a.power_kwh += tonnes * resin.recovery_kwh_t;
                a.water_l += tonnes * resin.recovery_water_m3_t * 1000.;
                a.maintenance_usd += tonnes * resin.process_usd_t / self.rules.maintenance;
            }
        }
        Ok(())
    }
    pub fn quote(&self, e: &Economy, r: &Request) -> Offer {
        let p = &self.rules;
        let participation = e.volunteer_hours.unwrap_or(p.volunteering);
        let mut out = Offer::default();
        // Same age interpolation as the national demographic projection.
        let child = Self::child_share(r.year, r.opening_child_share);
        let factor = r.residents_m * (1. - child) / 12.;
        let needs = self.care_hours(child);
        let measured = e
            .response
            .as_ref()
            .and_then(|rules| rules.care_orders.get(&r.year));
        let mut counts = [0.; 3];
        let group = |a: &Activity| match a.family.as_str() {
            "care" => 0,
            "ecology" => 1,
            _ => 2,
        };
        let mut rail_weight = [0.; 2];
        let eligible = |a: &Activity| {
            r.year >= a.first_year
                && a.route
                    .is_none_or(|(i, _)| r.route_km[i] > 0. && e.annual_trains_per_route > 0.)
        };
        for a in &self.lines {
            if eligible(a) {
                if let Some((i, _)) = a.route {
                    rail_weight[i] += a.weight;
                }
                counts[group(a)] += a.weight;
            }
        }
        let mut paid_cover = 0.;
        // First price the voluntary timetable. Then invite paid cover for
        // hours nobody chose, and reprice the whole order against the same funds.
        for pass in 0..2 {
            let mut care_bid = 0.;
            out.items.clear();
            for a in &self.lines {
                let standard = a.capital_usd * e.imported_price / a.life_y;
                let turns = if self.alternatives.contains_key(&a.id)
                    && (standard + a.maintenance_usd) / e.service_turns < standard - 1e-12
                {
                    e.service_turns
                } else {
                    1.
                };
                let coordination = if turns > 1. {
                    a.maintenance_usd / turns
                } else {
                    0.
                };
                let lease = standard / turns;
                let upkeep = (a.maintenance_usd + coordination) * p.maintenance;
                let (job, eligible) = specialist(a);
                let rate = if eligible { r.specialist[job] } else { 0. };
                let original = a.paid_h * a.automation * r.automation;
                let machine = original.max(a.paid_h * a.automation * rate);
                let delegate = if participation > 0. && a.family != "public_transport" {
                    (a.paid_h - machine) * p.local * 0.45
                } else {
                    0.
                };
                let volunteer = a.volunteer_h + delegate;
                let machine = machine + a.volunteer_h * paid_cover * a.automation * rate;
                let routine = machine - original;
                let paid = a.paid_h - machine - delegate + volunteer * paid_cover;
                let voluntary = volunteer * (1. - paid_cover);
                let kwh = a.power_kwh + machine * 0.25;
                let materials =
                    a.material_kg * 0.30 * e.imported_price + machine * p.equipment_cost;
                // The rolling stock lease starts on the foreign invoice.
                // Only equipment actually awarded to Iraqi suppliers reduces it.
                let transit = a.family == "public_transport";
                let equipment = if transit { lease } else { lease * 0.6 };
                let fx = equipment + materials;
                let cost = paid * 4. + upkeep + lease + kwh * 0.10 + a.water_l * 0.001 + materials;
                let quantity = if group(a) == 0 {
                    measured.and_then(|items| items.get(&a.id)).map_or_else(
                        || needs * p.care * 52. * factor / counts[0] / (a.paid_h + a.volunteer_h),
                        |order| order.units / 12e6,
                    )
                } else {
                    0.
                };
                care_bid += quantity * cost;
                out.items.push(Unit {
                    standard,
                    lease,
                    upkeep,
                    coordination,
                    paid,
                    voluntary,
                    machine,
                    routine,
                    equipment,
                    installed: if (transit && !e.local_transit_equipment)
                        || (!e.networks.local_service_tools
                            && matches!(a.family.as_str(), "digital" | "circular"))
                    {
                        0.
                    } else {
                        r.installed[job]
                    },
                    kwh,
                    cost,
                    fx,
                    requested: quantity,
                    reported: measured.is_some_and(|records| records.contains_key(&a.id)),
                    quantity,
                    ..Default::default()
                });
            }
            let care_budget = r.accessible_m * e.care_budget_share;
            let left = r.accessible_m - care_bid.min(care_budget);
            let (mut energy, mut water, mut volunteers) = (0., 0., 0.);
            for (a, u) in self.lines.iter().zip(&mut out.items) {
                let g = group(a);
                u.ordered = if g == 0 {
                    u.quantity * fill(care_budget, care_bid)
                } else if counts[g] == 0. || a.weight == 0. || !eligible(a) {
                    0.
                } else if u.cost > 0. {
                    left * (if g == 1 { p.green } else { 1. - p.green }) * a.weight
                        / counts[g]
                        / u.cost
                } else {
                    52. * factor / self.lines.len() as f64
                };
                // Each commissioned route offers a finite timetable shared
                // between services. Nobody can sell the same train path twice.
                if let Some((i, places)) = a.route
                    && u.ordered > 0.
                {
                    let km = r.route_km[i] * e.annual_trains_per_route * a.weight / rail_weight[i];
                    u.ordered = u.ordered.min(km * places / 12e6);
                }
                energy += u.ordered * u.kwh;
                water += u.ordered * a.water_l * 0.001;
                volunteers += u.ordered * u.voluntary;
            }
            let consent = fill(participation * 52. * factor, volunteers);
            if pass == 0 && consent < 1. {
                paid_cover = 1. - consent;
                continue;
            }
            let electric = fill(p.energy * factor * r.power, energy);
            let wet = fill(p.water * factor * r.water, water);
            for (a, u) in self.lines.iter().zip(&mut out.items) {
                let mut share: f64 = 1.;
                if u.voluntary > 0. {
                    share = share.min(consent);
                }
                if u.kwh > 0. {
                    share = share.min(electric);
                }
                if a.water_l > 0. {
                    share = share.min(wet);
                }
                u.quantity = u.ordered * share;
                out.cost_m += u.quantity * u.cost;
                out.imports_m += u.quantity * u.fx;
                out.staff_h_m += u.quantity * u.paid;
                out.tool_m +=
                    u.installed * u.quantity * (u.equipment + u.machine * p.equipment_cost);
            }
            let c = &mut out.care;
            c.adults_m = factor * 12.;
            c.need = needs * 52. * factor;
            // Replace just the reported activity's share, once, in the overall
            // service-hours requirement and its supplementary staffing bid.
            if let Some(records) = measured {
                for (a, u) in self.lines.iter().zip(&out.items) {
                    if records.contains_key(&a.id) {
                        c.need += u.requested * (a.paid_h + a.volunteer_h)
                            - needs * 52. * factor / counts[0];
                    }
                }
                c.need = c.need.max(0.);
            }
            out.allocation_gwh = p.energy * factor * r.power;
            c.peak = out.allocation_gwh;
            c.water = p.water * factor * r.water;
            for (a, u) in self.lines.iter().zip(&out.items) {
                out.power_gwh += u.quantity * u.kwh;
                out.water_mm3 += u.quantity * a.water_l / 1000.;
                out.material_t += u.quantity * a.material_kg * 1000.;
                out.volunteer_h += u.quantity * u.voluntary * 1e6;
                out.tools_m += u.quantity * (u.equipment + u.machine * p.equipment_cost);
                out.routine_h += u.quantity * u.routine * 1e6;
                c.peak -= u.quantity * u.kwh;
                c.water -= u.quantity * a.water_l * 0.001;
                if a.id == "learning_mentor" {
                    c.mentors = u.quantity
                }
                if a.family == "care" {
                    c.base += u.quantity * (a.paid_h + a.volunteer_h);
                }
            }
            c.gap = (c.need * r.connection - c.base).max(0.);
            // Additional contact comes from a separate staffed offer. The
            // salary is already in payroll, so the input invoice excludes it.
            for (a, u) in self
                .lines
                .iter()
                .zip(&mut out.items)
                .filter(|(a, _)| a.family == "care")
            {
                let h = a.paid_h + a.volunteer_h;
                let n = if let Some(records) = measured {
                    let need = if records.contains_key(&a.id) {
                        u.requested * h
                    } else {
                        needs * 52. * factor / counts[0]
                    };
                    let remaining = (c.need - c.base).max(0.);
                    if remaining > 0. {
                        c.gap * (need / h - u.quantity).max(0.) / remaining
                    } else {
                        0.
                    }
                } else {
                    c.gap / counts[0] / h
                };
                let (job, eligible) = specialist(a);
                let rate = if eligible { r.specialist[job] } else { 0. };
                let machine =
                    (a.paid_h * r.automation.max(rate) + a.volunteer_h * rate) * a.automation;
                u.extra_routine = (machine - a.paid_h * r.automation * a.automation).max(0.);
                u.extra_units = n;
                u.extra_staff = h - machine;
                u.extra_machine = machine;
                u.extra_kwh = a.power_kwh + machine * 0.25;
                let inputs = a.material_kg * 0.30 * e.imported_price + machine * p.equipment_cost;
                u.extra_cost = u.upkeep + u.lease + u.extra_kwh * 0.10 + a.water_l * 0.001 + inputs;
                u.extra_fx = u.equipment + inputs;
                c.inputs += n * u.extra_cost;
                c.fx += n * u.extra_fx;
                c.staff += n * u.extra_staff;
                c.energy += n * u.extra_kwh;
                c.wet += n * a.water_l * 0.001;
                c.material_t += n * a.material_kg * 1000.;
                c.tools_m += n * (u.equipment + machine * p.equipment_cost);
                c.routine_h += n * u.extra_routine * 1e6;
                c.tools += u.installed * n * (u.equipment + machine * p.equipment_cost);
            }
            break;
        }
        out
    }
    pub fn care_unit(&self, id: &str) -> Option<&str> {
        self.lines
            .iter()
            .find(|a| a.id == id && a.family == "care")
            .map(|a| a.unit.as_str())
    }
    pub fn index(&self, id: &str) -> Option<usize> {
        self.lines.iter().position(|a| a.id == id)
    }
    pub fn service_count(&self) -> usize {
        self.lines.len()
    }
    pub fn quantity(&self, i: usize, offer: &Offer, paid: &Delivered) -> f64 {
        let u = &offer.items[i];
        let quality = if self.lines[i].maintenance_usd + u.coordination > 0. {
            0.5 + 0.5 * self.rules.maintenance
        } else {
            1.
        };
        (u.quantity * paid.months + u.extra_units * paid.extra) * quality * 1e6
    }
    fn annual_order(u: &Unit, paid: &Delivered) -> f64 {
        // A reported order already includes the units that a supplementary
        // staffing bid may fulfil. Do not post a second request for them.
        if u.reported {
            u.requested * 12.
        } else {
            u.ordered * 12. + u.extra_units * paid.requests
        }
    }
    /// Compare fulfilled care with ordered visits in original contact hours.
    /// The demographic need is checked separately, even if fewer visits were ordered.
    pub fn care_delivery(&self, offer: &Offer, paid: &Delivered) -> f64 {
        let mut due = 0.;
        let mut received = 0.;
        for (i, a) in self
            .lines
            .iter()
            .enumerate()
            .filter(|(_, a)| a.family == "care")
        {
            let u = &offer.items[i];
            let h = a.paid_h + a.volunteer_h;
            due += Self::annual_order(u, paid) * h;
            received += self.quantity(i, offer, paid) * h / 1e6;
        }
        if due > 0. { fill(received, due) } else { 0. }
    }
    pub fn close(
        &self,
        year: u32,
        offer: &Offer,
        paid: &Delivered,
        domestic_share: f64,
        out: &mut Vec<Service>,
    ) {
        for (i, (a, u)) in self.lines.iter().zip(&offer.items).enumerate() {
            let n = u.quantity * paid.months;
            let tool = u.equipment + u.machine * self.rules.equipment_cost;
            let extra = u.extra_units * paid.extra;
            let extra_tool = u.equipment + u.extra_machine * self.rules.equipment_cost;
            let tools = n * tool + extra * extra_tool;
            let local = u.installed
                * (u.quantity * tool * paid.local_months
                    + u.extra_units * extra_tool * paid.local_extra);
            let method = if u.lease < u.standard {
                self.alternatives[&a.id].clone()
            } else {
                "Standard".into()
            };
            out.push(Service {
                year,
                activity: a.id.clone(),
                family: a.family.clone(),
                title: a.title.clone(),
                unit: a.unit.clone(),
                method,
                standard_lease_usd: u.standard,
                lease_and_coordination_usd: u.lease + u.coordination,
                ordered: Self::annual_order(u, paid) * 1e6,
                delivered: self.quantity(i, offer, paid),
                paid_h: (n * u.paid + extra * u.extra_staff) * 1e6,
                voluntary_h: n * u.voluntary * 1e6,
                cost_m: n * u.cost + extra * u.extra_cost,
                imports_m: n * u.fx + extra * u.extra_fx - local * domestic_share,
                power_gwh: n * u.kwh + extra * u.extra_kwh,
                water_mm3: (n + extra) * a.water_l / 1000.,
                material_t: (n + extra) * a.material_kg * 1000.,
                upkeep_m: (n + extra) * u.upkeep,
                lease_m: (n + extra) * u.lease,
                tool_order_m: tools,
                tool_bid_m: tools * u.installed,
                tool_local_m: local,
                routine_h: (n * u.routine + extra * u.extra_routine) * 1e6,
                automation_m: (n * u.machine + extra * u.extra_machine) * self.rules.equipment_cost,
                machine_h: (n * u.machine + extra * u.extra_machine) * 1e6,
            });
        }
    }
    pub fn audit(&self, book: &crate::engine::Ledger) -> Result<()> {
        let count = self.lines.len();
        ensure!(
            book.public_services.len() == book.years.len() * count,
            "missing service accounts"
        );
        for (i, lines) in book.public_services.chunks_exact(count).enumerate() {
            let mm = &book.months[12 * i..12 * i + 12];
            for (line, spec) in lines.iter().zip(&self.lines) {
                ensure!(
                    line.year == book.years[i].year
                        && line.activity == spec.id
                        && line.delivered <= line.ordered + 1e-5
                        && line.imports_m <= line.cost_m + 1e-6
                        && line.tool_local_m <= line.tool_bid_m + 1e-6
                        && line.tool_bid_m <= line.tool_order_m + 1e-6
                        && line.tool_order_m <= line.imports_m + line.tool_local_m + 1e-6
                        && line.routine_h <= line.machine_h + 1e-6,
                    "invalid service invoice {}",
                    line.activity
                );
            }
            for (a, b) in [
                (
                    lines.iter().map(|x| x.cost_m).sum::<f64>(),
                    mm.iter().map(|m| m.contract_cost_m).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.imports_m).sum::<f64>(),
                    mm.iter().map(|m| m.contract_fx_m).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.voluntary_h).sum::<f64>(),
                    mm.iter().map(|m| m.contract_voluntary_h).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.power_gwh).sum::<f64>(),
                    mm.iter().map(|m| m.contract_gwh).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.water_mm3).sum::<f64>(),
                    mm.iter().map(|m| m.contract_mm3).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.material_t).sum::<f64>(),
                    mm.iter().map(|m| m.contract_material_t).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.tool_order_m).sum::<f64>(),
                    mm.iter().map(|m| m.service_tools_m).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.routine_h).sum::<f64>(),
                    mm.iter().map(|m| m.service_routine_h).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.tool_bid_m).sum::<f64>(),
                    mm.iter().map(|m| m.service_tool_bid_m).sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.tool_local_m).sum(),
                    mm.iter().map(|m| m.source_service_m).sum(),
                ),
                (
                    lines.iter().map(|x| x.cost_m).sum::<f64>(),
                    mm.iter()
                        .map(|m| m.direct_service_m + m.extra_care_m)
                        .sum::<f64>(),
                ),
                (
                    lines.iter().map(|x| x.imports_m).sum(),
                    mm.iter()
                        .map(|m| {
                            m.service_imports_m
                                - book.foreign[((m.year - 2027) * 12 + m.month - 1) as usize]
                                    .partnership_foreign_m
                        })
                        .sum(),
                ),
                (
                    lines.iter().map(|x| x.paid_h).sum(),
                    mm.iter().map(|m| m.contract_paid_h).sum(),
                ),
            ] {
                ensure!(
                    (a - b).abs() < 1e-6 + 1e-12 * b.abs(),
                    "service settlement mismatch in {}: contracts {a} vs monthly {b}",
                    book.years[i].year
                );
            }
        }
        Ok(())
    }
}

/// An offer for unmet hours after the ordinary service contracts.
/// Work, orders and training are in millions until posted.
#[derive(Default)]
pub struct CareQuote {
    pub material_t: f64,
    pub tools_m: f64,
    pub routine_h: f64,
    pub adults_m: f64,
    pub need: f64,
    pub base: f64,
    pub gap: f64,
    pub mentors: f64,
    pub inputs: f64,
    pub fx: f64,
    pub staff: f64,
    pub energy: f64,
    pub wet: f64,
    pub tools: f64,
    peak: f64,
    water: f64,
}
#[derive(Default)]
pub struct Staff {
    pub qualified: f64,
    prior: [f64; 12],
    growth: f64,
    pub training_target: f64,
}
impl CareQuote {
    pub fn grid(&self, fraction: f64) -> f64 {
        (self.energy * fraction - self.peak.max(0.)).max(0.)
    }
    pub fn purchase(
        &self,
        room: f64,
        wage: f64,
        eligible: f64,
        fx: f64,
        spare: f64,
        power: f64,
    ) -> (f64, &'static str) {
        if self.gap <= 0. {
            return (0., "none");
        }
        let budget = fill(room, self.inputs).min(fill(
            room + spare * wage / 1600.,
            self.inputs + self.staff * wage / 1600.,
        ));
        let limits = [
            ("treasury", budget),
            ("staff", fill(spare + eligible * 1600. / 12., self.staff)),
            ("imports", fill(fx, self.fx)),
            ("energy", fill(self.peak + power, self.energy)),
            ("water", fill(self.water, self.wet)),
        ];
        let (reason, fraction) = limits
            .into_iter()
            .min_by(|a, b| a.1.total_cmp(&b.1))
            .unwrap();
        (fraction, if fraction < 1. - 1e-8 { reason } else { "none" })
    }
}
impl Staff {
    pub fn train(
        &mut self,
        month: usize,
        mentors: f64,
        vacancies: f64,
        willing: f64,
        e: &Economy,
    ) -> f64 {
        let k = month % 12;
        if month >= 12 {
            self.growth = self.growth.max(vacancies - self.prior[k]);
        }
        self.prior[k] = vacancies;
        self.training_target = vacancies + self.growth;
        let keep = self.qualified * libm::pow(e.care_retention, 1. / 12.);
        let places = if e.care_completion > 0. {
            ((vacancies + self.growth).min(willing) - keep).max(0.) / e.care_completion
        } else {
            0.
        };
        let hours = (mentors * e.care_mentor_share)
            .min(places.min((willing - keep).max(0.)) * e.care_mentor_hours);
        self.qualified = keep + hours * e.care_completion / e.care_mentor_hours;
        hours
    }
}

/// Rebuild the skills register independently of the tender. A trainee is
/// available for paid shifts only after the month of qualification.
pub fn audit_care(book: &crate::engine::Ledger, e: &Economy, wage: f64) -> Result<()> {
    let mut trained: f64 = 0.;
    let eq = |a: f64, b: f64| (a - b).abs() < 1e-6 + 1e-12 * b.abs();
    for m in &book.months {
        let graduated = m.care_training_h * e.care_completion / e.care_mentor_hours;
        ensure!(
            eq(trained, m.care_qualified_fte)
                && m.care_training_h >= 0.
                && m.care_training_h <= m.care_mentor_h * e.care_mentor_share + 1e-6
                && eq(m.care_graduated_fte, graduated)
                && m.care_posts_fte >= 0.
                && m.care_posts_fte <= trained.min(m.care_willing_fte) + 1e-6
                && eq(m.care_posts_fte, m.care_hire_h * 12. / 1600.)
                && eq(
                    m.care_hire_h,
                    (m.extra_care_staff_h - m.care_spare_h).max(0.)
                )
                && m.reassigned_h <= m.available_service_h + 1e-6
                && eq(
                    m.care_hire_pay_m,
                    m.care_posts_fte * wage / 12e6 + m.care_premium_m
                )
                && m.care_transfer_fte <= m.care_openings_fte.min(m.care_candidates_fte) + 1e-6
                && m.care_openings_fte <= m.care_posts_fte + 1e-6
                && m.care_premium_m >= 0.
                && m.extra_care_m + m.care_hire_pay_m <= m.care_room_m + 1e-6
                && m.extra_care_fx_m <= m.extra_care_m + 1e-6
                && eq(m.care_need_h, m.base_care_h + m.extra_care_h + m.care_gap_h),
            "unfunded care, training or staff at {}-{:02}",
            m.year,
            m.month
        );
        trained = trained * libm::pow(e.care_retention, 1. / 12.) + graduated;
        ensure!(
            eq(trained, m.care_next_fte),
            "incorrect closing qualifications at {}-{:02}",
            m.year,
            m.month
        );
    }
    Ok(())
}
