"""Portfolio choice and delivery. Values are arrays of designs × areas × options."""

import numpy as np

from atlas.design import LABELS
from atlas.physical import ratio, sum_place, totals
from atlas.register import IDS, OPTIONS
from inputs.transition import require

M, G, W, R, F, L, C, H, E, A, S, V = (
    IDS.index(name)
    for name in (
        "maintain",
        "grid",
        "water",
        "repair",
        "food",
        "learn",
        "care",
        "heritage",
        "restore",
        "automation",
        "shade",
        "conserve",
    )
)


def prepare(places, designs, p):
    """Locate demand using inherited activity, missing-data proxies and service gaps."""

    def field(k):
        return np.array([x[k] for x in places], dtype=float)

    def col(k):
        return np.array([[x[k]] for x in designs], dtype=float)

    options = [o | p["technologies"].get(o["id"], {}) for o in OPTIONS]
    u = {
        key: np.array([o[key] for o in options])
        for key, v in options[0].items()
        if type(v) in (int, float)
    }
    u["fx"] = u["import_pct"] / 100
    pop = field("residents") / 1e6
    risk = field("cvi")
    hours = field("grid_hours_day") / 24
    piped = field("piped_drinking_share")
    jobs = field("employment_ratio")
    # Historical employment is a skills exposure anchor, not an idle labour reserve.
    technical = (
        field("manufacturing_share")
        + field("utilities_share")
        + field("construction_share")
    )
    skill = (
        pop
        * 0.64e6
        * jobs
        * field("hours")
        * field("work_weeks_month")
        * field("work_months_year")
        * technical
        * p["skill_offer"]
    )
    grain = np.where(
        np.isnan(field("wheat_t")),
        field("rural") * p["missing_grain_t_per_rural"],
        field("wheat_t"),
    )
    irrigated = np.where(
        np.isnan(field("wheat_irrigated_t")), grain * 0.5, field("wheat_irrigated_t")
    )
    firms = np.where(
        np.isnan(field("large_establishments")), pop * 18, field("large_establishments")
    )
    site = np.array([1 if x["wetland"] else 0 for x in places])
    culture = np.array([1 if x["heritage"] else 0 for x in places])
    # Maximum useful installed programme units. Existing plants never count as new purchases.
    caps = np.stack(
        [
            pop * 34 + firms * 0.2,
            pop * 135 * (1.4 - hours),
            pop * 58 * (1.25 - piped * 0.5),
            pop * 16 + firms * 0.45,
            grain / 6300,
            pop * 29 * (1 + field("unemployment")),
            pop * 75 * (1.15 - field("participation_female")),
            pop * 16 + 22 * culture,
            pop * 7 + 105 * site,
            pop * 65,
            pop * 45 * (0.7 + risk),
            pop * 6 + 36 * site,
        ],
        axis=1,
    )
    # Each cluster has a local speciality. The remaining options compete across every area.
    local = np.array(
        [[1.7 if LABELS[x["cluster"]] == key else 1.0 for key in IDS] for x in places]
    )
    location = np.array([p["location"].get(x["id"], 1.0) for x in places])
    weights = np.array([[d["weight"].get(k, 0) for k in IDS] for d in designs])[
        :, None, :
    ]
    dates = np.array([[d["start"].get(k, 9999) for k in IDS] for d in designs])[
        :, None, :
    ]
    bids = (
        weights
        * local
        * location[None, :, None]
        * (1 + col("geo")[:, :, None] * (risk[None, :, None] - 0.5))
    )
    exposure = field("road_km") * (1 - 0.35 * field("rail_share"))
    regions = np.array([x["cluster"] for x in places])
    electricity = field("sales_mwh")
    electricity = np.where(np.isnan(electricity), pop * 1.6e6, electricity)
    areas = {
        "pop": pop,
        "share": pop / pop.sum(),
        "grid": hours,
        "pipe": piped,
        "risk": risk,
        "grain": grain,
        "irrigated": irrigated,
        "cap": caps,
        "skills": skill,
        "route": exposure,
        "pool": electricity / electricity.sum(),
        "solar": field("sunlight") * 365 * p["solar_ratio"],
        "winter": field("winter") / field("sunlight"),
        "shade": field("shade_kwh"),
        "culture": culture,
        "site": site,
        "metro": regions == "metro",
        "cluster": regions,
        "basin": np.array([x["basin"] for x in places]),
        "suit": bids,
        "dates": dates,
        "tech": col("tech"),
        "shared": col("shared"),
        "loan": col("loan"),
        "willing": col("willing"),
    }
    return u, areas


def acquire(u, z, p, a, stock, expired, skills, space, cash, room, land, recovered):
    """Order only what can be funded, built and imported. Renewals compete with new bids."""
    cost = u["cost_m"] * a["cost"] * (1 + z["route"][:, None] * 0.00012)
    price = cost * (1 + p["decommission"])
    # Earlier equipment can be replaced, never both maintained and newly bought at expiry.
    head = np.maximum(0, z["cap"] - stock)
    priority = z["suit"] * (z["dates"] <= a["year"])
    ask = head * priority
    if p["flexible"]:
        ask += np.minimum(head, expired) * priority * 4
    costed = totals(ask * price)
    demand = ask * ratio(space, costed)[:, :, None]
    demand = np.minimum(demand, head)
    skilled = ratio(skills, (demand * u["skills_h"]).sum(axis=2))
    land_cover = ratio(land, (demand * u["land_ha"]).sum(axis=2))
    local = np.minimum(skilled, land_cover)
    before = demand * local[:, :, None]
    gross = totals(before * price)
    line = np.minimum(room, gross * z["loan"])
    fx = totals(before * cost * u["fx"])
    tonnes = totals(before * u["material_t"])
    finance = np.minimum(
        ratio(cash + line, gross), ratio(cash, gross * (1 - z["loan"]))
    )
    currency = ratio(p["imports_m"], fx)
    material = ratio(p["materials_t"] + sum_place(recovered), tonnes)
    scale = np.minimum.reduce([finance, currency, material])
    bought = before * scale[:, :, None]
    bill = (bought * price).sum(axis=2)
    capex = (bought * cost).sum(axis=2)
    borrow = bill * np.minimum(z["loan"], ratio(room, sum_place(bill)))
    imports = (bought * cost * u["fx"]).sum(axis=2)
    materials = (bought * u["material_t"]).sum(axis=2)
    reused = materials * ratio(sum_place(recovered), sum_place(materials))
    require(
        np.all(sum_place(materials - reused) <= p["materials_t"] + 1e-6),
        "unfunded material",
    )
    require(
        np.all(sum_place(bill - borrow) <= cash + 1e-6)
        and np.all(sum_place(borrow) <= room + 1e-6),
        "funding exceeded",
    )
    require(np.all(sum_place(imports) <= p["imports_m"] + 1e-6), "imports exceeded")
    require(
        np.all((bought * u["skills_h"]).sum(axis=2) <= skills + 1e-5), "labour exceeded"
    )
    return {
        "units": bought,
        "bill": bill,
        "capex": capex,
        "borrow": borrow,
        "imports": imports,
        "materials": materials,
        "reused": reused,
        "requested": (demand * price).sum(axis=2),
        "construction": (bought * u["skills_h"]).sum(axis=2),
        "skills": skilled,
        "land": land_cover,
        "cash": finance,
        "currency": currency,
        "material": material,
        "disposal": bill - capex,
        "price": price,
        "bids": (demand * price),
    }
