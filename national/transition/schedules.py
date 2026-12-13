"""Matched payment schedules and the cost of waiting, year by year."""

import argparse
import json
from functools import lru_cache
from inputs.ensemble import batches
from inputs.transition import require
from transition.config import ROOT, FUTURES, LABELS
from transition.pathway import run
from transition.public import FIELDS, PHYSICAL
from transition.pinned.settlement import same_production


def schedule(title, description, **change):
    return dict(title=title, description=description, change=change)


SCHEDULES = {
    "capital": schedule(
        "Capital first", "Reimburse the Treasury before paying income protection."
    ),
    "protect": schedule(
        "Protection first",
        "Keep operations funded but defer capital collection to pay the income target.",
        protect_first=1,
    ),
    "phased": schedule(
        "Phased rollout",
        "Protect income first and open one sixth of eligible tasks each year for six years.",
        protect_first=1,
        phase_years=6,
    ),
    "bridge": schedule(
        "Cash set aside",
        "Set aside up to $8bn of remaining 2027 investment for ten years. Draw before deferring capital and return any unused cash.",
        protect_first=1,
        bridge_m=8000,
        bridge_years=10,
    ),
    "pause": schedule(
        "Parts pause",
        "Protect income first. Pause new orders below 25% spare parts access while maintaining existing equipment.",
        protect_first=1,
        parts_min=0.25,
    ),
    "shared_grid": schedule(
        "Share new power",
        "Protect income first. Apply the same 12% programme share to new electricity delivered throughout the year after existing reservations.",
        protect_first=1,
        new_supply_share=1,
    ),
    "targeted": schedule(
        "Targeted support",
        "Protect income first and direct the same compensation pool towards lower-income adults and carers.",
        protect_first=1,
        priority_share=1,
    ),
}
EXTRA = set(
    "protection_target_m bridge_paid_m bridge_balance_m bridge_deposit_m bridge_return_m low_disposable carer_disposable old_power_pool_gwh new_power_pool_gwh new_power_used_gwh delivered_gwh diverted_gwh unmet_gwh".split()
)


@lru_cache(maxsize=6)
def reference(future):
    # With no new task equipment there are no ownership receipts to distribute.
    return run(future, "near", "citizen", "learning", {"automation_m": 0})["annual"]


def records(future):
    ref = reference(future)
    result = []
    for name, spec in SCHEDULES.items():
        base = None
        for owner in LABELS["policies"]:
            rows = run(future, "near", owner, "learning", spec["change"])["annual"]
            if base is None:
                base = rows
            else:
                same_production(base, rows, PHYSICAL)
            for a, b in zip(rows, ref, strict=True):
                require(
                    a["year"] == b["year"] and b["lost_income_m"] == 0,
                    "mismatched reference",
                )
                result.append(
                    dict(
                        schedule=name,
                        future=future,
                        policy=owner,
                        level="near",
                        research="learning",
                        year=a["year"],
                        ref_low_secure_h=round(b["low_secure_h"], 6),
                        ref_carer_secure_h=round(b["carer_secure_h"], 6),
                        **{
                            k: round(a[k], 6) if type(a[k]) is float else a[k]
                            for k in sorted(FIELDS | EXTRA)
                        },
                    )
                )
    return result


def build(jobs):
    rows = [row for group in batches(records, list(FUTURES), jobs) for row in group]
    return (
        json.dumps(
            dict(schedules=SCHEDULES, rows=rows),
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        )
        + "\n"
    ).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    dest = ROOT / "schedules.json"
    data = build(args.jobs)
    if not args.check:
        dest.write_bytes(data)
    require(dest.read_bytes() == data, "schedule comparison changed")
