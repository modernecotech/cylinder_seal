//! File interchange only. Nothing listens on a port or looks up remote datasets.
use anyhow::{Context, Result, ensure};
use arrow::{
    array::RecordBatch,
    csv::{ReaderBuilder, reader::Format},
    datatypes::Schema,
};
use datafusion::{execution::context::SQLOptions, prelude::*};
use parquet::{
    arrow::{ArrowWriter, arrow_reader::ParquetRecordBatchReaderBuilder},
    basic::Compression,
    file::properties::WriterProperties,
};
use serde::{Serialize, de::DeserializeOwned};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, File},
    io::{Cursor, Write},
    path::Path,
    sync::Arc,
};

pub const TABLES: &[&str] = &[
    "areas",
    "district_loads",
    "activities",
    "industry_inputs",
    "governorates",
    "climate",
    "sectors",
    "resources",
    "products",
    "workshops",
    "corridors",
    "ventures",
    "demography",
    "sites",
    "offers",
    "supplier_bids",
    "essentials",
    "outreach",
    "relationships",
];
pub fn writer(file: &Path, schema: Arc<Schema>) -> Result<ArrowWriter<File>> {
    let properties = WriterProperties::builder()
        .set_compression(Compression::ZSTD(Default::default()))
        .build();
    Ok(ArrowWriter::try_new(
        File::create_new(file)?,
        schema,
        Some(properties),
    )?)
}
pub fn convert(bytes: &[u8], file: &Path) -> Result<()> {
    let (schema, n) = Format::default()
        .with_header(true)
        .infer_schema(bytes, None)?;
    ensure!(n > 0, "empty table {}", file.display());
    let schema = Arc::new(schema);
    let mut w = writer(file, schema.clone())?;
    for batch in ReaderBuilder::new(schema)
        .with_header(true)
        .with_batch_size(8192)
        .build(bytes)?
    {
        w.write(&batch?)?;
    }
    w.close()?;
    Ok(())
}

pub fn records<T: Serialize>(rows: &[T]) -> Result<Vec<u8>> {
    let mut buf = csv::Writer::from_writer(Vec::new());
    for r in rows {
        buf.serialize(r)?;
    }
    Ok(buf.into_inner()?)
}

