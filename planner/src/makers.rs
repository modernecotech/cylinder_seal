//! Follow-on contracts originate in last year's paid work. A host locates
//! part of a commissioned national service, so its bill is never added to GDP.
use crate::{
    construction::Sites,
    data,
    engine::{Ledger, Line},
    inputs::{Economy, Inputs, Product, Site, Source, Venture},
    production::fill,
    services::{Catalogue as Services, Delivered, Offer},
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeSet, path::Path};

#[derive(Deserialize)]
struct Host {
    place: String,
    first: u32,
    ha: f64,
    reuse: f64,
}
#[derive(Deserialize)]
struct Use {
    id: String,
    asset: String,
    activity: String,
    ha_per_100: f64,
    units_per_ha: f64,
    m3_per_ha: f64,
    orders_per_ha: f64,
    #[serde(skip)]
    site: Option<usize>,
    #[serde(skip)]
    service: usize,
}
#[derive(Deserialize)]
struct Desert {
    sites: Vec<Host>,
    uses: Vec<Use>,
    reuse_m3_per_district: f64,
    reuse_usd_per_m3: f64,
}
enum Parent {
    Land(usize),
    Freight(usize),
    Sale(usize),
}
struct Link {
    parent: Parent,
    root: String,
    stage: usize,
    quote: Venture,
    product: usize,
}
pub struct Catalogue {
    land: Desert,
    links: Vec<Link>,
    sanitation: usize,
    requests: Vec<f64>,
}
impl Catalogue {
    pub(crate) fn opening_ratio(&self, index: usize) -> f64 {
        let q = &self.links[index].quote;
        q.price_usd / q.rival_usd
    }

    pub fn read(root: &Path, sites: &[Site], services: &Services) -> Result<Self> {
        let mut land: Desert = serde_json::from_slice(&data::read(root.join("desert.json"))?)?;
        let site = |id: &str| {
            sites
                .iter()
                .position(|s| s.id == id)
                .with_context(|| format!("missing site {id}"))
        };
        let mut requests = vec![0.; sites.len() + 1];
        let (mut names, mut tasks, mut places) =
            (BTreeSet::new(), BTreeSet::new(), BTreeSet::new());
        for h in &land.sites {
            ensure!(
                places.insert(h.place.clone()) && h.ha >= 0. && h.reuse >= 0.,
                "invalid host {}",
                h.place
            )
        }
        for u in &mut land.uses {
            ensure!(
                names.insert(u.id.clone())
                    && tasks.insert(u.activity.clone())
                    && u.units_per_ha > 0.
                    && u.orders_per_ha > 0.
                    && u.m3_per_ha >= 0.
                    && u.ha_per_100 >= 0.,
                "invalid parcel {}",
                u.id
            );
            u.site = if u.asset == "grid" {
                None
            } else {
                Some(site(&u.asset)?)
            };
            u.service = services
                .index(&u.activity)
                .context("missing site service")?;
            requests[u.site.unwrap_or(sites.len())] += u.ha_per_100 * 0.01 * u.units_per_ha;
            // The shared-equipment offer uses dry panel and habitat maintenance.
            if matches!(u.id.as_str(), "solar" | "ecology") {
                u.m3_per_ha = 0.;
            }
        }
        ensure!(
            (land.uses.iter().map(|u| u.ha_per_100).sum::<f64>() - 100.).abs() < 1e-8
                && land.reuse_usd_per_m3 > 0.
                && land.reuse_m3_per_district >= 0.,
            "invalid land or treatment shares"
        );
        Ok(Self {
            land,
            links: vec![],
            sanitation: site("sanitation")?,
            requests,
        })
    }
    pub fn load(
        &mut self,
        root: &Path,
        lines: &mut Vec<Product>,
        e: &Economy,
        sector: impl Fn(&str) -> Result<usize>,
    ) -> Result<()> {
        let mut omitted = BTreeSet::new();
        for q in data::load::<Venture>(root, "ventures")? {
            if omitted.contains(&q.source) {
                omitted.insert(q.offer);
                continue;
            }
            let (parent, origin, stage) = if let Some(i) =
                self.land.uses.iter().position(|u| u.id == q.source)
            {
                (Parent::Land(i), q.source.clone(), 1)
            } else if let Some(i) = self.links.iter().position(|p| p.quote.offer == q.source) {
                (
                    Parent::Sale(i),
                    self.links[i].root.clone(),
                    self.links[i].stage + 1,
                )
            } else {
                let i = lines
                    .iter()
                    .position(|p| p.name == q.source && matches!(p.source, Source::Freight { .. }))
                    .context("missing source for manufacturer")?;
                (Parent::Freight(i), q.source.clone(), 1)
            };
            if !e.all_ventures && !matches!(origin.as_str(), "workshops" | "culture") {
                omitted.insert(q.offer);
                continue;
            }
            ensure!(
                !lines.iter().any(|p| p.name == q.offer)
                    && !self
                        .links
                        .iter()
                        .any(|l| l.quote.buyer == q.buyer || l.quote.source == q.source)
                    && q.units_per_contract > 0.
                    && q.source_units_per_bid > 0.
                    && q.price_usd > 0.
                    && q.rival_usd > 0.
                    && (0.0..=1.).contains(&q.win)
                    && q.factory <= 1,
                "invalid or duplicate maker bid {}",
                q.offer
            );
            let product = lines.len();
            lines.push(Product {
                name: q.offer.clone(),
                sector: sector(&q.industry)?,
                opens: 2028,
                price: q.price_usd,
                cost: q.capital_usd / q.price_usd,
                inputs: q.parts_usd / q.price_usd,
                lag: 1,
                renew: q.renew,
                service: q.factory == 0,
                buyer_terms: true,
                source: Source::Maker {
                    index: self.links.len(),
                },
            });
            self.links.push(Link {
                parent,
                root: origin,
                stage,
                quote: q,
                product,
            });
        }
        Ok(())
    }
}

