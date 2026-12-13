"""Compare timing and access to payments against matched Iraqi development paths."""

import argparse
from itertools import product
from math import fsum
from inputs.ensemble import batches, paired
from inputs.transition import require
from coupled.search import encode
from society.archive import save, read
from transition.campaign import tidy
from transition.config import FUTURES, LABELS, ROOT
from transition.pathway import run
from transition.public import PHYSICAL
from transition.pinned.settlement import same_production
from transition.schedules import reference

RESULT = ROOT / "continuity.parquet"
TABLE = ROOT / "continuity.csv"
EPS = 1e-5  # ten dollars after rounding model USD millions
GROUPS = ("low", "carer", "middle", "owner")
FLOWS = "protection_target_m compensation_m compensation_gap_m bridge_paid_m bridge_return_m bridge_deposit_m lost_income_m automation_m redirected_m input_m water_mm3 power_gwh dividend_m".split()
END = "reserve_m unrecovered_m automated_pct essential_pct secure_h low_secure_h carer_secure_h owner_secure_h middle_secure_h renewal_m next_upkeep_m total_debt_m healthy_ha participants bridge_balance_m".split()


def designs():
    policies = {}
    for level, years, first, escrow, pause, priority, owner in product(
        LABELS["levels"],
        (1, 6, 10),
        (0, 1),
        (0, 8000),
        (0, 0.25),
        (0, 1),
        LABELS["policies"],
    ):
        name = "-".join(
            [
                "timing",
                level,
                owner,
                str(years) + "y",
                "protect" if first else "capital",
                "prepay" if escrow else "direct",
                "pause" if pause else "continue",
                "targeted" if priority else "proportional",
            ]
        )
        policies[name] = (
            level,
            owner,
            "learning",
            dict(
                phase_years=years,
                protect_first=first,
                bridge_m=escrow,
                parts_min=pause,
                priority_share=priority,
            ),
        )
    return policies


def summary(design, future, annual, ref):
    require(
        [a["year"] for a in annual]
        == [a["year"] for a in ref]
        == list(range(2027, 2052)),
        "unmatched years",
    )
    row = dict(design=design, future=future, status="ok")
    row.update({"total_" + k: fsum(x[k] for x in annual) for k in FLOWS})
    row.update({"end_" + k: annual[-1][k] for k in END})
    for prefix in GROUPS:
        k = prefix + "_secure_h"
        changes = [a[k] - b[k] for a, b in zip(annual, ref, strict=True)]
        row[prefix + "_behind_years"] = sum(c < -1e-7 for c in changes)
        row[prefix + "_loss_h"] = 52 * fsum(max(0, -c) for c in changes)
        row[prefix + "_gain_h"] = 52 * fsum(max(0, c) for c in changes)
        row[prefix + "_min_h"] = min(a[k] for a in annual)
        row[prefix + "_min_year"] = min(annual, key=lambda a: a[k])["year"]
        row[prefix + "_end_vs_reference_h"] = changes[-1]
        row[prefix + "_income_loss_usd"] = fsum(
            max(0, b[prefix + "_disposable"] - a[prefix + "_disposable"])
            for a, b in zip(annual, ref, strict=True)
        )
    row["max_advance_m"] = max(x["unrecovered_m"] for x in annual)
    row["max_gap_m"] = max(x["compensation_gap_m"] for x in annual)
    row["max_finance_gap_m"] = max(
        max(
            x[k]
            for k in (
                "old_arrears_m",
                "programme_arrears_m",
                "external_gap_m",
                "overdue_m",
            )
        )
        for x in annual
    )
    row["exposed_years"] = sum(a["protection_target_m"] > EPS for a in annual)
    row["paused_years"] = sum(a["orders_paused"] for a in annual)
    row["unpaid_years"] = sum(a["compensation_gap_m"] > EPS for a in annual)
    row["delta_secure_h"] = annual[-1]["secure_h"] - annual[0]["secure_h"]
    row["delta_low_secure_h"] = annual[-1]["low_secure_h"] - annual[0]["low_secure_h"]
    row["end_vs_reference_h"] = annual[-1]["secure_h"] - ref[-1]["secure_h"]
    return tidy(row)


