//! Compare Iraqi production methods with external offers. A screen is not a sale.
//! The experiment splits existing export lines before the normal national auction.
use crate::inputs::{Economy, Product, Source};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;

// Annual US CPI-U. Conversion only, not a product-specific deflator.
const REAL: f64 = 313.689 / 321.943;
const CLOTHING: &str = "Clothing & footwear";
const BEAUTY: &str = "Beauty, fragrances & personal care";

#[derive(Clone, Deserialize)]
struct Leader {
    usd: f64,
    quantity: f64,
}
#[derive(Clone, Deserialize)]
struct Market {
    hs: String,
    uk_usd: f64,
    leaders: [Leader; 3],
}
impl Market {
    fn parent(&self) -> &'static str {
        if self.hs.starts_with('6') {
            CLOTHING
        } else {
            BEAUTY
        }
    }
    fn value(&self) -> f64 {
        self.leaders.iter().map(|x| x.usd).sum::<f64>() * REAL
    }
    fn volume(&self) -> f64 {
        self.leaders.iter().map(|x| x.quantity).sum()
    }
    fn benchmark(&self) -> f64 {
        self.leaders
            .iter()
            .map(|l| l.usd / l.quantity)
            .reduce(f64::min)
            .unwrap()
            * REAL
    }
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Method {
    pub plant_usd: f64,
    pub hourly_usd: f64,
    pub workers: u32,
    pub starts_hour: f64,
    pub yield_pct: f64,
    pub returns_pct: f64,
    pub days: u32,
    pub blind_pct: f64,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Trial {
    pub name: String,
    pub hs: String,
    pub opens: u32,
    pub local_cents: f64,
    pub input_cents: f64,
    pub shipping_cents: f64,
    pub peer_units_hour: f64,
    pub peer_days: u32,
    pub peer_returns_pct: f64,
    pub standard: Method,
    pub automated: Method,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(default, deny_unknown_fields)]
pub struct Policy {
    pub enabled: bool,
    pub automated: bool,
    pub assume_checks: bool,
    pub run_pct: f64,
    pub rival_gain_pct: f64,
    pub shipping_pct: f64,
    pub reach_pct: f64,
    pub renewal_pct: f64,
    pub markup_pct: f64,
    pub scheduled_hours: f64,
    pub recovery_years: f64,
    pub build_years: usize,
    pub trials: Vec<Trial>,
}
impl Default for Policy {
    fn default() -> Self {
        Self {
            enabled: false,
            automated: true,
            assume_checks: false,
            run_pct: 80.,
            rival_gain_pct: 1.,
            shipping_pct: 100.,
            reach_pct: 50.,
            renewal_pct: 70.,
            markup_pct: 10.,
            scheduled_hours: 4000.,
            recovery_years: 10.,
            build_years: 2,
            trials: serde_json::from_str(include_str!("world_design.json")).unwrap(),
        }
    }
}

#[derive(Clone, Copy)]
pub struct Screen {
    pub qualified: bool,
    pub volume_share: f64,
    pub gain: f64,
}
impl Screen {
    pub fn relative(self, opening: f64, year: u32) -> f64 {
        opening / (1. - self.gain).powi(year.saturating_sub(2025) as i32)
    }
}
#[derive(Clone, Serialize, Default)]
pub struct ResultLine {
    pub year: u32,
    pub product: String,
    pub hs: String,
    pub annual_units: f64,
    pub units_per_staff_hour: f64,
    pub direct_cents: f64,
    pub operations_cents: f64,
    pub capital_cents: f64,
    pub shipping_cents: f64,
    pub indirect_cents: f64,
    pub markup_cents: f64,
    pub bid_cents: f64,
    pub rival_cents: f64,
    pub faster: bool,
    pub reliable: bool,
    pub preferred: bool,
    pub productive: bool,
    pub status: &'static str,
    pub eligible: bool,
    pub awards_usd: f64,
    pub investment_usd: f64,
    pub receipts_usd: f64,
    pub repeat_usd: f64,
    pub net_fx_usd: f64,
    pub installed_units: f64,
    pub delivered_units: f64,
    pub documented_trial_usd: f64,
    pub documented_repeat_usd: f64,
}
impl ResultLine {
    fn passes(&self) -> bool {
        self.faster && self.reliable && self.preferred && self.productive
    }
}

struct Costed<'a> {
    trial: &'a Trial,
    plant: &'a Method,
    market: Market,
    foreign_cents: f64,
    screen: Screen,
    bid: ResultLine,
}
fn price(e: &Economy) -> Result<Vec<Costed<'_>>> {
    let p = &e.world;
    let markets: Vec<Market> = serde_json::from_str(include_str!("world_prices.json"))?;
    let pct = |x: f64| (0.0..=100.).contains(&x);
    let nonnegative = |x: f64| x.is_finite() && x >= 0.;
    ensure!(
        pct(p.run_pct)
            && p.run_pct > 0.
            && pct(p.reach_pct)
            && pct(p.renewal_pct)
            && nonnegative(p.shipping_pct)
            && nonnegative(p.markup_pct)
            && (0.0..100.).contains(&p.rival_gain_pct)
            && (0.0..=8784.).contains(&p.scheduled_hours)
            && p.scheduled_hours > 0.
            && p.recovery_years.is_finite()
            && p.recovery_years > 0.
            && p.build_years > 0
            && p.build_years <= u32::MAX as usize - 2050
            && !p.trials.is_empty(),
        "invalid factory terms"
    );
    let mut hs = BTreeSet::new();
    let mut names = BTreeSet::new();
    p.trials
        .iter()
        .map(|t| {
            let market = markets
                .iter()
                .find(|v| v.hs == t.hs)
                .context("missing overseas comparator")?;
            ensure!(
                hs.insert(&t.hs)
                    && names.insert(t.name.trim().to_lowercase())
                    && !t.name.trim().is_empty()
                    && (2027..=2050).contains(&t.opens)
                    && t.peer_days > 0
                    && pct(t.peer_returns_pct)
                    && t.peer_units_hour > 0.
                    && t.peer_units_hour.is_finite()
                    && [t.local_cents, t.input_cents, t.shipping_cents]
                        .into_iter()
                        .all(nonnegative),
                "duplicate or invalid trial {}",
                t.name
            );
            for m in [&t.standard, &t.automated] {
                ensure!(
                    m.plant_usd > 0.
                        && m.plant_usd.is_finite()
                        && nonnegative(m.hourly_usd)
                        && m.workers > 0
                        && m.starts_hour > 0.
                        && m.starts_hour.is_finite()
                        && m.days > 0
                        && pct(m.yield_pct)
                        && m.yield_pct > 0.
                        && pct(m.blind_pct)
                        && pct(m.returns_pct)
                        && m.returns_pct < 100.,
                    "invalid production method {}",
                    t.name
                )
            }
            let m = if p.automated {
                &t.automated
            } else {
                &t.standard
            };
            let kept = m.yield_pct / 100. * (1. - m.returns_pct / 100.);
            let good = m.starts_hour * kept;
            let productivity = good / m.workers as f64;
            let annual = good * p.scheduled_hours * p.run_pct / 100.;
            let shipping = t.shipping_cents * p.shipping_pct / 100. / (1. - m.returns_pct / 100.);
            // National input costs include direct imports plus an indirect share of sales.
            // Recover both in the quote. Neither overhead nor amortisation is posted
            // a second time to national accounts.
            let foreign = t.input_cents / kept + shipping;
            let direct = (t.local_cents + t.input_cents * e.imported_price) / kept;
            let operations = m.hourly_usd * 100. / good;
            let recovery = m.plant_usd * 100. / annual / p.recovery_years;
            let subtotal = direct + shipping * e.imported_price + operations + recovery;
            let total = subtotal * (1. + p.markup_pct / 100.)
                / (1. - e.export_indirect_inputs * e.imported_price);
            let rival = 100. * market.benchmark() * e.machines.rival_price;
            ensure!(
                annual.is_finite()
                    && annual > 0.
                    && total.is_finite()
                    && total > 0.
                    && foreign <= total
                    && rival > 0.
                    && rival.is_finite()
                    && (m.plant_usd / annual / total * 100.).is_finite(),
                "invalid unit economics {}",
                t.name
            );
            let bid = ResultLine {
                product: t.name.clone(),
                hs: t.hs.clone(),
                annual_units: annual,
                units_per_staff_hour: productivity,
                direct_cents: direct,
                operations_cents: operations,
                capital_cents: recovery,
                shipping_cents: shipping * e.imported_price,
                markup_cents: subtotal * p.markup_pct / 100.,
                indirect_cents: total * e.export_indirect_inputs * e.imported_price,
                bid_cents: total,
                rival_cents: rival,
                faster: m.days <= t.peer_days,
                reliable: m.returns_pct <= t.peer_returns_pct,
                preferred: m.blind_pct > 50.,
                productive: productivity > t.peer_units_hour,
                ..Default::default()
            };
            ensure!(
                market.value() <= market.uk_usd * REAL && market.volume() > 0.,
                "invalid reported trade"
            );
            let screen = Screen {
                // An undercut changes the invoice for the same articles or kg.
                // Only explicit changes to market demand can grow this volume.
                volume_share: (market.volume() * total / 100. / market.value()).min(1.),
                qualified: p.assume_checks && bid.passes(),
                gain: p.rival_gain_pct / 100.,
            };
            ensure!(
                screen.relative(total / rival, 2050).is_finite(),
                "invalid peer trend"
            );
            Ok(Costed {
                trial: t,
                plant: m,
                market: market.clone(),
                foreign_cents: foreign,
                screen,
                bid,
            })
        })
        .collect()
}

