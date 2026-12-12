"""Render the reviewed 2027–2051 policy comparison using the published experiment."""

import itertools
import sys
from statistics import median

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from services import ROOT
from services.analyse import read
from sweep import brief as layout
from sweep.brief import (
    AMBER,
    BOLD,
    FULL,
    LINE,
    SEA,
    SLATE,
    H,
    M,
    box,
    callout,
    note,
    page,
    table,
    text,
    title,
)

PROGRAMME = "Local livelihoods"
NAMES = {
    "fixed": "Fixed budget",
    "limited": "15% limit",
    "indexed": "40% limit",
    "brake": "Finance first",
    "both": "Services first",
    "lean": "Fewer service jobs",
}


def series(c):
    rows = [
        r
        for r in read(ROOT / "data/annual.csv")
        if r["package"] == PROGRAMME and r["population"] == "model"
    ]

    def x(year):
        return M + 39 + (FULL - 140) * (year - 2027) / 24

    def y(value):
        return 390 - (value - 180) * 1.33

    for price in range(200, 301, 25):
        box(x(2027), y(price), x(2051) - x(2027), 0.6, LINE)
        text(M + 29, y(price) + 3, f"${price}", 9, BOLD, SLATE, True)
    for year in (2027, 2033, 2039, 2045, 2051):
        text(x(year) - 11, 409, str(year), 9, BOLD, SLATE)
    for key, col in [("fixed", SLATE), ("limited", AMBER), ("indexed", SEA)]:
        pts = [(x(r["year"]), y(r["paid_usd_person"])) for r in rows if r["rule"] == key]
        assert len(pts) == 25
        c.setStrokeColor(col)
        c.setLineWidth(2.25)
        for (a, b), (u, v) in itertools.pairwise(pts):
            c.line(a, H - b, u, H - v)
        u, v = pts[-1]
        c.setFillColor(col)
        c.circle(u, H - v, 3, fill=1, stroke=0)
        text(u + 10, v + 3, NAMES[key], 9, BOLD, col)


