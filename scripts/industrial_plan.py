"""Publish the annual work programme using one fresh run of the national model."""

import argparse
import csv
import json
from math import fsum
from string import Template

from national_statements import annual_accounts, grid, value, replace_tables
from render_readme import ROOT, table  # also locates the national package
from iraq.life import compare
from iraq.planning import (
    HERE,
    RATE,
    YEARS,
    build,
    by_year,
    records,
    same,
    service_register,
    export_register,
)

DOCS = ROOT / "docs"
OUT = ROOT / "national/output/industrial-plan.html"


class Guide(Template):
    delimiter = "@"


def markets(run, lines):
    """Activity turnover overlaps with household and export accounts. Keep it outside costs."""
    capital = {(r["year"], r["project"]): r for r in lines if r["group"] == "Community facilities"}
    result = []
    for a in run["activities"]:
        if a["year"] not in YEARS:
            continue
        c = capital.get((a["year"], a["activity"]), {})
        result.append(
            dict(
                year=a["year"],
                activity=a["activity"],
                market=a["parent"],
                site_local_iqd_bn=c.get("local_iqd_bn", 0),
                site_fx_usd_m=c.get("fx_usd_m", 0),
                resident_uses_m=a["resident_uses_m"],
                visitor_uses_m=a["visitor_uses_m"],
                household_sales_iqd_bn=a["households_bn"] * RATE,
                public_purchases_iqd_bn=a["public_bn"] * RATE,
                visitor_sales_usd_m=a["visitor_bn"] * 1000,
                rights_usd_m=a["rights_bn"] * 1000,
            )
        )
    same(
        fsum(r["site_fx_usd_m"] for r in result),
        fsum(r["fx_usd_m"] for r in capital.values()),
        "Venue FX",
    )
    same(
        fsum(r["site_local_iqd_bn"] for r in result),
        fsum(r["local_iqd_bn"] for r in capital.values()),
        "Venue IQD",
    )
    return result


def annual_table(rows, headings, fields):
    return grid(
        ["Year", *headings], [[r["year"], *(value(r[k]) for k in fields.split())] for r in rows]
    )


def guide(annual, lines, launch):
    budget = annual_table(
        annual,
        [
            "Capital IQD",
            "Capital FX",
            "Public IQD",
            "Public FX",
            "Upkeep IQD",
            "Upkeep FX",
            "Total IQD",
            "Total FX",
        ],
        "capital_iqd_tn capital_fx_bn public_iqd_tn public_fx_bn upkeep_iqd_tn upkeep_fx_bn programme_iqd_tn programme_fx_bn",
    )
    supply = annual_table(
        annual,
        [
            "Kit ordered",
            "Iraqi invoices",
            "Finished imports",
            "Raw inputs",
            "Specialist parts",
            "Loan draws",
            "Debt service",
        ],
        "machinery_orders_bn iraqi_machinery_bn finished_machine_fx_bn machinery_raw_fx_bn machinery_parts_fx_bn loan_draw_bn debt_service_bn",
    )
    calendar = grid(
        ["Year", "Industrial work", "Services and enterprise", "What to verify"],
        [[r["year"], r["industry"], r["community"], r["customer_test"]] for r in annual],
    )
    pilots = [r for r in launch if r["pilot_usd_m"]]
    startup = grid(
        [
            "Proposed first tender",
            "Candidate area",
            "First customer",
            "Local IQD bn",
            "FX $m",
            "Acceptance test",
        ],
        [
            [
                p["package"],
                p["candidate"],
                p["first_customer"],
                value(p["pilot_iqd_bn"]),
                value(p["pilot_fx_usd_m"]),
                p["acceptance"],
            ]
            for p in pilots
        ],
    )
    lots = grid(
        [
            "Order year",
            "Factory programme",
            "Local IQD bn",
            "Plant $m",
            "Controls $m",
            "Spares $m",
            "Loan within FX $m",
            "Opens",
        ],
        [
            [
                p["year"],
                p["package"],
                *(
                    value(p[k])
                    for k in (
                        "local_iqd_bn",
                        "plant_fx_usd_m",
                        "controls_fx_usd_m",
                        "spares_fx_usd_m",
                        "loan_usd_m",
                    )
                ),
                p["opens"],
            ]
            for p in launch
        ],
    )
    remit = grid(
        ["Lead and package", "Iraqi work", "Imported equipment and parts", "Follow-on sale"],
        [
            [
                p["lead"] + " · " + p["package"],
                p["iraqi_scope"],
                p["plant"] + ". " + p["controls"] + ". " + p["spares"] + ".",
                p["next_product"],
            ]
            for p in pilots
        ],
    )
    grouped = by_year(lines)
    sectors = sorted({r["group"] for r in lines})

    def group_row(year, group):
        entries = [r for r in grouped[year] if r["group"] == group]
        return [value(fsum(r[k] for r in entries)) for k in ("local_iqd_bn", "fx_usd_m")]

    breakdown = grid(
        ["Work", "2027 IQD", "2027 FX", "2033 IQD", "2033 FX", "2050 IQD", "2050 FX"],
        [[g, *group_row(2027, g), *group_row(2033, g), *group_row(2050, g)] for g in sectors],
    )
    return Guide((HERE / "guide.md.in").read_text()).substitute(
        budget=budget,
        supply=supply,
        calendar=calendar,
        startup=startup,
        lots=lots,
        remit=remit,
        breakdown=breakdown,
    )


