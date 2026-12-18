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
    "sectors",
    "resources",
    "products",
    "workshops",
    "corridors",
    "ventures",
    "annual",
    "monthly",
    "production",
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
fn convert(bytes: &[u8], file: &Path) -> Result<()> {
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

pub fn pack(src: &Path, root: &Path) -> Result<()> {
    fs::create_dir(root).context("Use a new directory for a national package")?;
    for &name in TABLES {
        let bytes = if name == "relationships" {
            records(&crate::graph::relationships(root)?)?
        } else {
            fs::read(src.join(format!("{name}.csv")))?
        };
        convert(&bytes, &root.join(format!("{name}.parquet")))
            .with_context(|| format!("packing {name}"))?;
    }
    fs::copy(
        src.join("boundaries.geojson"),
        root.join("boundaries.geojson"),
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

pub fn query(root: &Path, results: Option<&Path>, sql: &str, mut out: impl Write) -> Result<()> {
    verify(root)?;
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
            if let Some(s) = results {
                crate::search::check_source(root, s)?;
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
