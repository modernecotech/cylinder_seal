"""Run 129 settings. Save independent checked settings to allow interrupted runs to resume."""

import argparse
import csv
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
from math import fsum
from pathlib import Path

from inputs.transition import RESIDUALS, require
from model import HERE, Data
from renewal.batch import conditions
from run import digest, inputs
from synergy import MODE, ROOT, configure, policies
from upkeep import run
from upkeep.batch import measure_run


def provenance():
    files = [ROOT / "__init__.py", ROOT / "batch.py"]
    for folder in ("upkeep", "renewal", "sweep"):
        files.extend(HERE / folder / k for k in ("__init__.py", "batch.py", "design.json"))
    return inputs() | {str(p.relative_to(HERE)): digest(p) for p in files}


def evaluate(base, setting, name, cap, link, baseline):
    data = configure(base, name, link)
    mode = MODE if cap else "standard"
    x = run(data, setting[1], name, cap, mode)
    row, errors, baseline = measure_run(data, setting, name, cap, mode, baseline, x)
    annual = x["annual"]
    port = Counter()
    for r in x["applications"]:
        port[r["year"]] += r["port"]
    for r in x["firms"]:
        port[r["year"]] += r.get("visit_parts", 0)
    # The port addition is lagged. Throughput in 2051 cannot fund a 2051 import.
    hub = data.p["extensions"]["hub_share"]
    row.update(
        freight_link=int(link),
        hub_share=hub,
        additional_room_t=hub * fsum(y["freight_handled_t"] for y in annual[:-1]),
        port_used_t=fsum(port.values()),
        port_limited_bids=sum(a["limit"] == "port" for a in x["applications"]),
        extra_ai_user_years=fsum(
            y["ai_users"] - b["ai_users"] for y, b in zip(annual, baseline, strict=True)
        ),
        extra_access_low_pp=100 * (row["lowest_service_access"] - min(b["access"] for b in baseline)),
        food_saved_t=fsum(y["food_saved"] for y in annual),
        comfortable_m2_hours=fsum(y["usable_hours_m2"] for y in annual),
    )
    return row, errors, baseline


def one(setting):
    data = Data()
    rows = []
    maxima = dict.fromkeys(RESIDUALS, 0)
    baseline = None
    for name, cap, link in policies():
        try:
            r, errors, baseline = evaluate(data, setting, name, cap, link, baseline)
        except Exception as e:
            raise ValueError((setting[0], name, cap, link)) from e
        rows.append(r)
        for k, v in errors.items():
            maxima[k] = max(maxima[k], v)
    return rows, maxima


def save_cell(out, setting):
    rows, errors = one(setting)
    target = out / f"{setting[0]}.json"
    part = target.with_suffix(".partial")
    part.write_text(json.dumps([rows, errors], allow_nan=False))
    part.replace(target)
    return setting[0]


def build(out, workers, resume):
    require(workers > 0, "positive worker count required")
    settings = list(conditions())
    fingerprint = provenance_hash()
    cache = out / ".settings"
    if resume:
        require((cache / "version").read_text() == fingerprint, "different model or design")
        require(not (out / "runs.csv").exists(), "completed run")
    else:
        out.mkdir(parents=True, exist_ok=False)
        cache.mkdir()
        (cache / "version").write_text(fingerprint)
    todo = [s for s in settings if not (cache / f"{s[0]}.json").exists()]
    n = len(settings) - len(todo)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for job in as_completed([pool.submit(save_cell, cache, s) for s in todo]):
            job.result()
            n += 1
            if n % 4 == 0 or n in (1, len(settings)):
                print(n, "settings", 100 * n, "runs", flush=True)
    require(provenance_hash() == fingerprint, "inputs changed during run")
    maxima = dict.fromkeys(RESIDUALS, 0)
    with (out / "runs.partial").open("w", newline="") as f:
        for cell, values in settings:
            rows, errors = json.loads((cache / f"{cell}.json").read_bytes())
            require(set(errors) == set(maxima), "missing balance")
            for k, v in errors.items():
                require(0 <= v < 1e-5, "balance failure")
                maxima[k] = max(maxima[k], v)
            if cell == 0:
                table = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
                table.writeheader()
            for row, (package, limit, link) in zip(rows, policies(), strict=True):
                require(
                    (row["cell"], row["package"], row["limit_m"], row["freight_link"])
                    == (cell, package, limit, link)
                    and all(row[k] == v for k, v in values.items()),
                    "misaligned setting",
                )
                table.writerow(row)
    (out / "residuals.json").write_text(json.dumps(maxima, sort_keys=True, indent=2) + "\n")
    (out / "runs.partial").rename(out / "runs.csv")


def provenance_hash():
    return sha256(json.dumps(provenance(), sort_keys=True).encode()).hexdigest()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--workers", type=int, default=4)
    cli.add_argument("--resume", action="store_true")
    args = cli.parse_args()
    build(args.directory, args.workers, args.resume)
