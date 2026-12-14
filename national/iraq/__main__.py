"""What can Iraq build, who benefits, and what is left to the next generation?"""

import argparse
import json
from pathlib import Path

from iraq import PLANS, FUTURES, run
from iraq.report import build, write_csv
from engine.opening import RailOrder


def main(args=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="With no arguments build the full offline comparison. Use --plan to inspect one path.",
    )
    parser.add_argument("--plan", choices=PLANS)
    parser.add_argument("--future", choices=FUTURES)
    parser.add_argument("--year", type=int, choices=range(2027, 2052), metavar="2027–2051")
    parser.add_argument("--rights", choices=("fixed", "limited", "indexed"))
    parser.add_argument(
        "--ownership",
        type=float,
        help="fraction of programme capital and residual returns held for residents",
    )
    parser.add_argument("--automation", type=float, help="eligible share of tasks from 0 to 1")
    parser.add_argument("--rail", type=int, metavar="START", help="add the optional railway")
    parser.add_argument("--out", type=Path, help="new directory for all tables of one path")
    parser.add_argument("--jobs", type=int, default=4, help="workers for full report")
    a = parser.parse_args(args)
    if a.jobs < 1:
        parser.error("jobs must be positive")
    if not any(v is not None for k, v in vars(a).items() if k != "jobs"):
        return build(a.jobs)
    try:
        result = run(
            a.plan or "integrated",
            a.future or "reference",
            rights=a.rights or "fixed",
            ownership=a.ownership if a.ownership is not None else 0,
            automation=a.automation if a.automation is not None else 0.32,
            rail=RailOrder(start=a.rail) if a.rail is not None else None,
        )
    except ValueError as e:
        parser.error(str(e))
    if a.out:
        a.out.mkdir(parents=True, exist_ok=False)
        for table, rows in result.items():
            if rows:
                write_csv(a.out / (table + ".csv"), rows)
    print(json.dumps(result["annual"][(a.year or 2051) - 2027], allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
