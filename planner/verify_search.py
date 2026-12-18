"""Cross-check the complete Arrow result against the portable CLI and replayed ledgers."""
import csv
from io import StringIO
import json
from math import isclose
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

exe, data, run = map(Path, sys.argv[1:])
cmd = [exe.resolve(), "--data", data.resolve()]


def query(statement):
    text = subprocess.check_output([*cmd, "sql", "--results", run, statement], text=True)
    return list(csv.DictReader(StringIO(text)))


def expect(condition, message):
    if not condition:
        raise ValueError(message)


receipt = json.loads((run/"receipt.json").read_text())
counts, = query("""select count(*) n, count(distinct id) ids, min(id) first_id, max(id) last_id,
                    sum(cash_and_basic_pass) funded, min(wider_gaps) fewest,
                    min(health_years_m) health, min(completed_m) learning, min(unassigned_bn) unused,
                    sum(case when cash_and_basic_pass=1 and hdi>=0.992 then 1 else 0 end) goal
                    from scenarios""")
for field, value in dict(n=1048576, ids=1048576, first_id=0, last_id=1048575).items():
    expect(int(counts[field]) == value, (field, counts[field], value))
for field in ("health", "learning", "unused"):
    expect(float(counts[field]) >= 0, field)
expect(receipt["feasible"] == int(counts["funded"]), "receipt mismatch")
with (run/"frontier.csv").open() as f:
    frontier = list(csv.DictReader(f))
expect(len(frontier) == receipt["frontier"] > 0, "no frontier")
policies = query("""select policy, min(hdi) low, avg(hdi) average, min(cash_and_basic_pass) cleared,
                   min(household_bn) household_bn, min(net_fx_bn) net_fx_bn, min(min_fx_bn) min_fx_bn,
                   max(wider_gaps) wider_gaps, count(distinct stress) stresses from scenarios group by policy order by policy""")
expect(len(policies) == 8192 and all(int(r["stresses"]) == 128 for r in policies), "unbalanced grid")
with (run/"policies.csv").open() as f:
    summary = list(csv.DictReader(f))
expect(len(summary) == len(policies), "missing policy rollup")
for total, by_stress in zip(summary, policies, strict=True):
    for field in ("policy", "household_bn", "net_fx_bn", "min_fx_bn", "wider_gaps"):
        expect(isclose(float(total[field]), float(by_stress[field]), abs_tol=1e-9), (field, total))
    expect((total["pass"] == "true") == (int(by_stress["cleared"]) == 1), total)
for row in frontier:
    policy = policies[int(row["policy"])]
    expect(policy["cleared"] == "1" and isclose(float(policy["low"]), float(row["worst_hdi"]))
           and isclose(float(policy["average"]), float(row["mean_hdi"])), row)
with TemporaryDirectory() as tmp:
    for index in dict.fromkeys((0, 2048, 991487, 1048575, int(frontier[0]["weakest_case"]), 991423)):
        folder = Path(tmp)/str(index)
        subprocess.run([*cmd, "replay", str(index), folder], check=True)
        score = json.loads((folder/"score.json").read_text())
        row, = query(f"select * from scenarios where id = {index}")
        for field in ("hdi", "net_fx_bn", "min_fx_bn", "completed_m", "health_years_m", "logistics_bn", "household_bn", "exports_bn", "deferred_capital_bn", "peak_arrears_bn"):
            expect(isclose(float(row[field]), score[field], abs_tol=1e-8), (index, field))
        with (folder/"settlement.csv").open() as f:
            months = list(csv.DictReader(f))
        expect(len(months) == 288 and isclose(min(float(m["closing_fx_m"]) for m in months)/1000,
               score["min_fx_bn"], abs_tol=1e-8), "monthly shortfall")
print(f"All {counts['n']} scenario IDs, {len(policies)} policies, {len(frontier)} frontier entries and detailed replays pass")
