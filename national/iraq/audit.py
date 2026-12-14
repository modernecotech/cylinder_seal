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
    programme = float(row.get("programme_capital_bn") or 0)
    check(
        "exports",
        n("exports_bn"),
        n("legacy_bn")
        + n("new_sales_bn")
        + n("repeat_sales_bn")
        + float(row.get("programme_exports_bn") or 0)
        + float(row.get("venture_exports_bn") or 0),
    )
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
        programme
        + float(row.get("venture_capital_bn") or 0)
        + sum(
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
    check(
        "renewal",
        n("renewal_paid_bn"),
        min(
            max(0, n("investment_bn") - programme - float(row.get("venture_capital_bn") or 0)),
            n("upkeep_bn"),
        ),
    )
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
            f"Unexpected {name} grid. Missing {len(keys - actual.keys())}, extra {len(actual.keys() - keys)}"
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
    from .life.publish import TESTS, FIELDS, OPTIONS
    from .life.ventures import Terms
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
            original = rows[path, "transition", year]
            for field in FIELDS:
                if r[field] is None and original[field] == "":
                    continue
                equal("dashboard " + field, r[field], float(original[field]))

    basket = DESIGN["annual_basket_usd_resident"]
    matched = _unique(_read(folder, "matched.csv"), base)
    months = _unique(_read(folder, "settlements.csv"), base + ("month",))
    _expected(months, product(PATHS, TESTS, years[1:], map(str, range(1, 13))), "settlement")
    _expected(matched, product(PATHS, TESTS, years[1:]), "matched programmes")
    for (path, experiment, year), r in matched.items():
        _living(r, basket)
        people = float(r["population"])
        equal(
            "matched population", people, float(rows[path, experiment, year]["residents_m"]) * 1e6
        )
        history = [months[path, experiment, year, str(i)] for i in range(1, 13)]
        previous = matched.get((path, experiment, str(int(year) - 1)), {})
        opening = rows[path, experiment, str(int(year) - 1)]
        verify_settlement(
            rows[path, experiment, year],
            r,
            history,
            float(opening["closing_fx_bn"]) * 1000,
            float(previous.get("oil_due_m", 0)),
            float(previous.get("guarantee_arrears_m", 0)),
        )
        equal("ages", people, sum(float(r[k]) for k in ("children", "working_age", "older")))
        target, paid = float(r["service_target_m"]), float(r["service_paid_m"])
        equal("funding", float(r["service_funded"]), min(paid / target, 1))
        equal("unfunded", float(r["service_unfunded_m"]), max(0, target - paid))

    seasons = list(_read(folder, "ventures.csv"))
    venture_cases = [k for k, v in OPTIONS.items() if "ventures" in v]
    portfolios = defaultdict(list)
    for r in seasons:
        portfolios[r["population_case"], r["experiment"]].append(r)
    _expected(portfolios, product(PATHS, venture_cases), "venture portfolios")
    for (path, test), data in portfolios.items():
        history = [months[path, test, year, str(i)] for year in years[1:] for i in range(1, 13)]
        verify_ventures(data, history, Terms(**OPTIONS[test]["ventures"]))

    labels = ("plan", "future", "rights", "ownership")
    annual = _unique(_read(folder, "annual.csv"), labels + ("year",))
    scenarios = set(product(PLANS, FUTURES, RIGHTS, map(str, SHARES)))
    failed = {key[:-1] for key, r in annual.items() if r.get("error")}
    expected = {(*key, str(y)) for key in scenarios - failed for y in range(2027, 2051)}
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
        "create.html",
        "ventures.csv",
        "annual.csv",
        "orders.csv",
        "possibilities.csv",
        "domestic.csv",
        "prices.csv",
        "matched.csv",
        "settlements.csv",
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
        settled_months=len(months),
        venture_seasons=len(seasons),
        orders=len(orders),
        physical_years=len(physical),
        dashboard_years=len(cases) * len(years),
    )


