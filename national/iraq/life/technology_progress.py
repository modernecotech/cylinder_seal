"""Dated technology offers and the performance of paid, surviving installations."""

from collections import Counter
from math import fsum, log2
from engine.technology import tasks
from inputs.transition import require
from .catalogue import check


def transition():
    """Timing sensitivities for the repository's engineering profiles, not forecasts."""
    return dict(
        ai={"2027": "modest", "2031": "extensive", "2038": "near"},
        robotics={"2027": "modest", "2035": "extensive", "2047": "near"},
        procurement="managed",
        learning=0.1,
        routine_upgrade=0,
    )


def validate(rule):
    require(isinstance(rule, dict) and rule.keys() == transition().keys(), "technology path fields")
    require(
        rule["procurement"] in ("managed", "assembly", "import_systems", "import_all"),
        "machinery procurement",
    )
    require(check(rule["learning"], "support learning", 0, 1) < 1, "positive support effort")
    check(rule["routine_upgrade"], "additional routine scope", 0, 1)
    for family in ("ai", "robotics"):
        path = rule[family]
        require(isinstance(path, dict) and "2027" in path, "missing opening technology offer")
        for year, name in path.items():
            require(
                year in {str(i) for i in range(2027, 2051)}
                and isinstance(name, str)
                and name in tasks.DATA["profiles"],
                "technology milestone",
            )


def family(task):
    return "robotics" if tasks.TASKS[task]["drive_kwh"] else "ai"


def offers(rule, year):
    """Interpolate engineering specifications, never expenditure or realised savings."""
    result = {}
    for group in ("ai", "robotics"):
        path = rule[group]
        years = sorted(map(int, path))
        start = max(i for i in years if i <= year)
        end = next((i for i in years if i > year), start)
        share = (year - start) / (end - start) if end != start else 0
        left = tasks.profile(path[str(start)])
        right = tasks.profile(path[str(end)])
        for k, spec in left.items():
            if family(k) == group:
                result[k] = spec | {
                    f: spec[f] + share * (right[k][f] - spec[f])
                    for f in (
                        "potential",
                        "adoption",
                        "capital_factor",
                        "energy_factor",
                        "quality_factor",
                    )
                }
    return result


class Progress:
    """Match new bids to the existing engine's task stock by commissioning year."""

    def __init__(self, rule):
        self.rule = rule
        self.experience = Counter()
        self.reference = {}
        self.terms = {}

    def open(self, year, fleet, world, trials=None):
        # LocalFleet.open applies tendering, service rights and support costs
        # *after* this year's global offers have been priced.
        fleet.base = offers(self.rule, year)
        self.terms[year] = {}
        for k, p in fleet.base.items():
            if trials and family(k) in trials.groups:
                p["tested_hours"], p["tested_net_share"] = trials.offer(k, year)
            self.terms[year][k] = p | dict(
                hardware_factor=p["capital_factor"] * (world["robots"] if family(k) == "robotics" else 1)
            )

    def configure(self, year, config, stock):
        self.records = {}
        for k, p in config.items():
            # An order placed in t first operates in t+1, through t+life.
            lots = [
                (self.terms[last - p["life"]][k], standard, alt)
                for last, standard, alt in stock[k]
                if last >= year
            ]

            def average(field, penalty=1):
                weight = fsum(s + penalty * a for _, s, a in lots)
                if not weight:
                    return self.terms[year][k][field]
                return fsum(t[field] * (s + penalty * a) for t, s, a in lots) / weight

            if "tested_hours" in p:
                p["operating_net_share"] = average("tested_net_share")
            practice = self.experience[k]
            reference = self.reference.get(k, 0)
            effort = (1 + practice / reference) ** log2(1 - self.rule["learning"]) if reference else 1
            # Learning reduces only support on the independently managed portion.
            imported = self.terms[year][k]["support"] * (1 - p["managed"])
            support = imported + (p["support"] - imported) * effort
            running = dict(
                potential=average("potential"),
                quality_factor=average("quality_factor"),
                energy_factor=average("energy_factor"),
                it_factor=average("energy_factor", p["alternative_energy"]),
                stock_capital=average("hardware_factor", p["alternative_cost"]),
            )
            self.records[k] = dict(
                family=family(k),
                bid_potential=p["potential"],
                bid_capital_factor=self.terms[year][k]["hardware_factor"],
                bid_energy_factor=p["energy_factor"],
                bid_quality_factor=p["quality_factor"],
                bid_adoption=p["adoption"],
                opening_local_experience_h=practice,
                local_support_factor=effort,
                support_hours_per_unit=support,
                **{"running_" + name: v for name, v in running.items()},
            )
            p.update(order_potential=p["potential"], support=support, **running)

    def close(self, lines, local_share, sourcing, control):
        for line in lines:
            k = line["task"]
            line.update(self.records[k])
            gross = line["equipment_fx_m"]
            made = gross * local_share
            parts = made * (sourcing["raw_share"] + sourcing["advanced_share"])
            line.update(
                local_invoice_m=made,
                controlled_invoice_m=control * gross,
                finished_import_m=gross - made,
                parts_import_m=parts,
                system_fx_m=gross - made + parts,
                system_local_m=line["capital_m"] - gross + made - parts,
            )
            # Normalize against the first nonzero year's task workload. Only
            # accepted local orders enter experience for subsequent years.
            if line["gross_h"]:
                self.reference.setdefault(k, line["gross_h"])
            self.experience[k] += line["managed_order_h"]


