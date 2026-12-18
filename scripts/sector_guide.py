"""Build the single-page sector guide from one Basket First settlement."""

import argparse
from collections import defaultdict
from math import exp, fsum, log

from render_readme import ROOT, BLUE, GOLD, MUTED, NAVY, TEAL, Figure, table
from national_statements import replace_tables
from competitive_investment import register
from industrial_plan import markets
from visitor_economy import detail
from engine.strategy import desalination
from iraq import DESIGN as PROGRAMMES
from iraq.planning.projects import project_register
from iraq.life import investment_schedule, replay, transition_terms
from iraq.life.catalogue import ATLAS, FORMATS, PRODUCTS, WORKS
from iraq.life.visitors import TRAVEL
from iraq.planning import HERE, RATE, YEARS, build, records, same, service_register

END = YEARS[-1]
RAMP = 2031
MILESTONES = (2027, RAMP, 2035, 2040, END)


def fmt(v, places=2):
    if abs(v) < 1e-8 or (places == 0 and abs(v) < 0.5):
        return "0"
    if abs(v) < 0.5 * 10**-places:
        return f"{v:.2g}"
    return f"{v:,.{places}f}"


def grid(header, rows, numeric=0):
    names = header.split("|")
    marks = ["---"] * (len(names) - numeric) + ["---:"] * numeric
    lines = []
    for cells in (names, marks, *rows):
        if len(cells) != len(names):
            raise ValueError(f"Column mismatch in {cells}")
        values = [str(cell).replace("|", r"\|").replace("\n", " ") for cell in cells]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def details(label, content):
    return f"<details>\n<summary><strong>{label}</strong></summary>\n\n{content}\n\n</details>"


def group(rows, field):
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    return dict(groups)


def series(rows, field):
    """Require complete paths before looking up the first or last year."""
    groups = group(rows, field)
    for name, values in groups.items():
        if [r["year"] for r in values] != list(YEARS):
            raise ValueError(f"Incomplete or duplicate years for {name}")
    return groups


def total(rows, key, start=2027, stop=END):
    return fsum(r[key] for r in rows if start <= r["year"] <= stop)


def paid(rows, stop=END):
    return (
        fmt(total(rows, "local_iqd_bn", stop=stop) / 1000),
        fmt(total(rows, "fx_usd_m", stop=stop) / 1000),
    )


def first(rows, key="cost_usd_m"):
    return min((r["year"] for r in rows if r[key] > 1e-8), default="—")


def opening(run, annual, lines):
    accounts = group(lines, "account")
    capital = group(accounts["Capital"], "group")
    purposes = {
        "Launch factories, supplier tooling and upgrades": [
            "Launch factories",
            "Supplier tooling",
            "Factory upgrades",
        ],
        "Homes, public buildings, transport and sites": ["Construction", "Community facilities"],
        "Grid expansion": ["Grid"],
        "Local programmes including water and farm works": ["Local programmes"],
        "Local suppliers and household demand": [
            "Domestic supplier bids",
            "Shortage response",
            "Domestic expansion",
        ],
        "AI, robotics and task equipment": ["Automation"],
        "Production for export": ["Export production"],
        "Service exports including visitor facilities": ["Export services"],
        "Renewal of existing assets": ["Maintenance"],
    }
    if sorted(sum(purposes.values(), [])) != sorted(capital):
        raise ValueError("Capital must be assigned once")

    def amounts(title, items):
        return [
            title,
            *paid(items, RAMP),
            fmt(total(items, "cost_usd_m", stop=RAMP) / 1000),
            fmt(total(items, "cost_usd_m", start=2032) / 1000),
        ]

    spend = [
        amounts(name, [row for k in groups for row in capital[k]]) for name, groups in purposes.items()
    ]
    for account, name in (
        ("Capital", "**All capital**"),
        ("Public services", "Public services and payroll"),
        ("Operating input", "Operating the grid and automation"),
    ):
        spend.append(amounts(name, accounts[account]))
    out = grid("Account|2027–31 IQD tn|2027–31 FX $bn|2027–31 total $bn|2032–50 total $bn", spend, 4)
    milestones = []
    for y, a, p in zip(run["national"][1:], annual, run["programme_annual"], strict=True):
        if y["year"] != a["year"] or p["year"] != a["year"]:
            raise ValueError("Mismatch between annual, national and programme years")
        if y["year"] in MILESTONES:
            milestones.append(
                [
                    a["year"],
                    fmt(p["real_credit_iqd"], 0),
                    fmt(a["household_purchases_per_person_usd"], 0),
                    fmt(y["paid_h_per_adult"], 1),
                    fmt(y["care_need_share"] * 100, 1) + "%",
                    fmt(y["remaining_gap"], 0),
                    fmt(y["hdi_care_target"], 3),
                ]
            )
    return out, grid(
        "Year|Basic IQD per month|Purchases $ per year|Paid h per adult|Care needs met|Homes missing|HDI proxy",
        milestones,
        6,
    )