def verify_settlement(y, annual, months, fx, payable, unpaid):
    """Independent reconstruction from the monthly records, in memory or from CSV."""
    if [int(m["month"]) for m in months] != list(range(1, 13)):
        raise ValueError("Incomplete settlement")
    for m in months:

        def n(k):
            return _number(m, k)

        equal("opening reserves", n("opening_fx_m"), fx)
        fx += n("exports_m") - n("imports_m") - n("foreign_returns_m")
        equal("foreign balance", n("reserves_m"), fx)
        equal(
            "oil allocation",
            n("crude_m"),
            n("oil_cost_m") + n("oil_allocated_m") + n("oil_retained_m"),
        )
        equal("oil costs", n("oil_cost_m"), n("crude_m") * 0.08)
        payable += n("oil_allocated_m") - n("oil_m")
        equal("oil payable", n("oil_due_m"), payable)
        equal("collected revenue", n("revenue_m"), n("oil_m") + n("tax_m"))
        equal("funded income", n("guarantee_due_m"), n("guarantee_m") + n("guarantee_gap_m"))
        unpaid += n("guarantee_gap_m") - n("guarantee_catchup_m")
        equal("income arrears", n("guarantee_arrears_m"), unpaid)
        equal("rejected orders", n("import_orders_m"), n("imports_m") + n("denied_m"))
        equal(
            "monthly GDP",
            n("goods_and_services_va_m"),
            n("private_use_m")
            + n("public_use_m")
            + n("investment_m")
            + n("exports_m")
            - n("imports_m"),
        )
        equal(
            "local capacity",
            n("domestic_capacity_m"),
            n("idle_m")
            + n("venture_running_m")
            + n("home_delivered_m")
            + n("public_use_m")
            - n("salary_m")
            - n("service_imports_m")
            + n("investment_m")
            - n("capital_imports_m")
            - float(m.get("local_capital_saving_m", 0)),
        )
        if (
            min(
                fx,
                payable,
                unpaid,
                n("guarantee_m"),
                n("living_gap_m"),
                n("idle_m"),
                n("imports_m") - n("protected_m"),
                n("service_paid_m") - n("direct_service_m"),
                n("service_target_m") - n("direct_service_m"),
            )
            < -1e-6
        ):
            raise ValueError("Overdrawn commitment or excess delivery")

    def total(key):
        return sum(_number(m, key) for m in months)

    for field, key in (
        ("venture_exports_bn", "venture_exports_m"),
        ("venture_foreign_bn", "venture_foreign_m"),
        ("venture_capital_bn", "venture_capital_m"),
        ("venture_creators_bn", "venture_creator_paid_m"),
        ("venture_trial_bn", "venture_trial_m"),
        ("venture_research_bn", "venture_research_m"),
        ("venture_tax_bn", "venture_tax_paid_m"),
        ("oil_bn", "crude_m"),
        ("treasury_oil_bn", "oil_m"),
        ("imports_bn", "imports_m"),
        ("annual_real_gdp_bn", "goods_and_services_va_m"),
        ("household_bn", "private_use_m"),
        ("public_bn", "public_use_m"),
        ("investment_bn", "investment_m"),
        ("guarantee_bn", "guarantee_m"),
        ("living_gap_bn", "living_gap_m"),
    ):
        equal(field, _number(y, field), total(key) / 1000)
    equal("gross sales", _number(y, "exports_bn") + _number(y, "oil_bn"), total("exports_m") / 1000)
    equal("closing foreign balance", _number(y, "closing_fx_bn"), fx / 1000)
    for field, key in (
        ("oil_receipts_m", "oil_m"),
        ("revenue", "revenue_m"),
        ("exports", "exports_m"),
        ("fx", "imports_m"),
        ("denied_m", "denied_m"),
        ("investment_m", "investment_m"),
        ("va", "goods_and_services_va_m"),
        ("guarantee_paid_m", "guarantee_m"),
        ("guarantee_due_m", "guarantee_due_m"),
        ("living_gap_m", "living_gap_m"),
    ):
        equal(field, _number(annual, field), total(key))
    equal("reserves", _number(annual, "reserves"), fx)
    equal(
        "beneficiary population",
        _number(annual, "population"),
        _number(annual, "cash_failed_people") + _number(annual, "access_unknown_people"),
    )
    equal(
        "households",
        _number(y, "households_m") * 1e6,
        _number(annual, "cash_failed_households") + _number(annual, "access_unknown_households"),
    )
    equal(
        "independent coverage",
        _number(annual, "covered"),
        _number(annual, "cash") + _number(annual, "direct"),
    )


