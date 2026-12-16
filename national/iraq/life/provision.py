"""Order additional public services against measured shortages and paid resources."""

from math import fsum

from engine.social import services
from inputs.transition import require


def care_offer(
    contracts, book, row, order, actual, spare, p, a, assisted, fx, power, factor, accessible
):
    """Price only uncovered care. The regular order retains all its inputs.

    The service engine quotes per adult per year. Here paid hours and cash
    are in millions per month until the final conversion to clock hours.
    """
    care = [(r, w) for r, w in contracts.lines if r["family"] == "care"]
    original = {r["id"]: r["paid_h"] + r["volunteer_h"] for r, _ in care}
    need = contracts.needs * 52 * factor
    base = order["services"].get("care", 0) * actual
    # Access is an upper bound, not evidence of an individual receiving care.
    reach = min(1, accessible / book.service_target) if book.service_target else 0
    gap = max(0, need * reach - base)
    # Do not demand new volunteer shifts. Use willing paid staff remaining
    # after learning, culture, ecology and the original care programme.
    terms = p | dict(care=1, care_budget=1, local=0, paid_cover=1, cover_all=True, payroll_only=True)
    inputs = (care, terms, a, assisted)
    args = (gap / (52 * factor), 0, power, True)
    quote = services.operate(*inputs, 0, *args, prepaid_staff=True)
    proposal = services.operate(*inputs, quote["requested"], *args, prepaid_staff=True)
    # Staff can opt to take a share of the work avoided on *delivered*
    # additional services as time off. Quote both hours per unit, then
    # scale both by the same fill, including when a non-labour input binds.
    choice = book.policy.routine_time_off
    rest = choice * fsum(line.get("routine_h", 0) for line in proposal["lines"]) * factor
    staff = spare / 1e6
    available = dict(
        treasury=(row["care_room_m"], proposal["cost"] * factor),
        staff=(staff, proposal["work"] * 52 * factor + rest),
        imports=(max(0, fx - order["imports"] * actual), proposal["imports"] * factor),
        energy=(max(0, power * factor - order["energy"] * actual), proposal["energy"] * factor),
        water=(
            max(0, a["wet"] * p["water"] * factor - order["water"] * actual),
            proposal["water"] * factor,
        ),
    )
    if p["materials"] is not None:
        available["materials"] = (
            max(0, p["materials"] / a["cost"] * factor - order["materials"] * actual),
            proposal["materials"] * factor,
        )
    ratios = {k: services.coverage(have, want) for k, (have, want) in available.items()}
    limiting = min(ratios, key=ratios.get)
    fill = ratios[limiting]
    rows = []
    for line in proposal["lines"]:
        rows.append(
            {
                k: v if k == "id" else v * factor * (1 if k == "ordered" else fill)
                for k, v in line.items()
            }
        )

    def total(key):
        return fsum(r[key] for r in rows)

    extra = fsum(r["delivered"] * original[r["id"]] for r in rows)
    require(extra <= gap + 1e-6 and total("voluntary_h") < 1e-6, "invalid extra care")
    deferred = book.policy.care_after_opening and not book.factory_open
    return rows, dict(
        **(dict(extra_care_routine_h=total("routine_h") * 1e6,
                care_time_off_h=rest * fill * 1e6) if choice else {}),
        care_need_h=need * 1e6,
        base_care_h=base * 1e6,
        extra_care_h=extra * 1e6,
        care_gap_h=max(0, need - base - extra) * 1e6,
        extra_care_limit="opening" if deferred else limiting if fill < 1 - 1e-8 else proposal["limit"],
        extra_care_bid_m=quote["requested"] * factor,
        extra_care_m=total("cash"),
        extra_care_fx_m=total("imports"),
        extra_care_staff_h=total("paid_h") * 1e6,
        extra_care_gwh=total("power_kwh"),
        extra_care_mm3=total("water_m3"),
        extra_care_material_t=total("material_kg") * 1000,
    )
