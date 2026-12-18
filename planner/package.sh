#!/usr/bin/env bash
# Assemble and check a completely local desktop distribution. No repository is required at runtime.
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
dest=${1:?supply a new package directory}
mkdir -- "$dest"
cp -R "$root/iraq" "$root/README.md" "$root/atlas.png" "$root/target/release/cylinder-plan" "$dest/"
cd "$dest"
(cd "$root" && python3 -B notices.py) > THIRD-PARTY-NOTICES.txt
./cylinder-plan verify
./cylinder-plan stress stress-tests
./cylinder-plan search comparison
./cylinder-plan replay 991423 plans-for-six-centres
python3 -B "$root/verify_search.py" ./cylinder-plan iraq comparison