// Read only primary national inputs. Economic results never enter this package.
fn areas(src: &Path) -> Result<Vec<u8>> {
    let mut w = csv::Writer::from_writer(Vec::new());
    let mut places = csv::Reader::from_path(src.join("atlas/places.csv"))?;
    let index = |name: &str, field: &str| -> Result<BTreeMap<String, String>> {
        let mut rows = csv::Reader::from_path(src.join(name))?;
        let i = rows
            .headers()?
            .iter()
            .position(|v| v == field)
            .context("missing area indicator")?;
        let mut m = BTreeMap::new();
        for row in rows.records() {
            let row = row?;
            ensure!(
                m.insert(row[0].to_string(), row[i].to_string()).is_none(),
                "duplicate area"
            );
        }
        Ok(m)
    };
    let people = index("inputs/governorates.csv", "residents")?;
    let solar = index("atlas/solar.csv", "ANN")?;
    let mut header = places.headers()?.clone();
    header.extend(["residents", "solar"]);
    w.write_record(&header)?;
    for row in places.records() {
        let mut row = row?;
        row.push_field(people.get(&row[0]).context("no census weight")?);
        row.push_field(solar.get(&row[0]).context("no solar observation")?);
        w.write_record(&row)?;
    }
    Ok(w.into_inner()?)
}
pub(crate) fn json_rows(bytes: &[u8], field: Option<&str>) -> Result<Vec<u8>> {
    let v: serde_json::Value = serde_json::from_slice(bytes)?;
    let list = if let Some(name) = field {
        v.pointer(name).context("missing data array")?
    } else {
        &v
    };
    let items = list.as_array().context("expected data array")?;
    let mut w = csv::Writer::from_writer(Vec::new());
    let mut keys = std::collections::BTreeSet::new();
    for item in items {
        keys.extend(item.as_object().context("expected record")?.keys());
    }
    w.write_record(&keys)?;
    for item in items {
        w.write_record(keys.iter().map(|k| match &item[*k] {
            serde_json::Value::Null => String::new(),
            serde_json::Value::String(v) => v.clone(),
            other => other.to_string(),
        }))?;
    }
    Ok(w.into_inner()?)
}
const PUBLIC_INPUTS: [(&str, &str); 14] = [
    ("adaptive/routes.json", "machine_routes.json"),
    ("adaptive/energy.json", "energy.json"),
    ("adaptive/plans.json", "plans.json"),
    ("engine/technology/tasks.json", "tasks.json"),
    ("development/network.json", "network.json"),
    ("adaptive/worlds.json", "worlds.json"),
    ("inputs/weather.json", "weather.json"),
    ("inputs/workload.json", "workload.json"),
    ("inputs/site.json", "site.json"),
    ("inputs/technology.json", "technology.json"),
    ("inputs/anchors.json", "anchors.json"),
    ("inputs/policy.json", "policy.json"),
    ("society/design.json", "society.json"),
    ("iraq/design.json", "national_terms.json"),
];
const SETTINGS: [&str; 10] = [
    "competition.json",
    "relationships.json",
    "overseas.json",
    "links.json",
    "activities.json",
    "desert.json",
    "design.json",
    "development.json",
    "visitor_economy.json",
    "crossroads.json",
];
pub fn pack(src: &Path, root: &Path) -> Result<()> {
    let inputs = src.join("iraq/life/data");
    fs::create_dir(root).context("Use a new directory for a national package")?;
    for &name in TABLES {
        let bytes = match name {
            "relationships" => records(&crate::graph::relationships(root)?)?,
            "areas" => areas(src)?,
            "district_loads" => {
                let loads = csv::Reader::from_path(src.join("inputs/existing-city.csv"))?
                    .deserialize::<crate::utilities::District>()
                    .collect::<csv::Result<Vec<_>>>()?;
                records(&loads)?
            }
            "governorates" | "climate" => fs::read(src.join(format!("inputs/{name}.csv")))?,
            "industry_inputs" => fs::read(src.join("inputs/industries.csv"))?,
            "activities" => fs::read(src.join("society/activities.csv"))?,
            "corridors" => json_rows(
                &fs::read(inputs.join("crossroads.json"))?,
                Some("/service/lanes"),
            )?,
            "sites" | "offers" | "essentials" => {
                let file = match name {
                    "sites" => "construction.json",
                    "offers" => "products.json",
                    _ => "necessities.json",
                };
                json_rows(&fs::read(inputs.join(file))?, None)?
            }
            _ => {
                let file = match name {
                    "outreach" => "outreach",
                    "products" => "branches",
                    "resources" => "Iraq_Resource_Atlas",
                    "sectors" => "industries",
                    "workshops" => "transit_work",
                    "ventures" => "makers",
                    "demography" => "iraq_schooling_population",
                    "supplier_bids" => "local_value",
                    _ => anyhow::bail!("unknown input"),
                };
                fs::read(inputs.join(format!("{file}.csv")))?
            }
        };
        convert(&bytes, &root.join(format!("{name}.parquet")))
            .with_context(|| format!("packing {name}"))?;
    }
    for (input, name) in PUBLIC_INPUTS {
        fs::copy(src.join(input), root.join(name))?;
    }
    for name in SETTINGS {
        fs::copy(inputs.join(name), root.join(name))?;
    }
    fs::write(
        root.join("boundaries.geojson"),
        include_bytes!("../iraq/boundaries.geojson"),
    )?;
    let areas = load(root, "areas")?;
    crate::places::layer(&root.join("centres.geoparquet"), &areas, None)?;
    let hashes = digests(root)?;
    fs::write(
        root.join("manifest.json"),
        serde_json::to_vec_pretty(&hashes)?,
    )?;
    Ok(())
}
fn digests(root: &Path) -> Result<BTreeMap<String, String>> {
    TABLES
        .iter()
        .map(|t| format!("{t}.parquet"))
        .chain(SETTINGS.map(String::from))
        .chain(PUBLIC_INPUTS.map(|(_, k)| k.to_string()))
        .chain([
            "boundaries.geojson".to_string(),
            "centres.geoparquet".to_string(),
        ])
        .map(|k| {
            Ok((
                k.clone(),
                format!("{:x}", Sha256::digest(fs::read(root.join(&k))?)),
            ))
        })
        .collect()
}
pub fn verify(root: &Path) -> Result<()> {
    let expected: BTreeMap<String, String> = serde_json::from_slice(
        &fs::read(root.join("manifest.json"))
            .with_context(|| format!("missing Iraq data in {}", root.display()))?,
    )?;
    ensure!(
        expected == digests(root)?,
        "national files differ from the package manifest"
    );
    Ok(())
}
pub fn fingerprint(root: &Path) -> Result<String> {
    Ok(format!(
        "{:x}",
        Sha256::digest(fs::read(root.join("manifest.json"))?)
    ))
}

