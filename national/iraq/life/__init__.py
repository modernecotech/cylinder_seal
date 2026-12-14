"""One population path for national demand and the monthly programme model."""

from .accounts import trajectory
from .catalogue import PATHS, settings
from .prices import price_table

# Only match values with common definitions. Programme money is in USD
# millions and follows the existing settlement conventions.
PROGRAMME_FIELDS = """population children working_age older workforce employment
service_target_m service_paid_m service_unfunded_m service_powered service_funded
low_cash low_basket low_real low_margin price_index covered joint_access
distribution_usd reserves denied_m debt reliability water_fulfilled active_capital_m
capital_per_person places cultural_visits paid_care_places ai_shorter ai_displaced""".split()


def programme(
    p, plan="integrated", future="reference", rights="limited", ownership=0, automation=0.32
):
    from iraq import run

    result = run(
        plan, future, rights=rights, ownership=ownership, automation=automation, population=p
    )
    return result


def compare(
    population="fall1",
    package="build",
    changes=None,
    proposals=None,
    plants=None,
    plan="integrated",
    future="reference",
    rights="limited",
    ownership=0,
    automation=0.32,
):
    p = settings(population, package, changes)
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
    for year, assets, trade, uses, activities, opportunities, processors in trajectory(
        p, [] if proposals is None else proposals, [] if plants is None else plants
    ):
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
    settled = programme(p, plan, future, rights, ownership, automation)
    for actual, annual in zip(rows["national"][1:], settled["annual"], strict=True):
        if (
            actual["year"] != annual["year"]
            or abs(actual["residents_m"] * 1e6 - annual["population"]) > 1e-5
        ):
            raise ValueError("Settlement and domestic planning use different populations")
    for k, v in settled.items():
        rows["programme_" + k] = v
    return rows
