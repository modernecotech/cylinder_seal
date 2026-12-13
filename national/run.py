"""Build a portable comparison from traceable inputs with the Python standard library."""

import argparse
import csv
import hashlib
import json
import statistics
from contextlib import ExitStack
from math import isfinite
from pathlib import Path

import experiments
import fiscal
import sync_inputs
from baseline import opening
from comparison import compare
from inputs.physical import catalogue
from inputs.transition import CONTRACT, RESIDUALS, check_shortage, require
from model import HERE, Data, read_json, simulate


def historical(d):
    a = d.a["replay"]
    rows = []

    def compare(name, estimate, observed, unit):
        rows.append(
            {
                "comparison": name,
                "estimate": estimate,
                "observed": observed,
                "error": estimate - observed,
                "unit": unit,
            }
        )

    compare(
        "2023 budget held to 2024",
        a["expense_2023_iqd_trillion"] - a["revenue_2023_iqd_trillion"],
        a["deficit_2024_iqd_trillion"],
        "IQD trillion deficit",
    )
    compare(
        "2021 LFS held to 2024 household survey",
        a["unemployment_2021"] * 100,
        d.a["household"]["unemployment"] * 100,
        "% unemployed",
    )
    stations = read_json("stations")["values"]
    for month in range(1, 13):
        key = f"2025{month:02}"
        observed = [x["tmean_c"] for x in stations if x["date"].replace("-", "").startswith(key)]
        compare(
            "Seasonal persistence " + key,
            statistics.mean(d.weather[str(y) + key[4:]] for y in (2023, 2024)),
            d.weather[key],
            "C",
        )
        if len(observed) >= 15:
            compare("Grid vs station " + key, d.weather[key], statistics.mean(observed), "C")
    return rows


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    return {
        str(f.relative_to(HERE)): digest(f)
        for f in sorted(
            [
                *HERE.glob("*.py"),
                *(HERE / "engine").glob("*.py"),
                HERE / "workbench.html",
                *(HERE / "inputs").glob("*"),
            ]
        )
        if f.is_file()
    }


def check_release(out):
    sync_inputs.verify()
    m = json.loads((out / "receipt.json").read_text())
    p = read_json("policy")
    runs = len(p["packages"]) * len(p["scenarios"])
    design = read_json("design")
    k = len(design["axes"])
    years = p["years"]
    require(m["years"] == years, "horizon drift")
    for table, expected in {
        "diagnostic": 2,
        "comparison": runs,
        "cells": experiments.validate(Data(), design),
        "effects": len(design["packages"]) * k * (k + 1) // 2,
        "fiscal-history": 24,
        "fiscal-checks": 14,
        "liquidity": runs * years * len(fiscal.CALENDARS),
        "payment-timing": runs * years * 12 * len(fiscal.CALENDARS),
        "annual": runs * years,
        "monthly": runs * years * 12,
        "regions": runs * years * len(read_json("map")),
    }.items():
        require(m["counts"][table] == expected, f"{table} count drift")
    errors = m["max_abs_residual"]
    require(
        set(errors) == set(RESIDUALS) and all(isfinite(v) and 0 <= v < 1e-5 for v in errors.values()),
        "invalid balance record",
    )
    require(
        set(m["outputs"]) == {name + ".csv" for name in m["counts"]} | {"index.html"},
        "incomplete study outputs",
    )
    require(m["contract"] == CONTRACT and m["inputs"] == inputs(), "source drift")
    require(
        m["outputs"]
        == {p.name: digest(p) for p in out.iterdir() if p.is_file() and p.name != "receipt.json"},
        "output drift",
    )


def compact(x):
    return round(x, 6) if isinstance(x, float) else x