#[derive(Serialize, Default)]
pub struct Location {
    pub year: u32,
    pub place: String,
    #[serde(rename = "use")]
    pub activity_use: String,
    pub asset: String,
    pub bid_ha: f64,
    pub before_water_ha: f64,
    pub ha: f64,
    pub asset_units: f64,
    pub reuse_m3: f64,
    pub treatment_m: f64,
    pub activity: String,
    pub unit: String,
    pub delivered: f64,
    pub paid_h: f64,
    pub voluntary_h: f64,
    pub power_gwh: f64,
    pub service_water_m3: f64,
    pub local_iqd_bn: f64,
    pub service_fx_m: f64,
}
#[derive(Serialize)]
pub struct Contract {
    pub year: u32,
    pub origin: String,
    pub stage: usize,
    pub offer: String,
    pub source: String,
    pub source_units: f64,
    pub buyer: String,
    pub bids: f64,
    pub unit: String,
    pub price_usd: f64,
    pub rival_usd: f64,
    pub requested: f64,
    pub available: f64,
    pub delivered: f64,
    pub paid: f64,
    pub first_paid: f64,
    pub repeat_paid: f64,
    pub carried: f64,
    pub unfilled_first: f64,
    pub investment_bn: f64,
    pub sold_bn: f64,
    pub inputs_bn: f64,
    pub fees_bn: f64,
    pub net_bn: f64,
    pub iraqi_inputs_bn: f64,
    pub payroll_provision_bn: f64,
    pub margin_bn: f64,
    pub owner_accrual_bn: f64,
}

