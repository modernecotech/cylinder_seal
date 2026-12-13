"""Build the versioned governorate inventory offline. Cross-reference rows are non-additive."""

import argparse
import csv
import io
from collections import defaultdict
from math import isfinite
from pathlib import Path

from atlas import labour, production

ROOT = Path(__file__).resolve().parent
INPUTS = ROOT.parent / "inputs"
DEST = ROOT / "inventory.csv"
VERSION = "1"
COLUMNS = (
    "version",
    "kind",
    "location",
    "domain",
    "field",
    "value",
    "unit",
    "status",
    "source",
    "year",
    "uncertainty",
    "reference",
    "source_doc",
)
MINERALS = "USGS Iraq Minerals Yearbook facilities table"
METADATA = "../inputs/sources.json"
BANDS = (
    "JAN",
    "FEB",
    "MAR",
    "APR",
    "MAY",
    "JUN",
    "JUL",
    "AUG",
    "SEP",
    "OCT",
    "NOV",
    "DEC",
    "ANN",
)


def _read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _record(
    location,
    domain,
    field,
    value,
    unit,
    status,
    source,
    year,
    note,
    document,
    reference="",
    kind="area",
):
    if value is None or value == "":
        status = "unknown"
    elif isinstance(value, float) and not isfinite(value):
        raise ValueError(f"invalid value for {location} {field}")
    return {
        "version": VERSION,
        "kind": kind,
        "location": location,
        "domain": domain,
        "field": field,
        "value": value,
        "unit": unit,
        "status": status,
        "source": source,
        "year": year,
        "uncertainty": note,
        "reference": reference,
        "source_doc": document,
    }


def _households(area, values):
    for key, value in values.items():
        unit, domain, status = "fraction", "labour", "estimated"
        year, study = "2023–2024", "IHSES3"
        note = "Household survey, age 15+, sampling and rounding"
        if key.endswith("_2021"):
            year, study = "2021", "Iraq LFS"
            if key in ("population_15plus_2021", "employed_2021", "unemployed_2021"):
                unit, table = "persons", "T30"
            elif key.startswith(("private_", "public_")):
                table = "T42"
                unit = "persons" if "_jobs_" in key else "fraction"
            elif key == "neet_2021":
                table, note = "T12", "Youth aged 15–24, survey estimate"
            elif key.startswith(
                ("inactive_", "participation_male", "participation_female")
            ):
                table = "T28"
            else:
                table = "Table 4"
        elif key == "sample_households":
            table, unit, domain, status = "1-1", "households", "population", "observed"
            note = "Responding sample only"
        elif key.endswith("_iqd_month"):
            domain = "income" if key.startswith("income") else "spending"
            unit = "IQD/household/month" if "household" in key else "IQD/person/month"
            table = "8-1" if domain == "income" else "10-1"
            note = "Survey mean, income and spending coverage can differ"
        elif (
            key in labour.GRID or "_generator_" in key or key.startswith("grid_hours_")
        ):
            domain, table = "electricity", "4-28"
            note = "Households, prior seven days, sources may overlap"
            if key.startswith("grid_hours_"):
                unit = "h/day"
                note = {
                    "grid_hours_day": "Band midpoint",
                    "grid_hours_high": "Upper endpoints",
                    "grid_hours_low": "Lower endpoints",
                }[key] + ", public grid including nonusers"
        elif "drinking" in key or key.startswith("pipe_"):
            table, domain, note = (
                "4-16",
                "water",
                "Household main drinking source, safety and continuity unknown",
            )
        elif key in labour.LIMITS or key == "hours_90plus_share":
            table = "7-13"
            unit = {
                "hours": "h/week",
                "work_days_week": "days/week",
                "work_weeks_month": "weeks/month",
                "work_months_year": "months/year",
            }.get(key, unit)
            note = "Employed aged 15+, usual main job"
            if area == "Duhok" and key == "hours":
                note = "High reported mean, see Duhok caution in LABOUR.md"
        elif key in ("private_share", "government_share", "public_share"):
            table, note = (
                "7-14",
                "Employed aged 15+, government separate from public sector",
            )
        elif key.endswith("_share"):
            table, note = (
                "7-11",
                "Main activity of employed aged 15+, selected branches",
            )
        else:
            table = "7-4"
        yield _record(
            area,
            domain,
            key,
            value,
            unit,
            status,
            f"{study} {table}",
            year,
            note if value is not None else "Missing survey cell",
            "LABOUR.md",
        )


