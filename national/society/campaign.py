"""Run the matched campaign, retaining explicit failures and all settings."""

import argparse
import json
from time import perf_counter

from inputs.ensemble import batches
from inputs.transition import require
from society.anchors import FUTURES, ROOT, anchor
from society.archive import read, save, validate
from society.public import encode
from society.sampling import policies, run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument(
        "--count",
        type=int,
        default=384,
        help="designs per institution, including the centre",
    )
    p.add_argument("--output", type=type(ROOT), default=ROOT)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    require(
        args.count >= 2 and args.jobs >= 1, "positive workers and at least two designs"
    )
    start = perf_counter()
    anchors = list(batches(anchor, FUTURES, args.jobs))
    plans = policies(args.count)
    print("Matched national accounts ready", len(anchors), len(plans), flush=True)
    rows = run(plans, anchors, args.jobs)
    failures = validate(plans, rows)
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    archive = out / "results.parquet"
    if not args.check:
        (out / "designs.json").write_bytes(encode(plans))
        save(archive, rows)
    require(
        json.loads(encode(plans)) == json.loads((out / "designs.json").read_bytes()),
        "changed policies",
    )
    require(read(archive) == rows, "replay differs from archive")
    print(
        len(rows),
        "matched cases,",
        len(failures),
        "failed,",
        round(perf_counter() - start, 2),
        "s",
    )
    if failures:
        print(list(failures.items())[:8])


if __name__ == "__main__":
    main()
