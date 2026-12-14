"""Validate imported evidence, geographic coverage and optional commitments."""

from math import isclose

import drivers
from engine.opening import headroom
from inputs.transition import check as check_balance, require, validate_inputs


def check(row):
    if "desal_mm3" in row:
        require(min(row["desal_mm3"], row["reused_mm3"]) >= 0, "negative supplemental supply")
        row = row | {"reused_mm3": row["reused_mm3"] + row["desal_mm3"]}
    check_balance(row)


def validate(data):
    p, t = data.p, data.t
    require(p["paths"].keys() <= p["scenarios"].keys(), "unknown scenario path")
    for paths in p["paths"].values():
        drivers.schedule(data, paths)
    validate_inputs(data.sources, p, t, data.host, *([data.rail] if data.rail else []))
    require(
        set(data.sources)
        >= {
            "imf",
            "cbi24",
            "cbi25",
            "cbi_report",
            "household",
            "energy",
            "census",
            "food",
            "water",
            "city",
            "design",
        },
        "missing sources",
    )
    require(0 < t["kri_twh"] <= data.a["energy"]["kri_2024_upper_twh"], "KRI power ceiling")
    require(0 < t["yield"] <= 1 and 0 <= t["grid_loss"] <= 1, "physical factors")
    require(
        all(0 < s[3] <= 1 and s[1] > 0 and s[0] > 0 for s in t["storage"].values()),
        "storage parameters",
    )
    require(
        len({r["area"] for r in data.areas}) == 18
        and sum(r["residents"] for r in data.areas)
        == sum(data.a["census"]["ages"])
        == data.a["census"]["people"]
        and sum(r["rural"] for r in data.areas) == data.a["census"]["rural"],
        "census coverage",
    )
    require(
        0 <= p["annual_ceiling_m"] <= headroom(data),
        "capital ceiling",
    )
    require(
        isclose(sum(p["allocation"].values()), 1)
        and isclose(sum(p["earlier_allocation"].values()), 1)
        and isclose(sum(r[0] for r in p["tasks"].values()), 1),
        "AI shares",
    )
    require(
        0 <= p["contract_limit"] <= 1
        and 0 <= p["commissioning"] <= 1
        and min(p["household_savings_m"], p["bank_inflow_m"], p["bank_opening_m"]) >= 0,
        "invalid funding",
    )
    require(0 <= p["reinvestment"] + p["reserve_share"] <= 1, "retention")
    for name, weights in p["packages"].items():
        require(
            set(weights) <= data.industries.keys()
            and (not weights or isclose(sum(weights.values()), 1) and min(weights.values()) >= 0),
            name + " weights",
        )
    require(
        0 < data.p["training_share"] + data.p["overlap_share"] + data.p["protection_share"] < 1,
        "transition shares",
    )
    require(
        all(0 <= r["vulnerability"] <= 1 and r["residents"] >= r["rural"] >= 0 for r in data.areas),
        "geography",
    )
    for r in data.industries.values():
        require(
            0 <= r["import_share"] <= 1
            and 0 <= r["recovery"] <= 1
            and r["market_m"] >= 0
            and (r["life_y"] > 0 or r["id"] in ("roof", "pet", "hdpe", "battery")),
            r["id"] + " industry inputs",
        )
    if not data.historical:
        require(
            all(
                row["municipal_usd"] + row["rail_operations_usd"] <= data.g["services"] * 1e6
                for row in data.city.values()
            ),
            "city service commitments exceed budget",
        )
        return
    for year in range(2047, 2052):
        row = data.city[year]
        due = sum(
            r["usd_m"] for r in data.rail["renewals_by_operating_year"] if r["year"] == year - 2038
        )
        for field, expected in [
            ("rail_renewal_usd", due * 1e6),
            ("rail_train_km", data.rail["annual_train_km"]),
            ("rail_operations_usd", data.rail["annual_operations_usd_m"] * 1e6),
        ]:
            require(isclose(row[field], expected, abs_tol=1e-6), "rail lifecycle mismatch")
    for row in data.city.values():
        construction = row["year"] < 2039
        capital = data.rail["installed_planning_usd_m"] * 1e6 / 12 if construction else 0
        grid = 0 if construction else data.rail["annual_grid_gwh"]
        require(
            isclose(row["rail_capital_usd"], capital, rel_tol=0, abs_tol=0.01)
            and isclose(row["rail_annual_grid_gwh"], grid, rel_tol=0, abs_tol=1e-6),
            "Baghdad rail schedule differs from full costed network",
        )
        require(
            row["metropolitan_option"] == "metro_12y" and row["district_option"] == "current",
            "wrong Baghdad case",
        )
        require(
            abs(
                row["source_public_cash_usd"]
                - row["removed_district_environmental_cash_usd"]
                + row["replacement_district_public_cash_usd"]
                - row["integrated_public_cash_usd"]
            )
            < 0.01,
            "city overlap",
        )
