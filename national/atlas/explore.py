"""Build a single-file public atlas from the model, census geography and scenario results."""

import argparse
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUTS = ROOT.parent / "inputs"


def require(test, message):
    if not test:
        raise ValueError(message)


FUTURES = [
    "central",
    "rapid",
    "slow",
    "oil",
    "drought",
    "heat",
    "trade",
    "growth",
    "outages",
    "compound",
    "abundant",
    "recovery",
]
PATHS = [
    "hold",
    "maintain",
    "restore",
    "industry",
    "knowledge",
    "automation",
    "combined",
    "conserve",
]
OPTIONS = [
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
]
YEARS = [2031, 2040, 2051]
LIMITS = [
    "cash",
    "energy",
    "water",
    "skills",
    "demand",
    "none",
    "imports",
    "materials",
    "land",
    "freight",
]
RESULTS = [
    "spend_m",
    "imports_m",
    "water_mm3",
    "power_gwh",
    "food_t",
    "income_m",
    "time_h",
    "habitat_pct",
    "culture_pct",
    "access_pct",
    "renewal_m",
    "debt_m",
    "gap_m",
    "future_upkeep_m",
    "overdue_m",
    "reused_mm3",
    "installed_store_t",
    "operating_store_t",
    "harvest_t",
    "grain_value_m",
]
NATIONAL = ["baseline_debt_m", "inherited_debt_m", "place_gap_pct", "floor_pct"]
UNIT = [
    "cost_m",
    "life",
    "upkeep_m",
    "power_gwh",
    "water_mm3",
    "skills_h",
    "import_pct",
    "land_ha",
    "staff_h",
    "material_t",
    "supply_gwh",
    "saved_mm3",
]
PROFILE = [
    "residents",
    "rural",
    "cvi",
    "participation",
    "unemployment",
    "hours",
    "wheat_t",
    "wheat_ha",
    "solar_kwh",
    "road_km",
    "grid_hours_day",
    "income_person_iqd_month",
    "piped_drinking_share",
    "large_establishments",
]


def validate(model, geo):
    places = model["places"]
    require(
        len(places) == len(geo) and {p["id"] for p in places} == set(geo),
        "incomplete census coverage",
    )
    for p in places:
        for key in PROFILE:
            if p[key] is None:
                continue
            require(valid(p[key]) and p[key] >= 0, "invalid place " + key)
            if key in ("participation", "unemployment", "cvi", "piped_drinking_share"):
                require(p[key] <= 1, "invalid fraction " + key)
        require(p["basin"] in ("tigris", "euphrates", "south"), "unknown basin")
        require(
            p["cluster"] in ("north", "metro", "river", "port", "central"),
            "unknown cluster",
        )
        require(
            p["heritage"] is None or isinstance(p["heritage"], str),
            "invalid heritage example",
        )
    options = model["options"]
    require(
        len(options) == len(OPTIONS) and {r["id"] for r in options} == set(OPTIONS),
        "unknown project menu",
    )
    for r in options:
        require(valid(r["output"]) and r["output"] >= 0, "invalid capacity")
        require(all(valid(r[field]) for field in UNIT), "invalid unit input")
        require(
            r["life"] > 0 and 0 <= r["import_pct"] <= 100,
            "invalid project life or import share",
        )
    require(set(model["plans"]) == set(PATHS), "unknown pathway")
    for order in model["plans"].values():
        require(
            len(order) == len(set(order)) and set(order) <= set(OPTIONS),
            "invalid priority order",
        )
    for path, order in model["plans"].items():
        design = model["designs"][path]
        require(set(order) == set(design["start"]), "incomplete order years")
        require(
            all(2027 <= year <= 2051 for year in design["start"].values()),
            "invalid order years",
        )
        require(0 <= design["shared"] <= 1, "invalid surplus share")
    missing = {
        (f, p, a, y)
        for f in FUTURES
        for p in PATHS
        for a in [*geo, "Iraq"]
        for y in YEARS
    }
    for row in model["rows"]:
        entry = row["future"], row["path"], row["area"], row["year"]
        require(entry in missing, "duplicate or unknown atlas case")
        missing.remove(entry)
        require(
            row["most"] in OPTIONS + ["none"] and row["limit"] in LIMITS,
            "unrecognised result category",
        )
        for field in RESULTS + (NATIONAL if row["area"] == "Iraq" else []):
            require(valid(row[field]), "missing or invalid " + field)
            if field.endswith("_pct"):
                require(0 <= row[field] <= 100, "invalid percentage " + field)
    require(not missing, "incomplete atlas results")


def valid(value):
    return type(value) in (float, int) and math.isfinite(value)


def geography():
    """Reuse the simplified national display geometry. Keep missing place data missing."""
    outline = json.loads((INPUTS / "map.json").read_bytes())
    with (INPUTS / "governorates.csv").open(encoding="utf-8", newline="") as file:
        census = [row["area"] for row in csv.DictReader(file)]
    require(
        len(census) == 18 and set(census) == set(outline),
        "census groups and map disagree",
    )
    links = json.loads((INPUTS / "sources.json").read_bytes())
    return outline, {name: links[name][-1] for name in ("map", "climate", "census")}


def render():
    geo, links = geography()
    source = json.loads((ROOT / "public.json").read_bytes())
    validate(source, geo)
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    labels = json.loads(template.split('id="labels">', 1)[1].split("</script>", 1)[0])
    keys = (
        list(geo)
        + RESULTS
        + NATIONAL
        + PROFILE
        + UNIT
        + ["path_" + x for x in PATHS]
        + ["o_" + x for x in OPTIONS]
    )
    keys += ["limit_" + x for x in LIMITS] + ["f_" + x for x in FUTURES]
    for option in source["options"]:
        keys.extend([option["unit"], option["owner"], option["dependency"]])
    require(
        json.loads((ROOT / "pathways.json").read_bytes()) == source["plans"],
        "stale pathway priorities",
    )
    assumed = json.loads((ROOT / "assumptions.json").read_bytes())
    keys.extend(["budget_m", "loan_share", "term", "interest", "national_line_m"])
    policy = {
        key: assumed[key]
        for key in ("budget_m", "loan_share", "term", "interest", "national_line_m")
    }
    for key in keys + re.findall('data-i="(.*?)"', template):
        require(key in labels, "missing label " + key)
    for key, values in labels.items():
        require(
            len(values) == 3 and all(isinstance(x, str) and x.strip() for x in values),
            "missing translation " + key,
        )
    require(template.count("@@DATA@@") == 1, "expected one atlas payload")
    data = json.dumps(
        {
            "model": source,
            "geo": geo,
            "links": links,
            "futures": FUTURES,
            "years": YEARS,
            "policy": policy,
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    return template.replace("@@DATA@@", data.replace("<", "\\u003c")).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    output = ROOT / "index.html"
    if parser.parse_args().check:
        require(
            output.is_file() and output.read_bytes() == render(), "atlas page drift"
        )
    else:
        output.write_bytes(render())
