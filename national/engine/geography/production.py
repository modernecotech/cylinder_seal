"""Iraqi crop and industrial survey estimates plus selected USGS facility capacities.

See PRODUCTION.md for coverage and provenance. Preserve blanks across joins.
The federal and facility sources have different geographic coverage.
"""

import csv
from collections import Counter
from pathlib import Path

from engine import NATIONAL

PATH = (NATIONAL / "atlas" / "production.csv")
FACILITIES = PATH.with_name("production_facilities.csv")
AREAS = PATH.parent.parent / "inputs" / "governorates.csv"

# Published subtotals in the original units. These only cover the reporting areas.
TOTALS = {
    "wheat_t": 5_234_171,
    "wheat_donum": 8_177_177,
    "wheat_harvested_donum": 8_119_181,
    "wheat_irrigated_t": 4_194_688,
    "wheat_irrigated_donum": 5_036_089,
    "wheat_rainfed_t": 1_039_483,
    "wheat_rainfed_donum": 3_141_088,
    "barley_t": 164_495,
    "barley_donum": 740_859,
    "wheat_2023_t": 4_247_726,
    "wheat_2023_donum": 8_419_850,
    "barley_2023_t": 105_903,
    "barley_2023_donum": 2_344_326,
    "large_establishments": 941,
    "large_paid_workers": 151_351,
    "large_unpaid_workers": 676,
    "large_payroll_iqd_thousand": 1_644_774_310,
    "large_output_iqd_thousand": 13_937_675_666,
    "large_inputs_iqd_thousand": 9_067_512_142,
    "large_sales_iqd_thousand": 15_628_326_118,
}


def _number(cell, key):
    if not cell or not cell.isascii() or not cell.isdecimal():
        raise ValueError(f"expected a nonnegative whole number for {key}")
    return int(cell)


def _survey(path, regions):
    results, sums = {}, Counter()
    with Path(path).open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ["area", *TOTALS]:
            raise ValueError("unexpected production fields")
        for raw in rows:
            area = raw.pop("area")
            if area not in regions or area in results or None in raw:
                raise ValueError(f"invalid or duplicate production area {area}")
            row = {}
            for key, value in raw.items():
                missing = regions[area] == "KRI" or (
                    area == "Basra" and key in ("barley_t", "barley_donum")
                )
                if missing:
                    if value != "":
                        raise ValueError(f"expected a coverage gap for {area} {key}")
                    x = None
                else:
                    x = _number(value, key)
                    sums[key] += x
                if key.endswith("_donum"):
                    key = key.removesuffix("_donum") + "_ha"
                    x = x / 4 if x is not None else None
                elif key.endswith("_iqd_thousand"):
                    key = key.removesuffix("_thousand") + "_m"
                    x = x / 1000 if x is not None else None
                row[key] = x
            if row["wheat_t"] is not None:
                for unit in ("t", "ha"):
                    if row["wheat_" + unit] != (
                        row["wheat_irrigated_" + unit] + row["wheat_rainfed_" + unit]
                    ):
                        raise ValueError(
                            f"wheat by irrigation method disagrees in {area}"
                        )
                if row["wheat_harvested_ha"] > row["wheat_ha"]:
                    raise ValueError(f"harvest exceeds planted area in {area}")
            results[area] = row
    if results.keys() != regions.keys() or dict(sums) != TOTALS:
        raise ValueError("incomplete geography or inconsistent reporting-area totals")
    return results


def _capacity(path, regions):
    """Keep shared capacity together. Only assign it when the whole group is local."""
    seen = set()
    capacity = Counter()
    with Path(path).open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != [
            "id",
            "product",
            "operator",
            "plant_or_group",
            "areas",
            "capacity_t",
        ]:
            raise ValueError("unexpected facilities fields")
        for r in rows:
            code, product = r["id"], r["product"]
            if (
                not code
                or code in seen
                or None in r
                or None in r.values()
                or not r["operator"]
                or not r["plant_or_group"]
                or product not in ("cement", "steel")
            ):
                raise ValueError(f"invalid or duplicate capacity entry {code}")
            seen.add(code)
            tonnes = _number(r["capacity_t"], code)
            areas = r["areas"].split("|") if r["areas"] else []
            if len(set(areas)) != len(areas) or not set(areas) <= regions.keys():
                raise ValueError(f"invalid facility location for {code}")
            if len(areas) == 1:
                capacity[areas[0], product] += tonnes
    return capacity


def load(path=PATH, facilities=FACILITIES):
    """Return one record per census area. Unsuffixed years denote 2024."""
    with AREAS.open(encoding="utf-8", newline="") as stream:
        regions = {r["area"]: r["account"] for r in csv.DictReader(stream)}
    rows = _survey(path, regions)
    capacity = _capacity(facilities, regions)
    for area, row in rows.items():
        for product in ("cement", "steel"):
            row[product + "_capacity_t"] = capacity.get((area, product))
    return rows
