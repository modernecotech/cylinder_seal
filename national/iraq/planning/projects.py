"""Proposed uses of existing Iraqi invoices. No additional sales, assets or credit."""

from math import fsum

from . import YEARS, by_year, money, positive, records, same

SECTORS = ("Industry", "Works", "Services")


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
