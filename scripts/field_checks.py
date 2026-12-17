"""Assess private, de-identified evidence without exporting the underlying records."""

import argparse
from collections import Counter
import json
from pathlib import Path
from render_readme import ROOT
from iraq.life import default_terms, replay
from iraq.life.access import local_checks
from iraq.life.fieldwork import books
from iraq.life.settlement import InputShortfall
from iraq.life.trade import register


def examine(initiatives, households):
    rate = json.loads((ROOT / "national/inputs/anchors.json").read_bytes())["imf"]["iqd_per_usd"]
    _, evaluations = books(initiatives, register([]), rate)
    result = dict(programmes=evaluations)
    if not isinstance(households, list):
        raise ValueError("expected household observations")
    if households:
        checks = local_checks(replay(**default_terms()), households)
        result.update(
            sample_months=len(checks),
            offers=Counter(x["offer"] for x in checks),
            failed=Counter(k for x in checks for k in x["failed"]),
            missing=Counter(k for x in checks for k in x["unknown"]),
            declined=Counter(k for x in checks for k in x["declined"]),
        )
    result["universal_access"] = "unverified"
    terms = default_terms()
    terms["policy"]["documented_orders"] = initiatives
    try:
        run = replay(**terms)
    except InputShortfall as exc:
        result["national_stop"] = str(exc)
    else:
        result["orders"] = run["programme_field_collections"]
        result["national_2050"] = {
            k: run["national"][-1][k] for k in ("exports_bn", "closing_fx_bn", "care_need_share")
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--initiatives", type=Path)
    parser.add_argument("--households", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            examine(
                *[json.loads(p.read_bytes()) if p else [] for p in (args.initiatives, args.households)]
            ),
            indent=2,
        )
    )
