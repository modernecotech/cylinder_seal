//! Centred on paid orders. The historical import survey and the fixed-basket
//! sensitivity are never cash entries in the national settlement.
use crate::{engine::Ledger, inputs::Economy, services::Network};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
#[serde(default, deny_unknown_fields)]
pub struct Test {
    /// New car import decisions avoided per million rail place-km offered.
    pub cars_per_million: f64,
    pub products: BTreeMap<String, Offer>,
}

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Offer {
    /// Completed orders at the price of the equivalent imported goods.
    pub delivered_share: f64,
    /// FX required by the supplier per dollar of finished imports displaced.
    pub foreign_per_dollar: f64,
    /// Additional annual FX, including equipment and renewals.
    pub fixed_fx_m: f64,
}

#[derive(Serialize, Deserialize)]
pub struct Product {
    pub id: String,
    pub name: String,
    pub route: String,
    pub codes: String,
    pub lines: u32,
    pub consumers_usd: u64,
    pub equipment_usd: u64,
    pub parts_usd: u64,
    pub materials_usd: u64,
    pub mixed_usd: u64,
    pub total_usd: u64,
    #[serde(default)]
    pub eligible_m: f64,
    #[serde(default)]
    pub won_m: f64,
    #[serde(default)]
    pub foreign_m: f64,
    #[serde(default)]
    pub net_m: f64,
}

// IRAQ reported world imports, HS 2017, CIF 2024. These values set
// relative weights for one tender inside existing machinery budgets.
pub const FLEET: [f64; 5] = [352282146., 4096399., 93686132., 4761578., 11828641.];
const PEOPLE_M: f64 = 46.118793;
const CAR_USD: f64 = 3121801955.;
const CAR_COUNT: f64 = 199805.;

#[derive(Debug, Default, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Preference {
    pub resident_first: bool,
    pub fleet_scale: f64,
    /// Prior urban passenger-km shifted from road per forgone import.
    /// None explicitly leaves buying behaviour unchanged.
    pub km_per_car: Option<f64>,
}
impl Preference {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.km_per_car.is_none_or(|x| x.is_finite() && x > 0.)
                && self.fleet_scale.is_finite()
                && self.fleet_scale >= 0.,
            "invalid local purchasing proposal"
        );
        Ok(())
    }
    pub fn fleet_month_bn(&self, people_m: f64) -> f64 {
        self.fleet_scale * FLEET.iter().sum::<f64>() / 1e9 * (people_m / PEOPLE_M) / 12.
    }
    pub fn rail_bid_bn(&self, people_m: f64, shifted_km: f64) -> f64 {
        self.km_per_car.map_or(0., |km| {
            (shifted_km / km).min(CAR_COUNT * people_m / PEOPLE_M) * (CAR_USD / CAR_COUNT) / 1e9
        })
    }
}

const CAR_LINE: &str = "cars";
impl Test {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.cars_per_million.is_finite() && self.cars_per_million >= 0.,
            "invalid rail diversion rate"
        );
        if self.products.is_empty() {
            return Ok(());
        }
        self.screen()?;
        Ok(())
    }
    fn screen(&self) -> Result<Vec<Product>> {
        let mut rows: Vec<Product> = serde_json::from_str(include_str!("import_mix.json"))?;
        let mut used = 0;
        for row in &mut rows {
            row.eligible_m = (row.consumers_usd + row.equipment_usd) as f64 / 1e6;
            if let Some(offer) = self.products.get(&row.id) {
                ensure!(
                    row.id != CAR_LINE
                        && row.eligible_m > 0.
                        && (0.0..=1.).contains(&offer.delivered_share)
                        && offer.foreign_per_dollar >= 0.
                        && offer.fixed_fx_m >= 0.,
                    "invalid finished order for {}",
                    row.name
                );
                row.won_m = row.eligible_m * offer.delivered_share;
                row.foreign_m = row.won_m * offer.foreign_per_dollar + offer.fixed_fx_m;
                row.net_m = row.won_m - row.foreign_m;
                ensure!(row.net_m.is_finite(), "non-finite import cost");
                used += 1;
            }
        }
        ensure!(used == self.products.len(), "unknown import product");
        Ok(rows)
    }
}

#[derive(Serialize)]
pub struct Section {
    pub section: u8,
    pub description: &'static str,
    pub cif_2023_m: u32,
    pub cif_2024_m: u32,
    pub cif_2025_m: u32,
}
pub fn cbi() -> Vec<Section> {
    // CBI Statistics and Research, imports by SITC 2021–25, table 2.
    [
        ("Food and live animals", 3555, 4720),
        ("Beverages and tobacco", 856, 1136),
        ("Non-fuel raw materials", 1185, 1573),
        ("Fuels and lubricants", 6451, 8566),
        ("Animal and vegetable oils and fats", 4213, 5594),
        ("Chemicals", 4410, 5857),
        ("Manufactures by material", 7504, 9965),
        ("Machinery and transport equipment", 25343, 33653),
        ("Other manufactured articles", 10400, 13811),
        ("Unclassified goods", 1909, 2535),
    ]
    .into_iter()
    .enumerate()
    .map(|(i, (description, cif_2023_m, cif_2024_m))| Section {
        section: i as u8,
        description,
        cif_2023_m,
        cif_2024_m,
        // Annual Economic Report 2025, table 27 (rounded USD millions).
        cif_2025_m: [4546, 1094, 1515, 8250, 5388, 5640, 9597, 32409, 13300, 2441][i],
    })
    .collect()
}

