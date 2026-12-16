"""Compare like-for-like market access, domestic allowances and the actual capital bill."""

from collections import defaultdict
from math import fsum
from string import Template

from national_statements import annual_accounts, grid, value
from render_readme import BLUE, MUTED, TEAL, Figure, table
from iraq.life import competitive_terms, investment_schedule, replay
from iraq.life.competition import DATA, PROFILES
from iraq.planning import HERE, RATE, build, export_register, same

BASE = "Reference bids"
SHOCKS = {
    BASE: {},
    "Power costs up 50%": {"power_cost": 1.5},
    "Freight costs up 50%": {"freight_cost": 1.5},
    "Rivals 10% cheaper": {"rival_price": 0.9},
    "Half the farm water allocation": {"irrigation_share": DATA["policy"]["irrigation_share"] / 2},
}
STANDARD = DATA["policy"]["allowance_pct"]
LEVELS = sorted({0, 5, 10, 15, 18, 20, 25, STANDARD})


def scenarios():
    for case, changes in SHOCKS.items():
        for rate in LEVELS:
            terms = competitive_terms(allowance_pct=rate)
            terms["policy"]["competition"].update(changes)
            yield case, rate, terms
    for case, overrides in (
        ("Unscreened exports", dict(screen_exports=False)),
        ("10% factory first offer after 2031", dict(factory_first_share=0.1)),
        ("25% factory first offer after 2031", dict(factory_first_share=0.25)),
    ):
        terms = competitive_terms()
        terms["policy"]["competition"].update(overrides)
        yield case, STANDARD, terms


def annual(run, case, rate):
    for y, a in zip(run["national"][1:], annual_accounts(run), strict=True):
        yield dict(
            case=case, allowance_pct=rate, year=y["year"],
            share_pct=100 * y["source_machines_bn"] / y["source_machines_orders_bn"]
            if y["source_machines_orders_bn"] else 0,
            domestic_machines_bn=y["source_machines_bn"], machine_orders_bn=y["source_machines_orders_bn"],
            domestic_capital_bn=y["dedicated_bn"], premium_bn=y["dedicated_premium_bn"],
            avoided_fx_bn=y["dedicated_fx_bn"], farm_water_mm3=y["dedicated_water_mm3"],
            water_allocation_mm3=y["water_allocation_mm3"],
            route_pct=100 * y["site_route"], cold_pct=100 * y["site_cold"],
            digital_pct=100 * y["site_digital"], outage_pct=100 * y["site_outage"],
            solar_pct=100 * y["site_solar"], scarcity=y["site_scarcity"],
            export_capital_bn=y["export_capital_bn"], non_crude_bn=y["exports_bn"],
            service_sales_bn=y["service_exports_bn"], net_export_fx_bn=y["net_export_fx_bn"],
            imports_bn=y["imports_bn"], closing_fx_bn=y["closing_fx_bn"],
            loan_draw_bn=y["bridge_draw_bn"], principal_bn=y["bridge_principal_bn"],
            interest_bn=y["bridge_interest_bn"], closing_debt_bn=y["bridge_debt_bn"],
            gdp_bn=y["annual_real_gdp_bn"], purchases_usd=a["purchases_per_person_usd"],
            covered_pct=a["covered_pct"], paid_fte_m=a["paid_fte_m"],
        )


def status(v):
    if v["investment_bn"] > 0:
        return "Funded"
    if v["commissioning_ratio"] is None:
        return "Inactive"
    if v["commissioning_ratio"] > 1:
        return "Above rival"
    if not v["prospective_bn"]:
        return "No capacity gap"
    if not v["requested_bn"]:
        return "Operating test failed"
    return "Outranked"


def register(run, policy):
    _, lines, _ = build(run, policy=policy, transfer=investment_schedule()["launch_transfer"])
    export_register(run, lines)
    costs = {(r["year"], r["project"]): r for r in lines
             if r["group"] in ("Domestic supplier bids", "Export production", "Export services")}

    def invoice(year, name, amount):
        row = costs.get((year, name), {})
        q = row.get("local_iqd_bn", 0)
        fx = row.get("fx_usd_m", 0)
        same(q / RATE + fx / 1000, amount, "Competitive bid invoices")
        return dict(local_iqd_bn=q, fx_usd_m=fx)

    home = [r | invoice(r["year"], r["line"], r["capital_bn"]) for r in run["programme_domestic_bids"]]
    exports = []
    for v in run["trade"]:
        if v["year"] == 2026 or v["product"] not in PROFILES:
            continue
        name = v["product"]
        p = PROFILES[name]
        exports.append(dict(
            year=v["year"], product=name, group=p["name"], area=p["area"], resource=p["resource"] or "",
            evidence=p["test"], decision=status(v), due_year=v["due_year"],
            commissioning_ratio=v["commissioning_ratio"], current_ratio=v["relative_cost"],
            potential_bn=v["prospective_bn"], eligible_bn=v["requested_bn"],
            net_fx_per_capital=v["net_fx_per_capital"], capital_bn=v["investment_bn"],
            **invoice(v["year"], name, v["investment_bn"]),
            sales_bn=v["sold_bn"], repeat_bn=v["repeat_bn"], net_fx_bn=v["net_bn"],
            **{k: v[k] for k in v if k.startswith("quote_")},
        ))
    return home, exports


