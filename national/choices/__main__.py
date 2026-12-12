"""Start with ordinary payments. Use --profile for an alternative and --changes for JSON inputs."""

import argparse
import json
from pathlib import Path

from choices import PROFILES, configure, run
from choices.compare import TESTS, describe
from experiments import unique
from inputs.transition import require
from model import Data
from renewal.case import write_case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, default="reference")
    parser.add_argument("--condition", choices=TESTS["conditions"], default="normal")
    parser.add_argument("--changes", default="{}", help='e.g. {"public_m":6000,"arrears_hold":true}')
    parser.add_argument(
        "--out", type=Path, help="new directory for full transaction and decision records"
    )
    args = parser.parse_args()
    base = Data()
    spec = json.loads(args.changes, object_pairs_hook=unique)
    require(isinstance(spec, dict), "changes must be a JSON object")
    choices = configure(base, args.profile, **spec)
    values = TESTS["conditions"][args.condition]
    result = run(base, args.profile, paths=values, changes=spec)
    row = describe("custom", args.profile, spec, args.condition, "", result)
    if args.out:
        write_case(
            args.out,
            result,
            {
                "profile": args.profile,
                "policy": choices.p["choice"],
                "paths": values,
                "mix": choices.p["packages"][args.profile],
                "payments": "ordinary",
                "years": [2027, 2051],
            },
        )
    print(json.dumps(row, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
