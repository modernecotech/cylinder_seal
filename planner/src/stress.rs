//! Matched changes to national assumptions, independent of the service grid.
use crate::{
    data,
    engine::{Country, Grid, PATHS, REFERENCE},
};
use anyhow::{Context, Result};
use serde::Serialize;
use std::{fs, path::Path};

pub const CASES: [&str; 9] = [
    "As configured",
    "No crude receipts",
    "Half new demand",
    "No new buyers",
    "No equipment credit",
    "Costlier imports (+50%)",
    "No automation gain",
    "No export receipts",
    "No exports or loans",
];
pub fn change(grid: &Grid, k: usize) -> Grid {
    let mut result = grid.clone();
    let e = &mut result.economy;
    match k {
        0 => {}
        1 => e.oil_fraction = 0.,
        2 => e.new_orders_factor *= 0.5,
        3 => e.new_orders_factor = 0.,
        4 => e.equipment_financed = 0.,
        5 => e.imported_price *= 1.5,
        6 => e.automation_efficiency = 0.,
        7 | 8 => {
            e.new_orders_factor = 0.;
            e.existing_exports_fraction = 0.;
            e.oil_fraction = 0.;
            if k == 8 {
                e.equipment_financed = 0.;
                e.essential_shortfall_financed = 0.;
            }
        }
        _ => unreachable!(),
    }
    result
}
#[derive(Serialize)]
struct ResultRow {
    test: usize,
    label: &'static str,
    id: u32,
    pathway: u32,
    basic_gaps: u32,
    wider_gaps: u32,
    first_basic_gap: String,
    first_arrears: String,
    peak_arrears_bn: f64,
    deferred_capital_bn: f64,
    drawn_bn: f64,
    interest_bn: f64,
    ending_debt_bn: f64,
    closing_fx_bn: f64,
    last_exports_bn: f64,
    last_purchases_usd: f64,
    last_hdi: f64,
    cash_and_basic_pass: bool,
}
pub fn run(mut country: Country, dir: &Path) -> Result<()> {
    fs::create_dir(dir).context("Use a new directory for stress tests")?;
    let base = country.grid.clone();
    let mut rows = Vec::new();
    for (k, &label) in CASES.iter().enumerate() {
        country.grid = change(&base, k);
        country.grid.validate()?;
        fs::write(
            dir.join(format!("grid-{k}.json")),
            serde_json::to_vec_pretty(&country.grid)?,
        )?;
        for pathway in 0..PATHS as u32 {
            let id = REFERENCE - 31 + pathway;
            let (s, p) = country.replay(id)?;
            let end = &p.years[23];
            let date = |m: &crate::engine::Month| format!("{}-{:02}", m.year, m.month);
            let first_basic_gap = p
                .months
                .iter()
                .find(|m| m.basic == 0)
                .map(date)
                .unwrap_or_default();
            let first_arrears = p
                .months
                .iter()
                .find(|m| m.overdue_m > 1e-6)
                .map(date)
                .unwrap_or_default();
            rows.push(ResultRow {
                test: k,
                label,
                id,
                pathway,
                basic_gaps: s.basic,
                wider_gaps: s.wider,
                first_basic_gap,
                first_arrears,
                peak_arrears_bn: s.peak_arrears_bn,
                deferred_capital_bn: s.deferred_capital_bn,
                drawn_bn: p.years.iter().map(|y| y.draw_bn).sum(),
                interest_bn: p.funding.interest_bn,
                ending_debt_bn: end.debt_bn,
                closing_fx_bn: end.closing_fx_bn,
                last_exports_bn: end.exports_bn,
                last_purchases_usd: end.purchases_per_person,
                last_hdi: s.hdi,
                cash_and_basic_pass: s.feasible(),
            });
        }
    }
    let bytes = data::records(&rows)?;
    data::convert(&bytes, &dir.join("stress.parquet"))?;
    fs::write(dir.join("stress.csv"), bytes)?;
    fs::write(
        dir.join("receipt.json"),
        serde_json::to_vec_pretty(&serde_json::json!({
            "engine_version":env!("CARGO_PKG_VERSION"),"input_sha256":data::fingerprint(&country.root)?,
            "cases":rows.len(),"months":rows.len()*288
        }))?,
    )?;
    println!("Reconciled {} matched national runs", rows.len());
    Ok(())
}
