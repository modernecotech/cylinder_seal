"""Rebuild the national human development objective and conditional provider budgets."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import ceil, fsum

import makers
from iraq.life import attainment, replay
from iraq.life.human import HDI_GOAL, IRAQ, LAST_FLOOR, NORWAY, NORWAY_STRESS, REFERENCE, indices
from iraq.life.security import assess
from national_statements import grid, replace_tables
from render_readme import BLUE, GRID, MUTED, ROOT, RUST, TEAL, Figure, table
from supply_response import RATE

BASE = "Original contracts"
REDIRECT = "Existing envelope redirected"
PLAN = "Orders for operating sites"
HALF = "Half provider availability"
LOWER = "One in four adults"
SLOW = "Later start"
HEALTH = "Half health response"
NONE = "No extra health response"
STUDY = "No adult completions"
EVENING = "One extra rotation"
COST = "Higher costs"
ACCESS = "Lower completion"
OFF = "No additional providers"
STANDARD = "Lower participation and completion"


def cases():
    yield BASE, .02, {}
    yield REDIRECT, .02, {}
    for k in (4, 8, 12, 16, 20, 24):
        yield f"Domestic offer {k}%", k/100, {}
    for name, change in (
        (PLAN, {}),
        (HALF, dict(provider_share=.5)), (LOWER, dict(adult_uptake=.25)),
        (HEALTH, dict(life_gain=.25)), (NONE, dict(life_gain=0)), (STUDY, dict(completion=0)),
        (ACCESS, dict(completion=.75)), (EVENING, dict(additional_shifts=1)),
        (SLOW, dict(first=2040)), (COST, dict(study_year_usd=1050, annual_health_usd=120)),
        (OFF, dict(provider_share=0)), (STANDARD, dict(adult_uptake=.5, completion=.9)),
    ):
        yield name, .02, dict(tender=True, **change)


def trial(case):
    name, share, change = case
    t = makers.terms(makers.PILOT)
    p = t["policy"]
    rule = p["attainment"] = attainment.terms() | dict(adult_uptake=.55, completion=.95) | change
    if name == BASE:
        rule["provider_share"] = 0
    elif not rule["tender"]:
        p["prosperity"]["weights"] = dict(environment=.10, culture=.10, science=.65, technology=.15)
    p["prosperity"]["local_share"] = share
    r = replay(**t)
    score = assess(r)
    rows = []
    checks = list(makers.provision_checks(r))
    for i, (y, a) in enumerate(zip(r["national"][1:], r["programme_attainment"], strict=True)):
        period = checks[12*i:12*(i+1)]
        rows.append(dict(case=name, **a, domestic_offer=share, **rule, purchases_usd=y["annual_household_use_per_resident_usd"],
                         sites_schools=y["open_schools"], sites_clinics=y["open_clinics"],
                         basic_gaps=sum(not m["minimum_without_pay"] for m in period),
                         wider_gaps=sum(not m["provision_met"] for m in period),
                         closing_fx_bn=y["closing_fx_bn"], domestic_science_share=p["prosperity"]["weights"]["science"],
                         teaching_posts=(a["returning_m"]+a["youth_enrolled_m"])*1e6/30,
                         health_posts=a["health_reach_m"]*1000))
    totals = {"total_"+k: fsum(a[k] for a in rows) for k in
              ("study_cost_m", "health_cost_m", "paid_iqd_tn", "assigned_iqd_tn", "completions_m", "basic_gaps", "wider_gaps")}
    first = next((r["year"] for r in rows if r["clears_goal"]), None)
    return dict(rows[-1], **totals, first_goal=first, timing=score["timing_test_passed"],
                access_verified=score["universal_access_verified"], min_fx_bn=score["minimum_timing_margin_bn"]), rows


def compare(jobs):
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(trial, cases()))


def chart(paths):
    f = Figure(510, "IRAQ    /    HUMAN DEVELOPMENT    /    2027–2050",
               "What would it take to exceed Norway?",
               "Conditional HDI under additional paid health and schooling contracts, reduced provider "
               "availability and the original programme. The 2050 benchmark is a stress test.")
    f.key(48, 115, "Additional services", TEAL, "line")
    f.key(301, 115, "Half provider availability", BLUE, "line")
    f.key(602, 115, "Original contracts", RUST, "line")

    def x(year):
        return 92 + (year-2027)*737/23

    def y(value):
        return 415 - (value-.68)*825

    for v in (.70, .80, .90, HDI_GOAL):
        goal = v == HDI_GOAL
        f.line([(92, y(v)), (829, y(v))], MUTED if goal else GRID, 1.5, "5 5" if goal else "none")
        f.text(79, y(v)+5, f"{v:.3f}", 16, MUTED, 400, "end")
    f.text(112, y(HDI_GOAL)+23, "Planning test for 2050", 16, MUTED, 600)
    for year in (2027, 2030, 2035, 2040, 2045, 2050):
        f.text(x(year), 442, year, 16, MUTED, 400, "middle")
    for name, color in ((BASE, RUST), (HALF, BLUE), (PLAN, TEAL)):
        rows = paths[name]
        f.line([(x(r["year"]), y(r["hdi"])) for r in rows], color, 3)
        v = rows[-1]["hdi"]
        f.text(846, y(v)+6, f"{v:.3f}", 19, color, 700)
    f.text(32, 486, f"Norway scored {NORWAY['hdi']:.3f} in 2025. The dashed line allows for further progress. "
           "Actual outcomes remain unknown.", 16, MUTED)
    return f.svg()


def publish(data):
    cases = {s["case"]: s for s, _ in data}
    paths = {s["case"]: rows for s, rows in data}
    plan, base = cases[PLAN], cases[BASE]
    paths2050 = grid(
        ["National scenario", "HDI", "Life years", "Expected years", "Adult years", "Use per person $",
         "Wider gaps", "FX timing"],
        [[name, f'{a["hdi"]:.4f}', f'{a["life_years"]:.2f}', f'{a["expected_school_years"]:.2f}',
          f'{a["mean_school_years"]:.2f}', f'{a["purchases_usd"]:,.0f}', int(a["total_wider_gaps"]),
          "Pass" if a["timing"] else "Fail"] for name, a in cases.items()])
    rows = paths[PLAN]
    timeline = grid(
        ["Year", "Paid IQD tn", "Assigned IQD tn", "Health reach m", "Additional students m",
         "Adult learners m", "Adult years completed m", "Life years", "Adult mean years", "HDI"],
        [[r["year"], *(f'{r[k]:,.2f}' for k in ("paid_iqd_tn", "assigned_iqd_tn", "health_reach_m",
                                              "youth_enrolled_m", "returning_m", "completions_m",
                                              "life_years", "mean_school_years")), f'{r["hdi"]:.4f}'] for r in rows])
    reference_max = indices(**REFERENCE, gni_ppp=75000)["hdi"]
    role_year = next(r["year"] for r in rows if r["paid_iqd_tn"])
    first = next(r["year"] for r in rows if r["above_last_observation"])
    budget = cases["Domestic offer 16%"]
    brief = f"""**Iraq should exceed Norway’s Human Development Index by 2050.** [UNDP’s 2025 figures](https://hdr.undp.org/sites/default/files/2026_HDR/HDR26_Statistical_Annex_HDI_Table.pdf) put Iraq at {IRAQ['hdi']:.3f} and Norway at {NORWAY['hdi']:.3f}. Allowing for further progress in Norway gives a planning test of **{HDI_GOAL:.3f}**. The actual comparison will require both countries’ 2050 results.

[The national health and education plan](national/HDI.md) tests what it would take. The existing workshop and culture case reaches {base['hdi']:.3f}. An ambitious expansion reaches **{plan['hdi']:.3f}** if life expectancy reaches {plan['life_years']:.1f} years and {plan['completions_m']:.1f} million adults complete a recognised year of study in 2050. Half the assumed provider availability yields {cases[HALF]['hdi']:.3f}. This assumes 55% annual participation among adults aged 25+, 95% completion and substantial health gains. The higher score still leaves {plan['total_wider_gaps']:.0f} months with gaps in wider provision over the transition. Families need both a high national standard and access to essentials from day one."""
    guide = f"""# Exceed Norway’s human development by 2050

Make healthy lives, education and material security national priorities. Publish the results alongside household access, choice and time. A high national average can coexist with a family unable to get medicine, reach school or find a home.

**The country comparison is open.** [UNDP’s 2026 statistical annex](https://hdr.undp.org/sites/default/files/2026_HDR/HDR26_Statistical_Annex_HDI_Table.pdf) reports **{IRAQ['hdi']:.3f} for Iraq and {NORWAY['hdi']:.3f} for Norway** in 2025. The first higher three-decimal score is {LAST_FLOOR:.3f}. The objective is to exceed Norway in **2050**. Compare both countries in the same UNDP release. A tie fails and an absent result stays unknown.

![National HDI through 2050 with original contracts, additional health and schooling services, and fewer available providers](../docs/diagrams/iraq-attainment.svg)

[Annual national accounts](../docs/data/iraq-attainment-annual.csv) · [All {len(data)} cases](../docs/data/iraq-attainment-cases.csv) · [Population inputs](iraq/life/data/iraq_schooling_population.csv) · [National funding mechanism](iraq/life/prosperity.py)

## Give Norway room to improve

The [UNDP trend table](https://hdr.undp.org/sites/default/files/2026_HDR/HDR26_Statistical_Annex_HDI_Trends_Table.pdf) reports Norway at {NORWAY['hdi_2000']:.3f} in 2000. Its remaining distance from 1 fell from {1-NORWAY['hdi_2000']:.3f} to {1-NORWAY['hdi']:.3f} in 25 years. Repeating that fraction of progress gives a **scenario of {NORWAY_STRESS:.3f} in 2050**. We use **{HDI_GOAL:.3f}** as a planning test and report the remaining gap in each national run with HDI data. This is a sensitivity. Refresh the benchmark with new observations. If Norway achieves 0.995, a published Iraqi score of 0.995 would tie.

The earlier model aimed at 0.800. Its assumed outcomes of 80 life years, 16 expected school years and 11 adult school years could yield at most **{reference_max:.3f}** even at the highest income index. Those assumptions remain available for comparison. The [UNDP method](https://hdr.undp.org/sites/default/files/2025_HDR/HDR25_Technical_Notes.pdf#page=3) uses life expectancy at birth, expected schooling at entry, mean completed schooling among adults aged 25 or older and log GNI per person at purchasing power parity. Income above 75,000 international dollars adds no further index points. Real output and the digital dinar have no corresponding ceiling.

## How demanding is the test?

| Measure | Iraq in 2025 | Norway in 2025 | Original contracts in 2050 | Additional orders in 2050 |
| --- | ---: | ---: | ---: | ---: |
| Life expectancy at birth | {IRAQ['life_years']:.2f} | {NORWAY['life_years']:.2f} | {base['life_years']:.2f} | {plan['life_years']:.2f} |
| Expected school years | {IRAQ['expected_school_years']:.2f} | {NORWAY['expected_school_years']:.2f} | {base['expected_school_years']:.2f} | {plan['expected_school_years']:.2f} |
| Mean years completed, ages 25+ | {IRAQ['mean_school_years']:.2f} | {NORWAY['mean_school_years']:.2f} | {base['mean_school_years']:.2f} | {plan['mean_school_years']:.2f} |
| GNI per person, 2021 PPP dollars | {IRAQ['gni_ppp']:,.0f} | {NORWAY['gni_ppp']:,.0f} | {base['gni_ppp_proxy']:,.0f} proxy | {plan['gni_ppp_proxy']:,.0f} proxy |
| HDI | {IRAQ['hdi']:.3f} | {NORWAY['hdi']:.3f} | {base['hdi']:.3f} | {plan['hdi']:.3f} |

With the other two dimensions held at the expanded case values, Iraq needs at least **{ceil(plan['required_life_years']*100)/100:.2f} years of life expectancy** or, when solving for adult education instead, **{ceil(plan['required_adult_years']*100)/100:.2f} mean completed years** to reach {HDI_GOAL:.3f}. These are separate calculations. An empty requirement in the CSV means the other dimensions are too low for that change alone to work. Neither threshold enters the service or outcome calculation.

The expanded scenario first passes Norway’s published 2025 score in {first} and the planning test in {plan['first_goal']}. Its assumed gains demand independent testing. Estimated staff requirements in 2050 are **{plan['teaching_posts']:,.0f} teaching posts** at 30 learners per post and **{plan['health_posts']:,.0f} health posts** at one per thousand people reached. These are planning requirements within the quotes. No provider register demonstrates this supply, and they add no separate payroll, employment or GDP to the accounts.

## A resident’s route through the plan

* **From 2027** protect housing, food, water, electricity and everyday services independently of work. Offer evening places, travel assistance, disability access, childcare and recognition of interrupted schooling. Obtain facility timetables, instructor credentials, clinic rotas, examination rules and local prices. Existing providers could start earlier if spare capacity is demonstrated. This calculation credits only the incremental sites recorded by the national build.
* **When local sites open** invite providers to offer full-year places. Share school buildings across the regular day and two additional rotations. Test AI-assisted Arabic and Kurdish lessons, offline learning, independent examinations, supervised practical work and access to laboratories. Participation is voluntary. A recorded hour of tutoring, an online badge or a paid shift never counts as a completed year.
* **For health** connect local primary care and referral teams with equipped hospitals, safe water, reliable power, transport, medicine supply and prevention. Use automated scheduling, diagnostics support and equipment maintenance where tested. Measure waiting times, avoidable deaths, medicine availability and life expectancy from independent records. No spending invoice proves that mortality fell.
* **At each annual review** publish age-specific enrolment, accredited completions, staff vacancies, regional access and service quality alongside the accounts. Protect the basic domestic order when providers are unavailable. Compare proven outcomes across places before repeating tenders.

## What the country pays for

Start with the [workshop and culture pilot](MAKERS.md). Keep population, housing, industry, equipment, trade and resident rules fixed. The new domestic bids enter the same monthly settlement as other public contracts. Providers quote against operating schools, campuses, clinics and equipped beds. They use available local capacity, cash and flexible investment after protected commitments. The existing programme pays the additional component once under science. It cannot also fund machinery design or earn a second claim. No extra export sale, dividend, loan or currency issue is created by scoring HDI.

In the site-based case, new payments begin in **{role_year}**. Over 2027–2050 the programme pays **{plan['total_paid_iqd_tn']:,.1f} trillion IQD**, of which {plan['total_assigned_iqd_tn']:,.1f} trillion supports complete service packages. The difference covers unused or incomplete contracted capacity and earns no credit. Quotes assume local provision at $80 equivalent per person-year for additional health services and $700 per learner-year in constant 2024 prices. The national plan already pays for buildings and basic services. No additional imported equipment is priced in these bids. Obtain separate FX quotes, clinical and teaching qualifications, staffing, energy and materials evidence before relying on this result.

Average annual household purchases in 2050 move from ${base['purchases_usd']:,.0f} to ${plan['purchases_usd']:,.0f} per resident. Wider shortfalls over the whole period move from {base['total_wider_gaps']:.0f} to {plan['total_wider_gaps']:.0f} months. The basic order passes all 288 months. Universal access remains unverified. A modelled HDI pass alone cannot close this gap.

{timeline}

The annual payment includes spare contracted capacity. Assigned amounts count the smaller of the physical service offer, assumed provider availability and what every month can fund. A later payment cannot repair a missed month. Student numbers are additional full-year enrolments among ages 5–24. The completion column counts additional school years, so a person progressing through several grades appears in several years.

## Challenge the assumptions

{paths2050}

All rows use the full country. Scores, life expectancy, schooling and purchases refer to 2050. Wider gaps count months with any shortage of basics, housing, power, water, care or services over 2027–2050. The FX test checks the timing of protected commitments, even when the closing balance looks adequate.

**How much depends on funding design?** The fixed-share alternatives redirect 65% of the existing public partnership budget to science, leaving 15% for technology and 10% each for environment and culture. Only the domestic-only science portion can fund the additional services. The domestic offer is the proposed fraction of flexible domestic investment available for local public contracts. The existing offer is 2%. At 16% the score reaches {budget['hdi']:.4f} but purchases fall to ${budget['purchases_usd']:,.0f}. Orders for operating sites retain the ordinary programme and buy extra places against actual site capacity instead. Fixed-share paid amounts in the CSV describe the whole eligible domestic science budget. Other science work retains any unassigned balance in those cases.

**What has to be true?** The ambitious case assumes 55% of adults aged 25+ seek a formal year of study each year, 95% complete, and a full year of additional health coverage adds half a year of life expectancy the following year over the reference response. These are unusually strong hypotheses. The lower combined test uses 50% participation and 90% completion. Other cases halve provider availability or the health response, vary completion to 75%, test one extra rotation, delay opening until 2040 or increase both unit prices by 50%. We chose the high participation and completion assumptions to test the effort required after the lower combination missed the planning score. The rates have no demonstrated national uptake. Neither future Norwegian performance nor the Iraqi outcomes are established by these simulations.

## Check the calculation

The [UNDP time series](https://hdr.undp.org/sites/default/files/2026_HDR/HDR26_Composite_indices_complete_time_series.csv) supplies unrounded starting components. The [UN World Population Prospects 2024 medium series](https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_PopulationByAge5GroupSex_Medium.csv.gz) supplies Iraq's annual populations. Sum both-sex headcounts for Iraq from 2026–2050 across all five-year bands, ages 5–24, 20–24 and 25+ separately. Scale each share to the same national population used in settlement.

The [calculation](iraq/life/attainment.py) approximates expected school years by adding incremental enrolments divided by one twentieth of the population aged 5–24, up to 18 for the index. It needs observed age-specific enrolment to validate that approximation. Track the extra years completed by adults, carrying forward the share of the prior adult population still represented after entry at 25, estimated at one fifth of ages 20–24. New entrants bring no supplementary adult credit. This assumes proportionate exits and no duplicate grades. It cannot demonstrate unique individual completions. The health sensitivity counts funded reach with a one-year lag. Neither mortality nor schooling changes the population projection. The same [income proxy](../docs/iraq-human-development.md#put-health-and-education-beside-income) applies to every case.

Run `python3 -B scripts/attainment.py --check` to replay {len(data)} national cases and {len(data)*288:,} months. Omit `--check` to rebuild this guide, the chart, the national record summary and both CSVs.
"""
    return {
        "NATIONAL_RECORD.md": replace_tables((ROOT/"NATIONAL_RECORD.md").read_text(), {"attainment": brief}),
        "national/HDI.md": guide,
        "docs/diagrams/iraq-attainment.svg": chart(paths),
        "docs/data/iraq-attainment-annual.csv": table([row for _, rows in data for row in rows]),
        "docs/data/iraq-attainment-cases.csv": table([s for s, _ in data]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = compare(args.jobs)
    for path, text in publish(data).items():
        file = ROOT/path
        if args.check:
            if not file.is_file() or file.read_text() != text:
                raise SystemExit("Stale national HDI comparison in " + path)
        else:
            file.write_text(text)
    print(len(data), "national HDI comparisons,", len(data)*288, "monthly settlements")
