"""Rebuild the offline comparison of time, care and security with the standard library."""

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROFILES = [
    "private",
    "shared",
    "mixed",
    "concentrated",
    "dividend",
    "universal",
    "floor",
    "worker",
    "commons",
    "shorter",
]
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
GROUPS = ["low", "care", "middle", "owner"]
REGIONS = [
    "Duhok",
    "Nineveh",
    "Sulaymaniyah",
    "Kirkuk",
    "Erbil",
    "Diyala",
    "Anbar",
    "Baghdad",
    "Babil",
    "Karbala",
    "Wasit",
    "Salah al-Din",
    "Najaf",
    "Qadisiyah",
    "Muthanna",
    "Dhi Qar",
    "Maysan",
    "Basra",
]
AREA = ["essential_pct", "secure_h"]
COHORT = AREA + [
    "free_h",
    "paid_h",
    "forced_h",
    "disposable",
    "chosen_care_h",
    "idle_h",
    "care_gap_h",
    "programme_volunteer_h",
]
GROUP_HOURS = [
    "study_h",
    "enterprise_h",
    "recreation_h",
    "social_h",
    "unassigned_h",
    "care_need_h",
    "service_care_h",
]
AGGREGATE = COHORT + [
    "inequality",
    "public_pct",
    "worker_pct",
    "water_m3",
    "habitat_pct",
    "transition_m",
    "output",
    "imports_m",
    "unmet_m",
    "week_h",
    "care_pct",
    "auto_pct",
    "worst_pct",
    "power_gwh",
    "materials_kt",
    "levy_m",
    "topup_m",
    "service_m",
    "unspent_m",
    "maintenance_m",
    "leases_m",
    "dividend_m",
    "equipment_m",
    "income_gap_m",
    "care_budget_gap_m",
    "delivery_gap_m",
]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_values(row, fields):
    for field in fields:
        value = row.get(field)
        require(
            type(value) in (int, float) and math.isfinite(value),
            "missing or invalid " + field,
        )
        if field.endswith("_pct"):
            require(0 <= value <= 100, "percentage outside range " + field)
        if field.endswith("_h"):
            require(0 <= value <= 168, "hours outside range " + field)
    if "free_h" in fields:
        require(
            row["secure_h"] <= row["free_h"] + 1e-5, "secure time exceeds free time"
        )


def validate(source):
    require(
        source["profiles"] == PROFILES and source["futures"] == FUTURES,
        "unexpected menu",
    )
    todo = {(key, future) for key in PROFILES for future in FUTURES}
    for row in source["rows"]:
        pair = row["profile"], row["future"]
        require(pair in todo, "unknown or duplicate society comparison")
        todo.remove(pair)
        require(row["year"] == 2051, "unexpected year")
        check_values(row, AGGREGATE)
        require(row["worker_pct"] + row["public_pct"] <= 100.00001, "excess ownership")
        for field, ids, metrics in (
            ("groups", GROUPS, COHORT + GROUP_HOURS),
            ("regions", REGIONS, AREA),
        ):
            records = row[field]
            require(
                [r["id"] for r in records] == ids, "incomplete or misordered " + field
            )
            for record in records:
                check_values(record, metrics)
    require(not todo, "missing society comparison")


def assumptions(source):
    """Carry the policy inputs and the actual shock path into the same offline file."""
    design = json.loads((ROOT / "design.json").read_bytes())
    settings = design["examples"] | design["profiles"]
    drivers = json.loads((ROOT / "futures.json").read_bytes())
    require(
        list(settings) == PROFILES and list(drivers) == FUTURES,
        "input coverage differs",
    )
    for row in source["rows"]:
        p = design["defaults"] | settings[row["profile"]]
        # Check percentage points before pairing targets with simulated outcomes.
        for field in ("public", "worker", "care"):
            require(
                abs(row[field + "_pct"] - p[field] * 100) < 0.001,
                "inconsistent " + field,
            )
        require(abs(row["week_h"] - p["week"]) < 0.001, "inconsistent week")
    profile_fields = ("levy", "floor", "hours_choice", "automation", "green")
    source["policy"] = {
        name: {key: params.get(key, design["defaults"][key]) for key in profile_fields}
        for name, params in settings.items()
    }
    source["drivers"] = drivers


def render():
    source = json.loads((ROOT / "public.json").read_bytes())
    validate(source)
    assumptions(source)
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    labels = json.loads(template.split('id="labels">', 1)[1].split("</script>", 1)[0])
    for key in (
        PROFILES
        + FUTURES
        + GROUPS
        + REGIONS
        + AGGREGATE
        + GROUP_HOURS
        + re.findall('data-i="(.*?)"', template)
    ):
        require(key in labels, "missing label " + key)
    for row in source["drivers"].values():
        for key in row:
            require("shock_" + key in labels, "missing shock label " + key)
    for key, value in labels.items():
        require(
            len(value) == 3 and all(isinstance(x, str) and x.strip() for x in value),
            "incomplete translation " + key,
        )
    require(template.count("@@DATA@@") == 1, "expected one data block")
    data = json.dumps(
        source, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    return template.replace("@@DATA@@", data.replace("<", "\\u003c")).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    output = ROOT / "index.html"
    if parser.parse_args().check:
        require(
            output.is_file() and output.read_bytes() == render(),
            "society comparison page drift",
        )
    else:
        output.write_bytes(render())
