"""Cross-check national results using recorded quantities and publication tables."""

from collections import defaultdict
import csv
from hashlib import sha256
from itertools import product
import json
from math import isclose, isfinite


def equal(context, actual, expected):
    if (
        not isfinite(actual)
        or not isfinite(expected)
        or not isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-6)
    ):
        raise ValueError(f"{context}: {actual} differs from {expected}")


def verify_programme(result, reference):
    """Check detail before the full report discards the individual monthly records."""
    by_year = defaultdict(list)
    households = defaultdict(list)
    for row in result["monthly"]:
        where = f"{row['year']}/{row['month']}"
        by_year[row["year"]].append(row)
        equal(where + " power", row["served_gwh"] + row["unserved_gwh"], row["load_gwh"])
        equal(
            where + " water",
            row["intake_mm3"],
            row["desal_mm3"] + row["brine_mm3"] + row["pipe_loss_mm3"],
        )
        equal(where + " imports", row["import_orders_m"], row["imports_m"] + row["denied_m"])
    for r in result["supply"]:
        equal(
            f"{r['year']} {r['product']}",
            r["domestic"] + r["imported"],
            r["home_use"] + r["exports"] + r["inventory_change"],
        )
    for r in result["tasks"]:
        equal(
            f"{r['year']} {r['task']}",
            r["net_fte"],
            r["saved_fte"] - r["review_fte"] - r["error_fte"],
        )
    for h in result["households"]:
        if h["people"]:
            households[h["year"]].append(h)
    for r in result["annual"]:
        year = r["year"]
        months = by_year[year]
        if [m["month"] for m in months] != list(range(1, 13)):
            raise ValueError(f"Incomplete monthly accounts in {year}")
        for key in (
            "service_target_m",
            "service_paid_m",
            "denied_m",
            "unserved_gwh",
            "desal_mm3",
            "brine_mm3",
        ):
            equal(f"{year} {key}", r[key], sum(m[key] for m in months))
        for annual, monthly in (
            ("debt", "debt_m"),
            ("reserves", "reserves_m"),
            ("arrears", "arrears_m"),
        ):
            equal(f"{year} closing {annual}", r[annual], months[-1][monthly])
        groups = households[year]
        equal(f"{year} group population", r["population"], sum(h["people"] for h in groups))
        real = 0
        for h in groups:
            basket = reference - h["bill_relief_usd_person"]
            cash = h["income_usd_person"]
            equal(f"{year} basket", h["basket_usd"], basket)
            equal(f"{year} remaining cash", h["cash_after_basket_usd"], cash - basket)
            equal(f"{year} real income", h["real_income_usd"], cash * reference / basket)
            real += h["people"] * cash * reference / basket
        equal(f"{year} group-weighted purchasing power", r["real_income"], real / r["population"])


def _read(folder, name):
    with (folder / name).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            yield row


def _number(row, key):
    value = float(row[key])
    if not isfinite(value):
        raise ValueError(f"Invalid {key}")
    return value


def verify_domestic(row, previous):
    def n(k):
        return _number(row, k)

    def check(label, a, b):
        equal(f"{row['population_case']} {row['experiment']} {row['year']} {label}", a, b)

    if row["currency"] != "2024 USD":
        raise ValueError("Unexpected source prices")
    check("population", n("households_m") * n("household_size"), n("residents_m"))
    check("gap", max(0, n("households_m") * 1e6 - n("adequate_homes_stock")), n("remaining_gap"))
    uses = n("household_bn") + n("public_bn")
    check("consumption", n("annual_real_consumption_bn"), uses)
    check(
        "use per person", n("annual_combined_use_per_resident_usd"), 1000 * uses / n("residents_m")
    )
    check(
        "household use",
        n("annual_household_use_per_resident_usd"),
        1000 * n("household_bn") / n("residents_m"),
    )
    receipts = n("exports_bn") + n("oil_bn")
    check("net trade", n("trade_bn"), receipts - n("imports_bn"))
    check("exports", n("exports_bn"), n("legacy_bn") + n("new_sales_bn") + n("repeat_sales_bn"))
    check("retained", n("net_exports_bn"), n("exports_bn") - n("inputs_bn") - n("fees_bn"))
    check(
        "imports",
        n("imports_bn"),
        n("use_imports_bn")
        + n("capital_imports_bn")
        + n("inputs_bn")
        + n("fees_bn")
        + 0.08 * n("oil_bn"),
    )
    check(
        "GDP",
        n("annual_real_gdp_bn"),
        uses
        + n("investment_bn")
        + n("inventory_bn")
        + n("opening_adjustment_bn")
        + receipts
        - n("imports_bn"),
    )
    check(
        "investment",
        n("investment_bn"),
        sum(
            n(k)
            for k in (
                "home_bn",
                "automation_bn",
                "export_capital_bn",
                "qualification_bn",
                "renewal_paid_bn",
            )
        ),
    )
    check("renewal", n("renewal_paid_bn"), min(n("investment_bn"), n("upkeep_bn")))
    if previous:

        def before(k):
            return _number(previous, k)

        check(
            "currency",
            n("closing_fx_bn"),
            before("closing_fx_bn") + receipts - n("imports_bn") - n("foreign_returns_bn"),
        )
        check(
            "homes",
            n("adequate_homes_stock"),
            before("adequate_homes_stock")
            - n("retired_homes")
            + sum(n(k) - before(k) for k in ("new_homes_completed_cumulative", "restored_homes")),
        )
        if row["births_proxy"]:
            check(
                "demography",
                (n("residents_m") - before("residents_m")) * 1e6,
                n("births_proxy") - n("deaths_proxy") + n("net_migration"),
            )
        if not 0 <= n("annual_building_works_bn") <= n("investment_bn") + 1e-7:
            raise ValueError("Construction outside investment")


