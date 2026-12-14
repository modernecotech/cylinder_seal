"""Compare employment-independent provision, or reproduce the offline reader."""

import argparse
import csv
import json
import sys
from itertools import product

from . import DESIGN, ROOT, OUTPUT, artifact, accounts
from .examples.constraints import desalination, fiscal, workshop
from .examples.economy import transition

AUTOMATION = (0, 20, 40, 60, 80, 90, 100)
YEARS = (1, 5, 10, 15, 25)


def paths():
    p = DESIGN["economy"]
    for owner, response, rate, budget, squeeze, floor in product(
        p["institutions"], p["responses"], AUTOMATION, p["budgets_usd"], (0, 1), (0, 20)
    ):
        for row in transition(owner, response, rate / 100, budget, squeeze, floor / 100):
            yield dict(
                institution=owner,
                response=response,
                automation_pct=rate,
                budget=budget,
                compression=squeeze,
                floor_pct=floor,
                **row,
            )


def pack(rows):
    """The reader looks up settled rows. Keep a single header for each table."""
    data = {}
    fields = list(next(iter(rows.values())))
    for key, row in rows.items():
        data["/".join(map(str, key))] = [round(row[k], 8) for k in fields]
    return dict(fields=fields, data=data)


def crossover(series):
    """Compare annual and cumulative shares of an identical bundle across all 25 years."""
    annual = cumulative = None
    balance = 0
    for year, (shared, private) in enumerate(
        zip(series["shared"], series["private"], strict=True), 1
    ):
        difference = shared - private
        balance += difference
        if annual is None and difference > 1e-10:
            annual = year
        if cumulative is None and balance > 1e-10:
            cumulative = year
    return dict(
        annual=annual,
        cumulative=cumulative,
        private=[round(x, 8) for x in series["private"]],
        shared=[round(x, 8) for x in series["shared"]],
    )


def reader():
    keys = (
        "automation_pct",
        "response",
        "budget",
        "compression",
        "floor_pct",
        "year",
        "institution",
    )
    fields = (
        "direct",
        "cash",
        "covered",
        "resident",
        "member",
        "price",
        "shorter_h",
        "lost_h",
        "redeployed_h",
        "required_h",
        "profit",
        "public_buy",
        "public_orders",
        "resident_dividend",
        "member_return",
        "private_return",
        "wages_after_subscription",
        "years_below_floor",
    )
    cases, histories = {}, {}
    for row in paths():
        key = tuple(row[k] for k in keys)
        if row["year"] in YEARS:
            cases[key] = {k: row[k] for k in fields}
        if row["institution"] in ("private", "shared"):
            pair = histories.setdefault("/".join(map(str, key[:-2])), {"private": [], "shared": []})
            pair[row["institution"]].append(row["covered"])
    workshop_grid = {
        (*key, strategy): result
        for key in product(
            range(0, 100001, 5000), (400, 500, 650), (100, 150, 200), (400, 600, 800)
        )
        for strategy, result in workshop(*key).items()
    }
    water = {
        (cap, power): desalination(cap * 1000, power / 1000)
        for cap, power in product(range(0, 2001, 250), range(0, 3001, 250))
    }
    national = {
        (credit, *key): r for credit in (0, 50, 100) for key, r in accounts(credit / 100).items()
    }
    bundle = dict(
        design=DESIGN,
        years=YEARS,
        rates=AUTOMATION,
        accounts=pack(national),
        economy=pack(cases),
        histories={key: crossover(series) for key, series in histories.items()},
        repairs=pack(workshop_grid),
        water=pack(water),
        fiscal={loss: fiscal(loss / 100) for loss in range(0, 51, 5)},
    )
    data = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    return template.replace("@@DATA@@", data.replace("<", "\\u003c")).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--build", action="store_true", help="write index.html")
    group.add_argument("--check", action="store_true", help="verify the saved comparison")
    group.add_argument(
        "--csv", choices=["national", "transition"], help="write annual results to stdout"
    )
    args = parser.parse_args()
    if args.build or args.check:
        path = OUTPUT / "provision/index.html"
        data = reader()
        if args.build:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        elif artifact("provision/index.html") != data:
            parser.error("Provision comparison differs from the reviewed release")
        print("Built provision reader" if args.build else "Verified provision reader")
    elif args.csv:
        rows = (
            paths()
            if args.csv == "transition"
            else (dict(future=f, plan=p, year=y, **r) for (f, p, y), r in accounts().items())
        )
        for i, row in enumerate(rows):
            if not i:
                writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
    else:
        spec = DESIGN["national"]
        print(
            f"Iraq · 2051 reference · assumed annual basket ${spec['annual_basket_usd_resident']:,}"
        )
        print("Illustrative per-resident coverage without a job. Service value is a proxy.")
        rows = accounts()
        print(f"{'Plan':<22} {'Services':>10} {'Cash':>10} {'Combined':>10} {'Debt $bn':>10}")
        for key, name in spec["plans"].items():
            r = rows["central", key, 2051]
            print(
                f"{name:<22} {r['direct']:10.2%} {r['cash']:10.2%} {r['covered']:10.2%} {r['debt_bn']:10.2f}"
            )
        print(
            "Open national/provision/index.html for the labour, trade, fiscal and water experiments."
        )


if __name__ == "__main__":
    main()
