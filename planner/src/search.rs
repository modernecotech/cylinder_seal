//! Search and Parquet output.
pub use crate::frontier::{Robust, frontier};
use crate::{data, engine::*, places};
use anyhow::{Context, Result, ensure};
use arrow::{
    array::{ArrayRef, Float64Array, RecordBatch, UInt32Array},
    datatypes::{Field, Schema},
};
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use std::{fs, path::Path, sync::Arc};

#[derive(Serialize, Deserialize)]
pub struct Receipt {
    pub engine_version: String,
    pub input_sha256: String,
    pub grid: Grid,
    pub count: u32,
    pub feasible: u32,
    pub frontier: usize,
}
fn receipt(
    root: &Path,
    grid: &Grid,
    count: u32,
    feasible: u32,
    frontier: usize,
) -> Result<Receipt> {
    Ok(Receipt {
        engine_version: env!("CARGO_PKG_VERSION").into(),
        input_sha256: data::fingerprint(root)?,
        grid: grid.clone(),
        count,
        feasible,
        frontier,
    })
}
pub fn check_source(root: &Path, dir: &Path) -> Result<Receipt> {
    let receipt: Receipt = serde_json::from_slice(&fs::read(dir.join("receipt.json"))?)?;
    ensure!(
        receipt.engine_version == env!("CARGO_PKG_VERSION")
            && receipt.input_sha256 == data::fingerprint(root)?,
        "result belongs to a different national package or engine"
    );
    Ok(receipt)
}

fn block(scores: &[Score], grid: &Grid) -> Result<RecordBatch> {
    let mut fields = vec![];
    let mut columns: Vec<ArrayRef> = vec![];
    let mut add = |name: &str, col: ArrayRef| {
        fields.push(Field::new(name, col.data_type().clone(), false));
        columns.push(col);
    };
    macro_rules! integer {
        ($name:literal,$f:expr) => {
            add(
                $name,
                Arc::new(UInt32Array::from_iter_values(scores.iter().map($f))),
            )
        };
    }
    integer!("id", |s| s.id);
    integer!("policy", |s| s.id % POLICIES);
    integer!("stress", |s| s.id / POLICIES);
    integer!("pathway", |s| s.id % 32);
    integer!(
        "hub_count",
        |s| places::HUB_COUNTS[Choice::decode(s.id, grid).hubs] as u32
    );
    integer!("school_rotations", |s| Choice::decode(s.id, grid).shifts);
    integer!("priority", |s| Choice::decode(s.id, grid).priority as u32);
    integer!("credit", |s| Choice::decode(s.id, grid).credit as u32);
    integer!("basic_gaps", |s| s.basic);
    integer!("wider_gaps", |s| s.wider);
    integer!("cash_and_basic_pass", |s| s.feasible() as u32);
    macro_rules! floats {($($k:ident),*)=>{$(add(stringify!($k),Arc::new(Float64Array::from_iter_values(scores.iter().map(|s|s.$k))));)*};}
    floats!(
        hdi,
        household_bn,
        net_fx_bn,
        min_fx_bn,
        peak_arrears_bn,
        service_fx_gap_bn,
        deferred_capital_bn,
        exports_bn,
        closing_debt_bn,
        health_years_m,
        completed_m,
        logistics_bn,
        max_km,
        unassigned_bn
    );
    Ok(RecordBatch::try_new(
        Arc::new(Schema::new(fields)),
        columns,
    )?)
}

