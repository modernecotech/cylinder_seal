"""Publish 25 years for every named policy in every world, including failures."""

import argparse
import json

from adaptive.integration import simulate
from adaptive.scenarios import FUTURES, PROFILES, ROOT, common, policy
from inputs.transition import require

FIELDS = [
    "year",
    "world",
    "decisions",
    "routes",
    "capabilities",
    "viable",
    "by_product",
    "spend_m",
    "redirected_m",
    "debt_m",
    "overdue_m",
    "external_gap_m",
    "service_pct",
    "secure_h",
    "low_secure_h",
    "carer_secure_h",
    "owner_secure_h",
    "contribution_m",
    "change_va_m",
    "healthy_ha",
    "diverted_mm3",
    "diverted_gwh",
    "participants",
    "renewal_m",
    "next_upkeep_m",
    "oil_m",
    "input_m",
    "research_m",
    "trials",
    "failed",
    "options",
    "delivery_pct",
    "supply_gwh",
    "reused_mm3",
    "firm_mw",
    "tech_m",
    "tech_gwh",
    "tech_mm3",
    "tech_hours",
    "compute_pct",
    "water_short_mm3",
    "grid_mw",
    "offline_mw",
    "finish_m",
    "paused_m",
    "retired_mw",
    "shift_m",
    "tariff",
    "unmet_gwh",
    "failed_m",
    "inventory_m",
    "lab_h",
    "lab_used_h",
    "engineering",
    "delivered_gwh",
    "surplus_gwh",
    "tech_fx_m",
    "total_debt_m",
    "programme_arrears_m",
    "old_arrears_m",
    "deferred_m",
    "essential_pct",
]


def build():
    rows = []
    for future in FUTURES:
        env = common(future)
        for key in PROFILES:
            for year in simulate(env, policy(key))["annual"]:
                rows.append(
                    dict(
                        future=future,
                        plan=key,
                        **{
                            k: round(year[k], 6) if type(year[k]) is float else year[k]
                            for k in FIELDS
                        },
                    )
                )
    return {"worlds": FUTURES, "plans": {k: policy(k) for k in PROFILES}, "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    f = ROOT / "public.json"
    raw = (
        json.dumps(build(), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        + "\n"
    ).encode()
    if parser.parse_args().check:
        require(f.read_bytes() == raw, "stale public data")
    else:
        f.write_bytes(raw)
