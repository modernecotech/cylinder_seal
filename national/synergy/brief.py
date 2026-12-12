"""Render the four-page interpretation of this edition of the joint study."""

import csv
import sys

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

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
from synergy import ROOT


def rows(name):
    with (ROOT / "data" / (name + ".csv")).open() as f:
        yield from csv.DictReader(f)


def draw(path):
    totals = [r for r in rows("summary") if r["package"] == "All"]
    assert [(r["protected"], r["shared"], r["above_both"]) for r in totals] == [
        ("296", "112", "0"),
        ("225", "80", "0"),
    ]
    examples = {
        (int(float(r["cell"])), r["package"], int(float(r["limit_m"]))): r
        for r in rows("runs")
        if float(r["cell"]) in (826, 0) and float(r["freight_link"])
    }
    layout.c = c = Canvas(path, pagesize=A4, invariant=1, pageCompression=1)
    layout.SOURCE = "https://github.com/modernecotech/cylinder_seal/tree/main/national/synergy"
    c.setTitle("Iraq | When two programmes share a budget")
    c.setAuthor("Cylinder Seal")
    page(
        1,
        "01    /    Decision brief",
        "When two programmes share a budget",
        "Splitting the budget sometimes kept services running. Across 9,288 joint cases, no pair beat both individual programmes on household bill relief and employment together.",
    )
    title(173, "What did the money secure?")
    note(
        197,
        "Iraq reallocates $1bn each year in this experiment. The smaller cap below limits orders, training, overlap and income protection. The same $1bn also covers service contracts of up to $480m annually. Unused money stays with existing work.",
    )
    table(
        255,
        ["Annual programme cap", "Joint cases", "Protected", "Shared gains", "Beat both"],
        [FULL - 330, 80, 80, 92, 78],
        [
            [
                f"${float(r['limit_m']):g} million",
                f"{int(r['runs']):,}",
                r["protected"],
                r["shared"],
                r["above_both"],
            ]
            for r in totals
        ],
        height=27,
    )
    note(
        356,
        "Counts cover 36 pairs in 128 economic settings per cap. We report the 72 reference cases separately. The settings have no assigned likelihood. Results are simulated over 2027-2051 in constant model USD, without discounting.",
        size=10,
    )
    title(423, "Where shared gains were possible")
    for i, (label, n) in enumerate(
        [
            ("All stress settings", 128),
            ("Any pair protected services", 16),
            ("Any pair also shared gains", 8),
        ]
    ):
        y = 446 + i * 31
        text(M, y + 11, label, 10, BOLD, SLATE)
        box(M + 158, y, 310, 14, PAPER)
        box(M + 158, y, 310 * n / 128, 14, SEA)
        text(M + FULL, y + 11, str(n), 11, BOLD, SEA, True)
    note(
        563,
        "All eight settings kept oil income and water inflows at reference levels, bank funding at $1.8bn a month and grid losses at 18%. The same combination still left many pairs short. A passed case merits investigation, with no guarantee of viability.",
    )
    callout(
        635,
        "What counts as success?",
        "Protection requires fully funded operation, upkeep and replacement, payment and activity tests, and service, wage and power floors. Shared gains also require extra job-years, lower bills and less unfunded household spending than Continuation. A household funding gap remains in every case.",
        h=108,
    )
    c.showPage()

    page(
        2,
        "02    /    Setting 826",
        "Two shortfalls disappear at smaller scale",
        "At a $130m annual cap, Cooling missed renewal deposits. People & culture deferred maintenance. The equal split covered both obligations and met the shared gains test.",
    )
    title(171, "What changed for households and operators?")

    def results(cell, names, keys):
        return [
            [
                label,
                *[f"{float(examples[cell, name, cap][k]):z,.{precision}f}" for k, precision in keys],
            ]
            for label, name, cap in names
        ]

    keys = [
        ("extra_job_years", 0),
        ("extra_bill_relief_m", 2),
        ("unfunded_renewal_provision_m", 2),
        ("maintenance_deferred_m", 2),
    ]
    names = [
        ("Cooling", "Cooling", 130),
        ("People & culture", "People & culture", 130),
        ("Equal split", "Cooling + People & culture", 130),
        ("Cooling at $65m", "Cooling", 65),
        ("People & culture at $65m", "People & culture", 65),
    ]
    table(
        190,
        ["Programme", "Job-years", "Bill relief", "Missing deposits", "Missed upkeep"],
        [FULL - 360, 77, 78, 106, 99],
        results(826, names, keys),
        height=26,
    )
    note(
        366,
        "Dollar columns show millions over 25 years. Positive relief means lower bills after service charges. Job-years and bill relief measure changes from Continuation. One job sustained for ten years adds ten job-years.",
        size=10,
    )
    title(432, "Which part of the result can the mix explain?")
    note(
        456,
        "The two smaller standalone runs also covered deposits and upkeep. Together their separate gains exceeded the joint case by 75 job-years and $80,000 of bill relief. The result is consistent with avoiding excess scale. It offers little evidence of extra productivity from combining the activities.",
    )
    note(
        533,
        "Public buyers paid $6.16bn in service contracts in the joint case. The model reduced cumulative unfunded household spending by $2.03bn. The largest remaining annual gap was still $29.96bn. Better access can coexist with a substantial shortfall in spending power.",
    )
    callout(
        624,
        "The conditions behind this example",
        "Setting 826 assumes no oil or water cut, 18% grid losses, 85,000 tonnes of initial annual port capacity, 31,500 technicians, base capital costs and higher bank inflows. Of five $130m stress cases that protected services when neither full-size option did, only this one also met the shared gains test.",
        h=115,
    )
    c.showPage()

    page(
        3,
        "03    /    Reference setting",
        "Test the scale before crediting the mix",
        "Maintenance plus Trade and reuse beat the average of two full-size alternatives. Two smaller independent runs explain almost all of that apparent advantage.",
    )
    title(173, "Use a different comparison for each question")
    names = [
        ("Maintenance at $130m", "Maintenance", 130),
        ("Trade and reuse at $130m", "Trade and reuse", 130),
        ("Joint programme at $130m", "Maintenance + Trade and reuse", 130),
        ("Maintenance at $65m", "Maintenance", 65),
        ("Trade and reuse at $65m", "Trade and reuse", 65),
    ]
    table(
        192,
        ["Reference setting", "Job-years", "Bill relief ($m)", "Contracts ($m)"],
        [FULL - 303, 90, 103, 110],
        results(0, names, [("extra_job_years", 0), ("extra_bill_relief_m", 2), ("contract_m", 2)]),
        height=25,
    )
    note(
        364,
        "The reference keeps the conditions from page 2 except for grid losses, which rise to 25%. Jobs and bills are changes against the same Continuation case. Contracts are total public payments.",
        size=10,
    )
    title(420, "How much did the joint programme add?")
    table(
        440,
        ["Joint result less benchmark", "Job-years", "Bill relief ($m)", "Contracts ($m)"],
        [FULL - 303, 90, 103, 110],
        [
            ["Average at full cap", "+8,263", "+16.477", "+175.259"],
            ["Sum at half cap", "-65", "-0.192", "+1.153"],
        ],
        height=25,
    )
    note(
        538,
        "The first comparison asks whether an equal split improves on the average outcome of choosing just one activity. The second adds only the separate gains and programme costs at half size. Those two runs never compete for workers, imports or electricity. Only the joint simulation shares those limits.",
    )
    callout(
        631,
        "How common was a convincing gain?",
        "At $130m, 1,348 of 4,608 joint stress cases beat the full-size average for jobs and bills. Just 55 of those met the shared gains test. Of the 150 that beat the sum of half-size gains, none met that test. Each comparison requires a margin above one job-year and $1,000 of bill relief.",
        h=108,
    )
    c.showPage()

    page(
        4,
        "04    /    Freight experiment",
        "More room at the port can raise future costs",
        "We kept freight operations and customs processing in place and varied one rule. Does 1.2% of this year's freight tonnage increase next year's import allowance?",
    )
    title(173, "When port space was tight")
    note(
        197,
        "Of 576 stress comparisons with a 4,500 tonne annual programme limit through 2035, 96 used more port space and added job-years. In those 96 cases, relief increased in 88 and fell in eight. Unreplaced assets increased in 90. At 85,000 tonnes, all 576 comparisons left use and employment unchanged.",
    )
    title(286, "Storage plus Trade and reuse in setting 530")
    freight = next(
        r
        for r in rows("freight")
        if r["cell"] == "530.0" and r["package"] == "Storage + Trade and reuse"
    )
    fields = [
        ("Port capacity actually used", "port_used_t", "tonnes", 0),
        ("Employment", "extra_job_years", "job-years", 0),
        ("Household bill relief", "extra_bill_relief_m", "$m", 3),
        ("Service contracts", "contract_m", "$m", 3),
        ("Deferred maintenance", "maintenance_deferred_m", "$m", 3),
        ("Unreplaced equipment", "unreplaced_m", "$m", 3),
    ]
    table(
        305,
        ["With the link less without it", "Change over 25 years", "Unit"],
        [FULL - 229, 140, 89],
        [
            [label, f"{float(freight['change_' + key]):+,.{precision}f}", unit]
            for label, key, unit, precision in fields
        ],
        height=24,
    )
    note(
        496,
        "The freight rule created 227,460 tonnes of extra room over 25 years. Only about 1% translated into additional use. Even with fewer missed repairs, both versions failed the protection test. The port rule is a hypothesis to test against observed freight and clearance records.",
    )
    title(578, "How to verify the result")
    note(
        602,
        "Open the offline comparison and select Isolate the freight effect. The linked study provides the cash accounts, physical assumptions, all 12,900 records and a command to export 300 months of transactions for this example.",
    )
    callout(
        669,
        "What the evidence still needs",
        "Check supplier prices, actual repair times, household income coverage and import delays before using these results to choose a programme. Reproducing the calculation tests consistency. Field observations are needed to judge its accuracy.",
        h=94,
    )
    c.showPage()
    c.save()


if __name__ == "__main__":
    draw(sys.argv[1])
