"""Test the complete offer to an anonymous household within one place and month."""

from inputs.transition import require
from .catalogue import check
from .fieldwork import record, unique
from .markets import identity

ESSENTIALS = (
    "food",
    "clothing",
    "housing",
    "water",
    "electricity",
    "care",
    "health",
    "transport",
    "education",
)


def local_checks(run, observations):
    """Do not impute joint access by crossing two independent national totals."""
    areas = {(r["year"], r["area"]) for r in run["programme_regions"]}
    groups = {(r["year"], r["month"], r["group"]) for r in run["programme_statements"]}
    seen, slots, rows = set(), set(), []
    for home in observations:
        record(
            home,
            """household year month area group unconditional_iqd
            may_decline_work may_decline_purchases services""",
        )
        year, month = home["year"], home["month"]
        require(
            (year, home["area"]) in areas and (year, month, home["group"]) in groups,
            "unknown region or household group for this month",
        )
        key = (year, month, identity(home["household"]))
        require(key not in seen, "repeated household month")
        seen.add(key)
        risks = []
        for right in ("may_decline_work", "may_decline_purchases"):
            require(type(home[right]) is bool, "missing freedom to decline")
            if not home[right]:
                risks.append(right)
        missing, bill, refused = [], 0, []
        services = home["services"]
        require(
            isinstance(services, dict) and not services.keys() - set(ESSENTIALS), "unknown essential"
        )
        for name in ESSENTIALS:
            offer = services.get(name)
            if offer is None:
                missing.append(name)
                continue
            record(
                offer,
                """reference unit needed reserved price_iqd wait_days agreed_days
                             reachable quality_ok declined""",
            )
            unique(slots, offer["reference"])
            identity(offer["unit"])
            for field in ("needed", "reserved", "price_iqd", "wait_days", "agreed_days"):
                check(offer[field], field)
            for field in ("reachable", "quality_ok", "declined"):
                require(type(offer[field]) is bool, "invalid service decision")
            if offer["needed"] == 0:
                continue
            # Refusing a purchase neither erases the price test nor counts as a delivery.
            bill += offer["price_iqd"] * offer["needed"]
            if offer["declined"]:
                refused.append(name)
            if offer["reserved"] < offer["needed"]:
                risks.append(name + " capacity")
            if offer["wait_days"] > offer["agreed_days"]:
                risks.append(name + " waiting time")
            for field in ("reachable", "quality_ok"):
                if not offer[field]:
                    risks.append(name + " " + field)
        gap = max(0, bill - check(home["unconditional_iqd"], "unconditional household budget"))
        if gap:
            risks.append("joint cost")
        rows.append(
            dict(
                year=year,
                month=month,
                area=home["area"],
                group=home["group"],
                offer="short" if risks else "unknown" if missing else "accessible",
                known_bill_iqd=bill,
                known_gap_iqd=gap,
                failed=risks,
                unknown=missing,
                declined=refused,
            )
        )
    return rows