def capital_chart(annual):
    first = [y for y in annual if y["year"] <= RAMP]
    local = total(first, "capital_iqd_tn") * 1000 / RATE
    foreign = total(first, "capital_fx_bn")
    loans = total(first, "loan_draw_bn")
    fig = Figure(
        420,
        "BASKET FIRST    /    2027–2031",
        "How Iraq would pay for the first five years",
        "Each bar splits total capital into Iraqi purchases, foreign purchases from own FX "
        "and equipment loans. Loans finance a portion of foreign purchases.",
    )
    fig.key(33, 119, "Iraqi work and supplies", TEAL)
    fig.key(318, 119, "Imports from own FX", BLUE)
    fig.key(605, 119, "Imports from loans", GOLD)
    maximum = max(y["capital_iqd_tn"] * 1000 / RATE + y["capital_fx_bn"] for y in first)
    for i, y in enumerate(first):
        amount = y["capital_iqd_tn"] * 1000 / RATE
        draw = y["loan_draw_bn"]
        fx = y["capital_fx_bn"]
        top = 147 + 41 * i
        fig.text(34, top + 18, y["year"], 18, NAVY, 700)
        x = 112
        for v, colour in [(amount, TEAL), (fx - draw, BLUE), (draw, GOLD)]:
            width = 680 * v / maximum
            fig.rect(x, top, width, 25, colour)
            if width > 56:
                fig.text(
                    x + width / 2,
                    top + 18,
                    fmt(v, 1),
                    16,
                    NAVY if colour == GOLD else "white",
                    700,
                    "middle",
                )
            x += width
        fig.text(924, top + 19, f"${fmt(amount + fx, 1)}bn", 19, NAVY, 700, "end")
    fig.text(
        34,
        374,
        f"${fmt(local + foreign)}bn capital    ·    {fmt(total(first, 'capital_iqd_tn'))}tn IQD locally"
        f"    ·    ${fmt(foreign)}bn imports including ${fmt(loans, 0)}bn borrowed",
        18,
        NAVY,
        700,
    )
    fig.text(
        34, 399, "All bars in billions of constant 2024 US dollars at 1,300 IQD per dollar.", 16, MUTED
    )
    return fig.svg()


def cashflow(annual):
    flows = []
    debt = 0
    for y in annual:
        debt += y["loan_draw_bn"] - y["principal_bn"]
        same(debt, y["closing_debt_bn"], "Equipment loan balance")
        imports = y["programme_fx_bn"] + y["other_domestic_fx_bn"]
        close = (
            y["opening_fx_bn"]
            + y["net_export_fx_bn"]
            + y["loan_draw_bn"]
            - imports
            - y["principal_bn"]
            - y["interest_bn"]
        )
        same(close, y["closing_fx_bn"], "Sector guide FX")
        flows.append(
            [
                y["year"],
                *(
                    fmt(v)
                    for v in (
                        y["opening_fx_bn"],
                        y["net_export_fx_bn"],
                        imports,
                        y["loan_draw_bn"],
                        y["principal_bn"],
                        y["interest_bn"],
                        close,
                        y["closing_debt_bn"],
                    )
                ),
            ]
        )
    return grid(
        "Year|Opening FX|Net exports received|Other imports|Draw|Principal|Interest|Closing FX|Debt",
        flows,
        8,
    )


def factories(launch):
    batches = group(launch, "package")
    rows, buyers = [], []
    for title, lots in batches.items():
        p = lots[0]
        rows.append(
            [f"**{title}** · {p['candidate']}", p["iraqi_scope"], p["next_product"], *paid(lots)]
        )
        buyers.append(
            [
                title,
                p["first_customer"],
                p["acceptance"],
                f"{p['plant']}. {p['controls']}. {p['spares']}.",
                fmt(total(lots, "loan_usd_m") / 1000),
            ]
        )
    return (
        grid(
            "Factory and candidate area|First Iraqi work|Next products and income|IQD tn|FX $bn", rows, 2
        ),
        grid("Package|First customer|Acceptance test|Potential imports and spares|Loan $bn", buyers, 1),
    )


def export_tables(exports):
    """A proposed range can exist even where no buyer clears the investment test."""
    offers = records("markets.csv")
    paths = series(exports, "product")
    if sorted(paths) != sorted(r["product"] for r in offers) or not all(all(r.values()) for r in offers):
        raise ValueError("Expected one complete proposal per screened product")
    goods = {p["name"] for p in PRODUCTS if p["factory"]}
    sections = {}
    for key, factory in (("goods", True), ("services", False)):
        products, costs = [], []
        for p in offers:
            name = p["product"]
            if (name in goods) != factory:
                continue
            rows = paths[name]
            last = rows[-1]
            year = first(rows, "capital_bn")
            timing = (
                f"Export investment from {year}" if year != "—" else "No dedicated export investment"
            )
            products.append(
                [
                    f"**{name}**<br><em>{timing}</em>",
                    p["first_offer"],
                    p["next_business"],
                    p["buyer_test"],
                ]
            )
            costs.append(
                [
                    name,
                    last["area"],
                    first(rows, "capital_bn"),
                    *paid(rows),
                    fmt(last["sales_bn"]),
                    fmt(last["net_fx_bn"]),
                    last["decision"],
                ]
            )
        sections[key] = grid(
            "Market|Examples for a first order|What it could lead to|Who would have to buy again?",
            products,
        )
        sections[key + "_money"] = grid(
            "Export line|Candidate area|First spend|IQD tn|FX $bn|2050 sales $bn|2050 net FX $bn|2050 bid",
            costs,
        )
        sections[key + "_count"] = len(products)
        sections[key + "_paid"] = sum(row[2] != "—" for row in costs)
    return sections


