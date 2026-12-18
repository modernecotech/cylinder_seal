"""Iraqi engineering, assembly and support inside the national procurement ledger."""

from math import fsum
from engine.technology.tasks import TASKS
from inputs.transition import require
from .catalogue import read, check

DATA = read("development")


def validate(rule):
    if rule is None:
        return
    required = DATA["policy"].keys()
    require(isinstance(rule, dict) and required == rule.keys(),
            "local technology terms")
    check(rule["ramp_years"], "years to full tender", 1, integer=True)
    check(rule["order_fraction"], "fraction of equipment gap tendered", 0, 1)
    for k in ("design_share", "scope_gain", "annual_obsolescence", "resident_return", "paid_cover", "public_redeployment"):
        check(rule[k], k, 0, 1)
    check(rule["support_extra"], "additional technicians")
    require(check(rule["qualification_cost"], "qualification cost") > 0, "unpriced qualification")
    if rule["social_completion"] is not None:
        check(rule["social_completion"], "social construction year", 2027, 2050, integer=True)


def split(lines, field, physical):
    return fsum(float(v[field]) for v in lines if (TASKS[v["task"]]["drive_kwh"] > 0) == physical)


class LocalFleet:
    """Follow the locally controlled subset of the same paid task vintages."""

    def __init__(self, config, rule):
        self.base = config
        self.terms = rule.local_technology
        self.parts = rule.sourcing["raw_share"] + rule.sourcing["advanced_share"]
        self.orders = {}
        self.design_bn = 0

    def open(self, book, stock, year):
        self.orders = {k: values for k, values in self.orders.items() if k[1] >= year}
        self.local = {k: fsum(v for (name, _), v in self.orders.items() if k == name) for k in TASKS}
        installed = {k: fsum(s + a for last, s, a in lots if last >= year) for k, lots in stock.items()}
        active = fsum(installed.values())
        self.share = fsum(self.local.values()) / active if active else 0
        self.initial = book.eligibility
        # Adaptation expands the set of tasks that can be attempted. The
        # equipment still needs to be ordered, installed, staffed and powered.
        book.eligibility += (1 - self.initial) * self.share * self.terms["scope_gain"]
        rollout = min(1, book.t / self.terms["ramp_years"])
        config = {}
        for k, base in self.base.items():
            fraction = self.local[k] / installed[k] if installed[k] else 0
            require(0 <= fraction <= 1 + 1e-9, "uninstalled local equipment")
            config[k] = base | dict(
                adoption=base["adoption"] * self.terms["order_fraction"] * rollout,
                managed=min(1, fraction), component_share=self.parts,
                support=base["support"] * (1 + self.terms["support_extra"] * fraction),
            )
        return config

    def close(self, year, lines, book, pool_bn):
        """Attribute existing machinery invoices once. Never book another FX saving."""
        t = self.terms
        nominal = fsum(v["equipment_fx_m"] for v in lines) / 1000
        made = year["source_machines_bn"]
        # Named components already have a specific end use. A local
        # integrator must have a general machinery award as well as know-how.
        general = max(0, made - fsum(m.get("dedicated_machines_m", 0) for m, _ in book.months) / 1000)
        local_fraction = min(1, made / pool_bn) if pool_bn > 0 else 0
        controlled = min(nominal * local_fraction, general, self.design_bn / t["qualification_cost"])
        if book.policy.technology_progress and book.policy.technology_progress["procurement"] != "managed":
            controlled = 0
        share = controlled / nominal if nominal else 0
        for line in lines:
            k = line["task"]
            order = line["orders_h"] * share
            self.orders[k, year["year"] + self.base[k]["life"]] = order
            line.update(managed_h=self.local[k], managed_order_h=order)
        research = year["partnership_local_bn"]
        if book.policy.attainment and book.policy.attainment["tender"]:
            year["attainment_bn"] = fsum(m["attainment_m"] for m, _ in book.months)/1000
            research -= year["attainment_bn"]
        labs = research * book.policy.prosperity["weights"]["technology"] * t["design_share"]
        year.update(
            qualification_stock_bn=self.design_bn, design_contracts_bn=labs,
            local_module_bn=controlled, local_order_share=share,
            managed_share=self.share, eligible_share=book.eligibility,
            conventional_scope=self.initial, machinery_pool_bn=pool_bn,
            integration_orders_bn=general,
        )
        self.design_bn = self.design_bn * (1 - t["annual_obsolescence"]) + labs


def accounts(y, lines, book, pool_bn):
    """The parts bill is a subset of machine spending, separate from the grid."""
    tech = book.production
    if tech.fleet:
        tech.fleet.close(y, lines, book, pool_bn)
    quote = fsum(v["equipment_fx_m"] for v in lines) / 1000
    substitution = y.get("source_machine_saving_bn", 0) / pool_bn if pool_bn else 0
    if tech.progress:
        mode = tech.progress.rule["procurement"]
        y["system_open_bid_bn"] = tech.system_offer_m / 1000
        y["system_import_lots_bn"] = fsum(m.get("foreign_system_lot_m", 0) for m, _ in book.months) / 1000
        if mode == "import_systems":
            # Reattribute the already paid import mix to the remaining grid
            # and other machines. Do not add another charge to national FX.
            rest = max(0, pool_bn - quote)
            rate = y["source_machine_saving_bn"] / rest if rest else 0
            grid_bid = y["task_grid_equipment_bn"] - quote
            y["task_grid_imports_bn"] = quote + grid_bid * (1 - rate)
            substitution = 0
        local_share = y["source_machines_bn"] / pool_bn if pool_bn and mode != "import_systems" else 0
        tech.progress.close(lines, local_share, book.policy.sourcing, y["local_order_share"])
    foreign = quote * max(0, 1 - substitution)
    repair = fsum(v["repair_local_m"] for v in lines) / 1000
    y.update(
        ai_capital_bn=split(lines, "capital_m", False) / 1000,
        robotics_capital_bn=split(lines, "capital_m", True) / 1000,
        equipment_fx_bn=foreign,
        equipment_iraqi_bn=y["task_capital_bn"] - foreign,
        task_service_bn=fsum(v["upkeep_m"] for v in lines) / 1000,
        task_service_fx_bn=fsum(v["service_fx_m"] for v in lines) / 1000,
        repair_local_bn=repair,
        technology_return_bn=fsum(m["technology_return_m"] for m, _ in book.months) / 1000,
        managed_ai_h=split(lines, "managed_h", False),
        managed_robot_h=split(lines, "managed_h", True),
        installed_task_h=fsum(v["installed_h"] for v in lines),
    )
