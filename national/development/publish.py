"""One set of annual observations for the offline reader and downloadable tables."""

import csv
import io
import json
from hashlib import sha256
from math import fsum

from engine import NATIONAL
from engine.geography.register import register
from inputs.transition import require

from . import NETWORK, ROOT, SPEC, integrated, run


def annual(result):
    projects_by_year = {}
    buffer = {}
    for entry in result["transactions"]:
        if entry["item"] in ("contingency draw", "contingency deposit"):
            sign = 1 if entry["item"] == "contingency draw" else -1
            year = entry["year"]
            buffer[year] = buffer.get(year, 0) + sign * entry["usd_m"]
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
        row = dict(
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

        if "development" in year:
            row.update(year["development"])
            for name in (
                "internal",
                "new_demand",
                "replaced",
                "displaced_sales",
                "rival_wages",
                "rival_profit",
                "rival_tax",
                "foreign_haul",
                "local_haul",
            ):
                row[name] = fsum(r[name] for r in projects)
            row.update(
                final_sales=row["sales"] - row["internal"],
                trade_change=row["exports"]
                + row["replaced"]
                - row["imports"]
                - row["task_imports"],
                net_income=row["operating_income"] - row["rival_wages"] - row["rival_profit"],
                direct_tax=row["tax"] - row["rival_tax"] + row["task_tax"],
                payouts=row["dividend"] + row["task_return"] - row["levy"],
                paid_low=row["distributions_low"] + row["task_return_low"],
                low_spent=homes[0]["actual_usd_person"],
                high_spent=homes[2]["actual_usd_person"],
                unmet=year["household_gap"],
                spending=year["actual_spending"],
                public_works=year["ceiling"] - year["legacy"],
                capital=year["committed"],
                services=year["funded_extra_m"],
                cancelled=year["cancelled_m"],
                value_added=year["va"],
                national_imports=year["fx"],
                national_exports=year["exports"],
                total_protection=year["protection"] + row["compensation"],
                salaries=fsum(m["salary_m"] for m in months),
                pensions=fsum(m["pensions_m"] for m in months),
                rail_capital=year["rail"],
                rail_power=fsum(m["rail_gwh"] for m in months),
                service_target=year["service_target_m"],
                service_paid=year["service_paid_m"],
                service_arrears=months[-1]["service_arrears_m"],
                interest_public=fsum(m["interest_m"] for m in months),
                obligations=year["existing"],
                draw_buffer=buffer[year["year"]],
                net_borrowing=fsum(m["gross_borrowing_m"] - m["principal_m"] for m in months),
                arrears_change=fsum(m["delayed_m"] - m["arrears_paid_m"] for m in months),
            )
            funded = fsum(
                row[name] for name in ("revenue", "net_borrowing", "draw_buffer", "arrears_change")
            )
            require(abs(funded - row["obligations"]) < 1e-6, "unreconciled public budget")
        yield row


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def table(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: encode(v) if isinstance(v, list) else v for k, v in row.items()})
    return stream.getvalue().encode()


def comparison(spec, simulate):
    scenarios = {}
    accounts, enterprises = [], []
    for future in spec["futures"]:
        scenarios[future] = {}
        for plan in spec["plans"]:
            result = simulate(plan, future)
            series = list(annual(result))
            firms = result.get("projects", [])
            scenarios[future][plan] = {"years": series, "firms": firms}
            for target, rows in ((accounts, series), (enterprises, firms)):
                target.extend(dict(future=future, plan=plan, **r) for r in rows)
    return {"spec": spec, "scenarios": scenarios}, accounts, enterprises


def files():
    original, accounts, enterprises = comparison(SPEC, run)
    # This publication replays the frozen seven-business study including its original deflator.
    def historical(plan, future):
        plans = NETWORK["plans"]
        selected = plans[plan] | {"historical_prices": True}
        return integrated(plan, future, NETWORK | {"plans": plans | {plan: selected}})

    national, years, operators = comparison(NETWORK, historical)
    areas = {line["area"] for line in SPEC["lines"] + NETWORK["lines"]}
    fields = (
        "residents",
        "grid_hours_day",
        "large_establishments",
        "heritage",
        "agriculture_share",
        "manufacturing_share",
        "participation",
        "wetland",
    )
    evidence = {r["id"]: {k: r[k] for k in fields} for r in register() if r["id"] in areas}
    bundle = encode(dict(**original, national=national, evidence=evidence))
    bundle = bundle.replace("<", "\\u003c")
    html = (ROOT / "template.html").read_text().replace("@@BUNDLE@@", bundle)
    outputs = {
        "national.csv": table(years),
        "network.csv": table(operators),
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
        ROOT / "network.json",
        NATIONAL / "engine/technology/tasks.json",
        *(NATIONAL / f"{study}/design.json" for study in ("household", "services", "society")),
        NATIONAL / "society/futures.json",
        NATIONAL / "adaptive/worlds.json",
        NATIONAL / "adaptive/plans.json",
        NATIONAL / "coupled/sites.json",
        NATIONAL / "coupled/policy.json",
        ROOT / "template.html",
        ROOT / "published.json",
        NATIONAL / "choices/design.json",
        *(NATIONAL / "atlas").glob("*.csv"),
        *(NATIONAL / "atlas").glob("*.json"),
    ]
    receipt = {
        "contract": "iraq.development/2",
        "national_years": len(years),
        "linked_enterprise_years": len(operators),
        "years": len(accounts),
        "enterprise_years": len(enterprises),
        "sources": {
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
        "outputs": {name: sha256(data).hexdigest() for name, data in outputs.items()},
    }
    outputs["receipt.json"] = (json.dumps(receipt, indent=2) + "\n").encode()
    return outputs
