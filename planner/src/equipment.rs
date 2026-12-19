//! Household maintenance contracts. Both bids include service and renewal.
//! A paid contract draws on the existing order and cannot circulate as a
//! second open order for the general machinery suppliers.
use crate::{data, engine::Ledger};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Deserialize)]
struct Offer {
    id: String,
    units_m: f64,
    life_y: u32,
}
#[derive(Deserialize)]
pub struct Terms {
    per_resident: f64,
    first_year: u32,
    base_usd: f64,
    improved_usd: f64,
    renewal_share: f64,
    units_per_place: f64,
    #[serde(skip)]
    places_per_m: f64,
    #[serde(skip)]
    life: u32,
}
impl Terms {
    pub fn load(mut self, root: &Path) -> Result<Self> {
        let college = data::load::<Offer>(root, "industry_inputs")?
            .into_iter()
            .find(|r| r.id == "college")
            .context("missing national laboratory offer")?;
        self.places_per_m = college.units_m;
        self.life = college.life_y;
        ensure!(
            self.per_resident > 0.
                && self.units_per_place > 0.
                && self.base_usd >= self.improved_usd
                && self.improved_usd > 0.
                && self.places_per_m > 0.
                && self.life > 0
                && self.renewal_share > 0.
                && self.renewal_share < 1.,
            "invalid equipment contract"
        );
        Ok(self)
    }
    #[cfg(test)]
    pub fn places(&self, commissioned_m: f64, expired_m: f64, served: f64) -> f64 {
        (commissioned_m - expired_m).max(0.) * self.places_per_m * served
    }
    pub fn quote(&self, year: u32, people: f64, places: f64, price: f64) -> Contract {
        let required = people * self.per_resident;
        let slots = places * self.units_per_place;
        let rival_usd = self.base_usd * price;
        let home = if year >= self.first_year && self.improved_usd < rival_usd {
            required.min(slots)
        } else {
            0.
        };
        Contract {
            domestic_order: home,
            missing_local: 0.,
            missing_foreign: 0.,
            local_bn: home * self.improved_usd / 12e9,
            foreign_bn: (required - home) * rival_usd / 12e9,
            local_usd: self.improved_usd,
            reserve: self.renewal_share,
            base: self.base_usd,
            row: Statement {
                year,
                required,
                rival_usd,
                idle_slots: slots,
                package: "integrated",
                scenario: "reference",
                rights: "limited",
                ownership: 1.,
                ..Statement::default()
            },
        }
    }
}
pub struct Contract {
    domestic_order: f64,
    missing_local: f64,
    missing_foreign: f64,
    pub local_bn: f64,
    pub foreign_bn: f64,
    local_usd: f64,
    reserve: f64,
    base: f64,
    row: Statement,
}
impl Contract {
    /// Return the FX paid and the replacement cost of uncovered contracts,
    /// both in billions of dollars. Only the paid amount enters imports.
    pub fn settle(&mut self, local: f64, imports: f64) -> (f64, f64) {
        let paid = imports.min(self.foreign_bn);
        self.missing_local += (self.local_bn - local).max(0.) * 1e9 / self.local_usd;
        self.missing_foreign += (self.foreign_bn - paid) * 1e9 / self.row.rival_usd;
        let local_gap = (self.local_bn - local).max(0.) / self.local_usd * self.row.rival_usd;
        (paid, local_gap + (self.foreign_bn - paid))
    }
    pub fn finish(self) -> Statement {
        let mut r = self.row;
        r.domestic = (self.domestic_order - self.missing_local).max(0.);
        r.unmet = self.missing_foreign + self.missing_local;
        r.delivered = (r.required - r.unmet).max(0.);
        r.imported = (r.delivered - r.domestic).max(0.);
        r.idle_slots = (r.idle_slots - r.domestic).max(0.);
        r.payment_m = (r.domestic * self.local_usd + r.imported * r.rival_usd) / 1e6;
        r.price_usd = if r.delivered > 0. {
            r.payment_m * 1e6 / r.delivered
        } else {
            0.
        };
        r.renewal_m = r.payment_m * self.reserve;
        r.running_m = r.payment_m - r.renewal_m;
        r.saved_m = r.delivered * self.base / 1e6 - r.payment_m;
        r
    }
}
#[derive(Default, Serialize)]
pub struct Statement {
    package: &'static str,
    scenario: &'static str,
    pub year: u32,
    pub required: f64,
    pub domestic: f64,
    pub imported: f64,
    pub delivered: f64,
    pub idle_slots: f64,
    pub price_usd: f64,
    pub rival_usd: f64,
    pub renewal_m: f64,
    pub running_m: f64,
    pub payment_m: f64,
    surplus_m: f64,
    pub saved_m: f64,
    pub unmet: f64,
    rights: &'static str,
    ownership: f64,
}
pub fn audit(b: &Ledger, t: &Terms) -> Result<()> {
    let eq = |a: f64, b: f64| (a - b).abs() <= 1e-6 + b.abs() * 1e-12;
    ensure!(
        b.years.len() == b.equipment.len() && b.months.len() == b.years.len() * 12,
        "missing household equipment"
    );
    for (i, r) in b.equipment.iter().enumerate() {
        let months = &b.months[i * 12..i * 12 + 12];
        let imports = months.iter().map(|m| m.equipment_imports_m).sum::<f64>();
        ensure!(
            r.year == b.years[i].year
                && eq(r.required, b.years[i].residents_m * 1e6 * t.per_resident)
                && eq(r.required, r.delivered + r.unmet)
                && eq(r.delivered, r.imported + r.domestic)
                && (r.domestic == 0. || (r.year >= t.first_year && t.improved_usd < r.rival_usd))
                && eq(imports, r.imported * r.rival_usd / 1e6)
                && eq(
                    months.iter().map(|m| m.equipment_gap_m).sum(),
                    r.unmet * r.rival_usd / 1e6
                )
                && eq(r.payment_m, imports + r.domestic * t.improved_usd / 1e6)
                && eq(r.payment_m, r.running_m + r.renewal_m)
                && eq(r.renewal_m, r.payment_m * t.renewal_share)
                && eq(r.payment_m, r.price_usd * r.delivered / 1e6)
                && eq(r.saved_m, r.delivered * t.base_usd / 1e6 - r.payment_m)
                && months.iter().all(|m| eq(
                    m.wallet_imported_m,
                    m.source_household_orders_m + m.equipment_imports_m + m.wallet_import_paid_m
                )),
            "equipment contract or supplier overlap in {}",
            r.year
        );
    }
    Ok(())
}