#[derive(Serialize)]
pub struct Channel {
    pub year: u32,
    pub channel: &'static str,
    pub invited: bool,
    pub invoice_m: f64,
    pub local_awards_m: f64,
    pub still_imported_m: f64,
    pub raw_m: f64,
    pub advanced_m: f64,
    pub after_fx_m: f64,
    pub avoided_fx_m: f64,
    pub domestic_iqd_bn: f64,
}

#[derive(Serialize)]
pub struct Balance {
    pub year: u32,
    pub trade_net_bn: f64,
    pub car_orders_redirected: f64,
    pub redirected_m: f64,
    pub fleet_order_m: f64,
    pub fleet_local_m: f64,
    pub fleet_domestic_iqd_bn: f64,
    pub fleet_finished_fx_m: f64,
    pub fleet_raw_fx_m: f64,
    pub fleet_advanced_fx_m: f64,
    pub trucks_m: f64,
    pub tractors_m: f64,
    pub special_m: f64,
    pub implements_m: f64,
    pub harvesting_m: f64,
    pub import_invoice_m: f64,
    pub input_fx_m: f64,
    pub avoided_fx_m: f64,
    pub rail_places_m_km: f64,
    pub rail_equipment_fx_m: f64,
    pub rail_build_fx_m: f64,
    pub car_reference_m: f64,
    pub car_reference_units: f64,
    pub car_break_even: f64,
    pub cumulative_car_break_even: f64,
    pub cumulative_rail_fx_m: f64,
    pub cumulative_rail_net_m: f64,
    pub years_with_trains: u32,
    pub car_imports_avoided: f64,
    pub cars_avoided_m: f64,
    pub rail_net_m: f64,
    pub products_net_m: f64,
    pub combined_net_m: f64,
    pub cumulative_net_m: f64,
}
pub struct Report {
    pub products: Vec<Product>,
    pub channels: Vec<Channel>,
    pub balance: Vec<Balance>,
}

