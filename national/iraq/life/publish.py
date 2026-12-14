"""Publish demographic sensitivities under matched national conditions."""

import json
from . import coupled, PROGRAMME_FIELDS
from .catalogue import DESIGN, WORKS, FORMATS, PRODUCTS, ATLAS, PATHS, settings
from .resources import LINKS
from . import ventures
from .prices import price_table, factors, INFLATION

# Visible scenario terms, shared across population paths and downloadable as JSON.
EXPANSION = dict(exportFund=40, kit=40, service=200)
RESPONSE = dict(
    monthly_iqd=None,
    net_priority=True,
    shortage_export_share=20,
    works_plan=dict(from_year=2034, shortage_share=60, fulfilled_share=95, housing_priority=95),
)

# Compare one change at a time with the supplied case, then combine them.
TESTS = {
    "transition": ("Digital IQD for domestic goods and services", {}),
    "flatprices": ("Keep retail prices fixed under the new rules", {}),
    "fixed": ("Replay fixed prices and 50% ready supply", {}),
    "living": ("Order the cost of living after services", {}),
    "domestic20": ("Cost of living · 20% for exports", {"exportFund": 20}),
    "ranked20": ("20% ranked by net foreign earnings", {"exportFund": 20}),
    "responsive20": ("Shift investment with household shortages", {"exportFund": 40}),
    "machinery": ("Shift investment and import more machinery", {"exportFund": 40, "kit": 40}),
    "competitive": ("Household supply and export support", EXPANSION),
    "competitiveDraw": ("Export support with savings withdrawals", EXPANSION),
    "competitiveTight": ("Export support with tight supply", EXPANSION),
    "competitiveBoth": ("Export support with both pressures", EXPANSION),
    "competitiveRival": (
        "Export support with a 10% rival price cut",
        EXPANSION | dict(reaction=10),
    ),
    "competitiveFlat": ("Export support with no customer benefit", EXPANSION | dict(uplift=0)),
    "noreturn": ("No supplier redemption", {}),
    "stress": ("Withdraw savings with tight domestic supply", {}),
    "treasury": ("Earlier revenue-funded rule", {}),
    "prior": ("Exclude new resident sales from investment plans", {}),
    "drawdown": ("Spend 2% of available savings monthly from 2040", {}),
    "limited": ("Only 25% of spare capacity can fill orders", {}),
    "ordinary": ("Producer ownership of export assets", {}),
    "lease": ("Public lease of export assets", {}),
    "manual": ("No dedicated food automation", {"robot": 0}),
    "export65": ("Export investment at 65%", {"exportFund": 65}),
    "buyers65": ("65% for exports and twice the buyer pool", {"exportFund": 65, "orders": 200}),
    "buyers75": ("75% for exports and twice the buyer pool", {"exportFund": 75, "orders": 200}),
    "creation": ("Launch three venture pilots", {}),
    "nosave": ("Pilots without reinvestment", {}),
    "norenew": ("Pilots without renewals", {}),
    "failed": ("Pilots with no new customers", {}),
    "continuation": ("Continue without a new guarantee", {}),
    "oil": ("Stop crude exports after 2026", {"halt": 1}),
    "post": ("End crude sales in 2040", {}),
    "strict": ("Only machinery and approved inputs", {}),
    "default": ("Buyer default and oil stop in 2040", {}),
    "lower": ("Lower collection rates · 10% and 25%", {}),
    "higher": ("Higher collection rates · 20% and 40%", {}),
    "linked": (
        "Service demand and shared factories",
        {"resizeServices": 1, "outputPerMetre": 2500},
    ),
    "staff": (
        "Same plan with 70% operating capacity",
        {"resizeServices": 1, "outputPerMetre": 2500, "operatingCoverage": 70},
    ),
    "needs": ("Scale services to people and households", {"resizeServices": 1}),
    "ambition": ("Keep crude sales at opening volume", {"oil": 98.4}),
    "space": ("Share commissioned factory space", {"outputPerMetre": 2500}),
    "costs": ("No construction cost gains", {"learning": 0}),
    "delay": ("Two extra years to open", {"delay": 2}),
    "rival": ("Rivals cut prices 10%", {"reaction": 10}),
    "trade": ("Direct 45% of expansion funds to exports", {"exportFund": 45}),
    "investment": ("Limit investment to 30% of GDP", {"invest": 30}),
    "productivity": ("Limit productivity gains to 2% a year", {"eff": 2}),
    "both": ("Apply both the 30% and 2% limits", {"invest": 30, "eff": 2}),
}

