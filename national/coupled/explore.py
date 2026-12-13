"""Generate the offline reader. All policy effects come from the matched model runs."""

import argparse
import json
import math
import re
from pathlib import Path

from atlas.explore import geography

ROOT = Path(__file__).resolve().parent
CASES = (
    "reference",
    "baghdad",
    "food",
    "marsh",
    "linked",
    "late",
    "private",
    "shared",
    "expansion",
    "cheaper",
    "dearer",
    "freeze",
)
MATCHES = {
    case: "reference" if case in ("baghdad", "food", "marsh", "linked") else "linked"
    for case in CASES[1:]
}
FUTURES = ("central", "rapid", "drought", "compound")
YEARS = (2027, 2031, 2034, 2040, 2051)
PILOTS = ("Baghdad", "Nineveh", "Dhi Qar")
SETTINGS = (
    "budget_m",
    "ownership",
    "basket",
    "loan_share",
    "survival",
    "service_m",
    "start",
)
TERMS = ("cost", "build_h", "upkeep", "hours", "power", "water")
RESULTS = [
    "spend_m",
    "redirected_m",
    "imports_m",
    "displaced_m",
    "tax_m",
    "debt_m",
    "upkeep_m",
    "renewal_m",
    "power_gwh",
    "diverted_gwh",
    "water_mm3",
    "diverted_mm3",
    "worker_h",
    "lost_h",
    "food_t",
    "healthy_ha",
    "treated_ha",
    "established_ha",
    "connectivity_pct",
    "maintained",
    "backlog",
    "participants",
    "care_h",
    "units",
    "contribution_m",
    "service_pct",
    "interruption_h",
    "secure_h",
    "free_h",
    "forced_h",
    "paid_h",
    "chosen_care_h",
    "care_gap_h",
    "idle_h",
    "essential_pct",
    "affordable_pct",
    "disposable",
    "service_care_h",
    "travel_h",
    "low_secure_h",
    "carer_secure_h",
    "owner_secure_h",
    "middle_secure_h",
    "seasonal_mm3",
    "failure_ha",
    "milled_t",
    "harvest_t",
    "care_places",
    "service_m",
    "wage_m",
    "lost_earnings_m",
    "surplus_m",
    "next_upkeep_m",
    "deferred_m",
    "overdue_m",
    "food_value_m",
    "haul_m",
    "travel_saved_h",
    "steel_available_t",
    "steel_supplied_t",
    "steel_t",
    "cement_available_t",
    "cement_supplied_t",
    "cement_t",
    "steel_stock_t",
    "scrapped_t",
    "substituted_t",
    "rejected_t",
    "process_gwh",
    "process_mm3",
]
NATIONAL = (
    "total_debt_m",
    "reserves_m",
    "external_gap_m",
    "va_m",
    "change_va_m",
    "programme_arrears_m",
)
EVIDENCE = (
    "residents",
    "unemployment",
    "grid_hours_day",
    "cvi",
    "wheat_t",
    "income_person_iqd_month",
)
ATLAS_LABELS = [
    "language",
    "save",
    "place",
    "Iraq",
    "national",
    "future",
    "objective",
    "delta",
    "points",
    "simulated",
    "year",
    "measure",
    "skipMap",
    "mapPrompt",
    "modelEffect",
    "observed",
    "estimated",
    "assumed",
    "missing",
    "unknown",
    "evidence",
    "translation",
    "register",
    "census",
    "climate",
    "attribution",
    "report",
    "data",
    "records",
]


def require(test, message):
    if not test:
        raise ValueError(message)


def numeric(row, fields):
    for key in fields:
        value = row.get(key)
        require(
            type(value) in (float, int) and math.isfinite(value),
            "missing or non-finite " + key,
        )
        if key.endswith("_pct"):
            require(0 <= value <= 100, "invalid percentage " + key)


