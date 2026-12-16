"""Annual procurement schedules for the settled supplier case. No new transactions."""

import csv
import json
from collections import defaultdict
from math import fsum, isclose, isfinite
from pathlib import Path

from engine import NATIONAL
from engine.technology import energy

from ..life import advance_orders, default_terms
from ..life.prosperity import PURPOSES
from ..life.catalogue import PRODUCTS
from ..life.productivity import terms

HERE = Path(__file__).parent
RATE = json.loads((NATIONAL / "inputs/anchors.json").read_bytes())["imf"]["iqd_per_usd"]
YEARS = range(2027, 2051)


def records(name):
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def same(observed, expected, label):
    if not isclose(observed, expected, abs_tol=1e-5, rel_tol=1e-10):
        raise ValueError(f"{label} — {observed} vs {expected}")


def positive(n):
    if not isfinite(n) or n < -1e-5:
        raise ValueError(f"Invalid plan amount {n}")
    return max(0, n)


def money(total, foreign, draw=0):
    """Inputs in USD millions. Resolve a local invoice or a foreign payment, once."""
    return dict(
        cost_usd_m=positive(total),
        local_iqd_bn=positive(total - foreign) * RATE / 1000,
        fx_usd_m=positive(foreign),
        own_fx_usd_m=positive(foreign - draw),
        loan_usd_m=positive(draw),
    )


def launch_orders(years, packages, rule):
    """Annual allocations inside the five settled orders. The pilot is a subset."""
    start = rule["start"]
    if not packages or len({p["code"] for p in packages}) != len(packages):
        raise ValueError("Missing or duplicate industrial packages")
    rows = []
    for i, request in enumerate(rule["orders_bn"]):
        year = start + i
        y = years[year]
        same(fsum(float(p[str(year)]) for p in packages), request, "Package requests")
        same(y["industrial_requested_bn"], request, "Industrial orders")
        for p in packages:
            bid = positive(float(p[str(year)]))
            share = bid / request
            cost = 1000 * share * y["industrial_order_bn"]
            fx = 1000 * share * y["industrial_imports_bn"]
            loan = 1000 * share * y["bridge_draw_bn"]
            controls = positive(float(p["controls_pct_fx"])) / 100
            spares = positive(float(p["spares_pct_fx"])) / 100
            pilot = positive(float(p["pilot_usd_m"])) if not i else 0
            positive(cost - pilot)
            same(fx, cost * rule["import_share"], "Launch share")
            rows.append(
                dict(
                    year=year,
                    code=p["code"],
                    package=p["package"],
                    candidate=p["candidate"],
                    lead=p["lead"],
                    first_customer=p["first_customer"],
                    opens=year + rule["build_years"],
                    request_usd_m=bid * 1000,
                    deferred_usd_m=positive(bid * 1000 - cost),
                    **money(cost, fx, loan),
                    plant_fx_usd_m=fx * positive(1 - controls - spares),
                    controls_fx_usd_m=fx * controls,
                    spares_fx_usd_m=fx * spares,
                    pilot_usd_m=pilot,
                    pilot_iqd_bn=pilot * (1 - rule["import_share"]) * RATE / 1000,
                    pilot_fx_usd_m=pilot * rule["import_share"],
                    iraqi_scope=p["iraqi_scope"],
                    plant=p["plant"],
                    controls=p["controls"],
                    spares=p["spares"],
                    acceptance=p["acceptance"],
                    next_product=p["next_product"],
                )
            )
    return rows


def by_year(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["year"]].append(r)
    return groups


def programme_catalogue():
    with (NATIONAL / "inputs/industries.csv").open(encoding="utf-8", newline="") as src:
        items = {row["id"]: row for row in csv.DictReader(src)}
    items["desal"] = json.loads((NATIONAL / "iraq/design.json").read_bytes())["desal"]
    return items


