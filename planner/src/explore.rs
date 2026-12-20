//! User-defined national experiments. A plan number selects the original
//! policy settings. The saved grid and selected axes define the rest.
use crate::engine::{COUNT, Country, Grid, REFERENCE};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::Path};

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Experiment {
    #[serde(default)]
    pub grid: Grid,
    #[serde(default = "opening")]
    pub plan: u32,
    pub axes: BTreeMap<String, Vec<Value>>,
}
fn opening() -> u32 {
    REFERENCE
}

impl Experiment {
    pub fn count(&self) -> Result<u64> {
        ensure!(
            self.plan < COUNT && !self.axes.is_empty(),
            "choose a valid starting policy and at least one assumption"
        );
        let mut count = 1u64;
        for (path, values) in &self.axes {
            ensure!(
                (path == "/plan" || path.starts_with("/grid/")) && !values.is_empty(),
                "missing field or values for {path}"
            );
            for (i, _) in path.match_indices('/').skip(1) {
                ensure!(
                    !self.axes.contains_key(&path[..i]),
                    "overlapping choices for {path}"
                );
            }
            count = count
                .checked_mul(values.len() as u64)
                .context("combination count exceeds 64-bit indexing")?;
        }
        count.checked_add(1).context("no index for the baseline")
    }
    /// Zero always replays the unchanged national case. The last key in
    /// sorted order varies fastest. Only the selected case is materialised.
    pub fn select(&self, index: u64) -> Result<(u32, Grid, BTreeMap<String, Value>)> {
        ensure!(index < self.count()?, "outside this experiment");
        let mut changed = BTreeMap::new();
        if index == 0 {
            return Ok((self.plan, self.grid.clone(), changed));
        }
        let mut document = json!({"plan":self.plan,"grid":self.grid});
        let mut rank = index - 1;
        for (path, values) in self.axes.iter().rev() {
            let value = values[(rank % values.len() as u64) as usize].clone();
            rank /= values.len() as u64;
            let field = document
                .pointer_mut(path)
                .with_context(|| format!("unknown input {path}"))?;
            *field = value.clone();
            changed.insert(path.clone(), value);
        }
        let id = serde_json::from_value(document["plan"].take()).context("invalid plan number")?;
        ensure!(id < COUNT, "invalid national policy number");
        let grid: Grid = serde_json::from_value(document["grid"].take())
            .context("check the types and names of the selected values")?;
        grid.validate()?;
        Ok((id, grid, changed))
    }
    pub fn run(&self, root: &Path, index: u64) -> Result<Value> {
        let (plan, grid, changes) = self.select(index)?;
        let c = Country::open(root, grid)?;
        let (s, b) = c.replay(plan)?;
        let y = b.years.last().context("missing 2050 accounts")?;
        let services = b.public_services.iter().filter(|r| r.year == y.year);
        let report = crate::progress::report(&b, &c.grid.economy)?;
        let progress = report.years.last().context("missing national progress")?;
        let networks = crate::networks::report(&b, &c)?;
        let net = networks.years.last().context("missing network year")?;
        let routes = || b.visitor_routes.iter().filter(|v| v.year == y.year);
        let pilots = || {
            b.lines.iter().filter(|p| {
                p.year == y.year
                    && c.grid
                        .economy
                        .portfolio
                        .offers
                        .iter()
                        .any(|o| o.name == p.product)
            })
        };
        let trials = crate::benchmarks::report(&c.grid.economy, &b)?;
        let designs = || trials.iter().filter(|r| r.year == y.year);
        let result = json!({
            "competitive_designs":designs().filter(|r|r.eligible).count(),
            "design_sales_m":designs().map(|r|r.receipts_usd).sum::<f64>()/1e6,
            "design_net_m":designs().map(|r|r.net_fx_usd).sum::<f64>()/1e6,
            "design_investment_m":trials.iter().map(|r|r.investment_usd).sum::<f64>()/1e6,
            "design_repeat_m":designs().map(|r|r.repeat_usd).sum::<f64>()/1e6,
            "visitor_sales_bn":routes().map(|v| v.sales_bn).sum::<f64>(),
            "visitor_net_bn":routes().map(|v| v.operating_net_fx_bn-v.build_fx_bn).sum::<f64>(),
            "guest_nights":routes().map(|v| v.guest_nights).sum::<f64>(),
            "visitor_rooms":routes().map(|v| v.open_rooms).sum::<f64>(),
            "visitor_capital_bn":routes().map(|v| v.capital_bn).sum::<f64>(),
            "new_offers_bn":pilots().map(|v|v.receipts_bn).sum::<f64>(),
            "new_offers_net_bn":pilots().map(|v|v.net_fx_bn).sum::<f64>(),
            "household_bid_bn": b.sourcing.iter().filter(|m|m.year==y.year).map(|m|m.source_household_orders_m).sum::<f64>()/1e3,
            "household_made_bn":y.source_household_bn,
            "fleet_orders_m":y.fleet_orders_bn*1000., "fleet_made_m":y.fleet_delivered_bn*1000.,
            "redirected_m":y.car_redirect_bn*1000., "extra_iqd":progress.real_extra_iqd,
            "rail_cities":net.cities,"urban_km":net.active_km,"rail_offer_m":net.urban_m_km,
            "machinery_fx_bn":net.machines_fx_m/1000.,"machine_avoided_bn":net.avoided_m/1000.,
            "computing_gwh":net.compute_gwh,"recovered_t":net.qualified_t,
            "improved":progress.improved, "declined":progress.declined,
            "real_common_iqd":progress.real_common_iqd,"real_dividend_iqd":progress.real_dividend_iqd,
            "repeat_partners":progress.repeat_partners,"joint_partners":progress.joint_partners,
            "case":index,"plan":plan,"changes":changes,"cash_and_basic_pass":s.feasible(),
            "basic_gap_months":s.basic,"wider_gap_months":s.wider,
            "minimum_fx_bn":s.min_fx_bn,"net_fx_bn":s.net_fx_bn,
            "hdi":s.hdi,"residents_m":y.residents_m,"purchases_per_resident":y.purchases_per_person,
            "basic_iqd":y.base_iqd,"dividend_iqd":y.dividend_iqd,"housing_gap":y.housing_gap,
            "care_pct":y.care_pct,"visitor_trips_m":y.visitor_trips_m,
            "exports_bn":y.exports_bn,"service_exports_bn":y.service_exports_bn,"imports_bn":y.imports_bn,
            "trade_net_bn":y.oil_bn+y.exports_bn-y.imports_bn,
            "sourcing_saved_bn":b.sourcing.iter().filter(|m|m.year==y.year).map(|m|m.source_saved_m).sum::<f64>()/1e3,
            "sourcing_inputs_bn":b.sourcing.iter().filter(|m|m.year==y.year).map(|m|m.source_raw_m+m.source_advanced_m).sum::<f64>()/1e3,
            "investment_bn":y.investment_bn,"debt_bn":y.debt_bn,"power_gwh":y.grid_demand_gwh,
            "service_cost_m":services.clone().map(|r|r.cost_m).sum::<f64>(),
            "service_imports_m":services.map(|r|r.imports_m).sum::<f64>(),
            "lines":c.inputs.lines.len(),"services":c.inputs.services.service_count()
        });
        ensure!(
            result.as_object().unwrap().values().all(|v| !v.is_null()),
            "non-finite result"
        );
        Ok(result)
    }
}
