"""Build the English comparison from recorded national paths and atlas evidence."""

import argparse
import csv
import json
from itertools import product
from math import isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATE = (ROOT / "template.html").read_text(encoding="utf-8")
SPEC = json.loads((ROOT / "settings.json").read_bytes())
AXES = {"futures": SPEC["futures"], **SPEC["labels"]}
YEARS = range(2027, 2052)
SCORES = {"residue_score", "refinery_score", "salt_score"}


def sections(key):
    text = TEMPLATE.split(f'id="{key}" type="application/json">', 1)[1]
    return json.loads(text.split("</script>", 1)[0])


SECTIONS = sections("metrics")
FIELDS = {key for section in SECTIONS.values() for key in section}
PROTECTION = {key for section in sections("protection").values() for key in section}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def places():
    """Keep the geography of the source tables, including Halabja with Sulaymaniyah."""

    def read(source):
        with (ROOT.parent / source).open(encoding="utf-8") as stream:
            return {row["area"]: row for row in csv.DictReader(stream)}

    census = read("inputs/governorates.csv")
    labour = read("atlas/labour.csv")
    check(
        len(census) == 18 and census.keys() == labour.keys(), "reporting areas differ"
    )
    return {
        area: [
            int(census[area]["residents"]),
            float(labour[area]["hours"]),
            float(labour[area]["grid_24h_share_pct"]),
        ]
        for area in sorted(census)
    }


def measures(row, fields):
    missing = fields - row.keys()
    if missing:
        raise ValueError("missing measures " + str(sorted(missing)))
    for k in fields:
        v = row[k]
        if k in SCORES and v is None:
            continue
        if type(v) not in (int, float) or not isfinite(v):
            raise ValueError("invalid value for " + k)
    check(row["cell_ready"] in (0, 1), "invalid cell qualification")
    check(row["failed"] <= row["trials"], "failed trials exceed paid trials")
    check(row["cell_ready"] or not row["cell_orders_mwh"], "unqualified cell order")


def validate(data):
    for key, values in AXES.items():
        check(data.get(key) == values, "unexpected selection or description in " + key)
    expected = set(
        product(
            *(data[k] for k in ("futures", "policies", "levels", "research")), YEARS
        )
    )
    for row in data["rows"]:
        key = tuple(row[k] for k in ("future", "policy", "level", "research", "year"))
        check(key in expected, "unexpected or repeated history " + str(key))
        expected.remove(key)
        measures(row, FIELDS)
    check(not expected, "incomplete public history")


def schedule_panel(data, schedules):
    """Keep the common capital-first trajectory once, including the extra columns."""
    # The generator imports the public column catalogue from this module.
    from transition.schedules import SCHEDULES

    options = schedules["schedules"]
    check(options == SCHEDULES, "unexpected schedule descriptions or settings")
    reference = {
        (r["future"], r["policy"], r["year"]): r
        for r in data["rows"]
        if r["level"] == "near" and r["research"] == "learning"
    }
    expected = set(product(SCHEDULES, reference))
    compact = []
    benchmarks = {}
    for row in schedules["rows"]:
        name = row["schedule"]
        key = row["future"], row["policy"], row["year"]
        check((name, key) in expected, "unexpected or repeated schedule history")
        expected.remove((name, key))
        check(
            row["level"] == "near" and row["research"] == "learning",
            "mismatched schedule assumptions",
        )
        measures(row, FIELDS | PROTECTION)
        paid = row["compensation_m"]
        gap = row["compensation_gap_m"]
        check(
            abs(paid + gap - row["protection_target_m"]) < 2e-6,
            "income protection mismatch",
        )
        check(0 <= row["bridge_paid_m"] <= paid, "invalid income bridge payment")
        baseline = row["ref_low_secure_h"], row["ref_carer_secure_h"]
        check(
            benchmarks.setdefault((row["future"], row["year"]), baseline) == baseline,
            "different no-automation references",
        )
        if name == "capital":
            check(
                all(row[k] == reference[key][k] for k in FIELDS),
                "different reference history",
            )
            row = {k: v for k, v in row.items() if k not in FIELDS}
        compact.append(row)
    check(not expected, "incomplete schedule history")
    return {"schedules": {k: options[k] for k in SCHEDULES}, "rows": compact}


def render(data=None, schedules=None):
    if data is None:
        data = json.loads((ROOT / "public.json").read_bytes())
    if schedules is None:
        schedules = json.loads((ROOT / "schedules.json").read_bytes())
    validate(data)
    page = TEMPLATE
    for key, payload in (
        ("PLACES", places()),
        ("DEFAULTS", SPEC["defaults"]),
        ("DATA", data),
        ("SCHEDULES", schedule_panel(data, schedules)),
    ):
        marker = "@@" + key + "@@"
        check(page.count(marker) == 1, "missing or repeated block " + key)
        block = json.dumps(
            payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        )
        page = page.replace(marker, block.replace("<", "\\u003c"))
    return page.encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    target = ROOT / "index.html"
    if parser.parse_args().check:
        check(
            target.is_file() and target.read_bytes() == render(),
            "stale transition reader",
        )
    else:
        target.write_bytes(render())