pub fn sweep(country: &Country, out: &Path, progress: impl Fn(u32)) -> Result<Vec<Robust>> {
    fs::create_dir(out).context("Choose a fresh output directory")?;
    fs::write(
        out.join("grid.json"),
        serde_json::to_vec_pretty(&country.grid)?,
    )?;
    let mut writer = None;
    let mut all: Vec<Robust> = Vec::new();
    let mut feasible = 0;
    for stress in 0..STRESSES {
        let offset = stress * POLICIES;
        let scores = (offset..offset + POLICIES)
            .into_par_iter()
            .with_min_len(128)
            .map(|id| country.evaluate(id))
            .collect::<Vec<_>>();
        let batch = block(&scores, &country.grid)?;
        if writer.is_none() {
            writer = Some(data::writer(
                &out.join("scenarios.parquet"),
                batch.schema(),
            )?);
        }
        writer.as_mut().unwrap().write(&batch)?;
        for (index, s) in scores.into_iter().enumerate() {
            ensure!(
                s.household_bn.is_finite()
                    && s.peak_arrears_bn.is_finite()
                    && s.exports_bn.is_finite()
                    && s.hdi.is_finite()
                    && s.min_fx_bn.is_finite()
                    && s.net_fx_bn.is_finite()
                    && s.logistics_bn.is_finite(),
                "non-finite result {}",
                s.id
            );
            feasible += u32::from(s.feasible());
            if stress == 0 {
                all.push(Robust::new(s));
            } else {
                all[index].include(s);
            }
        }
        progress(offset + POLICIES);
    }
    writer.unwrap().close()?;
    let front = frontier(&all);
    fs::write(out.join("frontier.csv"), data::records(&front)?)?;
    fs::write(out.join("policies.csv"), data::records(&all)?)?;
    fs::write(
        out.join("receipt.json"),
        serde_json::to_vec_pretty(&receipt(
            &country.root,
            &country.grid,
            COUNT,
            feasible,
            front.len(),
        )?)?,
    )?;
    Ok(front)
}

/// Keep the full input specification and stream national results in stable
/// case order. A failed case stays visible alongside all successful ones.
pub fn explore(root: &Path, study: &crate::explore::Experiment, out: &Path) -> Result<()> {
    use std::io::Write;
    let n = study.count()?;
    fs::create_dir(out).context("Choose a fresh experiment directory")?;
    fs::write(
        out.join("experiment.json"),
        serde_json::to_vec_pretty(study)?,
    )?;
    let mut results = std::io::BufWriter::new(fs::File::create_new(out.join("comparison.jsonl"))?);
    let mut failed = 0u64;
    let block_size = rayon::current_num_threads();
    for first in (0..n).step_by(block_size) {
        let cases = (first..first.saturating_add(block_size as u64).min(n)).collect::<Vec<_>>();
        let rows = cases
            .par_iter()
            .map(|&i| study.run(root, i))
            .collect::<Vec<_>>();
        for (i, row) in cases.into_iter().zip(rows) {
            let item = row.unwrap_or_else(|error| {
                failed += 1;
                serde_json::json!({"case":i,"error":format!("{error:#}")})
            });
            serde_json::to_writer(&mut results, &item)?;
            writeln!(results)?;
        }
    }
    results.flush()?;
    println!("{n} national runs including baseline, {failed} errors");
    ensure!(failed == 0, "inspect rejected cases in comparison.jsonl");
    Ok(())
}