#[derive(Clone, Default)]
struct Account {
    source: f64,
    waiting: f64,
    seen: f64,
    first: f64,
}
pub struct Network {
    accounts: Vec<Account>,
    use_units: Vec<f64>,
    fractions: Vec<f64>,
}
impl Network {
    pub fn new(c: &Catalogue) -> Self {
        Self {
            accounts: vec![Account::default(); c.links.len()],
            use_units: vec![0.; c.land.uses.len()],
            fractions: vec![0.; c.land.uses.len()],
        }
    }
    pub fn prospects(&self, c: &Catalogue, i: usize) -> f64 {
        let q = &c.links[i].quote;
        self.accounts[i].source / q.source_units_per_bid * q.units_per_contract * q.price_usd / 1e9
    }
    pub fn bid(&self, c: &Catalogue, i: usize, previous: f64, demand: f64) -> (f64, f64) {
        let q = &c.links[i].quote;
        if q.price_usd > q.rival_usd {
            return (0., 0.);
        }
        let a = &self.accounts[i];
        let fresh = a.source / q.source_units_per_bid * q.units_per_contract * q.win * demand;
        let repeat = previous * q.renew;
        (repeat + (fresh + a.waiting) * q.price_usd / 1e9, repeat)
    }
    #[allow(clippy::too_many_arguments)]
    pub fn sell<const DETAIL: bool>(
        &mut self,
        c: &Catalogue,
        e: &Economy,
        i: usize,
        orders: f64,
        prior: f64,
        paid: f64,
        renewed: f64,
        delivered: f64,
        line: Option<&Line>,
        margin: f64,
        owner: f64,
        ledger: &mut Vec<Contract>,
    ) {
        let l = &c.links[i];
        let q = &l.quote;
        let a = &mut self.accounts[i];
        let unit = q.price_usd / 1e9;
        let requested = orders / unit;
        let repeat = if q.price_usd <= q.rival_usd {
            prior * q.renew / unit
        } else {
            0.
        };
        let unfilled = (requested - repeat.max(delivered / unit)).max(0.);
        a.first = (paid - renewed).max(0.) / unit;
        if DETAIL {
            let r = line.unwrap();
            ledger.push(Contract {
                year: r.year,
                origin: l.root.clone(),
                stage: l.stage,
                offer: q.offer.clone(),
                source: q.source.clone(),
                source_units: a.source,
                buyer: q.buyer.clone(),
                bids: a.source / q.source_units_per_bid,
                unit: q.unit.clone(),
                price_usd: q.price_usd,
                rival_usd: q.rival_usd,
                requested,
                available: r.capacity_bn / unit,
                delivered: delivered / unit,
                paid: paid / unit,
                first_paid: a.first,
                repeat_paid: renewed / unit,
                carried: a.waiting,
                unfilled_first: unfilled,
                investment_bn: r.investment_bn,
                sold_bn: paid,
                inputs_bn: r.imported_inputs_bn,
                fees_bn: r.fees_bn,
                net_bn: r.net_fx_bn,
                iraqi_inputs_bn: r.iraqi_inputs_bn,
                payroll_provision_bn: (paid
                    - r.imported_inputs_bn
                    - r.iraqi_inputs_bn * (1. - e.tool_raw_share - e.tool_advanced_share)
                    - r.fees_bn)
                    .max(0.)
                    * 0.25,
                margin_bn: margin,
                owner_accrual_bn: owner,
            });
        }
        a.waiting = if e.buyer_waits {
            unfilled * q.renew
        } else {
            0.
        };
    }

    #[allow(clippy::too_many_arguments)]
    pub fn close<const DETAIL: bool>(
        &mut self,
        d: &Inputs,
        e: &Economy,
        year: u32,
        grid: f64,
        sites: &Sites,
        offer: &Offer,
        paid: &Delivered,
        freight: impl Fn(usize) -> f64,
        b: &mut Ledger,
    ) {
        let c = &d.makers;
        let active = || {
            c.land
                .sites
                .iter()
                .filter(|h| e.desert_consent && h.first <= year)
        };
        let area = active().map(|h| h.ha).sum::<f64>();
        self.use_units.fill(0.);
        if area > 0. {
            let mut water_per_ha = 0.;
            for (i, u) in c.land.uses.iter().enumerate() {
                let fraction = u.ha_per_100 * 0.01;
                let service = d.services.quantity(u.service, offer, paid);
                let available = u.site.map_or(grid, |j| sites.assets[j].installed);
                let need = area * c.requests[u.site.unwrap_or(d.sites.len())];
                self.fractions[i] = fraction
                    * fill(available, need).min(fill(service, area * fraction * u.orders_per_ha));
                water_per_ha += self.fractions[i] * u.m3_per_ha;
            }
            let sanitation = &sites.assets[c.sanitation];
            let cost = c.land.reuse_usd_per_m3;
            let budget = sanitation.value * d.sites[c.sanitation].operations * 1e9;
            let supply = (sanitation.installed * c.land.reuse_m3_per_district).min(budget / cost);
            let request = |h: &Host| (h.reuse * 1e6 * e.reclaimed_water).min(h.ha * water_per_ha);
            let served = fill(supply, active().map(request).sum());
            for h in active() {
                let water = fill(request(h) * served, h.ha * water_per_ha);
                for (i, u) in c.land.uses.iter().enumerate() {
                    let before = h.ha * self.fractions[i];
                    let ha = if u.m3_per_ha > 0. {
                        before * water
                    } else {
                        before
                    };
                    let qty = ha * u.orders_per_ha;
                    self.use_units[i] += qty;
                    if DETAIL {
                        let s = &b.public_services
                            [b.public_services.len() - d.services.service_count() + u.service];
                        let part = if s.delivered > 0. {
                            qty / s.delivered
                        } else {
                            0.
                        };
                        let used = ha * u.m3_per_ha;
                        b.maker_sites.push(Location {
                            year,
                            place: h.place.clone(),
                            activity_use: u.id.clone(),
                            asset: u.asset.clone(),
                            bid_ha: h.ha * u.ha_per_100 / 100.,
                            before_water_ha: before,
                            ha,
                            asset_units: ha * u.units_per_ha,
                            reuse_m3: used,
                            treatment_m: used * cost / 1e6,
                            activity: u.activity.clone(),
                            unit: s.unit.clone(),
                            delivered: qty,
                            paid_h: part * s.paid_h,
                            voluntary_h: part * s.voluntary_h,
                            power_gwh: part * s.power_gwh,
                            service_water_m3: part * s.water_mm3 * 1e6,
                            local_iqd_bn: part * (s.cost_m - s.imports_m) * e.iqd_per_usd / 1000.,
                            service_fx_m: part * s.imports_m,
                        });
                    }
                }
            }
        }
        for (i, l) in c.links.iter().enumerate() {
            self.accounts[i].source = match l.parent {
                Parent::Land(j) => self.use_units[j],
                Parent::Sale(j) => self.accounts[j].first,
                Parent::Freight(j) => {
                    let a = &mut self.accounts[i];
                    let increase = (freight(j) - a.seen).max(0.);
                    a.seen += increase;
                    increase
                }
            }
        }
    }
}

