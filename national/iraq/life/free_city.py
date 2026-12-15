"""Foreign-funded new construction and sales to overseas customers, in 2024 USD millions."""

from math import fsum
from inputs.transition import require
from .catalogue import check
from .productivity import dispatch

FLOWS = """storage airport homes premises equity build_imports builders visitors business exports
service_imports produce services upkeep returns suppliers payroll value net_fx""".split()


def validate(t):
    if t is None:
        return
    fields = """start airport_m airport_months homes firms home_usd premises_usd sales_years
    build_import_share service_import_share local_variable_share produce_share payroll_share
    arrivals_per_firm seats_per_year visitor_usd overseas_usd_per_firm upkeep_m_year
    gwh_per_local_m mm3_per_local_m storage_mm3 storage_cost_m""".split()
    require(isinstance(t, dict) and set(t) == set(fields), "invalid free city terms")
    for k in fields:
        check(t[k], k, 0, 1 if k.endswith("_share") else float("inf"))
    check(t["start"], "start", 2027, 2050, integer=True)
    for k in ("airport_months", "sales_years"):
        check(t[k], k, 1, integer=True)
    for k in (
        "airport_m",
        "premises_usd",
        "home_usd",
        "payroll_share",
        "gwh_per_local_m",
        "mm3_per_local_m",
    ):
        require(t[k] > 0, "free city needs positive " + k)
    require(bool(t["storage_mm3"]) == bool(t["storage_cost_m"]), "unfunded water storage")
    require(t["build_import_share"] < 1, "city requires local builders")
    require(
        0 < t["local_variable_share"] < 1 - t["service_import_share"], "invalid operating margin"
    )


class City:
    def __init__(self, terms):
        self.t = terms
        self.airport = self.sites = self.homes = 0
        self.store_cost = self.stored = 0
        self.open = False

    def settle(self, book, month, physics, idle, earned, pay, r):
        """Use spare staffed supply after household, public and investment orders."""
        t = self.t
        year = book.case["year"]
        if month == 1:
            self.open = self.airport >= t["airport_m"] - 1e-8
            self.active = self.sites
        i = month - 1
        production = book.production
        # Preserve utility inputs committed to operating the grid and machines.
        # Only otherwise curtailed electricity and unused abstraction can be booked.
        power = min(physics["curtailed_gwh"], production.gwh[i])
        committed = production.ops["mm3"] + production.supply["mm3"]
        water = production.water[i] * max(0, 1 - committed / max(1e-12, fsum(production.water)))
        capacity = t["storage_mm3"] if self.store_cost >= t["storage_cost_m"] - 1e-8 else 0
        opening = self.stored
        room = max(
            0,
            min(
                idle,
                earned / t["payroll_share"],
                power / t["gwh_per_local_m"],
                (water + opening) / t["mm3_per_local_m"],
            ),
        )
        if book.strict or year < t["start"]:
            room = 0

        # Customer fees must cover variable bills and the airport's operating
        # contract. If not, suspend service. There is no Treasury guarantee.
        visitors = min(t["seats_per_year"], self.active * t["arrivals_per_firm"])
        travel = visitors * t["visitor_usd"] / 12e6
        business = self.active * t["overseas_usd_per_firm"] / 12e6
        fixed = t["upkeep_m_year"] / 12
        demand = (travel + business) * book.collection if self.open else 0
        exports = min(demand, max(0, room - fixed) / t["local_variable_share"])
        variable = exports * t["local_variable_share"]
        inputs = exports * t["service_import_share"]
        profit = exports - variable - inputs - fixed
        suspended = self.open and (profit < 0 or not exports)
        if not self.open or suspended:
            exports = variable = inputs = fixed = profit = 0
        produce = variable * t["produce_share"]
        travel = exports * travel / (travel + business) if travel + business else 0

        # Foreign investors pay in against accepted progress invoices only.
        # Slow the whole construction package together if resources are short.
        airport = min(t["airport_m"] / t["airport_months"], max(0, t["airport_m"] - self.airport))
        selling = 0 <= year - t["start"] < t["sales_years"]
        homes = t["homes"] * t["home_usd"] / 12e6 if selling else 0
        premises = t["firms"] * t["premises_usd"] / 12e6 if selling else 0
        storage = max(0, t["storage_cost_m"] - self.store_cost)
        requested = airport + homes + premises + storage
        local = 1 - t["build_import_share"]
        fraction = min(1, max(0, room - variable - fixed) / (requested * local)) if requested else 0
        equity = requested * fraction
        builders = equity * local
        suppliers = builders + variable + fixed
        self.store_cost += storage * fraction
        self.airport += airport * fraction
        self.sites += premises * fraction * 1e6 / t["premises_usd"]
        self.homes += homes * fraction * 1e6 / t["home_usd"]

        gwh, mm3 = suppliers * t["gwh_per_local_m"], suppliers * t["mm3_per_local_m"]
        dispatch(physics, gwh)
        production.gwh[i] -= gwh
        # The national balance measures water leaving the network. The
        # operator separately reconciles its tank, including actual consumption.
        withdrawal = min(water, mm3 + capacity - opening)
        self.stored = max(0, opening + withdrawal - mm3)
        production.water[i] -= withdrawal
        physics["withdrawn_mm3"] += withdrawal
        physics["consumed_mm3"] += withdrawal
        physics["water_need_mm3"] += withdrawal
        physics["spill_mm3"] -= withdrawal

        pay("city equity", "external", "city", equity)
        pay("city customers", "external", "city", exports)
        pay("city imported equipment", "city", "external", equity - builders)
        pay("city imported supplies", "city", "external", inputs)
        pay("city remittances", "city", "external", profit)
        pay("city construction", "city", "firms", builders)
        pay("city produce", "city", "firms", produce)
        pay("city services", "city", "firms", variable - produce)
        pay("city upkeep", "city", "firms", fixed)
        r.update(
            city_storage_m=storage * fraction,
            city_withdrawal_mm3=withdrawal,
            city_stored_mm3=self.stored,
            city_open=int(self.open),
            city_suspended=int(suspended),
            city_sites=self.sites,
            city_active=self.active if self.open else 0,
            city_units=self.homes,
            city_airport_m=airport * fraction,
            city_homes_m=homes * fraction,
            city_premises_m=premises * fraction,
            city_equity_m=equity,
            city_build_imports_m=equity - builders,
            city_builders_m=builders,
            city_visitors_m=travel,
            city_business_m=exports - travel,
            city_exports_m=exports,
            city_service_imports_m=inputs,
            city_produce_m=produce,
            city_services_m=variable - produce,
            city_upkeep_m=fixed,
            city_returns_m=profit,
            city_suppliers_m=suppliers,
            city_payroll_m=suppliers * t["payroll_share"],
            city_value_m=builders + exports - inputs,
            city_net_fx_m=equity + exports - (equity - builders) - inputs - profit,
            city_gwh=gwh,
            city_mm3=mm3,
        )


def annual(months):
    return {
        "city_" + k + "_bn": fsum(m["city_" + k + "_m"] for m, _ in months) / 1000 for k in FLOWS
    }