def local_bids(home):
    rows = []
    for name, path in series(home, "line").items():
        years = [v for v in path if v["capital_bn"] > 0]
        premium = total(path, "premium_bn")
        decision = "Paid above parity" if premium > 1e-8 else "At parity or cheaper"
        if not years:
            decision = path[-1]["decision"]
        rows.append(
            [
                f"**{name}** · {path[0]['area']}",
                first(path, "capital_bn"),
                *paid(path),
                fmt(total(path, "filled_bn")),
                fmt(total(path, "saved_fx_bn")),
                decision,
            ]
        )
    return grid(
        "Iraqi supply bid|First spend|IQD tn|FX $bn|Orders filled $bn|FX saved on orders $bn|Selection",
        rows,
    )


def physical(run, groups):
    works = series([v for v in run["construction"] if v["year"] in YEARS], "id")
    assets = []
    construction = group(groups["Construction"], "reference")
    if set(works) != {w["id"] for w in WORKS}:
        raise ValueError("Missing works")
    for item in WORKS:
        code = item["id"]
        if code.startswith("site-"):
            continue
        path = works[code]
        costs = construction.get(code, [])
        same(total(path, "investment_bn"), total(costs, "cost_usd_m") / 1000, code)
        assets.append(
            [
                item["name"],
                item["unit"],
                first(path, "ready"),
                fmt(total(path, "ready", stop=RAMP), 0),
                fmt(total(path, "ready"), 0),
                *paid(costs),
            ]
        )
    projects = []
    for name, path in group(groups["Local programmes"], "project").items():
        projects.append([name, path[0]["action"], first(path), *paid(path)])
    return (
        grid("Asset|Unit|First ready|Ready by 2031|Ready by 2050|IQD tn|FX $bn", assets, 4),
        grid("Local programme|Customer, inputs and skills|First spend|IQD tn|FX $bn", projects, 2),
    )


def household(groups):
    demand = group(groups["Domestic expansion"] + groups["Shortage response"], "project")
    rows = []
    for name, items in demand.items():
        direct = [r for r in items if r["group"] == "Shortage response"]
        rows.append([name, *paid(items), fmt(total(direct, "cost_usd_m") / 1000)])
    return grid("Household use|IQD tn|FX $bn|Of which targeted tooling $bn", rows, 3)


def resources():
    sections = []
    for label, items in group(ATLAS, "evidence").items():
        lines = [
            [
                v["resource"],
                v["location_or_audit"],
                v["local_processing"],
                v["domestic_use"],
                v["proof_required"],
            ]
            for v in items
        ]
        sections.append(
            details(
                f"{label} · {len(items)} entries",
                grid("Input|Where to check|Processing idea|Domestic use|Evidence needed", lines),
            )
        )
    return "\n\n".join(sections)


def public_services(run):
    contracts = service_register(run)
    series(contracts, "activity")
    summary, items = [], []
    for family, rows in group(contracts, "family").items():
        end = [v for v in rows if v["year"] == END]
        summary.append([family.title(), ", ".join(r["service"] for r in end), *paid(rows)])
        for row in end:
            items.append(
                [
                    row["service"],
                    row["unit"],
                    fmt(row["ordered"], 0),
                    fmt(row["completed"], 0),
                    fmt(row["waiting"], 0),
                    fmt(row["paid_hours"] / 1e6),
                    fmt(row["voluntary_hours"] / 1e6),
                ]
            )
    return (
        grid("Public service|What residents can use|IQD tn|FX $bn", summary, 2),
        grid("Contract|Unit|Ordered|Delivered|Waiting|Paid h, m|Voluntary h, m", items, 5),
    )


def shortages(run):
    rows = []
    for p in run["programme_annual"]:
        if p["year"] in MILESTONES:
            rows.append(
                [
                    p["year"],
                    fmt(p["load"] / 1000),
                    fmt(p["unserved_gwh"] / 1000),
                    fmt(100 * p["reliability"], 1) + "%",
                    fmt(p["water"] / 1000),
                    fmt(p["water_short"] / 1000),
                    fmt(100 * p["water_fulfilled"], 1) + "%",
                ]
            )
    return grid(
        "Year|Power demand TWh|Unserved TWh|Power supplied|Water demand bn m³|Unmet bn m³|Water supplied",
        rows,
        6,
    )


def capacity(run, annual):
    rows = []
    for y, a in zip(run["national"][1:], annual, strict=True):
        if a["year"] in MILESTONES:
            rows.append(
                [
                    a["year"],
                    fmt(a["grid_online_gw"]),
                    fmt(a["machinery_orders_bn"]),
                    fmt(a["machinery_share_pct"], 1) + "%",
                    fmt(a["finished_machine_fx_bn"]),
                    fmt(a["machinery_raw_fx_bn"]),
                    fmt(a["machinery_parts_fx_bn"]),
                    fmt(100 * y["managed_share"], 1) + "%",
                ]
            )
    return grid(
        "Year|New grid GW online|Machine orders $bn|Iraqi share|Finished imports $bn|Raw inputs $bn|Parts $bn|Automation managed in Iraq",
        rows,
        7,
    )


def partnerships(groups):
    evidence = {
        "Ecosystem restoration and stewardship": "Track survival of replanted areas and water use through the dry season. Publish access and maintenance costs.",
        "Open science and visiting researchers": "Show which datasets, methods and training places stay in Iraq. Ask another laboratory to reproduce the result.",
        "Shared technology and testing facilities": "Record prototype turnaround, affordable hours for small workshops and tests accepted by buyers.",
        "Cultural access and international exchanges": "Report first-time audiences, accessible performances, fees paid to Iraqi makers and return bookings.",
    }
    rows = []
    for name, orders in group(groups["Public partnerships"], "project").items():
        rows.append([name, *paid(orders), evidence[name]])
    return grid("Partnership|IQD tn|FX $bn|What would show that the money worked?", rows)


