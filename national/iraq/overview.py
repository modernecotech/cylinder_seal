"""Small offline entry point. The full reader and CSVs remain separate files."""

import csv
import json
from pathlib import Path

from .life import DEFAULT_CASE
from .life.publish import TESTS, OPTIONS, PATHS, DESIGN, AUTOMATION, INDUSTRY, PROCUREMENT, FEATURED
from .life.sourcing import FLOWS
from .life.external import HOME_FLOWS, CREDIT_FLOWS, CREDIT_STOCKS

DOMESTIC = """domestic_capacity_bn exports_bn annual_household_use_per_resident_usd remaining_gap annual_real_gdp_bn
food_rebate_bn export_margin_bn common_export_stock_bn producer_cash_bn
closing_fx_bn resident_savings_bn household_bn nominal_purchases_bn net_exports_bn repeat_sales_bn
export_share_pct works_share_pct housing_priority_pct school_buildings_added_cumulative trade_bn service_exports_bn domestic_leisure_bn
task_capital_bn grid_capital_bn task_work_h required_work_h task_saved_h task_support_h
grid_online_mw grid_started_mw grid_completed_mw grid_requested_mw grid_pipeline_mw task_grid_upkeep_bn
task_service_rate contract_paid_h contract_voluntary_h contract_cost_bn task_grid_gwh utilisation_limit""".split()
DOMESTIC += """resident_distribution_bn partnership_bn partnership_foreign_bn partnership_local_bn
environment_bn science_bn technology_bn culture_bn""".split()
DOMESTIC += """hdi_conditional hdi_income_only hdi_half_response hdi_goal hdi_gap health_index education_index
income_index life_years expected_school_years mean_school_years gni_ppp_proxy
care_delivery learning_delivery open_schools open_clinics open_beds open_campuses
managed_share eligible_share ai_capital_bn robotics_capital_bn equipment_iraqi_bn equipment_fx_bn
task_service_bn task_service_fx_bn design_contracts_bn technology_return_bn service_reassigned_h""".split()
DOMESTIC += """care_target_share care_need_share care_need_h care_provided_h care_target_h learning_provided_h
cultural_provided_h civic_provided_h paid_h_per_adult voluntary_h_per_adult housing_gap_share
hdi_care_target life_years_target""".split()
DOMESTIC += """basket_short_months wallet_unfilled_bn wallet_orders_bn fallback_orders_bn
payroll_netted_bn""".split()
DOMESTIC += "service_tools_bn service_tool_bid_bn service_routine_h service_automation_bn contract_fx_bn".split()
DOMESTIC += ["source_"+k+"_bn" for k in FLOWS]
DOMESTIC += [k + "_bn" for k in HOME_FLOWS + CREDIT_FLOWS + CREDIT_STOCKS]
DOMESTIC += """opening_fx_bn industrial_opened_bn industrial_pipeline_bn minimum_fx_bn net_reserves_bn
investment_bn public_bn oil_bn imports_bn inputs_bn fees_bn capital_imports_bn foreign_returns_bn
empty_fx_months denied_bn uncollected_bn""".split()
PROGRAMME = """water_short unserved_gwh guarantee_iqd required_iqd living_gap_m population covered direct employment offered_jobs
family_orders_m family_issue_m family_iqd real_family_iqd family_retired_m claim_issue_m
issued_m retired_m issue_stock_m physical_gap_m real_shortage_m sales_investment_m sales_machinery_m treasury_credit_m
savings_orders_m savings_spent_m guarantee_due_m
retail_index inflation ready_fraction real_credit_iqd tracked_spent_m tracked_saved_m
tracked_wages_m outside_stock_m merchant_retired_m public_retired_m
common_dividend_m lease_m distribution_usd guarantee_arrears_m voluntary_saving_m
unmet_essentials_m worst_gap_iqd cash_failed_people access_unknown_people""".split()


def vector(y, m):
    return [float(y.get(k) or 0) for k in DOMESTIC] + [float(m[k]) for k in PROGRAMME]


def volumes(row):
    return [float(row[k]) for k in ("real_delivery_bn", "real_shortage_bn", "targeted_tooling_bn")]


SERVICE_FIELDS = ("ordered", "delivered", "paid_h", "voluntary_h", "cost_m")
WORK_FIELDS = ("gross_h", "saved_h", "orders_h", "retired_h", "managed_h", "managed_order_h")


def detail(row, fields):
    return [round(float(row[k]), 4 if k == "cost_m" else 1) for k in fields]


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
    services, tasks, names, descriptions = {}, {}, {}, {}
    for key, r in rows("services.csv"):
        names.setdefault(r["activity"], [r["title"], r["family"], r["unit"]])
        services.setdefault("/".join(key), []).append(detail(r, SERVICE_FIELDS))
    for key, r in rows("automation.csv"):
        descriptions.setdefault(r["task"], r["unit"])
        tasks.setdefault("/".join(key), []).append(detail(r, WORK_FIELDS))
    data = dict(
        default_case=DEFAULT_CASE, featured_case=FEATURED,
        services=services,
        tasks=tasks,
        service_names=names,
        task_names=descriptions,
        categories=categories,
        automation=[k for k in AUTOMATION if k not in INDUSTRY and k not in PROCUREMENT and k != DEFAULT_CASE],
        procurement=list(PROCUREMENT),
        industry=list(INDUSTRY),
        opening=DESIGN["opening"]["gdp"],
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
    from . import parts
    parts.overview(folder, data)
    s = s.replace("__LOADER__", Path(__file__).with_name("loader.js").read_text())
    content = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    (folder / "index.html").write_text(s.replace("__SUMMARY__", content), encoding="utf-8")
