"""Annual service from metered equipment. No owner, wage policy or demand forecast.

Hours describe the conventional hours of work represented by one workload.
Capacity is in these hours per year. Costs are in USD millions.
"""

from math import isfinite

RESOURCES = ("cash_m", "fx_m", "hours", "gwh", "mm3")


def _check(x, name, fraction=False):
    if type(x) not in (float, int) or not isfinite(x) or x < 0 or (fraction and x > 1):
        raise ValueError(f"Invalid workload {name}")


def quote(spec, demand, stock, year, world, wage, *, order_scale=1, order_demand=None):
    """Price operation first and a one-year delivery order separately.

    A vintage stores its last usable year, standard and substitute capacity.
    Annual chip rationing affects orders. Loss of software affects active service.
    """
    for k in ("chips", "parts", "software"):
        _check(world[k], k, True)
    for k in ("kwh", "imports"):
        _check(world[k], k)
    for k in ("offline", "substitute", "adoption", "downtime", "fx_share"):
        _check(spec[k], k, True)
    for k in (
        "capital",
        "maintenance",
        "setup",
        "support",
        "it_kwh",
        "drive_kwh",
        "litres",
        "alternative_cost",
        "alternative_energy",
        "offline_cost",
    ):
        _check(spec[k], k)
    _check(wage, "wage")
    _check(demand, "demand")
    _check(spec["pue"], "pue")
    life = spec["life"]
    if type(life) is not int or life < 1 or spec["pue"] < 1 or type(year) is not int:
        raise ValueError("Invalid equipment life, year or facility overhead")

    active, retired, old_alt, expiring = [], 0.0, 0.0, 0.0
    total = 0.0
    for last, standard, alternative in stock:
        _check(standard, "stock")
        _check(alternative, "stock")
        if type(last) is not int:
            raise ValueError("Invalid retirement year")
        if last < year:
            retired += standard + alternative
            continue
        total += standard + alternative
        old_alt += alternative
        expiring += standard + alternative if last == year else 0
        active.append((last, standard, alternative))

    # A revised order book affects installation after this period only.
    _check(order_scale, "order scale")
    target = demand if order_demand is None else order_demand
    _check(target, "order demand")
    gap = max(0.0, target * order_scale - total + expiring)
    wanted = spec["adoption"] * gap
    if "tested_hours" in spec:
        _check(spec["tested_hours"], "accepted expansion lot")
        wanted = min(wanted, spec["tested_hours"])
    standard = wanted * world["chips"]
    alternative = (wanted - standard) * spec["substitute"]
    order = standard + alternative
    fee = spec["capital"] * (1 + spec["offline"] * spec["offline_cost"]) / 1e6
    share = spec["fx_share"]
    price = 1 - share + share * world["imports"]

    def materials(regular, other):
        return (regular + spec["alternative_cost"] * other) * fee

    new = materials(standard, alternative)
    stock_cost = materials(total - old_alt, old_alt)
    install = order * spec["setup"]
    investment = dict(
        cash_m=new * price + wage * install / 1e6,
        fx_m=new * share * world["imports"],
        hours=install,
        gwh=0.0,
        mm3=0.0,
    )
    usable = min(demand, total)
    connected = spec["offline"] + (1 - spec["offline"]) * world["software"]
    # Domestically supported vintages can run their own software. Raw
    # materials and specialist parts remain exposed to an interruption.
    managed = spec.get("managed", 0)
    component = spec.get("component_share", 1)
    _check(managed, "managed share", True)
    _check(component, "component share", True)
    local_parts = 1 - component * (1 - world["parts"])
    continuity = connected * world["parts"]
    continuity += managed * (local_parts - continuity)
    attempt = usable * connected * world["parts"] * (1 - spec["downtime"])
    if managed:
        attempt = usable * continuity * (1 - spec["downtime"])
    blend = old_alt / total if total else 0.0
    it = spec["it_kwh"] * ((1 - blend) + spec["alternative_energy"] * blend)
    gwh = attempt * (spec["drive_kwh"] + it * spec["pue"]) / 1e6
    mm3 = attempt * it * spec["litres"] / 1e9
    # Price renewals at the current bid. Maintain existing hardware at
    # its own vintage cost even if new hardware has become much cheaper.
    upkeep_base = stock_cost
    if "installed_capital" in spec:
        _check(spec["installed_capital"], "installed capital")
        upkeep_base = (total - old_alt + spec["alternative_cost"] * old_alt) * (
            spec["installed_capital"] * (1 + spec["offline"] * spec["offline_cost"]) / 1e6
        )
    maintain = upkeep_base * spec["maintenance"]
    repair = maintain * share * managed * (1 - component)
    labour = total * spec["support"]
    operation = dict(
        cash_m=maintain * price + repair * (1 - world["imports"]) + wage * labour / 1e6 + gwh * world["kwh"],
        fx_m=(maintain * share - repair) * world["imports"],
        hours=labour,
        gwh=gwh,
        mm3=mm3,
    )
    return dict(
        active=active,
        installed_h=total,
        retired_h=retired,
        available_h=usable,
        attempt_h=attempt,
        repair_local_m=repair,
        offline_h=usable * (spec["offline"] * world["parts"] * (1 - managed)
                           + managed * local_parts) * (1 - spec["downtime"]),
        order=(year + life, standard, alternative),
        operation=operation,
        investment=investment,
        renewal_m=stock_cost * price + total * spec["setup"] * wage / 1e6,
    )


def ration(quotes, limits):
    """Fund the same fraction of each service, then each order. Never borrow."""
    left = dict(limits)
    funded = {}
    for k in RESOURCES:
        _check(left[k], k)
    for phase in ("operation", "investment"):
        totals = {k: sum(q[phase][k] for q in quotes.values()) for k in RESOURCES}
        for k, amount in totals.items():
            _check(amount, k)
        scale = min([1.0] + [left[k] / v for k, v in totals.items() if v])
        payment = {k: v * scale for k, v in totals.items()}
        for k, amount in payment.items():
            left[k] = max(0, left[k] - amount)
        funded[phase] = payment | {"fraction": scale}
    return funded