pub fn detail(country: &Country, id: u32, out: &Path) -> Result<()> {
    ensure!(id < COUNT, "scenario id must be below {COUNT}");
    fs::create_dir(out).context("Choose a fresh output directory")?;
    fs::write(
        out.join("grid.json"),
        serde_json::to_vec_pretty(&country.grid)?,
    )?;
    let (s, path) = country.replay(id)?;
    let c = country.choice(id);
    let report = crate::progress::report(&path, &country.grid.economy)?;
    let imports = crate::imports::report(&path, &country.grid.economy)?;
    let networks = crate::networks::report(&path, country)?;
    let credit = &path.funding;
    let end = path.years.last().unwrap();
    for (label, bytes) in [
        (
            "world_trials",
            data::records(&crate::benchmarks::report(&country.grid.economy, &path)?)?,
        ),
        ("city_rail", data::records(&networks.cities)?),
        ("networks", data::records(&networks.years)?),
        ("cbi_imports", data::records(&crate::imports::cbi())?),
        ("import_products", data::records(&imports.products)?),
        ("import_channels", data::records(&imports.channels)?),
        ("import_balance", data::records(&imports.balance)?),
        ("progress", data::records(&report.years)?),
        ("outcomes", data::records(&report.outcomes)?),
        ("partnerships", data::records(&report.partners)?),
        ("services", data::records(&path.services)?),
        ("programme_annual", data::records(&path.programme_annual)?),
        (
            "national_accounts",
            data::json_rows(&serde_json::to_vec(&path.national_accounts)?, None)?,
        ),
        (
            "trade",
            data::json_rows(
                &serde_json::to_vec(&crate::trade::statements(&path.trade))?,
                None,
            )?,
        ),
        ("export_evidence", data::records(&path.export_evidence)?),
        (
            "national_comparisons",
            data::records(&crate::evidence::compare(country, id, &path)?)?,
        ),
        ("buyer_orders", data::records(&path.buyer_orders)?),
        ("market_work", data::records(&path.market_work)?),
        ("market_plans", data::records(&path.market_plans)?),
        (
            "market_attribution",
            data::records(&path.market_attribution)?,
        ),
        ("gateway_skills", data::records(&path.gateway_skills)?),
        ("gateway_works", data::records(&path.gateway_works)?),
        (
            "gateway_lines",
            data::json_rows(&serde_json::to_vec(&path.gateway_lines)?, None)?,
        ),
        ("claims", data::records(&path.claims)?),
        ("input_orders", data::records(&path.input_orders)?),
        ("grid_runoff", data::records(&path.grid_runoff)?),
        ("attainment", data::records(&path.attainment)?),
        ("activities", data::records(&path.activities)?),
        (
            "uses",
            data::json_rows(&serde_json::to_vec(&path.uses)?, None)?,
        ),
        ("prices", data::records(&path.prices)?),
        ("opportunities", data::records(&path.opportunities)?),
        ("processors", data::records(&path.processors)?),
        (
            "processor_invoices",
            data::records(&path.processor_invoices)?,
        ),
        ("equipment", data::records(&path.equipment)?),
        (
            "foreign_account",
            data::json_rows(
                &serde_json::to_vec(&crate::materials::statements(
                    &path.foreign,
                    &path.processor_invoices,
                ))?,
                None,
            )?,
        ),
        ("domestic_account", data::records(&path.domestic)?),
        ("households", data::records(&path.households)?),
        ("statements", data::records(&path.statements)?),
        ("programme_regions", data::records(&path.programme_regions)?),
        ("machine_tools", data::records(&path.machine_tools)?),
        ("domestic_bids", data::records(&path.domestic_bids)?),
        ("makers", data::records(&path.makers)?),
        ("maker_sites", data::records(&path.maker_sites)?),
        ("applications", data::records(&path.applications)?),
        ("firms", data::records(&path.firms)?),
        ("project_funding", data::records(&path.project_funding)?),
        ("supply", data::records(&path.supply)?),
        ("retirements", data::records(&path.retirements)?),
        ("industrial_funding", data::records(&path.industrial)?),
        ("regional_provision", data::records(&path.regions)?),
        ("visitor_routes", data::records(&path.visitor_routes)?),
        ("freight", data::records(&path.freight)?),
        ("transit_work", data::records(&path.transit_work)?),
        ("power_stations", data::records(&path.power_stations)?),
        ("necessities", data::records(&path.necessities)?),
        ("household_sales", data::records(&path.household_sales)?),
        ("household_deliveries", data::records(&path.deliveries)?),
        ("transition_support", data::records(&path.benefits)?),
        ("utilities", data::records(&path.utilities)?),
        ("public_services", data::records(&path.public_services)?),
        ("transactions", data::records(&path.transactions)?),
        ("instructions", data::records(&path.instructions)?),
        ("cash_checks", data::records(&path.cash_checks)?),
        ("tasks", data::records(&path.tasks)?),
        ("worker_roles", data::records(&path.work)?),
        ("resident_provision", data::records(&path.provision)?),
        ("automation", data::records(&path.automation)?),
        ("sourcing", data::records(&path.sourcing)?),
        ("treasury", data::records(&path.treasury)?),
        ("personal_fx", data::records(&path.personal_fx)?),
        (
            "construction",
            data::json_rows(&serde_json::to_vec(&path.works)?, None)?,
        ),
        ("economic_path", data::records(&path.years)?),
        ("production", data::records(&path.lines)?),
        ("settlement", data::records(&credit.months)?),
        (
            "monthly",
            data::json_rows(
                &serde_json::to_vec(&crate::materials::statements(
                    &path.months,
                    &path.processor_invoices,
                ))?,
                None,
            )?,
        ),
    ] {
        if bytes.is_empty() {
            // Header-only CSV and zero-row Parquet must describe the same ledger.
            // No placeholder event belongs in an economic account.
            use arrow::datatypes::DataType::{Float64, Int64, Utf8};
            let empty;
            let names = match label {
                "world_trials" => {
                    empty = data::records(&[crate::benchmarks::ResultLine::default()])?;
                    std::str::from_utf8(&empty)?
                        .lines()
                        .next()
                        .context("missing benchmark schema")?
                }
                "household_sales" => {
                    "year,month,category,product,unit,share,optional_m,local_wallet_m,import_wallet_m,domestic_units,domestic_issue_iqd_m"
                }
                "grid_runoff" => {
                    "year,infra_available_m,infra_capital_m,infra_grant_m,infra_new_m,infra_opening_m,infra_revaluation_m,infra_paid_m,infra_interest_m,infra_closing_m,infra_unused_grant_m,infra_unused_loan_m"
                }
                "input_orders" => {
                    "area,year,month,category,suppliers,requested_m,imported_m,delivered_m,unmet_m"
                }
                "claims" => "year,month,due,group,kind,created_m,paid_m",
                "processor_invoices" => {
                    "year,month,resource,channel,buyer,ordered_lots,returned_lots,accepted_units,unit_usd,opening_bill_m,displaced_m,remaining_bill_m,imported_parts_m,local_and_repair_m,remitted_m,saving_m"
                }
                "maker_sites" | "firms" | "retirements" => {
                    empty = if label == "maker_sites" {
                        data::records(&[crate::makers::Location::default()])?
                    } else if label == "firms" {
                        data::records(&[crate::projects::Firm::default()])?
                    } else {
                        data::records(&[crate::projects::Retirement::default()])?
                    };
                    std::str::from_utf8(&empty)?
                        .lines()
                        .next()
                        .context("missing schema")?
                }
                _ => anyhow::bail!("unexpected empty ledger {label}"),
            };
            let fields = names
                .split(',')
                .map(|name| {
                    Field::new(
                        name,
                        if label == "world_trials"
                            && matches!(
                                name,
                                "faster" | "reliable" | "preferred" | "productive" | "eligible"
                            )
                        {
                            arrow::datatypes::DataType::Boolean
                        } else if matches!(name, "year" | "month" | "hs")
                            || (label == "retirements" && name == "installed")
                        {
                            Int64
                        } else if matches!(
                            name,
                            "area"
                                | "status"
                                | "category"
                                | "product"
                                | "suppliers"
                                | "due"
                                | "group"
                                | "kind"
                                | "resource"
                                | "channel"
                                | "buyer"
                                | "package"
                                | "scenario"
                                | "id"
                                | "rights"
                                | "place"
                                | "use"
                                | "asset"
                                | "activity"
                                | "unit"
                        ) {
                            Utf8
                        } else {
                            Float64
                        },
                        true,
                    )
                })
                .collect::<Vec<_>>();
            let schema = Arc::new(Schema::new(fields));
            data::writer(&out.join(format!("{label}.parquet")), schema)?.close()?;
            fs::write(out.join(format!("{label}.csv")), format!("{names}\n"))?;
            continue;
        }
        fs::write(out.join(format!("{label}.csv")), &bytes)?;
        data::convert(&bytes, &out.join(format!("{label}.parquet")))?;
    }
    fs::write(
        out.join("choice.json"),
        serde_json::to_vec_pretty(&serde_json::json!({
            "id":id,"policy":id%POLICIES,"stress":id/POLICIES,"pathway":c.pathway,
            "process_freight":c.pathway&1!=0,"local_supplier_desk":c.pathway&2!=0,
            "managed_technology":c.pathway&4!=0,"expand_visitors":c.pathway&8!=0,
            "mature_resident_share":country.grid.economy.resident_dividend_share.unwrap_or(if c.pathway&16==0{0.3}else{0.5}),
            "opening_resident_share":country.grid.economy.resident_dividend_share.unwrap_or(0.14),
            "hubs":places::HUB_COUNTS[c.hubs],"additional_shifts":c.shifts,
            "priority":PRIORITIES[c.priority],"credit":c.credit,"price_multiplier":c.price,
            "adult_take_up":c.uptake,"available_providers":c.providers,
            "completion":c.completion,"added_life_years":c.life_gain
        }))?,
    )?;
    fs::write(out.join("score.json"), serde_json::to_vec_pretty(&s)?)?;
    places::layer(
        &out.join("access.geoparquet"),
        &country.areas,
        Some((&country.plans[c.hubs], id, end.residents_m, &country.root)),
    )?;
    let status = if s.feasible() {
        "Covers the basic order, staffed service imports and monthly debt service with nonnegative closing FX."
    } else {
        "Fails at least one basic order, staffed service import, debt service or closing FX test. The requested path cannot be counted as financed."
    };
    let (term, rate) = crate::economy::terms(country, c);
    let terms = format!(
        "Equipment principal starts after the construction period. Emergency draws begin repayment the following month. Both amortise over {term} years, with {:.2}% annual interest on the opening balance. Staffed service contracts lacked ${:.3}bn of FX. Peak arrears were ${:.3}bn and capital orders deferred across years totalled ${:.3}bn, including reorders.",
        rate * 100.,
        s.service_fx_gap_bn,
        s.peak_arrears_bn,
        s.deferred_capital_bn
    );
    let text = format!(
        "# Iraq • plan {id}\n\n**Development run.** The native equations still differ from the national study. These results are for testing only.\n\nNational path {} runs from 2027 to 2050. {status} Physical access and satisfaction remain unknown.\n\n\
        The 2050 population reaches {:.2} million. Annual household purchases reach ${:.0} per resident. The common December order is {:.0} IQD and the separate dividend is {:.0} IQD.\n\n\
        {} coordination centres, {} additional school rotations and the **{}** allocation produce a conditional HDI of {:.5}. There are {} months short of basics and {} with gaps in wider provision.\n\n\
        {terms} Minimum monthly closing FX is ${:.3}bn. Final reserves less unpaid principal and interest are ${:.3}bn. Interest payments total ${:.3}bn. Values use constant 2024 dollars.\n\n\
        Service assignments use paid national contracts. Unpaid orders delay construction. The native projection uses annual tenders with monthly instalments and hypothetical demand. Distances use census-area centres. These are planning assumptions. See economic_path.csv for settled annual accounts, construction.csv for orders and opening dates, production.csv for product lines, monthly.csv for issuance and credit, treasury.csv for public obligations and domestic borrowing, instructions.csv for monthly authorisations, transactions.csv for settled postings, cash_checks.csv for counterparty balances, domestic_account.csv and foreign_account.csv for paired flows, equipment.csv for household maintenance contracts, household_deliveries.csv for orders, necessities.csv for protected quantities by entitlement, personal_fx.csv for conversions, worker_roles.csv for payroll, resident_provision.csv for common orders, transition_support.csv for insurance, regional_provision.csv for local access, applications.csv for project bids and commissioning, project_funding.csv for national FX, firms.csv for operator cash and renewals, retirements.csv for end-of-life material, supply.csv for physical balances, industrial_funding.csv for equipment, settlement.csv for monthly cash under the chosen credit terms, visitor_routes.csv for room bookings and expansion, freight.csv for paid loads, transit_work.csv for processing fees, utilities.csv for water and power, power_stations.csv for construction, storage, operating bills and retirements, public_services.csv for service contracts, tasks.csv for shared AI bids, automation.csv for dedicated equipment and work, sourcing.csv for paid import replacement, city_rail.csv for each urban programme, networks.csv for rail, compute and recovery, import_channels.csv for annual supplier bills, import_balance.csv for trade and separate historical sensitivities, cbi_imports.csv and import_products.csv for two distinct 2024 sources, services.csv for funded outcomes and access.geoparquet for centres serving each area.\n",
        c.pathway,
        end.residents_m,
        end.purchases_per_person,
        end.base_iqd,
        end.dividend_iqd,
        places::HUB_COUNTS[c.hubs],
        c.shifts,
        PRIORITIES[c.priority],
        s.hdi,
        s.basic,
        s.wider,
        s.min_fx_bn,
        s.net_fx_bn,
        credit.interest_bn
    );
    fs::write(out.join("report.md"), text)?;
    fs::write(
        out.join("receipt.json"),
        serde_json::to_vec_pretty(&receipt(
            &country.root,
            &country.grid,
            1,
            s.feasible() as u32,
            0,
        )?)?,
    )?;
    Ok(())
}
