"""One result per place and national account per public milestone."""

import argparse
import json

from coupled.base import CASES, DATES, PUBLIC, ROOT, TERMS, common, settings
from coupled.settle import FLOW, MEANS
from coupled.simulation import simulate
from inputs.transition import require

ADDITIONAL = [
    "total_debt_m",
    "reserves_m",
    "external_gap_m",
    "va_m",
    "change_va_m",
    "revenue_m",
    "national_imports_m",
    "programme_arrears_m",
    "treasury_m",
    "household_income_m",
    "lost_consumption_m",
    "reference_access_pct",
]


def build():
    output = []
    for f in PUBLIC:
        env = common(f)
        for key in CASES:
            plan = simulate(env, settings(key), keep=DATES)
            for r in plan["areas"] + [
                dict(r, area="Iraq") for r in plan["annual"] if r["year"] in DATES
            ]:
                fields = FLOW + MEANS + (ADDITIONAL if r["area"] == "Iraq" else [])
                output.append(
                    {"case": key, "future": f, "year": r["year"], "area": r["area"]}
                    | {k: round(r.get(k, 0.0), 6) for k in fields}
                )
    return {
        "cases": [{"id": k, "settings": settings(k)} for k in CASES],
        "terms": TERMS,
        "futures": PUBLIC,
        "rows": output,
        "places": common("central").locations,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    path = ROOT / "public.json"
    data = (
        json.dumps(build(), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        + "\n"
    ).encode()
    if parser.parse_args().check:
        require(path.read_bytes() == data, "stale public comparison")
    else:
        path.write_bytes(data)
