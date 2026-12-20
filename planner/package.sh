#!/usr/bin/env bash
# Assemble and check a completely local desktop distribution. No repository is required at runtime.
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
dest=${1:?supply a new package directory}
# Both publication routes require a passing national release check.
(cd "$root" && bash web/build.sh && node web/check.mjs --release && node web/check-delivery.mjs && node web/check-opening.mjs && node web/check-decisions.mjs --native)
mkdir -- "$dest"
cp -R "$root/iraq" "$root/experiments" "$root/EXPERIMENTS.md" "$root/PROGRESS.md" "$root/IMPORTS.md" "$root/NETWORKS.md" "$root/EVIDENCE.md" "$root/README.md" "$root/record-differences.csv" "$root/atlas.png" "$root/target/release/cylinder-plan" "$dest/"
cp "$root"/{GOVERNMENT.md,DECISIONS.md,delivery-991456.csv,delivery-991487.csv,coverage.csv} "$dest/"
mkdir "$dest/opening"
cp "$root"/opening/{README.md,cases.csv,liquidity.csv,packages.csv,records.json} "$dest/opening/"
sed 's|href="\.\./|href="https://modernecotech.github.io/cylinder_seal/|g' "$root/opening/index.html" > "$dest/opening/index.html"
cd "$dest"
(cd "$root" && node web/notices.mjs) > THIRD-PARTY-NOTICES.txt
./cylinder-plan verify
./cylinder-plan explore experiments/everyday.json households
./cylinder-plan stress stress-tests
./cylinder-plan search comparison
./cylinder-plan replay 991423 plans-for-six-centres
node "$root/web/verify-search.mjs" ./cylinder-plan comparison
