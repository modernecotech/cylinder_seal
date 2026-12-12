"""Typeset the reviewed study with ReportLab. The narrative applies to this edition only."""

import csv
import sys

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from sweep.batch import ROOT, SPEC

W, H = A4
INK, SEA, SLATE, LINE, AMBER, PAPER, TINT, WHITE = map(
    HexColor, ("#102f35", "#006e64", "#435e62", "#cbd8d2", "#aa4822", "#f7f6f0", "#e0eeea", "#ffffff")
)
M = 39
END = W - M
FULL = END - M
REG, BOLD, SERIF = "Helvetica", "Helvetica-Bold", "Times-Bold"
SOURCE = "https://github.com/modernecotech/cylinder_seal/tree/main/national/sweep"


def csv_table(name):
    with (ROOT / "data" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def number(row, key, digits=0, scale=1):
    return f"{float(row[key]) / scale:z,.{digits}f}"


def box(x, y, w, h, color):
    c.setFillColor(color)
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)


def text(x, y, s, size=10, face=REG, color=INK, right=False):
    c.setFillColor(color)
    c.setFont(face, size)
    if right:
        c.drawRightString(x, H - y, s)
    else:
        c.drawString(x, H - y, s)


def note(y, s, *, x=M, width=FULL, size=10.8, color=SLATE, face=REG):
    for line in simpleSplit(s, face, size, width):
        text(x, y, line, size, face, color)
        y += size * 1.38
    return y


def page(n, label, title, subtitle):
    box(0, 0, W, 6, SEA)
    text(M, 36, "IRAQ    /    NATIONAL DEVELOPMENT", 9, BOLD, SEA)
    text(END, 36, label.upper(), 9, BOLD, SLATE, True)
    box(M, 49, FULL, 0.6, LINE)
    text(M, 89, title, 26, SERIF)
    note(115, subtitle, size=11.5)
    box(M, 792, FULL, 0.6, LINE)
    text(M, 811, "CYLINDER SEAL     /     SIMULATED    2027-2051", 8, BOLD, SLATE)
    text(END - 49, 811, "Data and methods", 8.5, BOLD, SEA, True)
    c.linkURL(SOURCE, (END - 128, H - 818, END - 46, H - 799), relative=0)
    text(END, 811, f"{n}   /   4", 9, BOLD, INK, True)


def title(y, s):
    text(M, y, s, 16, SERIF)


def table(y, headers, widths, rows, *, height=23, size=9.4):
    assert abs(sum(widths) - FULL) < 0.1
    for i, row in enumerate([headers, *rows]):
        box(M, y, FULL, height - 0.5, INK if not i else (PAPER if i % 2 else TINT))
        x = M
        for j, (cell, w) in enumerate(zip(row, widths, strict=True)):
            f = BOLD if not j or i == 0 else REG
            fs = size if i else size - 0.7
            assert c.stringWidth(cell, f, fs) <= w - 10, (cell, w)
            text(
                x + 6 if j == 0 else x + w - 6,
                y + height * 0.5 + fs * 0.34,
                cell,
                fs,
                f,
                WHITE if i == 0 else INK,
                bool(j),
            )
            x += w
        y += height


def callout(y, heading, body, h=94):
    box(M, y, FULL, h, TINT)
    box(M, y, 3, h, SEA)
    text(M + 14, y + 21, heading, 11.8, BOLD, SEA)
    end = note(y + 40, body, x=M + 14, width=FULL - 28, color=INK, size=10.3)
    assert end < y + h + 7, (heading, end)


