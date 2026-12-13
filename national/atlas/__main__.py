"""Follow one place through a national development programme."""

import argparse
import json
from pathlib import Path

from atlas.campaign import ARCHIVE, pack, replay
from atlas.design import book
from atlas.engine import LIMITS, backdrop, run
from atlas.register import IDS, PLANS, configure, register
from society.anchors import FUTURES
from society.archive import read


def ledger(history, areas):
    """One replay contains all locations, national accounts and annual order vintages."""

    def amounts(a):
        return {area: float(v) for area, v in zip(areas, a[0], strict=True)}

    def vector(data):
        return {k: float(v[0]) for k, v in data.items()}

    years = []
    for h in history:
        annual = {k: amounts(v) for k, v in h["annual"].items()}
        local = {k: amounts(v) for k, v in h["local"].items()}
        constraints = {
            key: amounts(h["limits"][:, :, j]) for j, key in enumerate(LIMITS[:-1])
        }
        years.append(
            {
                "year": h["year"],
                "local": local,
                "annual": annual,
                "national": vector(h["national"]),
                "inherited": h["backdrop"],
                "available_h": amounts(h["labour_h"]),
                "used_h": amounts(h["use_h"]),
                "funding": {
                    k: float(h[k][0, 0])
                    for k in ("grant_m", "allocation_m", "unused_m")
                },
                "service_fractions": constraints,
                "projects": {
                    key: {
                        name: amounts(h[field][:, :, j])
                        for name, field in (
                            ("orders_m", "orders"),
                            ("bought", "purchases"),
                            ("installed", "installed"),
                            ("operating", "operating"),
                            ("retired", "retired"),
                        )
                    }
                    for j, key in enumerate(IDS)
                },
            }
        )
    future = [
        dict(year=r["year"], **{k: amounts(v) for k, v in r.items() if k != "year"})
        for r in history[-1]["inherited"]
    ]
    return {"years": years, "after": future}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--path", choices=PLANS, default="combined")
    group.add_argument("--design", help="Design ID from comparison.csv")
    parser.add_argument("--future", choices=FUTURES, default="central")
    parser.add_argument("--area", default="Baghdad", help="Local result to display")
    parser.add_argument(
        "--only", action="store_true", help="Direct all new orders to this area"
    )
    parser.add_argument(
        "--drivers",
        type=json.loads,
        default={},
        help="Assumptions for the national monthly accounts",
    )
    parser.add_argument(
        "--change", type=json.loads, default={}, help="Pathway overrides as JSON"
    )
    parser.add_argument(
        "--trace",
        type=Path,
        help="New file for full annual ledgers and closing obligations",
    )
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify and (not args.design or args.change or args.drivers or args.only):
        parser.error("choose an archived design without overrides to verify")
    if args.design is not None and args.design not in book():
        parser.error("unknown design")
    if not isinstance(args.change, dict) or not isinstance(args.drivers, dict):
        parser.error("expected JSON objects")
    places = register()
    areas = [r["id"] for r in places]
    if args.area not in areas:
        parser.error("choose one of " + ", ".join(areas))
    if args.only:
        if "location" in args.change:
            parser.error("choose --only or location weights")
        args.change["location"] = {key: int(args.area == key) for key in areas}
    try:
        terms = configure(args.change)
        base = backdrop(args.future, args.drivers)
        result, history, designs = run(
            base, [args.design or args.path], args.change, places=places, detail=True
        )
        row = pack(args.future, designs, result)[0]
        if args.verify:
            replay([row], read(ARCHIVE, args.design, args.future))
        place = areas.index(args.area)
        local = {
            k: round(float(v[0, place]), 5) for k, v in history[-1]["local"].items()
        }
        summary = {
            "year": terms["end"],
            "area": args.area,
            "rail": base["rail_id"],
            "plan": designs[0],
            "assumptions": terms,
            "national_drivers": FUTURES[args.future] | args.drivers,
            "local": local,
            "national": row,
            "verified": args.verify,
        }
        if args.trace:
            with args.trace.open("x", encoding="utf-8") as f:
                json.dump(
                    summary | ledger(history, areas),
                    f,
                    allow_nan=False,
                    ensure_ascii=False,
                )
                f.write("\n")
        print(json.dumps(summary, indent=2, allow_nan=False, ensure_ascii=False))
    except (ValueError, OSError, ArithmeticError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
