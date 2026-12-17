"""One named-worker comparison in the standard national build."""

import csv
import json
from pathlib import Path

from . import handover_terms, replay
from .handover import LEDGERS

FILES = (
    "handover.html",
    "handover_terms.json",
    *(k + ".csv" for k in (*LEDGERS, "handover_monthly", "handover_fx")),
)


def december(run, year):
    """Keep the four streams visible in single-case JSON without printing 24 years."""
    fields = """person region status paid_h common_iqd base_iqd growth_iqd care_iqd service_real_iqd
                domestic_earned_iqd transition_iqd outstanding_iqd distribution_iqd
                foreign_wage_usd remittance_usd sold_usd rate converted_iqd closing_usd closing_iqd
                covered_share missing_goods physical_access""".split()
    for rows in zip(*(run["programme_" + k] for k in LEDGERS), strict=True):
        if (rows[0]["year"], rows[0]["month"]) == (year, 12):
            item = {k: v for r in rows for k, v in r.items()}
            yield {k: item[k] for k in fields}


def reader(run):
    groups = {}
    fields = """status original_h training_h transfer_h base_iqd growth_iqd common_iqd care_iqd optional_iqd service_real_iqd local_price
        need_iqd covered_share gap_iqd missing_goods opening_iqd domestic_earned_iqd transition_iqd
        converted_iqd pension_iqd rights_iqd distribution_iqd gain_dividend_iqd ordinary_spent_iqd closing_iqd
        outstanding_iqd opening_usd foreign_wage_usd remittance_usd sold_usd closing_usd rate""".split()
    for rows in zip(*(run["programme_" + k] for k in LEDGERS), strict=True):
        item = {k: v for r in rows for k, v in r.items()}
        groups.setdefault(item["person"], []).append(
            [round(item[k], 4) if isinstance(item[k], float) else item[k] for k in fields]
        )
    data = json.dumps(
        dict(panel=handover_terms()["policy"]["handover"]["panel"], fields=fields, rows=groups),
        allow_nan=False,
        separators=(",", ":"),
    )
    return (
        Path(__file__)
        .with_name("handover.html")
        .read_text()
        .replace("__PANEL__", data.replace("<", r"\u003c"))
    )


def tables(run):
    for k in LEDGERS:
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
    return len(run["programme_worker_roles"])