OPTIONS = {
    "ordinary": dict(ownership=0, policy=dict(tenure="private")),
    "lease": dict(policy=dict(tenure="lease")),
    "fixed": dict(policy=dict(monetary_rule="fixed")),
    "flatprices": dict(policy=dict(price_response=0)),
    "living": dict(policy=dict(monthly_iqd=None)),
    "domestic20": dict(policy=dict(monthly_iqd=None)),
    "ranked20": dict(policy=dict(monthly_iqd=None, net_priority=True)),
    "responsive20": dict(policy=RESPONSE),
    "machinery": dict(policy=RESPONSE),
    "competitive": dict(policy=RESPONSE),
    "competitiveDraw": dict(policy=RESPONSE | dict(savings_rate=0.02)),
    "competitiveTight": dict(policy=RESPONSE | dict(ready_share=0.25)),
    "competitiveBoth": dict(policy=RESPONSE | dict(savings_rate=0.02, ready_share=0.25)),
    "competitiveRival": dict(policy=RESPONSE),
    "competitiveFlat": dict(policy=RESPONSE),
    "noreturn": dict(policy=dict(return_share=0)),
    "stress": dict(policy=dict(savings_rate=0.02, ready_share=0.25)),
    "treasury": dict(policy=dict(issue_mode="treasury")),
    "prior": dict(policy=dict(invest_sales=False)),
    "drawdown": dict(policy=dict(savings_rate=0.02, savings_from=2040)),
    "limited": dict(policy=dict(ready_share=0.25)),
    "creation": dict(ventures={}),
    "nosave": dict(ventures=dict(save=0)),
    "norenew": dict(ventures=dict(renew=0)),
    "failed": dict(ventures=dict(wins=0)),
    "lower": dict(policy=dict(sales_tax=0.10, export_tax=0.25)),
    "higher": dict(policy=dict(sales_tax=0.20, export_tax=0.40)),
    "continuation": dict(
        plan="continuation", rights="fixed", ownership=0, policy=dict(monthly_iqd=0)
    ),
    "post": dict(policy=dict(stop_year=2040)),
    "strict": dict(policy=dict(imports="strict")),
    "default": dict(policy=dict(stop_year=2040, default_year=2040, collection=0.5)),
    "staff": dict(policy=dict(staff=0.7)),
}

MONTH_FIELDS = """year month opening_fx_m crude_m oil_cost_m oil_due_m oil_allocated_m oil_retained_m
oil_m tax_m lease_m revenue_m obligations_m debt_m arrears_m exports_m imports_m foreign_returns_m
reserves_m import_orders_m denied_m protected_m service_paid_m service_target_m direct_service_m
offered_jobs accepted_jobs paid_jobs private_earnings_m salary_arrears_m salary_catchup_m
food_orders_m automated_m food_capacity_m food_cost_gain_m food_rebate_m
common_dividend_m owner_due_m eligible_margin_m free_operating_m
local_order_m household_unmet_m household_order_m household_imports_m
private_use_m public_use_m investment_m goods_and_services_va_m guarantee_due_m guarantee_m
guarantee_gap_m guarantee_arrears_m guarantee_catchup_m required_m living_gap_m
retail_price next_retail_price responsive capacity_use rationed_share ordinary_orders_m ordinary_filled_m
tracked_open_m tracked_wages_m tracked_spent_m tracked_saved_m local_return_m outside_stock_m
public_retired_m merchant_retired_m actual_purchases_m savings_m
ready_fraction staff_capacity input_capacity maintained_capacity normal_use price_response price_reversion
payroll_share return_share sales_tax_rate
issue_open_m issue_stock_m issued_m retired_m retirement_room_m opening_arrears_m treasury_credit_m ready_local_m
additional_local_m ordinary_local_m physical_gap_m real_shortage_m sales_investment_m sales_machinery_m
production_mode opening_wallet_m savings_orders_m savings_spent_m
other_investment_m venture_reallocated_m investment_rate machinery_share
domestic_capacity_m home_delivered_m idle_m capital_imports_m service_imports_m salary_m
venture_exports_m venture_foreign_m venture_capital_m venture_trial_m venture_research_m venture_running_m
venture_creator_paid_m venture_creator_due_m venture_tax_paid_m venture_tax_due_m venture_reserve_m""".split()

