"""Geographic join, retaining absence separately from any planning proxy."""

import csv
import json
from collections import Counter
from math import isfinite

from engine import NATIONAL
from engine.geography import labour, production
from inputs.iraq_workload import workload
from inputs.physical import cooling
from inputs.transition import require
from model import Data

ROOT = NATIONAL / "atlas"
PLANS = json.loads((ROOT / "pathways.json").read_bytes())
DEFAULT = json.loads((ROOT / "assumptions.json").read_bytes())


def records(name):
    with (ROOT / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def opportunities():
    out = []
    for raw in records("opportunities.csv"):
        out.append(
            {
                k: v
                if k in ("id", "change", "unit", "dependency", "owner")
                else int(v)
                if k == "life"
                else float(v)
                for k, v in raw.items()
            }
        )
    return out


OPTIONS = opportunities()
IDS = [o["id"] for o in OPTIONS]


def register():
    d = Data()
    workers, crops = labour.load(), production.load()
    sales = Counter()
    for zone in records("energy.csv"):
        sales[zone["area"]] += int(zone["mwh_sold"])
    require(sum(sales.values()) == 67468788 and len(sales) == 15, "energy scope")
    sites = json.loads((ROOT / "sites.json").read_bytes())
    geography = {r["id"]: r for r in records("places.csv")}
    sun = {r["area"]: r for r in records("solar.csv")}
    require(set(geography) == set(sun) == set(workers) == set(crops), "atlas geography")
    places = []
    for area in d.areas:
        key = area["area"]
        geo = geography[key]
        ghi = float(sun[key]["ANN"])
        site = {
            kind: " · ".join(s["name"] for s in values if key in s["areas"]) or None
            for kind, values in sites.items()
        }
        shade = cooling(d.t, "PET maintained shade", area["heat"], "market")
        places.append(
            dict(
                id=key,
                residents=int(area["residents"]),
                rural=int(area["rural"]),
                road_km=area["road_km"],
                rail_share=area["rail_share"],
                heat=area["heat"],
                cvi=area["vulnerability"],
                basin=geo["basin"],
                cluster=geo["cluster"],
                sales_mwh=sales.get(key),
                heritage=site["heritage"],
                wetland=site["wetlands"],
                solar_kwh=round(ghi * 365 * DEFAULT["solar_ratio"], 2),
                sunlight=ghi,
                summer=float(sun[key]["JUL"]),
                winter=float(sun[key]["JAN"]),
                shade_kwh=shade["net_kwh_m2_y"],
                shade_h=shade["extra_usable_h_y"],
                **workers[key],
                **crops[key],
            )
        )
    seats = workload(d.host, d.site, 1000, 1000)
    require(
        abs(seats["gwh"] - OPTIONS[IDS.index("automation")]["power_gwh"]) < 1e-8,
        "inconsistent hosting energy",
    )
    return places


def configure(changes=None):
    require(
        changes is None or isinstance(changes, dict), "options must be a JSON object"
    )
    p = DEFAULT | (changes or {})
    if changes and "ownership" in changes and "automation_ownership" not in changes:
        p["automation_ownership"] = changes["ownership"]
    require(p.keys() == DEFAULT.keys(), "unknown assumption")
    for k, v in p.items():
        if isinstance(DEFAULT[k], dict):
            require(isinstance(v, dict), "object expected for " + k)
            continue
        if k == "discount":
            require(
                isinstance(v, list)
                and v
                and all(type(x) in (float, int) and isfinite(x) and x > -1 for x in v),
                "invalid rates",
            )
            continue
        if k == "flexible":
            require(type(v) is bool, "flexible switch")
            continue
        require(type(v) in (float, int) and isfinite(v) and v >= 0, "invalid " + k)
        if k in ("start", "first", "second", "end", "term"):
            require(type(v) is int and v > 0, "whole years required")
        if k in (
            "loan_share",
            "skill_offer",
            "participation",
            "reserve",
            "redeploy_care",
            "recovery",
            "grade",
            "process_yield",
            "open_habitat",
            "open_culture",
            "loss_share",
            "solar_ratio",
            "ownership",
            "automation_ownership",
            "automation_access",
        ):
            require(v <= 1, "fraction exceeds one: " + k)
    require(p["site_ha_per_person"] > 0, "site scale must be positive")
    require(
        2027 <= p["start"] <= p["first"] < p["second"] < p["end"] <= 2051,
        "choose three phases within the inherited 2027–51 account",
    )
    areas = {a["id"] for a in records("places.csv")}
    for key in ("starts", "priorities", "location", "technologies"):
        require(
            p[key].keys() <= (areas if key == "location" else set(IDS)),
            "unknown " + key,
        )
    for key in ("priorities", "location", "budget_path"):
        for k, v in p[key].items():
            if key == "budget_path":
                require(
                    k in {str(y) for y in range(p["start"], p["end"] + 1)},
                    "budget year outside horizon",
                )
            require(
                type(v) in (int, float) and isfinite(v) and v >= 0, "invalid " + key
            )
    require(
        all(
            type(y) is int and p["start"] <= y <= p["end"] for y in p["starts"].values()
        ),
        "invalid start year",
    )
    for key, opts in p["technologies"].items():
        require(
            isinstance(opts, dict)
            and opts.keys()
            <= {k for k, v in OPTIONS[0].items() if type(v) in (float, int)},
            "unknown technology assumption",
        )
        for name, value in opts.items():
            require(
                type(value) in (int, float) and isfinite(value) and value >= 0,
                "invalid coefficient",
            )
            if name in ("cost_m", "life"):
                require(
                    value > 0 and (name != "life" or type(value) is int),
                    "positive price and whole life required",
                )
            if name == "import_pct":
                require(value <= 100, "invalid import percentage")
            if name in ("supply_gwh", "saved_mm3"):
                require(
                    key == {"supply_gwh": "grid", "saved_mm3": "water"}[name],
                    "output incompatible with technology",
                )
    return p