pub fn audit(d: &Inputs, e: &Economy, b: &Ledger) -> Result<()> {
    let c = &d.makers;
    let fit = |a: f64, z: f64| a >= -1e-7 && a <= z + 1e-7 + 1e-12 * z.abs();
    let eq = |a: f64, z: f64| (a - z).abs() <= 1e-7 + 1e-12 * z.abs();
    let k = c.links.len();
    ensure!(
        b.makers.len() == b.years.len() * k
            && b.public_services.len() == b.years.len() * d.services.service_count(),
        "maker calendar"
    );
    let mut source = vec![0.; k];
    let mut reached = vec![0.; k];
    let mut offset = 0;
    for (t, y) in b.years.iter().enumerate() {
        let year = y.year;
        let sites = &b.works[(t + 1) * d.sites.len()..(t + 2) * d.sites.len()];
        let mut used = vec![0.; sites.len() + 1];
        let mut delivered = vec![0.; c.land.uses.len()];
        let mut total = 0.;
        for h in c
            .land
            .sites
            .iter()
            .filter(|h| e.desert_consent && h.first <= year)
        {
            let (mut ha, mut water) = (0., 0.);
            for (i, u) in c.land.uses.iter().enumerate() {
                let r = b.maker_sites.get(offset).context("missing parcel")?;
                offset += 1;
                let s = &b.public_services[t * d.services.service_count() + u.service];
                let fraction = if s.delivered > 0. {
                    r.delivered / s.delivered
                } else {
                    0.
                };
                ensure!(
                    r.year == year
                        && r.place == h.place
                        && r.activity_use == u.id
                        && r.asset == u.asset
                        && r.activity == s.activity
                        && r.unit == s.unit
                        && eq(r.bid_ha, h.ha * u.ha_per_100 / 100.)
                        && fit(r.ha, r.before_water_ha)
                        && fit(r.before_water_ha, r.bid_ha)
                        && eq(r.reuse_m3, r.ha * u.m3_per_ha)
                        && eq(r.treatment_m, r.reuse_m3 * c.land.reuse_usd_per_m3 / 1e6)
                        && eq(r.asset_units, r.ha * u.units_per_ha)
                        && eq(r.delivered, r.ha * u.orders_per_ha),
                    "land and service capacity {} {} {year}",
                    h.place,
                    u.id
                );
                ensure!(
                    eq(r.paid_h, s.paid_h * fraction)
                        && eq(r.voluntary_h, s.voluntary_h * fraction)
                        && eq(r.power_gwh, s.power_gwh * fraction)
                        && eq(r.service_water_m3, s.water_mm3 * fraction * 1e6)
                        && eq(r.service_fx_m, s.imports_m * fraction)
                        && eq(
                            r.local_iqd_bn,
                            (s.cost_m - s.imports_m) * fraction * e.iqd_per_usd / 1000.
                        ),
                    "unfunded host activity {} {year}",
                    u.id
                );
                ha += r.ha;
                water += r.reuse_m3;
                used[u.site.unwrap_or(sites.len())] += r.asset_units;
                delivered[i] += r.delivered;
                ensure!(
                    fit(delivered[i], s.delivered),
                    "service reallocated twice {} {year}",
                    u.id
                );
            }
            ensure!(
                fit(ha, h.ha) && fit(water, h.reuse * 1e6 * e.reclaimed_water),
                "host rights {year}"
            );
            total += water;
        }
        let sanitation = &sites[c.sanitation];
        ensure!(
            used.iter().zip(sites).all(|(&a, s)| fit(a, s.operational))
                && fit(used[sites.len()], b.power_stations[t].online_mw)
                && fit(total, sanitation.operational * c.land.reuse_m3_per_district)
                && fit(
                    total * c.land.reuse_usd_per_m3,
                    1e9 * (sanitation.operating_screen_bn - sanitation.uncovered_bn).max(0.)
                ),
            "uncommissioned site or water treatment {year}"
        );
        let records = &b.makers[t * k..(t + 1) * k];
        for (i, l) in c.links.iter().enumerate() {
            let r = &records[i];
            let q = &l.quote;
            let p = &b.lines[t * d.lines.len() + l.product];
            let unit = q.price_usd / 1e9;
            let previous = t.checked_sub(1).map(|t| &b.makers[t * k + i]);
            let carried = if e.buyer_waits {
                previous.map_or(0., |a| a.unfilled_first * q.renew)
            } else {
                0.
            };
            let repeat = previous.map_or(0., |a| a.paid * q.renew);
            let fresh = source[i] / q.source_units_per_bid
                * q.win
                * q.units_per_contract
                * e.new_orders_factor
                + carried;
            let requested = if q.price_usd <= q.rival_usd {
                repeat + fresh
            } else {
                0.
            };
            ensure!(
                r.year == year
                    && r.offer == q.offer
                    && p.product == q.offer
                    && r.buyer == q.buyer
                    && r.unit == q.unit
                    && r.origin == l.root
                    && r.source == q.source
                    && r.stage == l.stage
                    && eq(r.source_units, source[i])
                    && eq(r.bids, r.source_units / q.source_units_per_bid)
                    && eq(r.carried, carried)
                    && eq(r.requested, requested)
                    && eq(
                        r.unfilled_first,
                        (requested - repeat.max(r.delivered)).max(0.)
                    ),
                "contract introductions {} {year}",
                q.offer
            );
            ensure!(
                fit(r.first_paid, fresh)
                    && fit(r.repeat_paid, repeat)
                    && eq(r.paid, r.first_paid + r.repeat_paid)
                    && fit(r.paid, r.delivered)
                    && fit(r.delivered, r.available.min(r.requested))
                    && eq(r.price_usd, q.price_usd)
                    && eq(r.rival_usd, q.rival_usd)
                    && eq(r.paid * unit, p.receipts_bn)
                    && eq(r.requested * unit, p.eligible_orders_bn)
                    && eq(r.available * unit, p.capacity_bn)
                    && eq(r.delivered * unit, p.delivered_bn)
                    && eq(r.repeat_paid * unit, p.repeat_bn),
                "maker collections {} {year}",
                q.offer
            );
            ensure!(
                eq(r.sold_bn, p.receipts_bn)
                    && eq(r.inputs_bn, p.imported_inputs_bn)
                    && eq(r.fees_bn, p.fees_bn)
                    && eq(r.investment_bn, p.investment_bn)
                    && eq(r.net_bn, r.sold_bn - r.inputs_bn - r.fees_bn)
                    && eq(r.net_bn, p.net_fx_bn)
                    && eq(r.iraqi_inputs_bn, p.iraqi_inputs_bn)
                    && fit(r.owner_accrual_bn, r.margin_bn.max(0.)),
                "maker finance {} {year}",
                q.offer
            );
            source[i] = match l.parent {
                Parent::Land(j) => delivered[j],
                Parent::Sale(j) => records[j].first_paid,
                Parent::Freight(j) => {
                    let load = b
                        .freight
                        .iter()
                        .find(|r| r.year == year && r.book == q.source)
                        .context("missing freight account")?
                        .paid_loads
                        * d.lines[j].renew;
                    let new = (load - reached[i]).max(0.);
                    reached[i] += new;
                    new
                }
            }
        }
    }
    ensure!(offset == b.maker_sites.len(), "orphan parcel");
    Ok(())
}
