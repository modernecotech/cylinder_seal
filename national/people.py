"""Synthetic households and occupation-level adoption anchored to the survey."""

from inputs.iraq_workload import service, workload
from inputs.transition import require


def advance(ages, case):
    young, work, old = ages
    births = sum(ages) * case["birth"]
    deaths = old * 0.055 + work * 0.002 + young * 0.001
    migration = sum(ages) * case["migration"]
    new = [
        young + births - young / 15 - young * 0.001,
        work + young / 15 - work / 50 - work * 0.002 + migration,
        old + work / 50 - old * 0.055,
    ]
    require(min(new) > 0, "invalid population path")
    return new, {
        "births": births,
        "deaths": deaths,
        "migration": migration,
        "population_residual": sum(new) - sum(ages) - births + deaths - migration,
    }


def adoption(d, state, case, age, employed, power_share, power_share_override=None):
    """Employer purchases only applications with positive first-year captured value."""
    p, h = d.p, d.host
    allocation = p["earlier_allocation" if case["earlier_ai"] else "allocation"]
    cost = (
        workload(h, d.site, 1, 0)["cost"] * 1e6
        + h["replacement_usd_per_seat"] / h["equipment_life_years"]
    )
    rows = []
    wanted = case["ai"] * min(1, (age + 1) / 10) * employed
    for name, (share, exposure, saving, review, error) in p["tasks"].items():
        gain = (
            exposure
            * h["availability"]
            * (saving - review - error)
            * p["wage_usd_y"]
            * allocation["profits"]
        )
        # A failed service trial can only restart as a small pilot.
        request = (
            share * wanted * (1 if state.get("quality", 1) >= 0.45 else 0.1) if gain >= cost else 0
        )
        rows.append(
            {
                "task": name,
                "payer": "employer",
                "requested": request,
                "gross_usd_seat": gain,
                "first_year_usd_seat": cost,
                "admitted": gain >= cost,
            }
        )
    requested = sum(r["requested"] for r in rows)
    potential = workload(h, d.site, requested, state["users"])
    bill = service(
        h,
        d.site,
        requested,
        state["users"],
        min(potential["gwh"] * power_share, power_share_override)
        if power_share_override is not None
        else potential["gwh"] * power_share,
        state["equipment"],
        age,
    )
    state.update(users=bill["users"], quality=bill["quality"])
    net = 0
    for row in rows:
        share = row["requested"] / requested if requested else 0
        users = bill["users"] * share
        _, exposure, saving, review, error = p["tasks"][row["task"]]
        affected = users * exposure * h["availability"]
        equivalent = affected * (saving - review - error)
        net += equivalent
        row.update(
            users=users,
            affected_fte=affected,
            saved_fte=affected * saving,
            review_fte=affected * review,
            error_fte=affected * error,
            net_fte=equivalent,
            lost_entry_roles=max(0, equivalent * allocation["displacement"] * 0.35),
            cost_m=share * bill["cost"],
            net_payer_m=users * row["gross_usd_seat"] / 1e6 - share * bill["cost"],
        )
    shares = {k: net * v for k, v in allocation.items()}
    return rows, shares | bill


def payoffs(d, case, pop, young, changes, benefits, worker, citizen):
    # The care case is a separate sensitivity, with zero population weight.
    p = d.p
    h = d.a["household"]
    size = h["people_per_household"]
    if "cohorts" in p.get("national", {}):
        size = p["national"]["cohorts"][case["year"]]["household_size"]
    annual = h["monthly_income_iqd_person"] * 12 / d.fx
    outlay = h["monthly_spending_iqd_person"] * 12 / d.fx

    def normalized(index):
        return sum(row[0] * row[index] for row in p["cohorts"].values())

    rows = []
    for group, (weight, base, cost, access, care, withdrawal) in p["cohorts"].items():
        income = annual * base / normalized(1)
        reach = access / normalized(3)
        bills = benefits * 1e6 / pop * reach
        net = (changes + worker) * 1e6 / pop * reach + citizen * 1e6 / pop
        extra = 0.1 * p["wage_usd_y"]
        # Eligibility is limited to a funded number of participants.
        supported = case["care_places"] > 0 and group == "Care or disability example"
        grant = min(care, p["care_grant_usd"]) if supported else 0
        rows.append(
            {
                "group": group,
                "care_grant_usd": grant,
                "supported_places": case["care_places"] if supported else 0,
                "unassisted_gain_usd": extra * (1 - 0.08 - withdrawal) - care - 100,
                "people": pop * weight,
                "income_usd_person": income + net,
                "change_usd_person": net,
                "bill_relief_usd_person": bills,
                "after_bills_usd_person": net + bills,
                "spending_usd_person": outlay * cost / normalized(2) - bills,
                "extra_earnings_usd": extra,
                "work_gain_usd": extra * (1 - 0.08 - withdrawal) - care - 100 + grant,
                "worker_return_usd_household": worker * 1e6 / pop * size * reach,
                "eligible_dividend_usd": citizen * 1e6 / (pop - young if case["adults_only"] else pop),
            }
        )
    return rows