def technology(run, groups):
    tasks = group(groups["Automation"], "reference")
    rows = []
    for name, path in series(run["programme_automation"], "task").items():
        last = path[-1]
        costs = tasks.get(name, [])
        same(total(costs, "cost_usd_m"), total(path, "capital_m"), name)
        rows.append(
            [
                name.title(),
                last["unit"].capitalize(),
                *paid(costs),
                fmt(last["gross_h"] / 1e6),
                fmt(last["saved_h"] / 1e6),
                fmt(last["review_h"] / 1e6),
                fmt(last["gwh"]),
            ]
        )
    return grid("Task|Example unit|IQD tn|FX $bn|Gross h, m|Saved h, m|Review h, m|GWh", rows, 6)


def leisure(run, lines, routes):
    events = series(markets(run, lines), "activity")
    formats = []
    for item in FORMATS:
        path = events[item["name"]]
        formats.append(
            [
                f"**{item['name']}** · {item['place']}",
                item["description"],
                item["offer"],
                fmt(total(path, "site_local_iqd_bn")),
                fmt(total(path, "site_fx_usd_m")),
                fmt(path[-1]["resident_uses_m"]),
            ]
        )
    trips = []
    for name, path in series(routes, "route").items():
        last = path[-1]
        trips.append(
            [
                f"**{name}** · {last['area']}",
                last["facilities"],
                *paid(path),
                fmt(last["trips"] / 1e6),
                fmt(last["sales_bn"]),
            ]
        )
    return (
        grid(
            "Activity and setting|What happens there|Possible follow-on business|IQD bn|FX $m|Uses, m",
            formats,
            3,
        ),
        grid("Itinerary|What to provide|IQD tn|FX $bn|Trips, m|Sales $bn", trips, 4),
    )


def study():
    terms = transition_terms()
    run = replay(**terms)
    annual, lines, launch = build(
        run, policy=terms["policy"], transfer=investment_schedule()["launch_transfer"]
    )
    home, exports = register(run, terms["policy"])
    routes, _ = detail(run, terms, "Basket first")
    for year in YEARS:
        invoices = [v for v in lines if v["year"] == year]
        bids = [v for v in exports if v["year"] == year]
        for factory, label in ((True, "Export production"), (False, "Export services")):
            names = {v["name"] for v in PRODUCTS if v["factory"] == factory}
            same(
                total([i for i in invoices if i["group"] == label], "cost_usd_m") / 1000,
                total([v for v in bids if v["product"] in names], "capital_bn"),
                label,
            )
        trips = [v for v in routes if v["year"] == year]
        travel = next(v for v in bids if v["product"] == TRAVEL)
        for k in ("capital_bn", "sales_bn", "local_iqd_bn", "fx_usd_m"):
            same(total(trips, k), travel[k], f"Travel {k}")
    return run, annual, lines, launch, home, exports, routes


def programme_orders(run, lines):
    invoices = {(r["year"], r["reference"]): r for r in lines if r["group"] == "Local programmes"}
    out = []
    for bid in run["programme_applications"]:
        if bid["id"] not in ("solar", "water", "desal"):
            continue
        key = bid["year"], bid["id"]
        source = invoices.get(key, {})
        same(source.get("cost_usd_m", 0), bid["delivered_m"], "Utility purchases")
        out.append(
            dict(
                year=key[0],
                programme=key[1],
                need_usd_m=bid["need_m"],
                funding_gap_usd_m=bid["funding_gap_m"],
                request_usd_m=bid["request_m"],
                new_capital_usd_m=bid["capital_m"],
                renewal_cash_usd_m=bid["renewal_cash_m"],
                invoice_usd_m=bid["delivered_m"],
                local_iqd_bn=source.get("local_iqd_bn", 0),
                imports_usd_m=source.get("fx_usd_m", 0),
                constraint=bid["limit"],
                technicians=bid["technicians"],
                lab_hours=bid["lab"],
                commissioned=bid["commissioned_units"],
                unit="m3/year nameplate" if key[1] == "desal" else bid["unit"],
            )
        )
    return out


def protection(run):
    flows = []
    for year in run["national"][1:]:
        months = [m for m in run["programme_monthly"] if m["year"] == year["year"]]

        def per_person(key):
            return fsum(m[key] / m["retail_price"] for m in months) / year["residents_m"]

        basic = per_person("current_issue_m")
        late = per_person("claim_issue_m")
        extra = per_person("family_issue_m")
        purchases = year["annual_household_use_per_resident_usd"]
        wallet = purchases - per_person("issued_m")
        same(purchases, basic + late + extra + wallet, "Household sources")
        same(
            year["producer_cash_bn"],
            (months[0]["producer_open_m"] + fsum(m["firm_cash_change_m"] for m in months)) / 1000,
            "Year-end supplier funds",
        )
        flows.append(
            dict(
                year=year["year"],
                basic_usd=basic,
                claims_usd=late,
                optional_usd=extra,
                wallet_usd=wallet,
                purchases_usd=purchases,
                opening_firms_bn=months[0]["producer_open_m"] / 1000,
                released_for_next_month_bn=total(months, "retained_release_m") / 1000,
                closing_firms_bn=year["producer_cash_bn"],
                household_deposits_bn=year["resident_savings_bn"],
                issue_stock_iqd_tn=year["issue_stock_bn"] * RATE / 1000,
                paid_hours=year["paid_h_per_adult"],
                public_care_pct=year["care_need_share"] * 100,
                learning_hours=year["learning_provided_h"],
                culture_hours=year["cultural_provided_h"],
                housing_gap=year["remaining_gap"],
            )
        )
    return flows


