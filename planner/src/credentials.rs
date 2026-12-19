//! National training and network orders for the product catalogue. No
//! graduate appears before an instructor, a seat and a paid course coincide.
//! Freight lanes and visitor itineraries share their parent qualifications.
use crate::{
    automation,
    construction::Sites,
    engine::{Ledger, YEARS},
    inputs::{Economy, Inputs, Product, Source},
    production::fill,
    transport::RAIL_REHAB_BN,
};
use anyhow::{Result, ensure};
use serde::Serialize;
pub(crate) const REOPENED_KM: f64 = 1047.;

#[derive(Serialize)]
pub struct Credential {
    pub year: u32,
    pub industry: String,
    pub product: String,
    pub task: String,
    pub saved_fraction: f64,
    pub capacity_bn: f64,
    pub available_specialists: f64,
    pub required_specialists: f64,
    pub awaiting_mentor: f64,
    pub awaiting_seat: f64,
    pub awaiting_funds: f64,
    pub tuition_m: f64,
    pub enrolled: f64,
    pub supported_completions: f64,
    pub qualified_next_year: f64,
}
#[derive(Serialize)]
pub struct Works {
    pub year: u32,
    pub network: String,
    pub unit: String,
    pub base_units: f64,
    pub required_operating: f64,
    pub operating: f64,
    pub starts: f64,
    pub due: u32,
    pub investment_bn: f64,
    pub added_target: f64,
    pub next_unfunded_units: f64,
}
#[derive(Clone, Default)]
struct Course {
    capacity: f64,
    qualified: f64,
    saved: f64,
    intensity: f64,
    gap: f64,
    demand: f64,
    extra_training: f64,
    guided: f64,
    ordered: f64,
    seat: f64,
    upcoming: f64,
    usable: f64,
    unshared: f64,
}
pub struct Academy {
    courses: Vec<Course>,
    parent: Vec<usize>,
    campus: usize,
    rail: usize,
    roads: usize,
    freight: usize,
    networks: Vec<usize>,
    seats: f64,
    pub adult_completion_share: f64,
    invoice: f64,
    paid: f64,
    need: Vec<f64>,
    open: Vec<f64>,
    load: Vec<f64>,
}
impl Academy {
    pub fn new(d: &Inputs) -> Self {
        let locate = |name: &str| d.sites.iter().position(|s| s.id == name).unwrap();
        let campus = locate("campuses");
        let roads = locate("roads");
        let rail = locate("rail");
        let freight = d
            .lines
            .iter()
            .position(|s| s.name == "Logistics & distribution")
            .unwrap();
        let visitors = d
            .lines
            .iter()
            .position(|s| s.name == "Tourism & hospitality")
            .unwrap();
        let mut courses = vec![Course::default(); d.lines.len()];
        courses[freight].qualified = d.freight_staff;
        let parent = d
            .lines
            .iter()
            .enumerate()
            .map(|(i, p)| match p.source {
                Source::Freight { .. } => freight,
                Source::Route { .. } => visitors,
                _ => i,
            })
            .collect();
        let mut networks = d.network.to_vec();
        networks.extend([campus, roads]);
        networks.sort_unstable_by_key(|i| &d.sites[*i].id);
        networks.dedup();
        let n = d.sites.len();
        Self {
            courses,
            parent,
            campus,
            rail,
            roads,
            freight,
            networks,
            seats: 0.,
            adult_completion_share: 0.,
            invoice: 0.,
            paid: 0.,
            need: vec![0.; n],
            open: vec![0.; n],
            load: vec![0.; n],
        }
    }
    pub fn capacity(&mut self, i: usize, value: f64) {
        self.courses[self.parent[i]].capacity += value;
    }
    pub fn prepare(&mut self, d: &Inputs, e: &Economy, sites: &Sites, tasks: &automation::Offer) {
        self.invoice = 0.;
        self.paid = 0.;
        self.need.fill(0.);
        self.load.fill(0.);
        let mut gaps = vec![0.; d.industries.len()];
        let mut mentors = vec![0.; d.industries.len()];
        for &k in &self.networks {
            self.open[k] = sites.assets[k].installed;
        }
        // The first rail contract restores an existing route. Its new-build
        // equivalents cannot also provide capacity.
        let rail = self.open[self.rail];
        let upgrade = sites.rail_replaced_km;
        self.open[self.rail] = (rail - upgrade).max(0.)
            + if sites.rail_rehab_bn + 1e-9 >= RAIL_REHAB_BN {
                REOPENED_KM
            } else {
                0.
            };
        let saved = tasks.saved_fractions();
        for (i, x) in self.courses.iter_mut().enumerate() {
            if self.parent[i] != i {
                continue;
            }
            let sector = d.lines[i].sector;
            let industry = &d.industries[sector];
            x.saved = saved[d.task_for_sector[sector]];
            x.intensity = industry.specialists_per_bn * (1. - x.saved);
            x.gap = ((x.capacity + x.extra_training) * x.intensity - x.qualified).max(0.);
            gaps[sector] += x.gap;
            mentors[sector] += x.qualified;
        }
        let mut demand = 0.;
        for (i, x) in self.courses.iter_mut().enumerate() {
            if self.parent[i] != i {
                continue;
            }
            let k = d.lines[i].sector;
            let instructors = (d.industries[k].employed_2021 + mentors[k]) * e.specialist_share;
            x.guided = x.gap * fill(instructors, gaps[k]);
            demand += x.guided;
        }
        self.seats = fill(self.open[self.campus] * e.specialist_places, demand);
        for x in &mut self.courses {
            x.seat = x.guided * self.seats;
        }
        self.invoice = demand * self.seats * e.specialist_course_usd / 1e6;
        if e.specialist_places > 0. {
            self.need[self.campus] = demand / e.specialist_places
        }
    }
    pub fn request(&mut self, i: usize, quantity: f64, demand: f64) {
        let q = &mut self.courses[self.parent[i]];
        q.ordered += quantity;
        q.demand += demand;
    }
    pub fn dispatch(&mut self, d: &Inputs) {
        for (i, q) in self.courses.iter_mut().enumerate() {
            if self.parent[i] != i {
                continue;
            }
            let k = d.lines[i].sector;
            let supply = if q.intensity > 0. {
                q.ordered.min(q.qualified / q.intensity)
            } else {
                q.ordered
            };
            q.usable = fill(supply, q.ordered);
            let net = if i == self.freight {
                self.roads
            } else {
                d.network[k]
            };
            q.unshared = if i == self.freight && supply > 0. {
                (d.road_rights_bn / supply).min(1.)
            } else {
                0.
            };
            self.load[net] += supply * (1. - q.unshared) * d.industries[k].units_per_bn;
        }
    }
    pub fn fractions(&self, d: &Inputs, i: usize) -> (f64, f64) {
        let id = self.parent[i];
        let c = &self.courses[id];
        let network = if id == self.freight {
            self.roads
        } else {
            d.network[d.lines[id].sector]
        };
        (
            c.usable,
            c.unshared + (1. - c.unshared) * fill(self.open[network], self.load[network]),
        )
    }
    // Available cash here is already net of senior obligations, maintenance,
    // wages, credit, transition protection and redemption.
    pub fn pay(&mut self, month: usize, free_m: f64) -> (f64, f64) {
        let bid = (self.invoice * (month + 1) as f64 / 12. - self.paid).max(0.);
        let paid = bid.min(free_m.max(0.));
        self.paid += paid;
        (bid, paid)
    }
    pub fn commit(&mut self, i: usize, future: f64) {
        self.courses[self.parent[i]].upcoming += future;
    }
    pub fn close<const DETAIL: bool>(
        &mut self,
        d: &Inputs,
        e: &Economy,
        year: u32,
        sites: &mut Sites,
        ledger: &mut Ledger,
    ) {
        if DETAIL {
            self.branches(d, year, ledger);
        }
        let first_course = ledger.gateway_skills.len();
        let paid = fill(self.paid, self.invoice);
        for (i, q) in self.courses.iter_mut().enumerate() {
            if self.parent[i] != i {
                continue;
            }
            let Product { name, sector, .. } = &d.lines[i];
            let industry = &d.industries[*sector];
            let enrolled = q.seat * paid;
            // A paid adult learning place can cover an unfinished module.
            // Estimate overlap at the national completion rate, counting
            // only students already funded in both programmes. The same
            // assessment success rate applies on the second attempt.
            let direct = enrolled * e.specialist_completion;
            let supported_completions =
                (enrolled - direct) * self.adult_completion_share * e.specialist_completion;
            let finished = direct + supported_completions;
            if DETAIL {
                ledger.gateway_skills.push(Credential {
                    year,
                    industry: industry.industry.clone(),
                    product: name.clone(),
                    task: industry.task.clone(),
                    saved_fraction: q.saved,
                    capacity_bn: q.capacity,
                    available_specialists: q.qualified,
                    required_specialists: (q.capacity + q.extra_training) * q.intensity,
                    awaiting_mentor: q.gap - q.guided,
                    awaiting_seat: q.guided - q.seat,
                    awaiting_funds: q.seat - enrolled,
                    tuition_m: enrolled * e.specialist_course_usd / 1e6,
                    enrolled,
                    supported_completions,
                    qualified_next_year: finished,
                });
            }
            if i == self.freight {
                self.need[self.roads] +=
                    (q.upcoming - d.road_rights_bn).max(0.) * industry.units_per_bn;
            } else {
                self.need[d.network[*sector]] += q.upcoming * industry.units_per_bn;
            }
            *q = Course {
                // Train ahead only for demonstrated skills shortages and demand
                // beyond the capacity already financed. No early production.
                extra_training: (q.ordered * (1. - q.usable)).min((q.demand - q.upcoming).max(0.)),
                qualified: q.qualified + finished,
                ..Course::default()
            };
        }
        if DETAIL {
            // Training is recorded in enrolment order. Catalogue industries
            // and freight processors precede the new creative businesses.
            ledger.gateway_skills[first_course..].sort_by_key(|course| {
                d.lines
                    .iter()
                    .any(|p| matches!(p.source, Source::Maker { .. }) && p.name == course.product)
            });
        }
        for &k in &self.networks {
            let site = &d.sites[k];
            let a = &mut sites.assets[k];
            let target = site.quantity.max(a.started).max(self.need[k]);
            a.target = target;
            if DETAIL {
                ledger.gateway_works.push(Works {
                    year,
                    network: site.id.clone(),
                    unit: site.unit.clone(),
                    base_units: site.quantity,
                    required_operating: self.need[k],
                    operating: self.open[k],
                    starts: a.ask * 1e9 / a.price,
                    due: 2026 + a.due as u32,
                    investment_bn: a.ask,
                    added_target: target - site.quantity,
                    next_unfunded_units: (target - a.started).max(0.),
                });
            }
        }
    }
}

