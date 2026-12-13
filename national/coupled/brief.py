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
    rows = table("comparison.csv")
    raw = json.loads((root / "public.json").read_bytes())["rows"]

    trajectories = table("trajectory.csv")
    tests = table("sensitivity.csv")

    def get(p, a="Iraq", f="central", y=2051):
        return next(
            r
            for r in raw
            if (r["case"], r["area"], r["future"], r["year"]) == (p, a, f, y)
        )

    for k, file in [
        ("R", "Carlito-Regular"),
        ("B", "Carlito-Bold"),
        ("T", "LiberationSerif-Regular"),
    ]:
        pdfmetrics.registerFont(TTFont(k, "/usr/share/fonts/truetype/" + file + ".ttf"))
    W, H = A4
    c = Canvas(str(root / "output/pdf/iraq-coupled.pdf"), pagesize=A4, invariant=1)
    c.setTitle("Iraq | What would it take to improve everyday life?")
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
        text(45, 37, "IRAQ     /     DEVELOPMENT STUDY", 10, green, "B")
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
        text(550, 813, f"{n}   /   4", 10, ink, "B", True)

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
            "https://github.com/modernecotech/cylinder_seal/tree/main/national/coupled"
            + target,
            (45, H - y - 4, 545, H - y + 10),
        )

    page(
        1,
        "01   /   The national choice",
        "Can better services keep up?",
        "Only the largest service expansion reverses the decline in secure time under central assumptions. It redirects $187 billion of investment over 25 years. The result depends on how much service each dollar buys.",
    )
    label(45, 188, "Secure hours per adult per week under central assumptions")
    para(
        45,
        209,
        "Free time weighted by service access, ability to afford essentials and coverage of care needs.",
        size=11,
    )
    tracks = [
        ("expansion", "Expansion", green),
        ("linked", "Linked pilots", orange),
        ("reference", "Reference", dim),
    ]
    for tick in range(20, 51, 10):
        y = 415 - (tick - 20) * 5.6
        text(64, y + 4, str(tick), 10, dim, "B", True)
        rule(75, y, 440, y)
    for year in (2027, 2031, 2035, 2040, 2045, 2051):
        text(75 + 15 * (year - 2027) - 10, 435, str(year), 10, dim)
    for case, name, col in tracks:
        data = [
            float(r["secure_h"])
            for r in trajectories
            if r["case"] == case and r["future"] == "central"
        ]
        assert len(data) == 25
        yy = [415 - (v - 20) * 5.6 for v in data]
        for i in range(24):
            rule(75 + 15 * i, yy[i], 90 + 15 * i, yy[i + 1], col, 2.5)
        rect(432, yy[-1] - 3, 6, 6, col)
        text(447, yy[-1] + 3, name, 10, col, "B")
        text(550, yy[-1] + 3, f"{data[-1]:.2f}", 10, col, "B", True)
    label(45, 475, "What changes between 2027 and 2051?")
    tab(
        491,
        [122, 81, 85, 105, 112],
        ["Plan", "Start, h", "End, h", "Access at end", "Security at end"],
        [
            [
                name,
                f"{get(case, y=2027)['secure_h']:.2f}",
                f"{get(case)['secure_h']:.2f}",
                f"{get(case)['service_pct']:.1f}%",
                f"{get(case)['essential_pct']:.1f}%",
            ]
            for case, name, _ in tracks
        ],
    )
    para(
        45,
        623,
        "Both investment plans fund local work in Baghdad, Nineveh and Dhi Qar. The linked plan phases in up to $1.6bn a year for wider services. Expansion raises that target to $11.8bn. The reference holds inherited responsibilities and the proposed railway in common.",
    )
    call(
        685,
        "Why the reference falls",
        "The model spreads largely fixed services over a growing population. Service access drops from 84.9% to 55.4%. Access and security are simulated indices. A ceiling near 100% cannot certify universal coverage.",
    )
    source(
        782,
        "Follow the annual results and assumptions   /   trajectory.csv",
        "/trajectory.csv",
    )
    c.showPage()
    page(
        2,
        "02   /   One intervention",
        "Who pays for care in Baghdad?",
        "Compare the Baghdad pilot alone with the reference. Both include the full proposed rail plan once. New care centres and literary rooms open only after construction and require yearly operating funds.",
    )
    label(45, 188, "2027   /   Authorise and build")
    para(
        45,
        211,
        "The first order buys $203.00m of facilities and puts $8.12m aside for disposal. An external loan supplies $40.60m. Cancelling $172.71m of other investment covers the rest and a $2.19m decline in tax. No care places open in the purchase year.",
    )
    label(45, 285, "2051   /   Run the service and trace the effects")
    city = get("baghdad", "Baghdad")
    comp = get("reference", "Baghdad")
    net = get("baghdad")["contribution_m"]
    tab(
        303,
        [277, 112, 116],
        ["Annual result", "Reference", "With pilot"],
        [
            ["Available places in the new centres", "0", f"{city['care_places']:,.0f}"],
            ["New care hours available", "0", f"{city['care_h'] / 1e6:.1f} million"],
            [
                "Potential travel hours saved",
                "0",
                f"{city['travel_saved_h'] / 1e6:.2f} million",
            ],
            [
                "Cultural maintenance jobs outstanding",
                f"{comp['backlog']:,.0f}",
                f"{city['backlog']:,.0f}",
            ],
            [
                "Carers’ secure hours per week in Baghdad",
                f"{comp['carer_secure_h']:.2f}",
                f"{city['carer_secure_h']:.2f}",
            ],
            [
                "Baghdad household income change",
                "—",
                f"{city['contribution_m']:+.2f}m USD",
            ],
            [
                "Other areas’ income change",
                "—",
                f"{net - city['contribution_m']:+.2f}m USD",
            ],
            ["National income change for households", "—", f"{net:+.2f}m USD"],
        ],
        row=25,
    )
    para(
        45,
        554,
        "Operations cost $154.5m and redirect 72 GWh and 0.87 million m³ of water. Other users face interruptions. Lost earnings outside Baghdad exceed the city’s income gain. The water pressure formula also leaves about four fewer healthy hectares in Hammar Marsh. This small difference needs field testing.",
    )
    call(
        639,
        "After 2051   /   The cost of continuing",
        "Debt still outstanding is $58.2m. The $36m retirement fund covers disposal. Replacing the surviving stock as it expires would cost $936m including new disposal deposits, before another year of operating costs.",
        95,
    )
    source(
        765,
        "Trace each year of the pilot and its reference   /   baghdad.csv",
        "/baghdad.csv",
    )
    c.showPage()
    page(
        3,
        "03   /   Place and resources",
        "What limits local delivery?",
        "Pilot contracts use labour, electricity, water, materials and public funds. A funded facility can sit idle, a trained crew can lack grain, and a restoration team can exhaust the eligible area.",
    )
    label(45, 191, "Nineveh    /    Rehabilitate wheat handling")

    def across(plan, area, keys):
        return [
            [title]
            + [
                f"{get(plan, area, f)[key]:,.{precision}f}"
                for f in ("central", "drought")
            ]
            for title, key, precision in keys
        ]

    tab(
        208,
        [271, 117, 117],
        ["Mill pilot alone in 2051", "Central", "Drought"],
        across(
            "food",
            "Nineveh",
            [
                ("Wheat handled, tonnes", "milled_t", 0),
                ("Loss avoided, tonnes", "food_t", 0),
                ("Value after additional freight, $m", "food_value_m", 2),
                ("Operation and upkeep, $m", "upkeep_m", 2),
            ],
        ),
    )
    para(
        45,
        368,
        "Only losses prevented count as extra food. Even in the central case, that value covers less than half of annual operating costs. A buyer, other benefits or a funded public purpose would need to justify the difference.",
    )
    label(45, 451, "Hammar Marsh    /    Restore habitat and maintain reed craft")
    tab(
        469,
        [271, 117, 117],
        ["Marsh pilot alone in 2051", "Central", "Drought"],
        across(
            "marsh",
            "Dhi Qar",
            [
                ("Water reaching suitable conditions, million m³", "seasonal_mm3", 2),
                ("Healthy habitat, simulated ha", "healthy_ha", 0),
                ("Failed establishment, ha", "failure_ha", 0),
                ("Unused treatment capacity, ha", "unused_ha", 0),
                ("Craft maintenance jobs completed", "maintained", 1),
            ],
        ),
        row=24,
    )
    call(
        640,
        "Local evidence would change the decision",
        "The recorded 180,000 ha boundary sets a ceiling. The opening healthy share of 35%, annual pressure and survival are assumed. Verify seasonal flows, salt levels, habitat condition and current repair orders. Craft work can continue even when planting fails.",
        99,
    )
    source(
        765,
        "See regional sources, assumptions and missing evidence   /   REGIONS.md",
        "/REGIONS.md",
    )
    c.showPage()
    page(
        4,
        "04   /   Stress tests",
        "What would reverse the result?",
        "Each test below changes one assumption for the large expansion. A tighter electricity allowance or fewer delivered services per dollar can turn an improvement into a decline in secure time.",
    )
    label(45, 185, "Central expansion under alternative assumptions")
    tab(
        204,
        [233, 79, 86, 107],
        ["One change", "Start, h", "End, h", "Output, $bn"],
        [
            [
                name,
                f"{float(tests[i]['start_h']):.2f}",
                f"{float(tests[i]['secure_h']):.2f}",
                f"{float(tests[i]['total_change_va_m']) / 1000:+.2f}",
            ]
            for name, i in [
                ("Original assumptions", 0),
                ("Essentials cost $2,149 per adult", 1),
                ("Service delivery falls to 65%", 3),
                ("Foregone return rises from 4% to 12%", 5),
                ("Power share falls from 3% to 0.3%", 10),
            ]
        ],
    )
    para(
        45,
        391,
        "Hours compare 2027 and 2051 within each case. Output is the sum of changes in national value added against the reference over 25 years, in constant dollars before discounting. It can rise when paid staff are idle. Check services alongside output.",
        size=11,
    )
    label(45, 464, "How often did living conditions improve?")
    assert len(rows) == 384
    for i, (scale, color) in enumerate([(1600, dim), (7600, orange), (11800, green)]):
        have = [int(r["secure_gains"]) for r in rows if int(r["service_m"]) == scale]
        assert min(have) == max(have)
        y = 490 + i * 29
        text(45, y + 8, f"${scale / 1000:.1f}bn target", 11, ink, "B")
        for j in range(12):
            rect(154 + 26 * j, y - 3, 22, 14, color if j < have[0] else pale)
        text(549, y + 8, f"{have[0]} of 12", 11, color, "B", True)
    para(
        45,
        588,
        "Each annual target has 128 designs. Bars count futures with more secure hours at the end than at the start, across 4,608 deterministic runs. All designs fall under oil, heat, trade, population-growth, outage and combined stresses. The futures have no assigned probabilities.",
    )
    call(
        665,
        "Where to test first",
        "Measure operating cost per person served and the output of investments at risk of cancellation. Prices, credit supply and population follow inherited paths. Balanced books cannot establish that these paths are sustainable.",
        92,
    )
    source(
        778,
        "Inspect matched cases, tests and the limits of the accounts   /   Methods",
        "/METHODS.md",
    )
    c.showPage()
    c.save()


if __name__ == "__main__":
    main()