def headline(tables, run, utilities, sources):
    tables["source_table"] = grid(
        "Year|Basic basket|Earlier claims|Optional orders|Wallet and savings|All purchases",
        [
            [
                r["year"],
                *[
                    fmt(r[k], 0)
                    for k in ("basic_usd", "claims_usd", "optional_usd", "wallet_usd", "purchases_usd")
                ],
            ]
            for r in sources
            if r["year"] in MILESTONES
        ],
        5,
    )
    tables["utility_table"] = grid(
        "2028 order|Need $m|Bid $m|Paid $m|Iraqi work IQD bn|Imports $m|Constraint|2027–31 paid $bn|2027–50 paid $bn",
        [
            [
                label,
                fmt(first["need_usd_m"]),
                fmt(first["request_usd_m"]),
                fmt(first["invoice_usd_m"]),
                fmt(first["local_iqd_bn"]),
                fmt(first["imports_usd_m"]),
                first["constraint"],
                fmt(total(path, "invoice_usd_m", stop=RAMP) / 1000),
                fmt(total(path, "invoice_usd_m") / 1000),
            ]
            for name, label in (
                ("solar", "Distributed solar"),
                ("desal", "Coastal desalination"),
                ("water", "Leaks and reuse"),
            )
            for path in [series(utilities, "programme")[name]]
            for first in [path[1]]
        ],
        0,
    )
    last = sources[-1]
    tables.update(
        basic_pct=fmt(last["basic_usd"] / last["purchases_usd"] * 100, 1),
        end_stock=fmt(last["issue_stock_iqd_tn"], 0),
        release_total=fmt(total(sources, "released_for_next_month_bn")),
        power_gap=fmt(run["programme_annual"][-1]["unserved_gwh"] / 1000),
        water_gap=fmt(run["programme_annual"][-1]["water_short"] / 1000),
    )
    tables["access"] = grid(
        "Year|Homes missing|Care needs met|Learning hours|Cultural hours|Paid work hours",
        [
            [
                r["year"],
                fmt(r["housing_gap"], 0),
                fmt(r["public_care_pct"], 1) + "%",
                fmt(r["learning_hours"], 1),
                fmt(r["culture_hours"], 1),
                fmt(r["paid_hours"], 1),
            ]
            for r in sources
            if r["year"] in MILESTONES
        ],
        5,
    )


def access_accounts(tables, run):
    """Do not impute individual access from independent national and regional totals."""
    groups = run["programme_statements"]
    by_month = defaultdict(list)
    seen = set()
    for r in groups:
        key = (r["year"], r["month"], r["group"])
        if key in seen:
            raise ValueError("Repeated household statement")
        seen.add(key)
        by_month[key[:2]].append(r)
        same(
            r["no_earnings_gap_iqd"],
            max(0, r["required_iqd"] - r["current_issue_iqd"]),
            "Independent current coverage",
        )
    paths = group(groups, "group")
    for month in run["programme_monthly"]:
        rows = by_month.pop((month["year"], month["month"]))
        if len(rows) != len(paths):
            raise ValueError("Missing household group")
        settled = fsum(r["people"] * r["current_issue_iqd"] for r in rows) / RATE / 1e6
        same(settled, month["current_issue_m"], "Basic purchase by group")
    if by_month:
        raise ValueError("Unmatched statement month")

    def payments(rows, year):
        return fmt(
            fsum(r["current_issue_iqd"] / r["retail_price"] for r in rows if r["year"] == year) / 12, 0
        )

    tables["groups"] = grid(
        "Household group|2027 basic IQD|2050 basic IQD|Months observed|Basic shortfalls|Unfilled wallet months",
        [
            [
                name,
                payments(rows, 2027),
                payments(rows, END),
                len(rows),
                sum(r["no_earnings_gap_iqd"] > 1e-6 for r in rows),
                sum(r["unfilled_iqd"] > 1e-6 for r in rows),
            ]
            for name, rows in paths.items()
        ],
        5,
    )
    regions = run["programme_regions"]
    for year in run["programme_annual"]:
        areas = [r for r in regions if r["year"] == year["year"]]
        same(total(areas, "guarantee_paid_m"), year["guarantee_paid_m"], "Regional allocation")

    def select(rows, fields):
        return [{key: r[key] for key in fields.split()} for r in rows]

    return (
        select(
            groups,
            "year month group people required_iqd current_issue_iqd no_earnings_gap_iqd claim_issue_iqd family_iqd ordinary_spent_iqd savings_spent_iqd unfilled_iqd retail_price joint_access",
        ),
        select(
            regions,
            "year area model_people model_households guarantee_paid_m service_usd_person joint_access",
        ),
    )


