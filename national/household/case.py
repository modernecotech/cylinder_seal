"""Export the 300 monthly national accounts and all the underlying household accounts."""

import argparse
from pathlib import Path

from household import DESIGN, RULES, configure
from inputs.transition import require
from model import Data
from renewal.batch import conditions
from renewal.case import write_case
from synergy import MODE, PAIRS
from synergy import configure as joint
from upkeep import run


def simulate(base, values, name, rule, limit=130, *, shift=None, share=None):
    require(name in DESIGN["packages"] and 0 < limit <= 520, "invalid case")
    d = configure(joint(base, name) if name in PAIRS else base, rule, shift=shift, share=share)
    cap, mode = (0, "standard") if name == "Continuation" else (limit, MODE)
    return d, run(d, values, name, cap, mode)


def export(out, cell, package, rule, limit=130, *, shift=None, share=None):
    values = dict(conditions()).get(cell)
    require(values is not None, "unknown cell")
    base = Data()
    d, result = simulate(base, values, package, rule, limit, shift=shift, share=share)
    if package != "Continuation":
        result["continuation"] = simulate(
            base, values, "Continuation", rule, limit, shift=shift, share=share
        )[1]["annual"]
    write_case(
        out,
        result,
        {
            "cell": cell,
            "settings": values,
            "rule": rule,
            "package": package,
            "annual_programme_limit_m": limit if package != "Continuation" else 0,
            "household_transfer_share": d.p.get("transfer_cash_share", 1),
            "wallet_rule": d.p.get("wallets"),
            "weights": d.p["packages"][package],
            "income_iqd": d.a["household"]["monthly_income_iqd_person"],
            "spending_iqd": d.a["household"]["monthly_spending_iqd_person"],
        },
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--package", choices=DESIGN["packages"], default="Local livelihoods")
    cli.add_argument("--cell", type=int, default=0)
    cli.add_argument("--rule", choices=RULES, default="guarded")
    cli.add_argument(
        "--shift", type=float, help="Fraction of household transfers redirected within each area"
    )
    cli.add_argument(
        "--share", type=float, help="Fraction of total transfers classified as household cash"
    )
    cli.add_argument("--limit", type=float, default=130)
    args = cli.parse_args()
    export(
        args.directory,
        args.cell,
        args.package,
        args.rule,
        args.limit,
        shift=args.shift,
        share=args.share,
    )
