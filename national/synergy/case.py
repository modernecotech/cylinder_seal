"""Export a joint case, unpooled controls and the optional freight counterfactual."""

import argparse
from pathlib import Path

from inputs.transition import require
from model import Data
from renewal.batch import PACKAGES, conditions
from renewal.case import write_case
from synergy import MODE, PAIRS, configure
from upkeep import run


def export(out, cell, left, right, cap, pct):
    settings = dict(conditions()).get(cell)
    require(settings is not None and left != right and 0 < cap <= 520, "invalid comparison")
    name = left + " + " + right
    if name not in PAIRS:
        name = right + " + " + left
        pct = 100 - pct
    require(name in PAIRS, "choose two named packages")
    base = Data()
    data = configure(base, name, True, pct)
    x = run(data, settings, name, cap, MODE)
    x["continuation"] = run(base, settings, "Continuation", 0, "standard")["annual"]
    for label, part, weight in zip(("first", "second"), PAIRS[name], (pct, 100 - pct), strict=True):
        x[label + "_full"] = run(base, settings, part, cap, MODE)["annual"]
        x[label + "_share"] = run(base, settings, part, cap * weight / 100, MODE)["annual"]
    weights = data.p["packages"][name]
    if "freight" in weights:
        x["without_hub_effect"] = run(configure(base, name, False, pct), settings, name, cap, MODE)[
            "annual"
        ]
    write_case(
        out,
        x,
        {
            "package": name,
            "first": PAIRS[name][0],
            "second": PAIRS[name][1],
            "first_percent": pct,
            "programme_cap_m": cap,
            "cell": cell,
            "weights": weights,
            "settings": settings,
            "mode": MODE,
        },
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--cell", type=int, default=0)
    cli.add_argument("--first", choices=PACKAGES, default="Maintenance")
    cli.add_argument("--second", choices=PACKAGES, default="Trade and reuse")
    cli.add_argument("--percent", type=int, default=50, help="percentage for the first package (1-99)")
    cli.add_argument("--limit", type=float, default=130, help="annual programme cap in USD millions")
    args = cli.parse_args()
    export(args.directory, args.cell, args.first, args.second, args.limit, args.percent)
