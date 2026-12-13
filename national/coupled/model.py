"""A single order book and set of people per design and future."""

import argparse
import json
from pathlib import Path

from coupled.base import CASES, FUTURES, TERMS, common, make, settings
from coupled.ledger import account, previous
from coupled.orders import opening
from coupled.settle import settle
from inputs.transition import require


def inheritance(state, p, last):
    events = []
    for y in sorted(set(state["retirement"]) | set(state["maturity"]) | {2052}):
        for name, kind, qty, cash in state["retirement"].get(y, []):
            if qty:
                price = 1.1 if kind == "feeder" else TERMS[kind]["cost"]
                events.append(
                    {
                        "year": y,
                        "area": name,
                        "service": kind,
                        "units": qty,
                        "disposal_m": cash,
                        "next_purchase_m": qty
                        * price
                        * last["cost"]
                        * (1 + p["retire_share"]),
                    }
                )
        for name, principal in state["maturity"].get(y, {}).items():
            if principal:
                events.append(
                    {
                        "year": y,
                        "area": name,
                        "principal_m": principal,
                        "future_interest_m": principal * p["rate"] * (y - 2051),
                    }
                )
        if y == 2052:
            for name, balance in state["overdue"].items():
                if balance:
                    events.append({"year": y, "area": name, "arrears_m": balance})
    return events


def simulate(env, p, *, trace=False, keep=()):
    state = opening()
    prior = previous(env)
    annual = []
    local = []
    transactions = []
    for a in env.years:
        r, n, groups = settle(env, a, p, state, groups=trace)
        transactions.extend(account(a, n, state, prior, trace=trace))
        annual.append({"year": a["year"]} | n)
        if trace or a["year"] in keep:
            for place in r:
                local.append(
                    dict(
                        area=place,
                        year=a["year"],
                        **r[place],
                        **({"groups": groups[place]} if trace else {}),
                    )
                )
    out = {
        "policy": p,
        "future": env.future,
        "rail_id": env.rail_id,
        "annual": annual,
        "areas": local,
    }
    if trace:
        events = inheritance(state, p, env.years[-1])
        require(
            abs(sum(x.get("next_purchase_m", 0) for x in events) - n["renewal_m"])
            < 1e-6,
            "replacement tail",
        )
        require(
            abs(
                sum(x.get("principal_m", 0) + x.get("arrears_m", 0) for x in events)
                - n["debt_m"]
            )
            < 1e-6,
            "debt tail",
        )
        out.update(after=events, months=transactions)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--case", choices=CASES, default="linked")
    group.add_argument("--design")
    parser.add_argument("--future", choices=FUTURES, default="central")
    parser.add_argument("--area", default="Baghdad")
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--change", type=json.loads, default={})
    parser.add_argument("--drivers", type=json.loads, default={})
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not isinstance(args.change, dict) or not isinstance(args.drivers, dict):
        parser.error("please supply JSON objects")
    if args.verify and (not args.design or args.change or args.drivers):
        parser.error("verify requires an archived design with unchanged assumptions")
    try:
        env = make(args.future, args.drivers) if args.drivers else common(args.future)
        if args.area not in {r["id"] for r in env.locations}:
            parser.error("area missing from register")
        if args.design:
            from coupled.search import designs, summary, verify

            require(args.design in designs(), "unknown design ID")
            p = settings("linked", designs()[args.design] | args.change)
        else:
            p = settings(args.case, args.change)
        result = simulate(env, p, trace=True)
        if args.verify:
            verify(summary(args.design, result))
        result.update(
            case=args.design or args.case, drivers=FUTURES[args.future] | args.drivers
        )
        if args.trace:
            with args.trace.open("x") as f:
                json.dump(result, f, allow_nan=False)
        print(
            json.dumps(
                {
                    "assumptions": p,
                    "year": 2051,
                    "local": next(
                        r
                        for r in result["areas"]
                        if r["area"] == args.area and r["year"] == 2051
                    ),
                    "national": result["annual"][-1],
                    "verified": args.verify,
                },
                indent=2,
                allow_nan=False,
            )
        )
    except (ValueError, OSError) as e:
        parser.error(str(e))
