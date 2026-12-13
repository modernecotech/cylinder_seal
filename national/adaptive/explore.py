"""Build an offline comparison of national plans under common technology events."""

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
YEARS = tuple(range(2027, 2052))
PLANS = ("imports", "repair", "selective", "broad", "adaptive", "wait", "grid")
WORLDS = ("normal", "embargo", "research", "breakthrough", "missed", "early")
ROUTES = ("import", "repair", "adapt", "assemble", "manufacture", "independent", "none")
PRODUCTS = ("pumps", "machinery", "shade", "storage", "compute")
SKILLS = ("mechanical", "controls", "materials", "power", "software")
SETTINGS = (
    "research_m",
    "autonomy",
    "hurdle",
    "inventory",
    "ownership",
    "power_m",
    "energy_hurdle",
    "budget_m",
    "technology_m",
    "grid_gwh",
    "grid_hours",
    "grid_mm3",
    "equipment_hours",
    "equipment_mm3",
    "equipment_gwh",
)
ENVIRONMENT = (
    "ai",
    "robots",
    "machinery",
    "imports",
    "chips",
    "software",
    "parts",
    "heat",
    "inflow",
    "market",
    "kwh",
    "oil",
    "quality",
    "dust",
    "cost",
    "generation",
)
FIELDS = [
    "spend_m",
    "redirected_m",
    "debt_m",
    "overdue_m",
    "external_gap_m",
    "service_pct",
    "secure_h",
    "low_secure_h",
    "carer_secure_h",
    "owner_secure_h",
    "contribution_m",
    "change_va_m",
    "healthy_ha",
    "diverted_mm3",
    "diverted_gwh",
    "participants",
    "renewal_m",
    "next_upkeep_m",
    "oil_m",
    "input_m",
    "research_m",
    "trials",
    "failed",
    "options",
    "delivery_pct",
    "supply_gwh",
    "reused_mm3",
    "firm_mw",
    "tech_m",
    "tech_gwh",
    "tech_mm3",
    "tech_hours",
    "compute_pct",
    "water_short_mm3",
    "grid_mw",
    "offline_mw",
    "finish_m",
    "paused_m",
    "retired_mw",
    "tariff",
    "unmet_gwh",
    "failed_m",
    "lab_h",
    "lab_used_h",
    "inventory_m",
    "shift_m",
    "old_arrears_m",
    "surplus_gwh",
    "engineering",
    "delivered_gwh",
    "tech_fx_m",
    "total_debt_m",
    "programme_arrears_m",
    "deferred_m",
    "essential_pct",
]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def numeric(row, keys):
    for key in keys:
        value = row.get(key)
        require(
            type(value) in (int, float) and math.isfinite(value),
            "missing or non-finite " + key,
        )
        if key.endswith("_pct"):
            require(0 <= value <= 100, "invalid percentage " + key)


def validate(data):
    require(set(WORLDS) <= data["worlds"].keys(), "missing comparison world")
    require(set(PLANS) == data["plans"].keys(), "unexpected plan coverage")
    for plan in data["plans"].values():
        numeric(plan, SETTINGS)
        require(
            plan["energy"] in ("grid", "firm", "none", "flexible"),
            "unknown energy policy",
        )
        require(plan["strategy"] in PLANS[:5], "unknown industrial strategy")
        require(
            all(0 <= plan[k] <= 1 for k in ("ownership", "autonomy")),
            "invalid plan fraction",
        )
    missing = {
        (world, plan, year)
        for world in data["worlds"]
        for plan in PLANS
        for year in YEARS
    }
    common = {}
    for row in data["rows"]:
        year = row["year"]
        key = (row["future"], row["plan"], year)
        require(key in missing, "unknown or duplicate scenario result")
        missing.remove(key)
        numeric(row, FIELDS)
        numeric(row["capabilities"], SKILLS)
        require(
            all(row["routes"].get(k) in ROUTES for k in PRODUCTS),
            "unrecognised supply route",
        )
        require(
            all(0 <= row["capabilities"][k] <= 1 for k in SKILLS), "invalid capability"
        )
        numeric(row["by_product"], PRODUCTS)
        count = 0
        for product in PRODUCTS:
            choices = row["viable"][product]
            require(0 <= row["by_product"][product] <= 1, "invalid service level")
            require(
                len(choices) == len(set(choices)) and set(choices) <= set(ROUTES[:-1]),
                "invalid supply choices",
            )
            require(
                row["routes"][product] in (choices or ["none"]),
                "preferred route unavailable",
            )
            count += len(choices)
        require(row["options"] == count, "option count disagrees with viable choices")
        world = row["world"]
        numeric(world, ENVIRONMENT)
        require(
            all(0 <= world[k] <= 1 for k in ("chips", "software", "parts")),
            "invalid supplier access",
        )
        require(
            all(isinstance(world[k], bool) for k in ("foreign", "domestic")),
            "invalid offer indicators",
        )
        require(world.get("year") == year, "mismatched event year")
        expected = data["worlds"][row["future"]].get(str(year), {})
        require(
            all(world[k] == v for k, v in expected.items()),
            "result does not match event schedule",
        )
        require(
            common.setdefault((row["future"], year), world) == world,
            "different conditions across matched plans",
        )
        require(
            isinstance(row["decisions"], list)
            and all(isinstance(x, str) for x in row["decisions"]),
            "invalid decision log",
        )
    require(not missing, "missing scenario results")


def render():
    data = json.loads((ROOT / "public.json").read_bytes())
    validate(data)
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    labels = json.loads(template.split('id="labels">', 1)[1].split("</script>", 1)[0])
    keys = [
        *re.findall(r'\bt\("([a-zA-Z_]+)"\)', template),
        *FIELDS,
        *SETTINGS,
        *re.findall('data-i="(.*?)"', template),
    ]
    for prefix, items in (
        ("plan", PLANS),
        ("world", data["worlds"]),
        ("why", data["worlds"]),
        ("route", ROUTES),
        ("product", PRODUCTS),
        ("skill", SKILLS),
        ("input", ENVIRONMENT),
    ):
        keys.extend(prefix + "_" + name for name in items)
    for key in keys:
        require(key in labels, "missing translation " + key)
    for name, triple in labels.items():
        require(
            len(triple) == 3 and all(isinstance(s, str) and s.strip() for s in triple),
            "incomplete translation " + name,
        )
    require(template.count("@@DATA@@") == 1, "expected one offline data block")
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return template.replace("@@DATA@@", body.replace("<", "\\u003c")).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    target = ROOT / "index.html"
    if parser.parse_args().check:
        require(
            target.is_file() and target.read_bytes() == render(),
            "adaptive reader drift",
        )
    else:
        target.write_bytes(render())
