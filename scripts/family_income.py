"""Compare family purchasing power, competitive exports and supplier redemption."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import fsum

from national_statements import annual_accounts, grid, replace_tables, value
from render_readme import BLUE, GOLD, MUTED, ROOT, TEAL, Figure, table
from iraq.life import competitive_terms, family_terms, replay

ACTIVE = "Family orders"
BASE = "Competitive investment"
RATE = 1300
BID = family_terms()["policy"]["service_push"]["export_pct"]


def scenarios():
    yield BASE, competitive_terms()
    control = competitive_terms()
    control["policy"]["service_push"]["export_pct"] = BID
    yield "Export change only", control
    yield "Old claims only", family_terms(0)
    yield "No optional retooling", family_terms(adapt=False)
    yield "Half demand", family_terms(0.5)
    yield "Double demand", family_terms(2)
    yield "No family redemption", family_terms(redemption=0)
    yield "Half family redemption", family_terms(redemption=0.5)
    for label, changes in (
        ("Keep discretionary investment before opening", dict(preopening_priority=0)),
        ("Release all discretionary investment before opening", dict(preopening_priority=1)),
        ("Without extra withdrawals", dict(savings_rate=0)),
        ("Quarter of spare supply ready", dict(ready_share=0.25)),
        ("No spare supply ready", dict(ready_share=0)),
        ("One fifth of shifts from 2045", dict(take_up=0.2, take_up_from=2045)),
        ("Oil exports end in 2035", dict(stop_year=2035)),
    ):
        terms = family_terms()
        terms["policy"].update(changes)
        yield label, terms
    for half in range(36, 53):
        pct = half / 2
        yield (ACTIVE if pct == BID else f"Export offer {pct:g}%"), family_terms(export_pct=pct)


def calculate(pair):
    name, terms = pair
    run = replay(**terms)
    p = terms["policy"]
    bills = run["programme_monthly"]
    rows = []
    for i, (y, a, account) in enumerate(zip(
        run["national"][1:], run["programme_annual"], annual_accounts(run), strict=True
    )):
        months = bills[i*12:(i+1)*12]
        price = a["retail_index"]
        rows.append(dict(
            scenario=name, year=a["year"], export_offer_pct=p["service_push"]["export_pct"],
            demand_factor=p.get("family_orders"), return_share=p.get("family_return", 0),
            population=a["population"], basket_paid_iqd=a["guarantee_iqd"],
            extra_paid_iqd=a["family_iqd"], real_basket_iqd=a["real_credit_iqd"],
            real_extra_iqd=a["real_family_iqd"],
            real_four_iqd=4*(a["real_credit_iqd"]+a["real_family_iqd"]),
            real_short_four_iqd=4*a["real_shortage_m"]*RATE*1e6/(12*a["population"]),
            basic_due_iqd=a["guarantee_due_m"]*RATE*1e6/(12*a["population"]),
            months_basic_short=sum(m["guarantee_gap_m"] > 1e-7 for m in months),
            unfilled_basic_tn=a["guarantee_gap_m"]*RATE/1e6,
            old_claims_paid_tn=a["claim_issue_m"]*RATE/1e6,
            outstanding_claims_tn=a["guarantee_arrears_m"]*RATE/1e6,
            extra_requested_tn=a["family_orders_m"]*RATE/1e6,
            extra_issued_tn=a["family_issue_m"]*RATE/1e6,
            total_issued_tn=account["issued_iqd_tn"],
            total_retired_tn=account["retired_iqd_tn"],
            family_suppliers_retired_tn=a["family_retired_m"]*RATE/1e6,
            outstanding_tn=account["outstanding_iqd_tn"],
            price_index=price, annual_inflation_pct=100*a["inflation"],
            purchases_usd=account["purchases_per_person_usd"],
            gdp_bn=y["annual_real_gdp_bn"], investment_bn=y["investment_bn"],
            non_crude_exports_bn=y["exports_bn"], imports_bn=y["imports_bn"],
            net_export_fx_bn=y["net_export_fx_bn"], closing_fx_bn=y["closing_fx_bn"],
            minimum_fx_bn=y["minimum_fx_bn"], loan_balance_bn=y["bridge_debt_bn"],
            missing_homes=y["remaining_gap"], unused_bn=fsum(m["idle_m"] for m in months)/1000,
            producer_cash_bn=y["producer_cash_bn"], public_projects_bn=y["partnership_bn"],
        ))
    families = []
    if name == ACTIVE:
        for r in run["programme_statements"]:
            families.append({k: r[k] for k in (
                "year", "month", "group", "people", "retail_price", "entitlement_iqd",
                "guaranteed_iqd", "base_catchup_iqd", "care_catchup_iqd", "family_iqd",
                "issued_iqd", "no_earnings_gap_iqd", "opening_iqd", "other_income_iqd",
                "ordinary_spent_iqd", "spent_iqd", "closing_iqd",
            )})
    categories = []
    if name in (ACTIVE, "No optional retooling"):
        for item in run["uses"]:
            if item["payer"] != "household" or item["year"] == 2026:
                continue
            categories.append(dict(
                scenario=name, year=item["year"], category=item["category"],
                order_share=item["order_share"], opening_supply_share=item["supply_share"],
                basic_short_bn=item["real_shortage_bn"],
                extra_short_bn=item["family_short_bn"],
                redirected_tooling_bn=item["family_tooling_bn"],
                total_targeted_tooling_bn=item["targeted_tooling_bn"],
                next_supply_share=item["next_supply_share"],
            ))
    return name, rows, families, categories


def chart(rows):
    f = Figure(452, "FAMILY PURCHASES    /    THOUSAND IQD AT OPENING PRICES PER MONTH",
               "What four residents could buy without wages",
               "The basic credit is shown separately from additional Iraqi deliveries. "
               "Late settlement of past claims is excluded.")
    f.key(85, 112, "Current basket", TEAL)
    f.key(315, 112, "Additional orders", BLUE)
    f.key(590, 112, "Unfilled basic claims", GOLD)
    x, y = f.axes([r["year"] for r in rows], 143, 234, 5000, 1000, [2027, 2030, 2035, 2040, 2045, 2050], True)
    for i, r in enumerate(rows):
        basic = 4*r["real_basket_iqd"]/1000
        total = r["real_four_iqd"]/1000
        missing = r["real_short_four_iqd"]/1000
        f.rect(x(i)-12, y(basic), 24, y(0)-y(basic), TEAL)
        f.rect(x(i)-12, y(total), 24, y(basic)-y(total), BLUE)
        f.rect(x(i)-12, y(total+missing), 24, y(total)-y(total+missing), GOLD)
    f.text(40, 435, "Four times the resident average. Excludes dividends, prior claims, services and withdrawals.", 16, MUTED)
    return f.svg()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(calculate, scenarios()))
    data = {name: rows for name, rows, _, _ in results}
    candidates = [rows for name, rows in data.items() if name.startswith("Export offer ") or name == ACTIVE]
    eligible = [rows for rows in candidates
                if rows[-1]["non_crude_exports_bn"] >= data[BASE][-1]["non_crude_exports_bn"]
                and rows[-1]["loan_balance_bn"] < 1e-6 and rows[-1]["outstanding_claims_tn"] < 1e-6
                and rows[-1]["missing_homes"] < 1]
    best = max(eligible, key=lambda rows: fsum(r["purchases_usd"] for r in rows))
    if best != data[ACTIVE]:
        raise ValueError(f"Recheck the export offer against {best[-1]['export_offer_pct']}%")
    headers = ["2050 scenario", "Basic IQD", "Extra IQD", "Real IQD for four", "Purchases per person $",
               "Non-crude exports $bn", "Outstanding IQD tn"]
    comparison = grid(headers, [[name, *(value(data[name][-1][k], 0) for k in (
        "basket_paid_iqd", "extra_paid_iqd", "real_four_iqd", "purchases_usd",
        "non_crude_exports_bn", "outstanding_tn",
    ))] for name in (BASE, "Export change only", "Old claims only", "Half demand", "No optional retooling", ACTIVE,
                     "No family redemption", "Without extra withdrawals", "Quarter of spare supply ready")])
    readme = ROOT / "NATIONAL_RECORD.md"
    outputs = {
        ROOT / "docs/data/iraq-family-income.csv": table([r for rows in data.values() for r in rows]),
        ROOT / "docs/data/iraq-family-wallets.csv": table([r for _, _, group, _ in results for r in group]),
        ROOT / "docs/data/iraq-family-tooling.csv": table([r for _, _, _, group in results for r in group]),
        ROOT / "docs/diagrams/iraq-family-income.svg": chart(best),
        readme: replace_tables(readme.read_text(), {"family-income": comparison}),
    }
    for path, text in outputs.items():
        if path.exists() and path.read_text() == text:
            continue
        if args.check:
            raise SystemExit(f"Stale family comparison in {path.relative_to(ROOT)}")
        path.write_text(text)
    print(f"{len(data)} paths, {len(candidates)} export offers, {len(eligible)} meet the screen")


if __name__ == "__main__":
    main()