// Use Arrow's round-tripping CSV formatter as a typed serde adapter once at load,
// outside the simulation. Parquet files remain directly queryable without serde.
pub fn load<T: DeserializeOwned>(root: &Path, name: &str) -> Result<Vec<T>> {
    let f = File::open(root.join(format!("{name}.parquet")))?;
    let reader = ParquetRecordBatchReaderBuilder::try_new(f)?
        .with_batch_size(8192)
        .build()?;
    let mut rows = Vec::new();
    for b in reader {
        let mut buffer = Vec::new();
        arrow::csv::Writer::new(&mut buffer).write(&b?)?;
        for row in csv::Reader::from_reader(Cursor::new(buffer)).deserialize() {
            rows.push(row.with_context(|| format!("reading {name}"))?);
        }
    }
    Ok(rows)
}

// Provide the original SQL interface, materialising projections on demand
// from the same solver used by the desktop and the exhaustive search.
fn projections(ctx: &SessionContext, country: &crate::engine::Country) -> Result<()> {
    use crate::engine::{PATHS, REFERENCE};
    let mut annual = Vec::new();
    let mut monthly = Vec::new();
    let mut production = Vec::new();
    for i in 0..PATHS as u32 {
        let (_, mut book) = country.replay(REFERENCE - 31 + i)?;
        annual.append(&mut book.years);
        monthly.append(&mut book.months);
        production.append(&mut book.lines);
    }
    for (name, bytes) in [
        ("annual", records(&annual)?),
        ("monthly", records(&monthly)?),
        ("production", records(&production)?),
    ] {
        let (schema, _) = Format::default()
            .with_header(true)
            .infer_schema(bytes.as_slice(), None)?;
        let schema = Arc::new(schema);
        let batches = ReaderBuilder::new(schema.clone())
            .with_header(true)
            .with_batch_size(8192)
            .build(bytes.as_slice())?
            .collect::<std::result::Result<Vec<_>, _>>()?;
        ctx.register_table(
            name,
            Arc::new(datafusion::datasource::MemTable::try_new(
                schema,
                vec![batches],
            )?),
        )?;
    }
    Ok(())
}
pub fn query(
    country: &crate::engine::Country,
    results: Option<&Path>,
    sql: &str,
    mut out: impl Write,
) -> Result<()> {
    let root = &country.root;
    tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()?
        .block_on(async {
            let ctx = SessionContext::new();
            for &t in TABLES {
                ctx.register_parquet(
                    t,
                    root.join(format!("{t}.parquet")).to_str().context("path")?,
                    Default::default(),
                )
                .await?;
            }
            projections(&ctx, country)?;
            if let Some(s) = results {
                ensure!(
                    crate::search::check_source(root, s)?.grid == country.grid,
                    "use the results grid with --grid"
                );
                ctx.register_parquet(
                    "scenarios",
                    s.join("scenarios.parquet").to_str().context("path")?,
                    Default::default(),
                )
                .await?;
            }
            let read = SQLOptions::new()
                .with_allow_copy(false)
                .with_allow_ddl(false)
                .with_allow_dml(false)
                .with_allow_statements(false);
            let frame = ctx.sql_with_options(sql, read).await?;
            let mut rows = frame.execute_stream().await?;
            let mut csv = arrow::csv::Writer::new(&mut out);
            while let Some(batch) = std::future::poll_fn(|cx| rows.as_mut().poll_next(cx)).await {
                let batch: RecordBatch = batch?;
                csv.write(&batch)?;
            }
            Ok(())
        })
}

pub fn read(path: impl AsRef<Path>) -> Result<Vec<u8>> {
    Ok(fs::read(path)?)
}
