"""Independent fiscal, water and workshop constraints. Currency units never pool."""

import csv
import json

from .. import DESIGN, checked

IQD = json.loads(checked("inputs/anchors.json"))["imf"]["iqd_per_usd"]


def fiscal(loss):
    if not 0 <= loss <= 1:
        raise ValueError("Oil receipts loss must be a fraction")
    (december,) = (
        r
        for r in csv.DictReader(checked("inputs/cbi_budget.csv").splitlines())
        if (r["year"], r["month"]) == ("2025", "12")
    )
    lost = int(december["oil_mineral_ytd_m_iqd"]) * loss
    return dict(
        loss_trillion=lost / 1e6,
        investment_ratio=lost / int(december["investment_ytd_m_iqd"]),
        deficit_trillion=(lost - int(december["balance_ytd_m_iqd"])) / 1e6,
    )


def desalination(m3_day, available_twh, p=DESIGN["water"]):
    if min(m3_day, available_twh) < 0:
        raise ValueError("Negative water capacity or available power")
    capacity = m3_day * p["days"] * p["availability"]
    required = capacity * p["kwh_per_m3"] / 1e9
    used = min(required, available_twh)
    gross = used * 1e9 / p["kwh_per_m3"]
    return dict(required_twh=required, used_twh=used, delivered_mm3=gross * (1 - p["loss"]) / 1e6)


def workshop(
    opening_usd=None, export_usd=None, parts_usd=None, import_usd=None, p=DESIGN["workshop"]
):
    """Enumerate prepaid export orders. Repair first, then backfill from abroad."""
    opening, export, parts, replacement = (
        p[name] if value is None else value
        for name, value in (
            ("opening_usd", opening_usd),
            ("export_usd", export_usd),
            ("parts_usd", parts_usd),
            ("import_usd", import_usd),
        )
    )
    local, need, cap = p["local_usd"], p["need"], p["capacity"]
    if (
        any(type(v) is not int for v in (opening, export, parts, replacement))
        or opening < 0
        or parts <= 0
        or min(export, replacement) < local
        or parts > local
    ):
        raise ValueError("Expected whole USD, positive parts ≤ local price ≤ exports and imports")

    def settle(exports):
        usd = opening + exports * (export - parts)
        domestic = min(need, cap - exports, usd // parts, p["budget_iqd"] // (local * IQD))
        usd -= domestic * parts
        paid = domestic * local * IQD
        imports = min(
            need - domestic, usd // replacement, (p["budget_iqd"] - paid) // (replacement * IQD)
        )
        paid += imports * replacement * IQD
        receipts = exports * export + domestic * local
        return dict(
            exports=exports,
            domestic=domestic,
            imports=imports,
            served=domestic + imports,
            public_iqd=paid,
            usd_left=usd - imports * replacement,
            surplus_iqd=(receipts - (domestic + exports) * parts) * IQD - p["fixed_iqd"],
        )

    limit = min(cap, p["foreign_limit"])
    # Reserving slots before funding parts can leave those slots unused.
    reserved = min(limit, max(0, cap - need))
    best = max(
        (settle(x) for x in range(limit + 1)),
        key=lambda r: (r["served"], -r["public_iqd"], r["usd_left"], r["surplus_iqd"]),
    )
    return dict(commercial=settle(limit), reserved=settle(reserved), adaptive=best)
