"""Save all accounts behind one upkeep case alongside the two annual comparators."""

import argparse
from pathlib import Path

from inputs.transition import require
from model import Data
from renewal.batch import PACKAGES, conditions
from renewal.case import write_case
from upkeep import DESIGN, MODES, run


def export(out, cell, name, cap, mode):
    values = dict(conditions()).get(cell)
    require(values is not None and name in PACKAGES, "unknown case")
    d = Data()
    result = run(d, values, name, cap, mode)
    result["standard"] = run(d, values, name, cap, "standard")["annual"]
    result["continuation"] = run(d, values, "Continuation", 0, "standard")["annual"]
    write_case(
        out,
        result,
        {
            "cell": cell,
            "package": name,
            "limit_m": cap,
            "mode": mode,
            "conditions": values,
            "design": DESIGN,
        },
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--cell", type=int, default=530)
    cli.add_argument("--package", choices=PACKAGES, default="Maintenance")
    cli.add_argument("--limit", type=float, default=130)
    cli.add_argument("--mode", choices=MODES, default="reserve")
    args = cli.parse_args()
    export(args.directory, args.cell, args.package, args.limit, args.mode)
