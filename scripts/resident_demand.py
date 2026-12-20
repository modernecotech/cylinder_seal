"""Replay the resident payment, local services and outward investment comparisons."""

import argparse
from copy import deepcopy
import json
from math import fsum

from national_statements import annual_accounts, grid, replace_tables, value
from render_readme import ROOT, table
from iraq.life import shared_terms, replay

TERMS = ROOT / "national/iraq/life/resident_demand.json"
CSV = ROOT / "docs/data/iraq-resident-demand.csv"
README = ROOT / "NATIONAL_RECORD.md"


def scenarios():
    base = shared_terms()
    full = json.loads(TERMS.read_text())
    staged = deepcopy(full)
    outward = staged["policy"].pop("outward")
    bookings = staged["policy"].pop("repeat_booking_share")
    original = deepcopy(staged)
    mature = original["policy"]["prosperity"].pop("mature_share")
    if original != base:
        raise ValueError("The comparison must start from the same national assumptions")
    yield "14% reference", base
    for share in (0.25, mature):
        fixed = deepcopy(base)
        fixed["policy"]["prosperity"]["resident_share"] = share
        yield f"{share:.0%} from 2027", fixed
    yield "Staged payment alone", staged
    for name, terms in (("14%", base), ("Staged", staged)):
        local = deepcopy(terms)
        local["policy"]["repeat_booking_share"] = bookings
        yield name + " with repeat visits", local
    no_return = deepcopy(full)
    no_return["policy"]["outward"]["net_yield"] = 0
    yield "Staged with visits and 0% abroad", no_return
    yield f"Staged with visits and {outward['net_yield']:.0%} abroad", full
    no_draw = deepcopy(full)
    no_draw["policy"]["savings_rate"] = 0
    yield "Same without extra withdrawals", no_draw


def records(name, terms):
    run = replay(**terms)
    annual_accounts(run)  # Reconcile both currency statements, including cash invested abroad.
    policy = terms["policy"]
    for y in run["national"][1:]:
        year = y["year"]
        uses = {
            r["category"]: r["use_bn"] for r in run["uses"]
            if r["year"] == year and r["payer"] == "household"
        }
        activities = [r for r in run["activities"] if r["year"] == year]

        def total(field):
            return fsum(r.get(field, 0) for r in activities)

        yield dict(
            case=name,
            year=year,
            resident_share=y.get("resident_share", policy["prosperity"]["resident_share"]),
            repeat_booking_share=policy.get("repeat_booking_share", 0),
            overseas_yield=policy.get("outward", {}).get("net_yield", 0),
            monthly_withdrawal_rate=policy["savings_rate"] if year >= policy["savings_from"] else 0,
            resident_distribution_bn=y["resident_distribution_bn"],
            purchases_per_person_usd=y["annual_household_use_per_resident_usd"],
            household_bn=y["household_bn"],
            local_household_bn=y["local_household_bn"],
            consumer_imports_bn=y["consumer_imports_bn"],
            food_at_home_bn=uses["Food and eating at home"],
            clothing_bn=uses["Clothing and footwear"],
            care_help_bn=uses["Personal care, childcare and household help"],
            travel_bn=uses["Transport and travel within Iraq"],
            digital_bn=uses["Digital access and subscriptions"],
            culture_leisure_dining_bn=uses["Culture, outings, sports and eating out"],
            discretionary_experiences_bn=y["experiences_bn"],
            activity_households_bn=total("households_bn"),
            activity_public_bn=total("public_bn"),
            repeat_requests_bn=total("repeat_requests_bn"),
            repeat_bookings_bn=total("repeat_bookings_bn"),
            repeat_visits_m=total("repeat_uses_m"),
            public_programmes_bn=y["partnership_bn"],
            local_public_bn=y["local_public_bn"],
            local_investment_bn=y["local_investment_bn"],
            operating_imports_bn=y["operating_imports_bn"],
            net_export_fx_bn=y["net_export_fx_bn"],
            real_gdp_bn=y["annual_real_gdp_bn"],
            minimum_fx_bn=y["minimum_fx_bn"],
            closing_fx_bn=y["closing_fx_bn"],
            bridge_draw_bn=y["bridge_draw_bn"],
            essential_gap_bn=y["essential_gap_bn"],
            machine_orders_bn=y["source_machines_orders_bn"],
            iraqi_machines_bn=y["source_machines_bn"],
            producer_cash_bn=y["producer_cash_bn"],
            upkeep_bn=y["upkeep_bn"],
            export_capital_bn=y["export_stock_bn"],
            repeat_export_sales_bn=y["repeat_sales_bn"],
            outward_ready=y.get("outward_ready", 0),
            outward_floor_bn=y.get("outward_floor_bn", 0),
            outward_purchase_bn=y.get("outward_purchase_bn", 0),
            outward_income_bn=y.get("outward_income_bn", 0),
            outward_stock_bn=y.get("outward_stock_bn", 0),
        )


def comparison(cases):
    lines = []
    for rows in cases:
        r = rows[-1]
        lines.append([
            r["case"], "$" + value(r["purchases_per_person_usd"], 0),
            value(r["local_household_bn"]), value(r["culture_leisure_dining_bn"]),
            value(r["activity_households_bn"]), value(r["public_programmes_bn"]),
            value(min(y["minimum_fx_bn"] for y in rows)), value(r["real_gdp_bn"]),
        ])
    return grid(
        ["Payment and investment rule", "Per person", "Iraqi purchases", "Leisure and dining",
         "14 activities", "Public programmes", "Lowest FX", "GDP"],
        lines,
    )


def sectors(reference, active):
    fields = {
        "food_at_home_bn": "Food at home",
        "clothing_bn": "Clothing and footwear",
        "care_help_bn": "Personal care, childcare and household help",
        "travel_bn": "Transport and travel within Iraq",
        "digital_bn": "Digital access and subscriptions",
        "culture_leisure_dining_bn": "Culture, outings, sport and eating out",
    }
    samples = [r for r in active if r["year"] in (2034, 2040)]
    return grid(
        ["Selected household purchases", "2034 staged", "2040 staged", "2050 reference",
         "2050 staged", "2050 difference"],
        [[label, *(value(r[key]) for r in (*samples, reference[-1], active[-1])),
          value(active[-1][key] - reference[-1][key])] for key, label in fields.items()],
    )


def calendar(rows):
    return grid(
        ["Year", "Share", "Per person", "Iraqi purchases", "Leisure and dining",
         "Repeat visits", "Invested abroad", "Cash received", "Stakes at cost"],
        [[r["year"], f"{r['resident_share']:.0%}", "$" + value(r["purchases_per_person_usd"], 0),
          *(value(r[k + "_bn"]) for k in (
              "local_household", "culture_leisure_dining", "repeat_bookings",
              "outward_purchase", "outward_income", "outward_stock",
          ))] for r in rows],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    variants = list(scenarios())
    cases = [list(records(name, terms)) for name, terms in variants]
    full = json.loads(TERMS.read_text())
    active, = [rows for rows, (_, terms) in zip(cases, variants, strict=True) if terms == full]
    tables = {
        "resident-demand": comparison(cases),
        "demand-sectors": sectors(cases[0], active),
        "demand-years": calendar(active),
    }
    outputs = {
        CSV: table([row for rows in cases for row in rows]),
        README: replace_tables(README.read_text(), tables),
    }
    for path, content in outputs.items():
        if path.exists() and content == path.read_text():
            continue
        if args.check:
            raise SystemExit(f"Stale resident demand results in {path.relative_to(ROOT)}")
        path.write_text(content)


if __name__ == "__main__":
    main()