def _industry(area, values, facilities):
    for key, value in values.items():
        year = "2023" if "_2023_" in key else "2024"
        refs = ""
        if key.endswith("_capacity_t"):
            source, domain, unit = MINERALS, "materials", "t"
            product = key.removesuffix("_capacity_t")
            refs = "|".join(
                r["id"]
                for r in facilities
                if r["product"] == product and r["areas"] == area
            )
            note = (
                "Selected local nameplate capacity only, utilisation unknown"
                if refs
                else "No independently assignable entry"
            )
        elif key.startswith("large_"):
            source, domain = "IHSA large industry tables 13–15", "industry"
            unit = (
                "million IQD"
                if key.endswith("_iqd_m")
                else "persons"
                if "workers" in key
                else "establishments"
            )
            note = (
                "Annual survey, large establishments only"
                if value is not None
                else "Outside reporting coverage"
            )
        else:
            source, domain = "IHSA winter wheat and barley report", "agriculture"
            unit = "ha" if key.endswith("_ha") else "t"
            note = "Winter season, reporting areas only"
            if area in ("Nineveh", "Kirkuk", "Diyala", "Anbar", "Salah al-Din"):
                note = "Some villages excluded"
            if key.startswith("wheat_rainfed_") and value == 0:
                note += ", zero from total less irrigated"

            if value is None:
                note = (
                    "No Basra barley result reported"
                    if area == "Basra"
                    else "Outside reporting coverage"
                )
        yield _record(
            area,
            domain,
            key,
            value,
            unit,
            "estimated",
            source,
            year,
            note,
            "PRODUCTION.md",
            refs,
        )


def _places(raw):
    area = raw["area"]
    for key in ("residents", "rural"):
        yield _record(
            area,
            "population",
            key,
            int(raw[key]),
            "persons",
            "observed",
            "Ministry of Planning census",
            "2024",
            "18 census groups, Halabja included with Sulaymaniyah",
            METADATA,
            "census",
        )
    for key, domain, unit in (
        ("account", "institutions", "group"),
        ("heat", "climate", "zone"),
        ("visitor_index", "visitors", "index"),
        ("road_km", "transport", "km"),
        ("rail_share", "transport", "fraction"),
    ):
        yield _record(
            area,
            domain,
            key,
            raw[key],
            unit,
            "assumed",
            "National study design",
            "2027–2051",
            "Illustrative planning input, no local measurement",
            METADATA,
            "design",
        )


def _sales(areas):
    zones = defaultdict(dict)
    seen = set()
    for row in _read(ROOT / "energy.csv"):
        area, zone = row["area"], row["distribution_zone"]
        if (
            area not in areas
            or not zone
            or zone in seen
            or not row["mwh_sold"].isdecimal()
        ):
            raise ValueError("invalid electricity zone")
        seen.add(zone)
        zones[area][zone] = int(row["mwh_sold"])
    if (
        len(seen) != 23
        or len(zones) != 15
        or sum(sum(v.values()) for v in zones.values()) != 67468788
    ):
        raise ValueError("electricity sales coverage or total mismatch")
    for area in areas:
        covered = zones.get(area)
        value = sum(covered.values()) if covered else None
        note = (
            "Reported sales only, excludes unmet demand"
            if covered
            else "Outside ministry tables"
        )
        yield _record(
            area,
            "electricity",
            "sales_mwh",
            value,
            "MWh",
            "observed",
            "Ministry of Electricity tables 4 and 6",
            "2024",
            note,
            "REGISTER.md",
            "|".join(covered or ()),
        )


