"""Reconcile the scale of national scenarios without assuming buyers or local access."""

from math import fsum

from inputs.transition import require
from iraq.planning import records, same
from .catalogue import POP, PRODUCTS, cohorts, settings


def annual(run, terms, census, name):
    p = settings(terms["population"], terms.get("package", "build"), terms["changes"])
    ages = cohorts(p, census["ages"])
    rows = []
    previous = run["national"][0]
    require(len(run["national"]) == len(ages) + 1, "incomplete national path")
    for y, a in zip(run["national"][1:], run["programme_annual"], strict=True):
        year = y["year"]
        require(year == a["year"] == previous["year"] + 1, "inconsistent calendar")
        people = y["residents_m"] * 1e6
        groups = [a[k] for k in ("children", "working_age", "older")]
        for observed, expected in zip(groups, ages[year]["ages"], strict=True):
            same(observed, expected, "age composition")
        same(sum(groups), people, "population by age")
        change = people - previous["residents_m"] * 1e6
        same(change, y["births_proxy"] - y["deaths_proxy"] + y["net_migration"], "population change")
        same(
            y["annual_real_gdp_bn"],
            y["household_bn"]
            + y["public_bn"]
            + y["investment_bn"]
            + y["inventory_bn"]
            + y["opening_adjustment_bn"]
            + y["exports_bn"]
            + y["oil_bn"]
            - y["imports_bn"],
            "GDP uses",
        )
        same(y["opening_fx_bn"], previous["closing_fx_bn"], "opening FX")
        same(
            y["closing_fx_bn"],
            y["opening_fx_bn"]
            + y["exports_bn"]
            + y["oil_bn"]
            - y["imports_bn"]
            + y.get("net_financing_bn", 0)
            + y.get("outward_income_bn", 0)
            + y.get("personal_conversion_bn", 0)
            - y["foreign_returns_bn"],
            "FX",
        )
        ledger = {
            k: y[k]
            for k in """residents_m births_proxy deaths_proxy net_migration household_size households_m
            household_bn public_bn investment_bn inventory_bn opening_adjustment_bn annual_real_gdp_bn
            annual_household_use_per_resident_usd legacy_bn new_sales_bn repeat_sales_bn programme_exports_bn
            exports_bn oil_bn treasury_oil_bn imports_bn opening_fx_bn net_financing_bn foreign_returns_bn
            closing_fx_bn remaining_gap care_provided_h care_need_h care_need_share""".split()
        }
        rows.append(
            dict(
                case=name,
                year=year,
                age_0_14=groups[0],
                age_15_64=groups[1],
                age_65_plus=groups[2],
                change_people=change,
                **ledger,
                outward_income_bn=y.get("outward_income_bn", 0),
                unserved_gwh=a["unserved_gwh"],
                water_short_mm3=a["water_short"],
                access_unknown_people=a["access_unknown_people"],
            )
        )
        previous = y
    return rows


def products(run):
    """Export receipts are a subset of turnover. Purchases of intermediates are not GDP."""
    catalogue = {s["name"]: s for s in PRODUCTS}
    tests = {s["product"]: s["buyer_test"] for s in records("markets.csv")}
    seen, rows = set(), []
    for r in run["trade"]:
        year, name = r["year"], r["product"]
        if year == POP["start"]:
            continue
        require((year, name) not in seen, "duplicate product year")
        seen.add((year, name))
        s = catalogue[name]
        price = r.get("unit_price")
        if price:
            same(price * r["paid_units"] / 1e9, r["sold_bn"], "priced exports")
        same(r["sold_bn"], r["new_bn"] + r["repeat_bn"], "new and repeat payments")
        same(r["sold_bn"] + r["uncollected_bn"], r["delivered_bn"], "delivered value")
        require(
            r["delivered_bn"] <= min(r["demand_bn"], r["capacity_bn"]) + 1e-6,
            "sale exceeds supply or demand",
        )
        same(r["net_bn"], r["sold_bn"] - r["inputs_bn"] - r["fees_bn"], "retained FX")
        fields = {
            k: r[k]
            for k in """commissioned_bn capacity_bn investment_bn relative_cost contested_bn reached_bn bids_bn
             won_bn demand_bn blocked_by_space_bn blocked_by_inputs_bn work_coverage delivered_bn
             uncollected_bn new_bn repeat_bn sold_bn iraqi_inputs_bn inputs_bn fees_bn net_bn""".split()
        }
        rows.append(
            dict(
                year=year,
                product=name,
                factory=s.get("factory", False),
                base_2050_pool_bn=s["pool"],
                test=tests.get(name, s["proof"]),
                evidence="excluded" if s["eligibility"] == "excluded" else "assumed",
                unit=s.get("unit") if price else None,
                unit_price_usd=price,
                capacity_equivalent_units=r["capacity_bn"] * 1e9 / price if price else None,
                paid_equivalent_units=r.get("paid_units"),
                visitor_trips_m=r.get("visitor_trips_m"),
                **fields,
            )
        )
    for y in run["national"][1:]:
        lines = [v for v in rows if v["year"] == y["year"]]
        require(len(lines) == len(catalogue), "missing export line")
        for field, key in (("new_bn", "new_sales_bn"), ("repeat_bn", "repeat_sales_bn")):
            same(fsum(v[field] for v in lines), y[key], key)
        extra = sum(
            y.get(k, 0)
            for k in ("legacy_bn", "programme_exports_bn", "city_exports_bn", "venture_exports_bn")
        )
        same(fsum(v["sold_bn"] for v in lines) + extra, y["exports_bn"], "non-crude receipts")
    return rows
