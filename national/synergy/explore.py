"""Build an offline comparison directly from the verified national records."""

import argparse
import json
import re

from inputs.transition import require
from renewal.batch import PACKAGES, conditions
from synergy import PAIRS, ROOT
from upkeep.analyse import flags, read

FIELDS = {
    "extra_job_years": 0,
    "extra_bill_relief_m": 2,
    "extra_unmet_spending_m": 2,
    "extra_imports_m": 2,
    "extra_water_mm3": 2,
    "mean_reliability_change_pp": 4,
    "contract_m": 2,
    "capital_m": 2,
    "unfunded_renewal_provision_m": 2,
    "unreplaced_m": 2,
    "maintenance_deferred_m": 2,
    "peak_unmet_household_m": 2,
}


def check_translation(source, local):
    """Preserve amounts, substitutions and the sizes of metric and package lists."""
    require(type(source) is type(local), "translation value type")
    if isinstance(source, dict):
        require(source.keys() == local.keys(), "language keys differ")
        for key, value in source.items():
            check_translation(value, local[key])
    elif isinstance(source, list):
        require(len(source) == len(local), "incomplete language list")
        for en, value in zip(source, local, strict=True):
            check_translation(en, value)
    else:

        def variables(value):
            return sorted(re.findall(r"\{[^{}]*\}|[0-9]+(?:\.[0-9]+)?%?", value))

        require(
            local.strip() and variables(source) == variables(local),
            "translation changed a number or placeholder",
        )


def languages():
    texts = {
        key: json.loads((ROOT / "languages" / (key + ".json")).read_bytes())
        for key in ("en", "ar", "ckb")
    }
    en = texts["en"]
    require(en["names"] == list(PACKAGES) and len(en["metrics"]) == len(FIELDS), "label alignment")
    for text in texts.values():
        check_translation(en, text)
    return texts


def render():
    labels = [*PACKAGES, *PAIRS]
    records = {}
    for r in read(ROOT / "data/runs.csv"):
        if r["limit_m"] == 0:
            continue
        key = f"{int(r['cell'])}/{int(r['limit_m'])}/{labels.index(r['package'])}/{int(r['freight_link'])}"
        cases = flags(r)
        grade = next((k for k in ("shared", "protected", "upkeep_current", "paid") if cases[k]), "gap")
        require(key not in records, "duplicate comparison")
        records[key] = [grade, *[round(r[k], 7) for k in FIELDS]]
    require(len(records) == 12771, "incomplete dashboard")
    data = {
        "settings": dict(conditions()),
        "names": labels,
        "precision": list(FIELDS.values()),
        "translations": languages(),
        "records": records,
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    return (ROOT / "template.html").read_text().replace("@@DATA@@", payload).encode()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    target = ROOT / "index.html"
    if cli.parse_args().check:
        require(target.read_bytes() == render(), "offline comparison drift")
    else:
        target.write_bytes(render())
