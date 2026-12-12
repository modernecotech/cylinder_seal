"""One portable comparison of payment allocation under identical conditions."""

import argparse
import json

from household import DESIGN, GROUPS, ROOT
from household.analyse import read
from inputs.transition import require
from model import Data
from renewal.batch import conditions
from synergy.explore import check_translation

POLICIES = ("regional", "redirect", "guarded")
FIELDS = (
    "redirect_m",
    "gap_m",
    "lower_gap_m",
    "middle_gap_m",
    "higher_gap_m",
    "closing_m",
    "care_place_years",
    "job_years",
)


def render():
    labels = {
        key: json.loads((ROOT / "languages" / (key + ".json")).read_bytes())
        for key in ("en", "ar", "ckb")
    }
    en = labels["en"]
    for text in labels.values():
        check_translation(en, text)
    require(
        en["cases"] == DESIGN["packages"] and en["areas"] == [a["area"] for a in Data().areas], "labels"
    )
    settings = dict(conditions())
    data = {}
    for r in read(ROOT / "data/runs.csv"):
        if r["rule"] in POLICIES:
            key = f"{int(r['cell'])}/{en['cases'].index(r['package'])}/{POLICIES.index(r['rule'])}"
            require(key not in data, "duplicate record")
            data[key] = [round(r[k], 8) for k in FIELDS]
    areas = {}
    for r in read(ROOT / "data/areas.csv"):
        if r["rule"] in POLICIES[1:] and r["group"] == GROUPS[0]:
            key = f"{en['cases'].index(r['package'])}/{en['areas'].index(r['area'])}/{POLICIES.index(r['rule'])}"
            require(key not in areas, "duplicate area")
            areas[key] = round(r["redirect_m"], 8)
    require(len(areas) == 180 and len(data) == 1935, "incomplete dashboard")
    payload = json.dumps(
        {"labels": labels, "settings": settings, "data": data, "areas": areas},
        separators=(",", ":"),
        allow_nan=False,
        ensure_ascii=False,
    )
    return (
        (ROOT / "template.html")
        .read_text()
        .replace("@@DATA@@", payload.replace("<", "\\u003c"))
        .encode()
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    dest = ROOT / "index.html"
    if cli.parse_args().check:
        require(dest.read_bytes() == render(), "household comparison page drift")
    else:
        dest.write_bytes(render())
