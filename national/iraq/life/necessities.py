"""Illustrative physical orders within the current unconditional issue.

These are model bundles, not measurements of food quality, actual items
received, or adequate nutrition. Only contemporaneous Iraqi sales qualify.
"""

from collections import defaultdict
from math import fsum, isfinite

from inputs.transition import require
from .catalogue import DESIGN, read

LINES = {line["category"]: line for line in read("necessities")}


def minimum_order(shares):
    """Minimum real USD per resident that buys the protected quantities at this mix."""
    values = []
    for name, line in LINES.items():
        weight = shares[DESIGN["householdTypes"].index(name)]
        require(weight > 0, "protected category missing from the basic order")
        values.append(line["monthly_units"] * line["unit_usd_2024"] / weight)
    return max(values)


def stock_value(schedule, year, month):
    """Convert dated physical offers in millions of units to constant USD millions."""
    if not schedule:
        return {}
    return {
        DESIGN["householdTypes"].index(name): units * LINES[name]["unit_usd_2024"]
        for name, units in schedule.get(f"{int(year)}-{int(month):02d}", {}).items()
    }


def deliveries(months, statements, batches, fx, schedule):
    """Allocate each matched batch using the same rights as Residents.deliver."""
    households = defaultdict(list)
    for h in statements:
        households[h["year"], h["month"]].append(h)
    for m, batch in zip(months, batches, strict=True):
        when = m["year"], m["month"]
        require(abs(fsum(batch) - m["current_issue_m"]) < 1e-6, "unmatched basic issue")
        for category, line in LINES.items():
            invoice = batch[DESIGN["householdTypes"].index(category)]
            unit = line["unit_usd_2024"] * fx * m["retail_price"]
            allocated = 0
            stock = (schedule or {}).get("%d-%02d" % when, {}).get(category)
            if stock is not None:
                require(invoice / (unit / fx) <= stock + 1e-6, "sale exceeded physical stock")
            for h in households[when]:
                # No wages, transfers, old claims, optional issue or savings.
                amount = (
                    invoice * h["entitlement_iqd"] / m["guarantee_due_m"] if m["guarantee_due_m"] else 0
                )
                allocated += amount * h["people"] / fx / 1e6
                units = amount / unit
                required = line["monthly_units"]
                yield dict(
                    year=m["year"],
                    month=m["month"],
                    group=h["group"],
                    people=h["people"],
                    category=category,
                    unit=line["unit"],
                    required_units=required,
                    national_offer_m_units=stock,
                    unit_iqd=unit,
                    current_order_iqd=amount,
                    local_units=units,
                    short_units=max(0, required - units),
                    household_access="unknown",
                )
            require(abs(invoice - allocated) < 1e-6, "basic line allocated more or less than once")


def check_goods(run, people):
    """Check each group and month separately. An absent record cannot pass."""
    missing = defaultdict(set)
    unknown = set()
    annual = {(r["year"], r["category"]): r for r in run["uses"] if r["payer"] == "household"}
    indexed = {}
    for r in run.get("programme_necessities", ()):
        when = r["year"], r["month"]
        key = when, r["group"], r["category"]
        require(
            when in people
            and r["group"] in people[when]
            and r["category"] in LINES
            and key not in indexed,
            "invalid or duplicate basic delivery",
        )
        indexed[key] = r
    for when, groups in people.items():
        for group in groups:
            for name, line in LINES.items():
                row = indexed.get((when, group, name))
                posted = annual.get((when[0], name))
                if row is None or posted is None:
                    unknown.add(when)
                    missing[when, group].add(name)
                    continue
                units = row["local_units"]
                require(
                    isfinite(units)
                    and units >= 0
                    and row["unit_iqd"] > 0
                    and row["people"] == groups[group]["people"]
                    and row["unit"] == line["unit"]
                    and row["required_units"] == line["monthly_units"],
                    "invalid basic quantity",
                )
                paid_units = row["current_order_iqd"] / row["unit_iqd"]
                if (
                    min(units, paid_units) + 1e-9 < line["monthly_units"]
                    or min(posted["use_bn"], posted["basic_delivery_bn"]) <= 0
                ):
                    missing[when, group].add(name)
    short = {date for date, group in missing}
    first = min(short) if short else None
    return missing, dict(
        goods_short_months=len(short),
        goods_unknown_months=len(unknown),
        first_goods_short="%d-%02d" % first if first else "",
        first_missing_goods=" | ".join(
            sorted({name for (when, _), lines in missing.items() if when == first for name in lines})
        ),
    )
