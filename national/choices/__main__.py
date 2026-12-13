"""Start with ordinary payments. Use --profile for an alternative and --changes for JSON inputs."""

import argparse
import json
from pathlib import Path

from choices import PROFILES, prepare, simulate_case
from choices.compare import TESTS, describe
from drivers import catalogue, outside_guidance
from experiments import unique
from inputs.transition import require
from model import Data
from renewal.case import write_case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--drivers",
        action="store_true",
        help="show suggested levels and allowed domains",
    )
    parser.add_argument("--profile", choices=PROFILES, default="reference")
    parser.add_argument("--condition", choices=TESTS["conditions"], default="normal")
    parser.add_argument("--mix", help='public shares, e.g. {"repair":0.6,"solar":0.4}')
    parser.add_argument(
        "--paths", default="{}", help='driver paths, e.g. {"grid_loss":[[2030,0.2]]}'
    )
    parser.add_argument(
        "--changes", default="{}", help='e.g. {"public_m":6000,"arrears_hold":true}'
    )
    parser.add_argument(
        "--out",
        type=Path,
        help="new directory for full transaction and decision records",
    )
    args = parser.parse_args()
    base = Data()
    if args.drivers:
        print(json.dumps(catalogue(base), indent=2, allow_nan=False))
        return
    spec = json.loads(args.changes, object_pairs_hook=unique)
    require(isinstance(spec, dict), "changes must be a JSON object")
    custom = json.loads(args.paths, object_pairs_hook=unique)
    require(isinstance(custom, dict), "paths must be a JSON object")
    values = TESTS["conditions"][args.condition] | custom
    mix = (
        json.loads(args.mix, object_pairs_hook=unique) if args.mix is not None else None
    )
    require(args.mix is None or isinstance(mix, dict), "mix must be a JSON object")
    choices = prepare(base, args.profile, spec, values, mix)
    result = simulate_case(choices, args.profile, values)
    row = describe("custom", args.profile, spec, args.condition, "", result)
    row["outside_guidance"] = outside_guidance(base, values)
    row["worker_distributions_m"] = sum(y["worker"] for y in result["annual"])
    row["workshop_worker_m"] = sum(
        y.get("worker_distribution_m", 0) for y in result["funding"]
    )
    if args.out:
        write_case(
            args.out,
            result,
            {
                "profile": args.profile,
                "policy": choices.p["choice"],
                "paths": values,
                "outside_guidance": row["outside_guidance"],
                "mix": choices.p["packages"][args.profile],
                "payments": "ordinary",
                "years": [2027, 2051],
            },
        )
    print(json.dumps(row, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
