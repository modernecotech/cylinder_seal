//! Dense ordinal grid in fixed order. Only a block and the policy minima stay resident.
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

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq)]
pub struct Robust {
    pub policy: u32,
    pub weakest_case: u32,
    pub worst_hdi: f64,
    pub mean_hdi: f64,
    pub wider_gaps: u32,
    pub household_bn: f64,
    pub net_fx_bn: f64,
    pub min_fx_bn: f64,
    pub pass: bool,
}
impl Robust {
    fn new(s: Score) -> Self {
        Self {
            policy: s.id % POLICIES,
            weakest_case: s.id,
            worst_hdi: s.hdi,
            mean_hdi: s.hdi / STRESSES as f64,
            wider_gaps: s.wider,
            household_bn: s.household_bn,
            net_fx_bn: s.net_fx_bn,
            min_fx_bn: s.min_fx_bn,
            pass: s.feasible(),
        }
    }
    fn include(&mut self, s: Score) {
        if s.hdi < self.worst_hdi {
            self.worst_hdi = s.hdi;
            self.weakest_case = s.id;
        }
        self.mean_hdi += s.hdi / STRESSES as f64;
        self.wider_gaps = self.wider_gaps.max(s.wider);
        self.household_bn = self.household_bn.min(s.household_bn);
        self.min_fx_bn = self.min_fx_bn.min(s.min_fx_bn);
        self.net_fx_bn = self.net_fx_bn.min(s.net_fx_bn);
        self.pass &= s.feasible();
    }
    fn dominates(&self, b: &Self) -> bool {
        // Ignore sub-dollar FX roundoff and HDI beyond nine decimal places.
        // Comparison uses rounded values only. Preserve the original metrics.
        let a = [
            self.worst_hdi,
            self.mean_hdi,
            -(self.wider_gaps as f64),
            self.household_bn,
            self.net_fx_bn,
            self.min_fx_bn,
        ];
        let b = [
            b.worst_hdi,
            b.mean_hdi,
            -(b.wider_gaps as f64),
            b.household_bn,
            b.net_fx_bn,
            b.min_fx_bn,
        ];
        let key = |x: f64| (x * 1e9).round();
        let mut better = false;
        for (x, y) in a.into_iter().zip(b) {
            if key(x) < key(y) {
                return false;
            }
            better |= key(x) > key(y);
        }
        better
    }
}
fn frontier(rows: &[Robust]) -> Vec<Robust> {
    let mut out: Vec<Robust> = Vec::new();
    for r in rows.iter().filter(|r| r.pass) {
        if out.iter().any(|q| q.dominates(r)) {
            continue;
        }
        out.retain(|q| !r.dominates(q));
        out.push(*r);
    }
    out.sort_by(|a, b| {
        b.worst_hdi
            .total_cmp(&a.worst_hdi)
            .then(a.policy.cmp(&b.policy))
    });
    out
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

pub fn detail(country: &Country, id: u32, out: &Path) -> Result<()> {
    ensure!(id < COUNT, "scenario id must be below {COUNT}");
    fs::create_dir(out).context("Choose a fresh output directory")?;
    fs::write(
        out.join("grid.json"),
        serde_json::to_vec_pretty(&country.grid)?,
    )?;
    let (s, path) = country.replay(id)?;
    let c = country.choice(id);
    let credit = &path.funding;
    let end = path.years.last().unwrap();
    for (label, bytes) in [
        ("services", data::records(&path.services)?),
        ("construction", data::records(&path.works)?),
        ("economic_path", data::records(&path.years)?),
        ("production", data::records(&path.lines)?),
        ("settlement", data::records(&credit.months)?),
        ("monthly", data::records(&path.months)?),
    ] {
        fs::write(out.join(format!("{label}.csv")), &bytes)?;
        data::convert(&bytes, &out.join(format!("{label}.parquet")))?;
    }
    fs::write(
        out.join("choice.json"),
        serde_json::to_vec_pretty(&serde_json::json!({
            "id":id,"policy":id%POLICIES,"stress":id/POLICIES,"pathway":c.pathway,
            "process_freight":c.pathway&1!=0,"local_supplier_desk":c.pathway&2!=0,
            "managed_technology":c.pathway&4!=0,"expand_visitors":c.pathway&8!=0,
            "mature_resident_share":if c.pathway&16==0{0.3}else{0.5},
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
        "Clears the basic order and monthly closing FX and debt service tests."
    } else {
        "Fails at least one basic order, debt service or closing FX test. The requested path cannot be counted as financed."
    };
    let (term, rate) = crate::economy::terms(country, c);
    let terms = format!(
        "Each draw amortises over {term} years from the next month, with {:.2}% annual interest on the opening balance. Peak arrears were ${:.3}bn and capital orders deferred across years totalled ${:.3}bn, including reorders.",
        rate * 100.,
        s.peak_arrears_bn,
        s.deferred_capital_bn
    );
    let text = format!(
        "# Iraq • plan {id}\n\nNational path {} runs from 2027 to 2050. {status} Physical access and satisfaction remain unknown.\n\n\
        The 2050 population reaches {:.2} million. Annual household purchases reach ${:.0} per resident. The common December order is {:.0} IQD and the separate dividend is {:.0} IQD.\n\n\
        {} coordination centres, {} additional school rotations and the **{}** allocation produce a conditional HDI of {:.5}. There are {} months short of basics and {} with gaps in wider provision.\n\n\
        {terms} Minimum monthly closing FX is ${:.3}bn. Final reserves less unpaid principal and interest are ${:.3}bn. Interest payments total ${:.3}bn. Values use constant 2024 dollars.\n\n\
        Service assignments use paid national contracts. Unpaid orders delay construction. The native projection uses annual tenders with monthly instalments and hypothetical demand. Distances use census-area centres. These are planning assumptions. See economic_path.csv for settled annual accounts, construction.csv for orders and opening dates, production.csv for product lines, monthly.csv for issuance and credit, settlement.csv for monthly cash under the chosen credit terms, services.csv for funded outcomes and access.geoparquet for centres serving each area.\n",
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