def validate(model, geo):
    require(
        set(model["futures"]) == set(FUTURES) and len(model["futures"]) == len(FUTURES),
        "invalid futures",
    )
    places = model["places"]
    require(
        {r["id"] for r in places} == set(geo) and len(places) == len(geo),
        "incomplete geography",
    )
    for place in places:
        numeric(place, [k for k in EVIDENCE if place[k] is not None])
    cases = {r["id"]: r["settings"] for r in model["cases"]}
    require(
        set(cases) == set(CASES) and len(model["cases"]) == len(CASES),
        "unmatched intervention",
    )
    for settings in cases.values():
        numeric(settings, SETTINGS)
    for name, field in (
        ("private", "ownership"),
        ("shared", "ownership"),
        ("cheaper", "basket"),
        ("dearer", "basket"),
    ):
        changed = {
            key for key, v in cases["linked"].items() if cases[name].get(key) != v
        }
        require(changed == {field}, "invalid sensitivity pair " + name)
    require(set(model["terms"]) == set(PILOTS), "incomplete pilot requirements")
    for terms in model["terms"].values():
        numeric(terms, TERMS)
        numeric(terms["trades"], terms["trades"])
    missing = {
        (c, f, a, y)
        for c in CASES
        for f in FUTURES
        for a in [*geo, "Iraq"]
        for y in YEARS
    }
    for row in model["rows"]:
        key = (row["case"], row["future"], row["area"], row["year"])
        require(key in missing, "duplicate or unknown outcome")
        missing.remove(key)
        numeric(row, RESULTS)
        if row["area"] == "Iraq":
            numeric(row, NATIONAL)
    require(not missing, "incomplete comparison")


def labels_from(template):
    return json.loads(template.split('id="labels">', 1)[1].split("</script>", 1)[0])


def encode(obj):
    return json.dumps(
        obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).replace("<", "\\u003c")


def packed(source):
    """Store each column name once per geography to keep the offline file small."""
    columns = {}
    data = []
    for row in source["rows"]:
        level = "national" if row["area"] == "Iraq" else "local"
        keys = columns.setdefault(level, list(row))
        require(
            row.keys() == set(keys), "inconsistent columns in " + level + " results"
        )
        data.append([row[k] for k in keys])
    require(
        columns["national"].index("area") == columns["local"].index("area"),
        "inconsistent area key",
    )
    return source | {"columns": columns, "rows": data}


def render():
    geo, links = geography()
    model = json.loads((ROOT / "public.json").read_bytes())
    validate(model, geo)
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    atlas = labels_from(
        (ROOT.parent / "atlas/template.html").read_text(encoding="utf-8")
    )
    shared = [*ATLAS_LABELS, *list(geo), *EVIDENCE, *["f_" + key for key in FUTURES]]
    labels = {key: atlas[key] for key in shared} | labels_from(template)
    keys = [
        *RESULTS,
        *NATIONAL,
        *SETTINGS,
        *TERMS,
        *re.findall('data-i="(.*?)"', template),
    ]
    keys += ["case_" + key for key in CASES]
    keys += ["why_" + key for key in MATCHES]
    keys += [
        "trade_" + trade for unit in model["terms"].values() for trade in unit["trades"]
    ]
    for key in keys:
        require(key in labels, "missing label " + key)
    for key, words in labels.items():
        require(
            len(words) == 3 and all(isinstance(v, str) and v.strip() for v in words),
            "missing translation " + key,
        )
    require(template.count("@@DATA@@") == 1, "invalid data placeholder")
    # Reuse the atlas geography and fixed labels without a network request at read time.
    prefix, after = template.split('id="labels">', 1)
    _, suffix = after.split("</script>", 1)
    template = prefix + 'id="labels">' + encode(labels) + "</script>" + suffix
    sites = json.loads((ROOT / "sites.json").read_bytes())
    require(sites["terms"] == model["terms"], "pilot terms out of date")
    evidence = {
        place: [
            url for url in record["evidence"].values() if url.startswith("https://")
        ]
        for place, record in sites["sites"].items()
    }
    policy = json.loads((ROOT / "policy.json").read_bytes())
    for case in model["cases"]:
        plan = policy["defaults"] | policy["cases"][case["id"]]
        require(
            all(
                case["settings"][k] == plan[k]
                for k in (*SETTINGS, "train", "feeders", "budget_path")
            ),
            "stale assumption",
        )
    data = {
        "model": packed(model),
        "evidence": evidence,
        "geo": geo,
        "sources": links,
        "matches": MATCHES,
        "years": YEARS,
    }
    return template.replace("@@DATA@@", encode(data)).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    path = ROOT / "index.html"
    if parser.parse_args().check:
        require(
            path.is_file() and path.read_bytes() == render(),
            "coupled comparison page drift",
        )
    else:
        path.write_bytes(render())
