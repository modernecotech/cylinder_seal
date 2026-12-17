"""Rebuild the national evidence note and ledgers from live settlements."""

import argparse
import json
from math import fsum

from render_readme import ROOT, table
from sector_guide import protection
from iraq.life import default_terms, replay
from iraq.life.calibration import annual, products
from iraq.life.catalogue import POP
from iraq.life.security import assess
from iraq.life.settlement import InputShortfall
from iraq.planning import same

DOCS = ROOT / "docs"
INPUTS = ROOT / "national/inputs"
ANCHORS = json.loads((INPUTS / "anchors.json").read_bytes())
SOURCES = json.loads((INPUTS / "sources.json").read_bytes())
STRESS = dict(birthChange=-6, deathChange=5, migration=-300)


def baseline(run):
    a = ANCHORS["imf"]
    fx, gdp, bop = a["iqd_per_usd"], a["gdp_bn"], a["bop_bn"]
    o, y = run["national"][:2]
    rows = []

    def line(name, unit, source, reported, field, note, factor=1):
        rows.append(
            dict(
                measure=name,
                unit=unit,
                reported_2024=reported,
                synthetic_2026=o[field] * factor if field in o else None,
                settlement_2027=y[field] * factor if field in y else None,
                comparison=note,
                source=SOURCES[source][-1],
            )
        )

    line(
        "Residents",
        "million",
        "census",
        ANCHORS["census"]["people"] / 1e6,
        "residents_m",
        "Synthetic start",
    )
    line(
        "Household purchases per person",
        "USD/year",
        "household",
        ANCHORS["household"]["monthly_spending_iqd_person"] * 12 / fx,
        "annual_household_use_per_resident_usd",
        "Survey annualised",
    )

    def money(title, value, field, note="Opening anchor"):
        line(title, "USD bn", "imf", value, field, note)

    money("GDP", gdp, "annual_real_gdp_bn")
    money(
        "Private consumption",
        gdp * (a["consumption_share"] - a["public_consumption_share"]),
        "household_bn",
        "Implied share vs household use",
    )
    money(
        "Public consumption",
        gdp * a["public_consumption_share"],
        "public_bn",
        "Implied share vs public use",
    )
    money("Domestic investment", gdp * a["investment_share"], "investment_bn", "Share applied to GDP")
    line("Non-oil GDP", "IQD tn", "imf", 217.7, None, "No like-for-like output split")
    line("Oil produced", "million bbl/day", "imf", 3.86, None, "No volume series")
    line("Oil exported", "million bbl/day", "imf", 3.37, None, "No volume series")
    money("Crude exports", bop["crude"], "oil_bn")
    money("Other goods and services exported", bop["other"] + bop["services"], "exports_bn")
    money("Imports", bop["goods_imports"] + bop["services_imports"], "imports_bn")
    line(
        "Central oil revenue",
        "IQD tn",
        "imf",
        a["central_iqd_trillion"]["oil"],
        "treasury_oil_bn",
        "Treasury starts in 2027",
        fx / 1000,
    )
    money("Foreign reserves", a["reserves_bn"], "closing_fx_bn", "Gross vs usable FX")
    for r in rows:
        if r["comparison"] in ("Opening anchor", "Share applied to GDP"):
            same(r["reported_2024"], r["synthetic_2026"], r["measure"])
    same(
        o["annual_real_gdp_bn"],
        sum(
            o[k]
            for k in "household_bn public_bn investment_bn inventory_bn opening_adjustment_bn oil_bn exports_bn".split()
        )
        - o["imports_bn"],
        "opening GDP",
    )
    same(sum(ANCHORS["census"]["ages"]), POP["census"], "census ages")
    return rows


def sensitivities(reference):
    rows = []
    for pct, projects in [(v, True) for v in (None, 10, 25, 50, 75, 100)] + [(10, False), (100, False)]:
        terms = default_terms()
        if pct is None:
            terms["policy"]["documented_orders"] = []
        else:
            terms["changes"]["orders"] = pct
        if not projects:
            terms["policy"]["prosperity"]["capacity_share"] = 0
        label = "Empty book" if pct is None else f"{pct}% pool"
        result = dict(
            case=label if projects else label + " without projects",
            pool_pct=pct,
            stop="",
            exports_bn=None,
            gdp_bn=None,
            investment_bn=None,
            public_bn=None,
            imports_bn=None,
            balance_bn=None,
            closing_fx_bn=None,
            partnership_bn=None,
            other_public_bn=None,
            partnership_foreign_bn=None,
            foreign_work_months=None,
            short_months=None,
            basic_usd=None,
            optional_usd=None,
            claims_usd=None,
            wallet_usd=None,
            purchases_usd=None,
            public_care_pct=None,
        )
        try:
            run = reference if pct == 100 and projects else replay(**terms)
        except InputShortfall as e:
            result["stop"] = str(e)
        else:
            last = run["national"][-1]
            amounts = protection(run)[-1]
            result.update(
                {
                    k: last[k]
                    for k in ("exports_bn", "investment_bn", "public_bn", "imports_bn", "closing_fx_bn")
                }
            )
            result.update({k: v for k, v in amounts.items() if k in result})
            months = run["programme_monthly"]
            result.update(
                partnership_bn=last["partnership_bn"],
                other_public_bn=last["public_bn"] - last["partnership_bn"],
                partnership_foreign_bn=fsum(m["partnership_foreign_m"] for m in months[-12:]) / 1000,
                foreign_work_months=sum(m["partnership_foreign_m"] > 1e-7 for m in months),
            )
            result.update(
                gdp_bn=last["annual_real_gdp_bn"],
                balance_bn=last["trade_bn"],
                short_months=assess(run)["short_months"],
            )
        rows.append(result)
    return rows


