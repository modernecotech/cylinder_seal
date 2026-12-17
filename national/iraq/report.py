"""Render reports from settled rows. Broken identities always fail the build."""

import csv
import json
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path

from iraq import DESIGN, FUTURES, PLANS
from iraq import possibilities, overview
from iraq.life import coupled, publish, settings

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parent / "output" / "iraq"
RIGHTS = ("fixed", "limited")
SHARES = (0, 0.7)
BID = (
    "id proposed_m delivered_m detail unfilled_m expiring_m "
    "capital_m renewal_cash_m infrastructure_m private_m"
).split()
FIELDS = """year population service_funded service_powered service_unfunded_m service_gap
 covered direct cash beneficial_m dividend water_short unserved_gwh peak_month peak_short_gwh
 peak_water_short_mm3 gas_gwh desal_mm3 desal_gwh brine_mm3 reserves denied_m arrears
 revenue debt fx exports new_net_fx_m recurring_fx_m digital_exports_m substitution_m
 committed lapsed household_gap worst_group group_margin_usd worst_area area_change_usd
 ai_displaced ai_shorter ai_cost employment reliability water_fulfilled
 common_dividend_m export_claim_m lease_m food_rebate_m offered_jobs accepted_jobs payroll_m
 income price_index real_income low_cash low_basket low_real low_margin distribution_usd joint_access
 equipment_local equipment_price equipment_saving_m equipment_renewal_m equipment_idle
 equipment_rival active_capital_m capital_per_person repaired clearances places
 food_saved cultural_visits paid_care_places bill_relief fees
 retail_index inflation ready_fraction real_credit_iqd tracked_spent_m tracked_saved_m
tracked_wages_m outside_stock_m merchant_retired_m public_retired_m
issued_m retired_m issue_stock_m treasury_credit_m physical_gap_m real_shortage_m sales_investment_m sales_machinery_m
guarantee_due_m guarantee_paid_m guarantee_gap_m guarantee_iqd required_iqd reliable_iqd
living_gap_m choice_iqd first_deficit first_gap_month worst_cash_group worst_gap_iqd
cash_failed_people cash_failed_households access_unknown_people access_unknown_households
oil_receipts_m crude_m oil_due_m tax_m investment_m deferred_investment_m
support_paid_m unpaid_salary_m blocked_m guarantee_arrears_m deferred_programme_m""".split()


def evaluate(case):
    plan, future, rights, ownership = case
    _, result = coupled(settings(), plan, future, rights, ownership)
    bids = {}
    for row in result["applications"]:
        bids.setdefault(row["year"], []).append([row[k] for k in BID])
    groups = {}
    for h in result["households"]:
        if h["people"]:
            groups.setdefault(h["year"], {})[h["group"]] = h["cash_after_basket_usd"]
    years = [
        {k: row[k] for k in FIELDS}
        | dict(bids=bids.get(row["year"], []), groups=groups[row["year"]])
        for row in result["annual"]
    ]
    return dict(case=case, years=years)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)


def render(folder, cases, jobs=1):
    from . import parts
    experiment = possibilities.report(folder, write_csv)
    parts.write(folder, "programmes", cases)
    content = json.dumps(
        {
            "design": DESIGN,
            "runs": [],
            "experiment": experiment,
            "life": parts.detailed(folder, publish.build(folder, write_csv, jobs)),
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    template = (HERE / "reader.html").read_text(encoding="utf-8")
    template = template.replace(
        "__EXPERIMENT__", (HERE / "purpose.html").read_text(encoding="utf-8")
    )
    template = template.replace(
        "__LIFE__", (HERE / "life" / "reader.html").read_text(encoding="utf-8")
    )
    template = template.replace("__LOADER__", (HERE / "loader.js").read_text())
    overview.render(folder)
    (folder / "full.html").write_text(
        template.replace("__RESULTS__", content.replace("<", "\\u003c")), encoding="utf-8"
    )


def build(jobs, folder=OUTPUT):
    folder.mkdir(parents=True, exist_ok=True)
    grid = list(product(PLANS, FUTURES, RIGHTS, SHARES))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        cases = list(pool.map(evaluate, grid))
    annual = []
    orders = []
    for case in cases:
        labels = dict(zip(("plan", "future", "rights", "ownership"), case["case"], strict=True))
        if "error" in case:
            annual.append(labels | dict(error=case["error"]))
            continue
        for year in case["years"]:
            annual.append(labels | {k: year[k] for k in FIELDS})
            for bid in year["bids"]:
                orders.append(labels | dict(year=year["year"]) | dict(zip(BID, bid, strict=True)))
    write_csv(folder / "annual.csv", annual)
    write_csv(folder / "orders.csv", orders)
    (folder / "paths.json").write_text(json.dumps(cases, allow_nan=False))
    render(folder, cases, jobs)
    from .life.handover_report import publish as publish_handover

    worker_files = publish_handover(folder, write_csv)
    manifest = {
        name: sha256((folder / name).read_bytes()).hexdigest()
        for name in (
            *worker_files,
            "index.html",
            "full.html",
            "create.html",
            "ventures.csv",
            "annual.csv",
            "orders.csv",
            "possibilities.csv",
            "domestic.csv",
            "prices.csv",
            "matched.csv",
            "settlements.csv",
            "household_orders.csv",
            "national.json",
            "automation.csv",
            "services.csv",
        )
    }
    manifest.update({str(f.relative_to(folder)): sha256(f.read_bytes()).hexdigest()
                     for f in (folder / "parts").glob("*.js")})
    (folder / "checksums.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(grid)} paths, {len(annual)} annual or infeasible records, {len(orders)} bids")
    print(folder / "index.html")
