"""Run one Iraqi pathway. The same trace contains the proposals and the settled ledger."""

import argparse
import json
from pathlib import Path

from adaptive.integration import simulate
from adaptive.scenarios import FUTURES, PROFILES, common, environment, policy
from adaptive.search import designs, summary, verify
from inputs.transition import require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--plan", choices=PROFILES, default="adaptive")
    selection.add_argument("--design")
    parser.add_argument("--future", choices=FUTURES, default="embargo")
    parser.add_argument(
        "--events",
        type=json.loads,
        default={},
        help="event-year objects merged into world observations, no interpolation",
    )
    parser.add_argument(
        "--change", type=json.loads, default={}, help="policy overrides"
    )
    parser.add_argument(
        "--trace",
        type=Path,
        help="new JSON file with every year, month, area, group, trial and bid",
    )
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--year", type=int, choices=range(2027, 2052), default=2051)
    args = parser.parse_args()
    if not isinstance(args.change, dict) or not isinstance(args.events, dict):
        parser.error("use JSON objects")
    if args.verify and (not args.design or args.change or args.events):
        parser.error("verify requires an archived design with unchanged inputs")
    try:
        if args.design:
            book = designs()
            require(args.design in book, "unknown design")
            p = policy("adaptive", book[args.design] | args.change)
        else:
            p = policy(args.plan, args.change)
        env = (
            environment(args.future, args.events)
            if args.events
            else common(args.future)
        )
        run = simulate(env, p, trace=True)
        key = args.design or args.plan
        run.update(plan=key, events=args.events)
        row = summary(key, run)
        if args.verify:
            verify(row)
        if args.trace:
            with args.trace.open("x", encoding="utf-8") as f:
                json.dump(run, f, allow_nan=False, ensure_ascii=False)
        year = run["annual"][args.year - 2027]
        print(
            json.dumps(
                {
                    "policy": p,
                    "summary": row,
                    "year": args.year,
                    "observations": year["world"],
                    "decisions": year["decisions"],
                    "viable": year["viable"],
                    "delivery": year["by_product"],
                    "secure_h": year["secure_h"],
                    "verified": args.verify,
                },
                ensure_ascii=False,
                allow_nan=False,
                indent=2,
            )
        )
    except (ArithmeticError, ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
