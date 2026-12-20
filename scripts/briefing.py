"""Build the offline Arabic and English national briefing from matched replays."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from io import StringIO
import json
from math import fsum, isclose
from pathlib import Path

from machine_tools import paths
from render_readme import ROOT, table
from national_statements import grid, replace_tables
from iraq.life.settlement import InputShortfall
from iraq.life import wallet_terms, replay
from iraq.life.handover_report import national_rows
from iraq.life.markets import wallet_choice

OUTPUT = ROOT / "docs" / "iraq-briefing.html"
DATA = ROOT / "docs" / "data" / "iraq-briefing.csv"
TRIALS = {
    "shopsOnly": ("machines",),
    "aiOnly": ("ai",),
    "robotsOnly": ("robotics",),
    "both": ("ai", "robotics"),
    "allThree": ("machines", "ai", "robotics"),
}
LABELS = {
    "base": "Iraqi toolmaking reference",
    "shopsOnly": "Machine lines",
    "aiOnly": "AI tasks",
    "robotsOnly": "Robotics tasks",
    "both": "AI and robotics",
    "allThree": "All three production groups",
}
CASES = {
    "base": "Iraqi toolmaking",
    "open": "Iraqi toolmaking",
    "repair": "Iraqi toolmaking",
    "reach": "Iraqi toolmaking",
    "imports": "Import precision tools",
    "fast": "Faster AI and robots",
    "weak": "Half the buyers",
    "shock": "Wider trade disruption",
    **{k: "Iraqi toolmaking" for k in TRIALS},
}
GOODS = [
    "Food and eating at home",
    "Housing services and regular repairs",
    "Clothing and footwear",
    "Appliances, furniture and home systems",
    "Personal care, childcare and household help",
    "Transport and travel within Iraq",
    "Health and learning paid by families",
    "Digital access and subscriptions",
    "Culture, outings, sports and eating out",
    "Other goods, finance and local services",
]
LINES = [
    "Pumps and irrigation controls",
    "Food sorting and packing lines",
    "Electrical drives and cooling",
    "Panel assembly and inverters",
    "Precision machine tools",
    "Advanced processor fabrication",
]
CHECKS = [
    "minimum_without_pay",
    "housing",
    "water_met",
    "power_met",
    "care_met",
    "services_met",
    "provision_met",
]


PRODUCTS = {
    "Robotics & automation": "الروبوتات والأتمتة",
    "Industrial machinery": "الآلات الصناعية",
    "Cooling, drives & power electronics": "التبريد والمحركات وإلكترونيات القدرة",
    "Photonics & industrial sensing": "الفوتونيات والاستشعار الصناعي",
    "Branded packaged food": "الأغذية المعبأة بعلامات تجارية",
    "Road vehicles & mobility": "المركبات والتنقل",
    "Health products & devices": "المنتجات والأجهزة الطبية",
    "Modular buildings & interiors": "المباني الجاهزة والتصميم الداخلي",
    "Consumer brands & appliances": "السلع الاستهلاكية والأجهزة",
    "Engineered components": "مكونات هندسية",
    "Tourism & hospitality": "السياحة والضيافة",
    "Medical travel": "السياحة العلاجية",
    "AI & software products": "الذكاء الاصطناعي والبرمجيات",
    "Cloud platforms & simulation": "المنصات السحابية والمحاكاة",
    "Engineering & architecture": "الهندسة والعمارة",
    "Licensing & industrial IP": "التراخيص والملكية الصناعية",
    "Logistics & distribution": "الخدمات اللوجستية والتوزيع",
    "Aviation, marine & industrial repair": "صيانة الطائرات والسفن والمصانع",
    "Higher education & learning": "التعليم العالي والتعلّم",
    "Books, publishing & information": "الكتب والنشر والمعلومات",
    "Finance & insurance services": "التمويل والتأمين",
    "Professional & business services": "الخدمات المهنية والتجارية",
    "Railways & rolling stock": "السكك الحديدية والقطارات",
    "Batteries & storage packs": "البطاريات وتخزين الطاقة",
    "Solar cells & panels": "الخلايا والألواح الشمسية",
    "Microchips & semiconductor packaging": "الرقائق وتغليف أشباه الموصلات",
    "Printed circuits & electronic assemblies": "الدوائر المطبوعة وتجميع الإلكترونيات",
    "Clothing & footwear": "الملابس والأحذية",
    "Textiles & technical fabrics": "المنسوجات والأقمشة التقنية",
    "Shipbuilding & marine equipment": "بناء السفن والمعدات البحرية",
    "Civil aviation manufacturing": "تصنيع الطائرات المدنية",
    "Defence equipment sector": "المعدات الدفاعية",
    "Packaging & reusable containers": "التغليف والعبوات القابلة لإعادة الاستخدام",
    "Beauty, fragrances & personal care": "التجميل والعطور والعناية الشخصية",
    "Jewellery, craft & luxury products": "المجوهرات والحرف والسلع الفاخرة",
    "Rebuilt industrial products": "المعدات الصناعية المجددة",
    "Environmental technology": "التقنية البيئية",
    "Agricultural technology": "التقنية الزراعية",
    "Scientific & laboratory instruments": "الأجهزة العلمية والمختبرية",
    "Assistive technology": "التقنيات المساعدة",
    "Toys, musical instruments & sports goods": "الألعاب والآلات الموسيقية والمعدات الرياضية",
    "Specialty finished chemical products": "المنتجات الكيميائية المتخصصة",
    "International construction contracting": "مقاولات البناء الدولية",
    "Rail operations & lifecycle services": "تشغيل السكك الحديدية وصيانتها",
    "Data centres & compute hosting": "مراكز البيانات واستضافة الحوسبة",
    "International telecommunications": "الاتصالات الدولية",
    "Commercial space launch services": "خدمات الإطلاق الفضائي",
    "Satellite services & Earth observation": "الأقمار الاصطناعية ورصد الأرض",
    "Orbital research & space travel": "الأبحاث المدارية والسفر الفضائي",
    "Film, animation & television": "الأفلام والرسوم المتحركة والتلفزيون",
    "Music, visual arts & performance": "الموسيقى والفنون البصرية والأداء",
    "Games & interactive media": "الألعاب والوسائط التفاعلية",
    "International sport & live events": "الرياضة الدولية والفعاليات الحية",
    "Independent research & design labs": "مختبرات البحث والتصميم المستقلة",
    "Standards, inspection & certification": "المعايير والفحص والشهادات",
    "Legal, translation & arbitration": "القانون والترجمة والتحكيم",
    "International retail & franchises": "التجزئة الدولية والامتيازات",
    "Remote health services": "الصحة عن بُعد",
    "Carbon, ecosystem & restoration services": "خدمات الكربون وإعادة تأهيل البيئة",
    "Hospitality management exports": "إدارة الضيافة في الخارج",
}


def terms(name):
    t = next(t for k, t in paths() if k == CASES[name])
    if name in TRIALS:
        t["policy"]["production_trials"] = {group: [] for group in TRIALS[name]}
    if name in ("open", "repair", "reach"):
        w = t["policy"]["open_wallet"] = wallet_terms()["policy"]["open_wallet"]
        if name == "repair":
            w["home"]["maintenance"] = 0
        if name == "reach":
            t["changes"]["channel"] = 150
    return t


def verify(label, left, right):
    if not isclose(left, right, abs_tol=1e-6, rel_tol=1e-9):
        raise ValueError(f"{label} {left} != {right}")


def yearly(name, result):
    months = list(national_rows(result))
    accounts = result["programme_monthly"]
    if len(months) != 288 or len(result["national"]) != 25:
        raise ValueError("Expected 2027–2050")
    w = terms(name)["policy"].get("open_wallet")
    for i, y in enumerate(result["national"][1:]):
        year = 2027 + i
        start = i * 12
        end = start + 12
        period = months[start:end]
        bills = accounts[start:end]
        verify("year", y["year"], year)
        p = result["programme_resident_provision"][end - 1]
        fx = result["programme_personal_fx"][end - 1]
        unit = fx["rate"] * 1e6 / p["people"]
        if w and any(r["wallet_choice"] != wallet_choice(w) for r in bills):
            raise ValueError("Bid outcome diverged")

        def total(key):
            return fsum(r[key] for r in bills) / 1000

        row = dict(case=name, year=year)
        for k in """annual_real_gdp_bn household_bn public_bn investment_bn local_household_bn local_public_bn
        local_investment_bn consumer_imports_bn service_imports_bn capital_imports_bn operating_imports_bn
        inputs_bn fees_bn imports_bn exports_bn oil_bn legacy_bn programme_exports_bn service_exports_bn new_sales_bn repeat_sales_bn
        opening_fx_bn closing_fx_bn trade_bn net_financing_bn foreign_returns_bn personal_conversion_bn
        bridge_draw_bn bridge_principal_bn bridge_interest_bn bridge_debt_bn care_need_share remaining_gap
        paid_h_per_adult hdi_conditional annual_household_use_per_resident_usd source_machines_orders_bn
        source_machines_bn source_machine_saving_bn""".split():
            row[k] = y[k]
        row.update(
            people=p["people"],
            rate=fx["rate"],
            oil_cost_bn=total("oil_cost_m"),
            net_hours_share=p["net_hours_share"],
            annual_new_gap_iqd_m=fsum(r["guarantee_gap_m"] for r in bills) * fx["rate"],
            missing_goods_months=sum(bool(m["missing_goods"]) for m in period),
            opening_paid_fte=period[0]["paid_fte"],
            paid_fte=period[-1]["paid_fte"],
            care_posts_fte=period[-1]["care_posts_fte"],
            care_qualified_fte=period[-1]["care_qualified_fte"],
            care_willing_fte=period[-1]["care_willing_fte"],
            payroll_hours_per_adult=fsum(r["paid_h"] for r in period) / (p["working_age"] + p["older"]),
            task_saved_h=y["task_saved_h"],
            task_support_h=y["task_support_h"],
        )
        for r in period:
            verify("paid FTE", r["paid_fte"], r["public_paid_fte"] + r["private_paid_fte"])
            verify("paid hours", r["paid_h"], r["paid_fte"] * r["full_time_month_h"])
        if name in TRIALS:
            for group in TRIALS[name]:
                if group == "machines":
                    verify(
                        "unproven equipment",
                        sum(
                            x["installed_next_bn"]
                            for x in result["programme_machine_tools"]
                            if x["year"] == year
                        ),
                        0,
                    )
                else:
                    verify(
                        "unproven savings",
                        sum(
                            x["saved_h"]
                            for x in result["programme_automation"]
                            if x["year"] == year and x["family"] == group
                        ),
                        0,
                    )
        for pool, bought in [
            ("household", "consumer"),
            ("public", "service"),
            ("investment", "capital"),
        ]:
            verify(pool, y[pool + "_bn"], y["local_" + pool + "_bn"] + y[bought + "_imports_bn"])
        verify(
            "cost of imports",
            y["imports_bn"],
            row["oil_cost_bn"]
            + fsum(
                y[k + "_bn"]
                for k in (
                    "consumer_imports",
                    "service_imports",
                    "capital_imports",
                    "operating_imports",
                    "inputs",
                    "fees",
                )
            ),
        )
        verify(
            "orders",
            y["exports_bn"],
            y["legacy_bn"] + y["new_sales_bn"] + y["repeat_sales_bn"] + y["programme_exports_bn"],
        )
        verify("trade", y["trade_bn"], y["oil_bn"] + y["exports_bn"] - y["imports_bn"])
        verify(
            "financing",
            y["net_financing_bn"],
            y["bridge_draw_bn"] - y["bridge_principal_bn"] - y["bridge_interest_bn"],
        )
        verify(
            "reserves",
            y["closing_fx_bn"],
            y["opening_fx_bn"]
            + y["trade_bn"]
            - y["foreign_returns_bn"]
            + y["net_financing_bn"]
            + y["personal_conversion_bn"],
        )
        for key in CHECKS:
            row[key] = "".join(
                "1" if (r["housing_gap"] <= 1e-7 if key == "housing" else r[key]) else "0"
                for r in period
            )
        for key in (
            "basic",
            "elective",
            "care",
            "catchup",
            "settled_orders",
            "dividend",
            "transition",
            "payroll",
            "conversion",
            "other_income",
            "ordinary_spent",
            "opening_wallet",
            "closing_wallet",
        ):
            row[key + "_iqd"] = p[key + "_m"] * unit
        row["open_iqd"] = bills[-1].get("wallet_paid_m", 0) * unit
        row["other_iqd"] = row["other_income_iqd"] - fsum(
            row[key + "_iqd"] for key in ("dividend", "transition", "payroll", "conversion", "open")
        )
        if row["other_iqd"] < -1e-5:
            raise ValueError((year, name, "unclassified income", row["other_iqd"]))
        verify(
            "order", p["settled_orders_m"], p["basic_m"] + p["care_m"] + p["elective_m"] + p["catchup_m"]
        )
        verify(
            "wallet",
            p["opening_wallet_m"] + p["other_income_m"],
            p["ordinary_spent_m"] + p["closing_wallet_m"],
        )
        for key in ("opening", "foreign_wage", "remittance", "sold", "spent", "closing"):
            row[key + "_usd_m"] = fx[key + "_usd_m"]
        verify(
            "personal FX",
            fx["opening_usd_m"] + fx["foreign_wage_usd_m"] + fx["remittance_usd_m"],
            fx["sold_usd_m"] + fx["spent_usd_m"] + fx["closing_usd_m"],
        )
        verify("conversion", p["conversion_m"] * fx["rate"], fx["converted_iqd_m"])
        goods = {
            r["category"]: r for r in result["uses"] if r["year"] == year and r["payer"] == "household"
        }
        verify("household", fsum(r["use_bn"] for r in goods.values()), y["household_bn"])
        for j, key in enumerate(GOODS):
            row[f"item{j}_usd"] = goods[key]["per_person_usd"]
        verify(
            "per resident",
            fsum(row[f"item{j}_usd"] for j in range(len(GOODS))),
            y["annual_household_use_per_resident_usd"],
        )
        lines = {r["line"]: r for r in result["programme_machine_tools"] if r["year"] == year}
        for j, key in enumerate(LINES):
            line = lines[key]
            for k in ("requested_bn", "delivered_bn", "made_on_iraqi_tools_bn"):
                row[f"line{j}_{k}"] = line[k]
            if (
                not 0
                <= line["made_on_iraqi_tools_bn"]
                <= line["delivered_bn"] + 1e-7
                <= line["requested_bn"] + 2e-7
            ):
                raise ValueError((name, year, key))
        for family in ("ai", "robotics"):
            bids = [
                r for r in result["programme_automation"] if r["year"] == year and r["family"] == family
            ]
            row[family + "_local_tn"] = fsum(r["system_local_m"] for r in bids) * fx["rate"] / 1e6
            row[family + "_fx_bn"] = fsum(r["system_fx_m"] for r in bids) / 1000
        yield {k: round(v, 7) if isinstance(v, float) else v for k, v in row.items()}


def build(name):
    result = replay(**terms(name))
    rows = list(yearly(name, result))
    sales = []
    for row in rows:
        lines = {x["product"]: x for x in result["trade"] if x["year"] == row["year"]}
        if lines.keys() != PRODUCTS.keys():
            raise ValueError("Update the export catalogue translations")
        verify(
            "catalogue",
            fsum(x["sold_bn"] for x in lines.values()),
            row["new_sales_bn"] + row["repeat_sales_bn"],
        )
        block = []
        for key in PRODUCTS:
            line = lines[key]
            verify("product FX", line["sold_bn"] - line["inputs_bn"] - line["fees_bn"], line["net_bn"])
            block.append(
                [round(line[k + "_bn"], 5) for k in ("sold", "repeat", "inputs", "fees", "net")]
            )
        sales.append(block)
    gaps = []
    for m, bill in zip(national_rows(result), result["programme_monthly"], strict=True):
        if not m["minimum_without_pay"]:
            gaps.append(
                dict(
                    case=name,
                    year=m["year"],
                    month=m["month"],
                    due_iqd_m=bill["guarantee_due_m"] * m["rate"],
                    current_issue_iqd_m=bill["current_issue_m"] * m["rate"],
                    new_gap_iqd_m=bill["guarantee_gap_m"] * m["rate"],
                    financial_coverage=m["financial_coverage"],
                    missing_goods=m["missing_goods"],
                    physical_access=m["physical_access"],
                )
            )
    return rows, sales, gaps


def chart(data):
    """Same zero-duty trials and annual balance deltas as the interactive comparison."""
    options = [
        ("open", "Open wallet"),
        ("repair", "With local repairs included"),
        ("reach", "With wider export distribution"),
    ]
    changes = [
        (label, data[key][-1]["trade_bn"] - data["base"][-1]["trade_bn"]) for key, label in options
    ]
    scale = 240 / max(1, *(abs(v) for _, v in changes))
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 312" role="img" aria-labelledby="title desc">
<title id="title">How Iraqi suppliers can compete at zero duty</title>
<desc id="desc">Change in the 2050 annual trade balance in three open wallet simulations relative to the Iraqi toolmaking case. Values are in billions of constant 2024 US dollars.</desc>
<rect width="960" height="312" rx="16" fill="#fcfaf2"/>
<g font-family="Arial,sans-serif" fill="#103934">
<text x="32" y="45" font-size="29" font-weight="bold">How Iraqi suppliers can compete at zero duty</text>
<text x="32" y="78" font-size="19">2050 trade balance change vs Iraqi toolmaking · billions of 2024 US dollars</text>
<path d="M612 97V246" stroke="#103934" stroke-width="2"/>"""
    ]
    for j, (label, v) in enumerate(changes):
        y = 111 + 49 * j
        x = 612 + v * scale
        align, color = ("end", "#b34329") if v < 0 else ("start", "#007564")
        svg.append(f'''<text x="32" y="{y + 20}" font-size="20">{label}</text>
<rect x="{min(612, x):.2f}" y="{y}" width="{abs(v * scale):.2f}" height="26" rx="3" fill="{color}"/>
<text x="{x + (-9 if v < 0 else 9):.2f}" y="{y + 20}" text-anchor="{align}" fill="{color}" font-size="20" font-weight="bold">{v:+.2f}</text>''')
    svg.append("""<text x="32" y="282" font-size="17">Separate simulations. Buyer demand, distribution gains and repair costs need field testing.</text>
</g></svg>""")
    return "\n".join(svg) + "\n"


