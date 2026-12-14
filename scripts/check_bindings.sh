#!/usr/bin/env bash
# Generate into a disposable directory. Never overwrite a checked-in binding.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
schema=android/core/core-network/src/main/proto/chain_sync.proto
test -L "$schema"
test "$schema" -ef proto/chain_sync.proto
protoc --proto_path=proto --descriptor_set_out="$work/protocol.pb" proto/chain_sync.proto
test -s "$work/protocol.pb"
udl=crates/cs-mobile-core/src/cs_mobile_core.udl
for language in kotlin swift; do
    cargo run --quiet --locked -p cs-mobile-core --bin uniffi-bindgen -- generate "$udl" --config crates/cs-mobile-core/uniffi.toml --language "$language" --out-dir "$work" --no-format
done
file=uniffi/cs_mobile_core/cs_mobile_core.kt
diff -u "android/core/core-ffi/src/main/kotlin/$file" "$work/$file"
test -s "$work/cs_mobile_core.swift"
test -s "$work/cs_mobile_coreFFI.h"
echo "Protocol, Kotlin and Swift generation complete"