def summaries(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["case"], r["allowance_pct"]].append(r)
    result = []
    for (case, rate), items in groups.items():
        y = items[-1]
        result.append(dict(
            case=case, rate=rate, share=y["share_pct"], spending=y["purchases_usd"],
            premium=fsum(i["premium_bn"] for i in items), capital=fsum(i["domestic_capital_bn"] for i in items),
            avoided=fsum(i["avoided_fx_bn"] for i in items), exports=y["non_crude_bn"],
            gdp=y["gdp_bn"], net=fsum(i["net_export_fx_bn"] for i in items),
        ))
    return result


def comparison(cases, stress=False):
    header = ["Domestic allowance", "Tooling", "Premium", "FX displaced", "Iraqi machinery",
              "Non-crude exports", "GDP", "Purchases per person $"]
    lines = []
    if stress:
        header.insert(0, "Trading conditions")
    for c in cases:
        if stress == (c["case"] == BASE):
            continue
        row = [c["case"]] if stress else []
        lines.append(row + [str(c["rate"]) + "%", value(c["capital"]), value(c["premium"]),
                            value(c["avoided"]), value(c["share"]) + "%", value(c["exports"]),
                            value(c["gdp"]), value(c["spending"], 0)])
    return grid(header, lines)


def chart(cases):
    ref = [r for r in cases if r["case"] == BASE]
    fig = Figure(193 + 44 * len(ref), "IRAQ    /    SUPPLIER CHOICES    /    2027–2050",
                 "What does the domestic allowance buy?",
                 "Share of machinery orders filled locally in 2050 and extra tooling cost over the full period.")
    fig.text(32, 112, "Allowance", 17, MUTED, 700)
    fig.text(190, 112, "Iraqi machinery · 2050", 17, TEAL, 700)
    fig.text(570, 112, "Extra tooling cost · 2027–50 · $bn", 17, BLUE, 700)
    for n, c in enumerate(ref):
        y = 149 + n * 44
        if c["rate"] == STANDARD:
            fig.rect(20, y - 26, 920, 37, "#deeee9", 6)
        fig.text(32, y, str(c["rate"]) + "%", 18, bold=700)
        for x, amount, base, color, unit in [(190, c["share"], 100, TEAL, "%"),
                                              (570, c["premium"], max(1, max(r["premium"] for r in ref)), BLUE, "")]:
            fig.rect(x, y - 15, 246, 15, "#e1e8e8", 3)
            fig.rect(x, y - 15, 246 * amount / base, 15, color, 3)
            fig.text(x + 336, y, value(amount) + unit, 17, color, 700, "end")
    fig.text(32, 160 + 44 * len(ref), "Each row reruns the national accounts. The export cost test stays at parity throughout.", 16, MUTED)
    return fig.svg()


def guide(home, exports, cases):
    blocks = []
    for p in DATA["profiles"]:
        products = [r for r in exports if r["group"] == p["name"]]
        blocks.append([
            p["name"] + " · " + p["area"], p["test"],
            value(fsum(r["capital_bn"] for r in products)),
            value(fsum(r["sales_bn"] for r in products if r["year"] == 2050)),
            value(fsum(r["net_fx_bn"] for r in products if r["year"] == 2050)),
        ])
    segments = grid(["Markets and proposed locations", "Buyer test", "Export capital", "2050 sales", "2050 net FX"], blocks)
    suppliers = []
    for name in dict.fromkeys(r["line"] for r in home):
        rows = [r for r in home if r["line"] == name]
        active = [r for r in rows if r["capital_bn"] > 0]
        suppliers.append([
            name + " · " + rows[0]["area"], active[0]["year"] if active else "—",
            value(fsum(r["local_iqd_bn"] for r in rows) / 1000), value(fsum(r["fx_usd_m"] for r in rows) / 1000),
            value(fsum(r["premium_bn"] for r in rows)), value(rows[-1]["ratio"], 3),
            value(rows[-1]["filled_bn"]), value(rows[-1]["water_mm3"]),
        ])
    lots = grid(["Domestic line and area", "First order", "IQD tn", "Capital FX", "Premium",
                 "2050 ratio", "2050 filled", "2050 water, million m³"], suppliers)
    return Template((HERE / "competition.md.in").read_text()).substitute(
        segments=segments, lots=lots, stress=comparison(cases, True), comparison=comparison(cases),
        allowance=STANDARD,
    )


def publication():
    rows = []
    for case, rate, terms in scenarios():
        run = replay(**terms)
        rows.extend(annual(run, case, rate))
        if (case, rate) == (BASE, STANDARD):
            home, exports = register(run, terms["policy"])
    cases = summaries(rows)
    outputs = {
        "data/iraq-competition.csv": table(rows),
        "data/iraq-domestic-bids.csv": table(home),
        "data/iraq-competitive-exports.csv": table(exports),
        "diagrams/iraq-competition.svg": chart(cases),
        "iraq-competitive-investment.md": guide(home, exports, cases),
    }
    return outputs, comparison(cases)
