"""Small offline entry point. The full reader and CSVs remain separate files."""

import csv
import json
from pathlib import Path

from .life.publish import TESTS, OPTIONS, PATHS, DESIGN

DOMESTIC = """domestic_capacity_bn exports_bn annual_household_use_per_resident_usd remaining_gap annual_real_gdp_bn
food_rebate_bn export_margin_bn common_export_stock_bn producer_cash_bn
closing_fx_bn resident_savings_bn household_bn nominal_purchases_bn net_exports_bn repeat_sales_bn
export_share_pct works_share_pct housing_priority_pct school_buildings_added_cumulative trade_bn""".split()
PROGRAMME = """guarantee_iqd required_iqd living_gap_m population covered direct employment offered_jobs
issued_m retired_m issue_stock_m physical_gap_m real_shortage_m sales_investment_m sales_machinery_m treasury_credit_m
savings_orders_m savings_spent_m guarantee_due_m
retail_index inflation ready_fraction real_credit_iqd tracked_spent_m tracked_saved_m
tracked_wages_m outside_stock_m merchant_retired_m public_retired_m
common_dividend_m lease_m distribution_usd guarantee_arrears_m voluntary_saving_m
unmet_essentials_m worst_gap_iqd cash_failed_people access_unknown_people""".split()


def vector(y, m):
    return [float(y[k]) for k in DOMESTIC] + [float(m[k]) for k in PROGRAMME]


def volumes(row):
    return [float(row[k]) for k in ("real_delivery_bn", "real_shortage_bn", "targeted_tooling_bn")]


def render(folder):
    def rows(name):
        with (folder / name).open(encoding="utf-8") as inp:
            for row in csv.DictReader(inp):
                if row["year"] != "2026":
                    yield (row["population_case"], row["experiment"], row["year"]), row

    paths = {}
    for (key, y), (key2, m) in zip(rows("domestic.csv"), rows("matched.csv"), strict=True):
        if key != key2:
            raise ValueError("Out of order comparison")
        paths.setdefault("/".join(key[:2]), []).append(vector(y, m))
    categories = DESIGN["householdTypes"]
    orders = {}
    for key, row in rows("household_orders.csv"):
        series = orders.setdefault("/".join(key), [])
        if row["category"] != categories[len(series)]:
            raise ValueError("Out of order household categories")
        series.append(volumes(row))
    data = dict(
        categories=categories,
        orders=orders,
        paths=paths,
        keys=DOMESTIC + PROGRAMME,
        demography={k: v["label"] for k, v in PATHS.items()},
        cases={
            k: dict(label=name, changes=changes, **OPTIONS.get(k, {}))
            for k, (name, changes) in TESTS.items()
        },
    )
    s = Path(__file__).with_name("overview.html").read_text(encoding="utf-8")
    content = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    (folder / "index.html").write_text(s.replace("__SUMMARY__", content), encoding="utf-8")