def annual_lines(y, data, launches, packages, policy, catalogue):
    """Reconcile actual line items first, then apportion the remaining machinery invoice."""
    yr = y["year"]
    rows = []
    ordinary = []

    def add(
        group,
        name,
        cost,
        foreign,
        basis,
        *,
        account="Capital",
        loan=0,
        raw=0,
        parts=0,
        note="",
        measure="",
        amount=None,
        unit="",
        due=None,
        reference="",
    ):
        rows.append(
            dict(
                year=yr,
                account=account,
                group=group,
                project=name,
                **money(cost, foreign, loan),
                equipment_or_other_fx_usd_m=positive(foreign - raw - parts),
                raw_fx_usd_m=raw,
                parts_fx_usd_m=parts,
                basis=basis,
                metric=measure,
                quantity=amount,
                unit=unit,
                due_year=due,
                action=note,
                reference=reference,
            )
        )

    for lot in launches:
        add(
            "Launch factories",
            lot["package"],
            lot["cost_usd_m"],
            lot["fx_usd_m"],
            "Proposed allocation",
            loan=lot["loan_usd_m"],
            parts=lot["spares_fx_usd_m"] + lot["controls_fx_usd_m"],
            note=lot["iraqi_scope"] + ". Import " + lot["plant"].lower() + ".",
            due=lot["opens"],
            reference=lot["code"],
        )

    for a in data["programme_applications"]:
        if a["delivered_m"]:
            product = catalogue[a["id"]]
            add(
                "Local programmes",
                product["product"],
                a["delivered_m"],
                a["imports_m"],
                "Programme invoice",
                measure="Commissioned",
                amount=a["commissioned_units"],
                unit=a["unit"],
                reference=a["id"],
                note=f"Buyer group · {product['customer']}. Required inputs · {product['inputs']}. Skills · {product['skill']}.",
            )

    # The technical quote precedes localisation. Grid stages have one common
    # equipment share. The balance belongs to the twelve task purchases.
    _, worlds, power = terms()
    if worlds["events"][policy.get("technology_path", "normal")]:
        raise ValueError("This schedule requires the normal technology path")
    grid = energy._quote("grid", worlds["defaults"], power["autonomy"])[0]
    grid_kit = y["grid_capital_bn"] * grid["fx_m"] / grid["cash_m"]
    task_kit = positive(y["task_grid_equipment_bn"] - grid_kit)
    sourcing = policy["sourcing"]
    orders = y["source_machines_orders_bn"]
    local_share = y["source_machines_bn"] / orders if orders else 0

    def order(group, name, cost, hardware, basis, **kw):
        # cost and hardware arrive in USD billions.
        positive(cost - hardware)
        local = 1000 * hardware * local_share
        raw = local * sourcing["raw_share"]
        parts = local * sourcing["advanced_share"]
        foreign = 1000 * hardware * (1 - local_share) + raw + parts
        add(group, name, 1000 * cost, foreign, basis, raw=raw, parts=parts, **kw)

    order(
        "Grid",
        "Generation and grid stages",
        y["grid_capital_bn"],
        grid_kit,
        "Grid quote",
        measure="New orders",
        amount=y["grid_started_mw"],
        unit="MW",
        note="Verify connections and measured supply before crediting installed capacity.",
    )
    for t in data["programme_automation"]:
        if t["capital_m"]:
            cost = t["capital_m"] / 1000
            order(
                "Automation",
                t["task"].capitalize(),
                cost,
                task_kit * cost / y["task_capital_bn"],
                "Task capital share",
                measure="Ordered capability",
                amount=t["orders_h"],
                unit="hours",
                note="Track verified work, supervision, errors and operating cost.",
                reference=t["task"],
            )

    def plan(group, name, cost, **kw):
        if positive(cost) > 1e-12:
            ordinary.append((group, name, cost, kw))

    plan("Maintenance", "Renew productive assets", y["renewal_paid_bn"])
    plan("Factory upgrades", "Qualify production processes", y["qualification_bn"])
    plan("Factory upgrades", "Food line equipment", y["food_tools_bn"])
    plan("Factory upgrades", "Retrofit operating plants", y["retrofit_bn"])
    for b in data["construction"]:
        plan(
            "Community facilities" if b["id"].startswith("site-") else "Construction",
            b["asset"],
            b["investment_bn"],
            measure="Starts",
            amount=b["starts"],
            unit=b["unit"],
            due=b["due_year"],
            reference=b["id"],
        )
    products = {p["name"]: p for p in PRODUCTS}
    for t in data["trade"]:
        p = products[t["product"]]
        plan(
            "Export production" if p["factory"] else "Export services",
            p["name"],
            t["investment_bn"],
            note=p["offer"] + " Evidence required — " + p["proof"] + ".",
        )

    # First honour the company's response to unmet orders. Split only the
    # untargeted stock and unassigned domestic expansion using disclosed weights.
    households = [u for u in data["uses"] if u["payer"] == "household"]
    targeted = fsum(u["targeted_tooling_bn"] for u in households)
    open_tools = positive(y["tooling_bn"] - targeted - y.get("dedicated_bn", 0))
    for bid in data.get("programme_domestic_bids", []):
        plan("Domestic supplier bids", bid["line"], bid["capital_bn"], due=bid["due_year"],
             note=bid["area"] + " · " + bid["decision"], reference=bid["parent"])
    flex = positive(y["home_bn"] - y["tooling_bn"] - y["programmes_bn"])
    for item in households:
        plan("Shortage response", item["category"], item["targeted_tooling_bn"])
        plan(
            "Domestic expansion", item["category"], flex * item["next_supply_share"], proposal=True
        )
    rule = policy["industry"]
    start = rule["start"]
    for p in packages:
        weight = fsum(float(p[str(start + k)]) for k in range(len(rule["orders_bn"])))
        plan(
            "Supplier tooling",
            p["package"],
            open_tools * weight / fsum(rule["orders_bn"]),
            proposal=True,
            note=p["next_product"] + ".",
            reference=p["code"],
        )
    remaining = positive(orders - y["task_grid_equipment_bn"])
    subtotal = fsum(o[2] for o in ordinary)
    positive(subtotal - remaining)
    for group, name, cost, kw in ordinary:
        basis = "Proposed allocation" if kw.pop("proposal", False) else "Model cost, pooled FX"
        order(group, name, cost, remaining * cost / subtotal, basis, **kw)

    for c in data["programme_services"]:
        add(
            "Services · " + c["family"],
            c["title"],
            c["cost_m"],
            c["imports_m"],
            "Service contract",
            account="Public services",
            measure="Delivered",
            amount=c["delivered"],
            unit=c["unit"],
            reference=c["activity"],
        )
    for key, name in PURPOSES.items():
        add(
            "Public partnerships",
            name,
            1000 * y[key + "_bn"],
            1000 * y["partnership_foreign_bn"] * policy["prosperity"]["weights"][key],
            "Producer contributions",
            account="Public services",
            note="Spending on services. Outcomes require independent evidence.",
        )
    public = 1000 * (y["public_bn"] - y["partnership_bn"])
    service = fsum(r["services_m"] for r in data["programme_monthly"])
    salaries = fsum(r["salary_m"] for r in data["programme_monthly"])
    for label, cost, fx in [
        ("Public payroll", salaries, 0),
        (
            "Other service provision",
            service - y["contract_cost_bn"] * 1000,
            1000 * (y["service_imports_bn"] - y["contract_fx_bn"] - y["partnership_foreign_bn"]),
        ),
        ("Programme contracts and training", public - service - salaries, 0),
    ]:
        add("Other public costs", label, cost, fx, "Public balance", account="Public services")
    add(
        "Technology upkeep",
        "Grid and automation maintenance",
        1000 * y["task_grid_upkeep_bn"],
        1000 * y["task_grid_service_fx_bn"],
        "Operating invoice",
        account="Operating input",
    )
    return rows