def fmt(v, d=2):
    return "—" if v is None else f"{v:,.{d}f}"


def sections(base, run, paths, lines, cases):
    table_rows = []
    for r in base:
        ref = next(k for k in ("imf", "census", "household") if SOURCES[k][-1] == r["source"])
        label = {"imf": "IMF", "census": "Census", "household": "Survey"}[ref]
        page = {
            "Central oil revenue": 31,
            "Crude exports": 34,
            "Other goods and services exported": 34,
            "Imports": 34,
        }
        url = r["source"] + (f"#page={page.get(r['measure'], 30)}" if ref == "imf" else "")
        nums = " | ".join(fmt(r[k]) for k in ("reported_2024", "synthetic_2026", "settlement_2027"))
        table_rows.append(
            f"| {r['measure']} · {r['unit']} | {nums} | [{label}]({url}) · {r['comparison']} |"
        )
    yield "baseline", "\n".join(table_rows)

    o = run["national"][0]
    yield (
        "opening",
        (
            f"Household and public use total **${o['annual_real_consumption_bn']:.3f}bn**. "
            f"The model separately adds **${o['inventory_bn']:.3f}bn** of inventory change and a "
            f"**${o['opening_adjustment_bn']:.3f}bn** opening reconciliation. "
            f"Investment is ${o['investment_bn']:.3f}bn and net trade is ${o['trade_bn']:.3f}bn. "
            f"Together they reproduce GDP of ${o['annual_real_gdp_bn']:.1f}bn."
        ),
    )
    years = []
    for y in paths:
        if y["year"] not in (2027, 2035, 2050):
            continue
        selection = (
            "births_proxy",
            "deaths_proxy",
            "net_migration",
            "age_0_14",
            "age_15_64",
            "age_65_plus",
        )
        values = [fmt(y[k] / 1e6, 3) for k in selection] + [
            fmt(y["residents_m"]),
            fmt(y["households_m"]),
            fmt(y["annual_household_use_per_resident_usd"], 0),
            fmt(y["care_need_share"] * 100, 1),
        ]
        years.append(f"| {y['case']} · {y['year']} | " + " | ".join(values) + " |")
    yield "demography", "\n".join(years)
    ranked = sorted((r for r in lines if r["year"] == 2050), key=lambda r: -r["sold_bn"])
    priced = [r for r in ranked if r["unit_price_usd"]]
    missing = fsum(r["sold_bn"] for r in ranked if not r["unit_price_usd"])
    start, end = run["national"][1], run["national"][-1]
    share = fsum(r["sold_bn"] for r in ranked[:10]) / end["exports_bn"]
    growth = end["exports_bn"] / start["exports_bn"]
    yield (
        "scale",
        (
            f"Non-crude receipts rise **{growth:.1f} times** in 23 years, equivalent to **{100 * (growth ** (1 / 23) - 1):.1f}%** annual compound growth. "
            f"The largest ten lines account for **{share:.1%}** of the final total. "
            f"Only **{len(priced)} of {len(ranked)}** have a catalogue unit price. "
            f"Lines without one contribute **${missing:,.2f}bn**. "
            f"The model attributes **${end['repeat_sales_bn']:,.2f}bn** to repeat catalogue business."
        ),
    )
    top = []
    for r in ranked[:10]:
        unit = (
            f"{r['paid_equivalent_units'] / 1e6:,.2f}m {r['unit']}"
            if r["unit_price_usd"]
            else "Unpriced"
        )
        nums = " | ".join(
            fmt(r[k])
            for k in (
                "base_2050_pool_bn",
                "capacity_bn",
                "demand_bn",
                "sold_bn",
                "repeat_bn",
                "inputs_bn",
                "fees_bn",
            )
        )
        top.append(f"| {r['product']} | {nums} | {unit} |")
    yield "leaders", "\n".join(top)

    tests = []
    for case in cases:
        fields = "exports_bn investment_bn partnership_bn closing_fx_bn basic_usd optional_usd wallet_usd purchases_usd public_care_pct short_months"
        tests.append(
            "| "
            + case["case"]
            + " | "
            + " | ".join(fmt(case[k], 1 if k == "public_care_pct" else 0) for k in fields.split())
            + " |"
        )
    yield "sensitivities", "\n".join(tests)
    yield (
        "stops",
        "\n".join(f"**{r['case']}** · {r['stop']}." for r in cases if r["stop"])
        or "All cases completed.",
    )


def generate():
    terms = default_terms()
    run = replay(**terms)
    base = baseline(run)
    paths = annual(run, terms, ANCHORS["census"], "Basket first")
    slower = default_terms()
    slower["changes"].update(STRESS)
    paths.extend(annual(replay(**slower), slower, ANCHORS["census"], "Decline stress"))
    lines = products(run)
    cases = sensitivities(run)
    note = (ROOT / "scripts/calibration.md.in").read_text()
    for name, block in sections(base, run, paths, lines, cases):
        key = "{{" + name + "}}"
        if note.count(key) != 1:
            raise ValueError(key)
        note = note.replace(key, block)
    yield DOCS / "iraq-calibration.md", note
    for stem, rows in (
        ("baseline", base),
        ("demography", paths),
        ("scale", lines),
        ("buyer-pools", cases),
    ):
        yield DOCS / "data" / f"iraq-{stem}.csv", table(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, body in generate():
        if args.check:
            if not path.exists() or path.read_text() != body:
                raise SystemExit(f"Rebuild {path.name} with scripts/calibration.py")
        else:
            path.write_text(body)
        print(path.relative_to(ROOT))
