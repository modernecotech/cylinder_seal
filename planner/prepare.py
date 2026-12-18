"""Authoring step only. Freeze common, audited economic paths before desktop searches."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import transit_work as trade
from iraq.life import attainment
from iraq.life.catalogue import OPEN

# Every switch is passed to the existing national solver, including interactions.
def pathway(index, schedule):
    terms = trade.terms(trade.SHARED if index & 1 else trade.BASE, schedule)
    p = terms["policy"]
    if not index & 2:
        p["local_value"]["lines"] = []
    if not index & 4:
        p["technology_progress"]["procurement"] = "import_systems"
    if not index & 8:
        p["service_push"]["expand_routes"] = False
    if not index & 16:
        p["prosperity"]["mature_share"] = .30
    result = trade.replay(**terms)
    trade.capabilities(result["programme_gateway_lines"], result["programme_gateway_works"])
    checks = list(trade.makers.provision_checks(result))
    summary, _ = trade.makers.gateway.annual(str(index), result)
    annual, monthly, industries = [], [], []
    prior = attainment.population(OPEN.year, OPEN.pop)[0]
    for y, scores, a in zip(result["national"][1:], result["programme_attainment"], summary, strict=True):
        year = y["year"]
        adults, entering, students = attainment.population(year, y["residents_m"])
        row = dict(pathway=index, year=year, adults=adults, students=students,
                   retention=min(1, max(0, adults-entering/5)/prior),
                   places=scores["school_places_m"]/2,
                   health=y["residents_m"]*min(y["health_delivery"], y["target_health_delivery"]),
                   reference_hdi=scores["hdi"], reference_paid=scores["domestic_science_m"],
                   reference_assigned=scores["health_cost_m"]+scores["study_cost_m"],
                   reference_life=scores["life_years"], reference_completed=scores["completions_m"],
                   reference_stock=scores["recognised_stock_m"])
        prior = adults
        for key in "mean_school_years expected_school_years life_years gni_ppp_proxy".split():
            row[key] = y[key]
        for key in """residents_m household_bn real_gdp_bn purchases_per_person housing_gap
                      short_months provision_gaps investment_bn capital_iqd_tn capital_fx_bn
                      commissioned_mw ai_local_iqd_tn ai_fx_bn robotics_local_iqd_tn robotics_fx_bn
                      oil_bn exports_bn imports_bn net_non_crude_bn opening_fx_bn closing_fx_bn
                      debt_bn draw_bn interest_bn repaid_bn visitor_trips_m service_exports_bn
                      base_iqd dividend_iqd care_pct paid_fte_m paid_h_per_resident
                      supplier_deliveries_bn issued_iqd_tn retired_iqd_tn""".split():
            row[key] = a[key]
        annual.append(row)
    for r, check, income in zip(result["programme_monthly"], checks,
                                result["programme_resident_provision"], strict=True):
        row = dict(pathway=index, year=r["year"], month=r["month"], base_iqd=income["base_iqd"],
                   dividend_iqd=income["dividend_iqd"], basic=int(check["minimum_without_pay"]),
                   provision=int(check["provision_met"]), rate=trade.supplier.RATE)
        for k in """opening_fx_m exports_m imports_m foreign_returns_m net_financing_m
                    personal_conversion_m reserves_m bridge_draw_m bridge_principal_m bridge_debt_m
                    bridge_interest_m issue_open_m issued_m current_issue_m family_issue_m claim_issue_m
                    retired_m issue_stock_m attainment_m science_m partnership_local_m""".split():
            row[k] = r[k]
        for k in ("interim_issue_m", "outward_income_m"):
            row[k] = r.get(k, 0)
        monthly.append(row)
    for r in result["programme_gateway_lines"]:
        industries.append(dict(pathway=index, **{k:r[k] for k in
           "year product industry delivered_bn receipts_bn repeat_bn net_fx_bn investment_bn skills_gap_bn network_gap_bn imported_inputs_bn".split()}))
    print(f"Audited path {index:02} • {len(monthly)} months", flush=True)
    return annual, monthly, industries


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def prepare(out, jobs):
    out.mkdir(parents=True, exist_ok=False)
    data = ROOT/"national/iraq/life/data"
    areas = read(ROOT/"national/atlas/places.csv")
    for path, key in [("inputs/governorates.csv", "residents"), ("atlas/solar.csv", "ANN")]:
        entries = {a["area"]: a[key] for a in read(ROOT/"national"/path)}
        for row in areas:
            row["solar" if key == "ANN" else key] = entries[row["id"]]
    write(out/"areas.csv", areas)
    for old, new in [("branches","products"), ("Iraq_Resource_Atlas","resources"),
                     ("industries","sectors"), ("transit_work","workshops"), ("makers","ventures")]:
        write(out/(new+".csv"), read(data/(old+".csv")))
    write(out/"corridors.csv", json.loads((data/"crossroads.json").read_text())["service"]["lanes"])
    (out/"boundaries.geojson").write_bytes((ROOT/"planner/iraq/boundaries.geojson").read_bytes())
    schedule = trade.supplier.trial((trade.supplier.DIRECT, dict(lines=[])))[3]
    with ProcessPoolExecutor(jobs) as pool:
        results = list(pool.map(pathway, range(32), [schedule]*32))
    # Independent, previously published comparisons for the transit pair.
    published = read(ROOT/"docs/data/iraq-transit-work-annual.csv")
    for index, name in ((30, trade.BASE), (31, trade.SHARED)):
        rows = [r for r in published if r["case"] == name]
        for base, row in zip(rows, results[index][0], strict=True):
            for key, field in (("hdi","reference_hdi"),("household_bn","household_bn"),
                               ("closing_fx_bn","closing_fx_bn"), ("wider_gaps","provision_gaps")):
                if abs(float(base[key])-row[field]) > 1e-6:
                    raise ValueError((name, row["year"], key, base[key], row[field]))
    for i, name in enumerate(("annual", "monthly", "production")):
        write(out/(name+".csv"), [r for result in results for r in result[i]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    prepare(args.directory, args.jobs)