def reconcile_year(y, rows, opening, launch):
    """The national FX bridge is the outer check on all three disjoint budgets."""
    for r in rows:
        same(r["cost_usd_m"], r["local_iqd_bn"] * 1000 / RATE + r["fx_usd_m"], "Invoice")
        same(r["fx_usd_m"], r["loan_usd_m"] + r["own_fx_usd_m"], "Funding")
        same(
            r["fx_usd_m"],
            r["raw_fx_usd_m"] + r["parts_fx_usd_m"] + r["equipment_or_other_fx_usd_m"],
            "FX content",
        )

    def total(key, account=None):
        return fsum(r[key] for r in rows if account is None or r["account"] == account)

    year = y["year"]
    out = dict(year=year)
    for prefix, account, cost, imports in [
        ("capital", "Capital", "investment", "capital_imports"),
        ("public", "Public services", "public", "service_imports"),
        ("upkeep", "Operating input", "task_grid_upkeep", "task_grid_service_fx"),
    ]:
        same(total("cost_usd_m", account), 1000 * y[cost + "_bn"], str(year) + " " + cost)
        same(total("fx_usd_m", account), 1000 * y[imports + "_bn"], str(year) + " " + imports)
        out[prefix + "_iqd_tn"] = total("local_iqd_bn", account) / 1000
        out[prefix + "_fx_bn"] = total("fx_usd_m", account) / 1000
    same(out["capital_iqd_tn"], y["local_investment_bn"] * RATE / 1000, "Local capital")
    same(out["public_iqd_tn"], y["local_public_bn"] * RATE / 1000, "Local public spending")
    same(total("loan_usd_m"), 1000 * y["bridge_draw_bn"], "Loan funding")
    same(
        fsum(r["cost_usd_m"] for r in launch), 1000 * y["industrial_order_bn"], "Industrial funding"
    )
    same(fsum(r["cost_usd_m"] for r in opening), 1000 * y["industrial_opened_bn"], "Commissioning")
    same(
        fsum(r["cost_usd_m"] for r in rows if r["group"].startswith("Services · ")),
        y["contract_cost_bn"] * 1000,
        "Contract spending",
    )
    # Non-plan FX includes consumer imports and remaining operating expenses.
    other = y["consumer_imports_bn"] + y["operating_imports_bn"] - out["upkeep_fx_bn"]
    export_costs = y["exports_bn"] + y["oil_bn"] - y["net_export_fx_bn"]
    same(total("fx_usd_m") / 1000 + other + export_costs, y["imports_bn"], "Total imports")
    same(
        y["opening_fx_bn"]
        + y["net_export_fx_bn"]
        - other
        - total("own_fx_usd_m") / 1000
        - y["bridge_principal_bn"]
        - y["bridge_interest_bn"],
        y["closing_fx_bn"],
        "Cash after debt service",
    )
    out.update(
        programme_iqd_tn=total("local_iqd_bn") / 1000,
        programme_fx_bn=total("fx_usd_m") / 1000,
        launch_iqd_tn=(y["industrial_order_bn"] - y["industrial_imports_bn"]) * RATE / 1000,
        launch_fx_bn=y["industrial_imports_bn"],
        commissioned_usd_bn=y["industrial_opened_bn"],
        loan_draw_bn=y["bridge_draw_bn"],
        own_fx_bn=total("own_fx_usd_m") / 1000,
        opening_fx_bn=y["opening_fx_bn"],
        net_export_fx_bn=y["net_export_fx_bn"],
        other_domestic_fx_bn=other,
        export_costs_bn=export_costs,
        all_imports_bn=y["imports_bn"],
        principal_bn=y["bridge_principal_bn"],
        interest_bn=y["bridge_interest_bn"],
        closing_fx_bn=y["closing_fx_bn"],
        closing_debt_bn=y["bridge_debt_bn"],
        resident_issue_nominal_iqd_tn=y["issued_bn"] * RATE / 1000,
        resident_monthly_iqd=y["guarantee_bn"] * 1e3 * RATE / (12 * y["residents_m"]),
        machinery_orders_bn=y["source_machines_orders_bn"],
        iraqi_machinery_bn=y["source_machines_bn"],
        machinery_share_pct=100 * y["source_machines_bn"] / y["source_machines_orders_bn"],
        finished_machine_fx_bn=positive(y["source_machines_orders_bn"] - y["source_machines_bn"]),
        machinery_raw_fx_bn=total("raw_fx_usd_m") / 1000,
        machinery_parts_fx_bn=fsum(
            r["parts_fx_usd_m"] for r in rows if r["group"] != "Launch factories"
        )
        / 1000,
        named_services_iqd_tn=(y["contract_cost_bn"] - y["contract_fx_bn"]) * RATE / 1000,
        named_services_fx_bn=y["contract_fx_bn"],
        grid_online_gw=y["grid_online_mw"] / 1000,
        non_crude_exports_bn=y["exports_bn"],
        service_exports_bn=y["service_exports_bn"],
        household_purchases_per_person_usd=y["annual_household_use_per_resident_usd"],
    )
    return out


