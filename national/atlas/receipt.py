"""Bind all design keys, releases and result tables to one inspectable model version."""

import argparse
import csv
import json
from hashlib import sha256

from atlas.campaign import ARCHIVE, validate
from atlas.design import book
from atlas.register import ROOT
from inputs.transition import require
from run import digest
from society.anchors import FUTURES
from society.archive import fingerprint, read
from society.receipt import hashes
from society.sampling import SEED

OUTPUTS = (
    "inventory.csv",
    "public.json",
    "index.html",
    "results.parquet",
    "comparison.csv",
    "experiments.csv",
    "output/pdf/iraq-atlas.pdf",
)


def receipt():
    parent = hashes()
    files = parent["sources"]
    for source in sorted((ROOT.parent / "engine/geography").glob("*.py")):
        files[str(source.relative_to(ROOT.parent))] = digest(source)
    files["society/designs.json"] = parent["outputs"]["designs.json"]
    for file in sorted(ROOT.iterdir()):
        if file.suffix in (
            ".py",
            ".csv",
            ".json",
            ".html",
            ".txt",
        ) and file.name not in (*OUTPUTS, "receipt.json"):
            files["atlas/" + file.name] = digest(file)
    rows = read(ARCHIVE)
    failures = validate(rows)
    with (ROOT / "comparison.csv").open(encoding="utf-8") as stream:
        frontier = sum(int(row["frontier"]) for row in csv.DictReader(stream))
    return {
        "contract": "iraq.atlas/1",
        "source_sha256": sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
        "sources": files,
        "versions": parent["versions"],
        "outputs": {key: digest(ROOT / key) for key in OUTPUTS},
        "sampling_seed": SEED,
        "run_seed": None,
        "designs": len(book()),
        "futures": list(FUTURES),
        "cases": len(rows),
        "failed": len(failures),
        "frontier": frontier,
        "row_sha256": fingerprint(rows),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    path = ROOT / "receipt.json"
    if parser.parse_args().check:
        require(
            receipt() == json.loads(path.read_bytes()),
            "stale atlas inputs, results or reader",
        )
    else:
        path.write_text(json.dumps(receipt(), indent=2) + "\n", encoding="utf-8")