def regional(tables, lines):
    sites = project_register(lines)
    for row in sites:
        if row["project"] == "Desalination":
            row["unit"] = "m3/year nameplate"
    paths = series(sites, "project")
    solar, coast = paths["Solar"][1], paths["Desalination"][1]
    output = desalination(coast["quantity"], PROGRAMMES["water"])
    tables.update(
        nineveh_share=fmt(solar["share_pct"], 3),
        nineveh_mw=fmt(solar["quantity"] / 1000),
        basra_m3=fmt(coast["quantity"] / 1e6),
        delivered_m3=fmt(output["desal"]),
        energy_gwh=fmt(output["process"]),
        proposed_sites=grid(
            "Site|Area|2028 share|2028 $m|Local IQD bn|FX $m|2027–31 $m|2027–50 $bn",
            [
                [
                    name,
                    row["area"],
                    fmt(float(row["share_pct"]), 3) + "%",
                    fmt(row["cost_usd_m"]),
                    fmt(row["local_iqd_bn"]),
                    fmt(row["fx_usd_m"]),
                    fmt(total(path, "cost_usd_m", stop=RAMP)),
                    fmt(total(path, "cost_usd_m") / 1000),
                ]
                for name, path in paths.items()
                for row in [path[1]]
            ],
            6,
        ),
    )
    return sites


def compare_feedback(run):
    """Hold other settings fixed and replay the earlier decision rules."""
    before = transition_terms()
    before["policy"].update(feedback=False, retained_payout=0.02)
    cases = (replay(**before), run)
    summary = []
    for control in cases:
        years = control["national"][1:]
        y = years[-1]
        a = control["programme_annual"][-1]
        summary.append(
            [
                sum(t["basket_short_months"] for t in years),
                fmt(y["annual_household_use_per_resident_usd"], 0),
                fmt(y["paid_h_per_adult"], 1),
                fmt(y["exports_bn"], 1),
                fmt(y["annual_real_gdp_bn"], 1),
                fmt(min(t["minimum_fx_bn"] for t in years)),
                fmt(max(t["remaining_gap"] for t in years) / 1e6, 3),
                fmt(100 * y["care_need_share"], 2),
                fmt(a["water_short"], 0),
                fmt(a["unserved_gwh"], 0),
            ]
        )
    labels = [
        "Months short of the basket, 2027–50",
        "Annual purchases per person, $",
        "Paid hours per adult",
        "Non-crude exports, $bn",
        "Real GDP, $bn",
        "Lowest monthly FX balance, 2027–50, $bn",
        "Peak housing shortage, 2027–50, million homes",
        "Public care needs met, %",
        "Unserved water, million m³",
        "Unserved electricity, GWh",
    ]
    return grid(
        "Measure in 2050 unless stated|Earlier rules|With feedback",
        list(zip(labels, *summary, strict=True)),
        2,
    )


def support_review(tables, main):
    """Isolate extra bids. No future results enter the investment decision."""
    variants = {"neither": "Neither", "college": "Colleges", "customs": "Ports", "both": "Both"}
    flows = []
    rows = []
    history = {}
    for key, label in variants.items():
        t = transition_terms()
        t["policy"]["support_orders"] = key
        run = main if key == "both" else replay(**t)
        applications = group(run["programme_applications"], "year")
        current = []
        for a, y in zip(run["programme_annual"], run["national"][1:], strict=True):
            bids = applications[y["year"]]
            extra = fsum(b["feedback_paid_m"] for b in bids)
            row = dict(
                support_orders=key,
                year=y["year"],
                additional_capital_m=extra,
                core_delivered_m=fsum(b["delivered_m"] for b in bids) - extra,
                utility_delivered_m=fsum(
                    b["delivered_m"] for b in bids if b["id"] in ("water", "desal", "solar")
                ),
                water_short_mm3=a["water_short"],
                unserved_gwh=a["unserved_gwh"],
                purchases_usd=y["annual_household_use_per_resident_usd"],
                paid_h=y["paid_h_per_adult"],
                care_pct=y["care_need_share"] * 100,
                basic_short_months=y["basket_short_months"],
            )
            current.append(row)
        flows.extend(current)
        history[key] = current
        rows.append(
            [
                label,
                *[
                    fmt(total(current, field), 0)
                    for field in (
                        "additional_capital_m",
                        "core_delivered_m",
                        "utility_delivered_m",
                        "water_short_mm3",
                        "unserved_gwh",
                    )
                ],
                fmt(current[-1]["purchases_usd"], 0),
            ]
        )
    # Compare each response with the otherwise identical path without it.
    # Highlight losses on the actual services, not just undelivered bids.
    for key, comparator in (("college", "neither"), ("customs", "neither"), ("both", "neither")):
        for r, c in zip(history[key], history[comparator], strict=True):
            r["change_core_m"] = r["core_delivered_m"] - c["core_delivered_m"]
            r["change_utility_m"] = r["utility_delivered_m"] - c["utility_delivered_m"]
            r["additional_water_short_mm3"] = r["water_short_mm3"] - c["water_short_mm3"]
            r["additional_unserved_gwh"] = r["unserved_gwh"] - c["unserved_gwh"]
            r["review"] = ", ".join(
                name
                for name, loss in [
                    ("less core work", -r["change_core_m"]),
                    ("larger water shortage", r["additional_water_short_mm3"]),
                    ("larger power shortage", r["additional_unserved_gwh"]),
                ]
                if loss > 1e-6
            )
    tables["support_table"] = grid(
        "Extra bids allowed|Extra paid $m|Core work $m|Of which utilities $m|Water short, million m³|Power short, GWh|2050 purchases per resident $",
        rows,
        6,
    )
    for name, field in (
        ("added_work", "change_core_m"),
        ("water_cost", "additional_water_short_mm3"),
        ("power_cost", "additional_unserved_gwh"),
    ):
        tables[name] = fmt(total(history["both"], field), 0)
    fields = dict.fromkeys(flows[-1], "")
    return [fields | row for row in flows]


