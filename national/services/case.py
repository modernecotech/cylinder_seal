"""Export one service funding decision including wallets and previous payment obligations."""

import argparse
from pathlib import Path

from engine.programmes import household_case as run
from inputs.transition import require
from model import Data
from renewal.batch import conditions
from renewal.case import write_case
from services import DESIGN, RULES, configure


def simulate(base, values, name, population, rule, **changes):
    require(name in DESIGN["packages"], "unknown service programme")
    data = configure(base, population, rule, **changes)
    return run(data, values, name, DESIGN["household_rule"], DESIGN["programme_limit_m"])


def export(out, cell=0, name="Local livelihoods", population="model", rule="indexed", **changes):
    values = dict(conditions()).get(cell)
    require(values is not None, "unknown service setting")
    base = Data()
    d, result = simulate(base, values, name, population, rule, **changes)
    if rule != "fixed" or changes:
        result["fixed"] = simulate(base, values, name, population, "fixed")[1]["annual"]
    write_case(
        out,
        result,
        {
            "cell": cell,
            "settings": values,
            "package": name,
            "population": population,
            "birth_rate": d.p["defaults"]["birth"],
            "rule": rule,
            "service_rule": d.p["service_rule"],
            "service_import_share": d.p["service_import_share"],
            "household_transfer_share": d.p["transfer_cash_share"],
            "wallet_rule": d.p["wallets"],
            "annual_programme_limit_m": DESIGN["programme_limit_m"] if name != "Continuation" else 0,
            "weights": d.p["packages"][name],
        },
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--cell", type=int, default=0)
    cli.add_argument("--package", choices=DESIGN["packages"], default="Local livelihoods")
    cli.add_argument("--population", choices=DESIGN["populations"], default="model")
    cli.add_argument("--rule", choices=RULES, default="indexed")
    for key in ("cap", "cover", "jobs_m"):
        cli.add_argument("--" + key.replace("_", "-"), type=float)
    args = cli.parse_args()
    export(
        args.directory,
        args.cell,
        args.package,
        args.population,
        args.rule,
        **{k: v for k, v in vars(args).items() if k in RULES[args.rule] and v is not None},
    )
