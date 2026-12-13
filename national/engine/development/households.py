"""Attribute only the enterprise payments that enter the national household book."""

from inputs.transition import require


def allocate(rows, payouts):
    # National payoffs already allocated project wages by access to work.
    groups = [r for r in rows if r["people"]]
    for group, cash in zip(groups, payouts, strict=True):
        extra = cash * 1e6 / group["people"]
        for name in ("income_usd_person", "change_usd_person", "after_bills_usd_person"):
            group[name] += extra
        group["plant_return_usd_person"] = extra
    require(
        abs(sum(r["people"] * r["plant_return_usd_person"] for r in groups) / 1e6 - sum(payouts))
        < 1e-7,
        "unassigned ownership cash",
    )