def build(run, *, policy=None, transfer=0):
    """Reconcile the package calendar to the matching credit and delivery schedule."""
    packages = records("launch.csv")
    if policy is None:
        policy = default_terms()["policy"]
    if transfer:
        columns = [str(y) for y in range(2027, 2032)]
        for item in packages:
            orders = advance_orders([float(item[k]) for k in columns], transfer)
            item.update(zip(columns, orders, strict=True))
    years = {r["year"]: r for r in run["national"] if r["year"] in YEARS}
    if sorted(years) != list(YEARS):
        raise ValueError("Expected 2027–2050")
    launch = launch_orders(years, packages, policy["industry"])
    starts = by_year(launch)
    openings = defaultdict(list)
    for r in launch:
        openings[r["opens"]].append(r)
    catalogue = programme_catalogue()
    lines, annual = [], []
    inputs = {
        k: by_year(run[k])
        for k in (
            "programme_applications",
            "programme_services",
            "programme_monthly",
            "programme_automation",
            "construction",
            "uses",
            "trade",
        )
    }
    if "programme_domestic_bids" in run:
        inputs["programme_domestic_bids"] = by_year(run["programme_domestic_bids"])
    for yr in YEARS:
        rows = annual_lines(
            years[yr],
            {k: group[yr] for k, group in inputs.items()},
            starts[yr],
            packages,
            policy,
            catalogue,
        )
        lines.extend(rows)
        summary = reconcile_year(years[yr], rows, openings[yr], starts[yr])
        for k in ("raw", "advanced"):
            name = "raw" if k == "raw" else "parts"
            same(
                summary["machinery_" + name + "_fx_bn"],
                years[yr]["source_machines_bn"] * policy["sourcing"][k + "_share"],
                "Supplier input split",
            )
        annual.append(summary)
    return annual, lines, launch