def draw(target):
    layout.c = c = Canvas(target, pagesize=A4, pageCompression=1, invariant=1)
    layout.SOURCE = "https://github.com/modernecotech/cylinder_seal/tree/main/national/services"
    c.setTitle("Iraq | What would it cost to keep service spending level per person?")
    c.setAuthor("Cylinder Seal")
    rows = list(read(ROOT / "data/runs.csv"))
    assert len(rows) == 6192
    ref = {
        r["rule"]: r
        for r in rows
        if r["package"] == PROGRAMME and r["population"] == "model" and r["cell"] == 0
    }
    fixed, full = ref["fixed"], ref["indexed"]
    medium = next(
        r
        for r in rows
        if r["population"] == "medium"
        and not r["cell"]
        and r["rule"] == "indexed"
        and r["package"] == PROGRAMME
    )
    page(
        1,
        "01    /    Service budgets",
        "Can services keep pace with population?",
        f"In the reference simulation, annual spending per resident falls from ${fixed['target_usd_person']:.0f} to ${fixed['paid_2051_usd_person']:.0f} by 2051. Keeping it level diverts ${full['cancelled_m'] / 1000:.2f}bn from proposed public works across 25 years.",
    )
    title(167, "Central service payments per resident")
    note(
        189,
        "Constant model USD per year. Each line uses the same population path and Local livelihoods programme. The limits apply to the value of ordinary works eligible for cancellation.",
        size=10,
    )
    series(c)
    table(
        439,
        ["Funding rule", "Paid in 2051", "Works cut, $bn", "Unbudgeted, $bn", "Access in 2051"],
        [FULL - 389, 84, 103, 106, 96],
        [
            [
                NAMES[key],
                f"${r['paid_2051_usd_person']:.2f}",
                f"{r['cancelled_m'] / 1000:.2f}",
                f"{r['unbudgeted_m'] / 1000:.2f}",
                f"{r['access_2051']:.3f}",
            ]
            for key, r in list(ref.items())[:3]
        ],
        height=25,
    )
    note(
        562,
        "Works cut and unbudgeted need are 25-year totals. Unbudgeted need is the part of the per-person target left outside the appropriation. All orders were paid in this reference case. The 15% limit first binds in 2038.",
    )
    note(
        624,
        "Access is a model index from 0 to 1. Water shortages and power interruptions still constrain services even when payments keep up with population. The index cannot establish actual access or quality.",
    )
    callout(
        687,
        "The decision extends beyond the annual $1bn programme",
        "Only uncommitted ordinary works can move. The Baghdad railway and city account, the $1bn programme and existing pay and pension commitments are protected. The value of works that can actually be cancelled needs verification before a budget decision.",
        h=91,
    )
    c.showPage()

    def stress(rule, oil=None, bank=None):
        return [
            r
            for r in rows
            if r["cell"]
            and r["population"] == "model"
            and r["rule"] == rule
            and (oil is None or r["oil"] == oil)
            and (bank is None or r["bank_inflow_m"] == bank)
        ]

    page(
        2,
        "02    /    Cash and commitments",
        "Can invoices be paid on time?",
        "With a 40% limit, 384 of 512 stress comparisons funded the target every month. Only 128 of those also avoided arrears across the wider public budget. All ended with debt above the opening level.",
    )
    title(172, "Where payment failures appear")
    note(
        195,
        "The original population path and four programmes give 128 comparisons in each row. Oil receipts and crude sales fall together for five years in the shock. Bank funding varies throughout the study.",
    )
    group = []
    for oil, bank in [(1, 1800), (0.8, 1800), (1, 1100), (0.8, 1100)]:
        a = stress("indexed", oil, bank)
        assert len(a) == 128
        group.append(
            [
                "Unchanged" if oil == 1 else "Down 20%",
                f"${bank / 1000:.1f}bn",
                str(sum(r["missed_months"] == 0 for r in a)),
                str(sum(r["peak_arrears_m"] < 1e-5 for r in a)),
                f"{median(r['unpaid_months'] for r in a):.0f}",
            ]
        )
    table(
        254,
        ["Oil, 2030-34", "Banks / month", "Target met", "No arrears", "Unpaid months"],
        [FULL - 395, 108, 90, 90, 107],
        group,
        height=25,
    )
    note(
        401,
        "The middle counts cover all 300 months. The last column gives the median number of months with unpaid service bills. Other unpaid bills may accumulate while the service target is met.",
        size=10,
    )
    title(459, "When both oil and bank funding fall")
    options = []
    for key in ("fixed", "indexed", "brake", "both"):
        sample = stress(key, 0.8, 1100)
        options.append(
            [
                NAMES[key],
                *[
                    f"{median(r[k] for r in sample) / 1000:.2f}"
                    for k in ("cancelled_m", "peak_arrears_m", "service_gap_m", "unbudgeted_m")
                ],
            ]
        )
    table(
        480,
        ["Medians, $bn", "Works cut", "Peak arrears", "Unpaid services", "Unbudgeted"],
        [FULL - 391, 90, 98, 110, 93],
        options,
        height=24,
    )
    note(
        622,
        "Finance first cancels 40% of eligible works in a year with an oil shock or opening arrears. Services first funds the per-person target before using the remainder of that same limit to reduce the financing need. Elsewhere it follows the 40% service rule.",
        size=10.3,
    )
    callout(
        688,
        "Paying a late invoice cannot restore a missed month",
        "Peak arrears are a stock. The other columns add flows over 25 years. The cash account delays capital bills first. Switching proposed works into service orders can leave fewer capital bills to absorb a cash shortage, so more service bills go unpaid.",
        h=90,
    )
    c.showPage()

    lean = ref["lean"]
    page(
        3,
        "03    /    Work and household costs",
        "The employment result can reverse",
        "The reference budget pays the same amount for services under two staffing assumptions. With 35 jobs per $1m of extra paid services, job-years rise. At 10 jobs, they fall.",
    )
    title(166, "Local livelihoods under the original population path")
    note(
        191,
        "Compare both variants with a fixed budget in the reference setting. All three start with the same investment programme. Each $1m of cancelled works displaces an assumed 21 construction job-years.",
    )
    table(
        242,
        ["Over 25 years", "Fixed budget", "35 jobs / $1m", "10 jobs / $1m"],
        [FULL - 285, 95, 95, 95],
        [
            [
                label,
                *[
                    f"{(r[k] - fixed[k] if change else r[k]) / scale:,.{places}f}"
                    for r in (fixed, full, lean)
                ],
            ]
            for label, k, scale, places, change in [
                ("Proposed works cancelled, $bn", "cancelled_m", 1000, 2, False),
                ("Construction job-years lost", "build_loss", 1, 0, False),
                ("Extra service job-years", "service_jobs", 1, 0, False),
                ("Change in all job-years", "job_years", 1, 0, True),
                ("Change in household shortfall, $bn", "gap_m", 1000, 2, True),
                ("Programme investment, $bn", "programme_capital_m", 1000, 2, False),
                ("Childcare place-years", "care_place_years", 1, 0, False),
            ]
        ],
        height=26,
    )
    note(
        472,
        "A negative change in the household shortfall means more spending was covered. Job-years measure paid work over time. The same job held for ten years contributes ten job-years.",
        size=10,
    )
    title(529, "Why the childcare result also changes")
    note(
        555,
        "When new jobs and funded income protection fail to cover 75% of displaced work, the model pauses programme orders the next year. That can leave fewer childcare places. Wages also affect household purchases and the fees that providers can earn in later years.",
    )
    note(
        628,
        "Across all 512 stress comparisons on this population path, higher staffing raised total job-years and lower staffing reduced them. Service hiring depends on the amount paid and the availability of essential power.",
        size=10.2,
    )
    callout(
        687,
        "Evidence needed from employers",
        "Check payrolls, hours and vacancies in displaced construction and receiving services. The test assumes suitable workers can change jobs. It cannot establish individual placements, wages, skill matches or the future value of the projects given up.",
        h=91,
    )
    c.showPage()
    page(
        4,
        "04    /    Boundaries and evidence",
        "What would have to be true?",
        "The model must identify works that are still safe to cancel, finance current commitments and have enough staff and power to deliver the services. None of the 6,192 runs held debt at its opening level.",
    )
    title(167, "A second population path exhausts the budget limit")
    note(
        192,
        "The Ministry of Planning and UNFPA medium projection reaches about 73.77 million residents in 2050. The second path changes the birth rate alone to reach that point. Both simulations start in 2027 with the 2024 census population.",
    )
    table(
        256,
        ["Reference, 40% limit", "Original path", "Medium endpoint"],
        [FULL - 234, 108, 126],
        [
            [label, *[f"{r[k] / scale:,.{digits}f}" for r in (full, medium)]]
            for label, k, scale, digits in [
                ("Residents in 2051, millions", "residents_2051", 1e6, 2),
                ("Service payments per resident in 2051, USD", "paid_2051_usd_person", 1, 2),
                ("Works cancelled over 25 years, $bn", "cancelled_m", 1000, 2),
                ("Outside the budget in 2051, $m", "unbudgeted_m", 1, 2),
            ]
        ],
        height=25,
    )
    note(
        405,
        "On the second path the 40% limit binds in 2051. Closing that year's gap would require verified savings, new receipts or a different allocation. Neither path represents a full demographic forecast.",
        size=10.3,
    )
    title(466, "What the experiment covers")
    note(
        490,
        "Six funding rules, two population paths and four programmes run in one reference setting and 128 combinations of oil, bank funding, water, grid losses, port capacity, technicians and capital costs. Counts carry no probabilities.",
    )
    note(
        558,
        "Monthly accounts track cash, services and 54 synthetic household groups. Unfunded household spending remains unresolved. Funding directly raises the access index. New service demand for physical inputs is included only through existing system limits and assumed import shares.",
    )
    note(
        633,
        "Estimated central spending is modelled separately from the Kurdistan Region's assumed own funds. No extra rail charge is added. Figures use undiscounted constant model dollars. The source register distinguishes published estimates from scenario choices.",
        size=10.2,
    )
    callout(
        694,
        "Read the evidence and reproduce a case",
        "Follow the links below to the survey and budget sources, all run records, model code, payment checks and the offline comparison. The Arabic and Sorani versions need local review.",
        h=78,
    )
    text(M, 786, "Evidence and population sources", 9, BOLD, SEA)
    c.linkURL(
        layout.SOURCE.replace("/tree/", "/blob/") + "/EVIDENCE.md",
        (M, H - 789, M + 165, H - 775),
        relative=0,
    )
    c.showPage()
    c.save()


if __name__ == "__main__":
    draw(sys.argv[1])
