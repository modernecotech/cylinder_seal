"""Proposed uses of existing Iraqi invoices. No additional sales, assets or credit."""

from collections import defaultdict
from math import fsum

from . import YEARS, by_year, money, positive, records, same

SECTORS = ("Industry", "Works", "Services")

FACTORIES = "Factory orders, tooling and upgrades"
NETWORKS = "Transport, power and water"
NETWORK_LINES = {
    ("Grid", ""): "Generation and grid stages",
    ("Construction", "roads"): "Streets and local roads",
    ("Construction", "rail"): "Intercity and freight rail",
    ("Construction", "transit"): "Urban rapid transit",
    ("Construction", "sanitation"): "District utilities and sanitation",
    ("Local programmes", "solar"): "Distributed solar",
    ("Local programmes", "gas"): "Captured gas electricity",
    ("Local programmes", "grid"): "Distribution loss reduction",
    ("Local programmes", "desal"): "Coastal desalination",
    ("Local programmes", "water"): "Leak repair and water reuse",
}


def capital_register(annual, lines):
    """Classify paid capital once, before any regional proposals are carved out."""
    # Construction and local programmes each include some network invoices.
    # Split these by source ID so the cost cannot appear in two national totals.
    buckets = {
        FACTORIES: ("Launch factories", "Supplier tooling", "Factory upgrades"),
        NETWORKS: tuple(NETWORK_LINES.values()),
        "Housing": ("New homes, repairs and upgrades",),
        "Other construction and venues": ("Other construction", "Community facilities"),
        "Domestic supply": ("Domestic expansion", "Shortage response", "Other local programmes"),
        "Automation": ("Automation",),
        "Export goods": ("Export production",),
        "Export services": ("Export services",),
        "Asset renewal": ("Maintenance",),
    }
    invoices = defaultdict(list)
    for r in lines:
        if r["account"] != "Capital":
            continue
        group, ref = r["group"], r["reference"]
        if (group, ref) in NETWORK_LINES:
            component = NETWORK_LINES[group, ref]
        elif group == "Construction":
            component = (
                "New homes, repairs and upgrades"
                if ref in ("homes", "repairs", "upgrades") else "Other construction"
            )
        elif group == "Local programmes":
            component = "Other local programmes"
        else:
            component = group
        invoices[r["year"], component].append(r)

    result = []
    for a in annual:
        year = a["year"]
        rows = []
        for purpose, components in buckets.items():
            for name in components:
                items = invoices.pop((year, name), [])
                rows.append(dict(
                    year=year, purpose=purpose, component=name,
                    cost_usd_bn=fsum(r["cost_usd_m"] for r in items) / 1000,
                    local_iqd_tn=fsum(r["local_iqd_bn"] for r in items) / 1000,
                    fx_usd_bn=fsum(r["fx_usd_m"] for r in items) / 1000,
                    loan_usd_bn=fsum(r["loan_usd_m"] for r in items) / 1000,
                ))
        for field, source in [
            ("local_iqd_tn", "capital_iqd_tn"), ("fx_usd_bn", "capital_fx_bn"),
            ("loan_usd_bn", "loan_draw_bn"),
        ]:
            same(fsum(r[field] for r in rows), a[source], f"National {field} in {year}")
        result.extend(rows)
    if invoices:
        raise ValueError(f"Unclassified capital invoices {list(invoices)}")
    return result


def project_register(lines, proposals=None):
    """One distinct parent per proposal. A year without an invoice offers zero."""
    if proposals is None:
        proposals = records("projects.csv")
    parents = {}
    names = set()
    for p in proposals:
        key = p["group"], p["source"]
        if (
            None in p or not all(p.values()) or p["sector"] not in SECTORS
            or p["project"] in names or key in parents
            or not 0 < float(p["share_pct"]) <= 100
            or not positive(float(p["limit_usd_m"]))
        ):
            raise ValueError(f"Invalid or duplicate project allocation {key}")
        names.add(p["project"])
        parents[key] = p

    invoices = {}
    accounts = {}
    for r in lines:
        key = r["group"], r["project"]
        if key not in parents:
            continue
        if (r["year"], key) in invoices or r["loan_usd_m"]:
            raise ValueError(f"Ambiguous or credit-backed project source {key}")
        invoices[r["year"], key] = r
        accounts[key] = r["account"]
    if not parents or parents.keys() != accounts.keys():
        raise ValueError(f"Missing project sources {parents.keys() - accounts.keys()}")

    rows = []
    for year in YEARS:
        for key, p in parents.items():
            r = invoices.get((year, key), {})
            source = r.get("cost_usd_m", 0)
            cost = min(source * float(p["share_pct"]) / 100, float(p["limit_usd_m"]))
            fraction = cost / source if source else 0
            bills = money(cost, fraction * r.get("fx_usd_m", 0))
            same(bills["local_iqd_bn"], fraction * r.get("local_iqd_bn", 0), "Project IQD")
            rows.append(dict(
                year=year, **p, account=accounts[key], source_usd_m=source,
                **bills, remaining_usd_m=positive(source - cost),
                due_year=r.get("due_year"), metric=r.get("metric", ""),
                quantity=r["quantity"] * fraction if r.get("quantity") is not None else None,
                unit=r.get("unit", ""),
            ))
    return rows


def service_accounts(annual, lines, exports, markets):
    """National service investment, delivered contracts and receipts have different scopes."""
    invoices, trade, sites = map(by_year, (lines, exports, markets))
    rows = []
    for y in annual:
        year = y["year"]
        sales = [r for r in trade[year] if r["sector"] == "Services"]
        capital = fsum(r["cost_usd_m"] for r in invoices[year] if r["group"] == "Export services")
        contracts = fsum(r["cost_usd_m"] for r in invoices[year] if r["basis"] == "Service contract")
        gross = fsum(r["sales_usd_m"] for r in sales)
        same(gross, y["service_exports_bn"] * 1000, "Service export sales")
        rows.append(dict(
            year=year,
            contracts_usd_bn=contracts / 1000,
            household_venue_iqd_bn=fsum(r["household_sales_iqd_bn"] for r in sites[year]),
            service_export_capital_usd_bn=capital / 1000,
            service_sales_usd_bn=gross / 1000,
            service_input_fx_usd_bn=fsum(r["total_input_fx_usd_m"] for r in sales) / 1000,
            selling_fx_usd_bn=fsum(r["selling_fx_usd_m"] for r in sales) / 1000,
            retained_fx_usd_bn=fsum(r["retained_fx_usd_m"] for r in sales) / 1000,
        ))
    return rows
