//! Convert only the public source catalogue. No calculated paths or household records.
use anyhow::{Result, ensure};
use parquet::arrow::{ArrowWriter, arrow_reader::ParquetRecordBatchReaderBuilder};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    env,
    fs::{self, File},
    path::PathBuf,
};
fn main() -> Result<()> {
    let base = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("iraq");
    let path = PathBuf::from(env::args_os().nth(1).expect("output directory"));
    fs::create_dir_all(&path)?;
    let mut manifest: BTreeMap<String, String> =
        serde_json::from_slice(&fs::read(base.join("manifest.json"))?)?;
    for (name, hash) in manifest.iter_mut() {
        let src = base.join(name);
        let dst = path.join(name);
        ensure!(
            *hash == format!("{:x}", Sha256::digest(fs::read(&src)?)),
            "invalid input {name}"
        );
        if name.ends_with(".parquet") {
            // Plain Parquet avoids native compression libraries on wasm32.
            let input = ParquetRecordBatchReaderBuilder::try_new(File::open(src)?)?;
            let mut out = ArrowWriter::try_new(File::create(&dst)?, input.schema().clone(), None)?;
            for batch in input.build()? {
                out.write(&batch?)?;
            }
            out.close()?;
        } else {
            fs::copy(src, &dst)?;
        }
        *hash = format!("{:x}", Sha256::digest(fs::read(dst)?));
    }
    fs::write(path.join("manifest.json"), serde_json::to_vec(&manifest)?)?;
    Ok(())
}
