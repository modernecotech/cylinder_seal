"""Build the offline budget comparison and its table in the national record from verified CSVs."""

import argparse
import csv
import json
from collections import defaultdict

from national_statements import grid, replace_tables, value
from wellbeing import BASE, OPEN, ROOT, cases


def records(suffix=""):
    with (ROOT / f"docs/data/iraq-wellbeing{suffix}.csv").open() as data:
        return list(csv.DictReader(data))


def outputs():
    keys = """annual_real_gdp_bn annual_household_use_per_resident_usd hdi_care_target care_need_share
              care_provided_h learning_provided_h cultural_provided_h paid_h_per_adult voluntary_h_per_adult
              housing_gap_share short_months closing_fx_bn""".split()
    years = defaultdict(list)
    for r in records("-years"):
        series = years[r["plan"]]
        if int(r["year"]) != 2027 + len(series):
            raise ValueError("Out-of-order annual data")
        series.append([float(r[k]) for k in keys])

    rows = []
    for source in records():
        r = {k: float(v) for k, v in source.items() if k not in ("candidate", "matches_reference", "plan")}
        r.update(plan=source["plan"], candidate=source["candidate"] == "True",
                 matches_reference=source["matches_reference"] == "True")
        rows.append(r)
    by_name = {r["plan"]: r for r in rows}
    terms = dict(cases())
    failures = records("-infeasible")
    if (set(by_name) != set(years) or any(len(v) != 24 for v in years.values())
            or set(years) | {r["plan"] for r in failures} != set(terms)):
        raise ValueError("Missing comparison")
    selected = [BASE, OPEN, "Plan 052", "Plan 054", "After ramp 80-15-60",
                "After ramp 100-15-60", "054 · Slower automation"]
    comparison = grid(
        ["2050 case", "GDP $bn", "Purchases per person $", "Conditional HDI", "Care needs met %",
         "Learning h", "Culture h", "Paid + volunteer h", "Minimum FX $bn"],
        [[name, value(r["gdp_bn"], 0), value(r["purchases"], 0), value(r["hdi"], 3),
          value(r["care_pct_need"], 1), value(r["learning_h"]), value(r["culture_h"]),
          value(r["recorded_h"], 1), value(r["min_fx_bn"])] for name in selected for r in [by_name[name]]],
    )
    data = json.dumps(dict(rows=rows, terms=terms, years=years, failures=failures),
                      allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (ROOT / "scripts/wellbeing.html").read_text()
    readme = ROOT / "NATIONAL_RECORD.md"
    return {
        ROOT / "docs/iraq-wellbeing.html": template.replace("__DATA__", data),
        readme: replace_tables(readme.read_text(), {"wellbeing": comparison}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, contents in outputs().items():
        if not path.is_file() or path.read_text() != contents:
            if args.check:
                raise SystemExit(f"Stale reader in {path}")
            path.write_text(contents)


if __name__ == "__main__":
    main()
