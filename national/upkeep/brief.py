"""Typeset this edition from the checked CSV tables with ReportLab 4.5.1."""

import csv
import sys

from reportlab.pdfgen.canvas import Canvas

from renewal.batch import PACKAGES
from sweep import brief as layout
from sweep.brief import (
    A4,
    AMBER,
    BOLD,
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
from upkeep import MODES, ROOT

LABELS = {
    "standard": "Earlier rule",
    "renew_only": "Renewals only",
    "crews_only": "Crews only",
    "combined": "Both measures",
    "limited": "Both, 250 workers",
    "reserve": "Staff reserved",
    "deposits_first": "Deposits first",
}


def rows(name):
    with (ROOT / "data" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def drought():
    page(
        2,
        "Drought    /    Maintenance",
        "Cash was available. Crews were scarce.",
        "The Maintenance portfolio has a $130m annual cap. Renewable water inflow falls 40% in 2030-40. A service access index below 0.50 stops expansion in 2039-41.",
    )
    example = {r["mode"]: r for r in rows("examples") if float(r["cell"]) == 530}
    title(174, "Three years of replacement orders")
    note(
        197,
        "The operator had $819m saved by the end of 2038. A narrow exception let it draw $234m a year from its own fund to replace expired equipment. It received no new public capital during the freeze. Keeping that equipment in service added to the workload.",
    )
    table(
        259,
        ["Case 530", "Unreplaced $m", "Upkeep missed $m", "Contracts $m", "Job-years"],
        [126, 94, 114, 95, FULL - 429],
        [
            [
                LABELS[k],
                number(example[k], "unreplaced_m"),
                number(example[k], "maintenance_deferred_m", 1),
                number(example[k], "contract_m"),
                number(example[k], "extra_job_years"),
            ]
            for k in ("standard", "renew_only", "crews_only", "combined", "reserve")
        ],
        height=24,
        size=9.9,
    )
    note(
        426,
        "Totals cover 2027-51. Job-years measure the change from continuing existing work in the same setting. One job held for ten years counts as ten job-years.",
        size=10.2,
    )
    title(484, "The cost of reserving technicians")
    note(
        509,
        "With renewals and additional visits, construction and ordinary service used all available technicians in 2048-51. Giving maintenance first call on up to 2,500 workers after renewals cleared the remaining $111m of missed upkeep.",
    )
    box(M, 567, FULL, 77, PAPER)
    for i, (label, metric, suffix) in enumerate(
        [
            ("Public purchases", "capital_m", "m"),
            ("Job-years", "extra_job_years", ""),
            ("Bill relief", "extra_bill_relief_m", "m"),
        ]
    ):
        x = M + 16 + i * FULL / 3
        text(x, 591, label, 9.6, BOLD, SLATE)
        diff = float(example["reserve"][metric]) - float(example["combined"][metric])
        val = f"-${-diff:,.1f}{suffix}" if suffix else f"{diff:,.0f}"
        text(x, 624, val, 19, SERIF, AMBER)
    note(
        662,
        "Changes above compare reserving staff with the same policy without a reservation.",
        size=9.5,
    )
    callout(
        683,
        "The service protection test still failed",
        "The access index reached 0.48. Paying for all scheduled work did not restore the water supply. Count this case as funded maintenance with a continuing service shortage.",
        h=87,
    )
    layout.c.showPage()


def pricing():
    page(
        3,
        "Households    /    Storage",
        "Who pays for better upkeep?",
        "In the reference Storage case, additional crews improve equipment condition. The model charges more for effective capacity, even when battery discharge stays flat.",
    )
    title(177, "The same 9,746 GWh of discharge at different fees")
    note(
        201,
        "The first row uses the earlier rule. Other rows combine crews and the renewal exception at a $130m programme cap. The fee column gives the share of the original battery rate charged to all customers. Negative relief means household bills rose.",
    )
    choices = [r for r in rows("fees") if int(r["fee_percent"]) in (100, 90, 80, 50, 0)]
    table(
        259,
        ["Policy", "Fee", "Bills saved $m", "Contracts $m", "Extra job-years"],
        [110, 63, 111, 113, FULL - 397],
        [
            [
                "Earlier rule" if r["mode"] == "standard" else "With crews",
                r["fee_percent"] + "%",
                number(r, "extra_bill_relief_m", 1),
                number(r, "contract_m", 1),
                number(r, "extra_job_years"),
            ]
            for r in choices
        ],
        height=24,
        size=10,
    )
    note(
        453,
        "Bill relief and job-years are changes from Continuation over 25 years. Public contracts cover service, extra visits and renewal support. The model allocates 26% of eligible fees to households.",
        size=10.3,
    )
    title(526, "A 10% fee cut shifts the burden")
    note(
        550,
        "At the original rate, household fees rose from $303m to $481m when crews were added. Energy savings stayed near $450m. Reducing the rate by 10% brought household fees down to $433m and left $17m of net relief.",
    )
    note(
        613,
        "Compared with the original rate with crews, public contracts rose by $157m. That money came out of existing investment. The model delivered about 3,300 fewer job-years. All tested fee cuts kept up with maintenance and renewal in this reference case.",
    )
    callout(
        683,
        "What to verify before setting a tariff",
        "Collect metered discharge, uptime, bill collection and customer demand at each price. The simulation holds demand rules fixed. It cannot establish what customers would agree to pay.",
        h=87,
    )
    layout.c.showPage()


def choices():
    page(
        4,
        "Decision guide    /    Evidence",
        "Which services should be tested locally?",
        "At a $65m programme cap with staff reserved, all nine reference portfolios paid for renewal and upkeep and met the service tests. Household gains varied considerably.",
    )
    ref = {
        r["package"]: r
        for r in rows("reference")
        if float(r["limit_m"]) == 65 and r["mode"] == "reserve"
    }
    grid = {
        r["package"]: r for r in rows("summary") if float(r["limit_m"]) == 65 and r["mode"] == "reserve"
    }
    title(177, "Reference benefits and performance under stress")
    note(
        199,
        "The middle columns show gains over Continuation in the reference case. The last column gives the count meeting the maintenance, renewal and service tests across 128 stress settings.",
        size=10.3,
    )
    table(
        244,
        ["Portfolio", "Extra job-years", "Bills saved $m", "Passes / 128"],
        [165, 120, 118, FULL - 403],
        [
            [
                k,
                number(ref[k], "extra_job_years"),
                number(ref[k], "extra_bill_relief_m", 1),
                grid[k]["protected"],
            ]
            for k in PACKAGES
        ],
        height=22.5,
        size=9.9,
    )
    title(509, "What must be true")
    note(
        534,
        "Each $1m of extra work costs $1.2m, including $400,000 for wages, $200,000 for imported parts and power for tools. Crews use 10 tonnes of parts and 0.1 GWh of unused off-peak electricity after storage charging. These are assumptions to check against local invoices and work logs.",
    )
    note(
        608,
        "Each setting covers nine portfolios, two annual caps, seven rules and one common Continuation. The 128 stress settings vary oil, water, electricity losses, port capacity, bank funding, technicians and capital costs. They carry no probability. The 127 reference runs and ten additional fee tests are separate from the stress counts.",
    )
    note(
        693,
        "Peak annual unfunded household spending ranged from $29.86bn to $30.75bn. Survey and income coverage remain unresolved. All totals use undiscounted constant model USD.",
        size=10.4,
        color=AMBER,
        face=BOLD,
    )
    note(
        755,
        "Source  /  Cylinder Seal national study. The link below opens the run records and assumptions.",
        size=9.6,
        color=SEA,
        face=BOLD,
    )
    layout.c.showPage()


def results():
    page(
        1,
        "Decision brief    /    16,383 simulations",
        "Who will maintain Iraq's new equipment?",
        "A $1bn annual allowance includes up to $480m for service contracts. We tested extra maintenance crews and replacement of expired essential assets during an investment freeze.",
    )
    box(M, 162, FULL, 113, INK)
    text(M + 15, 190, "713 cases paid for upkeep. 507 also protected service.", 17.7, SERIF, WHITE)
    note(
        215,
        "Across 16,128 intervention cases under stress, 168 also added job-years, cut bills and reduced unfunded household spending. All 168 came from just 16 of the 128 settings. No case closed the national household funding gap.",
        x=M + 15,
        width=FULL - 30,
        size=11,
        color=WHITE,
    )
    title(311, "Does reserving staff make a difference?")
    note(
        333,
        "Each row covers 2,304 cases across the $65m and $130m annual programme caps. The columns count successive passes. Shared gains require improvements over continuing existing work in the same setting.",
        size=10.4,
    )
    summary = rows("summary")

    def scores(m):
        return [
            f"{sum(int(r[k]) for r in summary if r['package'] == 'All' and r['mode'] == m):,}"
            for k in ("paid", "upkeep_current", "protected", "shared")
        ]

    table(
        391,
        ["Policy", "Renewal", "+ Upkeep", "+ Protection", "+ Shared gains"],
        [144, 80, 85, 95, FULL - 404],
        [[LABELS[m], *scores(m)] for m in MODES],
        height=22.5,
        size=9.8,
    )
    note(
        596,
        "Renewal requires funded operations and replacements, current deposits and sustained delivery. Upkeep adds zero missed maintenance. Protection requires access of at least 0.50, wage cover of 75% and essential electricity coverage of 99%.",
        size=10.4,
    )
    note(
        659,
        "Crews can use up to 3,000 qualified workers. Reserving 2,500 of those positions before expansion gave the highest pass count. Limiting crews to 250 never covered all the work.",
        size=10.4,
    )
    note(
        720,
        "All 507 protection passes required reference oil and water inflows and the higher bank funding assumption. No rule protected service across the full range of stresses.",
        size=10.8,
        face=BOLD,
        color=AMBER,
    )
    layout.c.showPage()


if __name__ == "__main__":
    layout.SOURCE = "https://github.com/modernecotech/cylinder_seal/tree/main/national/upkeep"
    layout.c = Canvas(sys.argv[1], pagesize=A4, invariant=1, pageCompression=1)
    layout.c.setTitle("Iraq | Who will maintain Iraq's new equipment?")
    layout.c.setAuthor("Cylinder Seal national study")
    layout.c.setCreator("Cylinder Seal")
    for render in (results, drought, pricing, choices):
        render()
    layout.c.save()