def verify_prices(view, row):
    # Calculate by successive years of compounding, independently of the display code.
    basis = view["usd_basis"]
    end = {"constant_2024": 2024, "constant_2026": 2026, "nominal": int(view["year"])}[basis]
    multiplier = 1
    for _ in range(2024, end):
        multiplier *= 1.04
    equal("inflation rate", float(view["assumed_inflation"]), 0.04)
    equal("price conversion", float(view["factor_from_2024"]), multiplier)
    from .life.prices import FLOWS

    for name, source in FLOWS.items():
        if row[source] == "" and view[name] == "":
            continue
        equal(f"{basis} {name}", _number(view, name) / multiplier, _number(row, source))

    def n(k):
        return _number(view, k)

    equal(
        f"{basis} GDP",
        n("gdp_bn"),
        n("household_bn")
        + n("public_bn")
        + n("investment_bn")
        + n("inventories_bn")
        + n("opening_adjustment_bn")
        + n("non_crude_exports_bn")
        + n("crude_exports_bn")
        - n("imports_bn"),
    )


def verify_physical(r):
    def n(k):
        return _number(r, k)

    equal("work", n("required"), n("domestic") + n("external_work") + n("studio_work"))
    equal("time", n("required") + n("released"), 1)
    equal("shares", n("member") + n("resident") + n("private"), 1)
    equal("machines", n("plant") + n("built") - n("retired"), n("closing_plant"))
    equal("receipts", n("net"), n("gross") - n("inputs") - n("support") - n("pilots"))
    equal(
        "closing currency",
        n("closing_fx"),
        n("opening_fx") + n("net") - n("upkeep") - n("investment") - n("studio_cost"),
    )
    if n("resource_used") > n("resource_limit") + 1e-7 or n("closing_fx") < 0:
        raise ValueError("Resources overdrawn")
    if r["accepted"] != "":
        equal("claims", n("accepted"), n("direct") * n("people") + n("wages") + n("returns"))
        equal("access", n("accepted"), n("access") * n("people") + n("unused"))
    elif any(r[k] for k in ("access", "worst", "unused", "released_with_access")):
        raise ValueError("Access inferred without quality evidence")


def _unique(rows, fields):
    index = {}
    for row in rows:
        key = tuple(row[k] for k in fields)
        if key in index:
            raise ValueError(f"Repeated entry {key}")
        index[key] = row
    return index


def _expected(actual, expected, name):
    keys = set(expected)
    if keys != actual.keys():
        raise ValueError(
            f"Unexpected {name} grid. Missing {len(keys-actual.keys())}, extra {len(actual.keys()-keys)}"
        )


def _living(row, basket):
    def n(key):
        return _number(row, key)

    equal("household margin", n("low_margin"), n("low_cash") - n("low_basket"))
    equal("household purchasing power", n("low_real"), basket * n("low_cash") / n("low_basket"))
    equal(
        "capital per resident",
        n("capital_per_person"),
        n("active_capital_m") * 1e6 / n("population"),
    )
    if row["joint_access"] or not 0 <= n("covered") <= 1 or not 0 <= n("service_funded") <= 1:
        raise ValueError("Invalid provision measure")