def feedback_report(tables, run):
    """Publish the signal, decision and settlement without summing repeated annual fields."""
    from iraq.life.accounts import USE_IMPORTS

    annual = []
    prior = 0
    applications = group(run["programme_applications"], "year")
    tenders = []
    for a, y in zip(run["programme_annual"], run["national"][1:], strict=True):
        year = y["year"]
        bids = applications[year]
        fields = """total_need_m fiscal_room_m prior_blocked_m prior_constraint opening_fill target_fill
                    recoverable_m support_annual_m response trainees_pending core_order_m blocked_core_m
                    technicians_needed technicians_available lab_needed lab_available port_needed port_available
                    seats_needed seats_available""".split()
        row = dict(year=year, **{k: bids[0][k] for k in fields})
        same(row["prior_blocked_m"], prior, "Blocked work carried into next decision")
        prior = row["blocked_core_m"]
        settled = fsum(b["delivered_m"] - b["feedback_paid_m"] for b in bids)
        same(prior, row["core_order_m"] - settled, "Undelivered core orders")
        for b in bids:
            same(b["delivered_m"], b["capital_m"] + b["renewal_cash_m"], "Programme settlement")
            tenders.append(
                {
                    k: b[k]
                    for k in (
                        "year",
                        "id",
                        "need_m",
                        "funding_gap_m",
                        "request_m",
                        "capital_m",
                        "renewal_cash_m",
                        "delivered_m",
                        "feedback_bid_m",
                        "feedback_paid_m",
                        "limit",
                        "technicians",
                        "lab",
                        "seats",
                        "port",
                        "fx",
                        "commissioned_units",
                        "unit",
                    )
                }
            )
            if b["id"] == "desal":
                tenders[-1]["unit"] = "m3/year nameplate"
        for k in ("college", "customs"):
            bid = next(b for b in bids if b["id"] == k)
            row[k + "_bid_m"] = bid["feedback_bid_m"]
            row[k + "_paid_m"] = bid["feedback_paid_m"]
            if bid["feedback_paid_m"] > min(bid["feedback_bid_m"], bid["capital_m"]) + 1e-6:
                raise ValueError(f"{year} cannot deliver unfunded {k} work")
        row.update(
            bid_m=row["college_bid_m"] + row["customs_bid_m"],
            paid_m=row["college_paid_m"] + row["customs_paid_m"],
            water_short_mm3=a["water_short"],
            unserved_gwh=a["unserved_gwh"],
            housing_shortage=y["remaining_gap"],
            wallet_unfilled_bn=y["wallet_unfilled_bn"],
            lowest_fx_bn=y["minimum_fx_bn"],
        )
        if row["bid_m"] and row["support_annual_m"] > row["recoverable_m"]:
            raise ValueError(f"{year} unsupported investment")
        annual.append(row)
    tables["feedback_table"] = grid(
        "Year|Prior work blocked|Input to expand|Work recoverable|Annual cost|Extra bid|Paid|Work still blocked",
        [
            [
                r["year"],
                fmt(r["prior_blocked_m"], 0),
                r["prior_constraint"],
                *[
                    fmt(r[k], 0)
                    for k in ("recoverable_m", "support_annual_m", "bid_m", "paid_m", "blocked_core_m")
                ],
            ]
            for r in annual
        ],
        5,
    )
    focus = next(r for r in annual if r["year"] == 2032)
    tables.update(
        lab_bid=fmt(focus["college_bid_m"], 0),
        lab_paid=fmt(focus["college_paid_m"], 0),
        lab_cost=fmt(focus["support_annual_m"], 0),
        lab_unlock=fmt(focus["recoverable_m"], 0),
        port_unfilled=fmt(prior, 0),
    )
    monthly = []
    for m in run["programme_monthly"]:
        fields = """year month producer_open_m producer_available_m producer_reserve_m
                    reserves_m producer_fx_cover_m release_space_m release_queue_m guarantee_arrears_m
                    release_target_m retained_release_m ready_fraction retail_price next_retail_price
                    capacity_use rationed_share normal_use price_response price_reversion""".split()
        row = {k: m[k] for k in fields}
        limits = {
            "uncommitted output": m["release_target_m"],
            "producer cash": max(0, m["producer_available_m"] - m["producer_reserve_m"]),
            "foreign exchange": max(0, m["reserves_m"] - m["producer_fx_cover_m"]) / USE_IMPORTS,
        }
        same(min(limits.values()), m["retained_release_m"], "Retained distribution")
        reason = min(limits, key=limits.get)
        if m["guarantee_arrears_m"] >= 1e-7:
            reason = "unpaid basics"
        elif not m["release_space_m"]:
            reason = "no spare output ready"
        elif not m["release_target_m"]:
            reason = "existing wallet orders"
        # Reconstruct each price movement from its three signed contributions.
        usage = m["price_response"] * (m["capacity_use"] - m["normal_use"])
        shortage = m["price_response"] * m["rationed_share"]
        reversion = -m["price_reversion"] * log(m["retail_price"])
        movement = exp(usage + shortage + reversion)
        same(m["retail_price"] * movement, m["next_retail_price"], "Monthly price response")
        row.update(
            liquid_m=limits["producer cash"],
            fx_supported_m=limits["foreign exchange"],
            reason=reason,
            log_change_utilisation=usage,
            log_change_unfilled=shortage,
            log_change_reversion=reversion,
            price_change_pct=100 * (movement - 1),
        )
        monthly.append(row)
    peak = max(monthly, key=lambda r: r["price_change_pct"])
    tables.update(
        peak_month=f"{peak['year']}-{peak['month']:02}",
        peak_orders=fmt(100 * peak["rationed_share"]),
        peak_use=fmt(100 * peak["capacity_use"], 1),
        peak_change=fmt(peak["price_change_pct"]),
        release_count=sum(m["retained_release_m"] > 1e-7 for m in monthly),
        fx_holds=sum(m["reason"] == "foreign exchange" and not m["retained_release_m"] for m in monthly),
    )
    return annual, monthly, tenders