def service_register(run):
    """Capacity and unit costs inside the named contracts, never additional procurement."""
    rows = []
    for c in run["programme_services"]:
        local = (c["cost_m"] - c["imports_m"]) * RATE / 1000
        units = c["delivered"]
        rows.append(
            dict(
                year=c["year"],
                family=c["family"],
                activity=c["activity"],
                service=c["title"],
                unit=c["unit"],
                ordered=c["ordered"],
                completed=units,
                waiting=positive(c["ordered"] - units),
                local_iqd_bn=local,
                fx_usd_m=c["imports_m"],
                iqd_per_unit=local * 1e9 / units if units else None,
                usd_per_unit=c["imports_m"] * 1e6 / units if units else None,
                paid_hours=c["paid_h"],
                voluntary_hours=c["voluntary_h"],
                power_gwh=c["power_gwh"],
                water_mm3=c["water_mm3"],
            )
        )
    return rows


def export_register(run, lines):
    """Connect capital budgets to collected sales, foreign inputs and selling fees."""
    capital = {(r["year"], r["project"]): r for r in lines if r["group"].startswith("Export ")}
    products = {p["name"]: p for p in PRODUCTS}
    source = default_terms()["policy"]["sourcing"]
    rows = []
    for t in run["trade"]:
        if t["year"] not in YEARS or not (t["investment_bn"] or t["sold_bn"]):
            continue
        name = t["product"]
        p = products[name]
        paid = capital.get((t["year"], name), {})
        local = t["iraqi_inputs_bn"]
        imported = t["inputs_bn"]
        raw = local * source["raw_share"]
        parts = local * source["advanced_share"]
        same(t["net_bn"], t["sold_bn"] - imported - t["fees_bn"], "Collected export value")
        rows.append(
            dict(
                year=t["year"],
                product=name,
                sector="Manufacturing" if p["factory"] else "Services",
                investment_iqd_bn=paid.get("local_iqd_bn", 0),
                investment_fx_usd_m=paid.get("fx_usd_m", 0),
                iraqi_inputs_iqd_bn=local * RATE,
                raw_fx_usd_m=1000 * raw,
                parts_fx_usd_m=1000 * parts,
                other_input_fx_usd_m=1000 * positive(imported - raw - parts),
                total_input_fx_usd_m=1000 * imported,
                selling_fx_usd_m=1000 * t["fees_bn"],
                sales_usd_m=1000 * t["sold_bn"],
                retained_fx_usd_m=1000 * t["net_bn"],
                offer=p["offer"],
                acceptance=p["proof"],
            )
        )
    booked = by_year(rows)
    for y in run["national"][1:]:
        items = booked[y["year"]]
        same(
            fsum(r["sales_usd_m"] for r in items) / 1000
            + y["legacy_bn"]
            + y["programme_exports_bn"],
            y["exports_bn"],
            "Product sales",
        )
        same(
            fsum(r["investment_iqd_bn"] / RATE + r["investment_fx_usd_m"] / 1000 for r in items),
            y["export_capital_bn"],
            "Product investment",
        )
        same(
            fsum(r["selling_fx_usd_m"] for r in items) / 1000, y["fees_bn"], "Overseas selling fees"
        )
    return rows
