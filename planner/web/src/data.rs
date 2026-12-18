//! The host supplies catalogue files as bytes. No OS paths or network imports.
use anyhow::{Context, Result, ensure};
use bytes::Bytes;
use parquet::file::reader::{FileReader, SerializedFileReader};
use parquet::record::Field;
use serde::de::DeserializeOwned;
use sha2::{Digest, Sha256};
use std::{cell::RefCell, collections::BTreeMap, path::Path};
thread_local! {
    static FILES:RefCell<BTreeMap<String,Vec<u8>>>=const{ RefCell::new(BTreeMap::new()) };
}
pub fn store(name: String, bytes: Vec<u8>) {
    FILES.with_borrow_mut(|f| {
        f.insert(name, bytes);
    });
}
pub fn read(path: impl AsRef<Path>) -> Result<Vec<u8>> {
    let name = path
        .as_ref()
        .file_name()
        .context("missing filename")?
        .to_str()
        .context("file name")?;
    FILES
        .with_borrow(|files| files.get(name).cloned())
        .with_context(|| format!("missing input {name}"))
}
pub fn verify(root: &Path) -> Result<()> {
    let expected: BTreeMap<String, String> =
        serde_json::from_slice(&read(root.join("manifest.json"))?)?;
    FILES.with_borrow(|files| {
        ensure!(
            expected.len() + 1 == files.len(),
            "unexpected package contents"
        );
        for (name, hash) in expected {
            let b = files
                .get(&name)
                .with_context(|| format!("missing input {name}"))?;
            ensure!(
                hash == format!("{:x}", Sha256::digest(b)),
                "catalogue checksum failed for {name}"
            );
        }
        Ok(())
    })
}
pub fn load<T: DeserializeOwned>(root: &Path, table: &str) -> Result<Vec<T>> {
    let bytes = Bytes::from(read(root.join(format!("{table}.parquet")))?);
    let file = SerializedFileReader::new(bytes)?;
    let mut writer = csv::Writer::from_writer(Vec::new());
    for (i, row) in file.get_row_iter(None)?.enumerate() {
        let columns = row?.into_columns();
        if i == 0 {
            writer.write_record(columns.iter().map(|(k, _)| k))?;
        }
        writer.write_record(columns.into_iter().map(|(_, field)| match field {
            Field::Null => String::new(),
            Field::Str(s) => s,
            Field::Double(v) => v.to_string(),
            _ => field.to_string(),
        }))?;
    }
    csv::Reader::from_reader(writer.into_inner()?.as_slice())
        .deserialize()
        .map(|v| v.with_context(|| format!("reading {table}")))
        .collect()
}