def publication(run):
    annual, lines, launch = build(run)
    activity = markets(run, lines)
    for a, c, base in zip(annual, records("calendar.csv"), annual_accounts(run), strict=True):
        if (
            int(c["year"]) != a["year"]
            or a["year"] != base["year"]
            or None in c
            or not all(c.values())
        ):
            raise ValueError("Invalid annual calendar")
        same(a["resident_monthly_iqd"], base["monthly_iqd"], "Resident credit")
        same(a["resident_issue_nominal_iqd_tn"], base["issued_iqd_tn"], "Issue")
        a.update(
            debt_service_bn=a["principal_bn"] + a["interest_bn"],
            **{k: v for k, v in c.items() if k != "year"},
        )
    outputs = {
        "data/iraq-programme.csv": table(annual),
        "data/iraq-invoices.csv": table(lines),
        "data/iraq-industrial-orders.csv": table(launch),
        "data/iraq-local-markets.csv": table(activity),
        "data/iraq-service-orders.csv": table(service_register(run)),
        "data/iraq-export-orders.csv": table(export_register(run, lines)),
        "iraq-industrial-plan.md": guide(annual, lines, launch),
    }
    # Use the same rounded CSV values in both the HTML and the published downloads.
    data = {
        k: list(csv.DictReader(outputs["data/iraq-" + k + ".csv"].splitlines()))
        for k in (
            "programme",
            "invoices",
            "industrial-orders",
            "local-markets",
            "service-orders",
            "export-orders",
        )
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    html = (HERE / "reader.html").read_text().replace("__PLAN_DATA__", payload)
    front = annual_table(
        annual,
        [
            "Capital IQD",
            "Capital FX",
            "Launch IQD",
            "Launch FX",
            "Public IQD",
            "Public FX",
            "Upkeep IQD",
            "Upkeep FX",
        ],
        "capital_iqd_tn capital_fx_bn launch_iqd_tn launch_fx_bn public_iqd_tn public_fx_bn upkeep_iqd_tn upkeep_fx_bn",
    )
    return outputs, html, front


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    run = compare()
    if table(annual_accounts(run)) != (DOCS / "data/iraq-domestic-and-fx.csv").read_text():
        raise SystemExit(
            "Refresh the front page with scripts/render_readme.py before building the plan"
        )
    outputs, html, front = publication(run)
    readme = ROOT / "README.md"
    current = readme.read_text()
    refreshed = replace_tables(current, {"industrial-plan": front})
    if current != refreshed:
        if args.check:
            raise SystemExit("Stale annual industrial budget in README.md")
        readme.write_text(refreshed)
    for name, content in outputs.items():
        file = DOCS / name
        if args.check:
            if file.read_text() != content:
                raise SystemExit("Stale industrial plan output in " + name)
        else:
            file.write_text(content)
    if not args.check:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(html)
        print(OUT)
    print("Reconciled annual investment, services, maintenance and FX from 2027 through 2050")


if __name__ == "__main__":
    main()