def customers(name):
    """Run the same path with only signed catalogue orders and no assumed replacements."""
    t = terms(name)
    t["policy"]["documented_orders"] = []
    try:
        run = replay(**t)
    except InputShortfall as err:
        return dict(
            case=name,
            stop=str(err),
            period=err.period,
            fx_gap_m=err.fx_gap_m,
            exports_bn=None,
            dividend_iqd=None,
        )
    return dict(
        case=name,
        stop="",
        period=None,
        fx_gap_m=None,
        exports_bn=run["national"][-1]["exports_bn"],
        dividend_iqd=run["programme_resident_provision"][-1]["dividend_iqd"],
    )


def compare(data):
    baseline = data["base"]
    rows = []
    reference = terms("base")
    for name, label in LABELS.items():
        t = terms(name)
        t["policy"].pop("production_trials", None)
        if t != reference:
            raise ValueError("trial path changed other assumptions")
        path = data[name]
        for x, y in zip(path, baseline, strict=True):
            verify("matched population", x["people"], y["people"])
        r = path[-1]
        gaps = sum(x["minimum_without_pay"].count("0") for x in path)
        rows.append(
            [
                label,
                f"{r['basic_iqd']:,.0f}",
                f"{r['dividend_iqd']:,.0f}",
                f"{r['paid_fte'] / 1e6:.2f}",
                f"{r['net_hours_share']:.1%}",
                f"{r['care_need_share']:.1%}",
                gaps,
            ]
        )
    return grid(
        [
            "Empty trial registers",
            "Basic IQD",
            "Dividend IQD",
            "Paid FTE, m",
            "Task time saved",
            "Care met",
            "Basic gap months",
        ],
        rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        runs = dict(zip(CASES, pool.map(build, CASES), strict=True))
        buyer_checks = list(pool.map(customers, ("base", "allThree")))
    data = {key: v[0] for key, v in runs.items()}
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=list(data["base"][0]), lineterminator="\n")
    writer.writeheader()
    for rows in data.values():
        writer.writerows(rows)
    payload = dict(
        products=list(PRODUCTS.items()),
        buyer_checks=buyer_checks,
        sales={key: v[1] for key, v in runs.items()},
        data=data,
        bid=terms("open")["policy"]["open_wallet"],
    )
    template = Path(__file__).with_suffix(".html").read_text()
    html = template.replace("__DATA__", json.dumps(payload, allow_nan=False, separators=(",", ":")))
    for path, text in (
        (DATA, out.getvalue()),
        (DATA.with_name("iraq-trial-buyers.csv"), table(buyer_checks)),
        (
            DATA.with_name("iraq-briefing-gaps.csv"),
            table([g for _, _, gaps in runs.values() for g in gaps]),
        ),
        (
            ROOT / "NATIONAL_RECORD.md",
            replace_tables((ROOT / "NATIONAL_RECORD.md").read_text(), {"trial-evidence": compare(data)}),
        ),
        (OUTPUT, html),
        (ROOT / "docs/images/iraq-briefing.svg", chart(data)),
    ):
        if args.check:
            if path.read_text() != text:
                raise SystemExit(f"Refresh {path.name} with python3 -B scripts/briefing.py")
        else:
            path.write_text(text)
    print(f"{len(data)} national paths, {sum(map(len, data.values()))} annual accounts reconciled")


if __name__ == "__main__":
    main()
