"""Deterministic national comparison. No web calls, random draws or language-model arithmetic."""

import csv
import json
from collections import Counter
from math import isclose, isfinite
from pathlib import Path

import continuity
import drivers
import fiscal
from delivery import deliver, settlement
from finance import accounts
from engine.opening import opening_city, headroom
from industry import invest, locations
from inputs.transition import check, require, validate_inputs
from people import advance, payoffs

HERE = Path(__file__).resolve().parent


def read_json(name):
    return json.loads((HERE / "inputs" / f"{name}.json").read_bytes())


def numeric(value):
    try:
        return float(value)
    except ValueError:
        return value


def table(name):
    with (HERE / "inputs" / f"{name}.csv").open() as f:
        return [{k: numeric(v) for k, v in r.items()} for r in csv.DictReader(f)]


class Data:
    @classmethod
    def independent(cls, order=None, supplier=None):
        return cls(historical=False, order=order, supplier=supplier)

    def __init__(self, *, historical=True, order=None, supplier=None):
        self.historical = historical
        require(not historical or (order is None and supplier is None), "unexpected historical override")
        self.p, self.a, self.t, self.host, self.site, self.sources = map(
            read_json, ("policy", "anchors", "technology", "workload", "site", "sources")
        )
        self.drivers = read_json("drivers")
        self.fiscal_history = fiscal.replay(fiscal.records(), self.a)
        oil = [row["oil_mineral_m_iqd"] for row in self.fiscal_history]
        self.receipt_factor = sum(oil[12:]) / sum(oil[:12])
        require(0 < self.receipt_factor < 1, "expected decline in CBI oil and mineral receipts")
        self.rail = None
        if historical or order is not None:
            self.rail = read_json("rail") if supplier is None else supplier
        self.areas = table("governorates")
        self.climate = table("climate")
        require(
            len({r["governorate"] for r in self.climate}) == len(self.climate) == 19
            and {r["area"] for r in self.climate} == {r["area"] for r in self.areas},
            "climate crosswalk",
        )
        for area in self.areas:
            area["vulnerability"] = max(r["cvi"] for r in self.climate if r["area"] == area["area"])
        self.industries = {r["id"]: r for r in table("industries")}
        self.weights = {k: locations(self, x) for k, x in self.industries.items()}
        if historical:
            rows = table("city") + table("city-tail")
        else:
            rows = opening_city(table("existing-city"), order, self.rail)
        self.city = {x["year"]: x for x in rows}
        require(
            len(rows) == len(self.city) == 25 and set(self.city) == set(range(2027, 2052)),
            "city year error",
        )
        self.weather = read_json("weather")["properties"]["parameter"]["T2M"]
        means = [
            sum(self.weather[f"{y}{m:02}"] for y in range(2023, 2026)) / 3 for m in range(1, 13)
        ]
        degree = [max(1, x - 18) for x in means]
        self.heat = [12 * x / sum(degree) for x in degree]
        self.kri = (
            sum(r["residents"] for r in self.areas if r["account"] == "KRI")
            / self.a["census"]["people"]
        )
        a, h = self.a["imf"], self.a["household"]
        self.fx = a["iqd_per_usd"]
        self.g = {k: v * 1e6 / self.fx for k, v in a["central_iqd_trillion"].items()}
        self.credit = a["bank_claims_other_iqd_bn"] * 1000 / self.fx
        self.income = (
            h["monthly_income_iqd_person"] * 12 / self.fx * self.a["census"]["people"] / 1e6
        )
        self.spending = (
            self.income * h["monthly_spending_iqd_person"] / h["monthly_income_iqd_person"]
        )
        self.private_income = self.income - sum(
            self.g[k] for k in ("salary", "pensions", "transfers")
        )
        self.validate()

    def validate(self):
        p, t = self.p, self.t
        require(p["paths"].keys() <= p["scenarios"].keys(), "unknown scenario path")
        for paths in p["paths"].values():
            drivers.schedule(self, paths)
        validate_inputs(self.sources, p, t, self.host, *([self.rail] if self.rail else []))
        require(
            set(self.sources)
            >= {
                "imf",
                "cbi24",
                "cbi25",
                "cbi_report",
                "household",
                "energy",
                "census",
                "food",
                "water",
                "city",
                "design",
            },
            "missing sources",
        )
        require(0 < t["kri_twh"] <= self.a["energy"]["kri_2024_upper_twh"], "KRI power ceiling")
        require(0 < t["yield"] <= 1 and 0 <= t["grid_loss"] <= 1, "physical factors")
        require(
            all(0 < s[3] <= 1 and s[1] > 0 and s[0] > 0 for s in t["storage"].values()),
            "storage parameters",
        )
        require(
            len({r["area"] for r in self.areas}) == 18
            and sum(r["residents"] for r in self.areas)
            == sum(self.a["census"]["ages"])
            == self.a["census"]["people"]
            and sum(r["rural"] for r in self.areas) == self.a["census"]["rural"],
            "census coverage",
        )
        require(
            0
            <= p["annual_ceiling_m"]
            <= headroom(self),
            "capital ceiling",
        )
        require(
            isclose(sum(p["allocation"].values()), 1)
            and isclose(sum(p["earlier_allocation"].values()), 1)
            and isclose(sum(r[0] for r in p["tasks"].values()), 1),
            "AI shares",
        )
        require(
            0 <= p["contract_limit"] <= 1
            and 0 <= p["commissioning"] <= 1
            and min(p["household_savings_m"], p["bank_inflow_m"], p["bank_opening_m"]) >= 0,
            "invalid funding",
        )
        require(0 <= p["reinvestment"] + p["reserve_share"] <= 1, "retention")
        for name, weights in p["packages"].items():
            require(
                set(weights) <= self.industries.keys()
                and (
                    not weights or isclose(sum(weights.values()), 1) and min(weights.values()) >= 0
                ),
                name + " weights",
            )
        require(
            0 < self.p["training_share"] + self.p["overlap_share"] + self.p["protection_share"] < 1,
            "transition shares",
        )
        require(
            all(
                0 <= r["vulnerability"] <= 1 and r["residents"] >= r["rural"] >= 0
                for r in self.areas
            ),
            "geography",
        )
        for r in self.industries.values():
            require(
                0 <= r["import_share"] <= 1
                and 0 <= r["recovery"] <= 1
                and r["market_m"] >= 0
                and (r["life_y"] > 0 or r["id"] in ("roof", "pet", "hdpe", "battery")),
                r["id"] + " industry inputs",
            )
        if not self.historical:
            require(all(row["municipal_usd"] + row["rail_operations_usd"] <= self.g["services"] * 1e6
                        for row in self.city.values()), "city service commitments exceed budget")
            return
        for year in range(2047, 2052):
            row = self.city[year]
            due = sum(
                r["usd_m"]
                for r in self.rail["renewals_by_operating_year"]
                if r["year"] == year - 2038
            )
            for field, expected in [
                ("rail_renewal_usd", due * 1e6),
                ("rail_train_km", self.rail["annual_train_km"]),
                ("rail_operations_usd", self.rail["annual_operations_usd_m"] * 1e6),
            ]:
                require(isclose(row[field], expected, abs_tol=1e-6), "rail lifecycle mismatch")
        for row in self.city.values():
            construction = row["year"] < 2039
            capital = self.rail["installed_planning_usd_m"] * 1e6 / 12 if construction else 0
            grid = 0 if construction else self.rail["annual_grid_gwh"]
            require(
                isclose(row["rail_capital_usd"], capital, rel_tol=0, abs_tol=0.01)
                and isclose(row["rail_annual_grid_gwh"], grid, rel_tol=0, abs_tol=1e-6),
                "Baghdad rail schedule differs from full costed network",
            )
            require(
                row["metropolitan_option"] == "metro_12y" and row["district_option"] == "current",
                "wrong Baghdad case",
            )
            require(
                abs(
                    row["source_public_cash_usd"]
                    - row["removed_district_environmental_cash_usd"]
                    + row["replacement_district_public_cash_usd"]
                    - row["integrated_public_cash_usd"]
                )
                < 0.01,
                "city overlap",
            )


