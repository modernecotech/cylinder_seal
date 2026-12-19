//! Documentary coverage of the national plan. A prospect, a receipt and an
//! uncollected purchase order are different events. No second FX posting.
use crate::{
    engine::{Country, Ledger},
    inputs::Product,
    power::Project,
};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashSet};

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Register {
    pub buyers: Vec<Buyer>,
    pub facilities: Vec<Facility>,
    pub grid_projects: Vec<Project>,
    pub require_grid_projects: bool,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Buyer {
    pub buyer_id: String,
    pub destination: String,
    pub product: String,
    pub unit: String,
    pub contact: Contact,
    pub comparison: Option<Quote>,
    #[serde(default)]
    pub payments: Vec<Payment>,
    pub facility_id: Option<String>,
    #[serde(default)]
    pub contracts: Vec<Contract>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Contact {
    pub year: u32,
    pub reference: String,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Quote {
    pub year: u32,
    pub route: String,
    pub reference: String,
    pub competitor: String,
    pub landed_unit_usd: f64,
    pub rival_unit_usd: f64,
}
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Payment {
    pub year: u32,
    pub invoice: String,
    pub delivery: String,
    pub receipt: String,
    pub accepted_units: f64,
    pub collected_usd: f64,
}
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Contract {
    pub year: u32,
    pub order_id: String,
    pub units: f64,
    pub unit_usd: f64,
}
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Facility {
    pub id: String,
    pub product: String,
    pub unit: String,
    pub funding: Contact,
    pub commissioning: Contact,
    pub annual_units: f64,
    pub reservations: BTreeMap<u32, Reservation>,
}
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Reservation {
    pub reference: String,
    pub units: f64,
}

fn key(text: &str) -> String {
    text.split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
        .to_lowercase()
}
fn unique(set: &mut HashSet<String>, id: &str) -> bool {
    !id.trim().is_empty() && set.insert(key(id))
}
fn positive(v: f64) -> bool {
    v.is_finite() && v > 0.
}
fn dated(c: &Contact) -> bool {
    c.year > 0 && !c.reference.trim().is_empty()
}

impl Register {
    pub fn validate(&self, lines: &[Product]) -> Result<()> {
        let catalog = |name: &str| lines.iter().any(|p| p.name == name);
        let mut sites = HashSet::new();
        let mut reserved = HashSet::new();
        for p in &self.grid_projects {
            p.validate()?;
            ensure!(unique(&mut sites, &p.id), "duplicate generation project");
        }
        for f in &self.facilities {
            ensure!(
                catalog(&f.product)
                    && unique(&mut sites, &f.id)
                    && !f.unit.trim().is_empty()
                    && dated(&f.funding)
                    && dated(&f.commissioning)
                    && f.funding.year <= f.commissioning.year
                    && positive(f.annual_units)
                    && f.reservations
                        .iter()
                        .all(|(&year, r)| year >= f.commissioning.year
                            && positive(r.units)
                            && unique(&mut reserved, &r.reference)),
                "invalid facility, commissioning or duplicate input reservation for {}",
                f.id
            );
        }
        let (mut buyers, mut invoices, mut deliveries, mut receipts) = (
            HashSet::new(),
            HashSet::new(),
            HashSet::new(),
            HashSet::new(),
        );
        for b in &self.buyers {
            ensure!(
                catalog(&b.product)
                    && !b.buyer_id.trim().is_empty()
                    && buyers.insert((key(&b.buyer_id), &b.product))
                    && !b.destination.trim().is_empty()
                    && !b.unit.trim().is_empty()
                    && dated(&b.contact),
                "unknown product, incomplete or duplicate buyer {}",
                b.buyer_id
            );
            if let Some(q) = &b.comparison {
                ensure!(
                    q.year >= b.contact.year
                        && [&q.route, &q.reference, &q.competitor]
                            .iter()
                            .all(|s| !s.trim().is_empty())
                        && positive(q.landed_unit_usd)
                        && positive(q.rival_unit_usd),
                    "invalid competitive quote"
                );
            }
            let mut after = b.comparison.as_ref().map(|q| q.year);
            for p in &b.payments {
                ensure!(
                    after.is_some_and(|y| p.year >= y)
                        && unique(&mut invoices, &p.invoice)
                        && unique(&mut deliveries, &p.delivery)
                        && unique(&mut receipts, &p.receipt)
                        && positive(p.accepted_units)
                        && positive(p.collected_usd),
                    "payment requires a prior quote and unique invoice, delivery and collection"
                );
                after = Some(p.year);
            }
            if let Some(id) = &b.facility_id {
                ensure!(
                    self.facilities
                        .iter()
                        .any(|f| &f.id == id && f.product == b.product && f.unit == b.unit),
                    "facility must match the product and unit for {}",
                    b.buyer_id
                );
            }
            for k in &b.contracts {
                ensure!(
                    b.facility_id.is_some()
                        && b.payments.len() >= 2
                        && k.year >= b.payments[1].year
                        && positive(k.units)
                        && positive(k.unit_usd)
                        && positive(k.units * k.unit_usd)
                        && unique(&mut invoices, &k.order_id),
                    "forward order needs a distinct ID, paid repeat and matching facility"
                );
            }
        }
        Ok(())
    }
}

#[derive(Serialize)]
pub struct Pipeline {
    pub year: u32,
    pub product: String,
    pub buyer_id: String,
    pub destination: String,
    pub stage: usize,
    pub status: &'static str,
    pub route: String,
    pub facility_id: String,
    pub trial_usd: f64,
    pub repeat_usd: f64,
    pub order_usd: f64,
    pub supported_usd: f64,
    pub reserved_units: f64,
    pub unit: String,
}

pub const STAGES: [&str; 6] = [
    "Opportunity identified",
    "Buyer approached",
    "Competing offer and route checked",
    "Paid trial completed",
    "Repeat order collected",
    "Capacity funded and commissioned",
];

/// Allocate the shared, dated input reservation once across buyers. A sale
/// already collected consumes capacity first. An unsigned renewal has no value.
pub fn pipeline(r: &Register, b: &Ledger) -> Vec<Pipeline> {
    let mut rows = Vec::with_capacity(b.lines.len());
    for line in &b.lines {
        let start = rows.len();
        let year = line.year;
        let mut spent = 0.;
        let mut requested = 0.;
        for buyer in r
            .buyers
            .iter()
            .filter(|x| x.product == line.product && x.contact.year <= year)
        {
            let quote = buyer.comparison.as_ref().filter(|q| q.year <= year);
            let count = buyer.payments.iter().take_while(|x| x.year <= year).count();
            let facility = r.facilities.iter().find(|f| {
                Some(&f.id) == buyer.facility_id.as_ref() && f.commissioning.year <= year
            });
            let stage = match count {
                0 => 1 + usize::from(quote.is_some()),
                1 => 3,
                _ => 4 + usize::from(facility.is_some()),
            };
            let trial_usd = buyer
                .payments
                .first()
                .filter(|x| x.year == year)
                .map_or(0., |x| x.collected_usd);
            let repeat_usd = buyer
                .payments
                .iter()
                .skip(1)
                .filter(|x| x.year == year)
                .map(|x| x.collected_usd)
                .sum::<f64>();
            spent += trial_usd + repeat_usd;
            let orders = buyer.contracts.iter().filter(|x| x.year == year);
            let order_usd = orders.clone().map(|x| x.units * x.unit_usd).sum::<f64>();
            let mut fraction = 0.;
            if let Some(f) = facility {
                let customers = r
                    .buyers
                    .iter()
                    .filter(|x| x.facility_id == buyer.facility_id);
                let used = customers
                    .clone()
                    .flat_map(|x| &x.payments)
                    .filter(|x| x.year == year)
                    .map(|x| x.accepted_units)
                    .sum::<f64>();
                let need = customers
                    .flat_map(|x| &x.contracts)
                    .filter(|x| x.year == year)
                    .map(|x| x.units)
                    .sum::<f64>();
                if let Some(res) = f.reservations.get(&year)
                    && need > 0.
                    && stage == 5
                {
                    fraction = ((res.units.min(f.annual_units) - used).max(0.) / need).min(1.);
                }
            }
            requested += order_usd * fraction;
            rows.push(Pipeline {
                year,
                product: line.product.clone(),
                buyer_id: buyer.buyer_id.clone(),
                destination: buyer.destination.clone(),
                stage,
                status: STAGES[stage],
                route: quote.map(|q| q.route.clone()).unwrap_or_default(),
                facility_id: facility.map(|f| f.id.clone()).unwrap_or_default(),
                trial_usd,
                repeat_usd,
                order_usd,
                supported_usd: order_usd * fraction,
                reserved_units: orders.map(|x| x.units).sum::<f64>() * fraction,
                unit: buyer.unit.clone(),
            });
        }
        if start == rows.len() {
            rows.push(Pipeline {
                year,
                product: line.product.clone(),
                stage: 0,
                status: STAGES[0],
                buyer_id: String::new(),
                destination: String::new(),
                route: String::new(),
                facility_id: String::new(),
                unit: String::new(),
                trial_usd: 0.,
                repeat_usd: 0.,
                order_usd: 0.,
                supported_usd: 0.,
                reserved_units: 0.,
            });
        }
        // Coverage of this plan's deliverable output, never incremental receipts.
        // Physical deliveries already reflect staffing, infrastructure and dispatch.
        if requested > 0. {
            let cover = ((line.delivered_bn.min(line.capacity_bn) * 1e9 - spent).max(0.)
                / requested)
                .min(1.);
            for row in &mut rows[start..] {
                row.supported_usd *= cover;
            }
        }
    }
    rows
}

#[derive(Serialize)]
pub struct Comparison {
    pub case: &'static str,
    pub year: u32,
    pub residents_m: f64,
    pub household_bn: f64,
    pub purchases_per_person: f64,
    pub exports_bn: f64,
    pub housing_gap: f64,
    pub provision_gaps: u32,
    pub short_months: u32,
    pub running_mw: f64,
    pub grid_gwh: f64,
    pub supported_usd: f64,
}

pub fn compare(c: &Country, id: u32, book: &Ledger) -> Result<Vec<Comparison>> {
    let mut results = Vec::new();
    let e = &c.grid.economy;
    let center = e.population_targets_m;
    for (case, factor) in [
        ("lower", 1. - e.population_spread),
        ("central", 1.),
        ("higher", 1. + e.population_spread),
        ("project backed", 1.),
    ] {
        let alternative;
        let b = if case == "central"
            || (case == "project backed" && e.evidence.require_grid_projects)
        {
            book
        } else {
            let mut grid = c.grid.clone();
            grid.economy.population_targets_m = center.map(|n| n * factor);
            if case == "project backed" {
                grid.economy.evidence.require_grid_projects = true;
            }
            alternative = Country::open(&c.root, grid)?.replay(id)?.1;
            &alternative
        };
        for (y, plant) in b.years.iter().zip(&b.power_stations) {
            results.push(Comparison {
                case,
                year: y.year,
                residents_m: y.residents_m,
                household_bn: y.household_bn,
                purchases_per_person: y.purchases_per_person,
                exports_bn: y.exports_bn,
                housing_gap: y.housing_gap,
                provision_gaps: y.provision_gaps,
                short_months: y.short_months,
                running_mw: plant.running_mw,
                grid_gwh: plant.supply_gwh,
                supported_usd: b
                    .export_evidence
                    .iter()
                    .filter(|r| r.year == y.year)
                    .map(|r| r.supported_usd)
                    .sum(),
            });
        }
    }
    Ok(results)
}