def verify(policy, years, records, months):
    """Rebuild the operating mix from the actual prior invoices, independent of fleet state."""
    from iraq.audit import equal

    from .productivity import terms

    path = policy.technology_progress
    _, worlds, _ = terms()
    world = worlds["defaults"]
    events = worlds["events"][policy.technology_path]
    local = policy.local_technology
    components = policy.sourcing["raw_share"] + policy.sourcing["advanced_share"]
    history = {k: [] for k in tasks.TASKS}
    foreign = path["procurement"] == "import_systems"
    require(len(records) == len(tasks.TASKS) * len(years), "incomplete technology ledger")
    require(len(months) == 12 * len(years), "incomplete technology invoices")
    for j, y in enumerate(years):
        year = y["year"]
        bids = offers(path, year)
        lines = records[j * len(bids) : (j + 1) * len(bids)]
        world = world | events.get(str(year), {})
        require({v["task"] for v in lines} == bids.keys(), "missing or repeated task")
        for r in lines:
            require(r["year"] == year, "misdated equipment")
            k = r["task"]
            spec = bids[k]
            require(r["family"] == family(k), "technology family")
            prior = history[k]
            active = [a for a in prior if a["year"] + spec["life"] >= year]
            equal("capacity commissioned", r["installed_h"], fsum(a["orders_h"] for a in active))
            equal(
                "local capacity commissioned", r["managed_h"], fsum(a["managed_order_h"] for a in active)
            )
            equal("eligible bid", r["bid_potential"], spec["potential"])
            bid_factor = world["robots"] if family(k) == "robotics" else 1
            equal("hardware price", r["bid_capital_factor"], spec["capital_factor"] * bid_factor)
            rollout = min(1, (j + 1) / local["ramp_years"])
            equal("tender", r["bid_adoption"], spec["adoption"] * local["order_fraction"] * rollout)
            for field in ("energy_factor", "quality_factor"):
                equal("engineering " + field, r["bid_" + field], spec[field])
            for field, source, modifier in (
                ("stock_capital", "capital_factor", "alternative_cost"),
                ("it_factor", "energy_factor", "alternative_energy"),
            ):
                weights = [a["orders_h"] + a["substitute_h"] * (spec[modifier] - 1) for a in active]
                equal(
                    "in-service " + field,
                    r["running_" + field] * fsum(weights),
                    fsum(a["bid_" + source] * w for a, w in zip(active, weights, strict=True)),
                )
            equal("eligible operation", r["potential_h"], r["gross_h"] * r["running_potential"])
            for f in ("energy_factor", "quality_factor", "potential"):
                equal(
                    "in-service " + f,
                    r["running_" + f] * r["installed_h"],
                    fsum(a["orders_h"] * a["bid_" + f] for a in active),
                )
            prior_orders = fsum(a["managed_order_h"] for a in prior)
            equal("commissioned local experience", r["opening_local_experience_h"], prior_orders)
            base = next((a["gross_h"] for a in prior if a["gross_h"]), 0)
            effort = (1 - path["learning"]) ** log2(1 + prior_orders / base) if base else 1
            equal("support learning", r["local_support_factor"], effort)
            managed = r["managed_h"]
            equal(
                "support time",
                r["support_hours_per_unit"] * r["installed_h"],
                spec["support"]
                * (
                    r["installed_h"]
                    - managed
                    + managed * (1 + policy.local_technology["support_extra"]) * effort
                ),
            )
            if path["procurement"] in ("import_systems", "import_all"):
                equal("import-only lot", r["local_invoice_m"], 0)
            equal("managed award", r["managed_order_h"], y["local_order_share"] * r["orders_h"])
            equal(
                "qualified invoice",
                r["controlled_invoice_m"],
                y["local_order_share"] * r["equipment_fx_m"],
            )
            equal("equipment budget", r["capital_m"], r["system_local_m"] + r["system_fx_m"])
            equal("onshore assembly", r["equipment_fx_m"], r["finished_import_m"] + r["local_invoice_m"])
            equal("imported components", r["parts_import_m"], components * r["local_invoice_m"])
            equal("equipment FX", r["system_fx_m"], r["finished_import_m"] + r["parts_import_m"])
            require(
                -1e-6 <= r["controlled_invoice_m"] <= r["local_invoice_m"] + 1e-6, "unbuilt local system"
            )
            prior.append(r)
        for field, target in (
            ("system_fx_m", "equipment_fx_bn"),
            ("system_local_m", "equipment_iraqi_bn"),
            ("service_fx_m", "task_service_fx_bn"),
            ("controlled_invoice_m", "local_module_bn"),
        ):
            equal("technology annual " + field, fsum(r[field] for r in lines) / 1000, y[target])
        bills = months[j * 12 : (j + 1) * 12]
        equal(
            "import lots",
            fsum(m.get("foreign_system_lot_m", 0) for m in bills) / 1000,
            y["system_import_lots_bn"],
        )
        if foreign:
            for m in bills:
                equal(
                    "foreign system bid", m["foreign_system_bid_m"], y["system_open_bid_bn"] * 1000 / 12
                )
                require(
                    0 <= m["foreign_system_lot_m"] <= m["foreign_system_bid_m"]
                    and m["foreign_system_lot_m"] + m["source_machines_m"]
                    <= m["source_machines_orders_m"] + 1e-6,
                    "machine lot charged twice",
                )
