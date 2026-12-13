"""One set of annual observations for the offline reader and downloadable tables."""

import csv
import io
import json
from hashlib import sha256
from math import fsum

from engine import NATIONAL
from engine.geography.register import register
from inputs.transition import require

from . import ROOT, SPEC, run


def annual(result):
    projects_by_year = {}
    for row in result.get("projects", []):
        projects_by_year.setdefault(row["year"], []).append(row)
    for i, year in enumerate(result["annual"]):
        projects = projects_by_year.get(year["year"], [])
        homes = result["households"][4 * i : 4 * i + 3]
        months = result["monthly"][12 * i : 12 * i + 12]
        require(
            all(r["year"] == year["year"] for r in projects + homes + months),
            "annual boundary mismatch",
        )
        sums = {
            name: fsum(r[name] for r in projects)
            for name in (
                "sales",
                "exports",
                "imports",
                "wages",
                "dividend",
                "paid_in",
                "loan",
                "interest",
                "principal",
                "writeoff",
                "investment",
                "reinvest",
                "tax",
                "closing",
                "equity",
                "profit",
                "recovered_t",
                "rejects_t",
                "places",
                "power",
                "water",
            )
        }
        yield dict(
            year=year["year"],
            **sums,
            operating_income=sums["wages"] + sums["profit"] + sums["interest"],
            low=homes[0]["income_usd_person"],
            middle=homes[1]["income_usd_person"],
            high=homes[2]["income_usd_person"],
            gap=homes[2]["income_usd_person"] - homes[0]["income_usd_person"],
            population=year["population"],
            revenue=year["revenue"],
            oil=fsum(r["oil_m"] for r in months),
            national_debt=year["debt"],
            service_gap=year["service_gap"],
            arrears=year["arrears"],
            jobs=year["employment"],
            grid=year["reliability"],
            access=year["access"],
            stress=year["stress"],
            months_unpaid=sum(m["arrears_m"] > 1e-6 for m in months),
            claims_low=fsum(r["claims"][0] for r in projects),
            distributions_low=fsum(r["payouts"][0] for r in projects),
            losses_low=fsum(r["losses"][0] for r in projects),
            closures=sum(r["status"] == "closed" for r in projects),
        )


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def table(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: encode(v) if isinstance(v, list) else v for k, v in row.items()})
    return stream.getvalue().encode()


def files():
    scenarios = {}
    accounts, enterprises = [], []
    for future in SPEC["futures"]:
        scenarios[future] = {}
        for plan in SPEC["plans"]:
            result = run(plan, future)
            series = list(annual(result))
            firms = result.get("projects", [])
            scenarios[future][plan] = dict(years=series, firms=firms)
            for target, rows in ((accounts, series), (enterprises, firms)):
                target.extend(dict(future=future, plan=plan, **r) for r in rows)
    areas = {line["area"] for line in SPEC["lines"]}
    fields = ("residents", "grid_hours_day", "large_establishments", "heritage")
    evidence = {r["id"]: {k: r[k] for k in fields} for r in register() if r["id"] in areas}
    bundle = encode(dict(spec=SPEC, scenarios=scenarios, evidence=evidence))
    bundle = bundle.replace("<", "\\u003c")
    html = (ROOT / "template.html").read_text().replace("@@BUNDLE@@", bundle)
    outputs = {
        "annual.csv": table(accounts),
        "enterprises.csv": table(enterprises),
        "index.html": html.encode(),
    }
    sources = [
        *NATIONAL.glob("*.py"),
        *(NATIONAL / "engine").rglob("*.py"),
        *(NATIONAL / "inputs").glob("*"),
        *ROOT.glob("*.py"),
        ROOT / "assumptions.json",
        ROOT / "template.html",
        ROOT / "published.json",
        NATIONAL / "choices/design.json",
        *(NATIONAL / "atlas").glob("*.csv"),
        *(NATIONAL / "atlas").glob("*.json"),
    ]
    receipt = dict(
        contract="iraq.development/1",
        years=len(accounts),
        enterprise_years=len(enterprises),
        sources={
            str(p.relative_to(NATIONAL)): sha256(p.read_bytes()).hexdigest()
            for p in sorted(sources)
            if p.is_file()
            and p.name
            not in (
                "receipt.json",
                "public.json",
                "comparison.csv",
                "experiments.csv",
                "inventory.csv",
            )
        },
        outputs={name: sha256(data).hexdigest() for name, data in outputs.items()},
    )
    outputs["receipt.json"] = (json.dumps(receipt, indent=2) + "\n").encode()
    return outputs
