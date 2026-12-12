"""Export the monthly accounts behind one renewal case and its matched Continuation."""

import argparse
import csv
import json
from pathlib import Path

from inputs.transition import require
from model import Data
from renewal.batch import DESIGN, PACKAGES, RULES, conditions, simulate_policy


def export(out, cell, name, limit, rule):
    values = dict(conditions()).get(cell)
    require(values is not None, "use a cell from renewal/data/runs.csv or 0 for reference")
    require(name in PACKAGES and rule in RULES and 0 < limit <= 520, "invalid policy")
    d = Data()
    results = simulate_policy(d, values, name, limit, rule)
    results["continuation"] = simulate_policy(d, values, "Continuation", 0, "ordinary")["annual"]
    manifest = {
        "cell": cell,
        "conditions": values,
        "scenario": DESIGN["scenario"],
        "package": name,
        "programme_limit_m": limit,
        "rule": rule,
        "deposit_activity_floor": RULES[rule],
    }
    write_case(out, results, manifest)


def write_case(out, results, manifest):
    out.mkdir(parents=True, exist_ok=False)
    for table, rows in results.items():
        if not rows:
            continue
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with (out / (table + ".csv")).open("w", newline="") as f:
            w = csv.DictWriter(f, fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    (out / "case.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--cell", type=int, default=0)
    parser.add_argument("--package", choices=PACKAGES, default="Maintenance")
    parser.add_argument(
        "--limit", type=float, default=130, help="programme ceiling, USD million per year"
    )
    parser.add_argument("--rule", choices=RULES, default="half")
    args = parser.parse_args()
    export(args.directory, args.cell, args.package, args.limit, args.rule)
