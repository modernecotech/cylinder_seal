"""One monthly settlement for national production and household provision."""

from .accounts import trajectory as trajectory
from .catalogue import PATHS as PATHS, settings
from .prices import price_table
from .settlement import Policy, Settlement

# Only match values with common definitions. Programme money is in USD
# millions and follows the existing settlement conventions.
PROGRAMME_FIELDS = """population children working_age older workforce employment
offered_jobs accepted_jobs payroll_m salary_arrears_m guarantee_catchup_m
unmet_essentials_m voluntary_saving_m experiences_m enterprise_saving_m
common_dividend_m export_claim_m lease_m food_rebate_m
service_target_m service_paid_m service_unfunded_m service_powered service_funded
low_cash low_basket low_real low_margin price_index covered joint_access
distribution_usd reserves denied_m debt reliability water_fulfilled active_capital_m
capital_per_person places cultural_visits paid_care_places ai_shorter ai_displaced
savings_orders_m savings_spent_m  retail_index inflation ready_fraction real_credit_iqd tracked_spent_m tracked_saved_m
tracked_wages_m outside_stock_m merchant_retired_m public_retired_m
issued_m retired_m issue_stock_m treasury_credit_m physical_gap_m real_shortage_m sales_investment_m sales_machinery_m
guarantee_due_m guarantee_paid_m guarantee_gap_m guarantee_iqd required_iqd reliable_iqd
living_gap_m choice_iqd first_deficit first_gap_month worst_cash_group worst_gap_iqd
cash_failed_people cash_failed_households access_unknown_people access_unknown_households
oil_receipts_m crude_m oil_due_m oil_cost_m tax_m investment_m deferred_investment_m
support_paid_m unpaid_salary_m blocked_m guarantee_arrears_m deferred_programme_m
revenue arrears va fx exports direct cash dividend beneficial_m overlap lapsed""".split()


def coupled(
    p,
    plan="integrated",
    future="reference",
    rights="limited",
    ownership=1.0,
    automation=0.32,
    policy=None,
    proposals=None,
    plants=None,
    ventures=None,
):
    from iraq import run
    from iraq.audit import verify_settlement, verify_claims

    terms = {"monthly_iqd": 0} if plan == "continuation" else {}
    if policy is not None:
        if not isinstance(policy, dict) or set(policy) - Policy.__dataclass_fields__.keys():
            raise ValueError("Unknown settlement policy")
        terms.update(policy)
    book = Settlement(
        p,
        Policy(**terms),
        [] if proposals is None else proposals,
        [] if plants is None else plants,
        ventures,
    )
    result = run(
        plan,
        future,
        rights=rights,
        ownership=ownership,
        automation=automation,
        population=p,
        settlement=book,
    )
    book.stream.close()
    result["claims"] = book.claims.events
    verify_claims(result, book.data.fx)
    result["input_orders"] = []
    for order in book.processors.orders:
        for area in book.data.areas:
            share = area["residents"] / book.data.a["census"]["people"]
            result["input_orders"].append(
                dict(
                    area=area["area"],
                    **{k: v * share if k.endswith("_m") else v for k, v in order.items()},
                )
            )
    fx, payable, unpaid = p.fx * 1000, 0, 0
    for i, (annual, (y, *_)) in enumerate(zip(result["annual"], book.years[1:], strict=True)):
        months = result["monthly"][12 * i : 12 * (i + 1)]
        previous = result["annual"][i - 1]["issue_stock_m"] if i else 0.0
        before = result["annual"][i - 1] if i else {}
        verify_settlement(
            y,
            annual,
            months,
            fx,
            payable,
            unpaid,
            previous,
            before.get("tracked_saved_m", 0),
            before.get("retail_index", 1),
        )
        fx, payable, unpaid = annual["reserves"], annual["oil_due_m"], annual["guarantee_arrears_m"]
    if book.portfolio:
        from iraq.audit import verify_ventures

        result["ventures"] = book.portfolio.records
        verify_ventures(result["ventures"], result["monthly"], book.portfolio.rule)
    return book.years, result


def compare(
    population="fall1",
    package="build",
    changes=None,
    proposals=None,
    plants=None,
    plan="integrated",
    future="reference",
    rights="limited",
    ownership=1.0,
    policy=None,
    automation=0.32,
    ventures=None,
):
    p = settings(population, package, changes)
    inactive = sorted({"recycle", "stockRate"}.intersection(changes or {}))
    if inactive:
        import warnings

        warnings.warn(
            "Annual replay only, unused by monthly settlement: " + ", ".join(inactive), stacklevel=2
        )
    rows = {
        key: []
        for key in (
            "national",
            "construction",
            "trade",
            "uses",
            "activities",
            "opportunities",
            "processors",
        )
    }
    years, settled = coupled(
        p, plan, future, rights, ownership, automation, policy, proposals, plants, ventures
    )
    for year, assets, trade, uses, activities, opportunities, processors in years:
        label = dict(
            population_case=population, package=package, year=year["year"], currency="2024 USD"
        )
        rows["national"].append(label | year)
        for key, data in (
            ("construction", assets.values()),
            ("trade", trade.values()),
            ("uses", uses),
            ("activities", activities.values()),
            ("opportunities", opportunities),
            ("processors", processors),
        ):
            rows[key].extend(label | r for r in data)
    rows["prices"] = price_table(rows["national"])
    for actual, annual in zip(rows["national"][1:], settled["annual"], strict=True):
        if (
            actual["year"] != annual["year"]
            or abs(actual["residents_m"] * 1e6 - annual["population"]) > 1e-5
        ):
            raise ValueError("Settlement and domestic planning use different populations")
    for k, v in settled.items():
        rows["programme_" + k] = v
    return rows