pub fn audit(d: &Inputs, e: &Economy, b: &Ledger) -> Result<()> {
    let eq = |a: f64, c: f64| (a - c).abs() < 1e-6 + 1e-12 * c.abs();
    let setup = Academy::new(d);
    let width = setup
        .parent
        .iter()
        .enumerate()
        .filter(|(i, k)| *i == **k)
        .count();
    ensure!(
        b.gateway_lines.len() == width * YEARS
            && b.gateway_skills.len() == width * YEARS
            && b.gateway_works.len() == setup.networks.len() * YEARS,
        "incomplete skills and works accounts"
    );
    let mut qualified = vec![0.; d.lines.len()];
    qualified[setup.freight] = d.freight_staff;
    let mut training = vec![0.; d.lines.len()];
    let mut starts = vec![0.; d.sites.len()];
    for t in 0..YEARS {
        let year = 2027 + t as u32;
        let branches = &b.gateway_lines[t * width..(t + 1) * width];
        let mut demand = vec![0.; d.lines.len()];
        for (i, p) in b.lines[t * d.lines.len()..(t + 1) * d.lines.len()]
            .iter()
            .enumerate()
        {
            demand[setup.parent[i]] += p.eligible_orders_bn;
        }
        let mut products = branches.iter();
        let revenue = branches.iter().map(|q| q.receipts_bn).sum::<f64>();
        let expected = b.lines[t * d.lines.len()..(t + 1) * d.lines.len()]
            .iter()
            .map(|p| p.receipts_bn)
            .sum::<f64>();
        ensure!(eq(revenue, expected), "routes counted twice in {year}");
        let courses = &b.gateway_skills[t * width..(t + 1) * width];
        let mut seats = 0.;
        let mut used = 0.;
        let mut supported = 0.;
        let mut bill = 0.;
        for (i, line) in d.lines.iter().enumerate() {
            if i != setup.parent[i] {
                continue;
            }
            let q = courses
                .iter()
                .find(|q| q.product == line.name)
                .ok_or_else(|| anyhow::anyhow!("missing course {}", line.name))?;
            let row = products.next().unwrap();
            ensure!(
                row.product == line.name
                    && row.year == year
                    && eq(row.qualified, qualified[i])
                    && eq(
                        row.requested_bn,
                        row.skills_gap_bn
                            + row.network_gap_bn
                            + row.other_gap_bn
                            + row.delivered_bn
                    )
                    && row.specialists_used <= row.qualified + 1e-6
                    && eq(
                        row.net_fx_bn,
                        row.receipts_bn - row.imported_inputs_bn - row.selling_bn
                    )
                    && row.available_bn + 1e-7 >= row.delivered_bn
                    && row.receipts_bn + 1e-7 >= row.repeat_bn,
                "unbalanced {} branch in {year}",
                line.name
            );
            let rate = d.industries[line.sector].specialists_per_bn * (1. - q.saved_fraction);
            let gap = (q.required_specialists - q.available_specialists).max(0.);
            ensure!(
                q.year == year
                    && q.product == line.name
                    && (0. ..=1.).contains(&q.saved_fraction)
                    && eq(qualified[i], q.available_specialists)
                    && eq(q.required_specialists, (q.capacity_bn + training[i]) * rate)
                    && eq(
                        gap,
                        q.awaiting_mentor + q.awaiting_seat + q.awaiting_funds + q.enrolled
                    )
                    && eq(q.enrolled * e.specialist_course_usd / 1e6, q.tuition_m)
                    && eq(
                        q.enrolled * e.specialist_completion + q.supported_completions,
                        q.qualified_next_year
                    )
                    && q.qualified_next_year <= q.enrolled + 1e-7
                    && [
                        q.awaiting_mentor,
                        q.awaiting_seat,
                        q.awaiting_funds,
                        q.enrolled
                    ]
                    .iter()
                    .all(|n| *n >= -1e-7),
                "unbalanced training in {} in {year}",
                line.name
            );
            let skills_gap = if rate > 0. {
                (row.requested_bn - qualified[i] / rate).max(0.)
            } else {
                0.
            };
            training[i] = skills_gap.min((demand[i] - row.paid_pipeline_bn).max(0.));
            qualified[i] += q.qualified_next_year;
            bill += q.tuition_m;
            used += q.enrolled;
            supported += q.supported_completions;
        }
        for (&i, work) in setup
            .networks
            .iter()
            .zip(&b.gateway_works[t * setup.networks.len()..])
        {
            let p = &b.works[(t + 1) * d.sites.len() + i];
            starts[i] += p.starts;
            let planned = work.base_units + work.added_target;
            ensure!(
                work.year == year
                    && work.network == p.id
                    && work.due == p.due_year
                    && eq(work.investment_bn, p.investment_bn)
                    && eq(work.starts, p.starts)
                    && eq(planned, starts[i] + work.next_unfunded_units)
                    && planned >= work.required_operating - 1e-6,
                "unbalanced {} network in {year}",
                work.network
            );
            if i == setup.campus {
                seats = work.operating * e.specialist_places;
            }
        }
        let mut total = 0.;
        for m in &b.months[t * 12..(t + 1) * 12] {
            ensure!(
                m.specialist_paid_m >= 0. && m.specialist_paid_m <= m.specialist_bid_m + 1e-7,
                "unfunded training"
            );
            total += m.specialist_paid_m;
        }
        ensure!(
            eq(bill, total)
                && used <= seats + 1e-6
                && supported <= b.services[t].completed_m * 1e6 + 1e-6,
            "overbooked or unpaid specialist places in {year}"
        );
    }
    Ok(())
}

