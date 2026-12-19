#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
cargo run --locked --no-default-features --bin web_data -- target/browser/data
cargo build --manifest-path web/Cargo.toml --release --locked --target wasm32-unknown-unknown
cp web/target/wasm32-unknown-unknown/release/cylinder_web.wasm target/browser/solver.wasm
cp web/solver.mjs target/browser/
