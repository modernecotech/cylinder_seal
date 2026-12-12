"""Render the household analysis for the published eight-rule experiment."""

import sys

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from household import ROOT
from household.analyse import read
from sweep import brief as layout
from sweep.brief import (
    BOLD,
    FULL,
    PAPER,
    SEA,
    SLATE,
    M,
    box,
    callout,
    note,
    page,
    table,
    text,
    title,
)


def draw(target):
    layout.c = c = Canvas(target, pagesize=A4, invariant=1, pageCompression=1)
    layout.SOURCE = "https://github.com/modernecotech/cylinder_seal/tree/main/national/household"
    c.setTitle("Iraq | Who can cover household spending?")
    c.setAuthor("Cylinder Seal")
    ref = {
        r["rule"]: r for r in read(ROOT / "data/reference.csv") if r["package"] == "Local livelihoods"
    }
    effect = {
        r["rule"]: r
        for r in read(ROOT / "data/changes.csv")
        if r["cell"] == 0 and r["package"] == "Local livelihoods"
    }
    assert len(ref) == 8 and len(effect) == 7
    page(
        1,
        "01    /    Policy comparison",
        "Who can cover household spending?",
        "Two ways of redistributing the same transfer budget produced almost identical national results. Who lost spending power depended on which rule was used.",
    )
    title(170, "Follow the money in the Local livelihoods programme")
    note(
        195,
        "Each area starts with an assumed equal transfer per resident. The fixed rule shifts 5% of the area's household transfers from its higher to its lower income group. The conditional rule caps this shift at what the higher group can spare from current income and the lower group still needs after savings.",
    )
    keys = [
        ("Payments redirected", "redirect_m"),
        ("Lower income", "change_lower_gap_m"),
        ("Middle income", "change_middle_gap_m"),
        ("Higher income", "change_higher_gap_m"),
        ("All groups", "change_gap_m"),
    ]
    table(
        265,
        ["Reference, USD millions", "Fixed rule", "Conditional rule"],
        [FULL - 246, 113, 133],
        [
            [label, *[f"{effect[k][field]:+,.3f}" for k in ("redirect", "guarded")]]
            for label, field in keys
        ],
        height=25,
    )
    note(
        439,
        "The first row is the amount shifted. The following rows show changes in unfunded spending against the same regional case without a shift. A minus sign means less was left unfunded. Totals are undiscounted constant model dollars over 2027-2051.",
        size=10,
    )
    title(508, "Why the national total hardly distinguishes the two")
    note(
        533,
        "About $9.32bn of additional relief for the lower group under the fixed rule was offset by a larger shortfall for the higher group. The conditional rule drew on income that would otherwise have been saved. Later changes in fees and earnings still affected every group.",
    )
    callout(
        629,
        "What remains unresolved",
        "Even the conditional case left $1,102.66bn of target spending unfunded across 25 years. This is a gap between assumed receipts and a survey-based target. The calculation cannot tell how much families actually borrowed or how much it would cost to eliminate poverty.",
        h=106,
    )
    c.showPage()

    page(
        2,
        "02    /    Evidence",
        "Why the survey figures differ",
        "Households can use housing without paying rent. The survey also asks about the rental value of owner-occupied housing when measuring income.",
    )
    title(171, "Four ways to read the 2024 survey")
    values = list(read(ROOT / "data/coverage.csv"))
    table(
        192,
        ["IQD per person per month", "Income", "Spending", "Difference"],
        [FULL - 260, 83, 87, 90],
        [
            [name, *[f"{r[k]:,.0f}" for k in ("income_iqd", "target_iqd", "difference_iqd")]]
            for name, r in zip(
                [
                    "Ministry release",
                    "Detailed market-price tables",
                    "Remove rent from spending",
                    "Remove rent from both sides",
                ],
                values[:4],
                strict=True,
            )
        ],
        height=27,
    )
    note(
        350,
        "The first two rows are estimates from the same survey round with different measurement bases. The last two are sensitivities. Subtracting IQD 33,900 in imputed rent from both sides leaves the difference unchanged. The IQD 4,000 actual rent component stays in spending.",
        size=10.3,
    )
    title(426, "Can all public payments fit inside these receipts?")
    note(
        451,
        "Under the last row, applying the national income figure to 46.12 million residents gives IQD 92.70 trillion a year. Count salaries and pensions of IQD 78.60 trillion once and only IQD 14.10 trillion remains for private earnings and transfers combined.",
    )
    note(
        525,
        "At most 51.27% of the central transfer line fits before implied private earnings turn negative. The regional test puts 40% in household cash. The government still pays the other 60% to an unclassified account. No benefit is assumed for that amount.",
    )
    callout(
        626,
        "An accounting limit, conditional on the definition",
        "The model rejects assigning the entire transfer line to households under this definition. Neither the 40% assumption nor the calculated ceiling describes measured incidence. Matching payment records to survey definitions is a priority before policy use.",
        h=108,
    )
    note(
        764,
        "Sources    Ministry release, IHSES-III tables 8-1, 10 and 10-1, and the field manual. See linked evidence.",
        size=9,
    )
    c.showPage()

    page(
        3,
        "03    /    Regional accounts",
        "Who can draw on savings?",
        "Separating accounts reveals why a national spending ratio can hide gaps. The model follows three income groups in each of 18 census areas. Their starting savings total $3.2bn.",
    )
    title(168, "How the same national budget translates into services")
    table(
        191,
        ["Local livelihoods", "2027 gap ($bn)", "2051 savings ($bn)", "Care place-years"],
        [FULL - 321, 97, 115, 109],
        [
            [
                name,
                f"{ref[k]['gap_2027_m'] / 1000:,.3f}",
                f"{ref[k]['closing_m'] / 1000:,.3f}",
                f"{ref[k]['care_place_years']:,.0f}",
            ]
            for name, k in [
                ("National pool", "matched"),
                ("Three national groups", "bands"),
                ("54 separate accounts", "regional"),
                ("Conditional shift", "guarded"),
            ]
        ],
        height=26,
    )
    note(
        345,
        "In this reference case, the national pool and three separate national groups produce the same total gap. The allocation by income differs. Keeping each area's savings separate reduces total purchases and leaves some groups accumulating cash.",
        size=10.5,
    )
    title(420, "Where conditional shifts occurred")
    cells = [
        r
        for r in read(ROOT / "data/areas.csv")
        if r["rule"] == "guarded" and r["package"] == "Local livelihoods" and r["redirect_m"] > 0
    ]
    assert len(cells) == 3
    for n, r in enumerate(cells):
        y = 441 + 29 * n
        text(M, y + 12, r["area"], 10.5, BOLD, SLATE)
        box(M + 85, y, 320, 15, PAPER)
        box(M + 85, y, 320 * r["redirect_m"] / 600, 15, SEA)
        text(M + FULL, y + 12, f"${r['redirect_m']:,.2f}m", 11, BOLD, SEA, True)
    note(
        553,
        "Only these three areas met both conditions. The result depends on applying the same synthetic income bands to different survey averages. It cannot identify individual donors, recipients or places that should lose funding.",
        size=10.4,
    )
    callout(
        632,
        "Why childcare changes a year later",
        "Only purchases actually funded this year support demand for next year's services. The two regional rules both start at 2,141 paid care places. In 2028 the conditional shift supports 3,422 places versus 3,420 without a shift. A place used for one year counts as one place-year.",
        h=106,
    )
    c.showPage()

    page(
        4,
        "04    /    Stress tests",
        "What survived the stress tests?",
        "Five programmes, eight accounting or payment rules and 129 economic settings produced 5,160 runs. One setting is the reference. The other 128 cross seven assumptions.",
    )
    title(168, "Every rule comparison holds the environment fixed")
    note(
        192,
        "The five choices are Continuation, Maintenance, Local livelihoods, Cooling with People & culture, and Storage with Trade and reuse. Each intervention has a $130m annual programme cap and a separate $480m service contract limit inside the existing $1bn allocation.",
    )
    summary = {r["rule"]: r for r in read(ROOT / "data/summary.csv") if r["package"] == "All"}
    table(
        266,
        ["Median change over 25 years", "Fixed shift", "Conditional shift"],
        [FULL - 236, 108, 128],
        [
            [
                name,
                *[
                    f"{summary[k]['median_change_' + field]:+,.{places}f}"
                    for k in ("redirect", "guarded")
                ],
            ]
            for name, field, places in [
                ("Lower group shortfall ($m)", "lower_gap_m", 2),
                ("Higher group shortfall ($m)", "higher_gap_m", 5),
                ("Total shortfall ($m)", "gap_m", 2),
                ("Employment (job-years)", "job_years", 2),
            ]
        ],
        height=25,
    )
    note(
        416,
        "Across 640 comparisons per rule, both rules reduced total unfunded spending in every case. Neither rule changed which interventions protected services. The conditional rule still increased the higher group's cumulative gap in 384 cases, by at most $41,000, after other economic effects.",
        size=10.4,
    )
    title(501, "How much depends on the accounting boundary?")
    note(
        526,
        "Separating the 54 accounts increased the median gap by $6.40bn relative to three national groups. Varying the assumed household share of public transfers from 40% to 50% changed the residual assigned to private earnings. It left spending unchanged in these runs because the same total income was held fixed.",
    )
    callout(
        639,
        "What to verify before choosing a policy",
        "Match cash and in-kind income to expenditure, confirm savings and debt by household, check transfer eligibility and test local service demand. The seven stress dimensions cover oil, water, power losses, port space, bank funding, technicians and capital costs. Counts carry no probability.",
        h=113,
    )
    c.showPage()
    c.save()


if __name__ == "__main__":
    draw(sys.argv[1])
