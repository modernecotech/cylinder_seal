"""Generate the small, reviewable subset of national results tracked in git."""

import argparse
import csv
import json
from collections import Counter
from math import fsum
from pathlib import Path

from inputs.transition import require
from model import HERE, read_json
from run import check_release


def overview(rows, effects, packages):
    text = [
        "# Iraq · simulated national comparisons",
        "",
        "These are the original ten-package experiments. The [national study guide](../README.md) connects them to the later [stress](../sweep/), [renewal](../renewal/), [maintenance](../upkeep/) and [combined portfolio](../synergy/) studies. Each study defines its own comparisons and reuses some controls.",
        "",
        "All ten packages use the same $1bn annual ceiling within existing capital spending for 2027–51. Amounts are undiscounted constant model USD. These are conditional simulations. No probability, financing commitment or forecast is implied.",
        "",
        "- [Named scenarios](comparison.csv) cover ten packages under each of 21 sets of conditions.",
        "- [Crossed conditions](cells.csv) use Renewal first and vary oil revenue and sales, water supply, network losses, cooling demand and programme port access independently. Every cell has its own Continuation run.",
        "- [Effects](effects.csv) give endpoint differences for every factor and pair. See the [design](../inputs/design.json), [units and interpretation](../EXPERIMENTS.md), [sources](../inputs/sources.json) and [methods](../METHODS.md).",
        "",
        "## How far can results move?",
        "",
        "Each range is the minimum to maximum across 32 settings. Job-years and household bill relief are changes from the matching Continuation run. Negative relief means households pay more. The endpoints in different columns may occur under different conditions. Unreplaced capital excludes missing provisions on assets still in use.",
        "",
        "| Programme | Extra job-years | Bill relief $m | Unreplaced $m | Mean demand served | Cases passing all screens |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in packages:
        part = [r for r in rows if r["package"] == name]
        cells = [name]
        for k, digits in [
            ("extra_job_years", 0),
            ("extra_bill_relief_m", 1),
            ("unreplaced_m", 1),
            ("mean_reliability_pct", 1),
        ]:
            v = [float(r[k]) for r in part]
            unit = "%" if k.endswith("_pct") else ""
            cells.append(" to ".join(f"{x:z,.{digits}f}{unit}" for x in (min(v), max(v))))
        cells.append(str(sum(r["outcome"] == "no breach in tested flows" for r in part)))
        text.append("| " + " | ".join(cells) + " |")
    counts = Counter(r["outcome"] for r in rows)
    text.extend(
        [
            "",
            "The screen reports one issue per run in severity order. Check the other funding columns even when a higher priority issue is reported.",
            "",
        ]
    )
    for name, n in counts.items():
        text.append(f"- {name.capitalize()} in {n} runs")
    text.extend(
        [
            "",
            "## What matters for Mixed?",
            "",
            "Rows with a single driver measure the average change from its lower to higher level. Rows with two measure how much the first effect changes when the second driver rises. Each comparison holds the other conditions fixed before averaging. Electricity is the annual share served averaged over 25 years, expressed here as a change in percentage points.",
            "",
            "| Driver | Second driver | Matched sets | Extra job-years | Bill relief $m | Electricity pp | Unreplaced $m |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for r in effects:
        if r["package"] == "Mixed":
            row = [r["driver"], r["interaction_with"] or "—", r["matched_sets"]]
            row.extend(
                f"{float(r[k]):+,.2f}"
                for k in (
                    "extra_job_years",
                    "extra_bill_relief_m",
                    "mean_reliability_pct",
                    "unreplaced_m",
                )
            )
            text.append("| " + " | ".join(row) + " |")
    text.extend(
        [
            "",
            "Run `python3 -B publish.py results --check` from the national directory after rebuilding with Python 3.13. CI compares these tables byte for byte. [Hashes](hashes.json) cover the numerical outputs and their versioned inputs.",
            "",
        ]
    )
    return "\n".join(text).encode()


def audit(rows, effects, spec):
    """Recompute each contrast as a signed sum over the published two-level grid."""
    axes = spec["axes"]
    require(all(len(a["levels"]) == 2 for a in axes.values()), "expected two-level reference design")
    for name in spec["packages"]:
        group = [r for r in rows if r["package"] == name]
        settings = set()
        for r in group:
            values = tuple(float(r[k]) for k in axes)
            require(
                all(v in a["levels"] for v, a in zip(values, axes.values(), strict=True)),
                "invalid level",
            )
            settings.add(values)
            for total, parts in [
                ("authorization_m", ["capital_m", "contract_m", "existing_m", "other_transition_m"]),
                ("renewal_due_m", ["renewal_from_funds_m", "renewal_from_budget_m", "unreplaced_m"]),
                ("sorted_debris_t", ["road_base_t", "rejects_t"]),
            ]:
                require(
                    abs(float(r[total]) - fsum(float(r[k]) for k in parts)) < 1e-5, f"{total} imbalance"
                )
        require(len(group) == len(settings) == 2 ** len(axes), "incomplete crossed conditions")
        for e in effects:
            if e["package"] != name:
                continue
            keys = [e["driver"]] + ([e["interaction_with"]] if e["interaction_with"] else [])
            size = 2 ** (len(axes) - len(keys))
            require(int(e["matched_sets"]) == size, "wrong number of matched settings")
            signs = [(-1) ** sum(float(r[k]) == axes[k]["levels"][0] for k in keys) for r in group]
            for key in e.keys() - {"driver", "interaction_with", "package", "matched_sets"}:
                value = fsum(sign * float(r[key]) for r, sign in zip(group, signs, strict=True)) / size
                require(abs(value - float(e[key])) < 1e-6, f"incorrect {name} {keys} effect on {key}")


def publish(out, check):
    check_release(out)
    target = HERE / "published"
    data = {
        name + ".csv": (out / (name + ".csv")).read_bytes()
        for name in ("comparison", "cells", "effects")
    }
    receipt = json.loads((out / "receipt.json").read_bytes())
    hashes = {"inputs": receipt["inputs"], "tables": {key: receipt["outputs"][key] for key in data}}
    data["hashes.json"] = (json.dumps(hashes, indent=2, sort_keys=True) + "\n").encode()
    with (out / "cells.csv").open() as r, (out / "effects.csv").open() as e:
        rows, effects, spec = list(csv.DictReader(r)), list(csv.DictReader(e)), read_json("design")
        audit(rows, effects, spec)
        data["README.md"] = overview(rows, effects, spec["packages"])
    if check:
        for key, content in data.items():
            require(
                (target / key).read_bytes() == content, f"published {key} differs from rebuilt result"
            )
    else:
        target.mkdir(exist_ok=True)
        for key, content in data.items():
            (target / key).write_bytes(content)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    publish(args.directory, args.check)
