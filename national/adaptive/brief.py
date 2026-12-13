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

    named = {(r["future"], r["plan"]): r for r in table("named.csv")}
    controls = table("controls.csv")
    provision = table("provision.csv")

    def get(future, plan="adaptive", field="mean_delivery_pct"):
        return float(named[future, plan][field])

    def series(future, plan):
        return [v for v in raw if v["plan"] == plan and v["future"] == future]

    for k, file in [
        ("R", "Carlito-Regular"),
        ("B", "Carlito-Bold"),
        ("T", "LiberationSerif-Regular"),
    ]:
        pdfmetrics.registerFont(TTFont(k, "/usr/share/fonts/truetype/" + file + ".ttf"))
    W, H = A4
    c = Canvas(str(root / "output/pdf/iraq-adaptive.pdf"), pagesize=A4, invariant=1)
    c.setTitle("Iraq | What should Iraq build now?")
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
        text(45, 37, "IRAQ     /     TECHNOLOGY CHOICES", 10, green, "B")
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
            "https://github.com/modernecotech/cylinder_seal/tree/main/national/adaptive"
            + target,
            (45, H - y - 4, 545, H - y + 10),
        )

    page(
        1,
        "01   /   Trade interruption",
        "What should Iraq build now?",
        "In the import shock, broad local development keeps more equipment working over 25 years. Under ordinary trade, buying complete systems delivers more. A repair and testing pilot would help measure the cost of keeping alternatives available.",
    )
    label(45, 185, "How much requested equipment service reaches users?")
    para(
        45,
        204,
        "Annual average of the five delivery fractions for pumps, machinery, shade, storage and computing.",
        size=10.8,
    )
    for tick in range(0, 101, 25):
        y = 405 - tick * 1.57
        rule(80, y, 535, y)
        text(71, y + 4, str(tick) + "%", 10, dim, "R", True)
    for year in (2027, 2034, 2039, 2044, 2051):
        x = 80 + (year - 2027) * 18.9
        text(x - 11, 424, str(year), 10, dim)
        if year in (2034, 2044):
            rule(x, 242, x, 406, dim, 0.7)
            text(
                x - 21,
                235,
                "Shock" if year == 2034 else "Partial recovery",
                10,
                dim,
                "B",
            )
    for plan, name, col, x in [
        ("imports", "Rely on imports", orange, 65),
        ("broad", "Broad development", green, 216),
        ("adaptive", "Adaptive purchasing", ink, 384),
    ]:
        data = series("embargo", plan)
        height = [405 - r["delivery_pct"] * 1.57 for r in data]
        for i in range(24):
            rule(80 + i * 18.9, height[i], 80 + (i + 1) * 18.9, height[i + 1], col, 2)
        rule(x, 448, x + 18, 448, col, 2)
        text(x + 23, 451, name, 10.5, col, "B")
    tab(
        473,
        [144, 84, 90, 97, 90],
        ["Plan", "Normal", "Shock", "Cost, $bn", "FX, $bn"],
        [
            [
                name,
                f"{get('normal', key):.1f}%",
                f"{get('embargo', key):.1f}%",
                f"{get('embargo', key, 'total_tech_m') / 1000:.2f}",
                f"{get('embargo', key, 'total_tech_fx_m') / 1000:.2f}",
            ]
            for key, name in [
                ("imports", "Rely on imports"),
                ("repair", "Add repair"),
                ("selective", "Selective production"),
                ("broad", "Broad development"),
                ("adaptive", "Adapt to evidence"),
            ]
        ],
        row=24,
    )
    para(
        45,
        642,
        "Normal and shock columns show mean delivery over 2027–51. Costs include equipment and new power contracts under the shock. FX is their imported content. Dollar totals are undiscounted, in constant model prices.",
        size=11,
        leading=14,
    )
    call(
        699,
        "What the shock changes",
        "In 2034 equipment imports cost 3.8 times as much. Parts access drops to 8% of normal. Access improves in 2044 but stays limited. Existing equipment can work even when no new bids qualify.",
        73,
    )
    source(
        784,
        "Read the bid comparisons and conditions   /   CAPABILITIES.md",
        "/CAPABILITIES.md",
    )
    c.showPage()

    page(
        2,
        "02   /   Research",
        "Can faster design overcome scarcity?",
        "In 2031 an assumed eightfold engineering improvement becomes available. Effective savings still depend on computing service. The adaptive plan funds the same number of tests at lower cost, yet delivery remains uneven.",
    )
    label(45, 181, "Outcomes for the adaptive plan over 25 years")
    tab(
        201,
        [145, 66, 69, 107, 118],
        ["Conditions", "Trials", "Failed", "Lab cost, $m", "Mean delivery"],
        [
            [
                name,
                str(int(get(k, field="total_trials"))),
                str(int(get(k, field="total_failed"))),
                f"{get(k, field='total_research_m'):.2f}",
                f"{get(k):.2f}%",
            ]
            for k, name in [
                ("normal", "Normal"),
                ("research", "Faster engineering"),
                ("failure", "Faster, weak results"),
                ("expensive", "Costly machinery"),
                ("overlap", "Combined shock"),
            ]
        ],
        row=25,
    )
    para(
        45,
        374,
        "Each test needs funding, machine time, engineers, energy, water and materials. A failed test records the result. Retesting requires better conditions. A qualification lasts seven years, so a technology can become unavailable again.",
    )
    label(45, 453, "What happens if power for equipment is limited?")
    for i, limit in enumerate([250, 500, 750]):
        key = next(
            r
            for r in controls
            if r["future"] == "research"
            and json.loads(r["plan"])
            == ({} if limit == 500 else {"equipment_gwh": limit})
        )
        value = float(key["mean_delivery_pct"])
        y = 476 + 32 * i
        text(45, y + 10, f"{limit} GWh/year", 11, dim, "B")
        rect(155, y, 320, 13, pale)
        rect(155, y, value * 3.2, 13, orange if i == 0 else green)
        text(549, y + 11, f"{value:.1f}%", 11, ink, "B", True)
    para(
        45,
        587,
        "Bars show mean equipment delivery under faster research. Increasing the labour allowance alone does little here. A higher power limit can shift electricity from other users. The machinery and service budgets still apply.",
    )
    call(
        665,
        "A test worth running before a large purchase",
        "Compare error rates, time per accepted test and imported components for the same pump repair or shade installation. Track failed batches too. The simulation assumes a shared quality score, and procurement costs need local measurement.",
        95,
    )
    source(
        780,
        "See one-change tests for supplies, skills, cost and ownership   /   controls.csv",
        "/controls.csv",
    )
    c.showPage()

    page(
        3,
        "03   /   Energy transition",
        "An oil shock can arrive first",
        "Assume a new source of firm power becomes available abroad in 2033. Iraq’s simulated annual oil receipts fall from $99bn to $88.11bn. A domestic commercial offer arrives eleven years later, followed by construction.",
    )
    for x, year, note in [
        (45, 2033, "Global change"),
        (231, 2044, "Iraqi offer"),
        (414, 2048, "First delivery"),
    ]:
        text(x, 198, str(year), 22, green, "T")
        text(x, 219, note, 11, dim, "B")
    rule(45, 234, 550, 234)
    label(45, 265, "Compare three ways to buy electricity")
    tab(
        282,
        [155, 78, 88, 100, 84],
        ["Adaptive industry", "TWh", "Cost, $bn", "Water, Mm³", "Hours"],
        [
            [
                label_,
                f"{get('breakthrough', key, 'total_delivered_gwh') / 1000:.1f}",
                f"{get('breakthrough', key, 'total_tech_m') / 1000:.2f}",
                f"{get('breakthrough', key, 'total_tech_mm3'):.1f}",
                f"{get('breakthrough', key, 'end_secure_h'):.2f}",
            ]
            for key, label_ in [
                ("wait", "Wait for firm power"),
                ("adaptive", "Compare both routes"),
                ("grid", "Grid, solar and storage"),
            ]
        ],
        row=27,
    )
    para(
        45,
        414,
        "TWh counts extra delivered electricity over 25 years. Cost and water cover both power and equipment programmes. The last column shows secure hours per adult per week in 2051. The three plans have the same spending ceiling, but actual spending differs.",
        size=11,
        leading=15,
    )
    label(45, 490, "What if access arrives earlier, or never?")
    para(
        45,
        514,
        "An offer in 2034 brings first delivery forward to 2038. The flexible buyer uses about 235 million m³ for equipment and energy over the period, against 60 million under the later offer. Functioning solar and storage assets stay in service.",
    )
    para(
        45,
        593,
        "If Iraq never receives an offer, waiting yields zero new generation. The flexible plan adds 174 TWh through the alternative route. Its simulated household outcome is close to that of late access.",
    )
    call(
        658,
        "An unresolved public obligation",
        "The common oil path leaves $31.39bn of existing bills unpaid in 2051 in all three timing cases. A new plant cannot close that gap by itself. The timing, commercial terms and effect on oil income are hypothetical.",
        97,
    )
    source(
        779,
        "Follow construction, costs, replacement and water use   /   ENERGY.md",
        "/ENERGY.md",
    )
    c.showPage()

    page(
        4,
        "04   /   Household security",
        "Do people gain secure time?",
        "Across 240 designs in twelve shared futures, only four of 2,880 cases end above their own starting level of secure time. All four assume exceptionally cheap imports. The wider service target was fixed in this search.",
    )
    label(45, 185, "Reopen the service decision")
    para(
        45,
        208,
        "A separate test compares 72 adaptive paths. Hold the annual spending ceiling at $13.8bn and vary both the service target and the annual electricity allowance for equipment.",
    )
    assert len(rows) == 240 and sum(int(r["security_gains"]) for r in rows) == 4
    cells = []
    for target in (7600, 9600, 11800):
        for gwh in (500, 750):
            group = [
                r
                for r in provision
                if int(r["service_m"]) == target and int(r["equipment_gwh"]) == gwh
            ]
            assert len(group) == 12
            gains = [r for r in group if float(r["end_secure_h"]) > float(r["start_h"])]
            clear = sum(float(r["end_old_arrears_m"]) == 0 for r in gains)
            redirected = sum(float(r["total_redirected_m"]) for r in group) / 12000
            cells.append(
                [
                    f"${target / 1000:.1f}bn",
                    str(gwh),
                    f"{len(gains)} / 12",
                    f"{clear} / 12",
                    f"${redirected:.1f}bn",
                ]
            )
    tab(
        254,
        [94, 79, 92, 119, 121],
        ["Target", "GWh", "Gains", "No old arrears¹", "Redirected²"],
        cells,
        row=25,
    )
    para(
        45,
        451,
        "¹ Futures with a time gain and no inherited bills outstanding in 2051. Other risks remain.\n² Mean investment redirected over 25 years, giving each future the same weight.",
        size=11,
        leading=15,
    )
    label(45, 521, "Who is still exposed?")
    para(
        45,
        546,
        "Under the highest target and power allowance, normal conditions yield 46.39 secure hours a week in 2051. Lower-income adults average only 6.08. Under intense climate stress the national average falls to 4.90. A national average can conceal very different lives.",
    )
    para(
        45,
        622,
        "Secure time weights freely chosen hours by service access, affordability and care coverage. The model retains the proposed Baghdad railway once. These comparisons have no assigned probabilities and leave prices, bank capacity and population paths conditional.",
        size=11,
        leading=14,
    )
    call(
        684,
        "What to measure next",
        "Record repair times, component availability, test results and service actually delivered per dollar. Compare them with the services and investment displaced elsewhere before scaling up.",
        82,
    )
    source(782, "Inspect the service follow-up   /   provision.csv", "/provision.csv")
    c.showPage()
    c.save()


if __name__ == "__main__":
    main()
