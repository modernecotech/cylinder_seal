"""Full-population transition in the standard national build."""

import csv
import json
from math import fsum
from pathlib import Path

from . import handover_terms, replay
from .handover import LEDGERS, REGIONS

FILES = (
    "handover.html",
    "handover_terms.json",
    *(k + ".csv" for k in (*LEDGERS, REGIONS, "handover_monthly", "handover_fx")),
)


def provision_checks(run):
    """Test national provision without wages, transfers or variable dividends.

    Housing is annual. Do not credit a closing stock to earlier months.
    Absent physical series can never qualify a comparison case.
    """
    from .security import EPS

    failed = set()
    for h in run["programme_statements"]:
        if (
            h["required_iqd"] > min(h["guaranteed_iqd"], h["current_issue_iqd"]) + EPS
            or max(h["no_earnings_gap_iqd"], h["unmet_essential_iqd"]) > EPS
        ):
            failed.add((h["year"], h["month"]))
    years = run["national"]
    for j, (m, p) in enumerate(
        zip(run["programme_monthly"], run["programme_resident_provision"], strict=True)
    ):
        basic = (
            (p["year"], p["month"]) not in failed
            and p["financial_coverage"]
            and not p["missing_goods"]
            and m["guarantee_gap_m"] <= 1e-7
            and m["guarantee_due_m"] - m["current_issue_m"] <= EPS
        )
        opening, closing = years[j // 12 : j // 12 + 2]
        homes = (closing if m["month"] == 12 else opening)["remaining_gap"]
        water = (
            max(
                m.get("municipal_short_mm3", float("inf")),
                m.get("process_short_mm3", float("inf")),
                m.get("farm_need_mm3", float("inf")) - m["farm_mm3"],
            )
            <= EPS
        )
        power = m.get("essential_short_gwh", float("inf")) <= EPS
        care = m.get("care_gap_h", float("inf")) <= EPS
        services = max(m["missed_service_m"], m["service_gap_m"]) <= EPS
        yield dict(
            minimum_without_pay=basic,
            housing_gap=homes,
            water_met=water,
            power_met=power,
            care_met=care,
            services_met=services,
            provision_met=basic and homes <= EPS and water and power and care and services,
        )


def national_rows(run):
    funding = """free_operating_m owner_due_m renewal_reserve_m return_deduction_m
        senior_unpaid_m net_productive_m dividend_rate dividend_reserved_m retained_release_m""".split()
    physical = """care_need_h base_care_h extra_care_h care_gap_h extra_care_limit
        extra_care_m extra_care_fx_m care_room_m care_vacancy_h care_training_h care_mentor_h
        care_graduated_fte care_qualified_fte care_willing_fte care_hire_h care_hire_pay_m
        care_openings_fte care_premium_m care_connection care_grid_gwh care_requested_gwh
        care_spare_gwh care_training_target_fte missed_service_m municipal_short_mm3
        process_short_mm3 water_short_mm3 essential_short_gwh""".split()
    for check, m, *rows in zip(
        provision_checks(run),
        run["programme_monthly"],
        *(run["programme_" + k] for k in LEDGERS),
        strict=True,
    ):
        yield (
            {k: v for row in rows for k, v in row.items()}
            | {k: m[k] for k in funding}
            | {k: m[k] for k in physical if k in m}
            | check
        )


def december(run, year):
    return next(r for r in national_rows(run) if r["year"] == year and r["month"] == 12)


def reader(run):
    areas = {}
    for a in run["programme_" + REGIONS]:
        areas.setdefault(a["area"], []).append(
            [round(a["people"], 4), round(a["coverage"], 8), a["financial_coverage"]]
        )
    households = [[] for _ in range(288)]
    for s in run["programme_statements"]:
        i = (s["year"] - 2027) * 12 + s["month"] - 1
        households[i].append(
            [
                s["group"],
                round(s["people"], 4),
                round(s["spent_iqd"], 4),
                round(s["ordinary_spent_iqd"], 4),
            ]
        )
    data = json.dumps(
        dict(
            months=[
                {k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()}
                for row in national_rows(run)
            ],
            areas=areas,
            households=households,
        ),
        allow_nan=False,
        separators=(",", ":"),
    )
    return (
        Path(__file__)
        .with_name("handover.html")
        .read_text()
        .replace("__IRAQ__", data.replace("<", r"\u003c"))
    )


def tables(run):
    for k in (*LEDGERS, REGIONS):
        yield k, run["programme_" + k]
    yield "handover_monthly", run["programme_monthly"]
    yield "handover_fx", run["programme_foreign_account"]


def publish(folder, write_csv):
    terms = handover_terms()
    run = replay(**terms)
    for name, rows in tables(run):
        write_csv(folder / (name + ".csv"), rows)
    (folder / "handover_terms.json").write_text(json.dumps(terms, allow_nan=False, indent=2) + "\n")
    (folder / "handover.html").write_text(reader(run))
    return FILES


def verify(folder):
    terms = json.loads((folder / "handover_terms.json").read_bytes())
    if terms != handover_terms():
        raise ValueError("stale worker assumptions")
    run = replay(**terms)
    for name, rows in tables(run):
        with (folder / (name + ".csv")).open(newline="") as file:
            for observed, r in zip(csv.DictReader(file), rows, strict=True):
                if any(observed.get(k) != ("" if v is None else str(v)) for k, v in r.items()):
                    raise ValueError("worker replay mismatch " + name)
    if reader(run) != (folder / "handover.html").read_text():
        raise ValueError("worker reader mismatch")
    return dict(
        transition_months=len(run["programme_worker_roles"]),
        governorate_months=len(run["programme_regional_provision"]),
        resident_months=round(fsum(r["people"] for r in run["programme_resident_provision"])),
    )
