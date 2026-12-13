"""Compatibility imports for the published coupled study."""

import argparse
import json
from pathlib import Path

from engine.contracts.base import CASES, FUTURES, common, make, settings
from engine.contracts.simulation import inheritance as inheritance, simulate
from inputs.transition import require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--case", choices=CASES, default="linked")
    group.add_argument("--design")
    parser.add_argument("--future", choices=FUTURES, default="central")
    parser.add_argument("--area", default="Baghdad")
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--change", type=json.loads, default={})
    parser.add_argument("--drivers", type=json.loads, default={})
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not isinstance(args.change, dict) or not isinstance(args.drivers, dict):
        parser.error("please supply JSON objects")
    if args.verify and (not args.design or args.change or args.drivers):
        parser.error("verify requires an archived design with unchanged assumptions")
    try:
        env = make(args.future, args.drivers) if args.drivers else common(args.future)
        if args.area not in {r["id"] for r in env.locations}:
            parser.error("area missing from register")
        if args.design:
            from coupled.search import designs, summary, verify

            require(args.design in designs(), "unknown design ID")
            p = settings("linked", designs()[args.design] | args.change)
        else:
            p = settings(args.case, args.change)
        result = simulate(env, p, trace=True)
        if args.verify:
            verify(summary(args.design, result))
        result.update(
            case=args.design or args.case, drivers=FUTURES[args.future] | args.drivers
        )
        if args.trace:
            with args.trace.open("x") as f:
                json.dump(result, f, allow_nan=False)
        print(
            json.dumps(
                {
                    "assumptions": p,
                    "year": 2051,
                    "local": next(
                        r
                        for r in result["areas"]
                        if r["area"] == args.area and r["year"] == 2051
                    ),
                    "national": result["annual"][-1],
                    "verified": args.verify,
                },
                indent=2,
                allow_nan=False,
            )
        )
    except (ValueError, OSError) as e:
        parser.error(str(e))
