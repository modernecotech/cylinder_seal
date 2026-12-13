"""Matched 300-month national backdrops. Only the annual sufficient statistics travel."""

import json
from pathlib import Path

import choices
from drivers import schedule
from model import Data

ROOT = Path(__file__).resolve().parent
FUTURES = json.loads((ROOT / "futures.json").read_bytes())


def anchor(name, overrides=None, *, resources=False):
    data = Data()
    paths = {
        k: v if isinstance(v, list) else [[2027, v]]
        for k, v in (FUTURES[name] | (overrides or {})).items()
    }
    trajectory = schedule(data, paths)
    national = choices.run(data, "chain", paths=paths)
    areas = [
        (
            a["area"],
            a["residents"] / data.a["census"]["people"],
            a["rural"] / a["residents"] + a["vulnerability"],
        )
        for a in data.areas
    ]
    mean = sum(w * r for _, w, r in areas)
    exposure = [(a, w, r - mean) for a, w, r in areas]
    if abs(sum(w for _, w, _ in areas) - 1) > 1e-8:
        raise ValueError("regional coverage")
    rows = []
    for i, a in enumerate(national["annual"]):
        y = a["year"]
        t = trajectory[y]
        month = national["monthly"][12 * i : 12 * i + 12]
        homes = national["households"][4 * i : 4 * i + 3]
        # Adults here mean both older and working-age census bands, including non-workers.
        adults = a["working_age"] + a["older"]
        factor = a["population"] / adults
        per = [h["income_usd_person"] * factor for h in homes]
        if len(month) != 12 or any(m["year"] != y for m in month):
            raise ValueError("annual boundary")
        rows.append(
            {
                "year": y,
                "adult_m": adults / 1e6,
                "dependents": factor - 1,
                "incomes": per,
                "access": a["access"],
                "quality": a["ai_quality"],
                "reliability": a["reliability"],
                "wet": sum(
                    1 - m["water_short_mm3"] / m["water_need_mm3"] for m in month
                )
                / 12,
                "firm": sum(
                    min(m["served_gwh"] / m["load_gwh"], m["process_water_ratio"])
                    for m in month
                )
                / 12,
                "rail_m": a["rail"],
                "salaries_m": sum(m["salary_m"] for m in month),
                "pensions_m": sum(m["pensions_m"] for m in month),
                "debt_m": a["debt"],
                "survey_gap_m": a["survey_difference_m"],
                "pet_m2": a["shade_active_m2"],
                "pet_jobs": a["chain_jobs"],
                "pet_maintenance_m2": sum(
                    x["maintained_m2"] for x in national["chain"] if x["year"] == y
                ),
                "oil": t.get("oil", 1),
                "inflow": t.get("inflow", 1),
                "ai": t.get("ai", data.p["defaults"]["ai"]),
                "heat": t.get("heat", 1),
                "cost": t.get("cost", 1),
            }
        )
        if resources:
            # Allow a regional replay to read the same physical dispatch without
            # allocating a second load to existing trains or computing facilities.
            rows[-1].update(
                irrigation=sum(m["crop_ratio"] for m in month) / 12,
                nonfarm_mm3=sum(
                    max(0, m["withdrawn_mm3"] - m["farm_mm3"]) for m in month
                ),
                general_gwh=sum(
                    max(0, m["served_gwh"] - m["rail_gwh"] - m["host_gwh"])
                    for m in month
                ),
            )
    return {
        "future": name,
        "rail_id": data.rail["publication_id"],
        "areas": exposure,
        "years": rows,
    }
