"""Build an offline comparison directly from the verified national records."""

import argparse
import json

from inputs.transition import require
from renewal.batch import PACKAGES, conditions
from synergy import PAIRS, ROOT
from upkeep.analyse import flags, read

FIELDS = {
    "extra_job_years": ("Extra job-years", 0),
    "extra_bill_relief_m": ("Household bill relief · $m", 2),
    "extra_unmet_spending_m": ("Unfunded spending change · $m", 2),
    "extra_imports_m": ("Imports change · $m", 2),
    "extra_water_mm3": ("Water demand change · million m³", 2),
    "mean_reliability_change_pp": ("Electricity served · change in pp", 4),
    "contract_m": ("Service contracts · $m", 2),
    "capital_m": ("Public capital · $m", 2),
    "unfunded_renewal_provision_m": ("Missing renewal deposits · $m", 2),
    "unreplaced_m": ("Unreplaced assets · $m", 2),
    "maintenance_deferred_m": ("Deferred upkeep · $m", 2),
    "peak_unmet_household_m": ("Peak unfunded household spending · $m", 2),
}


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
        "metrics": list(FIELDS.values()),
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
