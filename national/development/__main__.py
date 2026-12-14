"""Compare Iraq's development paths. Run from the repository with python3 -B national."""

import argparse
import json

from . import NETWORK, ROOT, SPEC, integrated, run
from .publish import annual, files
from releases import artifact, OUTPUT


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--build", action="store_true", help="regenerate the full comparison")
    action.add_argument("--check", action="store_true", help="verify the saved comparison")
    action.add_argument(
        "--plan", choices=NETWORK["plans"] | SPEC["plans"], help="print one national year as JSON"
    )
    parser.add_argument("--future", choices=NETWORK["futures"] | SPEC["futures"], default="central")
    parser.add_argument("--year", type=int, default=2051)
    opts = parser.parse_args(args)
    if opts.check or opts.build:
        for name, data in files().items():
            path = OUTPUT / "development" / name
            if opts.check:
                # Source digests evolve. The frozen receipt remains in the reviewed tree.
                if name == "receipt.json":
                    continue
                if artifact("development/" + name) != data:
                    parser.error("stale development output " + name)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        print("Verified development comparison" if opts.check else "Built development comparison")
        return
    if not 2027 <= opts.year <= 2051:
        parser.error("year must be in 2027–2051")
    original = opts.plan in SPEC["plans"] or (not opts.plan and opts.future == "grid")
    spec, simulate = (SPEC, run) if original else (NETWORK, integrated)
    if opts.future not in spec["futures"]:
        parser.error("this future is unavailable for the selected comparison")
    if opts.plan:
        result = simulate(opts.plan, opts.future)
        row = list(annual(result))[opts.year - 2027]
        projects = [r for r in result.get("projects", []) if r["year"] == opts.year]
        print(
            json.dumps(
                {
                    "plan": opts.plan,
                    "future": opts.future,
                    "national": row,
                    "enterprises": projects,
                },
                allow_nan=False,
                indent=2,
            )
        )
        return
    print(f"Iraq · {opts.year} · {spec['futures'][opts.future]['name']} · conditional simulation")
    print("Illustrative model results · Household income coverage is incomplete.")
    if not original:
        print(
            "Annual USD per lower-income resident. Trade and payouts in millions. Hours saved as a share of baseline work."
        )
        print(
            f"{'Plan':<31} {'Lower group':>12} {'Trade':>10} {'Payouts':>10} {'Access':>8} {'Saved':>8} {'Trust':>8}"
        )
        for key, plan in spec["plans"].items():
            row = list(annual(simulate(key, opts.future)))[opts.year - 2027]
            print(
                f"{plan['name']:<31} {row['low']:12.2f} {row['trade_change']:10.2f}"
                f" {row['payouts']:10.2f} {row['access']:8.1%} {row['national_rate']:8.1%} {row['trust_share']:8.1%}"
            )
        return
    print("Constant USD. Lower group income per person. Other columns in millions for new firms.")
    print(f"{'Plan':<28} {'Lower group':>12} {'Wages':>9} {'Exports':>9} {'Tax':>8} {'Payouts':>9}")
    for key, plan in spec["plans"].items():
        row = list(annual(simulate(key, opts.future)))[opts.year - 2027]
        print(
            f"{plan['name']:<28} {row['low']:12.2f} {row['wages']:9.2f} {row['exports']:9.2f}"
            f" {row['tax']:8.2f} {row['dividend']:9.2f}"
        )
    print("Open national/development/index.html to see who pays, who benefits and what can fail.")
    print(
        "Use national development --help for scenarios or national --profile reference for the original ledger."
    )


if __name__ == "__main__":
    main()
