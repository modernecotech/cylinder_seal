"""Search budget choices under common technology, demand and social assumptions."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import fmean

from render_readme import ROOT, table
from iraq.life import care_terms, development_terms, replay, wellbeing_terms
from iraq.life.settlement import InputShortfall

BASE = "Previous technology plan"
OPEN = "Service contracts at cost"
GRID = list(product((42, 45, 48, 50, 55), (15, 21, 30, 45), (40, 50, 60), (60, 100)))


def plan(invest, exports, care, retention):
    t = wellbeing_terms()
    t["changes"]["invest"] = invest
    p = t["policy"]
    p["service_push"]["export_pct"] = exports
    p["service_plan"]["care_share"] = care / 100
    p["tooling_retention"] = retention / 100
    return t


def cases():
    yield BASE, development_terms()
    for i, values in enumerate(GRID):
        name = OPEN if values == (45, 21, 50, 60) else f"Plan {i+1:03}"
        yield name, plan(*values)
    for later, exports, care in product((50, 55, 60, 65, 70, 80, 90, 100), (15, 21, 30), (50, 60)):
        t = plan(48, exports, care, 100)
        t["policy"]["later_investment_pct"] = later
        yield f"After ramp {later}-{exports}-{care}", t
    for name, change in (
        ("85% delivery factor", dict(capacity=0.85)),
        ("14 kg per adult", dict(materials_kg=14)),
        ("Fixed staff allowance", dict(payroll_only=False)),
        ("Fixed service FX share", dict(order_fx=False)),
        ("Limited service growth", dict(fund_population=False)),
        ("Paid cover in two sectors", dict(cover_all=False)),
        ("No volunteer shifts", dict(volunteer_hours=0)),
        ("No paid cover", dict(paid_cover=0)),
        ("No redeployment", dict(public_redeployment=0)),
        ("No supplier tooling share", dict(tooling=0)),
        ("Full automation offer", dict(robot=100)),
        ("No later automation offer", dict(robot=0)),
        ("No extra savings withdrawals", dict(savings_rate=0)),
        ("Chip disruption", dict(technology_path="chips")),
        ("Earlier oil exit", dict(stop_year=2035)),
        ("Few private shifts", dict(take_up_from=2040, take_up=0.2)),
    ):
        t = wellbeing_terms()
        p = t["policy"]
        for key, val in change.items():
            if key in p["service_plan"]:
                p["service_plan"][key] = val
            elif key in p["local_technology"]:
                p["local_technology"][key] = val
            elif key in {"robot", "tooling"}:
                t["changes"][key] = val
            else:
                p[key] = val
        yield name, t


    for label, changes in (
        ("Chip disruption", dict(technology_path="chips")),
        ("No volunteer shifts", dict(volunteer_hours=0)),
        ("No extra withdrawals", dict(savings_rate=0)),
        ("Earlier oil exit", dict(stop_year=2035)),
        ("Slower automation", dict(task_profile="extensive")),
        ("Few private shifts", dict(take_up_from=2040, take_up=0.2)),
    ):
        t = care_terms()
        t["policy"].update(changes)
        yield "054 · " + label, t


def calculate(pair):
    name, terms = pair
    try:
        run = replay(**terms)
    except InputShortfall as error:
        return name, str(error)
    except ValueError as error:
        raise ValueError(f"{name}: {error}") from error
    rows = []
    keys = """hdi_care_target hdi_conditional hdi_half_response hdi_income_only
        paid_h_per_adult voluntary_h_per_adult recorded_h_per_adult care_need_h care_target_h
        care_provided_h care_need_share care_target_share care_delivery learning_delivery
        learning_provided_h cultural_provided_h civic_provided_h housing_gap_share remaining_gap
        contract_cost_bn contract_fx_bn investment_bn exports_bn closing_fx_bn minimum_fx_bn
        bridge_debt_bn annual_real_gdp_bn annual_household_use_per_resident_usd managed_share""".split()
    for i, (y, a) in enumerate(zip(run["national"][1:], run["programme_annual"], strict=True)):
        months = run["programme_monthly"][i*12:12*(i+1)]
        rows.append(dict(
            plan=name, year=y["year"], **{k: y[k] for k in keys},
            gdp_per_person=y["annual_real_gdp_bn"]*1e9/a["population"],
            funding=a["service_funded"], basic_coverage=a["covered"],
            short_months=sum(m["guarantee_gap_m"] > 1e-7 for m in months),
            arrears_tn=a["guarantee_arrears_m"]*0.0013,
            material_t=sum(m["contract_material_t"] for m in months),
            material_fx_bn=sum(m["contract_material_fx_m"] for m in months)/1000,
            paid_fte_m=a["employment"]/1e6,
            real_credit_four_iqd=4*(a["real_credit_iqd"]+a["real_family_iqd"]),
        ))
    return name, rows


def summary(name, terms, rows):
    def mean(k):
        return fmean(r[k] for r in rows)

    end = rows[-1]
    p = terms["policy"]
    return dict(
        plan=name, candidate=name == OPEN or name.startswith(("Plan ", "After ramp ")),
        investment_pct=terms["changes"]["invest"],
        later_pct=p.get("later_investment_pct", terms["changes"]["invest"]),
        export_pct=p["service_push"]["export_pct"],
        care_pct=100*(p.get("service_plan") or {"care_share":0.5})["care_share"],
        later_tooling_pct=100*p.get("tooling_retention",0.6),
        mean_gdp=mean("gdp_per_person"), mean_purchases=mean("annual_household_use_per_resident_usd"),
        mean_hdi=mean("hdi_care_target"), mean_time=mean("recorded_h_per_adult"),
        mean_care=mean("care_provided_h"), mean_learning=mean("learning_provided_h"),
        mean_culture=mean("cultural_provided_h"), mean_housing_gap=mean("housing_gap_share"),
        short_months=sum(r["short_months"] for r in rows),
        peak_arrears_tn=max(r["arrears_tn"] for r in rows),
        min_fx_bn=min(r["minimum_fx_bn"] for r in rows),
        gdp_bn=end["annual_real_gdp_bn"], purchases=end["annual_household_use_per_resident_usd"],
        care_pct_need=100*end["care_need_share"], care_h=end["care_provided_h"],
        learning_h=end["learning_provided_h"], culture_h=end["cultural_provided_h"],
        paid_fte_m=end["paid_fte_m"], recorded_h=end["recorded_h_per_adult"],
        hdi=end["hdi_care_target"], order_hdi=end["hdi_conditional"], homes_missing=end["remaining_gap"],
        fx_bn=end["closing_fx_bn"], debt_bn=end["bridge_debt_bn"],
    )


def compare(results):
    """Screen opportunities against the prior plan. Leave the time trade-off explicit."""
    base = next(row for row in results if row["plan"] == BASE)
    higher = ("mean_hdi", "mean_gdp", "mean_purchases", "mean_care", "mean_learning",
              "mean_culture", "min_fx_bn")
    lower = ("mean_housing_gap", "short_months", "peak_arrears_tn")
    for row in results:
        row["matches_reference"] = (row["candidate"] and all(row[k] >= base[k] for k in higher)
                                    and all(row[k] <= base[k] for k in lower))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    inputs = dict(cases())
    with ProcessPoolExecutor(args.jobs) as pool:
        runs = dict(pool.map(calculate, inputs.items()))
    failures = [dict(plan=name, reason=rows) for name, rows in runs.items() if isinstance(rows, str)]
    runs = {name: rows for name, rows in runs.items() if isinstance(rows, list)}
    results = [summary(name, inputs[name], rows) for name, rows in runs.items()]
    compare(results)
    files = {
        "docs/data/iraq-wellbeing.csv": table(results),
        "docs/data/iraq-wellbeing-infeasible.csv": table(failures) if failures else "plan,reason\n",
        "docs/data/iraq-wellbeing-years.csv": table([r for rows in runs.values() for r in rows]),
    }
    for label, contents in files.items():
        path = ROOT / label
        if path.is_file() and path.read_text() == contents:
            continue
        if args.check:
            raise SystemExit(f"Stale comparison in {label}")
        path.write_text(contents)
    print(f"{len(results)} complete, {len(failures)} infeasible, "
          f"{sum(r['candidate'] for r in results)} budgets, "
          f"{sum(r['matches_reference'] for r in results)} match the reference screen")


if __name__ == "__main__":
    main()
