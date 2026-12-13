"""Bind historical model inputs, specialist modules, policies and simulated records."""

import argparse
import json
from hashlib import sha256
from inputs.transition import require
from run import digest
from society.archive import fingerprint, read
from transition.config import ROOT, FUTURES
from transition.campaign import designs, RESULT, compare
from transition.pin import SOURCES, supplier_path
from transition import timing


def sources():
    files = json.loads((ROOT.parent / "adaptive/receipt.json").read_bytes())[
        "sources"
    ].copy()
    for k, v in files.items():
        require(digest(ROOT.parent / k) == v, "inherited source changed " + k)
    for file in [
        *sorted(ROOT.glob("*.py")),
        *(
            ROOT / x
            for x in ("template.html", "settings.json", "tasks.json", "pinned.json")
        ),
    ]:
        files["transition/" + file.name] = digest(file)
    pins = json.loads((ROOT / "pinned.json").read_bytes())
    require(pins.keys() == SOURCES.keys(), "missing supplier")
    for k, record in pins.items():
        require(
            record["source"] == SOURCES[k] and len(record["revision"]) == 40,
            "invalid pin",
        )
        if k == "../inputs/rail.json":
            expected = json.loads((ROOT / k).read_bytes())["source_sha256"]
        else:
            file = supplier_path(k)
            expected = digest(file)
            files[str(file.relative_to(ROOT.parent))] = expected
        require(record["sha256"] == expected, "supplier mismatch " + k)
    return files


def source_hash():
    return sha256(json.dumps(sources(), sort_keys=True).encode()).hexdigest()


def receipt():
    records = read(RESULT)
    table = compare(records)
    timing_rows = read(timing.RESULT)
    policies = timing.compare(timing_rows)
    outputs = (
        "schedules.json",
        "power.csv",
        "continuity.csv",
        "continuity.parquet",
        "comparison.csv",
        "results.parquet",
        "public.json",
        "index.html",
        "controls.csv",
        "output/pdf/iraq-work-and-ownership.pdf",
    )
    pins = json.loads((ROOT / "pinned.json").read_bytes())
    return dict(
        contract="iraq.work_and_ownership/2",
        continuity=dict(
            cases=len(timing_rows),
            designs=len(policies),
            row_sha256=fingerprint(timing_rows),
            failed=sum(r["status"] != "ok" for r in timing_rows),
        ),
        sources=sources(),
        source_sha256=source_hash(),
        versions={v["source"].split("/")[0]: v["revision"] for v in pins.values()},
        outputs={k: digest(ROOT / k) for k in outputs},
        row_sha256=fingerprint(records),
        designs=len(designs()),
        futures=list(FUTURES),
        cases=len(records),
        failed=sum(r["status"] != "ok" for r in records),
        frontier=sum(r["frontier"] for r in table),
        seed=None,
        language="en",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    target = ROOT / "receipt.json"
    payload = receipt()
    if parser.parse_args().check:
        require(
            json.loads(target.read_bytes()) == payload,
            "stale work and ownership record",
        )
    else:
        target.write_text(json.dumps(payload, indent=2) + "\n")