def _sun(areas):
    places = _read(ROOT / "places.csv")
    points = {r["id"]: r for r in places}
    rows = _read(ROOT / "solar.csv")
    if (
        len(points) != len(places)
        or set(points) != set(areas)
        or len(rows) != len(areas)
        or {r["area"] for r in rows} != set(areas)
    ):
        raise ValueError("solar geography mismatch")
    for row in rows:
        area = row["area"]
        p = points[area]
        for band in BANDS:
            value = float(row[band]) if row[band] else None
            if value is not None and value < 0:
                raise ValueError("negative insolation")
            key = "sunlight" if band == "ANN" else "sunlight_" + band.lower()
            yield _record(
                area,
                "solar",
                key,
                value,
                "kWh/m²/day",
                "estimated",
                "NASA POWER ALLSKY_SFC_SW_DWN " + band,
                "2001–2025",
                "Representative point climatology, spatial variation unresolved"
                if value is not None
                else "Missing climatology",
                "REGISTER.md",
                f"{p['centre']} ({p['latitude']},{p['longitude']})",
            )


def _climate(areas):
    groups = defaultdict(dict)
    seen = set()
    for row in _read(INPUTS / "climate.csv"):
        area, name = row["area"], row["governorate"]
        score = float(row["cvi"])
        if name in seen or area not in areas or not 0 <= score <= 1:
            raise ValueError("invalid climate evidence")
        seen.add(name)
        groups[area][name] = score
        yield _record(
            name,
            "climate",
            "cvi",
            score,
            "index 0–1",
            "estimated",
            "UNDP CVI table 17",
            "2025",
            "Published geography, composite vulnerability index",
            METADATA,
            area,
            "climate_input",
        )
    if len(seen) != 19 or set(groups) != set(areas):
        raise ValueError("climate coverage mismatch")
    for area, values in groups.items():
        note = (
            "Maximum of component scores, assumed aggregation"
            if len(values) > 1
            else "Composite index, local variation unresolved"
        )
        yield _record(
            area,
            "climate",
            "cvi",
            max(values.values()),
            "index 0–1",
            "estimated",
            "UNDP CVI table 17",
            "2025",
            note,
            METADATA,
            "|".join(values),
        )


def inventory():
    """Area inputs, original climate geography and facility references. Do not sum kinds."""
    workers, crops = labour.load(), production.load()
    facilities = _read(production.FACILITIES)
    for raw in _read(INPUTS / "governorates.csv"):
        area = raw["area"]
        yield from _places(raw)
        yield from _households(area, workers[area])
        yield from _industry(area, crops[area], facilities)
    yield from _sales(workers)
    yield from _sun(workers)
    yield from _climate(workers)
    for plant in facilities:
        location = plant["areas"]
        note = (
            "Shared capacity, unallocated"
            if "|" in location
            else "Included in local subtotal"
            if location
            else "Location unresolved, unallocated"
        )
        yield _record(
            location,
            "materials",
            plant["product"] + "_capacity_t",
            int(plant["capacity_t"]),
            "t",
            "estimated",
            MINERALS,
            "2024",
            note,
            "PRODUCTION.md",
            plant["id"],
            "facility_reference",
        )


def render():
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(inventory())
    return stream.getvalue().encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail if the published inventory differs"
    )
    args = parser.parse_args()
    content = render()
    if args.check:
        if not DEST.is_file() or DEST.read_bytes() != content:
            parser.error(
                "inventory missing or stale, regenerate with python -B -m atlas.evidence"
            )
    else:
        DEST.write_bytes(content)
    print(f"{DEST.name} v{VERSION}, {len(content.splitlines()) - 1} records")


if __name__ == "__main__":
    main()