def financing():
    page(
        1,
        "Decision brief    /    public finance",
        "Iraq's investment choices under stress",
        "Ten portfolios, each tested under 1,024 combinations of economic and physical conditions. Each has the same $1 billion annual allowance within existing public investment.",
    )
    box(M, 166, FULL, 118, INK)
    text(M + 16, 194, "No portfolio cleared every funding test.", 18, SERIF, WHITE)
    note(
        218,
        "All 9,216 intervention runs had at least one year of inadequate deposits for future replacement. All 10,240 runs left some household purchases unfunded, including the 1,024 comparisons with existing policy. An investment package alone could not close the underlying gaps.",
        x=M + 16,
        width=FULL - 32,
        size=11,
        color=WHITE,
    )
    title(320, "Oil receipts and bank funding change who waits")
    note(
        342,
        "Each row covers 2,560 runs. Oil is the share of reference sales and public oil receipts in 2030-34. Funding is the monthly inflow to banks before programme effects. Dollar columns are medians in billions.",
    )
    rows = [
        [
            f"{100 * float(r['oil']):.0f}%",
            "$" + number(r, "bank_inflow_m", 1, 1000) + "bn",
            number(r, "arrears"),
            number(r, "service_shortfall"),
            number(r, "median_peak_arrears_m", 1, 1000),
            number(r, "median_closing_arrears_m", 1, 1000),
            number(r, "median_closing_debt_m", 1, 1000),
        ]
        for r in csv_table("funding")
    ]
    table(
        390,
        ["Oil", "Funding", "Arrears¹", "Services²", "Peak owed", "Owed 2051", "Debt 2051"],
        [46, 67, 72, 72, 84, 86, FULL - 427],
        rows,
        height=24,
        size=10.2,
    )
    note(
        528,
        "1  Runs with public arrears at any year-end.     2  Runs with unpaid ordinary service obligations.",
        size=9.2,
    )
    note(
        545,
        "Peak owed measures each run's highest year-end arrears. Debt excludes those unpaid invoices.",
        size=9.2,
    )
    title(583, "More credit clears bills and leaves more debt")
    note(
        605,
        "With the oil shock and higher bank funding, all runs entered arrears in 2030 and cleared them by 2051. With lower funding, all still owed suppliers at the end and some service payments went unpaid. Lower reported debt in that group partly reflects bills the government could not finance.",
    )
    callout(
        681,
        "A narrow exception worth investigating",
        "At reference oil receipts and lower bank funding, 48 runs avoided arrears. All used Enabling systems with 18% grid losses. In setting 553, raising losses alone to 32% brought back $833m of arrears (setting 681). Both settings left renewal and household gaps.",
    )
    c.showPage()


def portfolios():
    page(
        2,
        "Outcomes    /    matched comparisons",
        "What each portfolio delivers",
        "Each package is compared with Continuation under identical conditions. The figures below are medians across 1,024 settings. A positive bill figure means households save money.",
    )
    metrics = (
        "extra_job_years",
        "extra_bill_relief_m",
        "extra_imports_m",
        "extra_water_mm3",
        "mean_reliability_change_pp",
        "unreplaced_m",
    )
    rows = []
    for r in csv_table("summary"):
        rows.append(
            [r["package"]]
            + [number(r, "median_" + k, d) for k, d in zip(metrics, [0, 1, 0, 0, 3, 1], strict=True)]
        )
    table(
        168,
        ["Portfolio", "Job-years", "Bills $m", "Imports $m", "Water Mm³", "Power pp", "Unreplaced $m"],
        [100, 70, 63, 73, 70, 61, FULL - 437],
        rows,
        height=22,
        size=9.6,
    )
    note(
        429,
        "Job-years, bill relief, imports and water demand are cumulative changes. One job sustained for ten years adds ten job-years. Power shows the change in mean electricity demand served, in percentage points. Unreplaced is the value of retiring assets left without replacements, in millions of dollars.",
        size=9.6,
    )
    title(502, "Which package added the most job-years?")
    winners = sorted(csv_table("leaders"), key=lambda r: float(r["extra_job_years"]), reverse=True)
    y = 530
    for r in winners:
        wins = float(r["extra_job_years"])
        if not wins:
            continue
        text(M, y, r["package"], 10, BOLD)
        box(M + 121, y - 9, 325, 10, PAPER)
        box(M + 121, y - 9, 325 * wins / 1024, 10, SEA)
        text(END, y, f"{wins:,.0f}", 10, BOLD, right=True)
        y += 22
    note(
        633,
        "Each bar is a count out of 1,024 matched settings. A cumulative gain can fade. Maintenance added job-years in every setting, but employment in 2051 was below Continuation in 96 settings.",
        size=10.2,
    )
    callout(
        681,
        "Choose the service objective before selecting a package",
        "Maintenance delivered the most bill relief in every setting. Food & water cut water demand the most in every setting, with higher household bills. Storage led on electricity service in 960 settings and increased the median import bill by $2.60 billion.",
    )
    c.showPage()


