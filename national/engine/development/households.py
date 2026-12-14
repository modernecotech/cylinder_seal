"""Attribute only the enterprise payments that enter the national household book."""

from inputs.transition import require


def allocate(rows, payouts):
    # National payoffs already allocated project wages by access to work.
    groups = [r for r in rows if r["people"]]
    for group, cash in zip(groups, payouts, strict=True):
        extra = cash * 1e6 / group["people"]
        for name in ("income_usd_person", "change_usd_person", "after_bills_usd_person"):
            group[name] += extra
        group["plant_return_usd_person"] = extra
    require(
        abs(sum(r["people"] * r["plant_return_usd_person"] for r in groups) / 1e6 - sum(payouts))
        < 1e-7,
        "unassigned ownership cash",
    )


def income_sources(data, year, groups, work, plant_pay, rival_pay):
    """Explain the existing cash result in USD per resident. Never post a second payment."""
    from people import payoffs

    # Use the national incidence rule to price one million dollars of work for each
    # group. This also handles years where offsetting flows leave no net job change.
    population = year["population"]
    rates = payoffs(
        data, {"care_places": 0, "adults_only": True}, population, year["children"], 1, 0, 0, 0
    )
    wage = data.p["wage_usd_y"] / 1e6
    jobs = {
        "enterprise": plant_pay,
        "competitors": -rival_pay,
        "tasks": work["support"] - work["lost_pay"],
        "services": (year["service_jobs"] - year["lost_build_jobs"]) * wage,
    }
    jobs["other"] = (
        (year["net_jobs"] + year["ai_wages"]) * wage - work["shorter_pay"] - sum(jobs.values())
    )
    jobs["other"] += year["workshop_wage_premium_m"] + year["worker"] + year["protection"]
    jobs["protection"] = work["compensation"]
    result = {}
    for band, rate, home in zip(("low", "middle", "high"), rates[:3], groups[:3], strict=True):
        parts = {k: amount * rate["change_usd_person"] for k, amount in jobs.items()}
        parts["ownership"] = home["plant_return_usd_person"]
        parts["other"] += year["dividend"] * 1e6 / population
        parts["base"] = rate["income_usd_person"] - rate["change_usd_person"]
        require(
            abs(sum(parts.values()) - home["income_usd_person"]) < 1e-7,
            "income sources do not match " + band + " household receipts",
        )
        result.update({f"{band}_{key}_usd": value for key, value in parts.items()})
    return result
