"""Build the offline national reader from the same CSV strings the gateway publishes."""

from collections import defaultdict
import csv
from io import StringIO
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "national"))
from iraq.life.everyday import NEEDS

YEARS = list(range(2027, 2051))
MEASURES = """household_bn line_sales_bn closing_fx_bn commissioned_mw residents_m paid_fte_m dividend_iqd exports_bn care_gap_hours_m
care_unpowered_gwh supplier_deliveries_bn purchases_per_person base_iqd care_pct line_repeat_bn
imports_bn short_months provision_gaps paid_h_per_resident available_pct unused_private_mh
declined_private_mh unserved_task_mh assigned_private_mh saved_mh support_mh
reassigned_mh hired_care_mh paid_payroll_bn basic_delivery_bn transition_paid_bn bridge_unpaid_bn
free_operating_bn owner_claim_bn deductions_bn eligible_surplus_bn opening_dividend_bn
reserved_dividend_bn paid_dividend_bn closing_dividend_bn local_machine_sales_bn
ai_local_iqd_tn ai_fx_bn robotics_local_iqd_tn robotics_fx_bn essential_power_short_months
water_short_months conditional_life_years hdi learning_h_per_adult culture_h_per_adult
new_qualifications voluntary_service_mh housing_gap price_index
foundation_months homes_pct connection_reservations_m basic_food_usd tutoring_mh basic_clothes_usd power_months
device_weeks_m screenings_m chairs_m local_services_iqd_bn services_fx_m new_methods
service_exports_bn net_services_bn service_investment_bn service_repeat_bn visitor_receipts_bn
visitor_net_bn visitor_capital_bn visitor_trips_m visitor_nights_m visitor_rooms
resident_activities_bn civic_h_per_adult""".split()
LINES = """installed_bn requested_bn paid_bn repeat_bn net_fx_bn shared_room_bn skills_gap_bn
network_gap_bn other_gap_bn""".split()


def by_year(rows, key):
    indexed = defaultdict(list)
    for row in rows:
        indexed[row[key]].append(row)
    for name, values in indexed.items():
        if [int(v["year"]) for v in values] != YEARS:
            raise ValueError("Publication needs all calendar years for " + name)
    return indexed


def proposals():
    rows = json.loads((HERE / "freedom.json").read_text())["proposals"]
    return "\n\n".join(
        f"### {r['name']}\n\n{r['action']}\n\n{r['evidence']}\n\n{r['exchange']}" for r in rows
    )


def reader(files):
    def read(name):
        return list(csv.DictReader(StringIO(files[f"docs/data/iraq-gateway-{name}.csv"])))

    data = json.loads((HERE / "freedom.json").read_text())
    annual = by_year(read("annual"), "case")
    capabilities = by_year(read("capabilities"), "product")
    products = read("products")
    series = {}
    purpose_keys = sorted({p["purpose"] for p in data["proposals"]})
    measures = MEASURES + [k + suffix for k in purpose_keys for suffix in ("_iqd_bn", "_fx_m")]
    for r in read("cases"):
        name = r["case"]
        if name in series:
            raise ValueError("Duplicate scenario " + name)
        if r["stop"]:
            series[name] = dict(stop=r["stop"])
            continue
        rows = annual.pop(name)
        if sum(int(y["short_months"]) for y in rows) != int(r["basic_gaps"]):
            raise ValueError("Basic coverage disagrees with monthly settlement")
        series[name] = {k: [float(y[k]) for y in rows] for k in measures}
        series[name]["summary"] = [int(r["basic_gaps"]), int(r["care_gaps"]), r["national_from"]]
    if annual:
        raise ValueError("Unexpected annual results for stopped or missing cases")

    names = {p["product"] for p in products}
    if len(names) != len(products) or names != capabilities.keys():
        raise ValueError("Incomplete capability register")
    for p in products:
        entries = capabilities[p["product"]]
        p["capacity"] = {k: [float(row[k]) for row in entries] for k in LINES}
    for item in data["questions"]:
        if item["product"] not in names or item["year"] not in YEARS:
            raise ValueError("Missing product or year")
        for case in (item["a"], item["b"]):
            for k in (item["first"], item["second"]):
                if k not in series[case]:
                    raise ValueError("Story requires a completed comparison")
    for p in data["proposals"]:
        if p["product"] not in names or p["indicator"] not in measures:
            raise ValueError("Missing proposal evidence")
    evidence = read("evidence")
    if [int(row["year"]) for row in evidence] != YEARS[:len(evidence)] or not evidence:
        raise ValueError("Missing completed evidence years")
    data.update(series=series, products=products, needs=NEEDS, evidence=evidence)
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    template = (HERE / "freedom.html").read_text()
    return template.replace(
        "[[SRC]]", "https://github.com/modernecotech/cylinder_seal/blob/main/"
    ).replace("__NATIONAL_DATA__", encoded.replace("<", r"\u003c"))


if __name__ == "__main__":
    # Quick layout-only rebuild. The gateway --check command also replays the economy.
    root = HERE.parent / "docs"
    files = {"docs/data/" + f.name: f.read_text() for f in (root / "data").glob("iraq-gateway-*.csv")}
    (root / "iraq-freedom.html").write_text(reader(files))
