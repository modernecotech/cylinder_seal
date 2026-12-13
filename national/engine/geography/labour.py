"""Governorate observations from Iraq IHSES3 and LFS. See LABOUR.md for denominators."""

import csv
from math import fsum, isfinite
from pathlib import Path

from engine import NATIONAL

PATH = (NATIONAL / "atlas" / "labour.csv")
AREAS = PATH.parent.parent / "inputs" / "governorates.csv"
# Survey table 4-28, including households which did not use the public grid.
GRID = {
    "grid_unused": (0, 0),
    "grid_1_2": (1, 2),
    "grid_3_4": (3, 4),
    "grid_5_7": (5, 7),
    "grid_8_11": (8, 11),
    "grid_12_15": (12, 15),
    "grid_16_19": (16, 19),
    "grid_20_23": (20, 23),
    "grid_24h_share": (24, 24),
}
LIMITS = {
    "hours": 168,
    "work_days_week": 7,
    "work_weeks_month": 5,
    "work_months_year": 12,
}
COUNTS = [
    "sample_households",
    "population_15plus_2021",
    "employed_2021",
    "unemployed_2021",
    "public_jobs_2021",
    "private_jobs_2021",
]
MONEY = ["income_household", "income_person", "spend_person", "food_person"]
FRACTIONS = [
    *GRID,
    "unemployment",
    "unemployment_female",
    "unemployment_male",
    "participation",
    "participation_female",
    "participation_male",
    "hours_90plus_share",
    "private_share",
    "public_share",
    "government_share",
    "construction_share",
    "utilities_share",
    "manufacturing_share",
    "agriculture_share",
    "health_social_share",
    "education_share",
    "improved_drinking_share",
    "ro_drinking_share",
    "pipe_yard",
    "pipe_indoor",
    "shared_generator_unused",
    "private_generator_unused",
    "participation_2021",
    "unemployment_2021",
    "inactive_male_2021",
    "inactive_female_2021",
    "neet_2021",
]
FIELDS = {
    "area",
    *LIMITS,
    *COUNTS,
    *(f"{key}_thousand_iqd_month" for key in MONEY),
    *(f"{key}_pct" for key in FRACTIONS),
}


def _grid(row):
    # Use published rounded bins as weights. Do not add overlapping generator hours.
    if any(row[key] is None for key in GRID):
        return {"grid_hours_day": None, "grid_hours_low": None, "grid_hours_high": None}
    total = fsum(row[key] for key in GRID)
    if abs(total - 1) > 0.00451:  # nine cells each rounded to 0.1 percentage point
        raise ValueError("grid bands must sum to 100% within rounding")
    low, high = (
        fsum(row[key] * limits[i] for key, limits in GRID.items()) / total
        for i in (0, 1)
    )
    return {
        "grid_hours_day": (low + high) / 2,
        "grid_hours_low": low,
        "grid_hours_high": high,
    }


def _parse(raw):
    row = {}
    for key in FRACTIONS:
        raw_pct = raw[key + "_pct"]
        rate = float(raw_pct) / 100 if raw_pct else None
        if rate is not None and not 0 <= rate <= 1:
            raise ValueError(f"invalid percentage for {key}")
        row[key] = None if rate is None else round(rate, 8)
    for key in MONEY:
        amount = raw[key + "_thousand_iqd_month"]
        row[key + "_iqd_month"] = float(amount) * 1000 if amount else None
    for key in COUNTS:
        row[key] = int(raw[key]) if raw[key] else None
    for key in LIMITS:
        row[key] = float(raw[key]) if raw[key] else None

    for key, value in row.items():
        if value is not None and not (
            isfinite(value) and 0 <= value <= LIMITS.get(key, float("inf"))
        ):
            raise ValueError(f"invalid {key}")
    row.update(_grid(row))

    def derive(target, keys, function):
        values = [row[k] for k in keys]
        row[target] = None if None in values else function(*values)

    for sector in ("private", "public"):
        derive(
            sector + "_share_2021",
            (sector + "_jobs_2021", "employed_2021"),
            lambda n, total: n / total if total else None,
        )
    for suffix in ("", "_2021"):
        derive(
            "employment_ratio" + suffix,
            ("participation" + suffix, "unemployment" + suffix),
            lambda active, unemployed: active * (1 - unemployed),
        )
    for name in ("private", "shared"):
        derive(
            name + "_generator_share",
            (name + "_generator_unused",),
            lambda x: round(1 - x, 8),
        )
    for sex in ("female", "male"):
        derive(
            "participation_" + sex + "_2021",
            ("inactive_" + sex + "_2021",),
            lambda x: round(1 - x, 8),
        )
    derive(
        "piped_drinking_share",
        ("pipe_indoor", "pipe_yard"),
        lambda x, y: round(x + y, 8),
    )
    if row["piped_drinking_share"] is not None and row["piped_drinking_share"] > 1:
        raise ValueError("overlapping drinking water shares")
    return row


def load(path=PATH):
    """Return survey values keyed by area. Rates are fractions. Empty cells stay None."""
    with AREAS.open(encoding="utf-8", newline="") as source:
        expected = {r["area"] for r in csv.DictReader(source)}
    rows = {}
    with Path(path).open(encoding="utf-8", newline="") as source:
        records = csv.DictReader(source)
        header = records.fieldnames or ()
        if set(header) != FIELDS or len(header) != len(FIELDS):
            raise ValueError("invalid survey fields")
        for raw in records:
            area = raw.pop("area")
            if (
                area not in expected
                or area in rows
                or None in raw
                or None in raw.values()
            ):
                raise ValueError(f"invalid survey row for {area!r}")
            try:
                rows[area] = _parse(raw)
            except ValueError as exc:
                raise ValueError(f"{area}: {exc}") from exc
    if set(rows) != expected:
        raise ValueError("incomplete governorate coverage")
    return rows
