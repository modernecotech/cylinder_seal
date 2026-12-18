"""Cross-check national results using recorded quantities and publication tables."""

from collections import defaultdict
import csv
from hashlib import sha256
from itertools import product
import json
from math import isclose, isfinite, exp, log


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
            basket = (
                (reference - h["bill_relief_usd_person"])
                * sum(m.get("retail_price", 1) for m in months)
                / 12
            )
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
        + float(row.get("city_exports_bn") or 0)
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
        + float(row.get("grid_capital_bn") or 0)
        + float(row.get("industrial_order_bn") or 0)
        + float(row.get("city_equity_bn") or 0)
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
            max(
                0,
                n("investment_bn")
                - programme
                - float(row.get("venture_capital_bn") or 0)
                - float(row.get("industrial_order_bn") or 0)
                - float(row.get("city_equity_bn") or 0),
            ),
            n("upkeep_bn"),
        ),
    )
    if previous:

        def before(k):
            return _number(previous, k)

        check(
            "currency",
            n("closing_fx_bn"),
            before("closing_fx_bn")
            + receipts
            - n("imports_bn")
            - n("foreign_returns_bn")
            + float(row.get("net_financing_bn") or 0)
            + float(row.get("outward_income_bn") or 0) + float(row.get("personal_conversion_bn") or 0),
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


def verify_reservation(m, year, demand, supply, policy, stocked):
    """Reconstruct the first offer before wallet, installation and optional orders."""
    from .life.accounts import USE_IMPORTS

    def n(key):
        return _number(m, key)

    due, price = n("guarantee_due_m"), n("retail_price")
    room = max(0, n("domestic_capacity_m") - n("programme_capital_m") + n("machinery_m")
               - n("public_use_m") + float(m.get("interim_use_m", 0)) + n("salary_m") + n("service_imports_m")
               + float(m.get("source_service_saving_m", 0))
               + float(m.get("partnership_local_m", 0))
               - _number(year, "upkeep_bn") * 1000 / 12 * (1 - n("machinery_share")))
    equal("basket after contracts and renewal", n("basket_pool_m"), room)

    def quote(fraction):
        return sum(min(due * w, room * fraction * s * price, stocked.get(i, float("inf")) * price)
                   for i, (w, s) in enumerate(zip(demand, supply, strict=True)))

    ready = n("basket_ready")
    booked = quote(ready)
    if not 0 <= ready <= n("ready_fraction") + 1e-9 or booked > n("current_issue_m") + 1e-6:
        raise ValueError("Unfunded priority order")
    equal("matched basket", n("basket_booked_m"), booked)
    equal("plant withheld", n("basket_reserved_m"), booked / (ready * price) if ready else 0)
    # Only displaced ordinary orders can switch to imports.
    demand_volume = n("ordinary_orders_m")
    paired = chosen = 0
    if policy.open_wallet:
        from .life.markets import wallet_choice

        wallet = policy.open_wallet
        if policy.gateway:
            maintenance = _number(year, "gateway_maintenance")
            wallet = wallet | dict(home=wallet["home"] | dict(maintenance=maintenance))
            equal("customs assessment", n("customs_due_m"), n("household_imports_m") * policy.gateway["duty"])
        choice = wallet_choice(wallet)
        if choice != m["wallet_choice"]:
            raise ValueError("Wrong wallet supplier")
        paired = n("wallet_paired_m")
        chosen = paired * {"foreign": 1, "split": 0.5}.get(choice, 0)
        equal("wallet bid", n("wallet_import_order_m"), chosen)
        equal("open share", n("wallet_share"), policy.open_wallet["share"])
        if paired + n("wallet_declined_m") > n("wallet_paid_m") / price + 1e-6:
            raise ValueError("Unfunded wallet bid")
        if policy.sourcing:
            equal("exclude elected imports", n("source_household_orders_m") + n("wallet_import_paid_m"),
                  n("household_order_m") - n("household_unmet_m") - n("local_order_m"))
    imported = max(n("equipment_imports_m"), (demand_volume - paired) * USE_IMPORTS
                   - n("replaced_m") - n("substitution_m")) + chosen
    home = n("ordinary_local_m") + n("food_rebate_m") - n("local_order_m")
    fallback = max(0, demand_volume - imported - home) * policy.import_fallback
    equal("wallet substitution", n("basket_fallback_m"), fallback)
    equal("wallet import order", n("household_order_m"), imported - n("equipment_imports_m") + fallback)
    if not policy.invoice_payroll:
        equal("no early payroll", n("payroll_topup_m"), 0)
        equal("no payroll netting", n("payroll_netted_m"), 0)
        return
    topup, initial = n("payroll_topup_m"), n("payroll_initial_jobs")
    wage, accepted = n("payroll_unit_m"), n("accepted_jobs")
    if min(wage, initial, topup, n("private_earnings_m") - topup) < -1e-6 or wage <= 0:
        raise ValueError("Invalid invoice payroll")
    equal("initial paid positions", initial, n("paid_jobs") - topup / wage)
    fraction = min(initial / accepted if accepted else 0, n("maintained_capacity"),
                   1 - policy.input_dependency, 1 if policy.ready_share is None else policy.ready_share)
    equal("initial delivery fraction", n("payroll_initial_ready"), fraction)
    certified = quote(fraction)
    equal("payroll invoice", n("payroll_certified_m"), certified)
    netted = max(0, n("private_earnings_m") - n("payroll_open_cash_m"))
    equal("payroll netting", n("payroll_netted_m"), netted)
    if netted > min(topup, min(certified, booked) * (1 - n("sales_tax_rate"))) + 1e-6:
        raise ValueError("Payroll exceeds certified proceeds")


def verify_deliveries(rows, months, previous, year, *, family=False, adapt=False, policy=None):
    """Rebuild every sale from orders, plant mix and the actual monthly quote."""
    for key in ("supply_share", "order_share", "next_supply_share"):
        equal(key, sum(_number(r, key) for r in rows), 1)
    supply = [_number(r, "supply_share") for r in rows]
    demand = [_number(r, "order_share") for r in rows]
    basic = demand
    if policy and policy.basket_first:
        from .life.issuance import order_shares
        from .life.necessities import stock_value

        t = int(year["year"]) - 2026
        basic = order_shares(t)
        for seen, wanted in zip(demand, order_shares(t, policy.order_mix), strict=True):
            equal("optional preference", seen, wanted)
    if min(*demand, *supply) < 0:
        raise ValueError("Negative delivery share")
    for actual, expected in zip(supply, previous, strict=True):
        equal("commissioned mix", actual, expected)
    orders = real_orders = 0
    nominal = [0.0] * len(rows)
    real = nominal.copy()
    family_short = nominal.copy()
    further = nominal.copy()
    real_further = nominal.copy()
    for m in months:
        price = _number(m, "retail_price")
        if price <= 0:
            raise ValueError("Invalid delivery quote")
        due = _number(m, "guarantee_due_m") * _number(m, "production_mode")
        ready = _number(m, "ready_local_m")
        first = bool(policy and policy.basket_first)
        equal("basket priority", float(m.get("basket_first", 0)), int(first))
        matching = ready
        stocked = {}
        if first:
            stocked = stock_value(policy.basket_stock, year["year"], m["month"])
            verify_reservation(m, year, basic, supply, policy, stocked)
            matching = max(ready, _number(m, "basket_pool_m") * _number(m, "basket_ready"))
        orders += due / 1000
        real_orders += due / (price * 1000)
        sale = 0
        residual = []
        for i, share in enumerate(basic):
            available = stocked.get(i, float("inf")) * price
            value = min(share * due, supply[i] * matching * price, available)
            nominal[i] += value / 1000
            real[i] += value / (price * 1000)
            sale += value
            residual.append(max(0, min(supply[i] * ready * price, available) - value))
        equal("current matched orders settled", sale, _number(m, "current_issue_m"))
        if not family:
            equal("no family batch", _number(m, "further_issue_m"), 0)
            equal("all matched orders settled", sale, _number(m, "issued_m"))
            continue
        # Rebuild spare capacity and the opening stock of missed claims
        # independently, including other uses between the two clearings.
        spare = _number(m, "idle_m") * price + _number(m, "further_issue_m")
        available = max(0, spare) * _number(m, "ready_fraction")
        if float(m.get("basket_first", 0)):
            available = min(available, max(0, ready * price - sale))
        fraction = min(1, available / max(1e-12, sum(residual)))
        opening = max(0, _number(m, "guarantee_arrears_m") - _number(m, "guarantee_gap_m")
                      + _number(m, "claim_issue_m"))
        lots = [a * fraction for a in residual]
        old = [min(v, opening * w) for v, w in zip(lots, basic, strict=True)]
        equal("old claims delivered", sum(old), _number(m, "claim_issue_m"))
        requested = _number(m, "family_orders_m")
        if opening - sum(old) > 1e-7 or due - sale > 1e-7:
            requested = 0
        for i, w in enumerate(demand):
            accepted = old[i] + min(requested * w, max(0, lots[i] - old[i]))
            family_short[i] += max(0, requested * w + old[i] - accepted) / (1000 * price)
            further[i] += accepted / 1000
            real_further[i] += accepted / (price * 1000)
            sale += accepted
        equal("all matched orders settled", sale, _number(m, "issued_m"))
    capacity = _number(year, "domestic_capacity_bn")
    gap = max(0, real_orders - sum(real))
    tools = min(gap, capacity, max(0, _number(year, "tooling_bn") - _number(year, "plant_paid_bn")
                                  - float(year.get("dedicated_bn") or 0)))
    available = max(0, _number(year, "tooling_bn") - _number(year, "plant_paid_bn")
                    - float(year.get("dedicated_bn") or 0) - tools)
    voluntary = sum(family_short)
    flexible = 0
    if adapt and int(year["year"]) < 2050 and voluntary > 1e-9:
        flexible = min(available, max(0, capacity - tools), voluntary)
    after, original = [], []
    for i, row in enumerate(rows):
        missing = max(0, real_orders * basic[i] - real[i])
        equal("basic schedule", basic[i], _number(row, "basic_share"))
        equal("basic deliveries", real[i], _number(row, "basic_delivery_bn"))
        equal("additional deliveries", further[i], _number(row, "further_issue_bn"))
        equal("household claim", orders * basic[i] + further[i], _number(row, "resident_order_bn"))
        equal("single issue", nominal[i] + further[i], _number(row, "issued_for_delivery_bn"))
        equal("unmet orders", orders * basic[i] - nominal[i], _number(row, "unavailable_bn"))
        equal("purchases at opening prices", real[i] + real_further[i], _number(row, "real_delivery_bn"))
        equal("shortage at opening prices", missing, _number(row, "real_shortage_bn"))
        target = missing / gap if gap else 0
        extra = flexible * family_short[i] / voluntary if flexible else 0
        equal("unfilled voluntary orders", family_short[i], _number(row, "family_short_bn"))
        equal("family tooling", extra, _number(row, "family_tooling_bn"))
        original.append(tools * target + extra)
        delta = (target * tools + extra - supply[i] * (tools + flexible)) / capacity if capacity else 0
        after.append(supply[i] + delta)
    adds = releases = [0.0] * len(rows)
    if policy and policy.forward_tools:
        from .life.resilience import tool_orders

        adds, releases = tool_orders(t, after, capacity, available - flexible, months)
        equal("paid conversion", sum(adds), _number(year, "forward_tools_bn"))
        equal("released capacity", sum(releases), sum(adds))
    for i, row in enumerate(rows):
        equal("paid tooling", original[i] + adds[i], _number(row, "targeted_tooling_bn"))
        equal("forward tooling", adds[i], float(row.get("forward_tools_bn", 0)))
        equal("released capability", releases[i], float(row.get("released_capacity_bn", 0)))
        change = (adds[i] - releases[i]) / capacity if capacity else 0
        equal("future mix", after[i] + change, _number(row, "next_supply_share"))


def verify_family(months, people, demand, redemption, previous):
    """The order proxy uses settled ordinary volume per person, one year in arrears."""
    opening, last = previous
    requested = demand * max(0, last - opening) * people / 12
    for m in months:
        equal("family demand from past sales", _number(m, "family_orders_m"), requested)
        equal("contracted redemption", _number(m, "family_return"), redemption)
        equal("basket before ordinary discounts", _number(m, "required_m"), _number(m, "guarantee_due_m"))
        equal("uncovered current basket", _number(m, "living_gap_m"), _number(m, "physical_gap_m"))
        retained = max(0, _number(m, "free_operating_m") - _number(m, "owner_due_m")
                       - _number(m, "resident_due_m") - float(m.get("partnership_foreign_m", 0))
                       - float(m.get("bridge_draw_m", 0)) - float(m.get("worker_cash_m", 0))
                       - float(m.get("specialist_paid_m", 0)))
        equal("uncommitted supplier cash", _number(m, "family_retained_m"), retained)
    current = sum(_number(m, "ordinary_local_m") + (
        _number(m, "current_issue_m") / _number(m, "retail_price")
        if float(m.get("basket_first", 0)) else 0) for m in months) / people
    return (current if int(months[0]["year"]) == 2027 else opening, current)


def verify_prosperity(y, months, terms, due=0, experience=0, *, previous=None, retained_payout=0):
    """Check the two funding sources, timing, staff limits and sector totals."""
    rate = terms["resident_share"]
    if "mature_share" in terms:
        prior = previous or {}
        orders = float(prior.get("source_machines_orders_bn") or 0)
        if (
            orders > 0 and _number(prior, "source_machines_bn") / orders >= 0.5
            and _number(prior, "bridge_draw_bn") <= 1e-9
            and _number(prior, "essential_gap_bn") <= 1e-9
        ):
            rate = terms["mature_share"]
        equal("staged resident share", rate, _number(y, "resident_share"))
    for m in months:

        def n(key, row=m):
            return _number(row, key)

        equal("resident cash paid once", n("resident_distribution_m"), due)
        deduction = 0
        if "worker_cash_m" in m:
            deduction = (n("worker_contribution_m") + n("worker_fees_m")
                         + n("worker_rights_m") + n("personal_conversion_m")
                         + n("renewal_reserve_m") + n("partnership_foreign_m") + float(m.get("bridge_draw_m", 0)))
            if "specialist_paid_m" in m:
                room = max(0, n("free_operating_m") - n("owner_due_m") - deduction)
                tuition = min(n("specialist_bid_m"), room) if n("senior_unpaid_m") <= 1e-7 else 0
                equal("funded qualifications", n("specialist_paid_m"), tuition)
                deduction += tuition
            equal("committed cash before distributions", n("return_deduction_m"), deduction)
        net = max(0, n("free_operating_m") - n("owner_due_m") - deduction)
        if "worker_cash_m" in m:
            equal("prior claims block", n("senior_unpaid_m"),
                  n("worker_senior_m") + float(m.get("bridge_interest_arrears_m", 0)))
            if n("senior_unpaid_m") > 1e-7:
                net = 0
            equal("net operating surplus", n("net_productive_m"), net)
            equal("common return rate", n("dividend_rate"), rate)
            equal("common return withheld", n("dividend_reserved_m"), net * rate)
        due = net * rate
        if retained_payout or retained_payout is None:
            release = n("retained_release_m")
            if n("producer_available_m") > n("producer_open_m") + 1e-6:
                raise ValueError("New sale or borrowing treated as retained cash")
            from .life.accounts import USE_IMPORTS
            liquid = max(0, n("producer_available_m") - n("producer_reserve_m"))
            saving = sum(float(m.get("local_" + k + "_saving_m", 0))
                         for k in ("use", "capital", "export"))
            pending = float(m.get("processor_pending_m", 0)) + saving - float(m.get("processor_returns_m", 0))
            room = max(0, n("reserves_m") - pending - n("producer_fx_cover_m")) / USE_IMPORTS
            if retained_payout is None:
                equal("release FX commitments", n("producer_fx_cover_m"),
                      n("imports_m") + saving + n("bridge_debt_m") + n("bridge_interest_arrears_m"))
                space = max(0, min(n("idle_m") * n("ready_fraction") * n("retail_price"),
                                 n("ready_local_m") * n("retail_price") - n("issued_m")))
                queue = max(0, n("ordinary_orders_m") - n("ordinary_filled_m")) * n("retail_price")
                equal("release space", n("release_space_m"), space)
                equal("release queue", n("release_queue_m"), queue)
                arrears = n("guarantee_arrears_m")
                target = max(0, space - queue - arrears) if arrears < 1e-7 else 0
            else:
                target = retained_payout * liquid
            if float(m.get("senior_unpaid_m", 0)) > 1e-7:
                target = 0
            equal("release target", n("release_target_m"), target)
            equal("retained release", release, min(room, target, liquid))
            due += release
        equal("resident return reserved", n("resident_due_m"), due)
        due += float(m.get("wallet_due_m", 0))
        equal("prior delivery experience", n("partnership_experience"), experience)
        paid = n("partnership_m")
        domestic = n("partnership_domestic_m")
        local = n("partnership_local_m")
        fx = n("partnership_foreign_m")
        floor = n("partnership_bills_m") * terms["cover_months"] + float(m.get("bridge_debt_m", 0))
        equal("protected foreign cash", n("partnership_floor_m"), floor)
        equal("paired invoices", paid, local + fx)
        equal("foreign share of joint work", fx, (paid - domestic) * terms["foreign_share"])
        ramp = min(1, (experience + 1) / terms["ramp_months"])
        capacity = n("domestic_capacity_m") * terms["capacity_share"]
        room = max(0, n("partnership_fx_m") - floor)
        expected = (
            min(
                n("partnership_cash_m") - domestic,
                room / terms["foreign_share"],
                n("partnership_ready_m") / (1 - terms["foreign_share"]),
            )
            if n("partnership_open")
            else 0
        )
        if "joint_bids_m" in terms:
            i = (int(y["year"])-2027)*12+int(m["month"])-1
            equal("scheduled joint bid", n("joint_bid_m"), terms["joint_bids_m"][i])
            expected = min(expected, n("joint_bid_m"))
        equal("funded international work", paid - domestic, expected)
        if (
            min(
                local - domestic,
                fx,
                domestic,
                n("partnership_displaced_m"),
                n("household_priority_m"),
                n("partnership_cash_m") - paid,
                room - fx,
                (capacity - domestic) * ramp - n("partnership_ready_m"),
                n("service_imports_m") - fx,
                n("public_use_m") - paid,
            )
            < -1e-6
        ):
            raise ValueError("Unfunded public partnership")
        if fx > 1e-7:
            experience += 1
            if n("reserves_m") + 1e-6 < floor or any(
                float(m.get(k, 0)) > 1e-6
                for k in (
                    "bridge_draw_m",
                    "bridge_interest_arrears_m",
                    "bridge_principal_arrears_m",
                    "essential_gap_m",
                )
            ):
                raise ValueError("International programme used protected funds")
        earmarked = float(m.get("attainment_m", 0))
        if not 0 <= earmarked <= min(domestic, float(m.get("attainment_bid_m", 0))) + 1e-7:
            raise ValueError("Unfunded education or health orders")
        for key, share in terms["weights"].items():
            amount = share*(paid-earmarked) + (earmarked if key == "science" else 0)
            equal("public spending on " + key, n(key + "_m"), amount)
    for key in (
        "resident_distribution",
        "partnership",
        "partnership_domestic",
        "partnership_local",
        "partnership_foreign",
        *terms["weights"],
    ):
        equal(
            "annual " + key,
            _number(y, key + "_bn") * 1000,
            sum(_number(m, key + "_m") for m in months),
        )
    return due, experience


def verify_allocation(row, annual, settings, policy, months=None):
    """Reconstruct the investment offer from settled shortages and the dated plan."""
    shortage = _number(annual, "real_shortage_m") > 1e-6
    export = settings.exportFund
    if shortage and policy.get("shortage_export_share") is not None:
        export = policy["shortage_export_share"]
    early = policy.get("front_load")
    if early and int(row["year"]) <= early["through"]:
        export = max(export, early["export_pct"])
    if policy.get("service_push"):
        export = max(export, policy["service_push"]["export_pct"])
    if (early or policy.get("later_investment_pct") is not None) and months is not None:
        year = int(row["year"])
        ramp = min(6, year - 2026)
        if early and year <= 2032:
            ramp += (3.5 - ramp) * early["advance"]
        rate = (13.9 + (settings.invest - 13.9) * ramp / 6) / 100
        if year > 2032 and policy.get("later_investment_pct") is not None:
            rate = policy["later_investment_pct"] / 100
        for month in months:
            equal("timed investment rate", _number(month, "investment_rate"), rate)
        task_pct = max(settings.robot, early["task_pct"]) if early and year <= early["through"] else settings.robot
        budget = _number(row, "investment_bn") - sum(
            float(row.get(k + "_bn") or 0)
            for k in ("qualification", "renewal_paid", "industrial_order", "programme_capital",
                      "venture_capital", "city_equity")
        )
        if _number(row, "task_capital_bn") > max(0, budget) * task_pct / 100 + 1e-7:
            raise ValueError("Task equipment exceeds early offer")
    works, priority = settings.buildShare, settings.priority
    plan = policy.get("works_plan")
    if plan and int(row["year"]) >= plan["from_year"]:
        works = plan["shortage_share"] if shortage else plan["fulfilled_share"]
        priority = plan["housing_priority"]
    equal("export share", _number(row, "export_share_pct"), export)
    equal("works share", _number(row, "works_share_pct"), works)
    equal("housing priority", _number(row, "housing_priority_pct"), priority)
    home = _number(row, "home_bn")
    exports = _number(row, "export_capital_bn")
    paid = 0
    if policy.get("civil_hours_per_m") is not None:
        paid = _number(row, "network_paid_bn")
        bid = _number(row, "network_bid_bn")
        fill = _number(row, "network_fill")
        if bid < 0 or not 0 <= fill <= 1 or paid > _number(row, "programmes_bn") + 1e-7:
            raise ValueError(
                f"Unfunded infrastructure orders in {row['year']}: {paid=} {bid=} {fill=}"
            )
        equal("paid infrastructure", paid, bid * fill)
        ratio = settings.tooling / 100 * (1 if int(row["year"]) <= 2035 else policy.get("tooling_retention", 0.6))
        equal("uncommitted domestic tooling", _number(row, "tooling_bn"), (home - paid) * ratio)
    if exports > (exports + home - paid) * export / 100 + 1e-7:
        raise ValueError("Export projects exceed allocated funds")
    ordinary = home - paid - _number(row, "tooling_bn")
    if _number(row, "programmes_bn") - paid > ordinary * works / 100 + 1e-7:
        raise ValueError("Works exceed funds after supplier investment")


def verify_outward(y, months, rule, prior):
    """Reconstruct December investment limits and earnings from settled history in $bn."""
    if not rule:
        for row, unit in [(y, "bn"), *((m, "m") for m in months)]:
            for flow in ("purchase", "income"):
                equal("unexpected overseas flow", float(row.get(f"outward_{flow}_{unit}") or 0), 0)
        return

    year = int(y["year"])

    def n(field):
        return _number(y, field + "_bn")

    mature = sum(
        _number(row, "outward_purchase_bn")
        for date, row in prior.items() if year - date >= rule["lag_years"]
    )
    earnings = mature * rule["net_yield"]
    equal("income on mature foreign stakes", n("outward_income"), earnings)
    stock = sum(_number(row, "outward_purchase_bn") for row in prior.values())
    paid = n("outward_purchase")
    equal("overseas holdings at cost", n("outward_stock"), stock + paid)
    for m in months:
        december = int(m["month"]) == 12
        equal("December equity", _number(m, "outward_purchase_m"), paid * 1000 if december else 0)
        equal("December income", _number(m, "outward_income_m"), earnings * 1000 if december else 0)
    floor = max(
        n("imports") * rule["cover_months"] / 12,
        _number(months[-1], "partnership_floor_m") / 1000,
    )
    equal("overseas reserve floor", n("outward_floor"), floor)
    eligible = (
        any(_number(row, "industrial_opened_bn") > 0 for row in prior.values())
        and n("industrial_pipeline") <= 1e-9
        and n("upkeep") - n("renewal_paid") <= 1e-9
        and n("source_machines_orders") > 0
        and n("source_machines") / n("source_machines_orders") >= 0.5
        and all(
            _number(m, key + "_m") <= 1e-6
            for key in ("bridge_open", "bridge_draw", "bridge_interest_arrears",
                        "bridge_principal_arrears", "essential_gap", "real_shortage", "living_gap")
            for m in months
        )
    )
    equal("domestic obligations before buying abroad", _number(y, "outward_ready"), int(eligible))
    allowed = 0
    if eligible:
        allowed = min(
            n("export_stock") * rule["share"],
            n("repeat_sales") * rule["share"],
            _number(prior[year - 1], "producer_cash_bn") - n("upkeep"),
            n("producer_cash") + paid - earnings - n("upkeep"),
            n("closing_fx") + paid - earnings - floor,
        )
    equal("overseas investment ceiling", paid, max(0, allowed))


def verify_processors(years, months, invoices, plants):
    """Match physical lots to surviving invoices and to the cash released next year."""
    from .life.resources import channels

    specs = {p["resource"]: p for p in plants}
    bills, opening, seen = {}, {}, set()
    totals, savings, returns = defaultdict(float), defaultdict(float), defaultdict(float)
    for line in invoices:
        year, month, name, k = (line[key] for key in ("year", "month", "resource", "channel"))
        key = year, month, k
        p = specs[name]
        if ((key, name) in seen or not 1 <= month <= 12 or not 2027 <= year <= 2050
                or line["buyer"] != channels(name)[k]):
            raise ValueError("Invalid processor invoice")
        seen.add((key, name))
        lots = line["ordered_lots"]
        rejected = lots * p.get("return_fraction", 0)
        units = (lots - rejected) * p["yield_fraction"]
        paid = units * p["offers"][k] / 1e6
        parts = lots * p["imported"] / 1e6
        cost = lots * (p["local"] + p["repair"]) / 1e6
        remitted = (paid - parts - cost) * p["foreign_share"]
        if min(lots, paid - parts - cost, line["remaining_bill_m"]) < -1e-7:
            raise ValueError("Unfunded processor invoice")
        equal("returned lots", line["returned_lots"], rejected)
        equal("processed units", line["accepted_units"], units)
        equal("delivered price", line["unit_usd"], p["offers"][k])
        equal("displaced bill", line["displaced_m"], paid)
        equal("imported processor inputs", line["imported_parts_m"], parts)
        equal("processor costs", line["local_and_repair_m"], cost)
        equal("processor remittance", line["remitted_m"], remitted)
        equal("net processor saving", line["saving_m"], paid - parts)
        if key in bills:
            equal("remaining invoice", bills[key], line["opening_bill_m"])
        opening.setdefault(key, line["opening_bill_m"])
        bills[key] = line["remaining_bill_m"]
        equal("processor bill", line["opening_bill_m"], bills[key] + paid)
        totals[year, name, k] += lots
        savings[key] += paid - parts
        returns[year, month] += remitted

    for y, *_, rows in years[1:]:
        year = y["year"]
        for row in rows:
            name = row["resource"]
            p = specs[name]
            used = row["used_lots"]
            if used > min(p["capacity"], p["supply_after_reserve"]) + 1e-6:
                raise ValueError("Processor exceeded reserved supply")
            equal("used lots", used, row["asset_lots"] + row["use_lots"] + row["export_lots"])
            equal("rejected lots", row["returned_lots"], used * p.get("return_fraction", 0))
            for k in ("asset", "use", "export"):
                blocked = row["blocked_order_lots"] if k == "use" else 0
                equal("lots paid once", row[k + "_lots"], totals[year, name, k] + blocked)
        equal("processor value added", y["local_input_saving_bn"],
              sum(row["avoided_bn"] - row["imported_bn"] for row in rows))
    for m in months:
        year, month = m["year"], m["month"]
        if month == 1:
            pending = total = 0
        equal("processor credit timing", m.get("processor_pending_m", 0), pending)
        # Rebuild the pre-processor invoice from the signed monthly order,
        # excluding replacement parts that upstream suppliers already bought.
        gross = {
            "asset": m["other_investment_m"] * m["machinery_share"] - m.get("source_machines_m", 0),
            "use": (m["household_order_m"] - m["household_unmet_m"] - m["local_order_m"]
                    - m.get("source_household_m", 0)),
            "export": (m["imported_inputs_m"] + savings[year, month, "export"]
                       + m.get("source_export_saving_m", 0)
                       - m.get("source_factory_m", 0) - m.get("source_business_m", 0)),
        }
        for k, field in (("asset", "capital"), ("use", "use"), ("export", "export")):
            key = year, month, k
            if key in bills:
                equal("processor opening invoice", opening[key], gross[k])
            saving = savings[key]
            equal("invoice saving", m.get("local_" + field + "_saving_m", 0), saving)
            pending += saving
            total += saving
        equal("foreign processor share", m.get("processor_returns_m", 0), returns[year, month])
        pending -= returns[year, month]
        if month == 12:
            equal("annual processor saving", years[year - 2026][0]["local_input_saving_bn"], total / 1000)


def verify_external(y, months, terms, prior, *, outward=None, continuity=None):
    """Rebuild domestic use, external cash, and each construction cohort's debt schedule."""
    from .life.external import HOME_FLOWS, CREDIT_FLOWS, CREDIT_STOCKS, CREDIT_FIELDS

    verify_outward(y, months, outward, prior)

    year = int(y["year"])

    def previous(field):
        return _number(prior[year - 1], field) if year > 2027 else 0

    debt = previous("bridge_debt_bn") * 1000
    owed = previous("bridge_interest_arrears_bn") * 1000
    arrears = previous("bridge_principal_arrears_bn") * 1000
    remaining = previous("bridge_unused_bn") * 1000
    opened = scheduled = request = 0
    if terms:
        if year == 2027:
            remaining = terms["line_bn"] * 1000
        index = year - terms["start"]
        if 0 <= index < len(terms["orders_bn"]):
            request = terms["orders_bn"][index] * 1000 / 12
        cohort = year - terms["build_years"]
        if cohort in prior:
            opened = _number(prior[cohort], "industrial_order_bn")
        scheduled = (
            sum(
                _number(r, "bridge_draw_bn")
                for k, r in prior.items()
                if cohort - terms["term"] < k <= cohort
            )
            * 1000
            / (12 * terms["term"])
        )
    equal("commissioned industrial works", _number(y, "industrial_opened_bn"), opened)
    equal(
        "works in progress",
        _number(y, "industrial_pipeline_bn"),
        previous("industrial_pipeline_bn") + _number(y, "industrial_order_bn") - opened,
    )
    for m in months:

        def n(k):
            return _number(m, k)

        equal(
            "household imports",
            n("consumer_imports_m"),
            n("equipment_imports_m") + n("household_imports_m"),
        )
        equal(
            "local purchases", n("local_household_m"), n("private_use_m") - n("consumer_imports_m")
        )
        equal(
            "local public provision",
            n("local_public_m"),
            n("public_use_m") - n("service_imports_m"),
        )
        equal(
            "local investment", n("local_investment_m"), n("investment_m") - n("capital_imports_m")
        )
        equal(
            "domestic production",
            n("domestic_value_m"),
            n("local_household_m")
            + n("local_public_m")
            + n("local_investment_m")
            - n("operating_imports_m"),
        )
        equal(
            "cash earned",
            n("net_export_fx_m"),
            n("exports_m") - n("oil_cost_m") - n("imported_inputs_m") - n("fees_m"),
        )
        equal(
            "production split",
            n("goods_and_services_va_m"),
            n("domestic_value_m") + n("net_export_fx_m"),
        )
        equal(
            "unfilled needs",
            n("essential_gap_m"),
            n("household_unmet_m")
            + n("service_import_order_m")
            - n("service_imports_m")
            + n("equipment_gap_m"),
        )
        if not terms:
            if any(abs(float(m.get(k, 0))) > 1e-6 for k in CREDIT_FIELDS):
                raise ValueError("Unexpected industrial financing")
            equal("unfunded receipt", n("net_financing_m"), float(m.get("city_equity_m", 0)))
            continue
        if any(n(k) < -1e-6 for k in CREDIT_FIELDS):
            raise ValueError("Negative industrial ledger")
        equal("orders requested", n("industrial_requested_m"), request)
        order = n("industrial_order_m")
        equal("orders accounted", order + n("industrial_deferred_m"), request)
        invoice = n("industrial_imports_m")
        equal("invoice", invoice, order * terms["import_share"])
        equal(
            "capital invoices",
            n("capital_imports_m")
            + float(m.get("local_capital_saving_m", 0))
            + float(m.get("source_machine_saving_m", 0)),
            n("machinery_m")
            + invoice
            + n("other_investment_m") * n("machinery_share")
            + float(m.get("city_build_imports_m", 0)),
        )
        equal("opening debt", n("bridge_open_m"), debt)
        equal("principal schedule", n("bridge_scheduled_m"), scheduled)
        interest = debt * terms["rate"] / 12
        equal("interest due", n("bridge_interest_due_m"), interest)
        paid = n("bridge_principal_m")
        cost = n("bridge_interest_m")
        owed += interest - cost
        arrears += scheduled - paid
        equal("overdue principal", n("bridge_principal_arrears_m"), arrears)
        equal("unpaid interest", n("bridge_interest_arrears_m"), owed)
        if min(debt - paid, owed, arrears) < -1e-6 or (owed > 1e-6 and paid > 1e-6):
            raise ValueError("Unscheduled debt payment")
        cover = n("industrial_cover_m")
        own = n("industrial_available_m")
        # Processor invoices settle at year end. Recreate the actual credit
        # decision without spending any of those savings in advance.
        protected = (n("protected_m") + float(m.get("source_export_saving_m", 0))
                     + float(m.get("local_export_saving_m", 0)))
        equal(
            "import cover",
            cover,
            terms["cover_months"]
            * (
                protected
                + n("household_order_m")
                + n("service_import_order_m")
                + float(m.get("source_service_saving_m", 0))
                - float(m.get("partnership_foreign_m", 0))
            ),
        )
        receipts = n("exports_m") - n("venture_exports_m") - float(m.get("city_exports_m", 0))
        normal = (
            n("other_investment_m")
            - n("sales_investment_m")
            + n("venture_reallocated_m")
            + float(m.get("household_priority_m", 0))
            + float(m.get("partnership_displaced_m", 0))
            - float(m.get("source_extra_capital_m", 0))
        )
        cash = (
            n("opening_fx_m") - float(m.get("processor_pending_m", 0))
            + receipts
            - protected
            - max(0, protected - receipts) * (12 - int(m["month"]))
        )
        cash -= (
            n("service_imports_m") + float(m.get("source_service_saving_m", 0))
            - float(m.get("partnership_foreign_m", 0))
            + n("household_imports_m") + float(m.get("local_use_saving_m", 0))
            + float(m.get("source_household_saving_m", 0)) + paid + cost
        )
        if continuity is not None:
            target = continuity[(year - 2027) * 12 + int(m["month"]) - 1]
            renewal = _number(y, "upkeep_bn") * 1000 / 12 * n("machinery_share")
            held = min(target, max(0, cash - renewal))
            equal("continuity objective", n("continuity_target_m"), target)
            equal("continuity after current bills", n("continuity_held_m"), held)
            cash -= held
        equal("available FX before loan", own, max(0, cash - normal * n("machinery_share")))
        draw = n("bridge_draw_m")
        equal("equipment credit", draw, min(remaining, max(0, invoice - max(0, own - cover))))
        if invoice > own + draw + 1e-6 or draw > invoice + 1e-6:
            raise ValueError("Unfunded machinery order")
        debt += draw - paid
        remaining -= draw
        equal("line balance", n("bridge_unused_m"), remaining)
        equal("principal", n("bridge_debt_m"), debt)
        equal(
            "cash financing",
            n("net_financing_m"),
            draw - paid - cost + float(m.get("city_equity_m", 0))
            - float(m.get("outward_purchase_m", 0)),
        )
    equal(
        "minimum foreign cash",
        _number(y, "minimum_fx_bn"),
        min(_number(m, "reserves_m") for m in months) / 1000,
    )
    equal(
        "empty cash months",
        _number(y, "empty_fx_months"),
        sum(_number(m, "reserves_m") <= 1e-6 for m in months),
    )
    equal(
        "net of external obligations",
        _number(y, "net_reserves_bn"),
        _number(y, "closing_fx_bn") - (debt + owed) / 1000,
    )
    equal("opening cash", _number(y, "opening_fx_bn"), _number(months[0], "opening_fx_m") / 1000)
    for field in HOME_FLOWS + CREDIT_FLOWS:
        equal(
            field,
            _number(y, field + "_bn"),
            sum(float(m.get(field + "_m", 0)) for m in months) / 1000,
        )
    for field in CREDIT_STOCKS:
        equal(field, _number(y, field + "_bn"), float(months[-1].get(field + "_m", 0)) / 1000)


def verify_visitors(years, records, portfolio):
    """Reconstruct room openings and reconcile route bills to the one travel account."""
    from math import fsum
    from .life.visitors import ROUTES, TRAVEL

    if len(records) != len(years) * len(ROUTES):
        raise ValueError("Missing visitor routes")
    live, previous, starts = defaultdict(float), defaultdict(float), defaultdict(float)
    for i, (y, _, flows, _, activities, *_) in enumerate(years):
        rows = records[i * len(ROUTES):(i + 1) * len(ROUTES)]
        travel = flows[TRAVEL]
        for key, field in (("sales_bn", "sold_bn"), ("capital_bn", "investment_bn"),
                           ("repeat_bn", "repeat_bn")):
            equal("travel " + key, fsum(r[key] for r in rows), travel[field])
        equal("travel rooms", fsum(r["open_rooms"] for r in rows), y["travel_rooms"])
        equal("travel trips", fsum(r["trips"] for r in rows) / 1e6, y["travel_trips_m"])
        guest = fsum(v["visitor_bn"] for v in activities.values())
        if guest > travel["sold_bn"] * 0.12 + 1e-7:
            raise ValueError("Bundled tickets exceed visitor receipts")
        coverage = y["renewal_paid_bn"] / y["upkeep_bn"] if y["upkeep_bn"] else 1
        for r, route in zip(rows, ROUTES, strict=True):
            name, year = route.name, y["year"]
            if (r["year"], r["route"]) != (year, name):
                raise ValueError("Misdated visitor route")
            live[name] += starts[year, name]
            equal("room commissioning", live[name], r["open_rooms"])
            live[name] *= 1 - 0.05 * (1 - coverage)
            equal("construction date", r["due_year"], year + portfolio.rule["build_years"])
            starts[r["due_year"], name] += r["room_starts"]
            equal("room order", r["room_starts"] * route.room_usd * portfolio.rule["cost_factor"],
                  r["rooms_bn"] * 1e9)
            equal("visitor facilities", r["capital_bn"], fsum(
                r[k + "_bn"] for k in portfolio.costs[name]
            ))
            equal("guest nights", r["guest_nights"], r["trips"] * route.nights)
            slots = r["open_rooms"] * portfolio.nights_per_room / route.nights
            equal("visitor slots", slots, r["available_trips"])
            bookings = r["peak_bookings"] + r["other_bookings"]
            if min(
                portfolio.limits[name] - slots,
                r["requested_trips"] - bookings, portfolio.limits[name] - bookings,
                slots * portfolio.peak * (1 - portfolio.reserved) - r["peak_bookings"],
                slots * (1 - portfolio.peak) - r["other_bookings"],
                bookings - r["trips"], r["trips"] * route.price / 1e9 - r["sales_bn"],
                previous[name] - r["repeat_bn"], r["sales_bn"] - r["repeat_bn"],
                r["sales_bn"], r["capital_bn"], r["trips"],
            ) < -1e-6:
                raise ValueError("Unfunded travel or repeat sale")
            previous[name] = r["sales_bn"]


def verify_productivity(y, history, tasks, services, previous, prior_tasks):
    """Reconcile installed equipment and the subset of public bills actually delivered."""
    from math import fsum
    from engine.technology.tasks import TASKS
    from .life.services import contracts

    def annual(name):
        return _number(y, name)

    def total(records, name):
        return fsum(_number(r, name) for r in records)

    def within(a, b, context):
        if a < -1e-6 or a > b + max(1e-6, abs(b) * 1e-10):
            raise ValueError(context)

    if [r["task"] for r in tasks] != list(TASKS):
        raise ValueError("Unexpected work schedule")
    if [r["activity"] for r in services] != [r["id"] for r, _ in contracts()[1]]:
        raise ValueError("Unexpected service schedule")
    for r in tasks + services:
        if r["year"] != y["year"]:
            raise ValueError("Wrong year of service")
    for i, r in enumerate(tasks):
        last = prior_tasks[i] if prior_tasks else None
        opening = _number(last, "installed_h") + _number(last, "orders_h") if last else 0
        equal("installed work", _number(r, "installed_h") + _number(r, "retired_h"), opening)
        within(
            _number(r, "attempt_h"),
            min(_number(r, "installed_h"), _number(r, "gross_h")),
            "task overload",
        )
        equal(
            "net time",
            _number(r, "attempt_h"),
            sum(_number(r, k) for k in ("saved_h", "review_h", "error_h")),
        )
    for field, key, factor in (
        ("gross_h", "task_eligible_h", 1),
        ("saved_h", "task_saved_h", 1),
        ("capital_m", "task_capital_bn", 1000),
        ("gwh", "task_gwh", 1),
    ):
        equal(field, total(tasks, field), annual(key) * factor)
    equal(
        "required work",
        annual("task_work_h")
        - annual("task_saved_h")
        + annual("task_support_h")
        + annual("service_reassigned_h")
        + float(y.get("care_hire_h", 0)),
        annual("required_work_h"),
    )
    equal("redeployed public time", total(history, "reassigned_h"), annual("service_reassigned_h"))
    for m in history:
        within(_number(m, "reassigned_h"), min(_number(m, "available_service_h"),
               _number(m, "contract_paid_h")), "public hours reassigned twice")
    site_hours = float(y.get("network_site_h") or 0)
    within(site_hours, annual("task_build_pool_h"), "unfunded site labour")
    within(annual("task_setup_h"), annual("task_build_pool_h") - site_hours, "unpaid installation")
    within(float(y.get("grid_prior_bn") or 0), annual("grid_capital_bn"), "missed grid stage")
    equal(
        "machinery",
        annual("automation_bn"),
        sum(annual(k) for k in ("task_capital_bn", "food_tools_bn", "retrofit_bn")),
    )
    within(
        annual("task_grid_imports_bn"),
        annual("grid_capital_bn") + annual("task_capital_bn"),
        "capital imports",
    )
    within(annual("grid_started_mw"), annual("grid_requested_mw"), "grid overbuild")

    def prior(name):
        return _number(previous, name) if previous else 0

    equal(
        "running grid",
        annual("grid_online_mw") + annual("grid_retired_mw"),
        prior("grid_online_mw") + prior("grid_completed_mw"),
    )
    equal(
        "grid under construction",
        annual("grid_pipeline_mw") + annual("grid_completed_mw"),
        prior("grid_pipeline_mw") + annual("grid_started_mw"),
    )
    for name in ("task_grid_gwh", "task_gwh", "task_build_gwh", "task_water_mm3"):
        equal(name, annual(name), total(history, name))
    equal("upkeep", annual("task_grid_upkeep_bn") * 1000, total(history, "task_upkeep_m"))
    equal(
        "operating imports",
        annual("task_grid_service_fx_bn") * 1000,
        total(history, "task_imports_m"),
    )
    for r in services:
        within(_number(r, "delivered"), _number(r, "ordered"), "excess service delivery")
        within(_number(r, "imports_m"), _number(r, "cost_m"), "unfunded service imports")
    for m in history:
        equal("service benefit", _number(m, "direct_service_m") + float(m.get("extra_care_m") or 0),
              _number(m, "contract_cost_m"))
        within(_number(m, "contract_material_fx_m"), _number(m, "contract_fx_m"), "unpaid materials")
        within(_number(m, "contract_fx_m"), _number(m, "service_imports_m"), "unpaid service FX")
    equal("paid service materials", total(services, "material_t"), total(history, "contract_material_t"))
    for line, month, year, factor in (
        ("cost_m", "cost_m", "cost_bn", 1000),
        ("imports_m", "fx_m", "fx_bn", 1000),
        ("paid_h", "paid_h", "paid_h", 1),
        ("voluntary_h", "voluntary_h", "voluntary_h", 1),
        ("power_gwh", "gwh", "gwh", 1),
        ("water_mm3", "mm3", "mm3", 1),
    ):
        value = total(services, line)
        equal(line, value, total(history, "contract_" + month))
        equal(year, value, annual("contract_" + year) * factor)


def verify_provision(y, programme, months, care):
    """Check month by month against actual deliveries, never against a funded order."""
    from math import fsum

    for m in months:

        def read(key):
            return _number(m, key)

        farm = read("farm_need_mm3") - read("farm_mm3")
        gaps = [
            farm,
            read("municipal_short_mm3"),
            read("process_short_mm3"),
            read("essential_short_gwh"),
        ]
        if min(gaps) < -1e-6 or gaps[-1] > read("unserved_gwh") + 1e-6:
            raise ValueError("Invalid utility shortage")
        equal("water shortage by use", read("water_short_mm3"), fsum(gaps[:3]))
        if care:
            equal(
                "care balance",
                read("care_need_h"),
                read("base_care_h") + read("extra_care_h") + read("care_gap_h"),
            )
            hire = float(m.get("care_hire_h", 0))
            wages = float(m.get("care_hire_pay_m", 0))
            if not (
                0 <= hire <= read("extra_care_staff_h") + 1e-6
                and read("extra_care_staff_h") <= read("reassigned_h") + hire + 1e-6
                and 0 <= wages <= read("care_room_m") - read("extra_care_m") + 1e-6
            ):
                raise ValueError("Unfunded care staff")
            for quantity, budget in (
                ("extra_care_fx_m", "extra_care_m"),
                ("extra_care_m", "care_room_m"),
                ("extra_care_m", "extra_care_bid_m"),
                ("extra_care_gwh", "contract_gwh"),
                ("extra_care_mm3", "contract_mm3"),
                ("extra_care_material_t", "contract_material_t"),
                ("extra_care_fx_m", "contract_fx_m"),
            ):
                if not -1e-6 <= read(quantity) <= read(budget) + 1e-6:
                    raise ValueError("Unfunded care input " + quantity)
    for field, total in (("water_short_mm3", "water_short"), ("unserved_gwh", "unserved_gwh")):
        equal("annual " + total, fsum(_number(m, field) for m in months), _number(programme, total))
    if care:
        adults = _number(programme, "working_age") + _number(programme, "older")
        equal(
            "care delivered",
            fsum(_number(m, "extra_care_h") + _number(m, "base_care_h") for m in months),
            _number(y, "care_provided_h") * adults,
        )
        equal(
            "care required",
            fsum(_number(m, "care_need_h") for m in months),
            _number(y, "care_need_h") * adults,
        )


def verify_service_tools(y, months, tasks, services, policy):
    """Rebuild service invoices and check against the opening fleet and the shared factory queue."""
    from math import fsum
    from .life.service_tools import ROUTINES, equipment
    from .life.services import contracts

    base, catalogue = contracts()
    specs = {r["id"]: r for r, _ in catalogue}
    fleet = {r["task"]: r for r in tasks}
    share = 1 - policy["sourcing"]["raw_share"] - policy["sourcing"]["advanced_share"]
    for row in services:
        spec = specs[row["activity"]]
        line = fleet[equipment(spec)[0]]
        installed = _number(line, "installed_h")
        eligible = (
            _number(line, "managed_h") / installed
            if installed and policy.get("local_service_tools")
            else 0
        )

        def amount(k):
            return _number(row, k)

        equal(
            "lease and metered service tools",
            amount("tool_order_m"),
            0.6 * amount("lease_m") + amount("automation_m"),
        )
        equal(
            "metered service hours",
            amount("automation_m"),
            amount("machine_h") * base["equipment_cost"] / 1e6,
        )
        equal("service supplier qualification", amount("tool_bid_m"), amount("tool_order_m") * eligible)
        quality = 0.5 + 0.5 * base["maintenance"] if spec["maintenance_usd"] else 1
        units = amount("delivered") / quality
        equal(
            "service work balance",
            amount("paid_h") + amount("voluntary_h") + amount("machine_h"),
            units * (spec["paid_h"] + spec["volunteer_h"]),
        )
        equal(
            "service equipment power",
            amount("power_gwh"),
            (units * spec["power_kwh"] + 0.25 * amount("machine_h")) / 1e6,
        )
        if spec["id"] not in ROUTINES or not policy.get("routine_tools"):
            equal("protected service time", amount("routine_h"), 0)
        if not (
            -1e-6 <= amount("routine_h") <= amount("machine_h") + 1e-6
            and -1e-6 <= amount("tool_local_m") <= amount("tool_bid_m") + 1e-6
            and amount("tool_order_m") - amount("tool_local_m") * share <= amount("imports_m") + 1e-6
        ):
            raise ValueError("Invalid service hours or equipment award")

    for row in months:

        def get(k):
            return _number(row, k)

        choice = policy.get("routine_time_off", 0)
        if choice:
            equal("time returned to care staff", get("care_time_off_h"), choice * get("extra_care_routine_h"))
            if (not 0 <= get("extra_care_routine_h") <= get("service_routine_h") + 1e-5
                    or get("reassigned_h") + get("care_time_off_h") > get("available_service_h") + 1e-5):
                raise ValueError("Time off exceeds realised service hours")

        equal(
            "FX for service contracts",
            get("contract_fx_m"),
            get("contract_material_fx_m") + get("service_tools_m") - get("source_service_saving_m"),
        )
        if (
            not -1e-6
            <= get("source_service_m")
            <= get("service_tool_bid_m") + 1e-6
            <= get("service_tools_m") + 2e-6
        ):
            raise ValueError("Excess service equipment")
    for line, month, annual, scale in (
        ("tool_order_m", "service_tools_m", "service_tools_bn", 1000),
        ("tool_bid_m", "service_tool_bid_m", "service_tool_bid_bn", 1000),
        ("tool_local_m", "source_service_m", "source_service_bn", 1000),
        ("routine_h", "service_routine_h", "service_routine_h", 1),
    ):
        total = fsum(_number(row, line) for row in services)
        equal("monthly " + line, total, fsum(_number(m, month) for m in months))
        equal("annual " + line, total, _number(y, annual) * scale)
    equal(
        "annual automation fees",
        fsum(_number(r, "automation_m") for r in services),
        _number(y, "service_automation_bn") * 1000,
    )


def verify_staffing(y, months, previous, policy):
    """Reconcile physical work separately from the signal used for future orders."""
    from math import fsum
    from engine.technology import energy
    from .life.catalogue import OPEN
    from .life.productivity import terms

    def n(key):
        return _number(y, key)

    hours = terms()[0]["hours"]
    jobs = _number(months[0], "conventional_jobs")
    public = n("task_public_h")
    requested = n("task_requested_h")
    assigned = n("private_assigned_h")
    willing = n("private_available_h")
    share = n("private_work_share")
    value = n("output_usd_h")
    need = n("private_needed_h")
    if not (0 <= share <= 1 and 0 <= public <= jobs * hours and value > 0):
        raise ValueError("invalid staffing quantities")
    if min(assigned, willing, need, n("task_unserved_h"), n("staff_export_gap_bn")) < -1e-6:
        raise ValueError("negative staffing quantities")
    take = policy.get("take_up", 1) if int(y["year"]) >= policy.get("take_up_from", 2027) else 1
    gateway = policy.get("gateway") or {}
    if gateway:
        equal("private hours offered", n("private_offered_h"), jobs * hours - public)
    if gateway.get("flexible_hours"):
        last = _number(previous, "private_offered_h") if previous else 0
        slack = max(0, last - _number(previous, "private_needed_h")) if last else 0
        take = 1 - min(1 - take, slack / last if last else 0)
    equal("available hours", willing, (jobs * hours - public) * take)
    if previous:
        signal = _number(previous, "annual_real_gdp_bn") + _number(previous, "staffing_gap_bn")
    else:
        signal = OPEN.gdp
        equal("opening output per hour", value, signal * 1e9 / (jobs * hours))
    equal("requested work", requested, max(jobs * hours, signal * 1e9 / value))
    work = n("task_work_h")
    equal("served work", work, public + share * (requested - public))
    equal("unserved work", n("task_unserved_h"), requested - work)
    manual = (work - public) * (1 - n("task_private_rate"))
    equal("assigned hours", assigned, manual + n("task_support_h"))
    # The dispatch search rounds down by at most one numerical interval.
    equal("willing hours used", assigned / hours, min(willing, need) / hours)
    if n("task_build_pool_h") > manual + 1e-5 or (share < 1 and need <= willing):
        raise ValueError("invalid private crew allocation")
    for m in months:
        equal("conventional offers", _number(m, "conventional_jobs"), jobs)
        equal("unfilled posts", _number(m, "offered_jobs") - _number(m, "accepted_jobs"),
              max(0, need - willing) / hours)
    unpaid = fsum(
        min(_number(m, "unstaffed_capacity_m"),
            max(0, _number(m, "ordinary_orders_m") - _number(m, "ordinary_filled_m"))
            + _number(m, "real_shortage_m")
            + max(0, _number(m, "family_orders_m") - _number(m, "family_issue_m"))
            / _number(m, "retail_price"))
        for m in months
    ) / 1000
    equal("domestic work signal", n("staff_home_gap_bn"), unpaid)
    equal("unfilled work signal", n("staffing_gap_bn"), unpaid + n("staff_export_gap_bn"))
    if share == 1:
        equal("fully staffed orders", n("staffing_gap_bn"), 0)
    if policy.get("plan_equipment"):
        # The processor settles displaced inputs after machinery orders.
        next_orders = n("annual_real_gdp_bn") - n("local_input_saving_bn") + n("staffing_gap_bn")
        equal("equipment order volume", n("task_order_scale"), max(1, next_orders * 1e9 / value / requested))
    if "housing" in policy.get("provision", ()):
        peak = n("grid_started_mw") * n("grid_stage_h_per_mw") * max(energy.PROFILE["grid"]["stages"])
        equal("grid stage crew", n("grid_peak_stage_h"), peak)
        if (peak > n("grid_followup_pool_h") + 1e-5
                or n("grid_started_mw") > n("grid_start_offer_mw") + 1e-6):
            raise ValueError("unfunded grid start")


def verify_development(y, programme, months, tasks, services, previous, policy, vintages):
    """Reconstruct the Iraqi fleet, procurement shares, supplier return and social indicators."""
    from math import fsum
    from engine.technology.tasks import profile
    from .life.human import indicators

    def n(key):
        return _number(y, key)

    def total(key):
        return fsum(_number(r, key) for r in tasks) / 1000

    if policy.get("feedback") and policy.get("staffing") != "legacy":
        verify_staffing(y, months, previous, policy)
    if policy.get("routine_tools") or policy.get("local_service_tools"):
        verify_service_tools(y, months, tasks, services, policy)
    if policy.get("provision"):
        verify_provision(y, programme, months, "care" in policy["provision"])
    target = (
        1
        if "care" in policy.get("provision", ())
        else (policy.get("service_plan") or {}).get("care_target")
    )
    for name, val in indicators(y, programme, services, previous, care_target=target).items():
        equal("development " + name, n(name), val)
    plan = policy.get("service_plan")
    if plan and plan["order_fx"]:
        for m in months:
            equal("settled service import", _number(m, "contract_fx_m"),
                  _number(m, "service_imports_m") - _number(m, "partnership_foreign_m"))
            if _number(m, "contract_fx_m") > _number(m, "contract_bid_fx_m") + 1e-6:
                raise ValueError("Service FX exceeds staffed offer")
    equal("task investment", n("ai_capital_bn") + n("robotics_capital_bn"), n("task_capital_bn"))
    equal("equipment content", n("equipment_iraqi_bn") + n("equipment_fx_bn"), n("task_capital_bn"))
    equal("task upkeep", total("upkeep_m"), n("task_service_bn"))
    equal("maintenance FX", total("service_fx_m"), n("task_service_fx_bn"))
    equal("Iraqi repair", total("repair_local_m"), n("repair_local_bn"))
    equal("installed task hours", total("installed_h") * 1000, n("installed_task_h"))
    if min(n("equipment_iraqi_bn"), n("equipment_fx_bn"), n("task_service_fx_bn"),
           n("task_grid_imports_bn") - n("equipment_fx_bn"),
           n("task_service_bn") - n("task_service_fx_bn") - n("repair_local_bn")) < -1e-6:
        raise ValueError("Unfunded local technology invoice")
    local = policy.get("local_technology")
    rate = local["resident_return"] if local else 0
    for m in months:
        equal("monthly technology distribution", _number(m, "technology_return_m"),
              rate * n("repair_local_bn") * 1000 / 12)
    equal("technology payout", n("technology_return_bn"), rate * n("repair_local_bn"))
    if not local:
        for key in ("managed_h", "managed_order_h", "repair_local_m"):
            equal("no local contract", total(key), 0)
        return
    pool = fsum(_number(m, "source_machines_orders_m") for m in months) / 1000
    equal("gross machine invoices", n("machinery_pool_bn"), pool)
    general = n("source_machines_bn") - fsum(float(m.get("dedicated_machines_m", 0)) for m in months) / 1000
    equal("unassigned local machinery", n("integration_orders_bn"), max(0, general))
    earmarked = fsum(float(m.get("attainment_m", 0)) for m in months) / 1000
    if earmarked:
        equal("additional health and education contracts", n("attainment_bn"), earmarked)
    equal("programme qualification", n("design_contracts_bn"), (n("partnership_local_bn")-earmarked)
          * policy["prosperity"]["weights"]["technology"] * local["design_share"])
    skills = 0 if not previous else (
        _number(previous, "qualification_stock_bn") * (1 - local["annual_obsolescence"])
        + _number(previous, "design_contracts_bn")
    )
    equal("design experience from earlier years", n("qualification_stock_bn"), skills)
    quote = total("equipment_fx_m")
    mode = (policy.get("technology_progress") or {}).get("procurement", "managed")
    if mode == "import_systems" and quote > pool - n("source_machines_bn") + 1e-7:
        raise ValueError("Task equipment lacks paid import invoices")
    local_share = n("source_machines_bn") / pool if pool and mode != "import_systems" else 0
    domestic = quote * local_share
    equal("equipment after local content", n("equipment_fx_bn"),
          quote - domestic * (1 - policy["sourcing"]["raw_share"] - policy["sourcing"]["advanced_share"]))
    controlled = min(domestic, max(0, general), skills / local["qualification_cost"]) if mode == "managed" else 0
    equal("qualified Iraqi purchase", n("local_module_bn"), controlled)
    share = controlled / quote if quote else 0
    equal("Iraqi award share", n("local_order_share"), share)
    spec = profile(policy["task_profile"])
    year = int(y["year"])
    for line in tasks:
        k = line["task"]
        lots = vintages.setdefault(k, {})
        active = fsum(v for last, v in lots.items() if last >= year)
        equal("Iraqi asset life", _number(line, "managed_h"), active)
        equal("Iraqi contract", _number(line, "managed_order_h"), share * _number(line, "orders_h"))
        lots[year + spec[k]["life"]] = _number(line, "managed_order_h")
        if active > _number(line, "installed_h") + 1e-5:
            raise ValueError("Managed capacity exceeds installed capacity")
    equal("fleet by task", total("managed_h") * 1000, n("managed_ai_h") + n("managed_robot_h"))
    fraction = total("managed_h") / total("installed_h") if total("installed_h") else 0
    equal("Iraqi fleet", n("managed_share"), fraction)
    scope = n("conventional_scope") + (1 - n("conventional_scope")) * fraction * local["scope_gain"]
    equal("eligible share", n("eligible_share"), scope)
    equal("eligible hours", n("task_eligible_h"), scope * n("task_work_h"))


def verify_schedules(folder, base, rows, months, matched, compact, expected):
    from itertools import groupby
    from .overview import WORK_FIELDS, SERVICE_FIELDS, detail
    from .life.publish import OPTIONS
    vintages = defaultdict(dict)

    def groups(file):
        for key, lines in groupby(_read(folder, file), key=lambda r: tuple(r[k] for k in base)):
            yield key, list(lines)

    seen = {}
    last = {}
    for (key, tasks), (other, services) in zip(
        groups("automation.csv"), groups("services.csv"), strict=True
    ):
        if key != other or key in seen:
            raise ValueError("Unmatched schedule")
        seen[key] = None
        path, case, year = key
        previous = rows[path, case, str(int(year) - 1)] if year != "2027" else None
        history = [months[(*key, str(m))] for m in range(1, 13)]
        verify_productivity(rows[key], history, tasks, services, previous, last.get(key[:2]))
        verify_development(rows[key], matched[key], history, tasks, services, previous,
                           OPTIONS[case]["policy"], vintages[key[:2]])
        last[key[:2]] = tasks
        for label, lines, fields in (
            ("tasks", tasks, WORK_FIELDS),
            ("services", services, SERVICE_FIELDS),
        ):
            if compact[label]["/".join(key)] != [detail(r, fields) for r in lines]:
                raise ValueError("Overview differs from " + label)
    _expected(seen, expected, "technology schedules")
    return len(seen)


def audit(folder):
    """Re-open the generated files. Detect missing cases as well as bad arithmetic."""
    from . import DESIGN, PLANS, FUTURES, possibilities
    from .life.catalogue import PATHS
    from .life import DEFAULT_CASE, default_terms
    from .life.publish import TESTS, FIELDS, OPTIONS, AUTOMATION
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
            original = rows[path, DEFAULT_CASE, year]
            for field in FIELDS:
                if r[field] is None and original[field] == "":
                    continue
                equal("dashboard " + field, r[field], float(original[field]))

    basket = DESIGN["annual_basket_usd_resident"]
    matched = _unique(_read(folder, "matched.csv"), base)
    months = _unique(_read(folder, "settlements.csv"), base + ("month",))
    _expected(months, product(PATHS, TESTS, years[1:], map(str, range(1, 13))), "settlement")
    _expected(matched, product(PATHS, TESTS, years[1:]), "matched programmes")
    from .overview import DOMESTIC, PROGRAMME, vector, volumes
    from .life.catalogue import DESIGN as life_design, settings

    plans = {(p, k): settings(p, changes=v[1]) for p in PATHS for k, v in TESTS.items()}

    items = life_design["householdTypes"]
    deliveries = _unique(_read(folder, "household_orders.csv"), base + ("category",))
    _expected(deliveries, product(PATHS, TESTS, years[1:], items), "household orders")

    page = (folder / "index.html").read_text(encoding="utf-8")
    compact = json.loads(
        page.split('<script id="totals" type="application/json">', 1)[1].split("</script>", 1)[0]
    )
    from . import parts
    for path in PATHS:
        for field, values in parts.read(folder, "overview-" + path).items():
            compact.setdefault(field, {}).update(values)
    from .life import care_terms, transition_terms, Policy
    from .life.publish import FEATURED

    featured = compact["cases"][FEATURED].copy()
    featured.pop("label")
    if compact.get("featured_case") != FEATURED or dict(population="fall1", **featured) != default_terms():
        raise ValueError("Reader and opening policy differ")
    care = compact["cases"]["careInvestment"].copy()
    care.pop("label")
    if dict(population="fall1", **care) != care_terms():
        raise ValueError("Reader and care investment plan differ")
    transition = compact["cases"]["basketFirst"].copy()
    transition.pop("label")
    if dict(population="fall1", **transition) != transition_terms():
        raise ValueError("Reader and transition plan differ")
    if compact.get("default_case") != DEFAULT_CASE:
        raise ValueError("Wrong opening economic case")
    opening_terms = compact["cases"][DEFAULT_CASE].copy()
    opening_terms.pop("label")
    if dict(population="fall1", **opening_terms) != default_terms():
        raise ValueError("Reader and national command use different opening terms")
    if compact["keys"] != DOMESTIC + PROGRAMME:
        raise ValueError("Overview columns changed")
    if compact["categories"] != items:
        raise ValueError("Overview household categories changed")
    learning = {}
    partnerships = {}
    family_sales = {}
    for (path, experiment, year), r in matched.items():
        if compact["paths"][path + "/" + experiment][int(year) - 2027] != vector(
            rows[path, experiment, year], r
        ):
            raise ValueError("Overview differs from published records")
        _living(r, basket)
        people = float(r["population"])
        equal(
            "matched population", people, float(rows[path, experiment, year]["residents_m"]) * 1e6
        )
        history = [months[path, experiment, year, str(i)] for i in range(1, 13)]
        categories = [deliveries[path, experiment, year, k] for k in items]
        if compact["orders"]["/".join((path, experiment, year))] != [
            volumes(v) for v in categories
        ]:
            raise ValueError("Overview differs from household orders")
        if year == "2027":
            mix = [v / 100 for v in life_design["shares"]["household_start"]]
        else:
            mix = [
                float(deliveries[path, experiment, str(int(year) - 1), k]["next_supply_share"])
                for k in items
            ]
        policy = OPTIONS.get(experiment, {}).get("policy", {})
        family = policy.get("family_orders") is not None
        verify_deliveries(categories, history, mix, rows[path, experiment, year], family=family,
                          adapt=policy.get("family_tooling", False),
                          policy=Policy(**policy) if policy.get("basket_first") else None)
        if family:
            family_sales[path, experiment] = verify_family(
                history, people, policy["family_orders"], policy.get("family_return", 0),
                family_sales.get((path, experiment), (0, 0)),
            )
        verify_allocation(
            rows[path, experiment, year],
            r,
            plans[path, experiment],
            OPTIONS.get(experiment, {}).get("policy", {}),
            history,
        )
        if policy.get("prosperity"):
            partnerships[path, experiment] = verify_prosperity(
                rows[path, experiment, year],
                history,
                policy["prosperity"],
                *partnerships.get((path, experiment), (0, 0)),
                retained_payout=policy.get("retained_payout", 0),
                previous=rows.get((path, experiment, str(int(year) - 1))),
            )
        sourcing = policy.get("sourcing")
        if sourcing:
            learning[path, experiment] = verify_sourcing(
                rows[path, experiment, year],
                history,
                sourcing,
                *learning.get((path, experiment), (0, 0)),
            )
        if policy.get("competition"):
            verify_domestic_invoices(rows[path, experiment, year], history, policy["competition"], sourcing)
        verify_external(
            rows[path, experiment, year],
            history,
            OPTIONS.get(experiment, {}).get("policy", {}).get("industry"),
            {i: rows[path, experiment, str(i)] for i in range(2027, int(year))},
            outward=policy.get("outward"),
        )
        previous = matched.get((path, experiment, str(int(year) - 1)), {})
        opening = rows[path, experiment, str(int(year) - 1)]
        verify_settlement(
            rows[path, experiment, year],
            r,
            history,
            float(opening["closing_fx_bn"]) * 1000,
            float(previous.get("oil_due_m", 0)),
            float(previous.get("guarantee_arrears_m", 0)),
            float(previous.get("issue_stock_m", 0)),
            float(previous.get("tracked_saved_m", 0)),
            float(previous.get("retail_index", 1)),
        )
        equal(
            "owner return brought forward",
            float(opening.get("owner_due_bn") or 0) * 1000,
            float(history[0]["lease_m"]) + float(history[0]["common_dividend_m"]),
        )
        for last, current in zip(history, history[1:]):
            equal(
                "owner payment",
                float(last["owner_due_m"]),
                float(current["lease_m"]) + float(current["common_dividend_m"]),
            )
        equal("ages", people, sum(float(r[k]) for k in ("children", "working_age", "older")))
        target, paid = float(r["service_target_m"]), float(r["service_paid_m"])
        equal("funding", float(r["service_funded"]), min(paid / target, 1))
        equal("unfunded", float(r["service_unfunded_m"]), max(0, target - paid))

    schedules = verify_schedules(
        folder, base, rows, months, matched, compact, product(PATHS, AUTOMATION, years[1:])
    )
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
    from .life.handover_report import FILES, verify as verify_handover

    transition_counts = verify_handover(folder)
    manifest = json.loads((folder / "checksums.json").read_bytes())
    for file in (
        *FILES,
        "parts/programmes.js",
        *(f"parts/overview-{path}.js" for path in PATHS),
        *(f"parts/detail-{path}-{test}.js" for path in PATHS for test in TESTS),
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
        "automation.csv",
        "services.csv",
        "national.json",
    ):
        if sha256((folder / file).read_bytes()).hexdigest() != manifest[file]:
            raise ValueError(f"Digest mismatch for {file}")
    return dict(
        domestic_years=len(rows),
        price_views=len(views),
        programme_years=len(expected),
        infeasible_cases=len(failed),
        technology_years=schedules,
        matched_years=len(matched),
        settled_months=len(months),
        **transition_counts,
        household_orders=len(deliveries),
        venture_seasons=len(seasons),
        orders=len(orders),
        physical_years=len(physical),
        dashboard_years=len(cases) * len(years),
    )


def verify_receipts(months):
    """Reconcile the short advance within the bank and Treasury accounts."""
    previous = 0
    prior_debt = prior_bank = None
    for m in months:
        draw = m["receipt_draw_m"]
        paid = m["receipt_repaid_m"]
        equal("receipt repayment", paid, previous)
        if min(draw, m["oil_due_m"] - draw, m["oil_m"] - paid,
               m["principal_m"] - paid, m["gross_borrowing_m"] - draw,
               m["bank_cash_m"], m["debt_m"] - draw) < -1e-6:
            raise ValueError("Unbacked remittance advance")
        opening = m["debt_m"] + m["principal_m"] - m["gross_borrowing_m"]
        if prior_debt is not None:
            equal("receipt opening debt", opening, prior_debt)
            equal("receipt opening bank", m["bank_open_m"], prior_bank)
        if draw > 1e-6 and m["contingency_m"] > 1e-6:
            raise ValueError("Unnecessary remittance advance")
        equal("receipt interest", m["receipt_interest_m"], paid*m["treasury_rate"]/12)
        equal("receipt bank balance", m["bank_cash_m"],
              m["bank_open_m"] + m["bank_funding_m"] + m["repaid_credit_m"] - m["bank_loss_m"]
              - m["new_credit_m"] - m["gross_borrowing_m"] + m["principal_m"])
        prior_debt, prior_bank = m["debt_m"], m["bank_cash_m"]
        equal("Treasury debt change", m["debt_m"] - opening,
              m["financing_m"] + m["opening_arrears_m"] - m["arrears_m"]
              + m["contingency_m"] - m["opening_contingency_m"])
        equal("bank funding", m["bank_residual"], 0)
        previous = draw


def verify_settlement(y, annual, months, fx, payable, unpaid, stock=0.0, saved=0, price=1):
    """Independent reconstruction from the monthly records, in memory or from CSV."""
    if [int(m["month"]) for m in months] != list(range(1, 13)):
        raise ValueError("Incomplete settlement")
    first_price = price
    for m in months:

        def n(k):
            return _number(m, k)

        equal(
            "monthly household inputs",
            n("household_order_m"),
            n("household_imports_m")
            + n("household_unmet_m")
            + n("local_order_m")
            + float(m.get("local_use_saving_m", 0))
            + float(m.get("source_household_saving_m", 0)),
        )
        equal("unit saving", n("food_cost_gain_m"), n("automated_m") * 0.10)
        if (
            min(
                n("offered_jobs") - n("accepted_jobs"),
                n("accepted_jobs") - n("paid_jobs"),
                n("paid_jobs"),
                n("food_capacity_m") - n("automated_m"),
                n("food_orders_m") - n("automated_m"),
                n("food_cost_gain_m") - n("food_rebate_m"),
                n("food_rebate_m"),
                n("free_operating_m") - n("eligible_margin_m"),
                n("eligible_margin_m") - n("owner_due_m"),
                n("household_unmet_m"),
                n("local_order_m"),
                n("owner_due_m"),
            )
            < -1e-6
        ):
            raise ValueError("Overcommitted labour, domestic input or owner return")
        if not n("private_earnings_m") + n("salary_m") and n("paid_jobs"):
            raise ValueError("Paid employment without payroll")
        equal("opening reserves", n("opening_fx_m"), fx)
        fx += (
            n("exports_m")
            - n("imports_m")
            - n("foreign_returns_m")
            + float(m.get("net_financing_m", 0))
            + float(m.get("outward_income_m", 0)) + float(m.get("personal_conversion_m", 0))
        )
        equal("foreign balance", n("reserves_m"), fx)
        equal(
            "oil allocation",
            n("crude_m"),
            n("oil_cost_m") + n("oil_allocated_m") + n("oil_retained_m"),
        )
        equal("oil costs", n("oil_cost_m"), n("crude_m") * 0.08)
        payable += n("oil_allocated_m") - n("oil_m")
        equal("oil payable", n("oil_due_m"), payable)
        equal("collected revenue", n("revenue_m"), n("oil_m") + n("tax_m") + n("lease_m"))
        equal("opening IQD liability", n("issue_open_m"), stock)
        created, retired = n("issued_m"), n("retired_m")
        mode = n("production_mode")
        if mode not in (0, 1):
            raise ValueError("Unknown currency rule")
        claim = n("claim_issue_m")
        family = n("family_issue_m")
        further = n("further_issue_m")
        equal("supplementary deliveries", further, claim + family)
        equal("issue components", created, n("current_issue_m") + further)
        equal("additional tax", n("family_sales_tax_m"), further * n("sales_tax_rate"))
        if min(n("current_issue_m"), claim, family, unpaid - claim,
               n("family_orders_m") - family) < -1e-6:
            raise ValueError("Invalid family issue or old claim")
        if family > 1e-7 and max(unpaid - claim, n("physical_gap_m")) > 1e-7:
            raise ValueError("Optional purchases before current or overdue baskets")
        if mode and (n("treasury_credit_m") or n("guarantee_catchup_m") != claim):
            raise ValueError("Mixed Treasury and production credit")
        ordinary_bills = (
            n("obligations_m")
            - n("public_retired_m")
            - n("treasury_credit_m")
            - n("guarantee_catchup_m") + claim
        )
        room = max(0, n("revenue_m") - ordinary_bills - n("opening_arrears_m")
                   - float(m.get("receipt_repaid_m", 0)))
        equal("surplus for retirement", n("retirement_room_m"), room)
        equal("opening tracked savings", saved, n("tracked_open_m"))
        equal("opening retail price", price, n("retail_price"))
        # The task plan has already removed plant with missing shifts. Check
        # payroll against accepted work only, without rationing it twice.
        staff = n("accepted_jobs") if float(m.get("labour_dispatch", 0)) else n("offered_jobs")
        equal(
            "staff capacity",
            n("staff_capacity"),
            min(1, n("paid_jobs") / staff) if staff else 0,
        )
        if n("responsive") not in (0, 1) or not 0 <= n("ready_fraction") <= 1:
            raise ValueError("Invalid monetary rule or supply")
        local_share = (
            n("ordinary_local_m") / (n("private_use_m") - n("additional_local_m"))
            if n("private_use_m") > n("additional_local_m") + 1e-9
            else 0
        )
        equal("eligible receipts", n("local_return_m"), n("tracked_spent_m") * min(1, local_share))
        equal("public retirement", n("public_retired_m"), min(max(0, stock - saved), room) * mode)
        equal(
            "supplier redemption",
            n("merchant_retired_m"),
            n("local_return_m") * (1 - n("sales_tax_rate")) * n("return_share"),
        )
        equal("retirement sources", retired, n("public_retired_m") + n("merchant_retired_m")
              + n("family_retired_m"))
        if not 0 <= n("family_return") <= 1 or n("family_retained_m") < 0:
            raise ValueError("Invalid family supplier return")
        settled = n("family_retired_m") + float(m.get("wallet_due_m", 0))
        if "wallet_due_m" in m:
            equal("supplier cash recirculated", n("wallet_due_m"),
                  min(settled, family * (1 - n("sales_tax_rate")) * n("family_return")) * n("wallet_share"))
        equal("family supplier redemption", settled,
              min(max(0, stock - saved - n("public_retired_m") - n("tracked_wages_m")),
                  n("family_retained_m"), further * (1 - n("sales_tax_rate")) * n("family_return")))
        outside = max(0, stock - saved - n("public_retired_m"))
        equal(
            "old issue used on payroll",
            n("tracked_wages_m"),
            min(outside, n("private_earnings_m") * n("payroll_share")) * n("responsive"),
        )
        saved += n("tracked_wages_m") - n("tracked_spent_m")
        equal("closing tracked savings", saved, n("tracked_saved_m"))
        housing_issue = float(m.get("interim_issue_m", 0))
        equal("liability holders", stock + created + housing_issue - retired, saved + n("outside_stock_m"))
        equal("nominal purchases", n("actual_purchases_m"), n("private_use_m") * price)
        if (
            min(
                saved,
                n("outside_stock_m"),
                n("savings_m") - saved,
                n("tracked_spent_m"),
                n("local_return_m"),
                n("tracked_spent_m") - n("local_return_m"),
                n("actual_purchases_m") - created - n("tracked_spent_m"),
            )
            < -1e-6
        ):
            raise ValueError("Unfunded circulation")
        equal(
            "ordinary deliveries",
            n("ordinary_filled_m"),
            n("private_use_m") - n("additional_local_m") + n("food_rebate_m"),
        )
        equal(
            "order rationing",
            n("rationed_share"),
            max(0, 1 - n("ordinary_filled_m") / n("ordinary_orders_m"))
            if n("ordinary_orders_m")
            else 0,
        )
        equal(
            "capacity utilisation",
            n("capacity_use"),
            1 - n("idle_m") / max(1e-9, n("domestic_capacity_m")),
        )
        if n("responsive"):
            pressure = n("capacity_use") - n("normal_use") + n("rationed_share")
            movement = n("price_response") * pressure - n("price_reversion") * log(price)
            if float(m.get("feedback") or 0):
                price *= exp(movement)
            else:
                price = max(1, price * exp(max(-0.04, min(0.04, movement))))
            if (
                n("ready_fraction")
                > min(n("staff_capacity"), n("input_capacity"), n("maintained_capacity")) + 1e-8
            ):
                raise ValueError("Unqualified supply")
        equal("next price", price, n("next_retail_price"))
        extra = n("sales_investment_m")
        kit = n("machinery_share")
        rate = n("investment_rate")
        if not (0 < kit < 1 and 0 <= rate <= 1):
            raise ValueError("Invalid capital terms")
        equal("machinery on new sales", n("sales_machinery_m"), extra * kit)
        if (
            min(
                extra,
                n("other_investment_m") - extra,
                n("venture_reallocated_m"),
                n("venture_running_m")
                + n("venture_capital_m")
                - (1 - kit) * n("venture_reallocated_m"),
                n("capital_imports_m")
                + float(m.get("local_capital_saving_m", 0))
                + float(m.get("source_machine_saving_m", 0))
                - extra * kit,
                rate * n("additional_local_m") / (1 - rate * (1 - kit)) - extra,
            )
            < -1e-6
        ):
            raise ValueError("Unfunded investment from resident sales")
        equal(
            "ready supply",
            n("ready_local_m"),
            mode
            * n("ready_fraction")
            * (
                n("idle_m")
                + float(m.get("source_saved_m", 0))
                + float(m.get("source_extra_capital_m", 0)) * (1 - kit)
                + float(m.get("city_suppliers_m", 0))
                + float(m.get("partnership_local_m", 0))
                - float(m.get("partnership_displaced_m", 0)) * (1 - kit)
                + n("venture_running_m")
                + n("venture_capital_m")
                + n("additional_local_m")
                + (extra - n("venture_reallocated_m")) * (1 - kit)
            ),
        )
        equal("credit sources", n("guarantee_m"), n("current_issue_m") + n("treasury_credit_m"))
        equal("single delivery", created, n("additional_local_m") * n("retail_price"))
        equal("local sales", n("home_delivered_m"), n("ordinary_local_m") + n("additional_local_m"))
        orders = mode * n("guarantee_due_m")
        equal("delivered orders", orders, n("current_issue_m") + n("physical_gap_m"))
        equal("unmet volume", n("physical_gap_m"), n("real_shortage_m") * n("retail_price"))
        if (
            min(
                created,
                retired,
                n("treasury_credit_m"),
                n("ordinary_local_m"),
                n("opening_wallet_m") - n("savings_orders_m"),
                n("savings_orders_m") - n("savings_spent_m"),
                n("savings_spent_m"),
                n("actual_purchases_m") - created - n("savings_spent_m"),
                n("retirement_room_m"),
                n("physical_gap_m"),
                n("ready_local_m") - n("additional_local_m"),
                n("private_use_m") - n("home_delivered_m"),
                n("idle_m")
                + float(m.get("source_saved_m", 0))
                + float(m.get("source_extra_capital_m", 0)) * (1 - kit)
                + float(m.get("city_suppliers_m", 0))
                + float(m.get("partnership_local_m", 0))
                - float(m.get("partnership_displaced_m", 0)) * (1 - kit)
                + n("venture_running_m")
                + n("venture_capital_m")
                + n("additional_local_m")
                + (extra - n("venture_reallocated_m")) * (1 - kit)
                - n("ready_local_m"),
            )
            < -1e-6
        ):
            raise ValueError("Invalid IQD coverage")
        stock += created + housing_issue - retired
        equal("closing IQD liability", n("issue_stock_m"), stock)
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
            + float(m.get("city_suppliers_m", 0))
            + float(m.get("source_export_saving_m", 0))
            + float(m.get("source_household_saving_m", 0))
            - float(m.get("city_builders_m", 0))
            + n("venture_running_m")
            + n("home_delivered_m")
            + n("public_use_m") - float(m.get("interim_use_m", 0))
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

    equal("months short of basic provision", _number(y, "basket_short_months"),
          sum(_number(m, "guarantee_gap_m") > 1e-7 for m in months))
    equal("ordinary wallet demand", _number(y, "wallet_orders_bn"), total("ordinary_orders_m") / 1000)
    equal("unfilled wallet orders", _number(y, "wallet_unfilled_bn"),
          (total("ordinary_orders_m") - total("ordinary_filled_m")) / 1000)
    for field, key in (("fallback_orders_bn", "basket_fallback_m"),
                       ("payroll_netted_bn", "payroll_netted_m")):
        equal(field, _number(y, field), sum(float(m.get(key, 0)) for m in months) / 1000)
    for field, key in (
        ("common_dividend_bn", "common_dividend_m"),
        ("lease_bn", "lease_m"),
        ("owner_accrual_bn", "owner_due_m"),
        ("food_rebate_bn", "food_rebate_m"),
        ("local_order_bn", "local_order_m"),
        ("household_unmet_bn", "household_unmet_m"),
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
        ("sales_investment_bn", "sales_investment_m"),
        ("sales_machinery_bn", "sales_machinery_m"),
        ("issued_bn", "issued_m"),
        ("real_issue_bn", "additional_local_m"),
        ("nominal_purchases_bn", "actual_purchases_m"),
        ("retired_bn", "retired_m"),
        ("guarantee_bn", "guarantee_m"),
        ("living_gap_bn", "living_gap_m"),
    ):
        equal(field, _number(y, field), total(key) / 1000)
    equal("paid jobs", _number(annual, "employment"), total("paid_jobs") / 12)
    equal("payroll", _number(annual, "payroll_m"), total("private_earnings_m") + total("salary_m"))
    equal("gross sales", _number(y, "exports_bn") + _number(y, "oil_bn"), total("exports_m") / 1000)
    equal("closing foreign balance", _number(y, "closing_fx_bn"), fx / 1000)
    for field, key in (
        ("oil_receipts_m", "oil_m"),
        ("revenue", "revenue_m"),
        ("exports", "exports_m"),
        ("fx", "imports_m"),
        ("denied_m", "denied_m"),
        ("investment_m", "investment_m"),
        ("sales_investment_m", "sales_investment_m"),
        ("sales_machinery_m", "sales_machinery_m"),
        ("va", "goods_and_services_va_m"),
        ("issued_m", "issued_m"),
        ("family_issue_m", "family_issue_m"),
        ("family_orders_m", "family_orders_m"),
        ("family_retired_m", "family_retired_m"),
        ("claim_issue_m", "claim_issue_m"),
        ("guarantee_catchup_m", "guarantee_catchup_m"),
        ("tracked_spent_m", "tracked_spent_m"),
        ("tracked_wages_m", "tracked_wages_m"),
        ("merchant_retired_m", "merchant_retired_m"),
        ("public_retired_m", "public_retired_m"),
        ("savings_orders_m", "savings_orders_m"),
        ("savings_spent_m", "savings_spent_m"),
        ("retired_m", "retired_m"),
        ("physical_gap_m", "physical_gap_m"),
        ("real_shortage_m", "real_shortage_m"),
        ("treasury_credit_m", "treasury_credit_m"),
        ("guarantee_paid_m", "guarantee_m"),
        ("guarantee_due_m", "guarantee_due_m"),
        ("living_gap_m", "living_gap_m"),
    ):
        equal(field, _number(annual, field), total(key))
    equal("issuer stock", _number(annual, "issue_stock_m"), stock)
    equal("average readiness", _number(annual, "ready_fraction"), total("ready_fraction") / 12)
    equal("retail price", _number(annual, "retail_index"), price)
    equal("annual inflation", _number(annual, "inflation"), price / first_price - 1)
    equal("annual savings", _number(annual, "tracked_saved_m"), saved)
    equal("annual outside", _number(annual, "outside_stock_m"), stock - saved)
    equal(
        "real monthly payment",
        _number(annual, "real_credit_iqd"),
        sum(_number(r, "guarantee_m") / _number(r, "retail_price") for r in months)
        * 1.3e9
        / (12 * _number(annual, "population")),
    )
    scale = 1.3e9 / (12 * _number(annual, "population"))
    equal("family payment", _number(annual, "family_iqd"), total("family_issue_m") * scale)
    equal("real family payment", _number(annual, "real_family_iqd"),
          sum(_number(r, "family_issue_m") / _number(r, "retail_price") for r in months) * scale)
    equal("domestic issuer stock", _number(y, "issue_stock_bn"), stock / 1000)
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


def verify_accommodation(years, months, annual, ledger, rate):
    """Reconcile each occupied month to a need, receipt, public use and dated repair."""
    from math import fsum

    from .life.accommodation import mutual_room

    for i, (y, assets, _, uses, *_) in enumerate(years[1:]):
        span = months[12*i:12*i+12]
        before = years[i][0]
        ready = round(assets["repairs"]["ready"])
        if ledger.documented and ledger.repairs.get(y["year"], 0) > ready:
            raise ValueError("more distinct repair releases than completions")
        for month, m in enumerate(span, 1):
            date = y["year"], month
            if (m["year"], m["month"]) != date or m["interim_documented"] != ledger.documented:
                raise ValueError("interim placement calendar or evidence mode")
            need = round((before if month < 12 else y)["remaining_gap"])
            if month == 12 and assets["homes"].get("after_december_service"):
                # Awards that cleared at the year-end close cannot cancel a
                # December stay already delivered to the same household.
                need = round(max(0, y["households_m"]*1e6 - y["adequate_homes_stock"]
                                 + assets["homes"]["after_december_service"]))
            if ledger.documented:
                source = ledger.book.get(date, {})
                leases, temporary, repairs, iqd = (source.get(k, 0) for k in ("lease", "temporary", "repair", "iqd"))
            else:
                quote = ledger.rule
                repairs = min(need, round(ready * month / 12)) if quote["phased_repairs"] and month < 12 else 0
                leases = min(need-repairs, quote["places"]) if quote["places"] is not None else need-repairs
                temporary = 0
                iqd = leases * quote["rent_iqd"] * m["retail_price"]
            equal("housing claim", m["interim_gap"], need)
            equal("leased homes", m["interim_leases"], leases)
            equal("temporary accommodation", m["temporary_stays"], temporary)
            equal("early handovers", m["early_repairs"], repairs)
            equal("unserved households", m["interim_unmet"], need - leases - repairs - temporary)
            if m["interim_unmet"] < 0 or repairs > ready or (month == 12 and repairs):
                raise ValueError("overlapping accommodation")
            equal("occupancy receipts", m["interim_iqd"], iqd)
            equal("provider IQD", m["interim_paid_m"], iqd / (rate * 1e6))
            reused = min(m["interim_paid_m"], mutual_room(m)) if ledger.rule.get("mutual") else 0
            equal("housing mutual", m["interim_reused_m"], reused)
            equal("interim issue", m["interim_issue_m"], m["interim_paid_m"] - reused)
            equal("real housing service", m["interim_use_m"] * m["retail_price"], m["interim_paid_m"])
            equal("combined issuance", m["total_issue_m"], m["issued_m"] + m["interim_issue_m"])
        for k in ("interim_issue", "interim_paid", "interim_reused", "total_issue", "interim_use"):
            amount = fsum(m[k + "_m"] for m in span)
            equal("annual accommodation", y[k + "_bn"], amount / 1000)
            if k != "interim_use":
                equal("programme issue", annual[i][k + "_m"], amount)
        lines = [u for u in uses if u["payer"] == "public" and u["category"] == "Interim accommodation"]
        if len(lines) != 1:
            raise ValueError("missing or repeated accommodation service")
        equal("interim public delivery", lines[0]["use_bn"], y["interim_use_bn"])
        equal("public purchases", fsum(u["use_bn"] for u in uses if u["payer"] == "public"), y["public_bn"])


def verify_pipeline(years, rule, rate, cement=None):
    """Reconstruct project invoices independently of the national starts queue."""
    from math import fsum

    ordered = sorted(rule["projects"], key=lambda r: (r["handover"], r["balance_usd"], r["project"]))
    remaining = {r["project"]: r["units"]-r["in_stock"]-r["available"] for r in ordered}
    total = sum(remaining.values())
    due = defaultdict(float)
    for r in ordered:
        if not r["balance_usd"]:
            due[r["handover"]] += remaining.pop(r["project"])
    closed = 0
    for y, assets, *_ in years[1:]:
        year = y["year"]
        row = assets["homes"]
        eligible = [r for r in ordered if r["balance_usd"] and r["first"] <= year]
        tender = fsum(remaining[r["project"]]*r["balance_usd"] for r in eligible) / 1e9
        equal("opening project invoices", y["finishing_bid_bn"], tender)
        paid = row["finishing_bn"]
        equal("finishing paid", y["finishing_bn"], paid)
        if paid < 0 or paid > tender + 1e-7:
            raise ValueError("unfunded completion or repeat invoice")
        finish_bid = y["cement_finishing_bid_bn"] if cement else paid
        starts = y["cement_homes_bid_bn"] if cement else row["starts"]
        repairs = y["cement_repairs_bid_bn"] if cement else assets["repairs"]["investment_bn"]
        later_repair = repairs if cement else assets["repairs"]["starts"]
        if finish_bid < tender - 1e-7 and (starts > 1e-6 or (rule["finish_first"] and later_repair > 1e-6)):
            raise ValueError("skipped opening construction award")
        if not rule["finish_first"] and finish_bid > 1e-7:
            equal("earlier repair award", repairs, y["repair_bid_bn"])
        if cement:
            for label, budget in (("finishing_request", finish_bid), ("finishing", paid)):
                cash = budget*1e9
                units = 0
                for r in eligible:
                    bill = min(cash, remaining[r["project"]]*r["balance_usd"])
                    units += bill/r["balance_usd"]
                    cash -= bill
                equal("cement for existing projects", y["cement_"+label+"_t"], units*cement["finishing_t"])
        equal("finishing invoice split", y["finishing_local_iqd_bn"]/rate + y["finishing_fx_bn"], paid)
        equal("finishing imports", y["finishing_fx_bn"],
              paid*y["housing_fx_bn"]/y["housing_paid_bn"] if y["housing_paid_bn"] else 0)
        prior = due[year]
        cash = paid*1e9
        for r in eligible:
            name = r["project"]
            spend = min(cash, remaining[name]*r["balance_usd"])
            units = spend/r["balance_usd"]
            remaining[name] -= units
            cash -= spend
            due[max(year, r["handover"])] += units
        equal("carried handovers", row["pipeline_ready"], due[year])
        equal("handover at close", row["after_december_service"], due[year] - prior)
        equal("unfinished work", row["pipeline_unfunded"], fsum(remaining.values()))
        closed += due[year]
        equal("opening project conservation", total, closed + row["pipeline_unfunded"] + row["pipeline_waiting"])


def verify_housing(years, months, policy, settings, rate):
    """Rebuild housing stock, paid vintages and the reserve from closed national records."""
    from math import fsum
    from .life.catalogue import OPEN, WORKS
    from .life.fx_continuity import update

    plan = policy.housing_plan
    if plan and "pipeline" in plan:
        verify_pipeline(years, plan["pipeline"], rate, plan.get("cement"))
    specs = {w["id"]: w for w in WORKS if w["id"] in ("homes", "repairs")}
    queue = defaultdict(float)
    stock = years[0][0]["adequate_homes_stock"]
    available = min(settings.recover, settings.gap) * 1e6
    if plan and "pipeline" in plan:
        from .life.catalogue import HH
        added = sum(r["available"] for r in plan["pipeline"]["projects"])
        equal("additional opening homes", stock, (OPEN.pop / HH - settings.gap)*1e6 + added)
        available = min(available, max(0, settings.gap*1e6 - added))
    estimate = 0
    kilns = defaultdict(float)
    for i, (y, assets, *_) in enumerate(years[1:], 1):
        year = OPEN.year + i
        span = months[(i-1)*12:i*12]
        if policy.continuity_rule == "construction":
            prior = years[i-1][0]
            if i > 1:
                actual = prior["use_imports_bn"] + prior["essential_gap_bn"]
                lag = specs["homes"]["lag"] + settings.delay
                estimate = actual if i == 2 else ((lag-1) * estimate + actual) / lag
            equal("import estimate from closed orders", y["order_estimate_bn"], estimate)
            targets = update("phaseout", i, dict(prior, use_imports_bn=estimate, essential_gap_bn=0),
                             hold=settings.hold, kit=settings.kit/100, oil=y["oil_bn"], legacy=y["legacy_bn"])
            for m, target in zip(span, targets, strict=True):
                equal("construction reserve", m["continuity_target_m"], target)
        if not plan:
            continue
        coverage = min(1, y["renewal_paid_bn"]/y["upkeep_bn"]) if y["upkeep_bn"] else 1
        retired = stock * (settings.retire/100 + (1-coverage)*.01)
        equal("housing retired", y["retired_homes"], retired)
        available += retired * plan["recovery"]
        stock -= retired
        for k, w in specs.items():
            row = assets[k]
            lag = w["lag"] + settings.delay
            cost = settings.price * 1000 if k == "homes" else w["cost"]
            price = cost * (1 - settings.learning/100 * min(1, settings.robot/12)) ** (i-1)
            offer = plan["offer"]
            if k == "homes" and offer and year >= offer["first"]:
                lag = offer["years"] + settings.delay
                price = offer["unit_usd"] * (1-offer["annual_saving"]) ** (year-offer["first"])
            equal("serviced price", row["price_usd"], price)
            equal("housing delivery year", row["due_year"], year+lag)
            paid = row["investment_bn"]
            if k == "homes" and "pipeline" in plan:
                paid -= row["finishing_bn"]
                queue[k, year] += row["pipeline_ready"]
            if paid < 0 or paid > y["home_bid_bn" if k == "homes" else "repair_bid_bn"] + 1e-7:
                raise ValueError("housing outside tender")
            equal("funded housing starts", row["starts"]*price/1e9, paid)
            queue[k, year+lag] += row["starts"]
            equal("housing ready", row["ready"], queue[k, year])
            stock += queue[k, year]
        available -= assets["repairs"]["starts"]
        if available < -1e-6:
            raise ValueError("restoration exceeds uncommitted repairable stock")
        equal("commissioned homes", stock, y["adequate_homes_stock"])
        equal("housing gap", max(0, y["households_m"]*1e6 - stock), y["remaining_gap"])
        cost = fsum(assets[k]["investment_bn"] for k in specs)
        equal("housing paid once", cost, y["housing_paid_bn"])
        if cost > y["network_paid_bn"] + 1e-7:
            raise ValueError("housing exceeds funded network")
        capital = fsum(m["other_investment_m"] for m in span)/1000 - y["task_capital_bn"] - y["grid_capital_bn"]
        fx = fsum(m["other_investment_m"]*m["machinery_share"] - m.get("source_machine_saving_m", 0)
                  - m.get("local_capital_saving_m", 0) for m in span)/1000 - y["task_grid_imports_bn"]
        equal("housing allocated imports", y["housing_fx_bn"], cost * fx / capital if capital > 0 else 0)
        equal("housing two currencies", y["housing_local_iqd_bn"]/rate + y["housing_fx_bn"], cost)
        if "cement" in plan:
            verify_cement(y, assets, plan, kilns, rate, fx/capital if capital > 0 else 0)


def verify_cement(y, assets, plan, kilns, rate, fx_share):
    """Rebuild matching, plant vintages and both currencies from paid works."""
    from math import fsum
    from .life.catalogue import OPEN, N
    from .life.housing_cement import PLANT, CIVIL

    rule, year = plan["cement"], y["year"]
    supply = rule["net_mt"]*1e6
    live = fsum(v for k, v in kilns.items() if k <= year < k+PLANT["life"])
    future = fsum(v for k, v in kilns.items() if k > year)
    operating = y["utilisation_limit"] if rule["supply"] == "utilities" else 1
    available = (supply+live)*operating
    equal("cement availability", y["cement_uptime"], operating)
    equal("cement plant in service", y["cement_live_t"], live)
    equal("cement ordered", y["cement_pending_t"], future)
    equal("cement usable", y["cement_available_t"], available)
    sequence = ["repairs", "homes"]
    if "pipeline" in plan:
        sequence.insert(0 if plan["pipeline"]["finish_first"] else 1, "finishing")
    requested = used = bids = 0
    for key in sequence:
        bid = y["cement_" + key + "_bid_bn"]
        need = y["cement_" + key + "_request_t"]
        sent = y["cement_" + key + "_t"]
        if key != "finishing":
            asset = assets[key]
            equal("cement for bid", need, bid*1e9/asset["price_usd"]*rule[key+"_t"])
            equal("cement in housing", sent, asset["starts"]*rule[key+"_t"])
            actual = asset["starts"]*asset["price_usd"]/1e9
            quote = y["repair_bid_bn" if key == "repairs" else "home_bid_bn"]
        else:
            actual = y["finishing_bn"]
            quote = y["finishing_bid_bn"]
        if not 0 <= actual <= bid+1e-7 or bid > quote+1e-7 or min(need, sent) < 0:
            raise ValueError("cement order outside paid works")
        if not rule[key+"_t"]:
            equal("no cement required", bid, actual)
        equal("cement priority", sent, min(need, max(0, available-used)))
        requested += need
        used += sent
        bids += bid
    released = max(0, bids-y["housing_paid_bn"])
    equal("cement needed", y["cement_demand_t"], requested)
    equal("cement short", y["cement_gap_t"], max(0, requested-used))
    equal("cement used", y["cement_used_t"], used)
    existing = min(used, supply*operating)
    equal("existing producers", y["cement_existing_t"], existing)
    equal("additional production", y["cement_new_t"], used-existing)
    equal("orders displaced", y["cement_displaced_bn"], released)
    cost = PLANT["capital_bn"]*1e9/(PLANT["yield_fraction"]*PLANT["capacity"])
    due = year+PLANT["lead"]
    need = max(0, requested-supply-live-future) if rule["expand"] and due <= OPEN.year+N else 0
    added = min(need, released*1e9/cost)
    paid = added*cost/1e9
    row = assets["cement_works"]
    equal("cement installation price", row["price_usd"], cost)
    equal("cement capacity delivered", row["cumulative"], fsum(v for k, v in kilns.items() if k <= year))
    equal("cement starts", row["starts"], added)
    equal("cement additional capacity", y["cement_added_t"], added)
    equal("cement commissioning", row["due_year"], due)
    equal("cement scheduled", y["cement_due"], due)
    equal("cement commissioned", row["ready"], kilns[year])
    equal("cement operating", row["operational"], live)
    equal("cement funded", row["investment_bn"], paid)
    equal("cement works", y["cement_works_bn"], paid)
    equal("cement civil", row["civil_bn"], paid*CIVIL)
    equal("cement imported equipment", y["cement_capital_fx_bn"], paid*fx_share)
    equal("cement local equipment", y["cement_capital_local_iqd_bn"], paid*(1-fx_share)*rate)
    lots = (used-existing)/PLANT["yield_fraction"]/1e9
    equal("imported cement inputs", y["cement_parts_fx_bn"], lots*PLANT["imported"])
    equal("domestic inputs", y["cement_running_local_iqd_bn"], lots*(PLANT["local"]+PLANT["repair"])*rate)
    if (paid+y["housing_paid_bn"] > y["network_paid_bn"]+1e-7
            or y["cement_parts_fx_bn"] > y["housing_fx_bn"]+1e-7
            or y["cement_running_local_iqd_bn"] > y["housing_local_iqd_bn"]+1e-6):
        raise ValueError("cement outside the funded construction package")
    kilns[due] += added


def verify_rescheduling(y, months, share, technology, bids=None):
    """Check the off-peak balance after service, workshop and construction dispatch."""
    from math import fsum

    window = technology["offpeak_gwh_y"] / 12
    uptime = _number(y, "utilisation_limit")
    equal("base plant uptime", uptime,
          fsum(min(m["initial_served_gwh"] / m["initial_load_gwh"], m["process_water_ratio"])
               for m in months) / 12)
    for i, m in enumerate(months):
        moved = m["shifted_gwh"]
        load = m["initial_load_gwh"]
        served = m["initial_served_gwh"]
        surplus = m["initial_curtailment_gwh"]
        later = m["load_gwh"] - load - m["task_surplus_gwh"]
        equal("off-peak window", m["flexible_window_gwh"], window)
        usable = min(max(0, window - m["charge_gwh"] - m["task_surplus_gwh"]), max(0, surplus))
        offer = usable * share if bids is None else min(usable, bids[i])
        equal("flexible offer", m["flexible_offer_gwh"], offer)
        # Undo later reservations at their full draw, including the part
        # supplied by existing generation rather than curtailed energy.
        downstream = fsum(m.get(k, 0) for k in ("task_build_gwh", "shop_power_gwh", "care_grid_gwh", "city_gwh"))
        prior = m["reserved_gwh"] - downstream - moved - m["task_gwh"]
        equal("uncommitted before shift", m["flexible_free_gwh"], served + surplus - prior)
        ordinary = load - served - m["task_gwh"] + m["task_surplus_gwh"] - m["essential_short_gwh"]
        equal("remaining unmet load", m["unserved_gwh"], ordinary + m["essential_short_gwh"] - moved)
        equal("shifted energy", moved, min(offer, max(0, ordinary), max(0, m["flexible_free_gwh"])))
        if min(moved, later, m["curtailed_gwh"], m["unserved_gwh"] - m["essential_short_gwh"],
               m["served_gwh"] - m["reserved_gwh"], m["flexible_free_gwh"] - moved) < -1e-6:
            raise ValueError("overbooked off-peak energy")
        equal("unused off-peak supply", surplus - moved - later, m["curtailed_gwh"])
        equal("metered dispatch", served + m["task_gwh"] + moved + later, m["served_gwh"])
        equal("grid invoice", m["shift_invoice_m"], moved * technology["grid_usd_kwh"])
        room = max(0, m["process_water_ratio"] - max(uptime, served / load))
        gain = m["installed_plant_m"] * min(room, moved / load)
        equal("same-month capacity gain", gain, m["shifted_capacity_m"])
        equal("domestic plant after dispatch", m["domestic_capacity_m"] + m["unstaffed_capacity_m"],
              m["installed_plant_m"] * uptime + gain)


def verify_wallets(result, rate):
    """Reconstruct monthly actor balances and the no-earnings test from separate exports."""
    postings = defaultdict(lambda: defaultdict(float))
    ids = set()
    transfers = {
        "Iraqi technology return": ("technology providers", "households", "technology_return_m"),
        "digital IQD issue": ("IQD issuer", "households", "current_issue_m"),
        "additional family issue": ("IQD issuer", "households", "further_issue_m"),
        "additional family purchases": ("households", "firms", "family_sales_m"),
        "additional local deliveries": ("households", "firms", "additional_local_m"),
        "family sales tax withheld": ("firms", "tax payable", "family_sales_tax_m"),
        "family supplier redemption": ("firms", "IQD issuer", "family_retired_m"),
        "retire digital IQD": ("central", "IQD issuer", "public_retired_m"),
        "redeem circulating IQD": ("firms", "IQD issuer", "merchant_retired_m"),
    }
    if "interim_issue_m" in result["monthly"][0]:
        transfers["interim housing contribution"] = ("firms", "housing service", "interim_reused_m")
        transfers["interim housing issue"] = ("IQD issuer", "housing service", "interim_issue_m")
        transfers["occupied housing"] = ("housing service", "firms", "interim_paid_m")
    if "shift_invoice_m" in result["monthly"][0]:
        transfers["off-peak electricity"] = ("firms", "grid operators", "shift_invoice_m")
    if "personal_conversion_m" in result["monthly"][0]:
        transfers.update({
            "prior worker rights": ("firms", "households", "worker_rights_m"),
            "transition assessment": ("firms", "transition fund", "worker_contribution_m"),
            "transition insurance": ("transition fund", "households", "worker_bridge_m"),
            "contract training": ("firms", "training providers", "worker_fees_m"),
            "personal FX conversion": ("firms", "households", "personal_conversion_m"),
            "personal FX acquired": ("external", "dealer FX", "personal_fx_sold_m"),
        })
    if "customs_paid_m" in result["monthly"][0]:
        transfers["specialist tuition"] = ("firms", "training providers", "specialist_paid_m")
        transfers["ordinary customs duty"] = ("firms", "central", "customs_paid_m")
        previous = 0
        for m in result["monthly"]:
            equal("import duty settlement", previous, m["customs_paid_m"])
            previous = m["customs_due_m"]
    if "wallet_due_m" in result["monthly"][0]:
        transfers["open wallet allocation"] = ("firms", "resident payable", "wallet_due_m")
        previous = 0
        for m in result["monthly"]:
            equal("open dividend paid next month", m["wallet_paid_m"], previous)
            previous = m["wallet_due_m"]
    if "market_fx_m" in result["monthly"][0]:
        transfers["overseas market development"] = ("firms", "external", "market_fx_m")
    if "resident_due_m" in result["monthly"][0]:
        transfers.update(
            {
                "earmark resident distribution": ("firms", "resident payable", "resident_due_m"),
                "resident distribution": (
                    "resident payable",
                    "households",
                    "resident_distribution_m",
                ),
                "public programme contribution": ("firms", "public programme", "partnership_m"),
                "Iraqi public contracts": ("public programme", "firms", "partnership_local_m"),
                "international public contracts": (
                    "public programme",
                    "external",
                    "partnership_foreign_m",
                ),
            }
        )
    if "source_machines_m" in result["monthly"][0]:
        transfers.update(
            {
                "Iraqi machinery": ("builders", "firms", "source_machines_m"),
                "raw materials for local orders": ("firms", "external", "source_raw_m"),
                "specialist components for local orders": (
                    "firms",
                    "external",
                    "source_advanced_m",
                ),
            }
        )
    if "city_equity_m" in result["monthly"][0]:
        transfers.update(
            {
                "city equity": ("external", "city", "city_equity_m"),
                "city customers": ("external", "city", "city_exports_m"),
                "city imported equipment": ("city", "external", "city_build_imports_m"),
                "city imported supplies": ("city", "external", "city_service_imports_m"),
                "city remittances": ("city", "external", "city_returns_m"),
                "city construction": ("city", "firms", "city_builders_m"),
                "city produce": ("city", "firms", "city_produce_m"),
                "city services": ("city", "firms", "city_services_m"),
                "city upkeep": ("city", "firms", "city_upkeep_m"),
            }
        )
    if "outward_purchase_m" in result["monthly"][0]:
        transfers["equity investment abroad"] = ("firms", "external", "outward_purchase_m")
        transfers["income from overseas holdings"] = ("external", "firms", "outward_income_m")
    if "bridge_draw_m" in result["monthly"][0]:
        transfers.update(
            {
                "foreign equipment credit": ("external", "firms", "bridge_draw_m"),
                "foreign loan principal": ("firms", "external", "bridge_principal_m"),
                "foreign loan interest": ("firms", "external", "bridge_interest_m"),
                "industrial order": ("firms", "builders", "industrial_order_m"),
                "industrial machinery": ("builders", "external", "industrial_imports_m"),
            }
        )
    batches = {}
    for t in result["transactions"]:
        if t["item"] in transfers:
            sender, recipient, field = transfers[t["item"]]
            key = (t["year"], t["month"], field)
            if key in batches or (sender, recipient) != (t["payer"], t["recipient"]):
                raise ValueError("Repeated or misdirected settlement")
            batches[key] = t["usd_m"]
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
        equal("family issue components", r["issued_iqd"],
              r["current_issue_iqd"] + r["claim_issue_iqd"] + r["family_iqd"])
        equal("paid once", r["spent_iqd"], r["ordinary_spent_iqd"] + r["issued_iqd"])
        equal("real resident purchases", r["spent_iqd"], r["real_purchase_iqd"] * r["retail_price"])
        equal(
            "saved dinars",
            r["tracked_saved_iqd"],
            r["tracked_open_iqd"] + r["tracked_wages_iqd"] - r["tracked_spent_iqd"],
        )
        if (
            min(
                r["ordinary_spent_iqd"],
                r["issued_iqd"],
                r["entitlement_iqd"] - r["current_issue_iqd"],
                r["current_issue_iqd"], r["claim_issue_iqd"], r["family_iqd"],
                r["opening_iqd"] - r["savings_order_iqd"],
                r["savings_order_iqd"] - r["savings_spent_iqd"],
            )
            < -1e-6
        ):
            raise ValueError("Unfunded household spending")
        equal(
            "wallet statement",
            r["closing_iqd"],
            r["opening_iqd"] + r["guaranteed_iqd"] + r["other_income_iqd"]
            + r["family_iqd"] + r["claim_issue_iqd"] - r["spent_iqd"],
        )
        equal(
            "without earnings",
            r["no_earnings_gap_iqd"],
            max(0, r["required_iqd"] - r["guaranteed_iqd"]),
        )
    people = {r["year"]: r["population"] for r in result["annual"]}
    firms = 0
    venture_balance = creators = owner_due = 0
    for m in result["monthly"]:
        key = m["year"], m["month"]
        groups = statements[key]
        for _, _, field in transfers.values():
            equal(
                field,
                batches.get((*key, field), 0),
                m[{"additional_local_m": "current_issue_m",
                   "family_sales_m": "further_issue_m"}.get(field, field)],
            )
        equal("statement weights", sum(h["people"] for h in groups), people[m["year"]])
        if m["further_issue_m"]:
            for h in groups:
                equal("universal family payment", h["family_iqd"],
                      m["family_issue_m"] * rate * 1e6 / people[m["year"]])
                equal("delivered to prior creditor", h["claim_issue_iqd"],
                      h["base_catchup_iqd"] + h["care_catchup_iqd"])
        for column, amount in (
            ("guaranteed_iqd", "guarantee_m"),
            ("issued_iqd", "issued_m"),
            ("current_issue_iqd", "current_issue_m"),
            ("family_iqd", "family_issue_m"),
            ("technology_return_iqd", "technology_return_m"),
            ("claim_issue_iqd", "claim_issue_m"),
            ("tracked_saved_iqd", "tracked_saved_m"),
            ("tracked_wages_iqd", "tracked_wages_m"),
            ("tracked_spent_iqd", "tracked_spent_m"),
            ("real_purchase_iqd", "private_use_m"),
            ("savings_order_iqd", "savings_orders_m"),
            ("savings_spent_iqd", "savings_spent_m"),
            ("opening_iqd", "opening_wallet_m"),
            ("spent_iqd", "actual_purchases_m"),
            ("no_earnings_gap_iqd", "living_gap_m"),
            ("closing_iqd", "savings_m"),
        ):
            equal(column, sum(h[column] * h["people"] for h in groups) / (rate * 1e6), m[amount])
        balances = postings[key]
        equal("retained service receipts", balances["technology providers"],
              m["task_upkeep_m"] - m["task_imports_m"] - m["technology_return_m"])
        equal("housing clearing", balances["housing service"], 0)
        equal("issuer postings", balances["IQD issuer"], m["retired_m"] - m["issued_m"] - m.get("interim_issue_m", 0))
        equal("Treasury postings", balances["central"], 0)
        equal("household postings", balances["households"], m["household_cash_change_m"])
        equal("public programme postings", balances["public programme"], 0)
        equal("city postings", balances["city"], 0)
        equal("builder postings", balances["builders"], 0)
        venture_balance += sum(v for k, v in balances.items() if k.startswith("venture "))
        equal("posted venture accounts", venture_balance, m["venture_reserve_m"])
        creators += balances["creator payable"]
        equal("posted creator payable", creators, m["venture_creator_due_m"])
        equal("common return paid", owner_due, m["lease_m"] + m["common_dividend_m"])
        owner_due += balances["owner payable"]
        equal("owner capital payable", owner_due, m["owner_due_m"])
        equal("shared facility invoices", balances["shared facilities"], 0)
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


def verify_claims(result, rate):
    """Rebuild creditor balances and trace old credits to the receiving wallet."""
    outstanding = defaultdict(float)
    receipts = defaultdict(float)
    flows = defaultdict(float)
    for event in result["claims"]:
        when = event["year"], event["month"]
        key = event["due"], event["group"], event["kind"]
        period = f"{when[0]}-{when[1]:02}"
        issued = event["created_m"]
        paid = event["paid_m"]
        if (
            (issued > 0) == (paid > 0)
            or min(issued, paid) < 0
            or (issued and key[0] != period)
            or (paid and key[0] >= period)
        ):
            raise ValueError("Invalid claim vintage")
        if key[2] == "care" and key[1] != "Care or disability example":
            raise ValueError("Care claim outside eligible cohort")
        outstanding[key] += issued - paid
        if outstanding[key] < -1e-7:
            raise ValueError("Payment to a creditor without an outstanding claim")
        receipts[when, key[1], key[2]] += paid
        flows[when, "issued" if key[2] in ("care", "base") else key[2]] += issued
        flows[when, key[2] + "_paid"] += paid
    for h in result["statements"]:
        when = h["year"], h["month"]
        for kind in ("base", "care", "salary", "pensions", "transfers"):
            equal(
                "creditor receipt",
                receipts.pop((when, h["group"], kind), 0),
                h[kind + "_catchup_iqd"] * h["people"] / rate / 1e6,
            )
    if any(receipts.values()):
        raise ValueError("Missing creditor wallet")
    for m in result["monthly"]:
        when = m["year"], m["month"]
        equal("guarantee missed", flows[when, "issued"], m["guarantee_gap_m"])
        equal(
            "back payments",
            flows[when, "base_paid"] + flows[when, "care_paid"],
            m["guarantee_catchup_m"],
        )
        equal("salary missed", flows[when, "salary"], m["salary_gap_m"])
        equal("prior payroll", flows[when, "salary_paid"], m["salary_catchup_m"])


def verify_city(months, terms):
    """Reconstruct funded assets and the separate source of each foreign inflow."""
    from .life.free_city import FLOWS

    airport = sites = homes = stored = cost = 0
    for row in months:

        def n(k):
            return _number(row, "city_" + k + "_m")

        if int(row["month"]) == 1:
            opened = int(airport >= terms["airport_m"] - 1e-8)
            active = sites if opened else 0
        equal("airport commissioned", _number(row, "city_open"), opened)
        equal("available business sites", _number(row, "city_active"), active)
        if (
            min(n(k) for k in FLOWS) < -1e-7
            or n("payroll") > _number(row, "private_earnings_m") + 1e-6
        ):
            raise ValueError("Unfunded city supplier")
        capacity = terms["storage_mm3"] if cost >= terms["storage_cost_m"] - 1e-8 else 0
        stored += _number(row, "city_withdrawal_mm3") - _number(row, "city_mm3")
        equal("city water", _number(row, "city_stored_mm3"), stored)
        cost += n("storage")
        if stored < -1e-7 or stored > capacity + 1e-7 or cost > terms["storage_cost_m"] + 1e-7:
            raise ValueError("Unfunded water storage")
        airport += n("airport")
        homes += n("homes") * 1e6 / terms["home_usd"]
        sites += n("premises") * 1e6 / terms["premises_usd"]
        equal("funded units", _number(row, "city_units"), homes)
        equal("funded sites", _number(row, "city_sites"), sites)
        if airport > terms["airport_m"] + 1e-6 or (not active and n("exports")):
            raise ValueError("Invalid airport or service sale")
        equal(
            "construction equity",
            n("equity"),
            n("homes") + n("premises") + n("airport") + n("storage"),
        )
        equal("imported cost", n("build_imports"), n("equity") * terms["build_import_share"])
        equal("construction payment", n("builders"), n("equity") - n("build_imports"))
        equal("external customers", n("exports"), n("visitors") + n("business"))
        equal(
            "airport running costs", n("upkeep"), terms["upkeep_m_year"] / 12 if n("exports") else 0
        )
        equal(
            "local variable invoices",
            n("services") + n("produce"),
            n("exports") * terms["local_variable_share"],
        )
        equal(
            "produce orders", n("produce"), (n("services") + n("produce")) * terms["produce_share"]
        )
        if (
            n("visitors")
            > min(terms["seats_per_year"], active * terms["arrivals_per_firm"])
            * terms["visitor_usd"]
            / 12e6
            + 1e-6
            or n("business") > active * terms["overseas_usd_per_firm"] / 12e6 + 1e-6
        ):
            raise ValueError("Excess overseas sales")
        equal(
            "operating imports", n("service_imports"), n("exports") * terms["service_import_share"]
        )
        equal(
            "service fees",
            n("exports"),
            n("service_imports") + n("returns") + n("upkeep") + n("services") + n("produce"),
        )
        equal(
            "Iraqi suppliers",
            n("suppliers"),
            n("builders") + n("upkeep") + n("services") + n("produce"),
        )
        equal("payroll within invoices", n("payroll"), n("suppliers") * terms["payroll_share"])
        equal("city GDP", n("value"), n("builders") + n("exports") - n("service_imports"))
        equal("city FX", n("net_fx"), n("value") - n("returns"))
        for key in ("gwh", "mm3"):
            equal(key, _number(row, "city_" + key), n("suppliers") * terms[key + "_per_local_m"])


def verify_sourcing(y, months, terms, experience, sales):
    """Check installation, qualification, remaining foreign content and annual learning."""
    from .life.sourcing import FLOWS, ORDERS

    scale = (1 + experience / terms["experience_bn"]) ** terms["elasticity"]
    equal("sourcing experience", _number(y, "source_experience_bn"), experience)
    equal("sourcing productivity", _number(y, "source_factor"), scale)
    local = 1 - terms["raw_share"] - terms["advanced_share"]
    for m in months:

        def n(k):
            return _number(m, k)

        def source(k):
            return n("source_" + k + "_m")

        equal("supplier turnover", n("source_prior_sales_m"), sales)
        equal("tool productivity", n("source_factor"), scale)
        equal(
            "qualified suppliers",
            source("qualified"),
            max(0, _number(y, "supplier_bn") * 1000 / 12 * scale - n("replaced_m"))
            + sum(float(m.get("dedicated_" + k + "_m") or 0) for k in ("machines", "household")),
        )
        for k in ORDERS:
            if source(k) > source(k + "_orders") + 1e-6:
                raise ValueError("Domestic delivery exceeded " + k + " orders")
        if (
            min(source(k) for k in FLOWS) < -1e-6
            or source("delivered") > source("qualified") + 1e-6
        ):
            raise ValueError("Unqualified or negative local supply")
        equal(
            "equipment orders",
            source("machines_orders"),
            n("other_investment_m") * n("machinery_share"),
        )
        equal(
            "equipment on extra projects",
            source("spare"),
            n("idle_m") + n("further_issue_m") / n("retail_price")
            + source("saved") + (1 - n("machinery_share")) * source("extra_capital"),
        )
        equal("supplier deliveries", source("delivered"), sum(source(k) for k in ORDERS))
        for k in ("raw", "advanced"):
            equal(k + " imports", source(k), source("delivered") * terms[k + "_share"])
        equal("local content", source("saved"), source("delivered") * local)
        equal("machinery bill", source("machine_saving"), source("machines") * local)
        equal("consumer bill", source("household_saving"), source("household") * local)
        equal("service orders", source("service_orders"), float(m.get("service_tool_bid_m") or 0))
        equal("service equipment", source("service_saving"), source("service") * local)
        equal(
            "export bill", source("export_saving"), (source("factory") + source("business")) * local
        )
        if source("raw") + source("advanced") > n("imports_m") + 1e-6:
            raise ValueError("Unpaid foreign content")
        sales = source("saved")
    for key in FLOWS:
        equal(
            key,
            _number(y, "source_" + key + "_bn"),
            sum(_number(m, "source_" + key + "_m") for m in months) / 1000,
        )
    return (
        experience
        + _number(y, "source_factory_exports_bn")
        + _number(y, "source_machines_bn")
        + _number(y, "source_household_bn")
        + _number(y, "source_service_bn"),
        sales,
    )


def verify_competition(years, records, months, policy, shops=None):
    """Reconstruct competitive awards, domestic commissioning, purchases and farm water."""
    from math import fsum
    from .life.competition import LINES, SHARES

    rule = policy.competition
    allowed = 1 + rule["allowance_pct"] / 100
    desk = getattr(policy, "local_value", None)
    if desk:
        from .life.local_value import bid, content, envelope
        bookings = defaultdict(float)
        prior_family = 0
    specs = {line.name: line for line in LINES}
    if getattr(policy, "machine_tools", None) and not shops:
        raise ValueError("Missing machine tools")
    machines = {(r["year"], r["line"]): r for r in shops or ()}
    live = defaultdict(float)
    local = 1 - policy.sourcing["raw_share"] - policy.sourcing["advanced_share"]
    if len(records) != len(years) * len(specs) or len(months) != 12 * len(years):
        raise ValueError("Missing investment comparisons")
    for i, (y, _, trade, uses, *_) in enumerate(years):
        rows = records[i * len(specs):(i + 1) * len(specs)]
        bills = months[i * 12:(i + 1) * 12]
        if {r["line"] for r in rows} != specs.keys():
            raise ValueError("Duplicate or missing domestic bid")
        for v in trade.values():
            if v["investment_bn"] > 0 and rule["screen_exports"]:
                if (not v.get("commissioning_ratio") or v["commissioning_ratio"] > 1
                        or not v.get("net_fx_per_capital") or v["net_fx_per_capital"] <= 0
                        or v["investment_bn"] > v["requested_bn"] + 1e-8):
                    raise ValueError("Uncompetitive export investment")
        coverage = min(1, y["renewal_paid_bn"] / y["upkeep_bn"]) if y["upkeep_bn"] else 1
        if desk:
            for m in bills:
                repeat = desk["repeat"]
                # Processor proceeds are reconciled later at the year end.
                opening = m["opening_fx_m"]-m.get("processor_pending_m", 0)
                protected = repeat == "always" or (
                    repeat == "covered" and opening > m["partnership_floor_m"])
                hold = min(m["source_spare_m"], prior_family,
                           m["family_orders_m"]/m["retail_price"]) if protected else 0
                equal("repeat order reservation", m["repeat_hold_m"], hold)
                capital = m["source_extra_capital_m"]*(1-m["machinery_share"])
                if m["source_saved_m"]+capital+hold > m["source_spare_m"]+1e-6:
                    raise ValueError("Shared the same capacity twice")
                prior_family = m["family_issue_m"]/m["retail_price"]
            left = envelope(y, policy)
            equal("service contracts available", y["desk_available_bn"], left)
            equal("service contracts paid", y["desk_paid_bn"], fsum(r["desk_paid_bn"] for r in rows))
            if y["desk_paid_bn"] > left + 1e-7:
                raise ValueError("Double use of technology contracts")
        for r in rows:
            line = specs[r["line"]]
            if (r["year"] != y["year"] or r["due_year"] != y["year"] + 1
                    or r["channel"] != line.order or r["parent"] != line.parent):
                raise ValueError("Misassigned supplier investment")
            equal("opening domestic tools", r["open_bn"], live[line])
            equal("tooling quote", r["capital_bn"], 1.5 * r["ratio"] * r["installed_next_bn"])
            equal("domestic premium", r["premium_bn"], max(0, r["capital_bn"] - 1.5 * r["installed_next_bn"]))
            equal("water for delivered lots", r["water_mm3"], 1000 * r["filled_bn"] * line.water)
            equal("net FX saved", r["saved_fx_bn"], r["filled_bn"] * local)
            live[line] *= 1 - 0.05 * (1 - coverage)
            shop = machines.get((y["year"], line.name), {})
            live[line] -= shop.get("retired_bn", 0)
            demand = shop.get("forecast_bn", r["requested_bn"])
            if desk:
                site = dict(route=y["site_route"], digital=y["site_digital"])
                offer = bid(line.name, r["ratio"], rule["rival_price"], site, desk)
                for k, v in (offer | content(line.name, r["saved_fx_bn"])).items():
                    equal(k, r[k], v)
                equal("prior service booking", r["booked_bn"], bookings[line])
                fee = offer["fee_usd"]/offer["lot_usd"]
                direct = demand*offer["direct_share"]
                extra = min(demand*offer["extra_share"], left/fee)
                demand = direct + extra
                bookings[line] = min(extra, max(0, live[line]+r["installed_next_bn"]-direct))
                equal("next service booking", r["next_booked_bn"], bookings[line])
                equal("service cost", r["desk_paid_bn"], bookings[line]*fee)
                left = max(0, left-r["desk_paid_bn"])
                equal("buyer benefit", r["buyer_benefit_bn"],
                      r["supported_bn"]*offer["extra_benefit_usd"]/offer["lot_usd"])
                if (not 0 <= r["supported_bn"] <= min(r["filled_bn"], r["called_bn"])+1e-7
                        or r["called_bn"] > min(r["booked_bn"], r["requested_bn"]*offer["extra_share"])+1e-7
                        or r["filled_bn"]-r["supported_bn"] > r["requested_bn"]*offer["direct_share"]+1e-7):
                    raise ValueError("Uncovered service order")
            if (r["filled_bn"] > min(r["requested_bn"], r["open_bn"]) + 1e-7
                    or not desk and r["capital_bn"] > 0 and r["ratio"] > allowed
                    or r["installed_next_bn"] > max(0, demand - live[line]) + 1e-7
                    or min(r["filled_bn"], r["requested_bn"], r["capital_bn"], r["ratio"]) < 0):
                raise ValueError("Unfunded or ineligible domestic bid")
            live[line] += r["installed_next_bn"]
        equal("paid supplier bids", y["dedicated_bn"], fsum(r["capital_bn"] for r in rows))
        equal("capital premium", y["dedicated_premium_bn"], fsum(r["premium_bn"] for r in rows))
        equal("supplier FX saved", y["dedicated_fx_bn"], fsum(r["saved_fx_bn"] for r in rows))
        equal("annual crop water", y["dedicated_water_mm3"], fsum(r["water_mm3"] for r in rows))
        reserved = fsum(u.get("targeted_tooling_bn", 0) for u in uses if u["payer"] == "household")
        if y["dedicated_bn"] + y["plant_paid_bn"] + reserved > y["tooling_bn"] + 1e-7:
            raise ValueError("Supplier tooling spent twice")
        for channel in SHARES:
            named = [r for r in rows if r["channel"] == channel]
            for k, field in (("_orders", "requested_bn"), ("", "filled_bn")):
                equal("supplier invoices", fsum(r[field] for r in named),
                      fsum(m["dedicated_" + channel + k + "_m"] for m in bills) / 1000)
        progress = getattr(policy, "technology_progress", None) or {}
        verify_domestic_invoices(y, bills, rule, policy.sourcing,
                                 import_machines=progress.get("procurement") == "import_all")


def verify_domestic_invoices(y, bills, rule, source, *, import_machines=False):
    """Apply the same checks to the published monthly report and the live ledger."""
    from math import fsum
    from .life.competition import SHARES

    delivered = 0
    for m in bills:
        extra = _number(m, "source_extra_capital_m") * _number(m, "machinery_share")
        for channel, fraction in SHARES.items():
            orders = _number(m, "source_" + channel + "_orders_m")
            covered = _number(m, "dedicated_" + channel + "_orders_m")
            paid = _number(m, "dedicated_" + channel + "_m")
            total = _number(m, "source_" + channel + "_m")
            general = total - paid
            extra_kit = extra if channel == "machines" else 0
            if import_machines and channel == "machines":
                equal("imported machinery", covered + total + extra_kit, 0)
            else:
                equal("domestic market share", covered, (orders - extra_kit) * fraction)
            if min(paid, general, covered - paid, orders - covered - general) < -1e-6:
                raise ValueError("Supplier invoice reused")
            delivered += paid
        water = _number(m, "dedicated_water_mm3")
        if not 0 <= water <= _number(m, "farm_mm3") * rule["irrigation_share"] + 1e-7:
            raise ValueError("Crop water exceeds delivered irrigation")
    equal("domestic invoice savings", _number(y, "dedicated_fx_bn"),
          delivered * (1 - source["raw_share"] - source["advanced_share"]) / 1000)
    equal("delivered crop water", _number(y, "dedicated_water_mm3"),
          fsum(_number(m, "dedicated_water_mm3") for m in bills))
    equal("farm allocation", _number(y, "water_allocation_mm3"),
          fsum(_number(m, "farm_mm3") for m in bills) * rule["irrigation_share"])
