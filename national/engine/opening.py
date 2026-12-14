"""Separate existing municipal claims and dated optional proposals."""

from collections import Counter
from dataclasses import dataclass
from math import isfinite

from inputs.transition import require


@dataclass(frozen=True)
class RailOrder:
    start: int = 2027
    cancel: int | None = None
    construction_years: int = 12
    imported: float = 0.45
    operating_imported: float = 0.15
    workshop_hours: float = 13580

    def __post_init__(self):
        require(type(self.start) is int and self.start >= 2027, "invalid order date")
        require(self.cancel is None or type(self.cancel) is int and self.cancel >= self.start,
                "invalid cancellation date")
        require(type(self.construction_years) is int and self.construction_years > 0
                and 0 <= self.imported <= 1 and 0 <= self.operating_imported <= 1
                and self.workshop_hours >= 0, "invalid construction terms")


def opening_city(existing, order=None, supplier=None):
    rows = []
    for row in existing:
        y = row["year"]
        municipal = sum(row[key] for key in ("unallocated_city_usd", "city_records_host_cost_usd",
                                              "replacement_district_public_cash_usd"))
        capital = running = renewal = power = travel = hours = imports = 0
        if order and order.start <= y and (order.cancel is None or y < order.cancel):
            age = y - order.start - order.construction_years + 1
            if age <= 0:
                capital = supplier["installed_planning_usd_m"] * 1e6 / order.construction_years
                hours = order.workshop_hours
            elif age <= supplier["operating_years"]:
                running = supplier["annual_operations_usd_m"] * 1e6
                power = supplier["annual_grid_gwh"]
                travel = supplier["annual_train_km"]
                renewal = sum(r["usd_m"] * 1e6 for r in supplier["renewals_by_operating_year"]
                              if r["year"] == age)
            imports = (capital + renewal) * order.imported + running * order.operating_imported
        require(all(isfinite(v) and v >= 0 for v in (municipal, capital, running, renewal, power, travel)),
                "negative or invalid city commitment")
        rows.append(dict(row, metropolitan_option="ordered" if order else "existing",
                         municipal_usd=municipal, rail_capital_usd=capital, rail_operations_usd=running,
                         rail_renewal_usd=renewal, rail_train_km=travel, rail_annual_grid_gwh=power,
                         rail_local_workshop_hours=hours, rail_imports_usd=imports,
                         integrated_public_cash_usd=municipal + capital + renewal + running))
    return rows


def headroom(data, year=None):
    rows = data.city.values() if year is None else [data.city[year]]
    return data.g["investment"] - max(
        (r["rail_capital_usd"] + r.get("rail_renewal_usd", 0)) / 1e6 for r in rows
    )


def initial(d):
    debt = d.a["imf"]["debt_bn"] * 1000
    h = d.a["household"]
    ages = d.a["census"]["ages"]
    work = sum(ages[1:]) * h["participation"] * (1 - h["unemployment"])
    return {
        "fund": Counter(),
        "reserves": Counter(),
        "damage": Counter(),
        "operating": Counter(),
        "performance": {},
        "consumption_ratio": 1,
        "equipment": {},
        "receivable": 0,
        "access": 1,
        "wage_cover": 1,
        "supplier": 1,
        "hh_savings": d.p["household_savings_m"],
        "bank_cash": d.p["bank_opening_m"],
        "assets": [],
        "training": [],
        "loans": 0,
        "fx": d.a["imf"]["reserves_bn"] * 1000,
        "debt": debt,
        "rate": d.g["interest"] / debt,
        "arrears": 0,
        "external_gap": 0,
        "buffer": d.p["cash_buffer_m"],
        "users": 0,
        "employment": work,
        "employment0": work,
        "ages": ages,
        "stock": 0,
        "project_jobs": 0,
    }
