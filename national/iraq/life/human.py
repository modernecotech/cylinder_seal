"""UNDP index arithmetic, separate from illustrative changes in human outcomes."""

from math import fsum, log
from .catalogue import OPEN, WORKS, N, check
from .local_technology import DATA
from .services import contracts

IRAQ, GOALS = DATA["iraq"], DATA["goals"]
SITES = {r["id"]: r["quantity"] for r in WORKS if r["id"] in ("schools", "campuses", "clinics", "beds")}


def indices(life_years, expected_school_years, mean_school_years, gni_ppp):
    """Use life expectancy at birth and GNI per person in 2021 PPP dollars."""
    def scale(x, lo, hi):
        return max(0, min(1, (check(x, "human development input") - lo) / (hi - lo)))

    health = scale(life_years, 20, 85)
    education = (scale(expected_school_years, 0, 18) + scale(mean_school_years, 0, 15)) / 2
    income = log(min(75000, max(100, check(gni_ppp, "GNI per capita"))) / 100) / log(750)
    return dict(health_index=health, education_index=education, income_index=income,
                hdi=(health * education * income) ** (1 / 3))


def delivery(lines, family):
    """Combine unlike units using their original contact time, before automation."""
    reference = {r["id"]: r["paid_h"] + r["volunteer_h"] for r, _ in contracts()[1]}
    def volume(key):
        return fsum(reference[r["activity"]] * float(r[key]) for r in lines if r["family"] == family)
    ordered = volume("ordered")
    return min(1, volume("delivered") / ordered) if ordered else 0


def indicators(y, programme, services, previous, *, effect=1):
    """A conditional progress test. None of these values enters population, GDP or credit."""
    check(effect, "outcome response", 0, 1)
    def value(k):
        return float(y.get(k) or 0)

    def last(k):
        return float(previous[k]) if previous else 0

    # Constant GNI/GDP and PPP conversion apart from modelled primary flows.
    # Principal, remittances of capital and new IQD are not national income.
    net = (value("annual_real_gdp_bn") - value("foreign_returns_bn")
           - value("bridge_interest_bn") + value("outward_income_bn"))
    income = IRAQ["gni_ppp"] * max(0, net) / value("residents_m") / (OPEN.gdp / OPEN.pop)
    care, learning = (delivery(services, k) for k in ("care", "learning"))
    readiness = min(float(programme[k]) for k in ("water_fulfilled", "service_funded", "covered"))
    # Both types of premises have to be in operation. Targets describe
    # incremental capacity, not the percentage of people who attend.
    def reach(first, second):
        return min(1, *(value("open_" + site) / SITES[site] for site in (first, second)))

    health = reach("clinics", "beds") * min(readiness, care)
    education = reach("schools", "campuses") * min(readiness, learning)
    # Progress is earned a year later. A three-year lag makes adult
    # attainment slower than school access. None is an estimated elasticity.
    progress = dict(
        life_years=last("health_progress") + last("health_delivery") / N,
        expected_school_years=last("school_progress") + last("education_delivery") / N,
        mean_school_years=last("adult_progress") + last("education_two_years_ago") / N,
    )
    def scenario(share):
        return {k: IRAQ[k] + (GOALS[k] - IRAQ[k]) * min(1, v) * share for k, v in progress.items()}

    levels = scenario(effect)
    scores = indices(**levels, gni_ppp=income)
    return dict(
        care_delivery=care, learning_delivery=learning, health_delivery=health,
        education_delivery=education, prior_education=last("education_delivery"),
        education_two_years_ago=last("prior_education"),
        health_progress=progress["life_years"], school_progress=progress["expected_school_years"],
        adult_progress=progress["mean_school_years"], gni_ppp_proxy=income,
        hdi_income_only=indices(**scenario(0), gni_ppp=income)["hdi"],
        hdi_half_response=indices(**scenario(0.5), gni_ppp=income)["hdi"],
        hdi_conditional=scores.pop("hdi"), **scores, **levels,
        hdi_goal=GOALS["hdi"],
    )
