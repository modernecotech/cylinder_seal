"""Print the atlas comparison from frozen tables with ReportLab and Carlito."""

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
    pairs = table("experiments.csv")

    def get(p, a="Iraq", f="central", y=2051):
        return next(
            r
            for r in raw
            if (r["path"], r["area"], r["future"], r["year"]) == (p, a, f, y)
        )

    def result(case, area="Iraq"):
        rec = next(
            r
            for r in pairs
            if (r["case"], r["area"], r["year"], r["future"])
            == (case, area, "2051", "central")
        )
        return {
            k: float(v)
            for k, v in rec.items()
            if k not in ("case", "base", "area", "change", "future") and v
        }

    for k, file in [
        ("R", "Carlito-Regular"),
        ("B", "Carlito-Bold"),
        ("T", "LiberationSerif-Regular"),
    ]:
        pdfmetrics.registerFont(TTFont(k, "/usr/share/fonts/truetype/" + file + ".ttf"))
    W, H = A4
    c = Canvas(str(root / "output/pdf/iraq-atlas.pdf"), pagesize=A4, invariant=1)
    c.setTitle("Iraq | How place changes the investment choice")
    c.setAuthor("Cylinder Seal | Iraq development atlas")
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
        text(45, 37, "IRAQ     /     DEVELOPMENT ATLAS", 10, green, "B")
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
            "https://github.com/modernecotech/cylinder_seal/tree/main/national/atlas"
            + target,
            (45, H - y - 4, 545, H - y + 10),
        )

    page(
        1,
        "01   /   The national choice",
        "What could each place contribute?",
        "In this simulation, maintenance gives the highest national service access in 2051. An industrial programme saves the most grain. Restoring wetlands and setting land aside can raise habitat condition but require more water.",
    )
    label(45, 189, "Eight national pathways under the same central assumptions")
    text(
        45,
        210,
        "The first three indices run from 0 to 100. Grain is annual loss avoided in 2051.",
        11,
        dim,
    )
    options = {
        "hold": "No new orders",
        "maintain": "Maintenance",
        "industry": "Industry",
        "restore": "Restoration",
        "knowledge": "Learning and care",
        "automation": "Shared automation",
        "combined": "Combined",
        "conserve": "Conservation",
    }
    tab(
        228,
        [128, 59, 59, 62, 66, 68, 63],
        ["Programme", "Access", "Habitat", "Culture", "Grain kt", "Water", "Cash"],
        [
            [
                label_,
                *[f"{r[k]:.1f}" for k in ("access_pct", "habitat_pct", "culture_pct")],
                f"{r['food_t'] / 1000:.1f}",
                f"{r['water_mm3']:,.0f}",
                f"{r['spend_m'] / 1000:.2f}",
            ]
            for key, label_ in options.items()
            for r in [get(key)]
        ],
        row=25,
    )
    para(
        45,
        477,
        "Water is cumulative fresh withdrawal in million cubic metres. Cash is gross spending in USD billions, including loan service. Both cover 2027-2051. Existing services and the full Baghdad railway stay in every case. Zero means no new programme activity.",
        size=11,
        leading=14,
    )
    call(
        537,
        "Why the totals differ",
        "Each programme can redirect up to $1.15bn a year in this central case. It can borrow for up to 15% of new purchase bills. Unused funds, the timing of orders and later loan payments change how much each programme actually spends.",
        h=92,
    )
    label(45, 665, "Who is included?")
    para(
        45,
        686,
        "The register covers 46,118,793 census residents in 18 reporting areas. It retains separate climate records for Halabja and Sulaymaniyah. Some production tables omit Kurdistan Region areas. The atlas displays those gaps and keeps simulation proxies separate.",
        size=11.5,
        leading=15,
    )
    source(
        769,
        "Evidence and geographic coverage     /     Read the register guide",
        "/REGISTER.md",
    )
    c.showPage()
    page(
        2,
        "02   /   Local consequences",
        "A marsh and a grain corridor",
        "Dhi Qar has a stake in the Central Marshes and Hammar Marsh. Compare restoration with industry over time, then follow the wheat that can move from Nineveh to buyers.",
    )
    label(45, 176, "Dhi Qar    /    Habitat condition index")
    for x, col, name in [(45, green, "Restoration"), (166, orange, "Industry")]:
        rect(x, 195, 12, 7, col)
        text(x + 18, 202, name, 11, ink, "B")
    for i, y in enumerate([2031, 2040, 2051]):
        v = 230 + i * 42
        text(45, v + 10, str(y), 12, ink, "B")
        for j, path in enumerate(("restore", "industry")):
            a = get(path, "Dhi Qar", y=y)["habitat_pct"]
            rect(96, v + j * 15, 407, 10, pale)
            rect(96, v + j * 15, 4.07 * a, 10, [green, orange][j])
            text(544, v + j * 15 + 9, f"{a:.1f}", 11, ink, "B", True)
    para(
        45,
        372,
        "By 2051 the two programmes give similar access scores in Dhi Qar. Restoration draws 298 million m³ of fresh water over the period, compared with 1.8 million for industry. The habitat index uses assumed damage and recovery rates, with a one-year delay.",
        size=11.5,
        leading=15,
    )
    label(45, 454, "Nineveh    /    Industrial pathway, tonnes in 2051")
    tab(
        471,
        [193, 105, 104, 103],
        ["Wheat", "Central", "Drought", "Joint shock"],
        [
            [
                name,
                *[
                    f"{get('industry', 'Nineveh', f)[key]:,.0f}"
                    for f in ("central", "drought", "compound")
                ],
            ]
            for key, name in [
                ("harvest_t", "Available harvest"),
                ("installed_store_t", "Installed handling capacity"),
                ("operating_store_t", "Operating capacity"),
                ("food_t", "Estimated loss avoided"),
            ]
        ],
        row=24,
    )
    para(
        45,
        614,
        "The 2024 crop report estimates 1.39 million tonnes of wheat in Nineveh. Most came from rainfed land. In the simulation, the joint shock also reduces funds and electricity and raises the cost of imported equipment.",
        size=11.5,
        leading=15,
    )
    call(
        677,
        "A freight test",
        "Doubling assumed national freight capacity raises avoided losses in Nineveh from 47,454 to 59,619 tonnes. This measures the value of spare transport capacity. Building it would require a separate cost estimate.",
        h=79,
    )
    source(
        775,
        "Local evidence     /     Read the agricultural and industrial tables",
        "/PRODUCTION.md",
    )
    c.showPage()
    page(
        3,
        "03   /   Timing and geography",
        "Who gains when orders move?",
        "Keep the combined programme and the funding rules. Give bids from Basra three times their usual weight. National purchasing still depends on the same supply of people, materials and finance.",
    )
    label(45, 183, "The national total can conceal local losses")
    tab(
        200,
        [238, 92, 92, 83],
        ["2051 outcome", "Base", "Basra first", "Change"],
        [
            [label_, f"{a:,.1f}", f"{b:,.1f}", f"{b - a:+,.1f}"]
            for area, k, label_ in [
                ("Basra", "access_pct", "Basra service access index"),
                ("Qadisiyah", "access_pct", "Qadisiyah service access index"),
                ("Basra", "income_m", "Basra programme income ($m)"),
                ("Baghdad", "income_m", "Baghdad programme income ($m)"),
                ("Nineveh", "food_t", "Nineveh loss avoided (t)"),
                ("Iraq", "food_t", "Iraq loss avoided (t)"),
            ]
            for a, b in [
                (result("combined", area)[k], result("Basra priority", area)[k])
            ]
        ],
        row=24,
    )
    para(
        45,
        390,
        "Income includes paid programme hours and the local share of avoided grain losses after extra freight. Net gains to families depend on what would have happened to other jobs and spending. The model leaves that question open.",
        size=11.4,
        leading=15,
    )
    label(45, 471, "Change one start date at a time")
    tab(
        490,
        [222, 94, 94, 95],
        ["Across Iraq", "Base", "Care first", "Restore first"],
        [
            [
                name,
                *[
                    f"{result(case)[key] / scale:,.1f}"
                    for case in ("combined", "earlier care", "earlier restoration")
                ],
            ]
            for name, key, scale in [
                ("Potential care relief (million h)", "time_h", 1e6),
                ("Habitat index", "habitat_pct", 1),
                ("Fresh water to 2051 (million m³)", "water_mm3", 1),
            ]
        ],
        row=24,
    )
    para(
        45,
        607,
        "Moving either service from 2032 to 2027 changes which projects get funded first. Potential hours relieved in 2051 measure care that a service could cover. Only households can say whether this gave them more freely chosen time.",
        size=11.5,
        leading=15,
    )
    call(
        674,
        "A cost beyond the reporting window",
        "The combined case ends with $905m of programme debt. The next renewal of all remaining assets would cost $6.70bn at closing prices. At 3% the 2027 value of those renewals is $2.69bn. At 7% it falls to $0.85bn.",
        h=84,
    )
    source(
        776,
        "Matched changes     /     Download annual milestone comparisons",
        "/experiments.csv",
    )
    c.showPage()
    page(
        4,
        "04   /   Trade-offs",
        "Which priorities change the choice?",
        "Each of 3,072 economic designs faces the same 12 futures. These scenarios have no assigned probabilities. Each point below is one design, averaged across the twelve conditions.",
    )
    label(45, 178, "Grain loss avoided and habitat condition in 2051")
    for x, col, name in [
        (46, green, "On the five-objective frontier"),
        (264, "#8fa4a9", "Outperformed on those objectives"),
    ]:
        rect(x, 195, 10, 7, col)
        text(x + 16, 202, name, 10, ink, "B")
    for tick in (20, 40, 60, 80):
        y = 379 - (tick - 20) * 2.55
        rule(79, y, 527, y)
        text(66, y + 3, str(tick), 10, dim, "R", True)
    text(78, 222, "Habitat index", 10, dim)
    for tick in (0, 40, 80, 120, 160):
        x = 79 + tick * 2.8
        text(x + 4, 396, str(tick), 10, dim, "R", True)
    text(530, 413, "Loss avoided (thousand tonnes)", 10, dim, "R", True)
    for r in sorted(rows, key=lambda r: r["frontier"]):
        c.setFillColor(HexColor(green if int(r["frontier"]) else "#a2b5b8"))
        c.circle(
            79 + float(r["mean_food_t"]) * 0.0028,
            H - 379 + (float(r["mean_habitat_pct"]) - 20) * 2.55,
            1.55,
            fill=1,
            stroke=0,
        )
    count = sum(int(r["frontier"]) for r in rows)
    para(
        45,
        438,
        f"In {count:,} designs, no rival matches or improves on all five measures and improves at least one. The three other measures are average cultural condition, worst service access and highest discounted cost including first renewal.",
        size=11.5,
        leading=15,
    )
    label(45, 514, "Selecting for just one outcome")
    tab(
        530,
        [189, 140, 86, 90],
        ["Priority", "Design", "Grain kt", "Habitat"],
        [
            [
                name,
                best["design"],
                f"{float(best['mean_food_t']) / 1000:.1f}",
                f"{float(best['mean_habitat_pct']):.1f}",
            ]
            for key, name in [
                ("mean_food_t", "Highest average grain saved"),
                ("mean_habitat_pct", "Highest average habitat"),
                ("min_access_pct", "Highest worst access"),
            ]
            for best in [max(rows, key=lambda r: float(r[key]))]
        ],
        row=24,
    )
    para(
        45,
        650,
        "A design name identifies a whole package. Many parameters change together, so the results cannot isolate the effect of ownership. Habitat and cultural scores start at assumed levels. Neither measures the condition of a particular site.",
        size=11.5,
        leading=15,
    )
    para(
        45,
        717,
        "The study combines the census, household survey, crop and industrial reports, UNDP climate assessment, NASA POWER solar data, Ramsar and UNESCO site records. Programme technologies and budgets are illustrative.",
        size=10.6,
        leading=13,
    )
    source(
        775, "Open the atlas, assumptions, design register and replay instructions", ""
    )
    c.showPage()
    c.save()


if __name__ == "__main__":
    main()
