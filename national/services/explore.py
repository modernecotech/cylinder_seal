"""Build the offline public service comparison from matched national runs."""

import argparse
import json
from math import isclose

from inputs.transition import require
from renewal.batch import conditions
from services import DESIGN, ROOT
from services.analyse import read
from synergy.explore import check_translation

RULES = ("fixed", "limited", "indexed", "brake", "both", "lean")
PATHS = ("model", "medium")
INPUTS = ("oil", "inflow", "grid_loss", "port_capacity_t", "bank_inflow_m", "technicians", "cost")
FIELDS = (
    "paid_2051_usd_person",
    "target_usd_person",
    "access_2051",
    "cancelled_m",
    "unbudgeted_m",
    "service_gap_m",
    "peak_arrears_m",
    "closing_debt_m",
    "job_years",
    "gap_m",
)


def languages():
    labels = {
        lang: json.loads((ROOT / "languages" / (lang + ".json")).read_bytes())
        for lang in ("en", "ar", "ckb")
    }
    en = labels["en"]
    for text in labels.values():
        check_translation(en, text)
    require(
        en["cases"] == DESIGN["packages"]
        and tuple(DESIGN["rules"]) == RULES
        and len(en["how"]) == len(en["policies"]) == len(RULES)
        and tuple(DESIGN["populations"]) == PATHS
        and len(en["demography"]) == len(en["paths"]) == len(PATHS)
        and len(en["inputs"]) == len(INPUTS),
        "service comparison labels out of order",
    )
    return labels


def records(path, settings):
    """Keep one complete group of six rules for every matched comparison."""
    cases = DESIGN["packages"]
    result = {}
    for row in read(path):
        cell = row["cell"]
        require(
            cell in settings and all(row[k] == v for k, v in settings[cell].items()),
            "economic setting differs from the national run",
        )
        package = cases.index(row["package"])
        key = f"{int(cell)}/{package}/{PATHS.index(row['population'])}"
        group = result.setdefault(key, [None] * len(RULES))
        i = RULES.index(row["rule"])
        require(group[i] is None, "duplicate service comparison row")
        require(
            row["target_usd_person"] > 0
            and row["paid_2051_usd_person"] >= 0
            and 0 <= row["access_2051"] <= 1,
            "invalid service comparison value",
        )
        group[i] = [round(row[k], 8) for k in FIELDS]
    require(
        len(result) == len(settings) * len(cases) * len(PATHS)
        and all(None not in group for group in result.values()),
        "incomplete service comparison",
    )
    # The chart uses one per-person target for all policies in the same setting.
    target = FIELDS.index("target_usd_person")
    for group in result.values():
        require(
            all(isclose(row[target], group[0][target]) for row in group),
            "inconsistent service targets",
        )
    return result


def render():
    settings = dict(conditions())
    require(len(settings) == 129 and 0 in settings, "expected reference and 128 settings")
    payload = {
        "labels": languages(),
        "settings": {k: [values[name] for name in INPUTS] for k, values in settings.items()},
        "fields": FIELDS,
        "data": records(ROOT / "data/runs.csv", settings),
    }
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    require(template.count("@@DATA@@") == 1, "expected one service data block")
    data = json.dumps(
        payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False, sort_keys=True
    )
    return template.replace("@@DATA@@", data.replace("<", "\\u003c")).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    output = ROOT / "index.html"
    if parser.parse_args().check:
        require(output.is_file() and output.read_bytes() == render(), "service comparison page drift")
    else:
        output.write_bytes(render())
