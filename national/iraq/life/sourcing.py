"""Match funded import invoices to available Iraqi suppliers, in constant USD millions."""

from math import fsum

from inputs.transition import require
from .catalogue import check
from .competition import SHARES


def validate(terms):
    if terms is None:
        return
    fields = {"raw_share", "advanced_share", "experience_bn", "elasticity"}
    require(isinstance(terms, dict) and set(terms) == fields, "invalid sourcing terms")
    for key in fields:
        check(terms[key], key, 0, 1 if key != "experience_bn" else float("inf"))
    require(terms["raw_share"] + terms["advanced_share"] < 1, "no local value")
    require(terms["experience_bn"] > 0, "missing experience scale")


ORDERS = ("machines", "factory", "household", "service", "business")
FLOWS = (
    "extra_capital",
    "raw",
    "advanced",
    "saved",
    "export_saving",
    "machine_saving",
    "service_saving",
    "household_saving",
    "delivered",
    "qualified",
    "spare",
    *ORDERS,
    *(k + "_orders" for k in ORDERS),
)


class Sourcing:
    def __init__(self, terms, competition=None):
        self.terms = terms
        self.competition = competition
        self.experience = 0

    def open(self, trade, flows):
        # Experience through last December can improve subsequent throughput.
        # It cannot commission a line, create an order or lift staffed plant.
        t = self.terms
        self.factor = (1 + self.experience / t["experience_bn"]) ** t["elasticity"]
        self.products = {
            name: [v for k, v in flows.items() if bool(trade.products[k].get("factory")) == factory]
            for name, factory in (("factory", True), ("business", False))
        }
        self.inputs = {
            k: fsum(v["inputs_bn"] for v in items) * 1000 / 12 for k, items in self.products.items()
        }

    def clear(
        self,
        r,
        idle,
        supplier,
        replacement,
        machines,
        household,
        permitted,
        *,
        kit,
        unfunded,
        foreign_cash,
        repeat_hold=0,
        pending=0,
        renewal=0,
        water=0,
        service=0,
        import_machines=False,
        foreign_systems=None,
    ):
        """The same tooling handles incumbent supply first, then additional orders."""
        t = self.terms
        share = 1 - t["raw_share"] - t["advanced_share"]
        spare = max(0, idle)
        idle -= repeat_hold
        qualified = max(0, supplier * self.factor - replacement)
        available = min(qualified, max(0, idle) / share) if permitted else 0
        # In the import comparison, keep the full original FX invoice.
        # Neither a dedicated line nor a general supplier can win it again.
        orders = dict(machines=0 if import_machines else machines, household=household, service=service, **self.inputs)
        dedicated = {}
        general = orders.copy()
        if self.competition:
            # A screened lot cannot be re-awarded through the generic supplier queue.
            dedicated, used = self.competition.fill(orders, max(0, idle) / share if permitted else 0, water)
            for k, fraction in SHARES.items():
                general[k] *= 1 - fraction
                r["dedicated_" + k + "_m"] = dedicated[k]
                r["dedicated_" + k + "_orders_m"] = orders[k] * fraction
            r["dedicated_water_mm3"] = used
            available = min(available, max(0, idle / share - fsum(dedicated.values())))
        if foreign_systems is not None:
            # Preserve dedicated component contracts. A foreign system tender
            # competes for the unassigned part of the same builders' bill.
            r["foreign_system_bid_m"] = foreign_systems
            r["foreign_system_lot_m"] = min(foreign_systems, general["machines"])
            general["machines"] -= r["foreign_system_lot_m"]
        goods = general["machines"] + general["household"] + self.inputs["factory"] + service
        ration = min(1, available / goods) if goods else 0
        for name in ORDERS:
            requested = general[name]
            filled = min(requested, max(0, available)) if name == "business" else requested * ration
            r["source_" + name + "_orders_m"] = orders[name]
            r["source_" + name + "_m"] = filled + dedicated.get(name, 0)
            available -= filled
        filled = fsum(r["source_" + k + "_m"] for k in ORDERS)
        # A new line that could not afford a fully imported machine may
        # still buy an Iraqi one. Reserve installation and its FX inputs.
        imported = t["raw_share"] + t["advanced_share"]
        fx = max(0, foreign_cash + filled * share)
        if pending:
            # Apply only the still-unfunded balance to realised FX savings.
            # Let Iraqi builders complete renewals before optional expansion.
            fx -= min(pending, max(0, fx - renewal * kit * imported))
        extra = (
            min(
                max(0, unfunded),
                max(0, qualified - filled + fsum(dedicated.values())) / kit,
                max(0, idle - filled * share) / (1 - kit * imported),
                fx / (kit * imported)
                if imported
                else float("inf"),
            )
            if permitted and not import_machines
            else 0
        )
        filled += extra * kit
        r["source_machines_orders_m"] = machines + extra * kit
        r["source_machines_m"] += extra * kit
        r.update(
            source_extra_capital_m=extra,
            source_factor=self.factor,
            source_qualified_m=qualified + fsum(dedicated.values()) if dedicated else qualified,
            source_spare_m=spare,
            source_delivered_m=filled,
            source_raw_m=filled * t["raw_share"],
            source_advanced_m=filled * t["advanced_share"],
            source_saved_m=filled * share,
            source_export_saving_m=(r["source_factory_m"] + r["source_business_m"]) * share,
            source_machine_saving_m=r["source_machines_m"] * share,
            source_service_saving_m=r["source_service_m"] * share,
            source_household_saving_m=r["source_household_m"] * share,
        )

        return extra

    def close(self, months):
        """Reduce each product's foreign bill, retaining the full local invoice as a cost."""
        sums = {
            "source_" + k + "_bn": fsum(m["source_" + k + "_m"] for m, _ in months) / 1000
            for k in FLOWS
        }
        share = 1 - self.terms["raw_share"] - self.terms["advanced_share"]
        exports = fsum(v["sold_bn"] for v in self.products["factory"])
        for name, items in self.products.items():
            total = fsum(v["inputs_bn"] for v in items)
            fraction = sums["source_" + name + "_bn"] / total if total else 0
            for v in items:
                v["iraqi_inputs_bn"] = v["inputs_bn"] * fraction
                v["inputs_bn"] -= v["iraqi_inputs_bn"] * share
                v["net_bn"] += v["iraqi_inputs_bn"] * share
        sums.update(
            source_factor=self.factor,
            source_experience_bn=self.experience,
            source_factory_exports_bn=exports,
        )
        # Exclude domestically supplied intermediates in exports from the
        # experience count so the same finished goods cannot teach twice.
        self.experience += exports + sums["source_machines_bn"] + sums["source_household_bn"] + sums["source_service_bn"]
        return sums
