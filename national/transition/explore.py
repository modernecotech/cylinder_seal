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
SECTIONS = json.loads(
    TEMPLATE.split('id="metrics" type="application/json">', 1)[1].split("</script>", 1)[
        0
    ]
)
FIELDS = {key for section in SECTIONS.values() for key in section}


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
        missing = FIELDS - row.keys()
        if missing:
            raise ValueError("missing measures " + str(sorted(missing)))
        for k in FIELDS:
            v = row[k]
            if k in SCORES and v is None:
                continue
            if type(v) not in (int, float) or not isfinite(v):
                raise ValueError("invalid value for " + k)
        check(row["cell_ready"] in (0, 1), "invalid cell qualification")
        check(row["failed"] <= row["trials"], "failed trials exceed paid trials")
        check(row["cell_ready"] or not row["cell_orders_mwh"], "unqualified cell order")
    check(not expected, "incomplete public history")


def render(data=None):
    if data is None:
        data = json.loads((ROOT / "public.json").read_bytes())
    validate(data)
    page = TEMPLATE
    for key, payload in (
        ("PLACES", places()),
        ("DEFAULTS", SPEC["defaults"]),
        ("DATA", data),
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
