"""Change cash priority or one other rule at a time, with a further stress check."""

import argparse
import json
from coupled.search import encode
from inputs.transition import require
from transition.config import ROOT, FUTURES
from transition.pathway import run


def comparisons():
    for f in FUTURES:
        for opts in ({}, {"protect_first": 1}):
            yield f, opts
    for opts in [
        {"protect_first": 1, "overlap": 10},
        {"protect_first": 1, "replacement": 1},
        {"tax": 0},
        {"loan_share": 0},
        {"overlap": 0},
        {"price_share": 0},
        {"choice": 1},
        {"tasks": {"tasks": {"care": {"potential": 0}}}},
        {"tasks": {"potential": 0}},
        {"power_share": 0},
        {"automation_m": 0},
        {"service_m": 6500},
        {"basket": 1350},
        {"output_share": 0},
        {"innovation": {"response": {"salt": 0}}},
        {"contracts": {"research_m": 0}},
        {"national": {"birth": 0.035}},
    ]:
        yield "normal", opts


def records():
    for future, change in comparisons():
        r = run(future, "near", "citizen", "learning", change)["annual"]
        x = r[1]
        paid = next(
            (
                a["year"]
                for a in r[1:]
                if a["unrecovered_m"] < 1e-6 and r[0]["unrecovered_m"] > 0
            ),
            None,
        )
        yield dict(
            future=future,
            change=json.dumps(change, sort_keys=True),
            first_repayment_complete=paid,
            **{
                "in_2028_" + k: round(x[k], 6)
                for k in (
                    "compensation_m",
                    "compensation_gap_m",
                    "unrecovered_m",
                    "low_secure_h",
                )
            },
            **{
                "total_" + k: round(sum(v[k] for v in r), 6)
                for k in (
                    "compensation_gap_m",
                    "dividend_m",
                    "redirected_m",
                    "cell_orders_mwh",
                    "automation_m",
                )
            },
            **{
                "end_" + k: round(r[-1][k], 6)
                for k in (
                    "unrecovered_m",
                    "low_secure_h",
                    "secure_h",
                    "automated_pct",
                    "essential_pct",
                    "reserve_m",
                    "total_debt_m",
                    "old_arrears_m",
                    "external_gap_m",
                )
            },
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    path = ROOT / "controls.csv"
    data = encode(list(records()))
    if not parser.parse_args().check:
        path.write_bytes(data)
    require(path.read_bytes() == data, "new control results")