def evaluate(pair):
    future, package = pair
    ref = reference(future)
    out = []
    matches = {}
    for design, (level, owner, research, edits) in designs().items():
        if level != package:
            continue
        try:
            annual = run(future, level, owner, research, edits)["annual"]
            # Recipients can change. Orders must still match. Parts access,
            # payment timing and funding can all affect later orders.
            key = (
                level,
                edits["phase_years"],
                edits["protect_first"],
                edits["bridge_m"],
                edits["parts_min"],
            )
            quantities = [
                {
                    k: r[k]
                    for k in ("year", *PHYSICAL, "compensation_m", "unrecovered_m")
                }
                for r in annual
            ]
            same_production(
                matches.setdefault(key, quantities),
                quantities,
                (*PHYSICAL, "compensation_m", "unrecovered_m"),
            )
            out.append(summary(design, future, annual, ref))
        except (ArithmeticError, ValueError) as e:
            out.append(
                dict(design=design, future=future, status="failed", error=str(e))
            )
    return out


def tests(row):
    """Each question is separately visible. None changes a simulation."""
    claims = row["total_protection_target_m"] > EPS
    paid = claims and row["total_compensation_gap_m"] <= EPS
    recovered = row["end_unrecovered_m"] <= EPS
    operating = row["end_automated_pct"] > 1e-6
    clear = row["max_finance_gap_m"] <= EPS
    improved = min(row["low_end_vs_reference_h"], row["end_vs_reference_h"]) > 0
    return dict(
        claims=claims,
        paid=paid,
        recovered=recovered,
        operating=operating,
        clear=clear,
        improved=improved,
        paid_recovered_operating=paid and recovered and operating,
        also_clear_and_improved=paid and recovered and operating and clear and improved,
    )


def compare(rows):
    plans = designs()
    failed = paired(
        rows,
        plans,
        FUTURES,
        [
            "total_protection_target_m",
            "total_compensation_gap_m",
            "end_unrecovered_m",
            "low_loss_h",
            "max_finance_gap_m",
        ],
    )
    require(not failed, "failed timing comparisons " + str(list(failed.items())[:4]))
    groups = {d: [] for d in plans}
    for r in rows:
        groups[r["design"]].append(r)
    table = []
    for d, group in groups.items():
        level, owner, _, edits = plans[d]
        outcomes = [tests(a) for a in group]
        counts = {k: sum(o[k] for o in outcomes) for k in outcomes[0]}
        table.append(
            tidy(
                dict(
                    design=d,
                    level=level,
                    policy=owner,
                    **edits,
                    **counts,
                    worst_advances_m=max(x["end_unrecovered_m"] for x in group),
                    worst_gap_m=max(x["total_compensation_gap_m"] for x in group),
                    worst_low_loss_h=max(x["low_loss_h"] for x in group),
                    worst_carer_loss_h=max(x["carer_loss_h"] for x in group),
                )
            )
        )
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = []
    for group in batches(evaluate, product(FUTURES, LABELS["levels"]), args.jobs):
        errors = [r for r in group if r["status"] != "ok"]
        print(
            group[0]["future"],
            len(group),
            "failures",
            len(errors),
            errors[:1],
            flush=True,
        )
        rows.extend(group)
    rows.sort(key=lambda r: (r["design"], r["future"]))
    if not args.check:
        save(RESULT, rows)
    require(read(RESULT) == rows, "timing replay differs")
    result = encode(compare(rows))
    if not args.check:
        TABLE.write_bytes(result)
    require(TABLE.read_bytes() == result, "timing summary differs")


if __name__ == "__main__":
    main()