// Destination routes stay in production. Grouping by qualification here
// prevents a port or tourism operator from being paid twice.
#[derive(Serialize, Default)]
pub struct Branch {
    pub year: u32,
    pub product: String,
    pub industry: String,
    pub qualified: f64,
    pub requested_bn: f64,
    pub skills_gap_bn: f64,
    pub network_gap_bn: f64,
    pub other_gap_bn: f64,
    pub available_bn: f64,
    pub paid_pipeline_bn: f64,
    pub investment_bn: f64,
    pub delivered_bn: f64,
    pub receipts_bn: f64,
    pub repeat_bn: f64,
    pub iraqi_inputs_bn: f64,
    pub imported_inputs_bn: f64,
    pub selling_bn: f64,
    pub net_fx_bn: f64,
    pub specialists_per_bn: f64,
    pub specialists_used: f64,
    pub network_units: f64,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub additional_factory: Option<bool>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub network: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub units_per_bn: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub reserved_bn: Option<f64>,
}
impl Academy {
    fn branches(&self, d: &Inputs, year: u32, b: &mut Ledger) {
        let mut rows: Vec<Branch> = (0..d.lines.len()).map(|_| Branch::default()).collect();
        let records = &b.lines[b.lines.len() - d.lines.len()..];
        for (i, line) in records.iter().enumerate() {
            let row = &mut rows[self.parent[i]];
            row.skills_gap_bn += line.skills_gap_bn;
            row.network_gap_bn += line.network_gap_bn;
            row.available_bn += line.capacity_bn;
            row.investment_bn += line.investment_bn;
            row.delivered_bn += line.delivered_bn;
            row.receipts_bn += line.receipts_bn;
            row.repeat_bn += line.repeat_bn;
            row.iraqi_inputs_bn += line.iraqi_inputs_bn;
            row.imported_inputs_bn += line.imported_inputs_bn;
            row.selling_bn += line.fees_bn;
            row.net_fx_bn += line.net_fx_bn;
        }
        for (id, mut row) in rows.into_iter().enumerate() {
            if self.parent[id] != id {
                continue;
            }
            let p = &d.lines[id];
            let c = &self.courses[id];
            let industry = &d.industries[p.sector];
            row.year = year;
            row.product = p.name.clone();
            row.industry = industry.industry.clone();
            row.qualified = c.qualified;
            row.requested_bn = c.ordered;
            row.paid_pipeline_bn = c.upcoming;
            row.other_gap_bn =
                (c.ordered - row.delivered_bn - row.skills_gap_bn - row.network_gap_bn).max(0.);
            row.specialists_per_bn = c.intensity;
            row.specialists_used = row.delivered_bn * c.intensity;
            let mut shared = row.delivered_bn;
            if id == self.freight {
                row.network = Some(d.sites[self.roads].id.clone());
                row.units_per_bn = Some(industry.units_per_bn);
                row.reserved_bn = Some(d.road_rights_bn);
                shared = (shared - d.road_rights_bn).max(0.);
            }
            if matches!(p.source, Source::Workshop { .. } | Source::Maker { .. }) {
                row.additional_factory = Some(!p.service);
            }
            row.network_units = shared * industry.units_per_bn;
            b.gateway_lines.push(row);
        }
    }
}