FIELDS = """year residents_m households_m household_size adequate_homes_stock remaining_gap
 new_homes_completed_cumulative school_buildings_added_cumulative household_bn public_bn
 annual_combined_use_per_resident_usd annual_real_gdp_bn investment_bn inventory_bn
 opening_adjustment_bn exports_bn oil_bn imports_bn net_exports_bn inputs_bn fees_bn
 first_shortfall""".split()


def build(folder, write_csv):
    rows = []
    matched = []
    months = []
    deliveries = []
    output = []
    seasons = []
    comparisons = {}
    paths = {}
    for name in ("fall1", *(key for key in PATHS if key != "fall1")):
        label = PATHS[name]["label"]
        records = []
        for test, (_, changes) in TESTS.items():
            path = []
            labels = dict(population_case=name, experiment=test)
            years, result = coupled(settings(name, changes=changes), **OPTIONS.get(test, {}))
            if "ventures" in result:
                seasons.extend(labels | row for row in result["ventures"])
            if name == "fall1" and (test == "transition" or "ventures" in result):
                comparisons[test] = dict(
                    label=TESTS[test][0],
                    terms=dict(population=name, **OPTIONS.get(test, {})),
                    seasons=result.get("ventures", []),
                    years=[
                        {
                            k: row[k]
                            for k in (
                                "year",
                                "guarantee_iqd",
                                "required_iqd",
                                "exports",
                                "reserves",
                                "tax_m",
                                "living_gap_m",
                            )
                        }
                        for row in result["annual"]
                    ],
                )
            for row in result["annual"]:
                matched.append(
                    labels | dict(year=row["year"]) | {f: row[f] for f in PROGRAMME_FIELDS}
                )
            for m in result["monthly"]:
                months.append(labels | {k: m[k] for k in MONTH_FIELDS})
            for y, assets, flows, uses, activities, opportunities, _ in years:
                rows.append(labels | dict(currency="2024 USD") | y)
                if y["year"] > 2026:
                    deliveries.extend(
                        labels | {"year": y["year"]} | v for v in uses if v["payer"] == "household"
                    )
                if test == "transition":
                    records.append({k: y[k] for k in FIELDS})
                # One exposure per parent product. Atlas rows can share it.
                screens = {
                    x["parent"]: [x[k + "_exposure_bn"] for k in ("asset", "use", "export")]
                    for x in opportunities
                }
                path.append(
                    dict(
                        annual=y,
                        assets=[
                            [
                                v["starts"],
                                v["ready"],
                                v["cumulative"],
                                v["investment_bn"],
                                v["operational"],
                            ]
                            for v in assets.values()
                        ],
                        uses=[v["use_bn"] for v in uses],
                        domestic_orders=[
                            [
                                v["resident_order_bn"],
                                v["issued_for_delivery_bn"],
                                v["unavailable_bn"],
                                v["targeted_tooling_bn"],
                                v["real_delivery_bn"],
                                v["real_shortage_bn"],
                            ]
                            for v in uses
                            if v["payer"] == "household"
                        ],
                        screens=screens,
                        leisure=[
                            [
                                v[k]
                                for k in (
                                    "resident_uses_m",
                                    "visitor_uses_m",
                                    "households_bn",
                                    "public_bn",
                                    "visitor_bn",
                                    "rights_bn",
                                )
                            ]
                            for v in activities.values()
                        ],
                        trade=[
                            [v[k] for k in ("capacity_bn", "sold_bn", "net_bn", "investment_bn")]
                            for v in flows.values()
                        ],
                    )
                )
            paths[name + "/" + test] = path
        output.append(dict(id=name, label=label, years=records))
    ventures.render(folder, comparisons)
    write_csv(folder / "ventures.csv", seasons)
    write_csv(folder / "domestic.csv", rows)
    write_csv(folder / "prices.csv", price_table(rows))
    write_csv(folder / "matched.csv", matched)
    write_csv(folder / "settlements.csv", months)
    write_csv(folder / "household_orders.csv", deliveries)
    bridge = dict(
        schema="cylinder-seal/iraq/1", kind="illustrative", currency="2024 USD", cases=output
    )
    (folder / "national.json").write_text(
        json.dumps(bridge, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8"
    )
    return dict(
        paths=paths,
        inflation=INFLATION,
        factors={year: factors(year) for year in range(2026, 2051)},
        programmes=matched,
        design=DESIGN,
        experiments={
            k: dict(label=v[0], changes=v[1], options=OPTIONS.get(k, {})) for k, v in TESTS.items()
        },
        works=WORKS,
        formats=FORMATS,
        products=PRODUCTS,
        atlas=ATLAS,
        links=LINKS,
    )
