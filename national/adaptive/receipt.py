"""Bind all design keys, releases and result tables to one inspectable model version."""

import argparse
import csv
import json
from hashlib import sha256

from adaptive.scenarios import FUTURES, ROOT
from adaptive.search import OUTPUT, designs, validate
from inputs.transition import require
from run import digest
from society.archive import fingerprint, read

OUTPUTS = (
    "named.csv",
    "provision.csv",
    "controls.csv",
    "public.json",
    "index.html",
    "results.parquet",
    "comparison.csv",
    "output/pdf/iraq-adaptive.pdf",
)


def receipt():
    parent = json.loads((ROOT.parent / "coupled/receipt.json").read_bytes())
    files = parent["sources"].copy()
    for key, expected in files.items():
        require(digest(ROOT.parent / key) == expected, "changed inherited input " + key)
    files["engine/technology/tasks.json"] = digest(ROOT.parent / "engine/technology/tasks.json")
    for source in sorted((ROOT.parent / "engine/technology").glob("*.py")):
        files[str(source.relative_to(ROOT.parent))] = digest(source)
    for p in [
        *sorted(ROOT.glob("*.py")),
        *(
            ROOT / k
            for k in (
                "template.html",
                "worlds.json",
                "plans.json",
                "routes.json",
                "energy.json",
            )
        ),
    ]:
        files["adaptive/" + p.name] = digest(p)
    rows = read(OUTPUT)
    failures = validate(rows)
    with (ROOT / "comparison.csv").open(encoding="utf-8") as stream:
        frontier = sum(int(row["frontier"]) for row in csv.DictReader(stream))
    return {
        "contract": "iraq.adaptive/1",
        "source_sha256": sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
        "sources": files,
        "versions": parent["versions"],
        "outputs": {key: digest(ROOT / key) for key in OUTPUTS},
        "sampling_seed": None,
        "run_seed": None,
        "designs": len(designs()),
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
            "stale adaptive inputs, results or reader",
        )
    else:
        path.write_text(json.dumps(receipt(), indent=2) + "\n", encoding="utf-8")