pub fn split(e: &Economy, lines: &mut Vec<Product>) -> Result<()> {
    let p = &e.world;
    if !p.enabled {
        return Ok(());
    }
    let offers = price(e)?;
    for parent in [CLOTHING, BEAUTY] {
        let original = lines
            .iter_mut()
            .find(|l| l.name == parent)
            .context("missing benchmark product family")?;
        let sector = original.sector;
        let Source::Market { pool, .. } = &mut original.source else {
            anyhow::bail!("invalid export family")
        };
        let selected = || offers.iter().filter(|x| x.market.parent() == parent);
        let total = selected().map(|x| x.market.value() / 1e9).sum::<f64>();
        if total <= 0. {
            continue;
        }
        // Transfer a slice of the original market once, even when a trial fails.
        // Scale proportionally when another policy has reduced the parent pool.
        let reserve = pool.min(total);
        *pool -= reserve;
        for x in selected() {
            let bid = &x.bid;
            ensure!(
                !lines
                    .iter()
                    .any(|l| l.name.trim().eq_ignore_ascii_case(x.trial.name.trim())),
                "product already offered"
            );
            lines.push(Product {
                name: x.trial.name.clone(),
                sector,
                opens: x.trial.opens,
                price: bid.bid_cents / 100.,
                cost: x.plant.plant_usd / bid.annual_units * 100. / bid.bid_cents,
                inputs: x.foreign_cents / bid.bid_cents,
                lag: p.build_years,
                renew: p.renewal_pct / 100.,
                service: false,
                buyer_terms: false,
                source: Source::Market {
                    proposed: true,
                    screen: Some(x.screen),
                    pool: reserve * (x.market.value() / 1e9 / total),
                    reach: p.reach_pct / 100.,
                    channel: 0.,
                    cost: 1.,
                    price_ratio: bid.bid_cents / bid.rival_cents,
                    profile: None,
                    gain: 0.,
                    food: false,
                    medical: false,
                },
            });
        }
    }
    Ok(())
}