def policy():
    page(
        3,
        "Sensitivity    /    mixed portfolio",
        "What changes the result for Mixed?",
        "Each bar averages 512 comparisons that change one condition and hold the other nine fixed. The outcome is the change in extra job-years relative to Continuation over 25 years.",
    )
    labels = {
        "oil": "Oil receipts and sales    80% to 100%",
        "inflow": "Water inflow    60% to 100%",
        "heat": "Cooling demand factor    1 to 1.3",
        "port_capacity_t": "Import capacity    4,500 to 85,000 t",
        "bank_inflow_m": "Bank funding    $1.1bn to $1.8bn",
        "technicians": "Technicians    18,000 to 31,500",
        "cost": "Capital cost factor    1 to 1.28",
        "ai": "AI eligibility    32% to 85%",
        "contract_limit": "Contract share    30% to 48%",
        "grid_loss": "Network losses    18% to 32%",
    }
    drivers = [r for r in csv_table("effects") if r["package"] == "Mixed" and not r["interaction_with"]]
    drivers.sort(key=lambda r: -abs(float(r["extra_job_years"])))
    y = 175
    zero = 320
    box(zero, 157, 0.65, 236, SLATE)
    for r in drivers:
        change = float(r["extra_job_years"])
        text(M, y, labels[r["driver"]], 9.7)
        length = abs(change) / 1000
        shade = SEA if change > 0 else AMBER
        box(zero if change > 0 else zero - length, y - 9, length, 9, shade)
        text(END, y, f"{change:+,.0f}", 10, BOLD, shade, True)
        y += 23
    title(429, "The value of port access depends on oil revenue")
    note(
        451,
        "A larger import allowance added 41,564 job-years to Mixed's advantage during the oil shock. At reference receipts, the same change added 110,175. The gap of 68,611 is the interaction, averaged over 256 matched sets of the other eight conditions.",
    )
    title(525, "Reserving more for contracts can slow expansion")
    note(
        547,
        "Raising the share set aside for contracts from 30% to 48% reduced job-years in 418 of 512 pairs. Average public capital fell by $633m. The average value left unreplaced fell by $201m, while the value due for renewal fell by $409m. Less equipment reached retirement in the first place.",
    )
    title(623, "AI access and employment are different outcomes")
    note(
        645,
        "Higher eligibility increased the mean active user count by about 130,263 and added $736m to average cumulative AI spending. Mixed gained only 32 extra job-years on average relative to Continuation, which also had higher eligibility.",
    )
    callout(
        708,
        "Interpret these results within the tested ranges",
        "The bars compare specific endpoints. They do not price the national reforms needed to supply more technicians, bank funding or port access.",
        h=66,
    )
    c.showPage()


def methods():
    page(
        4,
        "Study design    /    limitations",
        "How to read the experiment",
        "Every combination of ten two-level inputs was simulated under the Renewal first rule. The 1,024 settings are equally weighted for comparison. Their frequencies are not probabilities.",
    )
    names = [
        "Crude sales and government oil revenue",
        "Renewable water inflow",
        "Electricity network losses",
        "Cooling demand factor",
        "Programme import capacity, tonnes per year",
        "Bank funding, USD million per month",
        "Available technicians",
        "Capital cost factor",
        "AI adoption eligibility",
        "Capital budget reserved for contracts",
    ]
    pct = {"oil", "inflow", "grid_loss", "ai", "contract_limit"}
    rows = []
    for label, (k, a) in zip(names, SPEC["axes"].items(), strict=True):
        levels = [f"{x:.0%}" if k in pct else f"{x:,}" for x in a["levels"]]
        rows.append([label, *levels, "-".join(map(str, a["years"]))])
    table(
        163,
        ["Input", "Low", "High", "Years included"],
        [239, 77, 77, FULL - 393],
        rows,
        height=21,
        size=10.2,
    )
    title(429, "What the accounts establish")
    note(
        451,
        "The model checks monthly money, government, debt, credit, foreign exchange, goods, electricity, water, material, worker, population and budget balances. Each portfolio has the same $25bn authorisation. Unspent allocations stay with existing work. Amounts are undiscounted constant model dollars.",
    )
    title(535, "What still needs evidence")
    note(
        557,
        "The household survey implies more spending than the income account can fund. Even after assumed savings, peak annual unmet spending ranges from $29.74bn to $30.75bn. The gap may reflect coverage, informal income or missing transfers. It cannot establish how much households actually borrow or go without.",
    )
    note(
        632,
        "Verify service prices, renewal costs and local demand before expansion. Actual capacity, labour responses and bank inflows remain uncertain. More scenarios test sensitivity without validating those assumptions.",
    )
    callout(
        699,
        "Reproduction and sources",
        "Cylinder Seal national model 3a38031. All 320 earlier comparisons matched. The study covers 256,000 simulated years and 3,072,000 months. The linked repository contains run records, input sources, calculations, tests and instructions.",
        h=80,
    )
    c.showPage()


if __name__ == "__main__":
    c = Canvas(sys.argv[1], pagesize=A4, invariant=1, pageCompression=1)
    c.setTitle("Iraq's investment choices under stress")
    c.setCreator("Cylinder Seal")
    c.setSubject("Deterministic comparison of 10,240 Iraqi national simulations, 2027-2051")
    c.setAuthor("Cylinder Seal national study")
    for draw in (financing, portfolios, policy, methods):
        draw()
    c.save()
