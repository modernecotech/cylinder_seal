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


def national_rows(run):
    funding = """free_operating_m owner_due_m renewal_reserve_m return_deduction_m
        senior_unpaid_m net_productive_m dividend_rate dividend_reserved_m retained_release_m""".split()
    for m, *rows in zip(
        run["programme_monthly"], *(run["programme_" + k] for k in LEDGERS), strict=True
    ):
        yield {k: v for row in rows for k, v in row.items()} | {k: m[k] for k in funding}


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
