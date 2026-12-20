//! Add proposed businesses and resident services to the normal national books.
//! A proposal changes bids and resource use. It never supplies a paid order.
use crate::inputs::{Industry, Product, Source};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Debug, Default, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Portfolio {
    /// Fraction of flexible peak demand rescheduled outside peak weeks.
    pub visitor_rescheduling: f64,
    /// Fractional change to the construction quote for each guest room.
    pub room_cost_change: f64,
    pub household_offers: Vec<HouseholdOffer>,
    pub sectors: Vec<Sector>,
    pub offers: Vec<Offer>,
    pub services: Vec<crate::services::Activity>,
    pub household_weights: BTreeMap<String, f64>,
    pub service_weights: BTreeMap<String, f64>,
    pub market_factors: BTreeMap<String, f64>,
    pub ecology_share: Option<f64>,
    pub automation_investment_share: Option<f64>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct HouseholdOffer {
    pub name: String,
    pub category: String,
    pub unit: String,
    pub price_usd: f64,
    pub first_year: u32,
    pub weight: f64,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Sector {
    pub name: String,
    pub task: String,
    pub network: String,
    pub units_per_bn: f64,
    pub specialists_per_bn: f64,
    pub opening_mentors: f64,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Offer {
    pub name: String,
    pub industry: String,
    pub service: bool,
    pub first_market_year: u32,
    pub build_years: usize,
    pub price_usd: f64,
    pub rival_usd: f64,
    #[serde(default)]
    pub annual_cost_gain: f64,
    pub capital_per_unit_usd: f64,
    pub imported_share: f64,
    pub market_bn: f64,
    pub reach: f64,
    pub renewal: f64,
}

fn key(name: &str) -> String {
    name.split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
        .to_lowercase()
}

impl Portfolio {
    pub fn extend_sectors(&self, sectors: &mut Vec<Industry>) -> Result<()> {
        let mut names: BTreeSet<_> = sectors.iter().map(|s| key(&s.industry)).collect();
        for s in &self.sectors {
            ensure!(
                !key(&s.name).is_empty()
                    && names.insert(key(&s.name))
                    && [s.units_per_bn, s.specialists_per_bn, s.opening_mentors]
                        .iter()
                        .all(|v| v.is_finite() && *v >= 0.),
                "duplicate or invalid industry {}",
                s.name
            );
            sectors.push(Industry {
                task: s.task.clone(),
                network: s.network.clone(),
                industry: s.name.clone(),
                units_per_bn: s.units_per_bn,
                specialists_per_bn: s.specialists_per_bn,
                employed_2021: s.opening_mentors,
            });
        }
        Ok(())
    }

    pub fn apply(&self, lines: &mut Vec<Product>, sectors: &[Industry]) -> Result<()> {
        let mut names: BTreeSet<_> = lines.iter().map(|p| key(&p.name)).collect();
        for p in &self.offers {
            ensure!(
                !key(&p.name).is_empty() && names.insert(key(&p.name)),
                "missing or duplicate product {}",
                p.name
            );
            let sector = sectors
                .iter()
                .position(|s| s.industry == p.industry)
                .with_context(|| format!("unknown industry {}", p.industry))?;
            ensure!(
                p.first_market_year >= 2027
                    && p.build_years > 0
                    && p.build_years <= u32::MAX as usize - 2050
                    && [
                        p.price_usd,
                        p.rival_usd,
                        p.capital_per_unit_usd,
                        p.price_usd / p.rival_usd,
                        p.capital_per_unit_usd / p.price_usd
                    ]
                    .iter()
                    .all(|v| v.is_finite() && *v > 0.)
                    && (0.0..1.).contains(&p.annual_cost_gain)
                    && p.market_bn >= 0.
                    && p.market_bn.is_finite()
                    && [p.reach, p.imported_share, p.renewal]
                        .iter()
                        .all(|v| (0.0..=1.).contains(v)),
                "invalid date, unit economics or shares for {}",
                p.name
            );
            lines.push(Product {
                name: p.name.clone(),
                sector,
                opens: p.first_market_year,
                price: p.price_usd,
                cost: p.capital_per_unit_usd / p.price_usd,
                inputs: p.imported_share,
                lag: p.build_years,
                renew: p.renewal,
                service: p.service,
                buyer_terms: false,
                source: Source::Market {
                    pool: p.market_bn,
                    reach: p.reach,
                    channel: 0.,
                    cost: 1.,
                    price_ratio: p.price_usd / p.rival_usd,
                    profile: None,
                    gain: p.annual_cost_gain,
                    food: false,
                    medical: false,
                    proposed: true,
                    screen: None,
                },
            });
        }
        for (name, &factor) in &self.market_factors {
            let line = lines
                .iter_mut()
                .find(|p| &p.name == name)
                .with_context(|| format!("unknown market {name}"))?;
            let Source::Market { pool, .. } = &mut line.source else {
                anyhow::bail!("{name} uses route or parent orders")
            };
            ensure!(
                line.opens != u32::MAX || name == "Tourism & hospitality",
                "{name} has no independent market"
            );
            ensure!(
                factor >= 0. && (*pool * factor).is_finite(),
                "invalid market multiplier for {name}"
            );
            *pool *= factor;
        }
        Ok(())
    }
}
