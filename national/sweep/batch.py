"""Run the full national model locally. One task includes its own matched baseline."""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import fsum
from pathlib import Path

from comparison import compare
from experiments import unique, validate
from inputs.transition import RESIDUALS, require
from model import Data, simulate

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "design.json").read_bytes(), object_pairs_hook=unique)


def settings():
    axes = SPEC["axes"]
    for number, values in enumerate(product(*(a["levels"] for a in axes.values())), 1):
        yield number, dict(zip(axes, values, strict=True))


def one_cell(setting):
    """Keep only summaries after checking all monthly rows and the common annual envelope."""
    number, values = setting
    windows = {k: (*SPEC["axes"][k]["years"], v) for k, v in values.items()}
    d = Data()
    rows = []
    residuals = dict.fromkeys(RESIDUALS, 0)
    for name in SPEC["packages"]:
        try:
            result = simulate(d, name, SPEC["scenario"], windows=windows)
        except ValueError as e:
            raise ValueError(f"cell {number} {values}, {name}: {e}") from e
        years = result["annual"]
        require(len(result["monthly"]) == 300 and len(years) == 25, "incomplete horizon")
        require(all(r["ceiling"] == 1000 for r in years), "unequal authorisation")
        for k in residuals:
            residuals[k] = max(residuals[k], max(abs(m[k + "_residual"]) for m in result["monthly"]))
        if name == "Continuation":
            baseline = years
        row = compare(name, SPEC["scenario"], years, baseline)
        years_late = [y["year"] for y in years if y["arrears"] > 1e-6]
        rows.append(
            dict(
                cell=number,
                **values,
                **row,
                first_arrears_year=years_late[0] if years_late else None,
                years_in_arrears=len(years_late),
                closing_arrears_m=years[-1]["arrears"],
                closing_external_shortfall_m=years[-1]["external_gap"],
                minimum_essential_pct=100 * min(y["essential"] for y in years),
                years_jobs_above_baseline=sum(
                    y["employment"] > b["employment"] + 1e-6
                    for y, b in zip(years, baseline, strict=True)
                ),
                extra_closing_jobs=years[-1]["employment"] - baseline[-1]["employment"],
                extra_closing_income_per_person=years[-1]["income"] - baseline[-1]["income"],
                mean_ai_users=fsum(y["ai_users"] for y in years) / len(years),
                total_ai_cost_m=fsum(y["ai_cost"] for y in years),
                total_ai_net_profit_m=fsum(y["ai_net_profit"] for y in years),
            )
        )
        del result
    return rows, residuals


def run(out, workers):
    count = validate(Data(), SPEC)
    require(workers > 0, "choose a positive worker count")
    out.mkdir(parents=True, exist_ok=False)
    partial = out / "runs.partial"
    maxima = dict.fromkeys(RESIDUALS, 0)
    done = 0
    with partial.open("w", newline="") as f, ProcessPoolExecutor(max_workers=workers) as pool:
        for rows, errors in pool.map(one_cell, settings()):
            if not done:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
            writer.writerows(rows)
            for k, v in errors.items():
                maxima[k] = max(maxima[k], v)
            done += len(rows)
            if done % 320 == 0 or done == count:
                f.flush()
                print(f"{done}/{count} runs checked", flush=True)
    require(done == count, "incomplete design")
    (out / "residuals.json").write_text(json.dumps(maxima, indent=2, sort_keys=True) + "\n")
    partial.rename(out / "runs.csv")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--workers", type=int, default=4)
    opts = cli.parse_args()
    run(opts.directory, opts.workers)