def verify_wallets(result, rate):
    """Reconstruct monthly actor balances and the no-earnings test from separate exports."""
    postings = defaultdict(lambda: defaultdict(float))
    ids = set()
    for t in result["transactions"]:
        if t["transaction_id"] in ids:
            raise ValueError("Repeated payment")
        ids.add(t["transaction_id"])
        equal("IQD conversion", t["iqd_m"], t["usd_m"] * rate)
        balances = postings[t["year"], t["month"]]
        balances[t["payer"]] -= t["usd_m"]
        balances[t["recipient"]] += t["usd_m"]
    statements = defaultdict(list)
    for r in result["statements"]:
        statements[r["year"], r["month"]].append(r)
        equal(
            "wallet statement",
            r["closing_iqd"],
            r["opening_iqd"] + r["guaranteed_iqd"] + r["other_income_iqd"] - r["spent_iqd"],
        )
        equal(
            "without earnings",
            r["no_earnings_gap_iqd"],
            max(0, r["required_iqd"] - r["guaranteed_iqd"]),
        )
    people = {r["year"]: r["population"] for r in result["annual"]}
    firms = 0
    venture_balance = creators = 0
    for m in result["monthly"]:
        key = m["year"], m["month"]
        groups = statements[key]
        equal("statement weights", sum(h["people"] for h in groups), people[m["year"]])
        for column, amount in (
            ("guaranteed_iqd", "guarantee_m"),
            ("spent_iqd", "actual_purchases_m"),
            ("no_earnings_gap_iqd", "living_gap_m"),
            ("closing_iqd", "savings_m"),
        ):
            equal(column, sum(h[column] * h["people"] for h in groups) / (rate * 1e6), m[amount])
        balances = postings[key]
        equal("Treasury postings", balances["central"], 0)
        equal("household postings", balances["households"], m["household_cash_change_m"])
        equal("builder postings", balances["builders"], 0)
        venture_balance += sum(v for k, v in balances.items() if k.startswith("venture "))
        equal("posted venture accounts", venture_balance, m["venture_reserve_m"])
        creators += balances["creator payable"]
        equal("posted creator payable", creators, m["venture_creator_due_m"])
        equal("firm postings", balances["firms"], m["firm_cash_change_m"])
        firms += balances["firms"]
        equal("firm cash roll-forward", firms, m["firm_cash_m"])
        equal("external postings", balances["external"], m["opening_fx_m"] - m["reserves_m"])


def _check_offer(r, pilot, stage):
    """Price the recorded quantities independently of the customer pipeline."""

    def n(key):
        return _number(r, key)

    orders = n("won") + n("renewed") - n("returned")
    equal("base orders", n("base_usd"), orders * pilot.price)
    for index, (prefix, item) in enumerate(zip(("first", "second"), pilot.products, strict=True)):
        units = orders * item.take if stage > index else 0
        equal("optional units", n(prefix + "_units"), units)
        equal("optional invoice", n(prefix + "_usd"), units * item.price)
    if n("development_usd"):
        if stage >= len(pilot.products) or not n("renewed") or not n("paid"):
            raise ValueError("Unqualified product development")
        new = pilot.products[stage]
        if r["next_route"] != new.route or r["next_product"] != new.name:
            raise ValueError("Unexpected product link")
        equal("development cost", n("development_usd") + n("reuse_usd"), new.development * 1.2)


