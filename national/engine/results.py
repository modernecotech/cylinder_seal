"""Stable result collections and geographic allocation of settled outcomes."""

from collections import Counter
from math import isclose

from inputs.transition import require


def tables():
    return {
        k: []
        for k in (
            "annual",
            "regions",
            "monthly",
            "transactions",
            "retirements",
            "firms",
            "applications",
            "households",
            "tasks",
        )
    }


def regions(d, year, city, sectors, plan, cost, service, households):
    rows = []
    for r in d.areas:
        name = r["area"]
        part = r["residents"] / d.a["census"]["people"]
        amount = Counter()
        for k, s in sectors.items():
            w = d.weights[k][name]
            for key in (
                "committed_m",
                "jobs",
                "install_jobs",
                "tax",
                "wash",
                "water_saved",
                "desal",
                "process",
                "visit_power",
                "saving",
                "solar",
                "worker",
                "stock_t",
            ):
                amount[key] += w * s[key]
        net = amount["jobs"] + amount["install_jobs"] - part * cost
        rows.append(
            {
                "area": name,
                "vulnerability": r["vulnerability"],
                "account": r["account"],
                "residents_2024": r["residents"],
                "allocation_m": amount["committed_m"],
                "net_jobs": net,
                "service_transfer_m": part * service,
                "regional_own_m": (
                    part * d.p["kri_local_revenue_m"] / d.kri if r["account"] == "KRI" else 0
                ),
                "contract_m": sum(d.weights[k][name] * s["contract"] for k, s in sectors.items()),
                "incremental_tax_m": amount["tax"],
                "water_change_mm3": amount["wash"] - amount["water_saved"] - amount["desal"],
                "load_change_gwh": amount["process"] - amount["saving"] + amount["visit_power"],
                "pv_gwh": amount["solar"],
                "city_cash_m": city["integrated_public_cash_usd"] / 1e6 if name == "Baghdad" else 0,
                "household_change_m": part * households
                + net * d.p["wage_usd_y"] / 1e6
                + amount["worker"],
            }
        )
    require(
        isclose(
            sum(x["allocation_m"] for x in rows),
            plan["capital"] + plan.get("extra_grid", 0),
            abs_tol=1e-6,
        ),
        "geographic investment",
    )
    return rows


def provision(y, months, state, areas, households, flows):
    """Report separate resource shortfalls. Marginal data cannot identify joint access."""

    def total(key):
        return sum(m[key] for m in months)

    for key in (
        "import_orders_m",
        "denied_m",
        "protected_m",
        "digital_exports_m",
        "substitution_m",
        "desal_mm3",
        "brine_mm3",
        "desal_gwh",
        "unserved_gwh",
    ):
        y[key] = total(key)
    y["service_unfunded_m"] = max(0, y["service_target_m"] - y["service_paid_m"])
    y["service_funded"] = min(1, y["service_paid_m"] / y["service_target_m"])
    y["water_fulfilled"] = 1 - y["water_short"] / y["water"]
    y["service_powered"] = (
        sum(min(m["service_paid_m"], m["service_target_m"]) * m["essential_ratio"] for m in months)
        / y["service_target_m"]
    )
    y["joint_access"] = None
    peak = max(months, key=lambda m: m["unserved_gwh"])
    area = min(areas, key=lambda a: a["household_change_m"] / a["residents_2024"])
    group = min((h for h in households if h["people"] > 0),
                key=lambda h: h["income_usd_person"] - h["spending_usd_person"])
    y.update(
        oil_volume=peak["oil_volume"],
        oil_price=peak["oil_price"],
        peak_month=peak["month"],
        peak_short_gwh=peak["unserved_gwh"],
        peak_water_short_mm3=peak["water_short_mm3"],
        gas_gwh=flows["gas"],
        worst_area=area["area"],
        worst_group=group["group"],
        group_margin_usd=group["income_usd_person"] - group["spending_usd_person"],
        area_change_usd=area["household_change_m"] * 1e6 / area["residents_2024"],
        recurring_fx_m=flows["operating_fx"],
        new_net_fx_m=flows["visitor_exports"]
        + flows["digital_exports"]
        + flows["substitution"]
        - flows["operating_fx"]
        - y["fx_capital"],
    )
    state["places"] = y["places"]
    state["pressure"] = dict(
        power=1 - y["reliability"],
        service=1 - y["service_powered"],
        water=1 - y["water_fulfilled"],
        trade=max(0, 1 - y["exports"] / y["import_orders_m"]),
    )
    require(abs(y["import_orders_m"] - y["fx"] - y["denied_m"]) < 1e-6, "import clearing")
