"""Render this edition of the four-page public report from the checked CSV tables."""

import csv
import sys

from reportlab.pdfgen.canvas import Canvas

from renewal.batch import LIMITS, PACKAGES, ROOT
from sweep import brief as layout
from sweep.brief import (
    A4,
    AMBER,
    BOLD,
    END,
    FULL,
    INK,
    PAPER,
    SEA,
    SERIF,
    SLATE,
    WHITE,
    M,
    box,
    callout,
    note,
    number,
    page,
    table,
    text,
    title,
)


def rows(name):
    with (ROOT / "data" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def results():
    page(
        1,
        "Decision brief    /    14,061 simulations",
        "Can Iraq afford to replace what it builds?",
        "Assume a fixed $1 billion annual budget. What happens if government uses part of its service contracts to help operators save for replacement?",
    )
    box(M, 163, FULL, 117, INK)
    text(M + 15, 191, "223 cases funded renewal. All deferred some upkeep.", 17.7, SERIF, WHITE)
    note(
        215,
        "Of 13,824 intervention cases under stress, 6,444 paid for the first round of replacements. Only 449 replaced everything due through 2051. Of those, 223 also covered annual deposits and met the service and payment tests. Just 89 of the 223 added job-years and lowered household bills.",
        x=M + 15,
        width=FULL - 30,
        size=10.8,
        color=WHITE,
    )
    title(317, "What changes when the programme starts smaller?")
    note(
        339,
        "Each row tests nine portfolios under the same 128 combinations of conditions. The annual cap covers public purchases and transition costs. The three right columns count cases that passed under each rule for topping up deposits. Each count is out of 1,152.",
    )
    counts = {
        (int(float(r["limit_m"])), r["rule"]): r["paid"]
        for r in rows("summary")
        if r["package"] == "All"
    }
    table(
        390,
        ["Annual cap", "Ordinary contracts", "50% threshold", "75% threshold"],
        [107, 154, 128, FULL - 389],
        [
            [f"${cap}m", *(counts[cap, k] for k in ["ordinary", "half", "three_quarters"])]
            for cap in LIMITS
        ],
        height=25,
        size=10.5,
    )
    title(554, "How the contract works")
    note(
        576,
        "Operators first earn ordinary service payments. If they deliver positive service at or above the selected share of available capacity, they can receive help with missing deposits. The supplement draws on the unused share of a $480 million annual contract ceiling. Any money left in the overall allowance stays with existing work.",
    )
    note(
        652,
        "The same test applies to every rule. Operators must cover deposits and replace all assets due, keep every activity open and sustain at least 50% activity. No operating cash gaps, missed service payments, year-end public arrears or external financing gaps are allowed.",
    )
    note(
        726,
        "All 14,061 simulations left some household spending unfunded. A passing case still needs a credible maintenance plan and household accounts.",
        size=11,
        face=BOLD,
        color=AMBER,
    )
    layout.c.showPage()


def replacement():
    page(
        2,
        "Worked example    /    Maintenance",
        "Where the money goes in 2033",
        "The reference Maintenance programme has a $130 million annual cap and a 50% threshold. In 2033, the first $117 million of equipment reaches retirement.",
    )
    year = {
        int(r["year"]): r
        for r in rows("reference")
        if r["package"] == "Maintenance" and r["rule"] == "half" and float(r["limit_m"]) == 130
    }
    y = year[2033]
    opening = float(year[2032]["closing_fund_m"])
    spent = float(y["from_funds_m"])
    closing = float(y["closing_fund_m"])
    title(182, "The operator pays from earlier savings")
    box(M, 201, FULL, 84, PAPER)
    for j, (label, value) in enumerate(
        [
            ("Opening fund", opening),
            ("Replacements", -spent),
            ("New deposits", closing - opening + spent),
            ("Closing fund", closing),
        ]
    ):
        x = M + 15 + j * FULL / 4
        text(x, 226, label, 9.4, BOLD, SLATE)
        sign = ["", "- ", "+ ", "= "][j]
        text(x, 261, f"{sign}${abs(value):,.1f}m", 17.5, SERIF, INK if j != 3 else SEA)
    note(
        312,
        "The $1 billion public allowance splits into $130m for the programme, $120.63m for contracts and $749.37m for existing work. Contracts include $30.44m of deposit support. New deposits become available for orders from the following year.",
    )
    title(392, "Three rules for the same 25 years")
    ref = {
        r["rule"]: r
        for r in rows("reference-summary")
        if r["package"] == "Maintenance" and float(r["limit_m"]) == 130
    }
    measures = [
        ("All public service contracts", "contract_m"),
        ("Of which, deposit support", "deposit_support_m"),
        ("Retirements left unreplaced", "unreplaced_m"),
        ("Missing annual deposits", "unfunded_renewal_provision_m"),
        ("Deferred maintenance", "maintenance_deferred_m"),
        ("Net household bill relief", "extra_bill_relief_m"),
        ("Extra job-years", "extra_job_years"),
    ]
    table(
        411,
        ["Totals, $m except job-years", "Ordinary", "50% threshold", "75% threshold"],
        [190, 97, 115, FULL - 402],
        [
            [
                label,
                *(
                    number(ref[k], metric, 0 if metric == "extra_job_years" else 1)
                    for k in ("ordinary", "half", "three_quarters")
                ),
            ]
            for label, metric in measures
        ],
        height=23,
        size=9.8,
    )
    note(
        619,
        "Bill relief and employment are differences from Continuation. One job held for ten years adds ten job-years. Missed deposits and unreplaced assets can overlap. Adding them would overstate the shortfall.",
        size=10.1,
    )
    callout(
        678,
        "The 50% rule has an opportunity cost",
        "Relative to ordinary contracts, the 50% rule cut bills by an extra $13m and delivered about 16,700 fewer job-years. The operator paid for all $4.68bn of retirements from its fund and still deferred $583m of upkeep.",
        h=94,
    )
    layout.c.showPage()


def choices():
    page(
        3,
        "Portfolio choices    /    Reference",
        "Who gains from renewal support?",
        "Under the reference assumptions, seven of nine portfolios passed at the $130 million cap with 50% eligibility. Three of those seven also raised employment and lowered bills.",
    )
    ref = {
        r["package"]: r
        for r in rows("reference-summary")
        if r["rule"] == "half" and float(r["limit_m"]) == 130
    }
    title(177, "Changes from Continuation over 2027-2051")
    note(
        200,
        "Relief is the fall in bills after fees. A negative number means households paid more. Negative imports indicate lower foreign purchases. The last column shows the funding and service test on page 1.",
        size=10.3,
    )
    table(
        241,
        ["Portfolio", "Job-years", "Relief $m", "Imports $m", "Passed"],
        [164, 96, 89, 91, FULL - 440],
        [
            [
                k,
                number(ref[k], "extra_job_years"),
                number(ref[k], "extra_bill_relief_m", 1),
                number(ref[k], "extra_imports_m"),
                "Yes" if ref[k]["paid"] == "1" else "No",
            ]
            for k in PACKAGES
        ],
        height=23.5,
        size=9.9,
    )
    title(516, "Different services, different trade-offs")
    for j, (name, description) in enumerate(
        [
            (
                "Food & water",
                "Cumulative water demand fell by 5.93 billion cubic metres, while households paid an extra $626m. A tariff change would need its own funding source.",
            ),
            (
                "Storage",
                "The share of electricity demand served rose by 0.37 percentage points on average. Imports rose by $1.23bn.",
            ),
            (
                "Cooling and culture",
                "Cooling and People & culture replaced all assets due. Their annual deposit shortfalls added up to $33m and $67m respectively.",
            ),
        ]
    ):
        ypos = 547 + j * 62
        text(M, ypos, name, 10.3, BOLD, SEA)
        note(ypos, description, x=M + 126, width=FULL - 126, size=10.3)
    note(
        745,
        "These figures leave out part of the value of public space, conservation and care. No single score ranks the portfolios.",
        color=SLATE,
        size=10.3,
    )
    layout.c.showPage()


def stress():
    page(
        4,
        "Stress test    /    Interpretation",
        "Why cash alone could not secure service",
        "All 223 passes came from 16 of the 128 stress settings. They shared reference oil receipts, $1.8 billion of monthly bank inflows and uninterrupted reference water inflow.",
    )
    title(177, "Change one condition in the Maintenance example")
    note(
        199,
        "These matched runs use the $130m cap and 50% rule, with 18% grid losses and constrained port capacity. Bars show retirements left unreplaced through 2051, in millions of dollars.",
        size=10.5,
    )
    selected = {
        int(r["cell"]): r
        for r in rows("runs")
        if r["package"] == "Maintenance" and r["rule"] == "half" and float(r["limit_m"]) == 130
    }
    for i, (cell, label) in enumerate(
        [(786, "No oil or water cut"), (274, "Oil down 20%"), (530, "Water inflow down 40%")]
    ):
        y = 254 + i * 34
        value = float(selected[cell]["unreplaced_m"])
        text(M, y + 10, f"{cell}    {label}", 9.7, BOLD, INK)
        box(M + 166, y, 282, 12, PAPER)
        if value:
            box(M + 166, y, 282 * value / 750, 12, AMBER)
        text(END, y + 10, f"${value:,.0f}m", 10.3, BOLD, AMBER if value else SEA, True)
    note(
        375,
        "The oil shock in 2030-34 produced $42.1bn of peak public arrears in case 274. The water shock in 2030-40 left no year-end arrears in case 530. It stopped new orders through the service access rule.",
    )
    callout(
        434,
        "A policy choice can cause a replacement gap",
        "In case 530, access fell below 0.50 in 2038. Despite $819m saved, the rule froze orders in 2039-41. Lowering the threshold to 0.47 in a separate diagnostic removed the $702m gap. Access still fell below 0.50. Test whether essential repairs can proceed safely during a freeze.",
        h=107,
    )
    title(577, "How to read the evidence")
    note(
        601,
        "The study varied oil, water, grid losses, port access, bank funding, technicians and installation costs. Each setting included one Continuation and 108 interventions. The 109 reference runs are separate from the 13,952 stress runs. Counts describe this design and carry no probability.",
    )
    note(
        674,
        "Totals are undiscounted, in constant model USD. The peak annual gap between target household spending and available funds ranged from $29.74bn to $30.75bn. Reconcile survey coverage, transfers, informal earnings and savings before drawing conclusions about affordability.",
    )
    note(
        749,
        "Source  /  Cylinder Seal national model. Follow the link below for assumptions, code and run records.",
        size=9.7,
        face=BOLD,
        color=SEA,
    )
    layout.c.showPage()


if __name__ == "__main__":
    layout.SOURCE = "https://github.com/modernecotech/cylinder_seal/tree/main/national/renewal"
    layout.c = Canvas(sys.argv[1], pagesize=A4, invariant=1, pageCompression=1)
    layout.c.setTitle("Iraq | Can Iraq afford to replace what it builds?")
    layout.c.setAuthor("Cylinder Seal national study")
    for render in (results, replacement, choices, stress):
        render()
    layout.c.save()
