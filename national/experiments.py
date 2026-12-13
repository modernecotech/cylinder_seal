"""Run deterministic counterfactuals with independent paths and crossed factor levels."""

import argparse
import csv
import json
from copy import copy
from itertools import combinations, product
from math import fsum, isclose, prod
from pathlib import Path

import drivers
from comparison import compare
from inputs.transition import require
from model import Data, simulate

METRICS = (
    "extra_job_years",
    "extra_bill_relief_m",
    "extra_imports_m",
    "extra_water_mm3",
    "mean_reliability_pct",
    "peak_water_shortfall_mm3",
    "closing_debt_m",
    "peak_arrears_m",
    "peak_unmet_household_m",
    "contract_m",
    "unreplaced_m",
    "additional_participant_years",
    "milk_saved_t",
    "road_base_t",
    "freight_handled_t",
)


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "duplicate JSON key")
    return result


def validate(d, spec):
    require(
        isinstance(spec, dict)
        and {"scenario", "packages"}
        <= spec.keys()
        <= {"scenario", "packages", "axes", "mixes", "paths"},
        "invalid experiment fields",
    )
    require(
        isinstance(spec["scenario"], str) and spec["scenario"] in d.p["scenarios"],
        "unknown scenario",
    )
    mixes = spec.get("mixes", {})
    packages = spec["packages"]
    require(
        isinstance(mixes, dict)
        and isinstance(packages, list)
        and all(isinstance(k, str) for k in packages)
        and len(packages) >= 2
        and packages[0] == "Continuation"
        and len(set(packages)) == len(packages)
        and mixes.keys() <= set(packages) <= d.p["packages"].keys() | mixes.keys(),
        "choose Continuation first and distinct known packages",
    )
    for name, weights in mixes.items():
        require(
            name not in d.p["packages"]
            and 0 < len(name) <= 64
            and name[0].isalpha()
            and all(ch.isalnum() or ch in " &-_" for ch in name),
            "invalid or duplicate mix name",
        )
        require(
            isinstance(weights, dict)
            and weights.keys() <= d.industries.keys()
            and all(type(x) in (float, int) and 0 < x <= 1 for x in weights.values())
            and isclose(fsum(weights.values()), 1, rel_tol=0, abs_tol=1e-12),
            f"invalid weights for {name}",
        )
    paths, axes = spec.get("paths", {}), spec.get("axes", {})
    drivers.schedule(d, paths)
    require(isinstance(axes, dict) and axes.keys().isdisjoint(paths), "axis also in paths")
    for key, axis in axes.items():
        require(isinstance(axis, dict) and set(axis) == {"years", "levels"}, "invalid axis")
        years, levels = axis["years"], axis["levels"]
        require(
            isinstance(years, list)
            and len(years) == 2
            and all(type(y) is int for y in years)
            and years[0] <= years[1],
            "invalid window",
        )
        require(isinstance(levels, list) and len(levels) >= 1, "missing levels")
        for level in levels:
            drivers.schedule(d, {key: [[year, level] for year in sorted(set(years))]})
        require(levels == sorted(set(levels)), "levels must increase")
    return prod(len(v["levels"]) for v in axes.values()) * len(packages)


def contrasts(rows, axes, packages):
    """Average endpoint changes over all matched settings of the remaining variables."""
    varying = [k for k in axes if len(axes[k]["levels"]) > 1]
    for package in packages:
        group = [r for r in rows if r["package"] == package]
        for n in (1, 2):
            for pair in combinations(varying, n):
                others = [k for k in axes if k not in pair]
                matches = {}
                for r in group:
                    setting = tuple(r[k] for k in others)
                    coords = tuple(r[k] for k in pair)
                    cell = matches.setdefault(setting, {})
                    require(coords not in cell, "duplicate design cell")
                    cell[coords] = r
                require(
                    len(matches) == prod(len(axes[k]["levels"]) for k in others), "missing settings"
                )
                low, high = zip(
                    *[(axes[k]["levels"][0], axes[k]["levels"][-1]) for k in pair], strict=True
                )
                changes = []
                for cell in matches.values():
                    require(
                        len(cell) == prod(len(axes[k]["levels"]) for k in pair),
                        "incomplete factorial",
                    )
                    diff = {}
                    for metric in METRICS:
                        value = (
                            cell[high][metric] - cell[low][metric]
                            if n == 1
                            else (
                                (cell[high][metric] - cell[low[0], high[1]][metric])
                                - (cell[high[0], low[1]][metric] - cell[low][metric])
                            )
                        )
                        diff[metric] = value
                    changes.append(diff)
                yield dict(
                    package=package,
                    driver=pair[0],
                    interaction_with=pair[1] if n == 2 else "",
                    matched_sets=len(changes),
                    **{m: fsum(r[m] for r in changes) / len(changes) for m in METRICS},
                )


def experiment(base, spec, *, annual=None):
    expected = validate(base, spec)
    d = copy(base)
    mixes = {name: dict(sorted(weights.items())) for name, weights in spec.get("mixes", {}).items()}
    d.p = base.p | {"packages": base.p["packages"] | mixes}
    axes, packages = spec.get("axes", {}), spec["packages"]
    rows = []
    for ix, values in enumerate(product(*(a["levels"] for a in axes.values())), 1):
        cell = dict(zip(axes, values, strict=True))
        windows = {k: (*axes[k]["years"], v) for k, v in cell.items()}
        for package in packages:
            try:
                years = simulate(
                    d, package, spec["scenario"], paths=spec.get("paths"), windows=windows
                )["annual"]
            except ValueError as e:
                raise ValueError(f"{package}, cell {ix} {cell}: {e}") from e
            if package == "Continuation":
                baseline = years
            result = compare(package, spec["scenario"], years, baseline)
            require(
                all(y["ceiling"] == b["ceiling"] for y, b in zip(years, baseline, strict=True)),
                "unequal budgets",
            )
            rows.append(dict(cell=ix, **cell, **result))
            if annual is not None:
                annual.extend({"cell": ix, **y} for y in years)
    require(len(rows) == expected, "incomplete grid")
    return rows, list(contrasts(rows, axes, packages))


def custom(source, out):
    spec = json.loads(source.read_bytes(), object_pairs_hook=unique)
    d = Data()
    validate(d, spec)
    require(
        not out.exists() or (out.is_dir() and not any(out.iterdir())),
        "choose an empty output directory",
    )
    annual = []
    cells, effects = experiment(d, spec, annual=annual)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in [("cells", cells), ("effects", effects), ("annual", annual)]:
        if rows:
            with (out / (name + ".csv")).open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    (out / "experiment.json").write_text(json.dumps(spec, indent=2, allow_nan=False) + "\n")
    guidance = drivers.outside_guidance(d, spec.get("paths", {}))
    for key, axis in spec.get("axes", {}).items():
        levels = [[axis["years"][0], x] for x in axis["levels"]]
        warning = drivers.outside_guidance(d, {key: levels}).get(key)
        if warning:
            guidance[key] = {
                "suggested": warning["suggested"],
                "years": axis["years"],
                "levels": [value for _, value in warning["knots"]],
            }
    if guidance:
        (out / "outside-guidance.json").write_text(
            json.dumps(guidance, indent=2, allow_nan=False) + "\n"
        )
        print("Outside suggested levels (see outside-guidance.json):", ", ".join(guidance))
    print(f"{len(cells)} runs, {len(effects)} contrasts, {len(annual)} annual summaries")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("spec", type=Path)
    cli.add_argument("directory", type=Path)
    args = cli.parse_args()
    custom(args.spec, args.directory)
