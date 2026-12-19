//! Local tenders against unfilled household import orders. These spend
//! existing wallet balances and never earn an import-saving credit.
use crate::{
    engine::{Country, Ledger},
    residents::{Mix, N},
};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Plant {
    pub commissioned: u32,
    pub life: u32,
    pub annual_lots: f64,
    pub available_lots: f64,
    pub yield_fraction: f64,
    pub return_fraction: f64,
    pub local_usd: f64,
    pub repair_usd: f64,
    pub imported_usd: f64,
    pub foreign_share: f64,
    pub accepted_usd: f64,
}
impl Plant {
    pub fn valid(&self) -> bool {
        self.life > 0
            && self.commissioned > 0
            && self.commissioned.checked_add(self.life).is_some()
            && [
                self.annual_lots,
                self.available_lots,
                self.local_usd,
                self.repair_usd,
                self.imported_usd,
                self.accepted_usd,
            ]
            .iter()
            .all(|&v| v.is_finite() && v >= 0.)
            && [
                self.yield_fraction,
                self.return_fraction,
                self.foreign_share,
            ]
            .iter()
            .all(|v| (0. ..=1.).contains(v))
            && self.accepted_usd > 0.
            && self.local_usd + self.repair_usd > 0.
    }
    fn value(&self) -> f64 {
        self.accepted_usd * self.yield_fraction * (1. - self.return_fraction)
    }
    fn monthly_bn(&self, year: u32) -> f64 {
        if year < self.commissioned
            || year >= self.commissioned + self.life
            || self.imported_usd > 0.
            || self.foreign_share > 0.
            || self.value() <= self.local_usd + self.repair_usd
        {
            return 0.;
        }
        self.annual_lots.min(self.available_lots) * self.value() / 12e9
    }
}
#[derive(Debug, Serialize)]
pub struct Row {
    pub area: String,
    pub year: u32,
    pub month: u32,
    pub category: String,
    pub suppliers: String,
    pub requested_m: f64,
    pub imported_m: f64,
    pub delivered_m: f64,
    pub unmet_m: f64,
}

pub struct Book {
    pub categories: BTreeMap<usize, Vec<String>>,
}
impl Book {
    pub fn new(atlas: &crate::materials::Atlas, offers: &BTreeMap<String, Plant>) -> Result<Self> {
        let mut categories = BTreeMap::<usize, Vec<String>>::new();
        for (id, p) in offers {
            ensure!(p.valid(), "invalid household input supplier {id}");
            categories
                .entry(atlas.household_channel(id)?)
                .or_default()
                .push(id.clone());
        }
        for list in categories.values_mut() {
            // Break equal cost bids in deterministic resource name order.
            let ratio = |id: &String| {
                let p = &offers[id];
                (p.local_usd + p.repair_usd) / p.value()
            };
            list.sort_by(|a, b| ratio(a).total_cmp(&ratio(b)));
        }
        Ok(Self { categories })
    }
}
pub struct Tender {
    pub year: u32,
    pub month: u32,
    pub requested_bn: f64,
    pub imported_bn: f64,
    pub spare_bn: f64,
}
impl Tender {
    pub fn award<const DETAIL: bool>(self, c: &Country, ledger: &mut Ledger) -> Mix {
        let mut result = [0.; N];
        let e = &c.grid.economy;
        let mut spare = self.spare_bn.max(0.);
        let categories = &c.inputs.input_orders.categories;
        if categories.is_empty() {
            return result;
        }
        let basket = &c.inputs.basket;
        let people = if DETAIL {
            c.areas.iter().map(|a| a.residents).sum::<f64>()
        } else {
            1.
        };
        for (&i, offers) in categories {
            let share = (basket.start[i]
                + (basket.end[i] - basket.start[i]) * f64::from(self.year - 2026)
                    / crate::engine::YEARS as f64)
                * e.input_order_share;
            let order = share * self.requested_bn;
            let imported = share * self.imported_bn.min(self.requested_bn);
            let mut gap = (order - imported).max(0.);
            let mut names = String::new();
            for id in offers {
                let v = spare.min(gap).min(e.input_plants[id].monthly_bn(self.year));
                if v > 0. {
                    spare -= v;
                    gap -= v;
                    result[i] += v;
                    if DETAIL {
                        if !names.is_empty() {
                            names.push_str(" | ");
                        }
                        names.push_str(id);
                    }
                }
            }
            if DETAIL {
                for a in &c.areas {
                    let scale = 1000. * a.residents / people;
                    ledger.input_orders.push(Row {
                        area: a.id.clone(),
                        year: self.year,
                        month: self.month,
                        category: basket.names[i].clone(),
                        suppliers: names.clone(),
                        requested_m: order * scale,
                        imported_m: imported * scale,
                        delivered_m: result[i] * scale,
                        unmet_m: gap * scale,
                    });
                }
            }
        }
        result
    }
}
pub fn audit(c: &Country, b: &Ledger) -> Result<()> {
    let offers = &c.inputs.input_orders.categories;
    let count = c.areas.len() * offers.len();
    ensure!(
        b.input_orders.len() == b.months.len() * count,
        "missing or duplicate input order"
    );
    let eq = |x: f64, y: f64| (x - y).abs() < 1e-6 + 1e-12 * y.abs();
    for (i, m) in b.months.iter().enumerate() {
        let mut total = 0.;
        for ((&category, lines), rows) in offers
            .iter()
            .zip(b.input_orders[i * count..(i + 1) * count].chunks(c.areas.len()))
        {
            let mut made = 0.;
            for (r, a) in rows.iter().zip(&c.areas) {
                ensure!(
                    r.year == m.year
                        && r.month == m.month
                        && r.area == a.id
                        && r.category == c.inputs.basket.names[category]
                        && eq(r.requested_m, r.imported_m + r.delivered_m + r.unmet_m)
                        && r.imported_m >= 0.
                        && r.delivered_m >= 0.
                        && r.unmet_m >= 0.
                        && (r.delivered_m == 0.) == r.suppliers.is_empty(),
                    "unbalanced household input at {i}"
                );
                made += r.delivered_m;
            }
            let capacity = lines
                .iter()
                .map(|k| c.grid.economy.input_plants[k].monthly_bn(m.year) * 1e3)
                .sum::<f64>();
            ensure!(
                made <= capacity + 1e-6,
                "input delivery exceeds installed supply"
            );
            total += made;
        }
        ensure!(
            eq(total, m.local_order_m) && total <= m.ordinary_filled_m + 1e-6,
            "unpaid household input at {i}"
        );
    }
    Ok(())
}