def build(out, d):
    sync_inputs.verify()
    out.mkdir(exist_ok=True, parents=True)
    require(not any(out.iterdir()), "choose an empty output directory")
    p = d.p
    cooling, storage = catalogue(d.t)
    # A successful build must also reproduce the adverse response, independent of
    # the workbench's editable package ordering.
    reference = Data()
    reference.t["grid_loss"] = 0.25
    normal = simulate(reference, "Mixed", "Central")["annual"][0]
    shock = simulate(reference, "Mixed", "Central", {"loss": 0.95})["annual"][0]
    check_shortage(normal, shock)
    history = d.fiscal_history
    weights = fiscal.calendars(history)
    bundle = {
        "policy": p,
        "design": read_json("design"),
        "rail": d.rail,
        "sources": d.sources,
        "anchors": d.a,
        "profiles": d.industries,
        "areas": d.areas,
        "climate": d.climate,
        "paths": read_json("map"),
        "storage": storage,
        "checks": historical(d),
        "fiscalHistory": history,
        "receiptFactor": d.receipt_factor,
        "fiscalChecks": fiscal.backtest(history, d.a["cbi_report"]),
        "opening": opening(d),
        "comparisons": [],
        "runs": {},
        "columns": {},
    }
    maxima = {k: 0 for k in RESIDUALS}
    names = ["annual", "firms", "regions", "households", "applications", "liquidity", "tasks"]
    writers = {}
    counts = {}
    with ExitStack() as stack:

        def write(name, rows):
            if not rows:
                return
            if name not in writers:
                file = stack.enter_context((out / (name + ".csv")).open("w", newline=""))
                fields = list(dict.fromkeys(k for r in rows for k in r))
                writers[name] = csv.DictWriter(file, fields, lineterminator="\n")
                writers[name].writeheader()
                counts[name] = 0
            counts[name] += len(rows)
            writers[name].writerows(rows)

        write(
            "diagnostic",
            [
                dict(status="simulated", grid_loss=loss, **row)
                for loss, row in ((reference.t["grid_loss"], normal), (0.95, shock))
            ],
        )
        write("baseline", bundle["opening"])
        write("historical", bundle["checks"])
        write("fiscal-history", bundle["fiscalHistory"])
        write("fiscal-checks", bundle["fiscalChecks"])
        write("cooling", cooling)
        write("storage", storage)
        for scenario in p["scenarios"]:
            block = bundle["runs"][scenario] = {}
            baseline = None
            for package in p["packages"]:
                run = simulate(d, package, scenario)
                run["liquidity"], timings = fiscal.liquidity(
                    run, d.g["investment"], p["cash_buffer_m"], weights
                )
                write("payment-timing", timings)
                if package == "Continuation":
                    baseline = run["annual"]
                require(baseline is not None, "first package must be Continuation")
                pair = compare(package, scenario, run["annual"], baseline)
                write("comparison", [pair])
                bundle["comparisons"].append(pair)
                block[package] = {}
                for m in run["monthly"]:
                    for k, previous in maxima.items():
                        maxima[k] = max(previous, abs(m[k + "_residual"]))
                for name, rows in run.items():
                    # No missing sector fields. Counter values default to zero for unused flows.
                    if name == "firms":
                        for row in rows:
                            for k in (
                                "visitor_exports",
                                "visitor_nights",
                                "cultural_visits",
                                "commission",
                                "food_saved_t",
                                "places",
                                "reuse",
                                "leaks",
                                "denied_visits",
                                "peak_visits",
                            ):
                                row.setdefault(k, 0)
                    write(name, rows)
                    if name in names and rows:
                        columns = bundle["columns"].setdefault(
                            name, [k for k in rows[0] if k not in ("package", "scenario")]
                        )
                        block[package][name] = [[compact(r[k]) for k in columns] for r in rows]
        cells, effects = experiments.experiment(d, bundle["design"])
        write("cells", cells)
        write("effects", effects)
        bundle.update(cells=cells, effects=effects)
    # JSON is inert data. Escape '<' so editable labels cannot end the script element.
    payload = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    (out / "index.html").write_text(
        (HERE / "workbench.html").read_text().replace("@@BUNDLE@@", payload)
    )
    receipt = {
        "contract": CONTRACT,
        "years": p["years"],
        "counts": counts,
        "max_abs_residual": maxima,
        "inputs": inputs(),
        "outputs": {f.name: digest(f) for f in sorted(out.iterdir())},
    }
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    check_release(out)
    print(counts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--verify", action="store_true")
    opts = cli.parse_args()
    if opts.verify:
        check_release(opts.directory)
    else:
        build(opts.directory, Data())
