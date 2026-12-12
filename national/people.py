"""Synthetic households and occupation-level adoption anchored to the survey."""

from inputs.iraq_workload import workload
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


def adoption(d, state, case, age, employed):
    """Adoption is constrained by hosting power. Productivity shares sum to one."""
    p, h = d.p, d.host
    requested = case["ai"] * min(1, (age + 1) / 10) * employed
    bill = workload(h, d.site, requested, state["users"])
    users = bill["users"]
    state["users"] = users
    rows = []
    net = 0
    for name, (share, exposure, saving, review, error) in p["tasks"].items():
        affected = share * users * exposure * h["availability"]
        equivalent = affected * (saving - review - error)
        net += equivalent
        rows.append(
            {
                "task": name,
                "users": share * users,
                "affected_fte": affected,
                "saved_fte": affected * saving,
                "review_fte": affected * review,
                "error_fte": affected * error,
                "net_fte": equivalent,
                "lost_entry_roles": max(0, equivalent * p["allocation"]["displacement"] * 0.35),
            }
        )
    shares = {k: net * v for k, v in p["allocation"].items()}
    return rows, shares | bill


def payoffs(d, case, pop, young, changes, benefits, worker, citizen):
    # The care case is a separate sensitivity, with zero population weight.
    p = d.p
    h = d.a["household"]
    size = h["people_per_household"]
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
        rows.append(
            {
                "group": group,
                "people": pop * weight,
                "income_usd_person": income + net,
                "change_usd_person": net,
                "bill_relief_usd_person": bills,
                "after_bills_usd_person": net + bills,
                "spending_usd_person": outlay * cost / normalized(2) - bills,
                "extra_earnings_usd": extra,
                "work_gain_usd": extra * (1 - 0.08 - withdrawal) - care - 100,
                "worker_return_usd_household": worker * 1e6 / pop * size * reach,
                "eligible_dividend_usd": citizen * 1e6 / (pop - young if case["adults_only"] else pop),
            }
        )
    return rows
