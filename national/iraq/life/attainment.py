"""Test additional public health and formal schooling contracts against national deliveries."""

import csv
from math import fsum

from inputs.transition import require
from .catalogue import DATA, OPEN, WORKS, check
from .fieldwork import record
from .human import HDI_GOAL, IRAQ, NORWAY, NORWAY_STRESS, SITES, ahead, indices

# WPP 2024 medium, Iraq, both sexes. Scale age shares to the exact national run.
with (DATA / "iraq_schooling_population.csv").open() as f:
    AGE = {int(r["year"]): {k: int(n) for k, n in r.items()} for r in csv.DictReader(f)}
SCHOOL_PLACES = int(next(a["unit"] for a in WORKS if a["id"] == "schools").split("-")[0])


def terms():
    """Stress assumptions, pending provider bids, accreditation and measured outcomes."""
    return dict(annual_health_usd=80, study_year_usd=700, additional_shifts=2,
                adult_uptake=.5, completion=.9, provider_share=1, life_gain=.5, first=2027, tender=False)


def validate(rule):
    record(rule, " ".join(terms()))
    require(type(rule["tender"]) is bool, "invalid tender policy")
    for k in ("annual_health_usd", "study_year_usd"):
        require(check(rule[k], k) > 0, "missing annual cost")
    for k in ("adult_uptake", "completion", "provider_share"):
        check(rule[k], k, 0, 1)
    check(rule["additional_shifts"], "additional school rotations")
    check(rule["life_gain"], "conditional life expectancy response")
    check(rule["first"], "programme opening", OPEN.year + 1, integer=True)


def threshold(life, expected, income, score=HDI_GOAL):
    """Minimum adult attainment to reach a raw score. None means even 15 years falls short."""
    check(score, "HDI threshold", 0, 1)
    values = indices(life, expected, 15, income)
    if score == 0:
        return 0
    if values["hdi"] < score:
        return None
    combined = score**3/(values["health_index"]*values["income_index"])
    return max(0, 30*(combined-values["education_index"]+.5))


def population(year, residents_m):
    r = AGE[year]
    factor = residents_m / r["total"]
    return tuple(r[k]*factor for k in ("age_25_plus", "age_20_24", "age_5_24"))


def tender(year, people, available, rule):
    """Quote annual service places using only sites already operating this month."""
    if year < rule["first"]:
        return 0
    residents = people / 1e6
    adults, _, students = population(year, residents)
    def reach(a, b):
        return min(1, available[a]/SITES[a], available[b]/SITES[b])
    health = residents*reach("clinics", "beds")
    seats = reach("schools", "campuses")*SITES["schools"]*SCHOOL_PLACES*rule["additional_shifts"]/1e6
    youth = students/20*max(0, 18-IRAQ["expected_school_years"])
    places = min(seats, youth+adults*rule["adult_uptake"])
    return (health*rule["annual_health_usd"] + places*rule["study_year_usd"])*rule["provider_share"]/12


def account(years, months, rule, science_share, rate):
    """Use a subset of existing domestic invoices. Neither credit nor output is issued here."""
    validate(rule)
    check(science_share, "science share", 0, 1)
    require([r["year"] for r in years] == list(range(2027, 2051)) and len(months) == 288,
            "need all national years and months")
    prior, _, _ = population(OPEN.year, OPEN.pop)
    stock = exposure = 0
    results = []
    for i, y in enumerate(years):
        year, residents = y["year"], y["residents_m"]
        adults, entering, students = population(year, residents)
        # Departures remove the mean supplementary attainment of departing adults.
        # New 25-year-olds bring no incremental adult credits. Formal youth study
        # affects enrolment only, never a second entry in the adult account.
        retained = stock * min(1, max(0, adults-entering/5)/prior)
        prior = adults
        period = months[12*i:12*(i+1)]
        require([(r["year"], r["month"]) for r in period] == [(year, j) for j in range(1, 13)],
                "incomplete monthly contract calendar")
        invoices = [r["attainment_m"] if rule["tender"] else r["partnership_domestic_m"]*science_share
                    for r in period]
        # One full-year place needs twelve paid instalments. No pooling
        # earnings from later months to cover an unfunded earlier service.
        budget = 12 * min(invoices)
        provision = min(y["health_delivery"], y["target_health_delivery"])
        health = residents*provision
        seats = SITES["schools"]*SCHOOL_PLACES/1e6 * y["education_delivery"]*rule["additional_shifts"]
        # Equal-size annual grades approximate the enrolment ratio. Additional
        # places address the gap to 18 years before adult returners use the balance.
        youth = min(seats, students/20 * max(0, 18-y["expected_school_years"]))
        demand = adults*rule["adult_uptake"]
        returning = min(demand, seats-youth)
        requested = health*rule["annual_health_usd"] + (youth+returning)*rule["study_year_usd"]
        fill = min(rule["provider_share"], budget/requested) if requested and year >= rule["first"] else 0
        health *= fill
        youth *= fill
        returning *= fill
        completed = returning*rule["completion"]
        health_cost = health * rule["annual_health_usd"]
        study_cost = (youth+returning) * rule["study_year_usd"]
        paid = health_cost+study_cost
        for r, allocation in zip(period, invoices, strict=True):
            require(0 <= paid/12 <= allocation+1e-7 and allocation <= r["science_m"]+1e-7
                    and allocation <= r["partnership_local_m"]+1e-7, "public contract already committed")
        require(youth+returning <= y["open_schools"]*SCHOOL_PLACES/1e6*rule["additional_shifts"]+1e-6
                and completed <= adults and health <= residents, "unavailable population or sites")
        stock = retained+completed
        mean = y["mean_school_years"] + stock/adults
        expected = y["expected_school_years"] + 20*youth/students
        # Health responds the following year. This is a sensitivity, never
        # a life table estimate or an input to demographic growth.
        life = y["life_years"] + exposure*rule["life_gain"]
        income = y["gni_ppp_proxy"]
        scores = indices(life, expected, mean, income)
        score = scores.pop("hdi")
        needed = threshold(life, expected, income)
        required_health = HDI_GOAL**3 / (scores["education_index"]*scores["income_index"])
        min_life = 20+65*required_health if required_health <= 1 else None
        results.append(dict(
            year=year, residents_m=residents, adults_25_plus_m=adults, ages_5_24_m=students,
            opening_extra_years_m=retained, returning_m=returning, completions_m=completed,
            recognised_stock_m=stock, school_places_m=seats, youth_enrolled_m=youth,
            health_reach_m=health, exposure_years=exposure, domestic_science_m=fsum(invoices),
            sustained_budget_m=budget, health_cost_m=health_cost, study_cost_m=study_cost,
            assigned_iqd_tn=paid*rate/1e6, paid_iqd_tn=fsum(invoices)*rate/1e6,
            unassigned_m=max(0, fsum(invoices)-paid),
            life_years=life, expected_school_years=expected, mean_school_years=mean,
            gni_ppp_proxy=income, **scores, hdi=score, hdi_reference=y["hdi_conditional"],
            required_adult_years=needed, required_life_years=min_life,
            gap=max(0, HDI_GOAL-score), clears_goal=score >= HDI_GOAL,
            above_last_observation=ahead(score, NORWAY["hdi"]),
            above_stress=ahead(score, NORWAY_STRESS),
        ))
        exposure += health/residents
    return results
