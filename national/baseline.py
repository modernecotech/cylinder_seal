"""Opening bridge between published rows. Original units and coverage stay in inputs."""


def opening(d):
    rows = []

    def add(item, value, unit, source, coverage, status="derived"):
        rows.append(
            {
                "item": item,
                "value": value,
                "unit": unit,
                "source": source,
                "coverage": coverage,
                "status": status,
            }
        )

    c = d.a["census"]
    h = d.a["household"]
    a = d.a["imf"]
    b = a["bop_bn"]
    force = sum(c["ages"][1:]) * h["participation"]
    add("Residents", c["people"], "persons", "census", "Iraq", "observed")
    add("Working age 15–64", c["ages"][1], "persons", "census", "Iraq", "observed")
    add("Labour force 15+", force, "people", "census + household", "Iraq")
    add("Employed 15+", force * (1 - h["unemployment"]), "people", "census + household", "Iraq")
    add("Survey income scaled", d.income, "USD m/y", "household + census + imf", "Iraq")
    add("Survey spending scaled", d.spending, "USD m/y", "household + census + imf", "Iraq")
    add(
        "Unexplained survey difference",
        d.spending - d.income,
        "USD m/y",
        "household + census + imf",
        "Iraq",
    )
    add(
        "Private income residual after pensions, transfers and public salaries",
        d.private_income,
        "USD m/y",
        "household + census + imf + design",
        "synthetic",
    )
    for name, value in d.g.items():
        add(name, value, "USD m/y", "imf", "central only")
    add("Funding need", d.g["expense"] - d.g["revenue"], "USD m/y", "imf", "central only")
    add(
        "KRI local receipts matched to services",
        d.p["kri_local_revenue_m"],
        "USD m/y",
        "design",
        "KRI additional to central",
        "assumed",
    )
    for name, key in [
        ("Government debt including arrears", "debt_bn"),
        ("Gross reserves", "reserves_bn"),
    ]:
        add(name, a[key] * 1000, "USD m", "imf", "IMF Iraq perimeter")
    add("Other sector claims", d.credit, "USD m", "imf", "bank proxy")
    sales = (b["crude"] + b["other"] + b["services"]) * 1000
    imports = (b["goods_imports"] + b["services_imports"]) * 1000
    gdp = a["gdp_bn"] * 1000
    use = gdp * a["consumption_share"]
    investment = gdp * a["investment_share"]
    for name, value in [
        ("Domestic value added", gdp),
        ("Final consumption", use),
        ("Investment", investment),
        ("Goods and services exports", sales),
        ("Goods and services imports", imports),
        ("Supply less measured uses", gdp + imports - use - investment - sales),
        (
            "Household survey to private consumption gap",
            use - gdp * a["public_consumption_share"] - d.spending,
        ),
    ]:
        add(name, value, "USD m/y", "imf + household + census", "Iraq with regional trade gaps")
    add(
        "Supply scenario",
        d.a["energy"]["federal_2023_twh"] + d.t["kri_twh"] + d.a["energy"]["imports_2023_twh"],
        "TWh/y",
        "energy + design",
        "federal + assumed KRI + cross-border",
        "assumed",
    )
    add("Water withdrawal", d.a["water"]["total_km3"], "km3/y", "water", "Iraq", "estimated")
    add(
        "Opening finite household savings",
        d.p["household_savings_m"],
        "USD m",
        "design",
        "assumed 2027 bridge",
        "assumed",
    )
    add(
        "Opening loanable funds",
        d.p["bank_opening_m"],
        "USD m",
        "design",
        "bank sector 2027",
        "assumed",
    )
    add("Monthly term funding", d.p["bank_inflow_m"], "USD m/month", "design", "bank sector", "assumed")
    return rows