pub fn report(e: &Economy, b: &crate::engine::Ledger) -> Result<Vec<ResultLine>> {
    if !e.world.enabled {
        return Ok(vec![]);
    }
    let mut rows = Vec::new();
    for x in price(e)? {
        for l in b.lines.iter().filter(|l| l.product == x.trial.name) {
            let mut r = x.bid.clone();
            r.year = l.year;
            let ratio = x.screen.relative(r.bid_cents / r.rival_cents, l.year);
            r.rival_cents = r.bid_cents / ratio;
            r.status = if !e.world.assume_checks {
                "Tests unverified"
            } else if !r.passes() {
                "Redesign"
            } else if ratio >= 1. {
                "Price behind"
            } else if l.year < x.trial.opens {
                "Before market entry"
            } else {
                "Competitive in scenario"
            };
            r.eligible = x.screen.qualified && ratio < 1. && l.year >= x.trial.opens;
            r.awards_usd = l.eligible_orders_bn * 1e9;
            r.investment_usd = l.investment_bn * 1e9;
            r.receipts_usd = l.receipts_bn * 1e9;
            r.repeat_usd = l.repeat_bn * 1e9;
            r.net_fx_usd = l.net_fx_bn * 1e9;
            r.installed_units = l.capacity_bn * 1e11 / r.bid_cents;
            r.delivered_units = l.delivered_bn * 1e11 / r.bid_cents;
            for doc in b
                .export_evidence
                .iter()
                .filter(|v| v.product == r.product && v.year == r.year)
            {
                r.documented_trial_usd += doc.trial_usd;
                r.documented_repeat_usd += doc.repeat_usd;
            }
            ensure!(
                r.eligible || (r.receipts_usd == 0. && r.awards_usd == 0.),
                "ineligible benchmark award"
            );
            rows.push(r)
        }
    }
    ensure!(
        rows.len() == e.world.trials.len() * b.years.len(),
        "missing international comparison"
    );
    Ok(rows)
}
