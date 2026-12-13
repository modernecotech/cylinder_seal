"""Print the development comparison from frozen tables with ReportLab and Carlito."""

import csv
import json
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

root = Path(__file__).resolve().parent


def table(name):
    with (root / name).open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def main():
    (root / "output/pdf").mkdir(parents=True, exist_ok=True)
    rows = json.loads((root / "public.json").read_bytes())["rows"]
    by = {
        (x["future"], x["level"], x["policy"], x["research"], x["year"]): x
        for x in rows
    }

    def get(
        owner="citizen", year=2051, level="near", research="learning", future="normal"
    ):
        return by[future, level, owner, research, year]

    controls = table("controls.csv")
    assert len(by) == 9000 and len(table("comparison.csv")) == 480
    for k, file in [
        ("R", "Carlito-Regular"),
        ("B", "Carlito-Bold"),
        ("T", "LiberationSerif-Regular"),
    ]:
        pdfmetrics.registerFont(TTFont(k, "/usr/share/fonts/truetype/" + file + ".ttf"))
    W, H = A4
    c = Canvas(
        str(root / "output/pdf/iraq-work-and-ownership.pdf"), pagesize=A4, invariant=1
    )
    c.setTitle("Iraq | Who gains when machines do more?")
    c.setAuthor("Cylinder Seal | Iraq development study")
    ink = "#113842"
    pale = "#e7f2ee"
    dim = "#405c68"
    orange = "#ae431d"
    green = "#006c61"
    white = "#ffffff"
    line = "#c8d8d6"

    def rect(x, y, w, h, col):
        c.setFillColor(HexColor(col))
        c.rect(x, H - y - h, w, h, stroke=0, fill=1)

    def rule(x, y, x2, y2, col=line, lw=0.7):
        c.setStrokeColor(HexColor(col))
        c.setLineWidth(lw)
        c.line(x, H - y, x2, H - y2)

    def text(x, y, s, b=11, col=ink, font="R", right=False):
        c.setFillColor(HexColor(col))
        c.setFont(font, b)
        width = pdfmetrics.stringWidth(s, font, b)
        assert (x - width if right else x) >= 0 and (x if right else x + width) < W, (
            s,
            width,
        )
        (c.drawRightString if right else c.drawString)(x, H - y, s)

    def para(x, y, words, w=498, size=12, leading=16, col=dim):
        lines = simpleSplit(words, "R", size, w)
        for i, v in enumerate(lines):
            text(x, y + leading * i, v, size, col)
        return y + leading * len(lines)

    def page(n, k, title, sub):
        rect(0, 0, W, 7, green)
        text(45, 37, "IRAQ     /     WORK AND OWNERSHIP", 10, green, "B")
        text(550, 37, k.upper(), 10, dim, "B", True)
        rule(45, 48, 550, 48)
        text(45, 89, title, 27, ink, "T")
        assert para(45, 117, sub, size=13, leading=17) < 178
        rule(45, 793, 550, 793)
        text(
            45,
            813,
            "Cylinder Seal    /    2027-2051    /    Illustrative simulation",
            10,
            dim,
        )
        text(550, 813, f"{n}   /   6", 10, ink, "B", True)

    def label(x, y, s):
        text(x, y, s, 14, ink, "B")

    def tab(y, widths, header, items, row=27, fs=11):
        rect(45, y, 505, row, ink)
        for i, vals in enumerate([header] + items):
            left = 45
            Y = y + i * row
            if i and i % 2:
                rect(45, Y, 505, row, "#f0f6f4")
            for j, (s, w) in enumerate(zip(vals, widths)):
                font = "B" if not i or j == 0 else "R"
                assert pdfmetrics.stringWidth(s, font, fs) < w - 9, (s, w)
                text(
                    left + w - 8 if j else left + 8,
                    Y + row * 0.64,
                    s,
                    fs,
                    white if not i else ink,
                    font,
                    bool(j),
                )
                left += w
        rule(45, y + (1 + len(items)) * row, 550, y + (1 + len(items)) * row)

    def call(y, t, s, h=83):
        rect(45, y, 505, h, pale)
        rect(45, y, 3, h, green)
        label(58, y + 21, t)
        end = para(58, y + 41, s, 477, 11.3, 14)
        assert end < y + h + 10, (end, t)

    def source(y, label, target):
        text(45, y, label, 10, green, "B")
        c.linkURL(
            "https://github.com/modernecotech/cylinder_seal/tree/main/national/transition"
            + target,
            (45, H - y - 4, 545, H - y + 10),
        )

    blue = "#245590"

    def graph(lines, key, top, ceiling):
        for tick in range(5):
            y = top + 156 - 39 * tick
            rule(78, y, 533, y)
            text(69, y + 3, f"{ceiling * tick / 4:g}", 10, dim, "R", True)
        for yr in (2027, 2033, 2039, 2045, 2051):
            text(66 + (yr - 2027) * 19, top + 174, str(yr), 10, dim)
        for i, (name, col, opts) in enumerate(lines):
            x = 77 + i * 157
            rule(x, top - 18, x + 15, top - 18, col, 2.8)
            text(x + 19, top - 15, name, 10, col, "B")
            last = None
            for year in range(2027, 2052):
                p = (
                    78 + (year - 2027) * 19,
                    top + 156 * (1 - get(year=year, **opts)[key] / ceiling),
                )
                if last:
                    rule(*last, *p, col, 2)
                last = p
            c.setFillColor(HexColor(col))
            c.circle(last[0], H - last[1], 3, stroke=0, fill=1)

    page(
        1,
        "Distribution",
        "Who gains when machines do more?",
        "In a hypothetical Iraq with the same machines, electricity, water and output, the share of adults with secure essentials in 2051 ranges from 46% to 73%. What changes is who receives the returns.",
    )
    label(45, 183, "Secure hours a week for lower-income adults")
    graph(
        [
            ("Private returns", orange, {"owner": "private"}),
            ("Citizen fund", blue, {}),
            ("Essential bills", green, {"owner": "services"}),
        ],
        "low_secure_h",
        226,
        32,
    )
    label(45, 439, "One production path, five ways to share the proceeds in 2051")
    table_rows = []
    for k, name in [
        ("private", "Private returns"),
        ("citizen", "Citizen fund"),
        ("services", "Essential bills"),
        ("cooperative", "Cooperative"),
        ("mixed", "Mixed"),
    ]:
        r = get(k)
        table_rows.append(
            [name, f"{r['essential_pct']:.1f}%"]
            + [
                f"{r[field]:.2f}"
                for field in (
                    "secure_h",
                    "low_secure_h",
                    "carer_secure_h",
                    "owner_secure_h",
                )
            ]
        )
    tab(
        455,
        [119, 85, 77, 94, 63, 67],
        [
            "Distribution",
            "Essentials",
            "All adults",
            "Lower income",
            "Carers",
            "Owners",
        ],
        table_rows,
    )
    para(
        45,
        636,
        "The final four columns show weekly time available for personal choices, weighted by affordability, service access and met care needs. Zero secure hours can reflect an unaffordable basket even when a person has free time.",
        size=11,
        leading=14,
    )
    call(
        694,
        "Why the comparison matters",
        "All five plans release 96.5% of conventional work hours. The services plan covers up to $10bn in delivered essential bills and pays the rest equally. The four household groups are synthetic. The basket, distribution and time choices need local evidence.",
    )
    source(785, "Open the English comparison and definitions", "/READER.md")
    c.showPage()
    page(
        2,
        "Technology",
        "Eligibility is only the starting point",
        "Every paid task can be eligible in the speculative case. A machine still needs financing, a working controller, support and power. During a combined shock the transition can reverse.",
    )
    label(45, 183, "Paid hours released by automation, percent of conventional work")
    graph(
        [
            ("Ordinary trade", green, {}),
            ("Import shock", blue, {"future": "embargo"}),
            ("Combined shocks", orange, {"future": "overlap"}),
        ],
        "automated_pct",
        226,
        100,
    )
    label(45, 439, "Three technology packages under ordinary trade in 2051")
    items = []
    for k, name in [
        ("modest", "Modest"),
        ("extensive", "Extensive"),
        ("near", "Near-total"),
    ]:
        r = get(level=k)
        items.append(
            [
                name,
                f"{r['automated_pct']:.1f}%",
                f"{r['paid_h']:.2f}",
                f"{r['automation_gwh']:,.0f}",
                f"{r['secure_h']:.2f}",
            ]
        )
    tab(
        455,
        [99, 86, 96, 123, 101],
        ["Package", "Released", "Paid h/week", "Automation GWh", "Secure h/week"],
        items,
    )
    para(
        45,
        590,
        "Hours average over adults, including those outside paid employment. The near-total case assumes cheaper, more efficient equipment and much lower error rates. Its lower electricity use than extensive automation depends on those assumptions. The two plans do not isolate adoption alone.",
    )
    call(
        682,
        "What the machinery still requires",
        "The near-total plan uses about 984 GWh for automation in 2051. The whole programme uses 2,385 GWh and 190 million cubic metres of water. It leaves an estimated $23.58bn of replacement needs. Those obligations remain after the final year.",
        91,
    )
    source(
        785, "Inspect the task assumptions, supervision and hardware lives", "/TASKS.md"
    )
    c.showPage()
    page(
        3,
        "Payment schedule",
        "Who waits for the money?",
        "Public capital pays for equipment first. In 2028 only $2.67bn of a requested $10.08bn of transition pay reaches households if public advances are collected immediately. The payment order is a policy choice.",
    )
    label(45, 182, "One change to the citizen fund under ordinary trade")
    items = []
    for row in controls[:2]:
        items.append(
            [
                "Capital first" if row["change"] == "{}" else "Protection first",
                *[
                    f"{float(row[k]) / 1000:.2f}"
                    for k in (
                        "in_2028_compensation_m",
                        "in_2028_compensation_gap_m",
                        "in_2028_unrecovered_m",
                    )
                ],
                row["first_repayment_complete"],
            ]
        )
    tab(
        198,
        [125, 80, 86, 110, 104],
        ["Priority", "Paid, $bn", "Gap, $bn", "Still owed, $bn", "First clearance"],
        items,
    )
    para(
        45,
        300,
        "The table shows 2028 payments and the first year all outstanding advances clear. Both rules pay for current operations. Protecting households first raises lower-income secure time from 2.06 to 3.94 hours a week in 2028. It still falls below 5.23 hours in 2027.",
    )
    label(45, 399, "When imports become prohibitively expensive")
    para(
        45,
        425,
        "Over 25 years the same change reduces cumulative unpaid protection from $51.86bn to $1.45bn. The Treasury has $18.11bn of advances outstanding in 2051, and the lower-income group finishes at 2.56 secure hours instead of 5.59. Earlier protection can carry a later cost.",
    )
    label(45, 527, "Which commitments are already protected?")
    para(
        45,
        553,
        "The inherited salary and pension obligations and the full proposed Baghdad railway stay in the national accounts. New investment redirects other paid capital and can reduce future service. The ordinary path still ends with about $479bn of total government debt. Balancing the books cannot establish affordability.",
    )
    call(
        676,
        "Separate the promises",
        "Funding 80% of newly displaced earnings for five years is an assumed commitment. Asking for 100% while protecting income first still leaves a cumulative gap of about $15.5bn under ordinary trade. All figures are in constant model USD.",
        94,
    )
    source(785, "Inspect the payment controls and other experiments", "/controls.csv")
    c.showPage()
    page(
        4,
        "Domestic capability",
        "Can a failed trial change the next bid?",
        "The external materials score stays at 1. Paid experiments can improve later performance. A qualification opens a route to compete. Suppliers still need a buyer, inputs and a competitive quote.",
    )
    label(45, 183, "Domestic cells under ordinary trade, 2027–2051")
    items = []
    for k, label_text in [
        ("stagnant", "External only"),
        ("failure", "Stalled learning"),
        ("learning", "Paid learning"),
        ("partner", "Partnership"),
    ]:
        data = [get(year=y, research=k) for y in range(2027, 2052)]
        first = next((str(r["year"]) for r in data if r["cell_ready"]), "Never")
        items.append(
            [
                label_text,
                first,
                str(sum(r["trials"] for r in data)),
                str(sum(r["failed"] for r in data)),
                f"{sum(r['research_m'] for r in data):.1f}",
                f"{sum(r['cell_orders_mwh'] for r in data):,.1f}",
            ]
        )
    tab(
        200,
        [114, 80, 53, 56, 99, 103],
        ["Research", "First pass¹", "Trials", "Failed", "All tests, $m", "Orders, MWh"],
        items,
    )
    para(
        45,
        354,
        "¹ First year of eligibility for local cells. Trial counts and spending cover all five product families. Orders are new nameplate capacity. Under cheap imports, partners pass but win no domestic cell orders.",
        size=11,
        leading=14,
    )
    label(45, 430, "How often did both measures improve?")
    para(
        45,
        456,
        "Each of 480 designs faced six futures. In 1,076 of 2,880 paths, national and lower-income secure hours both rose from 2027 to 2051. Neither the higher-population nor the combined-shock future produced a joint improvement. All 480 designs hit financing stress in the combined shock.",
    )
    label(45, 564, "What to measure before choosing")
    para(
        45,
        590,
        "Measure task accuracy, interruptions, maintenance time and the full cost of a verified result. Test actual converted salt and carbon yields. Ask households about care, earnings and control over released time. Track local water use, protected habitats and cultural participation separately.",
    )
    call(
        681,
        "Interpreting the evidence",
        "The original 360 explorer paths are a subset of this search. Another 29 controls vary individual rules and timing. These are unweighted experiments. The national totals depend on inherited prices, credit and synthetic households. No dates predict factory readiness.",
        92,
    )
    source(785, "Open the model, evidence and tests", "/README.md")
    c.showPage()
    page(
        5,
        "Household continuity",
        "How long do households fall behind?",
        "A payment can meet its target while a family still loses secure time. Compare each transition with the same external conditions and no new automation orders. Earlier AI use remains in both paths.",
    )
    scenarios = json.loads((root / "schedules.json").read_bytes())

    def series(code, future="normal"):
        return [
            a
            for a in scenarios["rows"]
            if a["future"] == future
            and a["policy"] == "citizen"
            and a["schedule"] == code
        ]

    label(45, 181, "Lower-income adults under ordinary trade, 2027–2051")
    items = []
    for code in ("capital", "protect", "phased", "bridge", "targeted"):
        years = series(code)
        short = [max(0, a["ref_low_secure_h"] - a["low_secure_h"]) for a in years]
        items.append(
            [
                scenarios["schedules"][code]["title"],
                f"{years[1]['low_secure_h']:.2f}",
                str(sum(x > 0 for x in short)),
                f"{52 * sum(short):,.0f}",
                f"{sum(a['compensation_gap_m'] for a in years) / 1000:.2f}",
            ]
        )
    tab(
        197,
        [138, 78, 94, 93, 102],
        ["Policy", "2028 h/wk", "Years behind", "Lost hours", "Pay gap, $bn"],
        items,
    )
    para(
        45,
        378,
        "Lost hours add only the weekly secure-time deficits multiplied by 52. Later gains cannot cancel earlier losses in this measure. The calculation represents a synthetic adult in each year. The dollar gap covers the whole country.",
        size=11,
        leading=14,
    )
    label(45, 453, "How does the same $10.08bn affect disposable income in 2028?")
    choices = [series(k)[1] for k in ("protect", "targeted")]
    tab(
        469,
        [141, 117, 104, 143],
        ["Average per adult", "Proportional", "Targeted", "Change, USD"],
        [
            [
                name,
                *[f"${r[k]:,.0f}" for r in choices],
                f"{choices[1][k] - choices[0][k]:+,.0f}",
            ]
            for name, k in [
                ("Lower income", "low_disposable"),
                ("Carers", "carer_disposable"),
            ]
        ],
    )
    para(
        45,
        575,
        "Changing the weights reduces annual disposable income by $98 for the middle group and $474 for owners. The simulation assumes that money reaches the intended groups. Real access and registration costs need local evidence.",
    )
    call(
        675,
        "What pre-funding costs",
        "Setting aside $8bn of 2027 investment lowers the opening secure-time index from 5.23 to 4.87 hours. The fund pays $7.41bn in 2028. Its remaining $0.59bn goes back to the Treasury in 2037. This money cannot also finance a factory.",
        94,
    )
    source(
        785,
        "Inspect payment timing, group weights and matching rules",
        "/CONTINUITY.md",
    )
    c.showPage()
    page(
        6,
        "Power and resilience",
        "Who gets the next unit of electricity?",
        "By 2051, under higher population growth, the reference rule allocates no electricity to new tasks. New generators still deliver 8,703 GWh. What happens if the same 12% allocation can include that supply?",
    )
    label(45, 182, "Citizen fund with protection first, higher population in 2051")
    power = [
        r
        for r in table("power.csv")
        if r["future"] == "growth" and r["policy"] == "citizen" and r["hold"] == "1"
    ]
    assert len(power) == 5
    tab(
        198,
        [91, 102, 98, 98, 116],
        ["Included", "Diverted GWh", "Automated", "All adults", "Lower income"],
        [
            [
                f"{float(r['new_supply_share']):.0%}",
                f"{float(r['end_new_power_used_gwh']):,.0f}",
                f"{float(r['end_automated_pct']):.1f}%",
                f"{float(r['end_secure_h']):.2f}",
                f"{float(r['end_low_secure_h']):.2f}",
            ]
            for r in power
        ],
    )
    para(
        45,
        379,
        "Included is the fraction of dependable new deliveries entering the 12% rule. The final columns show weekly secure hours. Fully including this supply adds 1,044 GWh to other users’ shortfall. At the same power setting, spending nothing on new task equipment yields 27.45 secure hours nationally and 4.14 for lower-income adults.",
        size=11,
        leading=14,
    )
    label(45, 468, "Why partial access can look worse")
    para(
        45,
        494,
        "When only half the supply enters the rule, unserved machine work triggers a hold on distributions. The pool accumulates $271.74bn. Removing that hold raises lower-income secure time from 0.09 to 8.13 hours while $484m of task operation remains unfunded. The distribution rule drives much of this result.",
        size=11.6,
        leading=15,
    )
    label(45, 589, "A different failure under restricted imports")
    para(
        45,
        614,
        "Pausing new equipment orders below 25% parts access closes the citizen fund’s $1.45bn protection gap. Outstanding advances fall from $18.11bn to $12.20bn. Under combined shocks, the same rule clears the advances but task automation falls to zero.",
        size=11.6,
        leading=15,
    )
    call(
        685,
        "What the wider search found",
        "Of 4,320 paths, 1,850 met the protection target and recovered advances. Only 1,340 of those still automated work in 2051. None of the 720 schedules met all three conditions across all six futures under the original grid rule.",
        88,
    )
    source(
        785,
        "Compare all power rules with the same alternatives in the evidence table",
        "/power.csv",
    )
    c.save()


if __name__ == "__main__":
    main()