def audit(folder):
    """Re-open the generated files. Detect missing cases as well as bad arithmetic."""
    from . import DESIGN, PLANS, FUTURES, possibilities
    from .life.catalogue import PATHS
    from .life.publish import TESTS, FIELDS
    from .report import SHARES, RIGHTS

    base = ("population_case", "experiment", "year")
    rows = _unique(_read(folder, "domestic.csv"), base)
    years = list(map(str, range(2026, 2051)))
    _expected(rows, product(PATHS, TESTS, years), "domestic")
    for (path, test, year), r in rows.items():
        verify_domestic(r, rows.get((path, test, str(int(year) - 1))))
    views = _unique(_read(folder, "prices.csv"), base + ("usd_basis",))
    _expected(
        views, product(PATHS, TESTS, years, ("constant_2024", "constant_2026", "nominal")), "price"
    )
    for key, r in views.items():
        source = rows[key[:-1]]
        if r["first_shortfall"] != source["first_shortfall"]:
            raise ValueError("Price view changed feasibility")
        verify_prices(r, source)
    bridge = json.loads((folder / "national.json").read_bytes())
    if (
        bridge["currency"] != "2024 USD"
        or bridge["kind"] != "illustrative"
        or bridge["schema"] != "cylinder-seal/iraq/1"
    ):
        raise ValueError("Unexpected dashboard contract")
    cases = _unique(bridge["cases"], ("id",))
    _expected(cases, product(PATHS), "dashboard")
    for (path,), case in cases.items():
        for year, r in zip(years, case["years"], strict=True):
            original = rows[path, "ambition", year]
            for field in FIELDS:
                if r[field] is None and original[field] == "":
                    continue
                equal("dashboard " + field, r[field], float(original[field]))

    basket = DESIGN["annual_basket_usd_resident"]
    matched = _unique(_read(folder, "matched.csv"), ("population_case", "year"))
    _expected(matched, product(PATHS, years[1:]), "matched programmes")
    for (path, year), r in matched.items():
        _living(r, basket)
        people = float(r["population"])
        equal(
            "matched population", people, float(rows[path, "ambition", year]["residents_m"]) * 1e6
        )
        equal("ages", people, sum(float(r[k]) for k in ("children", "working_age", "older")))
        target, paid = float(r["service_target_m"]), float(r["service_paid_m"])
        equal("funding", float(r["service_funded"]), min(paid / target, 1))
        equal("unfunded", float(r["service_unfunded_m"]), max(0, target - paid))

    labels = ("plan", "future", "rights", "ownership")
    annual = _unique(_read(folder, "annual.csv"), labels + ("year",))
    scenarios = set(product(PLANS, FUTURES, RIGHTS, map(str, SHARES)))
    failed = {key[:-1] for key, r in annual.items() if r.get("error")}
    expected = {(*key, str(y)) for key in scenarios - failed for y in range(2027, 2052)}
    _expected(annual, expected | {(*key, "") for key in scenarios & failed}, "programme")
    for key in expected:
        r = annual[key]
        _living(r, basket)
        equal(
            "ownership",
            float(r["beneficial_m"]),
            float(r["ownership"]) * float(r["active_capital_m"]),
        )
        equal(
            "distribution",
            float(r["distribution_usd"]),
            float(r["dividend"]) * 1e6 / float(r["population"]),
        )
        equal("provision", float(r["covered"]), float(r["cash"]) + float(r["direct"]))
    orders = _unique(_read(folder, "orders.csv"), labels + ("year", "id"))
    order_totals = defaultdict(float)
    for key, r in orders.items():
        if key[:-1] not in expected:
            raise ValueError("Order has no programme year")
        equal("proposals", float(r["proposed_m"]), float(r["delivered_m"]) + float(r["unfilled_m"]))
        equal(
            "funding of delivered assets",
            float(r["delivered_m"]),
            sum(
                float(r[k])
                for k in ("capital_m", "renewal_cash_m", "infrastructure_m", "private_m")
            ),
        )
        order_totals[key[:-1]] += float(r["capital_m"])
    for key in expected:
        equal("investment orders", order_totals[key], float(annual[key]["committed"]))

    physical = _unique(
        _read(folder, "possibilities.csv"),
        ("subscription", "condition", "trade", "priority", "schedule", "year"),
    )
    _expected(
        physical,
        product(
            possibilities.DESIGN["subscriptions"],
            possibilities.DESIGN["conditions"],
            possibilities.TRADE,
            ("0", "0.5", "1"),
            possibilities.SCHEDULES,
            map(str, range(1, possibilities.YEARS + 1)),
        ),
        "physical",
    )
    for key, r in physical.items():
        verify_physical(r)
        if key[-1] != "1":
            last = physical[(*key[:-1], str(int(key[-1]) - 1))]
            equal("carried FX", float(last["closing_fx"]), float(r["opening_fx"]))
            equal("carried plant", float(last["closing_plant"]), float(r["plant"]))
    manifest = json.loads((folder / "checksums.json").read_bytes())
    for file in (
        "index.html",
        "annual.csv",
        "orders.csv",
        "possibilities.csv",
        "domestic.csv",
        "prices.csv",
        "matched.csv",
        "national.json",
    ):
        if sha256((folder / file).read_bytes()).hexdigest() != manifest[file]:
            raise ValueError(f"Digest mismatch for {file}")
    return dict(
        domestic_years=len(rows),
        price_views=len(views),
        programme_years=len(expected),
        infeasible_cases=len(failed),
        matched_years=len(matched),
        orders=len(orders),
        physical_years=len(physical),
        dashboard_years=len(cases) * len(years),
    )