pub fn report(b: &Ledger, e: &Economy) -> Result<Report> {
    let test = &e.replacement_test;
    let products = test.screen()?;
    let car_reference_m = products
        .iter()
        .find(|r| r.id == CAR_LINE)
        .ok_or_else(|| anyhow::anyhow!("missing passenger car reference"))?
        .total_usd as f64
        / 1e6;
    let unit = car_reference_m / CAR_COUNT;
    let products_net_m = products.iter().map(|p| p.net_m).sum::<f64>();
    let mut channels = vec![];
    let mut balance = vec![];
    let mut cumulative_net_m = 0.;
    let mut cumulative_rail_fx_m = 0.;
    let mut cumulative_rail_net_m = 0.;
    let mut years_with_trains = 0;
    let invite = e.local_bids;
    let rail = e
        .transit
        .iter()
        .filter(|s| s.network != Network::Road)
        .map(|s| format!("transit_{}", s.id))
        .collect::<Vec<_>>();
    for (y, months) in b.years.iter().zip(b.sourcing.chunks_exact(12)) {
        let year = y.year;
        let sum = |f: fn(&crate::industry::Sourcing) -> f64| months.iter().map(f).sum::<f64>();
        let mut import_invoice_m = 0.;
        let mut avoided_fx_m = 0.;
        let mut input_fx_m = 0.;
        for (channel, invited, invoice_m, local_awards_m) in [
            (
                "Household orders",
                invite.household,
                sum(|x| x.source_household_orders_m),
                sum(|x| x.source_household_m),
            ),
            (
                "Machinery",
                invite.machines,
                sum(|x| x.source_machines_orders_m),
                sum(|x| x.source_machines_m),
            ),
            (
                "Service equipment",
                invite.service,
                sum(|x| x.source_service_orders_m),
                sum(|x| x.source_service_m),
            ),
            (
                "Factory inputs",
                invite.factory,
                sum(|x| x.source_factory_orders_m),
                sum(|x| x.source_factory_m),
            ),
            (
                "Business inputs",
                invite.business,
                sum(|x| x.source_business_orders_m),
                sum(|x| x.source_business_m),
            ),
        ] {
            let raw_m = local_awards_m * e.tool_raw_share;
            let advanced_m = local_awards_m * e.tool_advanced_share;
            let still_imported_m = (invoice_m - local_awards_m).max(0.);
            let after_fx_m = still_imported_m + raw_m + advanced_m;
            let saving = local_awards_m - raw_m - advanced_m;
            ensure!(
                (invited || local_awards_m == 0.) && (invoice_m - after_fx_m - saving).abs() < 1e-5,
                "unmatched import tender {channel} {year}"
            );
            import_invoice_m += invoice_m;
            avoided_fx_m += saving;
            input_fx_m += raw_m + advanced_m;
            channels.push(Channel {
                year,
                channel,
                invited,
                invoice_m,
                local_awards_m,
                still_imported_m,
                raw_m,
                advanced_m,
                after_fx_m,
                avoided_fx_m: saving,
                domestic_iqd_bn: saving * e.iqd_per_usd / 1000.,
            });
        }
        ensure!(
            (sum(|x| x.source_saved_m) - avoided_fx_m).abs() < 1e-5
                && (sum(|x| x.source_raw_m + x.source_advanced_m) - input_fx_m).abs() < 1e-5,
            "import tenders do not reconcile {year}"
        );
        // Historical car volume held fixed for this repeatable stress.
        // Shared infrastructure is fully charged, without a freight credit.
        let trains = b.public_services.iter().filter(|s| {
            s.year == year && s.family == "public_transport" && rail.contains(&s.activity)
        });
        let rail_places_m_km = trains.clone().map(|s| s.delivered).sum::<f64>() / 1e6;
        let rail_equipment_fx_m = trains.map(|s| s.imports_m).sum::<f64>();
        let rail_build_fx_m = b
            .works
            .iter()
            .filter(|s| s.year == year && matches!(s.id.as_str(), "rail" | "transit"))
            .map(|s| s.capital_fx_bn)
            .sum::<f64>()
            * 1000.;
        let car_break_even = (rail_build_fx_m + rail_equipment_fx_m) / unit;
        let car_imports_avoided = (rail_places_m_km * test.cars_per_million).min(CAR_COUNT);
        let cars_avoided_m = car_imports_avoided * unit;
        let rail_net_m = cars_avoided_m - rail_equipment_fx_m - rail_build_fx_m;
        cumulative_rail_fx_m += rail_equipment_fx_m + rail_build_fx_m;
        cumulative_rail_net_m += rail_net_m;
        years_with_trains += u32::from(rail_places_m_km > 0.);
        let combined_net_m = rail_net_m + products_net_m;
        cumulative_net_m += combined_net_m;
        ensure!(
            cumulative_net_m.is_finite(),
            "non-finite import sensitivity {year}"
        );
        let fleet_order_m = y.fleet_orders_bn * 1e3;
        let fleet_local_m = y.fleet_delivered_bn * 1e3;
        let [trucks_m, tractors_m, special_m, implements_m, harvesting_m] =
            FLEET.map(|weight| fleet_local_m * weight / FLEET.iter().sum::<f64>());
        let fleet_raw_fx_m = fleet_local_m * e.tool_raw_share;
        let fleet_advanced_fx_m = fleet_local_m * e.tool_advanced_share;
        let fleet_finished_fx_m = (fleet_order_m - fleet_local_m).max(0.);
        ensure!(
            fleet_local_m <= fleet_order_m + 1e-6
                && fleet_order_m <= y.source_machines_orders_bn * 1e3 + 1e-6
                && fleet_local_m <= y.source_machines_bn * 1e3 + 1e-6
                && fleet_finished_fx_m
                    <= (y.source_machines_orders_bn - y.source_machines_bn) * 1e3 + 1e-6
                && y.car_redirect_bn >= 0.,
            "unmatched transport award {year}"
        );
        balance.push(Balance {
            car_orders_redirected: y.car_redirect_bn * 1e3 / unit,
            redirected_m: y.car_redirect_bn * 1e3,
            fleet_order_m,
            fleet_local_m,
            fleet_finished_fx_m,
            fleet_raw_fx_m,
            fleet_advanced_fx_m,
            fleet_domestic_iqd_bn: (fleet_local_m - fleet_raw_fx_m - fleet_advanced_fx_m)
                * e.iqd_per_usd
                / 1000.,
            trucks_m,
            tractors_m,
            special_m,
            implements_m,
            harvesting_m,
            year,
            trade_net_bn: y.oil_bn + y.exports_bn - y.imports_bn,
            import_invoice_m,
            input_fx_m,
            avoided_fx_m,
            rail_places_m_km,
            rail_equipment_fx_m,
            rail_build_fx_m,
            car_reference_m,
            car_reference_units: CAR_COUNT,
            car_break_even,
            cumulative_car_break_even: cumulative_rail_fx_m / unit,
            cumulative_rail_fx_m,
            cumulative_rail_net_m,
            years_with_trains,
            car_imports_avoided,
            cars_avoided_m,
            rail_net_m,
            products_net_m,
            combined_net_m,
            cumulative_net_m,
        });
    }
    Ok(Report {
        products,
        channels,
        balance,
    })
}
