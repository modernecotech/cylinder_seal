"""A single order book and set of people per design and future."""

from engine.contracts.base import TERMS
from engine.contracts.ledger import account, previous
from engine.contracts.orders import opening
from engine.contracts.settle import settle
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