def verify_ventures(rows, months, terms):
    """Check yearly invoices, reserve continuity, delivery lags and December postings."""
    from .life.ventures import PILOTS, ROUTES

    teams = terms.teams
    entries = _unique(rows, ("year", "team"))
    _expected(entries, product({m["year"] for m in months}, teams), "venture")
    reserve, customers, stage = defaultdict(float), defaultdict(float), defaultdict(int)
    due = tax = 0
    for m in months:
        equal("venture tax payable", _number(m, "venture_tax_paid_m"), tax)
        tax = _number(m, "venture_tax_due_m")
        equal("creator payable", _number(m, "venture_creator_paid_m"), due)
        due = _number(m, "venture_creator_due_m")
        sums = defaultdict(float)
        if int(m["month"]) == 12:
            slots = 0
            studies = set()
            for key in teams:
                r = entries[m["year"], key]

                def n(k):
                    return _number(r, k)

                _check_offer(r, PILOTS[key], stage[key])
                slots += sum(bool(n(k + "_usd")) for k in ("trial", "research", "development"))
                if n("research_usd"):
                    source, destination = r["research_from"], r["research_route"]
                    if (
                        not terms.research
                        or destination in studies
                        or source not in {p.route for p in PILOTS[key].products}
                        or destination not in ROUTES[source]["links"]
                        or not n("second_units")
                        or not n("paid")
                    ):
                        raise ValueError("Unqualified open study")
                    equal("research cost", n("research_usd"), 100000)
                    studies.add(destination)
                equal("season", n("month"), 12)
                equal("opening development cash", n("opening_usd"), reserve[key])
                equal("opening customers", n("opening_customers"), customers[key])
                equal("commissioned products", n("products"), stage[key])
                if (
                    n("renewed") > customers[key] + 1e-8
                    or n("won") + n("renewed") > 400 + 1e-8
                    or n("paid") + n("returned") > n("won") + n("renewed") + 1e-8
                    or (stage[key] < 1 and n("first_usd"))
                    or (stage[key] < 2 and n("second_usd"))
                ):
                    raise ValueError("Invalid order or premature venture sale")
                equal(
                    "order prices",
                    n("invoice_usd"),
                    n("base_usd") + n("first_usd") + n("second_usd"),
                )
                equal("collection", n("invoice_usd"), n("received_usd") + n("lost_usd"))
                equal(
                    "additional exports", n("received_usd"), n("displaced_usd") + n("exports_usd")
                )
                running = n("production_usd") + n("maintenance_usd") + n("marketing_usd")
                equal(
                    "venture result",
                    n("profit_usd"),
                    n("received_usd") - n("foreign_usd") - running,
                )
                reserve[key] += (
                    n("profit_usd")
                    + n("loss_funding_usd")
                    - n("tax_usd")
                    - n("creator_usd")
                    - n("released_usd")
                    - n("development_usd")
                    - n("research_usd")
                )
                equal("development cash", n("closing_usd"), reserve[key])
                if (
                    min(
                        reserve[key], n("paid"), n("exports_usd"), n("displaced_usd"), n("lost_usd")
                    )
                    < -1e-6
                ):
                    raise ValueError("Overdrawn venture account")
                customers[key] = n("paid")
                stage[key] += bool(n("development_usd"))
                for field in (
                    "exports",
                    "foreign",
                    "trial",
                    "research",
                    "development",
                    "creator",
                    "tax",
                ):
                    sums[field] += n(field + "_usd")
                sums["running"] += running + n("trial_usd") + n("research_usd")
            if slots > terms.slots or sums["trial"] > terms.trial_budget:
                raise ValueError("Venture facility or budget overbooked")
        for field, col in (
            ("exports", "exports"),
            ("foreign", "foreign"),
            ("trial", "trial"),
            ("research", "research"),
            ("development", "capital"),
            ("creator", "creator_due"),
            ("tax", "tax_due"),
            ("running", "running"),
        ):
            equal("venture " + field, sums[field], _number(m, "venture_" + col + "_m") * 1e6)
        equal("venture balances", sum(reserve.values()), _number(m, "venture_reserve_m") * 1e6)
