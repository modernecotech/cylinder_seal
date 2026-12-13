"""Replay one design or compare a custom economy, using no optional packages."""

import argparse
import json
from pathlib import Path

from society.anchors import FUTURES, ROOT, anchor
from society.catalogue import load
from society.economy import simulate
from society.policy import PROFILES, resolve
from society.public import rounded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--profile", default="shared", choices=PROFILES)
    source.add_argument("--design", help="saved design ID, e.g. worker-134")
    parser.add_argument("--future", default="rapid", choices=FUTURES)
    parser.add_argument(
        "--change", type=json.loads, default={}, help="JSON policy overrides"
    )
    parser.add_argument(
        "--drivers", type=json.loads, default={}, help="JSON national paths and levels"
    )
    parser.add_argument("--catalogue", type=Path)
    parser.add_argument(
        "--trace", type=Path, help="write 25 annual ledgers and settings"
    )
    parser.add_argument(
        "--verify", action="store_true", help="compare with Parquet using DuckDB"
    )
    p = parser.parse_args()
    if p.verify and (not p.design or p.change or p.drivers or p.catalogue):
        parser.error("verification requires one archived design without overrides")
    settings = {}
    if p.design:
        plans = json.loads((ROOT / "designs.json").read_bytes())
        if p.design not in plans:
            parser.error("unknown design ID")
        p.profile, settings = plans[p.design]
    if not isinstance(p.change, dict) or not isinstance(p.drivers, dict):
        parser.error("expected JSON objects")
    try:
        choices = settings | p.change
        backdrop = anchor(p.future, p.drivers)
        years = simulate(
            backdrop, p.profile, choices, catalogue=load(p.catalogue), trace=True
        )
        row = rounded(
            {k: v for k, v in years[-1].items() if type(v) in (str, int, float)}
        )
        if p.verify:
            from society.archive import read

            expected = read(ROOT / "results.parquet", p.design, p.future)
            if expected != [row | {"status": "ok", "design": p.design, "error": ""}]:
                parser.error("replay differs from stored result")
        payload = {
            "profile": p.profile,
            "design": p.design,
            "policy": resolve(p.profile, choices),
            "drivers": FUTURES[p.future] | p.drivers,
            "rail_id": backdrop["rail_id"],
        }
        if p.trace:
            with p.trace.open("x") as out:
                json.dump(payload | {"years": years}, out, indent=2, allow_nan=False)
        print(json.dumps(payload | {"result": row}, indent=2, allow_nan=False))
    except (ValueError, ArithmeticError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