def publication(run, annual, lines, launch, home, exports, routes):
    groups = group(lines, "group")
    tables = export_tables(exports)
    tables["budget"], tables["people"] = opening(run, annual, lines)
    tables["plants"], tables["acceptance"] = factories(launch)
    tables["works"], tables["programmes"] = physical(run, groups)
    tables["contracts"], tables["delivery"] = public_services(run)
    tables["activities"], tables["routes"] = leisure(run, lines, routes)
    tables.update(
        automation=technology(run, groups),
        domestic=local_bids(home),
        household=household(groups),
        resources=resources(),
        atlas_count=len(ATLAS),
    )
    ramp = next(y for y in run["national"] if y["year"] == RAMP)
    bids = series(home, "line")
    tables.update(
        ramp_gap=fmt(ramp["remaining_gap"] / 1e6),
        ramp_care=fmt(100 * ramp["care_need_share"], 1),
        ramp_beds=fmt(ramp["open_beds"], 0),
        ramp_schools=fmt(ramp["open_schools"], 0),
        local_count=len(bids),
        local_paid=sum(first(v, "capital_bn") != "—" for v in bids.values()),
        ramp_borrowed=fmt(total(annual, "loan_draw_bn", stop=RAMP), 0),
        interest=fmt(total(annual, "interest_bn")),
        final_payment=max(y["year"] for y in annual if y["principal_bn"] > 1e-8),
        shortages=shortages(run),
        cashflow=cashflow(annual),
        capacity=capacity(run, annual),
        partnerships=partnerships(groups),
        contract_count=len(series(run["programme_services"], "activity")),
        activity_count=len(FORMATS),
        bid_note=(
            "First spend is the first capital invoice for export capacity. A dash means none. "
            "Net FX deducts imported production inputs and selling costs before capital and debt service. "
            "The final column describes only the 2050 investment decision. An existing plant can keep selling "
            "without a new order. Outranked means other bids took priority. Above rival means the delivered "
            "cost exceeded the competing quote. Inactive lines have no qualifying quote."
        ),
    )
    utilities = programme_orders(run, lines)
    sources = protection(run)
    headline(tables, run, utilities, sources)
    comparisons = support_review(tables, run)
    tables["comparison_table"] = compare_feedback(run)
    feedback, releases, tenders = feedback_report(tables, run)
    sites = regional(tables, lines)
    groups, regions = access_accounts(tables, run)
    text = (HERE / "sectors.md.in").read_text().format_map(tables).strip()
    page = ROOT / "SECTOR_GUIDE.md"
    # Keep the yearly invoice ledger compact. Proposal text lives in the guide.
    ledger = [{k: v for k, v in line.items() if k != "action"} for line in lines]
    for row in ledger:
        if row["group"] == "Local programmes" and row["reference"] == "desal":
            row["unit"] = "m3/year nameplate"
    trade = [
        {
            k: v
            for k, v in row.items()
            if k
            in (
                "year",
                "product",
                "decision",
                "due_year",
                "capital_bn",
                "local_iqd_bn",
                "fx_usd_m",
                "sales_bn",
                "repeat_bn",
                "net_fx_bn",
            )
        }
        for row in exports
    ]
    quotes = {(v["year"], v["product"]): v for v in run["trade"]}
    for row in trade:
        market = quotes[row["year"], row["product"]]
        row.update({k: market.get(k) for k in ("unit_price", "paid_units", "new_units", "repeat_units")})
    return {
        ROOT / "docs/data/iraq-capacity-review.csv": table(comparisons),
        ROOT / "docs/data/iraq-feedback.csv": table(feedback),
        ROOT / "docs/data/iraq-programme-decisions.csv": table(tenders),
        ROOT / "docs/data/iraq-feedback-monthly.csv": table(releases),
        ROOT / "docs/data/iraq-utility-orders.csv": table(utilities),
        ROOT / "docs/data/iraq-group-months.csv": table(groups),
        ROOT / "docs/data/iraq-regional-provision.csv": table(regions),
        ROOT / "docs/data/iraq-sector-sites.csv": table(sites),
        ROOT / "docs/data/iraq-household-sources.csv": table(sources),
        page: replace_tables(page.read_text(), {"sector-guide": text}),
        ROOT / "docs/diagrams/iraq-sector-capital.svg": capital_chart(annual),
        ROOT / "docs/data/iraq-sector-invoices.csv": table(ledger),
        ROOT / "docs/data/iraq-sector-exports.csv": table(trade),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, content in publication(*study()).items():
        if path.exists() and path.read_text() == content:
            continue
        if args.check:
            raise SystemExit(f"Stale sector guide in {path.relative_to(ROOT)}")
        path.write_text(content)
    print("Verified the sector guide, invoice register and export accounts for 2027–2050")


if __name__ == "__main__":
    main()
