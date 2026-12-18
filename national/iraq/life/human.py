"""UNDP index arithmetic, separate from illustrative changes in human outcomes."""

from math import fsum, log
from .catalogue import OPEN, WORKS, N, check
from .local_technology import DATA
from .services import care_need, contracts

IRAQ, NORWAY = DATA["iraq"], DATA["norway"]
REFERENCE = DATA["reference_outcomes"]
# Replay the 2000–25 fraction of Norway's remaining distance to 1 over
# the next 25 years as a planning stress. The actual 2050 comparison is open.
LAST_FLOOR = round(NORWAY["hdi"] + .001, 3)
NORWAY_STRESS = round(1 - (1-NORWAY["hdi"])**2 / (1-NORWAY["hdi_2000"]), 3)
HDI_GOAL = round(NORWAY_STRESS + .001, 3)


def ahead(iraq, norway):
    """Compare at UNDP publication precision. Absence of evidence is not a pass."""
    if iraq is None or norway is None:
        return None
    return round(check(iraq, "Iraqi HDI", 0, 1), 3) > round(check(norway, "Norwegian HDI", 0, 1), 3)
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


def opportunities(y, programme, lines, *, care_target=None):
    """Output in equivalent service hours, distinct from people's recorded time."""
    reference = {r["id"]: r["paid_h"] + r["volunteer_h"] for r, _ in contracts()[1]}
    adults = float(programme["working_age"]) + float(programme["older"])
    need = care_need(float(programme["children"]), adults) * 52
    target = need * (contracts()[0]["care"] if care_target is None else care_target)

    def hours(*families):
        return fsum(reference[r["activity"]] * float(r["delivered"])
                    for r in lines if r["family"] in families) / adults

    care = hours("care")
    paid = float(programme["employment"]) * 1600 / adults
    voluntary = float(y["contract_voluntary_h"]) / adults
    return dict(
        care_need_h=need, care_target_h=target, care_provided_h=care,
        care_need_share=care / need, care_target_share=care / target,
        learning_provided_h=hours("learning"), cultural_provided_h=hours("culture", "heritage"),
        civic_provided_h=hours("civic"), paid_h_per_adult=paid,
        voluntary_h_per_adult=voluntary, recorded_h_per_adult=paid + voluntary,
        housing_gap_share=float(y["remaining_gap"]) / (float(y["households_m"]) * 1e6),
    )


def indicators(y, programme, services, previous, *, effect=1, care_target=None):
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

    conditions = opportunities(y, programme, services, care_target=care_target)
    health = reach("clinics", "beds") * min(readiness, care)
    # A smaller order book must not count as better care. The second
    # calculation uses the full demographic target before affordability.
    health_target = reach("clinics", "beds") * min(readiness, conditions["care_target_share"])
    target_progress = last("target_progress") + last("target_health_delivery") / N
    education = reach("schools", "campuses") * min(readiness, learning)
    # Progress is earned a year later. A three-year lag makes adult
    # attainment slower than school access. None is an estimated elasticity.
    progress = dict(
        life_years=last("health_progress") + last("health_delivery") / N,
        expected_school_years=last("school_progress") + last("education_delivery") / N,
        mean_school_years=last("adult_progress") + last("education_two_years_ago") / N,
    )
    def scenario(share):
        return {k: IRAQ[k] + (REFERENCE[k] - IRAQ[k]) * min(1, v) * share for k, v in progress.items()}

    levels = scenario(effect)
    scores = indices(**levels, gni_ppp=income)
    target_life = IRAQ["life_years"] + (REFERENCE["life_years"] - IRAQ["life_years"]) * target_progress * effect
    target_levels = levels | dict(life_years=target_life)
    target_hdi = indices(**target_levels, gni_ppp=income)["hdi"]
    conditional = scores.pop("hdi")
    return dict(
        **conditions, target_health_delivery=health_target, target_progress=target_progress,
        life_years_target=target_life, hdi_care_target=target_hdi,
        care_delivery=care, learning_delivery=learning, health_delivery=health,
        education_delivery=education, prior_education=last("education_delivery"),
        education_two_years_ago=last("prior_education"),
        health_progress=progress["life_years"], school_progress=progress["expected_school_years"],
        adult_progress=progress["mean_school_years"], gni_ppp_proxy=income,
        hdi_income_only=indices(**scenario(0), gni_ppp=income)["hdi"],
        hdi_half_response=indices(**scenario(0.5), gni_ppp=income)["hdi"],
        hdi_conditional=conditional, **scores, **levels,
        hdi_goal=HDI_GOAL, hdi_gap=max(0, HDI_GOAL - conditional),
    )