def initial(d):
    debt = d.a["imf"]["debt_bn"] * 1000
    h = d.a["household"]
    ages = d.a["census"]["ages"]
    work = sum(ages[1:]) * h["participation"] * (1 - h["unemployment"])
    return {
        "fund": Counter(),
        "reserves": Counter(),
        "damage": Counter(),
        "operating": Counter(),
        "performance": {},
        "consumption_ratio": 1,
        "equipment": {},
        "receivable": 0,
        "access": 1,
        "wage_cover": 1,
        "supplier": 1,
        "hh_savings": d.p["household_savings_m"],
        "bank_cash": d.p["bank_opening_m"],
        "assets": [],
        "training": [],
        "loans": 0,
        "fx": d.a["imf"]["reserves_bn"] * 1000,
        "debt": debt,
        "rate": d.g["interest"] / debt,
        "arrears": 0,
        "external_gap": 0,
        "buffer": d.p["cash_buffer_m"],
        "users": 0,
        "employment": work,
        "employment0": work,
        "ages": ages,
        "stock": 0,
        "project_jobs": 0,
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
                "regional_own_m": part * d.p["kri_local_revenue_m"] / d.kri
                if r["account"] == "KRI"
                else 0,
                "contract_m": sum(d.weights[k][name] * s["contract"] for k, s in sectors.items()),
                "incremental_tax_m": amount["tax"],
                "water_change_mm3": amount["wash"] - amount["water_saved"],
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


def simulate(d, package, scenario, override=None, *, paths=None, windows=None, portfolio=None):
    if portfolio is not None:
        require(package == "reference" and "choice" in d.p and not d.p["choice"]["chain_scale"],
                "commercial portfolio requires reference settlement")
        portfolio.validate(d)
    base = d
    require(paths is None or isinstance(paths, dict), "paths must be an object")
    curves = d.p["paths"].get(scenario, {}) | (paths if paths is not None else {})
    calendar = drivers.schedule(d, curves)
    for key, (start, end, level) in (windows or {}).items():
        require(type(start) is int and type(end) is int and start <= end, "invalid window")
        drivers.schedule(d, {key: [[y, level] for y in sorted({start, end})]})
        for y in range(start, end + 1):
            calendar[y][key] = level
    growth = 1
    p, a, t = d.p, d.a, d.t
    options = p["defaults"] | p["scenarios"][scenario] | (override or {})
    require(options.keys() == p["defaults"].keys(), "unknown option")
    fractions = ("ai", "worker_share", "dividend_share", "loss")
    nonnegative = ("oil", "birth", "visitors", "inflow", "performance")
    require(
        all(
            type(options[k]) in (int, float) and isfinite(options[k])
            for k in fractions + nonnegative + ("migration", "cost")
        )
        and all(0 <= options[k] <= 1 for k in fractions)
        and all(options[k] >= 0 for k in nonnegative)
        and all(
            isinstance(options[k], bool)
            for k in ("funded", "timing", "receipt_test", "renewal_first", "earlier_ai")
        )
        and options["cost"] > 0,
        "invalid scenario",
    )
    if "continuity" in p:
        continuity.validate(p["continuity"], d.industries, t["charge_usd_kwh"])
    state = initial(d)
    h = a["household"]
    output = {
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
    if "wallets" in p:
        from engine.wallets import Wallets

        output["wallets"] = []
        state["wallets"] = Wallets(d, output["wallets"])
    if "choice" in p:
        from engine.capital import Enterprise
        from engine.infrastructure import Infrastructure
        from engine.link import distribute, settle_projects

        rule = p["choice"]
        state["enterprise"] = Enterprise(rule)
        state["infra"] = Infrastructure(rule)
        if rule["opening_reserves_m"] is not None:
            state["fx"] = rule["opening_reserves_m"]
        if rule["chain_scale"]:
            from engine.chain import Chain

            state["chain"] = Chain(rule)
            output["chain"] = []
        output["funding"] = []
    for age in range(p["years"]):
        year = age + p["start"]

        def save(name, row, year=year):
            output[name].append(dict(package=package, scenario=scenario, year=year, **row))

        city = d.city[year]
        case = options.copy()
        shock = p["shock_start"] <= year <= p["shock_end"]
        if not shock:
            case.update(oil=1, inflow=1, visitors=1)
        d = drivers.apply(base, case, calendar[year])
        p, t = d.p, d.t
        ext = p["extensions"]
        if "grid_growth" in curves or "grid_growth" in (windows or {}):
            if age:
                growth *= 1 + t["grid_growth"]
        else:
            growth = (1 + t["grid_growth"]) ** age
        case["supply_factor"] = growth * ext["generation"]
        case["year"] = year
        # Scale public remittances separately from national crude sales. Apply once to the level.
        case["remittance"] = d.receipt_factor if shock and case["receipt_test"] else 1
        ages = state["ages"]
        if age:
            ages, demo = advance(ages, case)
            state["ages"] = ages
        else:
            demo = {"births": 0, "deaths": 0, "migration": 0, "population_residual": 0}
        people = sum(ages)
        pop = people / a["census"]["people"]
        workforce = sum(ages[1:]) * h["participation"]
        base_jobs = min(workforce, state["employment0"] * 1.013**age)
        settlement(d, state, case)
        if state["external_gap"] > 0:
            case["ai"] = 0
        for k in ("renewed", "retiring", "public_renewal"):
            state[k] = Counter()
        state["prior_payments"] = state["operating"]["payments"]
        state["prior_finance"] = state["operating"]["finance"]
        state["maturing"] = sum(
            v["cost"] * p["credit_fraction"]
            for v in state["assets"]
            if v["expiry"] == year
            and not (v["id"] == "workshop" and p["choice"]["working_cash_m"] is not None)
        )
        if "choice" in p:
            state["new_replacement"] = Counter()
        bids, plan = invest(d, state, case, package, year, city)
        if portfolio is not None:
            plan["portfolio"] = portfolio
        for row in bids:
            save("applications", row)
        case["settled"] = (
            state["arrears"] < 1e-6
            and state["external_gap"] < 1e-6
            and case["oil"] >= 1
            and case["remittance"] == 1
        )
        sectors, f, tasks, ai, physics, retired = deliver(
            d, state, case, plan, year, pop, age, city, base_jobs
        )

        def delivered(k, sectors=sectors):
            return sectors.get(k, {}).get("delivered", 0)

        if "choice" in p:
            enterprise = state["enterprise"]
            share = case["worker_share"]
            trace = "worker_share" in curves or "worker_share" in (windows or {})
            finance = enterprise.settle(
                d, sectors, f, plan, state, share if trace or share else None
            )
            settle_projects(state, year, plan, finance)
            for seller in plan.get("chain", {}).get("firms", ()):
                save("chain", seller)
            save("funding", finance)
            plan["wage_premium"] = (
                finance["service_jobs"] * (enterprise.wage - 1) * p["wage_usd_y"] / 1e6
            )
        state["handled"] = delivered("freight")
        care = delivered("care")
        participants = min(
            care * ext["care_uptake"], ages[1] * ext["female_share"] * ext["paid_care_pp"] / 100
        )
        workforce += participants
        milk = delivered("dairy") * ext["milk_loss_avoided"]
        sorted_t = delivered("aggregate")
        road_t = sorted_t * ext["qualified_share"] * ext["crusher_yield"]
        require(
            road_t <= min(ext["road_buyer_t"], sorted_t) + 1e-6
            and sorted_t <= ext["debris_t"] + 1e-6,
            "debris or road demand exceeded",
        )
        for r in tasks:
            save("tasks", r)
        for r in retired:
            save("retirements", r)
        crop = sum(r["crop_ratio"] for r in physics) / 12
        essential = sum(r["essential_ratio"] for r in physics) / 12
        # Installed suppliers and existing employers lose shifts after a cash or power interruption.
        supplier_loss = (1 - state["supplier"]) * p["legacy_jobs_m"] * d.g["investment"]
        outage_jobs = min(
            base_jobs * 0.08,
            0.40 * max(0, d.private_income + d.income * (pop - 1)) * 1e6 / p["wage_usd_y"],
        ) * (1 - essential)
        case["care_places"] = (
            int(plan["protection"] * 0.2 * 1e6 / p["care_grant_usd"]) if case["funded"] else 0
        )
        for k, s in sectors.items():
            # A retiring operator may have no live capacity.
            for field in (
                "capital_stock_m",
                "commission",
                "capacity",
                "committed_m",
                "capital_fx",
                "install_jobs",
                "replacements",
                "stock_t",
                "installed",
                "maintenance_due",
            ):
                s.setdefault(field, 0)
            save("firms", dict(id=k, **s))
        displaced = (p["annual_ceiling_m"] - plan["legacy"]) * p["legacy_jobs_m"]
        displaced += supplier_loss + outage_jobs
        project_jobs = f["jobs"] + plan["build_jobs"]
        if "service_rule" in p:
            from engine.public_services import authorise

            service = authorise(d, state, case, city, pop, plan, f, essential)
            displaced += service["lost_build_jobs"]
            project_jobs += service["service_jobs"]
        projects = plan.get("projects", {})
        displaced += projects.get("displaced", 0)
        job_delta = project_jobs - displaced - ai["displacement"]
        jobs = base_jobs + job_delta
        require(0 <= jobs <= workforce, "workforce exhausted")
        # Only consumption previously paid for can reduce a bill. Public cash relief is zero.
        cost_per = (
            t["generator_share"] * t["generator_usd_kwh"]
            + (1 - t["generator_share"]) * t["grid_usd_kwh"]
        )
        energy_relief = (f["saving"] + f["discharge"]) * cost_per * 0.58
        food_relief = (f["food_saved_t"] * 190 + milk * ext["milk_usd_t"]) / 1e6
        # Explicit order keeps output hashes stable across hash seeds.
        user_fees = (
            sum(
                sectors[k]["fee"]
                for k in sorted(sectors)
                if k in ("roof", "pet", "hdpe", "battery", "water", "crops", "dates", "dairy")
            )
            * 0.26
        )
        user_fees += sectors.get("care", {}).get("fee", 0)
        relief = energy_relief + food_relief - user_fees + ai["prices"] * p["wage_usd_y"] / 1e6
        changes = (job_delta + ai["wages"]) * p["wage_usd_y"] / 1e6 + plan["protection"]
        changes += plan.get("wage_premium", 0) + projects.get("compensation", 0)
        changes -= projects.get("shorter_pay", 0)
        household = payoffs(d, case, people, ages[0], changes, relief, f["worker"], f["citizen"])
        returns = plan.get("projects", {}).get("dividend", 0)
        if portfolio is not None:
            portfolio.households(d, people, household)
        for r in household:
            save("households", r)
        if "wallets" in state:
            state["wallets"].prepare(d, year, output["households"][-len(household) :], pop)
            if projects.get("subscription"):
                state["wallets"].subscribe(projects["subscription"], projects.get("resident_seed", 0))
                state["hh_savings"] -= projects["subscription"]
        previous = state["employment"]
        exits = previous * 0.025 + max(0, previous * 0.975 - jobs)
        entrants = jobs - previous + exits
        switches = min(previous - exits, project_jobs, displaced)
        state["employment"] = jobs
        records = []
        for month, res in enumerate(physics, 1):
            loss = (1 - res["crop_ratio"]) * a["food"]["cereal_2024_t"] / 12
            money, entries = accounts(
                d, state, case, city, plan, f, ai, pop, job_delta, relief, month, loss
            )
            for label, (source, to, v) in entries.items():
                save(
                    "transactions",
                    {"month": month, "item": label, "payer": source, "recipient": to, "usd_m": v},
                )
            old = state["stock"]
            state["stock"] += (plan["products"] - plan["retired"]) / 12
            inputs = (plan["feed"] + city["citywide_collected_t"]) / 12
            recovered = (plan["recovered"] + city["citywide_recovered_output_t"]) / 12
            waste = (
                plan["feed"]
                - plan["products"]
                + plan["retired"]
                - plan["recovered"]
                + city["citywide_disposed_t"]
                + city["process_loss_t"]
            ) / 12
            first = month == 1
            amounts = {
                k + "_m": plan[k] / 12
                for k in ("capital", "legacy", "protection", "training", "overlap", "contract")
            }
            row = dict(
                **res,
                **money,
                **amounts,
                month=month,
                ceiling_m=p["annual_ceiling_m"] / 12,
                inputs_t=inputs,
                substituted_t=plan["substitute"] / 12,
                products_t=plan["products"] / 12,
                retired_t=plan["retired"] / 12,
                recovered_t=recovered,
                residual_waste_t=waste,
                stocks_t=state["stock"],
                employment=jobs,
                entrants=entrants * first,
                exits=exits * first,
                switches=switches * first,
                materials_residual=old + inputs - recovered - waste - state["stock"],
                workers_residual=(previous + entrants - exits - jobs) * first,
                population_residual=demo["population_residual"] * first,
                budget_residual=p["annual_ceiling_m"] / 12 - sum(amounts.values()),
            )
            check(dict(year=year, **row))
            save("monthly", row)
            records.append(row)

        def total(k, records=records):
            return sum(m[k] for m in records)

        require(
            abs(total("contract_paid_m") - f["contract"]) < 1e-6
            and abs(state["receivable"]) < 1e-6,
            "unsettled contracts",
        )
        require(abs(f["stock_t"] - state["stock"]) < 1e-5, "vintage stock")
        areas = regions(
            d,
            year,
            city,
            sectors,
            plan,
            displaced
            + ai["displacement"]
            - (service["service_jobs"] if "service_rule" in p else 0),
            total("services_m"),
            changes + relief + f["citizen"] - job_delta * p["wage_usd_y"] / 1e6,
        )
        if "choice" in p:
            distribute(areas, d, plan)
        if projects.get("integrated"):
            portfolio.regions(d, areas)
        for r in areas:
            r["service_usd_person"] = (
                (r["service_transfer_m"] + r["regional_own_m"]) * 1e6 / (r["residents_2024"] * pop)
            )
            save("regions", r)
        access = min(
            h["water_connection"] + f["leaks"] / max(1, total("water_need_mm3")),
            h["grid_connection"],
            1,
        ) * (1 - total("water_short_mm3") / total("water_need_mm3"))
        if "service_rule" in p:
            require(
                abs(total("extra_paid_m") - service["funded_extra_m"]) < 1e-6,
                "unfunded service jobs",
            )
            access *= min(pop, total("service_paid_m") / d.g["services"])
        else:
            access *= 1 - total("service_gap_m") / d.g["services"]
        access *= essential * min(1, 1 / pop)
        state["consumption_ratio"] = total("actual_purchases_m") / max(1, d.spending * pop - relief)
        for row in output["households"][-len(household) :]:
            row["actual_usd_person"] = row["spending_usd_person"] * state["consumption_ratio"]
            row["unmet_usd_person"] = row["spending_usd_person"] - row["actual_usd_person"]
        if "wallets" in state:
            state["wallets"].finish()
        state["access"] = access
        state["supplier"] = max(0, 1 - total("delayed_m") / d.g["investment"])
        protection = plan["protection"] + projects.get("compensation", 0)
        state["wage_cover"] = (
            min(1, (project_jobs + protection * 1e6 / p["wage_usd_y"]) / max(1, displaced))
            if displaced
            else 1
        )
        returns -= projects.get("levy", 0)
        income = (d.income * pop + changes + f["worker"] + f["citizen"] + returns) * 1e6 / people
        summary = dict(
            workforce=workforce,
            paid_care_places=care,
            additional_participants=participants,
            milk_chilled_t=delivered("dairy"),
            milk_saved_t=milk,
            sorted_debris_t=sorted_t,
            road_base_t=road_t,
            rejects_t=sorted_t - road_t,
            freight_handled_t=state["handled"],
            population=people,
            children=ages[0],
            working_age=ages[1],
            older=ages[2],
            **demo,
            income=income,
            household_gap=total("household_gap_m"),
            survey_gap=total("unmet_survey_m"),
            savings_draw=total("savings_draw_m"),
            actual_spending=total("actual_purchases_m"),
            bank_cash=state["bank_cash"],
            bank_loss=total("bank_loss_m"),
            contract=f["contract"],
            held=f["held"],
            operating_reserve=sum(state["reserves"].values()),
            draw=f["draw"],
            fund=sum(state["fund"].values()),
            renewal=f["renewal_paid"],
            public_renewal=f["public_renewal"],
            renewal_due=f["renewal_due"],
            lapsed=f["lapsed"],
            maintenance_deferred=f["deferred_upkeep"],
            unprovided=f["unprovided"],
            substitute=plan["substitute"],
            essential=essential,
            care_places=case["care_places"],
            supplier_loss=supplier_loss,
            wage_cover=state["wage_cover"],
            outage_jobs=outage_jobs,
            nonfarm_sales=sum(
                s["fee"] for k, s in sectors.items() if k not in ("crops", "dates", "battery")
            ),
            ai_quality=ai["quality"],
            ai_renewal=ai["renewal"],
            ai_reserve=ai["equipment_cash"],
            service_gap=total("service_gap_m"),
            employment=jobs,
            unemployment=1 - jobs / workforce,
            access=access,
            financing=total("financing_m"),
            fx=total("imports_m"),
            exports=total("exports_m"),
            water=total("water_need_mm3"),
            water_short=total("water_short_mm3"),
            stress=sum(r["water_stress"] for r in records) / 12,
            load=total("load_gwh"),
            reliability=total("served_gwh") / total("load_gwh"),
            va=total("goods_and_services_va_m"),
            debt=state["debt"],
            reserves=state["fx"],
            arrears=state["arrears"],
            external_gap=state["external_gap"],
            revenue=total("revenue_m"),
            existing=total("obligations_m"),
            ceiling=p["annual_ceiling_m"],
            committed=plan["capital"],
            legacy=plan["legacy"],
            training=plan["training"],
            overlap=plan["overlap"],
            protection=plan["protection"],
            fx_capital=plan["imports"],
            bill_relief=relief,
            per_person=relief * 1e6 / people,
            energy_relief=energy_relief,
            food_relief=food_relief,
            fees=user_fees,
            worker=f["worker"],
            dividend=f["citizen"],
            net_jobs=job_delta,
            displaced=displaced,
            entrants=entrants,
            exits=exits,
            switches=switches,
            unsubsidised=f["unsubsidised"],
            operating_gap=f["operating_gap"],
            ai_users=ai["users"],
            ai_cost=ai["cost"],
            ai_power=ai["gwh"],
            ai_displaced=ai["displacement"],
            ai_output=ai["output"],
            ai_wages=ai["wages"],
            ai_prices=ai["prices"],
            ai_profit=ai["profits"],
            ai_shorter=ai["shorter"],
            apprentices=plan["apprentices"],
            places=f["places"],
            visitor_nights=f["visitor_nights"],
            cultural_visits=f["cultural_visits"],
            food_saved=f["food_saved_t"],
            farm_water=total("farm_mm3"),
            usable_hours_m2=f["comfort"],
            pet=plan["pet_t"],
            hdpe=plan["hdpe_t"],
            discharge=total("discharge_gwh"),
            rail=city["rail_capital_usd"] / 1e6,
            solar=total("solar_gwh"),
            host=city["city_records_host_cost_usd"],
            city=city["integrated_public_cash_usd"] / 1e6,
            kcal_per_m3=(a["food"]["cereal_2024_t"] * crop + f["food_saved_t"])
            * 3.3
            / max(1, total("farm_mm3")),
            visitor_local_m=sum(
                v["fee"] - v["upkeep"] - v["commission"] - v["wages"]
                for k, v in sectors.items()
                if k == "tourism"
            ),
            visitor_turned_away=f["denied_visits"],
            peak_nights=f["peak_visits"],
            income_at_risk_m=displaced * p["wage_usd_y"] / 1e6,
            crop_receipts_usd_m3=sum(
                s["fee"] for k, s in sectors.items() if k in ("dates", "crops")
            )
            / max(1, total("farm_mm3")),
            ai_net_profit=ai["profits"] * p["wage_usd_y"] / 1e6 - ai["cost"],
            ai_training=ai["training"],
            forgone_junior=sum(r["lost_entry_roles"] for r in tasks),
            price_relief=ai["prices"] * p["wage_usd_y"] / 1e6,
        )
        if "service_rule" in p:
            summary.update(
                service,
                service_paid_m=total("service_paid_m"),
                service_target_m=total("service_target_m"),
                service_order_m=total("service_order_m"),
                cancelled_m=total("cancelled_m"),
            )
        if "choice" in p:
            enterprise.reliability = summary["reliability"]
            enterprise.income = income / (d.income * 1e6 / d.a["census"]["people"])
            if not p["choice"]["survey_feedback"]:
                state["consumption_ratio"] = 1
            summary.update(
                private_m=plan["enterprise"],
                additional_grid_m=plan["extra_grid"],
                grid_debt_m=finance["infra_closing_m"],
                public_debt_total_m=summary["debt"] + finance["infra_closing_m"],
                chain_jobs=finance.get("chain_jobs", 0),
                shade_active_m2=finance.get("chain_active_m2", 0),
                workshop_sales_m=finance["sales_m"],
                programme_tax_m=f["tax"],
                workshop_wage_premium_m=plan["wage_premium"],
                workshop_jobs=finance["service_jobs"],
                project_overdue_m=enterprise.overdue,
                survey_difference_m=summary["household_gap"],
            )
        if projects.get("integrated"):
            summary["development"] = portfolio.outcomes(summary, household, state)
        save("annual", summary)
    if portfolio is not None:
        output["projects"] = portfolio.history
    if "choice" in p:
        output["grid_runoff"] = state["infra"].runoff()
    return output
