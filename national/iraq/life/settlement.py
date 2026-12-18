"""One cash and supply account for the Iraq comparison.

The construction and buyer catalogues quote annual capacity in 2024 USD bn.
Only settled monthly orders (USD m, fixed IQD conversion) enter those stocks.
"""

from collections import Counter
from copy import copy
from dataclasses import dataclass
from math import fsum

from finance import treasury
from inputs.transition import require
from .accounts import START_USE, USE_IMPORTS, trajectory
from .catalogue import DESIGN, N, OPEN, check, mix
from . import competition, external, free_city, markets, outward, prosperity, sourcing, visitors
from .claims import Claims
from .circulation import Circulation
from .benefits import ExportPool, FoodLines
from .households import Residents, living_test
from .issuance import Issuer
from .necessities import LINES, stock_value
from .trade import imported_share, progress
from .ventures import Portfolio

MONTH = 1000 / 12  # annual bn -> monthly million


class InputShortfall(ValueError):
    """A domestic cash or foreign exchange shortfall prevents settlement."""

    def __init__(self, message, *, period=None, fx_gap_m=None):
        super().__init__(message)
        self.period = period
        self.fx_gap_m = fx_gap_m


@dataclass(frozen=True)
class Policy:
    issue_mode: str = "production"
    monetary_rule: str = "responsive"
    ready_share: float | None = None
    payroll_share: float = 0.25
    return_share: float = 0.25
    input_dependency: float = 0.30
    normal_use: float = 0.90
    price_response: float = 0.08
    price_reversion: float = 0.025
    order_mix: tuple | None = None
    savings_rate: float = 0
    savings_from: int = 2040
    monthly_iqd: int | None = 100000
    # None retains the basket-only comparison. Zero replays only prior claims.
    family_orders: float | None = None
    family_return: float = 0.0
    family_tooling: bool = False
    basket_first: bool = False
    basket_stock: dict | None = None
    invoice_payroll: bool = False
    international: dict | None = None
    documented_orders: list | None = None
    grid_projects: list | None = None
    delivery_records: dict | None = None
    continuity_fx_m: tuple | None = None
    continuity_rule: str | None = None
    flexible_power: float = 0
    flexible_orders: tuple | None = None
    forward_tools: bool = False
    production_trials: dict | None = None
    gateway: dict | None = None
    freight: dict | None = None
    transit_work: dict | None = None
    makers: dict | None = None
    attainment: dict | None = None
    handover: dict | None = None
    open_wallet: dict | None = None
    import_fallback: float = 0.0
    invest_sales: bool = True
    net_priority: bool = False
    task_profile: str | None = None
    local_technology: dict | None = None
    technology_progress: dict | None = None
    machine_tools: dict | None = None
    protect_quantities: bool = False
    service_plan: dict | None = None
    tooling_retention: float = 0.6
    spares_floor_m: float = 3000
    later_investment_pct: float | None = None
    volunteer_hours: float | None = None
    technology_path: str = "normal"
    shortage_export_share: float | None = None
    works_plan: dict | None = None
    civil_hours_per_m: float | None = None
    utility_bids: bool = False
    demand_led: bool = False
    feedback: bool = False
    provision: tuple = ()
    maintain_housing: bool = True
    housing_plan: dict | None = None
    interim_housing: dict | None = None
    care_after_opening: bool = False
    care_staffing: dict | None = None
    routine_tools: bool = False
    routine_time_off: float = 0
    local_service_tools: bool = False
    support_orders: str = "both"
    retained_payout: float | None = 0
    front_load: dict | None = None
    service_push: dict | None = None
    competition: dict | None = None
    local_value: dict | None = None
    preopening_priority: float | None = None
    choice_iqd: int = 20000
    imports: str = "transition"
    approved_markets: tuple = ()
    oil_share: float = 0.95
    remittance_lag: int = 1
    receipt_bridge: bool = True
    sales_tax: float = 0.15
    export_tax: float = 0.35
    stop_year: int = 2051
    collection: float = 1
    default_year: int = 2027
    staff: float = 1
    tenure: str = "equity"
    payout: float = 0.40
    price_share: float = 0.75
    take_up: float = 1
    take_up_from: int = 2027
    industry: dict | None = None
    free_city: dict | None = None
    sourcing: dict | None = None
    prosperity: dict | None = None
    outward: dict | None = None
    repeat_booking_share: float = 0
    plan_equipment: bool = False
    staffing: str | None = None
    restart_share: float = 0
    spend_surplus: float = 0.60
    experience_share: float = 0.30
    enterprise_share: float = 0.15
    care_share: float = 0.05
    care_cost_iqd: int = 25000
    supplement_iqd: int = 0

    @property
    def dispatch_work(self):
        return self.feedback if self.staffing is None else self.staffing == "dispatch"

    @property
    def responsive(self):
        return self.monetary_rule == "responsive" and self.issue_mode == "production"

    def allocation(self, p, year, shortage):
        export, works, priority = p.exportFund, p.buildShare, p.priority
        if shortage and self.shortage_export_share is not None:
            export = self.shortage_export_share
        if self.front_load and year <= self.front_load["through"]:
            export = max(export, self.front_load["export_pct"])
        if self.service_push:
            export = max(export, self.service_push["export_pct"])
        plan = self.works_plan
        if plan and year >= plan["from_year"]:
            works = plan["shortage_share" if shortage else "fulfilled_share"]
            priority = plan["housing_priority"]
        return export, works, priority

    def __post_init__(self):
        from .local_technology import validate

        validate(self.local_technology)
        if self.technology_progress is not None:
            from .technology_progress import validate as validate_progress
            validate_progress(self.technology_progress)
            require(self.local_technology and self.routine_tools, "technology path needs the national fleet and service tools")
        require(type(self.protect_quantities) is bool and (not self.protect_quantities or
                (self.basket_first and self.monthly_iqd is None)), "quantity protection requires basket orders")
        if self.attainment is not None:
            from .attainment import validate as validate_attainment
            require(self.gateway and self.prosperity and self.local_technology and self.service_plan
                    and "care" in (self.provision or ()),
                    "national attainment needs public contracts and physical provision")
            validate_attainment(self.attainment)
        if self.makers is not None:
            require(self.freight and self.service_plan and self.local_technology,
                    "commercial introductions need freight and service accounts")
        if self.transit_work is not None:
            require(self.freight and self.sourcing, "transit work needs paid freight and supplier accounts")
        if self.freight is not None:
            from .crossroads import LINE, validate as validate_freight
            require(self.gateway and self.documented_orders is None and self.demand_led,
                    "freight bids require the scenario gateway")
            validate_freight(self.freight)
            require(all(b["product"] != LINE for b in (self.international or {}).get("buyers", [])),
                    "duplicate logistics offer")
        if self.gateway is not None:
            from .gateway import validate as validate_gateway
            require(self.machine_tools and self.protect_quantities, "gateway needs machines and protected quantities")
            validate_gateway(self.gateway, self.open_wallet)
            require(not self.gateway.get("flexible_hours") or self.dispatch_work,
                    "flexible hours require the private dispatch ledger")
        if self.production_trials is not None:
            from .trials import TrialBook
            require(self.machine_tools, "production trials require national machine and task accounts")
            TrialBook(self.production_trials)
        if self.machine_tools is not None:
            from .machine_tools import validate as validate_tools
            validate_tools(self.machine_tools)
            require(self.competition and self.sourcing and self.technology_progress,
                    "precision tooling needs the supplier and technology ledgers")
        if self.later_investment_pct is not None:
            check(self.later_investment_pct, "post-ramp investment offer", 0, 100)
        check(self.spares_floor_m, "foreign cash required to invite spares bids")
        check(self.tooling_retention, "later tooling share", 0, 1)
        if self.service_plan is not None:
            from .services import validate_plan

            require(self.local_technology, "service plan needs public staffing and procurement")
            validate_plan(self.service_plan)
        if self.local_technology:
            require(self.task_profile and self.sourcing and self.prosperity and self.civil_hours_per_m,
                    "Iraqi technology needs active tasks, suppliers, public contracts and crews")
        external.validate(self.industry)
        free_city.validate(self.free_city)
        sourcing.validate(self.sourcing)
        prosperity.validate(self.prosperity)
        visitors.validate(self.service_push)
        if self.local_value is not None:
            from .local_value import validate as validate_value
            require(self.competition and self.local_technology, "local service needs supplier and technology accounts")
            validate_value(self.local_value)
        competition.validate(self.competition)
        if self.competition:
            require(self.net_priority and self.sourcing and self.task_profile,
                    "competitive bids need sourcing, staffed capacity and ranked investment")
        if self.service_push:
            require(self.net_priority and self.task_profile, "services need ranked bids and staffed capacity")
        outward.validate(self.outward)
        if self.outward:
            require(
                self.prosperity and self.industry and self.sourcing,
                "overseas stakes need domestic supplier, loan and protected spending accounts",
            )
        if self.prosperity:
            require(self.issue_mode == "production", "household priority needs local orders")
        require(
            type(self.plan_equipment) is bool and (not self.plan_equipment or self.task_profile),
            "planning needs a task profile",
        )
        require(self.staffing in (None, "legacy", "dispatch") and
                (self.staffing is None or self.feedback), "invalid staffing rule")
        require(not self.free_city or self.task_profile, "free city needs grid and labour accounts")
        if self.civil_hours_per_m is not None:
            require(self.task_profile, "coordinated construction needs the grid and labour accounts")
            check(self.civil_hours_per_m, "site hours per million dollars of civil work", 1)
        require(type(self.maintain_housing) is bool, "invalid housing continuity rule")
        require(type(self.utility_bids) is bool, "invalid utility procurement rule")
        require(type(self.demand_led) is bool, "invalid demand rule")
        require(type(self.receipt_bridge) is bool, "invalid receipt bridge")
        require(type(self.feedback) is bool and (not self.feedback or
                self.demand_led and self.utility_bids and self.basket_first), "invalid feedback control")
        require(
            isinstance(self.provision, (list, tuple))
            and all(field in ("water", "power", "housing", "care") for field in self.provision)
            and len(set(self.provision)) == len(self.provision),
            "invalid physical provision choices",
        )
        require(
            type(self.care_after_opening) is bool
            and (not self.care_after_opening or "care" in self.provision and self.industry),
            "deferred care needs a factory opening",
        )
        require(type(self.routine_tools) is bool and type(self.local_service_tools) is bool
                and (not (self.routine_tools or self.local_service_tools) or "care" in self.provision),
                "service equipment needs physical care provision")
        check(self.routine_time_off, "share of routine savings taken as shorter shifts", 0, 1)
        require(not self.routine_time_off or self.routine_tools, "shorter shifts need measured routine savings")
        if self.care_staffing is not None:
            from .provision import staffing_terms, validate_rosters

            require(
                isinstance(self.care_staffing, dict)
                and self.care_staffing.keys() - {"rosters"} == staffing_terms().keys()
                and {"care", "water", "power", "housing"} <= set(self.provision)
                and self.handover is not None,
                "care recruitment needs full national settlement",
            )
            for field, value in self.care_staffing.items():
                if field == "rosters":
                    validate_rosters(value)
                elif field in ("seasonal_water", "paid_transfers"):
                    require(type(value) is bool, field)
                elif field == "mentor_hours":
                    require(check(value, field) > 0, "positive mentoring time")
                else:
                    check(value, field, 0, 1)
        if self.provision:
            require(
                self.feedback
                and self.civil_hours_per_m
                and self.local_technology
                and self.service_plan
                and self.service_plan["order_fx"]
                and self.monthly_iqd is None,
                "physical provision needs Basket first, public service orders and the construction ledger",
            )
        require(self.support_orders in ("both", "college", "customs", "neither") and
                (self.feedback or self.support_orders == "both"), "invalid support order comparison")
        if self.retained_payout is None:
            require(self.feedback and self.prosperity, "dynamic release needs the national accounts")
        else:
            check(self.retained_payout, "retained payout rate", 0, 1)
        require(not self.retained_payout or self.prosperity, "missing resident distribution account")
        if self.preopening_priority is not None:
            require(self.industry and self.prosperity, "pre-opening priority needs factory and household orders")
            check(self.preopening_priority, "share released to residents before commissioning", 0, 1)
        if self.front_load is not None:
            plan = self.front_load
            fields = {"through", "advance", "task_pct", "export_pct", "goods_share", "works_years"}
            require(isinstance(plan, dict) and plan.keys() == fields, "invalid investment schedule")
            require(self.civil_hours_per_m is not None and self.net_priority,
                    "early orders require costed construction and ranked export bids")
            check(plan["through"], "last early order year", 2027, 2050, integer=True)
            check(plan["advance"], "investment advance", 0, 1)
            check(plan["works_years"], "years earlier for works", 0, N - 1, integer=True)
            for key, control in (("task_pct", "robot"), ("export_pct", "exportFund")):
                check(plan[key], key, 0, DESIGN["controls"][control]["max"])
            check(plan["goods_share"], "factory bid share", 0, 1)
        if self.volunteer_hours is not None:
            check(self.volunteer_hours, "volunteer_hours", 0, 168)
            require(self.task_profile is not None, "voluntary time needs service contracts")
        check(self.take_up_from, "take_up_from", 2027, 2050, integer=True)
        require(self.task_profile in (None, "modest", "extensive", "near"), "unknown task profile")
        require(
            self.technology_path in ("normal", "chips", "research", "embargo"),
            "unknown technology path",
        )
        require(self.task_profile or (self.technology_path == "normal"), "select a task profile")
        if self.shortage_export_share is not None or self.works_plan is not None:
            require(self.issue_mode == "production", "shortage response needs household orders")
        if self.shortage_export_share is not None:
            bounds = DESIGN["controls"]["exportFund"]
            check(self.shortage_export_share, "shortage_export_share", bounds["min"], bounds["max"])
        plan = self.works_plan
        if plan is not None:
            fields = {"from_year", "shortage_share", "fulfilled_share", "housing_priority"}
            require(isinstance(plan, dict) and plan.keys() == fields, "invalid works plan")
            check(plan["from_year"], "from_year", 2027, 2026 + N, integer=True)
            for field in fields - {"from_year"}:
                check(plan[field], field, 0, 100)
        require(type(self.net_priority) is bool, "invalid export priority")
        require(type(self.invest_sales) is bool, "invalid investment rule")
        require(type(self.family_tooling) is bool and
                (not self.family_tooling or self.family_orders is not None),
                "adaptive tooling needs family orders")
        if self.open_wallet is not None:
            require(self.basket_first and self.feedback and self.prosperity and self.family_return,
                    "open wallet needs funded family sales")
            markets.wallet_choice(self.open_wallet)
        if self.handover is not None:
            from .handover import validate as validate_handover

            require(self.basket_first and self.prosperity and self.task_profile and self.monthly_iqd is None
                    and self.family_orders is not None and self.feedback, "handover requires a production basket")
            validate_handover(self.handover)
        if self.grid_projects is not None:
            from .delivery_evidence import grid_packages

            require(self.gateway is not None, "grid packages require the gateway")
            grid_packages(self.grid_projects)
        if self.delivery_records is not None:
            from .fieldwork import record

            record(self.delivery_records, "deliveries sites")
            require(self.grid_projects is not None and self.documented_orders is not None
                    and self.service_push and self.production_trials
                    and self.production_trials.keys() == {"ai", "robotics", "machines"}
                    and all(isinstance(v, list) for v in self.delivery_records.values()),
                    "incomplete national evidence registers")
        check(self.flexible_power, "off-peak participation", 0, 1)
        require(type(self.forward_tools) is bool, "invalid forward tooling")
        if self.flexible_orders is not None:
            require(not self.flexible_power and isinstance(self.flexible_orders, tuple)
                    and len(self.flexible_orders) == N * 12, "supply one monthly power offer series")
            for quantity in self.flexible_orders:
                check(quantity, "off-peak GWh")
        if self.flexible_power or self.flexible_orders is not None:
            require(self.task_profile and "power" in self.provision, "load shifting needs metered power")
        if self.forward_tools:
            require(self.basket_first, "tool planning needs protected orders")
        if self.interim_housing is not None:
            require(self.housing_plan and self.issue_mode == "production" and self.basket_first,
                    "interim accommodation requires paid housing and production-backed settlement")
        if self.housing_plan is not None:
            from .housing import validate as validate_housing

            validate_housing(self.housing_plan)
            require(self.maintain_housing and "housing" in self.provision and self.dispatch_work
                    and self.civil_hours_per_m is not None and (self.gateway or {}).get("shelter_first"),
                    "housing plan requires funded works and repair priority")
        require(self.continuity_rule in (None, "trailing", "phaseout", "construction"), "invalid FX response")
        if self.continuity_fx_m is not None or self.continuity_rule:
            require(self.delivery_records is not None and self.industry and self.sourcing,
                    "continuity needs national evidence and equipment accounts")
        if self.continuity_fx_m is not None:
            require(not self.continuity_rule and isinstance(self.continuity_fx_m, tuple)
                    and len(self.continuity_fx_m) == 12 * N,
                    "continuity needs a complete national evidence schedule")
            for target in self.continuity_fx_m:
                check(target, "FX continuity balance")
        if self.documented_orders is not None:
            require(self.demand_led and self.international is None,
                    "use documented orders separately from hypothetical partnerships")
        if self.international is not None:
            require(self.feedback and self.prosperity and self.task_profile and self.demand_led,
                    "markets need public contracts and demand-led sales")
            markets.validate(self.international)
        check(self.family_return, "supplier return on additional orders", 0, 1)
        require(not self.family_return or self.family_orders is not None,
                "supplier return needs family orders")
        require(all(type(v) is bool for v in (self.basket_first, self.invoice_payroll)),
                "invalid basket priority")
        if self.basket_stock is not None:
            valid = {f"{year}-{month:02d}" for year in range(2027, 2051) for month in range(1, 13)}
            require(self.basket_first and isinstance(self.basket_stock, dict)
                    and self.basket_stock.keys() <= valid, "invalid basket stock")
            for lines in self.basket_stock.values():
                require(isinstance(lines, dict) and lines and lines.keys() <= LINES.keys(),
                        "invalid basket stock")
                for units in lines.values():
                    check(units, "basket stock")
        check(self.import_fallback, "tradable share", 0, 1)
        require(self.basket_first or not (self.invoice_payroll or self.import_fallback),
                "early payroll and import fallback need a reserved basket")
        require(not self.basket_first or (self.family_orders is not None and self.task_profile),
                "basket priority needs delivery-backed family accounts and working capacity")
        if self.family_orders is not None:
            check(self.family_orders, "additional family demand")
            require(self.monthly_iqd is None and self.responsive,
                    "family orders require the responsive domestic basket")
        if self.monthly_iqd is None:
            require(self.issue_mode == "production", "basket orders need domestic delivery")
            require(not self.supplement_iqd, "basket orders already include care")
        else:
            check(self.monthly_iqd, "monthly_iqd", 0, 1e9, integer=True)
        for field in ("choice_iqd", "care_cost_iqd", "supplement_iqd"):
            check(getattr(self, field), field, 0, 1e9, integer=True)
        for field in ("oil_share", "sales_tax", "export_tax", "collection", "staff"):
            check(getattr(self, field), field, 0, 1)
        require(self.tenure in ("equity", "lease", "private"), "unknown ownership arrangement")
        for key in (
            "payout",
            "price_share",
            "take_up",
            "restart_share",
            "spend_surplus",
            "repeat_booking_share",
            "experience_share",
            "enterprise_share",
        ):
            check(getattr(self, key), key, 0, 1)
        require(self.issue_mode in ("production", "treasury"), "unknown issue mode")
        require(self.monetary_rule in ("responsive", "fixed"), "unknown monetary rule")
        for k in (
            "payroll_share",
            "return_share",
            "input_dependency",
            "normal_use",
            "price_response",
            "price_reversion",
        ):
            check(getattr(self, k), k, 0, 1)
        if self.ready_share is not None:
            check(self.ready_share, "share deliverable locally", 0, 1)
        check(self.savings_rate, "monthly savings withdrawal share", 0, 1)
        check(self.savings_from, "first withdrawal year", 2027, 2051, integer=True)
        if self.order_mix is not None:
            require(
                isinstance(self.order_mix, (list, tuple))
                and len(self.order_mix) == len(DESIGN["householdTypes"]),
                "invalid order mix",
            )
            total = fsum(check(v, "order share", 0, 100) for v in self.order_mix)
            require(abs(total - 100) < 1e-9, "order percentages must sum to 100")
        check(self.care_share, "care share", 0, 0.5)
        check(self.remittance_lag, "remittance lag", 0, 1, integer=True)
        check(self.default_year, "default year", 2027, 2051, integer=True)
        check(self.stop_year, "stop year", 2027, 2051, integer=True)
        require(
            isinstance(self.approved_markets, (list, tuple))
            and all(type(s) is str for s in self.approved_markets),
            "invalid approved markets",
        )
        require(self.imports in ("transition", "strict"), "unknown import policy")


class Settlement:
    def __init__(self, p, policy, proposals, plants, ventures=None):
        self.portfolio = None if ventures is None else Portfolio(ventures)
        self.p, self.policy = p, policy
        self.accommodation = None
        if policy.interim_housing is not None:
            from .accommodation import Accommodation

            self.accommodation = Accommodation(policy.interim_housing)
            if policy.interim_housing.get("mutual"):
                require(policy.handover and policy.prosperity, "housing mutual needs senior claims and reserves")
        self.closed_fx = []
        self.fx_targets = [] if policy.continuity_rule else policy.continuity_fx_m
        self.relationships = markets.Relationships(policy.international) if policy.international else None
        self.handover = None
        if policy.handover is not None:
            from .handover import Handover

            self.handover = Handover(policy.handover)
        self.strict = policy.imports == "strict"
        require(
            not (self.strict and any(x.get("imported") for x in plants)),
            "strict case needs qualified domestic processing inputs",
        )
        self.stream = trajectory(p, proposals, plants, settlement=self)
        self.years = [next(self.stream)]
        self.wallets = {}
        self.issuer = Issuer()
        self.money = Circulation()
        self.oil_due = self.tax_due = self.unpaid = self.venture_tax = 0
        self.arrears = Counter()
        self.knowledge = set()
        self.claims = Claims()
        self.pool = ExportPool()
        self.visitors = None
        self.lines = FoodLines()
        self.trials = None
        if policy.production_trials is not None:
            from .trials import TrialBook
            self.trials = TrialBook(policy.production_trials)
        self.production = None
        if policy.task_profile:
            from .productivity import Production
            from .services import PublicServices

            self.production = Production(policy)
            self.contracts = PublicServices()
        self.supplier_sales = 0
        self.previous_family = 0
        self.competition = competition.Competition(policy.competition) if policy.competition else None
        if policy.local_value:
            from .local_value import Desk
            self.competition.desk = Desk(policy)
        self.shops = None
        if policy.machine_tools:
            from .machine_tools import MachineWorks
            self.shops = self.competition.shops = MachineWorks(policy.machine_tools)
        self.sourcing = sourcing.Sourcing(policy.sourcing, self.competition) if policy.sourcing else None
        self.city = free_city.City(policy.free_city) if policy.free_city else None
        self.industry = external.IndustrialCredit(policy.industry) if policy.industry else None
        self.factory_open = False
        self.operating_cost = self.operating_fx = 0
        self.firm_cash = self.export_levy = 0
        self.resident_due = 0
        self.wallet_due = 0
        self.wallet_choice = markets.wallet_choice(policy.open_wallet) if policy.open_wallet else None
        self.receipt_advance = 0
        self.initial_orders = self.last_orders = 0.0
        self.partnership_months = 0
        self.previous_sales = START_USE * 0.69 * MONTH
        self.first_deficit = None

    def open(self, data, state, case, people):
        """Reserve real resources before issuing any new programme order."""
        self.state, self.case, self.people = state, case, people
        d = self.data = copy(data)
        d.p = data.p | {
            "choice": data.p["choice"] | {"sovereign_cap_m": data.p["bank_net_limit_m"]}
        }
        self.t = t = case["year"] - OPEN.year
        if self.policy.delivery_records is not None:
            d.p["national"] = d.p["national"] | {"documented_only": True}
        self.take_up = self.policy.take_up if case["year"] >= self.policy.take_up_from else 1
        if self.policy.gateway and self.policy.gateway.get("flexible_hours"):
            # Workers willing to adjust their offer use only last year's
            # staffing information. The fixed take-up case remains available.
            prior = self.years[-1][0]
            offered = prior.get("private_offered_h", 0)
            needed = prior["private_needed_h"] / offered if offered else 1
            self.take_up = max(self.take_up, min(1, needed))
        if self.production:
            self.eligibility = case["ai"]
            case["ai"] = 0
        p, rule = self.p, self.policy
        # Illustrative, mutually exclusive group, drawn from the middle group.
        d.p["cohorts"] = {k: v.copy() for k, v in data.p["cohorts"].items()}
        d.p["cohorts"]["Other households"][0] -= rule.care_share
        d.p["cohorts"]["Care or disability example"][0] = rule.care_share
        if t == 1:
            state["fx"] = p.fx * 1000
        require(
            abs(state["fx"] / 1000 - self.years[-1][0]["closing_fx_bn"]) < 1e-6,
            "opening foreign balance",
        )
        opening_oil = OPEN.oil
        if rule.gateway:
            if rule.gateway["liquid_credit"]:
                # Existing free bank funds after staged investments, loan losses
                # and working credit. An advance is public debt, never FX.
                d.p["bank_net_limit_m"] = d.p["choice"]["sovereign_cap_m"] = None
            opening_oil *= rule.gateway["first_oil_factor" if t == 1 else "oil_factor"]
        path = mix(opening_oil, p.oil, max(0, (t - p.hold) / (N - p.hold)))
        if p.halt or case["year"] >= rule.stop_year:
            path = 0
        volume = case["oil_volume"] * path / OPEN.oil
        self.oil = OPEN.oil * volume * case["oil_price"]
        self.collection = rule.collection if case["year"] >= rule.default_year else 1
        self.legacy = 0 if self.strict else OPEN.x * (1 - progress(t)) * self.collection
        power = d.p["national"]["oil_linked_power_share"]
        case["supply_factor"] *= (1 - power * (1 - volume)) / (1 - power * (1 - case["oil_volume"]))
        case.update(oil_volume=volume, oil=self.oil / OPEN.oil)
        # Only the unencumbered opening pool backs imported parts. A machine
        # cannot be commissioned on the strength of its own forecast sales.
        room = state["fx"] + (0.92 * self.oil + 0.72 * self.legacy) * 1000
        case["spares_available"] = not self.strict and room >= rule.spares_floor_m
        if not case["spares_available"]:
            case["ai"] = 0
            state["equipment"]["capacity"] = 0
        self.ceiling = d.p["annual_ceiling_m"]
        # Protect existing services and household support first. Freeze intake
        # if earlier suppliers remain unpaid. No borrowing to start new assets.
        continuing = sum(d.g[k] for k in ("salary", "pensions", "transfers", "services"))
        available = (
            self.oil * 920 * rule.oil_share
            + 12 * (self.tax_due + self.export_levy)
            + self.venture_tax
            - continuing
        )
        available -= state["debt"] * state["rate"] + state["arrears"]
        # Pay for the same service authorisation that the ledger will settle.
        self.services(self.people / d.a["census"]["people"])
        available -= max(0, self.service * 12 - d.g["services"])
        d.p["annual_ceiling_m"] = min(self.ceiling, max(0, available))
        if rule.feedback:
            d.p["choice"]["import_cap_m"] = None
            d.p["national"] = d.p["national"] | {"match_repairs": True}
        if rule.utility_bids and (t > 1 or rule.feedback):
            # Last year's physical shortfalls only. A bid does not reserve
            # funds, FX or technicians and does not qualify for credit.
            d.p["utility_gaps"] = {
                "solar": fsum(m["unserved_gwh"] for m in self.physics) if t > 1 else 0,
                "desal": fsum(m["water_short_mm3"] for m in self.physics) if t > 1 else 0,
            }
            if rule.provision:
                d.p["measure_provision"] = True
                if rule.care_staffing:
                    d.p["seasonal_water"] = rule.care_staffing["seasonal_water"]
                if t > 1:
                    if "water" in rule.provision:
                        # A year-round plant produces one twelfth of its capacity in the peak month.
                        previous = self.years[-1][0]["residents_m"] * 1e6
                        growth = (
                            d.a["water"]["municipal_km3"]
                            * 1000
                            * (people - previous)
                            / d.a["census"]["people"]
                        )
                        # Forecast household growth against each month's remaining
                        # withdrawable supply, respecting the river release.
                        gaps = []
                        for month in self.physics:
                            spare = min(
                                month["spill_mm3"],
                                month.get("water_schedule_mm3", d.t["abstraction_cap_km3"] * 1000 / 12)
                                - month["withdrawn_mm3"],
                            )
                            gaps.append(12 * (month["water_short_mm3"] - max(0, spare)) + growth)
                        # New installations run at the programme commissioning
                        # rate in their first year. Do not count full output early.
                        ready = d.p["commissioning"] * case["performance"]
                        d.p["utility_gaps"]["desal"] = max(0, max(gaps)) / ready if ready > 0 else 0
                    if "power" in rule.provision:
                        d.p["utility_gaps"]["solar"] = 12 * max(
                            m["unserved_gwh"] / (0.8 + 0.2 * heat)
                            for m, heat in zip(self.physics, d.heat, strict=True)
                        )
            if rule.demand_led:
                from engine.opening import headroom
                from engine.strategy import expansion_orders

                year = case["year"]
                live = Counter()
                for lot in state["assets"]:
                    if lot["expiry"] > year:
                        live[lot["id"]] += lot["scale"]
                prior = self.years[-1][0]
                if rule.feedback and prior.get("grid_online_mw", 0) > 0:
                    # Credit only completed stages at the measured yield of
                    # operating stages. Never assume an unfunded bid opens.
                    output = prior["task_grid_gwh"] / prior["grid_online_mw"]
                    base = d.p["utility_gaps"]["solar"]
                    d.p["utility_gaps"]["solar"] = max(0, base - prior["grid_completed_mw"] * output)
                expansion = expansion_orders(d.p["utility_gaps"], d.industries,
                                             d.p["national"]["water"], live.__getitem__)
                # Reopen investment after continuing services and payroll.
                # Use demonstrated task savings from the previous year only.
                rates = self.production.service["rates"] if self.production and t > 1 else {}
                # Prior paid shared testing contracts buy the same capacity
                # per $m as the existing operating college programme.
                d.p["lab_hours"] += 9 * 1000 * self.years[-1][0].get("technology_bn", 0)
                d.p["build_relief"] = rates.get("build", 0) * self.eligibility if rates else 0
                d.p["operating_relief"] = rates.get("operating", 0) * self.eligibility if rates else 0
                if rule.feedback:
                    from engine.feedback import offers

                    index = self.people / (OPEN.pop * 1e6)
                    city = d.city[year]
                    available -= (city["rail_capital_usd"] + city.get("rail_renewal_usd", 0)) / 1e6
                    d.p["annual_ceiling_m"] = self.ceiling
                    self.ceiling = offers(d, state, case, state.get("resource_signals", {}),
                                          expansion, available, index, rule.support_orders)
                    d.p["utility_orders"] = expansion
                    return d
                planned = self.ceiling + fsum(expansion.values())
                envelope = min(planned, headroom(d, year), max(0, available))
                original = d.p["annual_ceiling_m"]
                ratio = min(1, original / envelope) if envelope else 1
                d.p["contract_limit"] *= ratio
                d.p["annual_ceiling_m"] = envelope
                d.p["utility_orders"] = expansion | {"base_fraction": ratio}
                d.p["choice"]["import_cap_m"] = max(0, state["fx"] - d.p["reserve_floor_m"])
                self.ceiling = planned
        return d

    def services(self, pop):
        d = self.data
        base = d.g["services"] / 12
        target = base * pop
        rule = d.p["service_rule"]
        addition = min(
            rule["cap"] * (d.g["investment"] - self.ceiling) / 12,
            max(0, target - base) * rule["cover"],
        )
        if self.policy.service_plan and self.policy.service_plan["fund_population"]:
            # An order still competes for Treasury cash, payroll, utility access and FX.
            addition = max(0, target - base)
        self.service = base + addition
        self.service_target = target

    def equipment(self, equipment):
        if not self.case["spares_available"]:
            missed = equipment["imported"]
            equipment.update(imported=0, delivered=equipment["domestic"], unmet=missed)
            # An unavailable import earns no saving or household charge.
            equipment["payment_m"] -= missed * equipment["rival_usd"] / 1e6
            rate = self.data.p["national"]["equipment"]["renewal_share"]
            equipment["renewal_m"] = equipment["payment_m"] * rate
            equipment["running_m"] = equipment["payment_m"] * (1 - rate)
            equipment["saved_m"] = (
                equipment["domestic"]
                * (
                    self.data.p["national"]["equipment"]["base_usd"]
                    - self.data.p["national"]["equipment"]["improved_usd"]
                )
                / 1e6
            )
        else:
            equipment["unmet"] = 0

    def settle(self, plan, flows, ai, physics, groups, job_delta, offers):
        self.offers = offers
        self.plan, self.f, self.ai = plan, flows, ai
        self.physics, self.job_delta = physics, job_delta
        self.residents = Residents(self.data, self.people, groups, self.wallets, self.policy)
        self.months = []
        if self.policy.prosperity:
            self.resident_rate = prosperity.resident_share(self.policy.prosperity, self.years[-1][0])
        # Resume the planner only when this year's bids and service capacities
        # are known. It calls clear(), then commissions only paid investment.
        try:
            self.years.append(next(self.stream))
        except InputShortfall as exc:
            if self.policy.gateway:
                from .delivery_evidence import closed_years

                exc.closed_years = closed_years(self)
                exc.closed_fx = self.closed_fx
            raise
        self.wallets = self.residents.close()

    def clear(self, plant, trade, flows, supplier):
        """Settle 12 months before advancing any construction or export queue."""
        t, p = self.t, self.p
        if self.production:
            self.contracts.open(self)
            self.operating_cost = self.production.cost / 12
            self.operating_fx = self.production.imports / 12
        # Conditional utilisation screen for producers without metered inputs.
        # The detailed programme has its own dispatch, so do not apply it twice.
        uptime = (
            fsum(
                min(
                    (m["served_gwh"] - m.get("task_gwh", 0))
                    / (m["load_gwh"] - m.get("task_surplus_gwh", 0)),
                    m["process_water_ratio"],
                )
                for m in self.physics
            )
            / 12
        )
        self.plant = plant * MONTH * uptime
        self.supplier = supplier * MONTH
        self.issuer.open_year(t, self.policy.order_mix, protected=self.policy.basket_first)
        if self.policy.protect_quantities:
            from .necessities import minimum_order

            self.residents.physical_floor = minimum_order(self.issuer.basic)
        if self.policy.demand_led and self.competition:
            self.competition.allocate(self.issuer.wants)
        # Growth in local purchases since the first settled year. When the
        # basket replaces wallet orders, keep both in the same base. Old
        # claims and optional issues never generate their own future bids.
        self.family_orders = (
            (self.policy.family_orders or 0) * max(0, self.last_orders - self.initial_orders)
            * self.people / 12
        )
        self.export_upkeep = sum(
            0.05 * trade.products[k]["capital"] * v["capacity_bn"] for k, v in flows.items()
        )
        self.upkeep = (0.07 * (plant + 0.92 * self.oil) + self.export_upkeep) * MONTH
        # Only paid orders qualify for renewal. Uncollected deliveries still
        # consume their inputs and selling costs. Bound the loss by liquid FX.
        approved = set(self.policy.approved_markets)
        require(not approved - flows.keys(), "unknown approved market")
        permitted = {k: v for k, v in flows.items() if not self.strict or k in approved}
        cost = sum(
            v["fees_bn"] + v["sold_bn"] * imported_share(trade.products[k])
            for k, v in permitted.items()
        )
        loss = cost - self.collection * sum(v["sold_bn"] for v in permitted.values())
        if self.relationships:
            loss += self.collection * self.relationships.at_risk(permitted, trade.orders)
        # A default consumes working cash and FX. Suspend further shipments
        # before spending cash already reserved for existing obligations.
        if self.policy.feedback:
            fx_due, payroll_due = getattr(self, "export_reserves", (0, 0))
            risk = max(0, min(self.state["fx"] - fx_due, self.firm_cash - payroll_due)) / 1000
        else:
            risk = max(0, min(self.state["fx"], self.firm_cash) - 3000) / 1000
        operable = min(uptime, risk / loss) if loss > 0 else uptime
        staff_export_gap = 0
        for k, v in flows.items():
            # Labour availability is separate from buyer demand. Only verified
            # operations can stand in for missing shifts.
            hours_filled = self.take_up
            if self.policy.dispatch_work:
                # The private mix is one shared labour pool. Operating and
                # background hours were already weighted in the dispatch.
                hours_filled = self.production.work_cover
                if k in permitted:
                    staff_export_gap += operable * (1 - hours_filled) * max(
                        0, v["sold_bn"] * (1 - imported_share(trade.products[k])) - v["fees_bn"]
                    )
            elif self.production:
                relief = (
                    self.production.operating
                    if trade.products[k].get("factory")
                    else self.production.background
                )
                hours_filled = min(
                    1, self.take_up / max(1e-9, self.production.private_scale * (1 - relief))
                )
            shipped = operable * hours_filled if k in permitted else 0
            v["work_coverage"] = hours_filled
            v["input_permission"] = k in permitted
            v["restricted_sale_bn"] = 0 if k in permitted else v["sold_bn"]
            delivered = v["sold_bn"] * shipped
            if "processing" in trade.products[k]:
                # Trade appends these lines after the existing freight invoice.
                # Keep booked selling costs even if a load fails to arrive.
                matched = trade.processing.match(k, v)
                delivered = min(delivered, matched)
            v["blocked_by_inputs_bn"] = v["sold_bn"] - delivered
            v["fees_bn"] *= shipped
            v["uncollected_bn"] = delivered * (1 - self.collection)
            v["delivered_bn"] = delivered
            v["sold_bn"] = delivered * self.collection
            v["repeat_bn"] = min(v["repeat_bn"], v["sold_bn"])
            if k in trade.orders:
                self.relationships.collect(k, v, trade.orders[k], delivered, self.collection)
            v["new_bn"] = v["sold_bn"] - v["repeat_bn"]
            v["inputs_bn"] = delivered * imported_share(trade.products[k])
            v["net_bn"] = v["sold_bn"] - v["inputs_bn"] - v["fees_bn"]
            if trade.processing and "freight" in trade.products[k]:
                trade.processing.arrive(self.case["year"], v)
            trade.previous[k] = v["sold_bn"]
            price = trade.products[k].get("unit_price")
            if self.policy.demand_led and price:
                v.update(unit_price=price, paid_units=v["sold_bn"] * 1e9 / price,
                         repeat_units=v["repeat_bn"] * 1e9 / price,
                         new_units=v["new_bn"] * 1e9 / price)
                if k in trade.orders:
                    # The quoted unit price applies to the residual market.
                    # Use each negotiated price for the named orders.
                    v["paid_units"] += v["market_paid_units"] - v["market_collected_bn"] * 1e9 / price
                    v["repeat_units"] += v["market_repeat_units"] - v["market_repeat_bn"] * 1e9 / price
                    v["new_units"] = v["paid_units"] - v["repeat_units"]
        if self.visitors:
            self.visitors.settle(flows[visitors.TRAVEL])
        if trade.book is not None:
            from .fieldwork import allocate

            self.field_previous, paid_orders = allocate(
                trade.book, self.case["year"], flows, self.field_previous
            )
            self.field_pending = paid_orders
            if self.visitors:
                routes = self.visitors.current
                renewals = fsum(route["repeat_bn"] for route in routes)
                if renewals:
                    share = flows[visitors.TRAVEL]["repeat_bn"] / renewals
                    for route in routes:
                        route["repeat_bn"] *= share
        self.programme_exports = (self.f["visitor_exports"] + self.f["digital_exports"]) / 12
        self.exports = (self.legacy + fsum(v["sold_bn"] for v in flows.values())) * MONTH
        self.inputs = (0.28 * self.legacy + fsum(v["inputs_bn"] for v in flows.values())) * MONTH
        self.fees = fsum(v["fees_bn"] for v in flows.values()) * MONTH
        if self.sourcing:
            self.sourcing.open(trade, flows)
        if self.shops:
            self.shops.open(self)
        if self.competition and self.competition.desk:
            self.competition.desk.open(self.competition)
        self.pool.open(trade, flows, self.policy, self.case["dividend_share"])
        self.lines.open(t)
        if self.policy.demand_led:
            self.lines.food = self.issuer.wants[0]
        review = {}
        if self.policy.continuity_rule:
            from .fx_continuity import construction_review, update

            prior = self.years[-1][0]
            rule = self.policy.continuity_rule
            if rule == "construction":
                estimate = construction_review(t, prior, prior.get("order_estimate_bn", 0), p.delay)
                review["order_estimate_bn"] = estimate
                prior = dict(prior, use_imports_bn=estimate, essential_gap_bn=0)
                rule = "phaseout"
            self.fx_targets.extend(update(
                rule, t, prior, hold=p.hold,
                kit=p.kit / 100, oil=self.oil, legacy=self.legacy,
            ))
        self.parent_sales = {k: v["sold_bn"] * MONTH * 1e6 for k, v in flows.items()}
        for month, physics in enumerate(self.physics, 1):
            if self.policy.flexible_power or self.policy.flexible_orders is not None:
                from .resilience import reschedule

                i = month - 1
                orders = self.policy.flexible_orders
                bid = orders[(self.t - 1) * 12 + i] if orders is not None else None
                extra = reschedule(physics, self.data.t["offpeak_gwh_y"] / 12,
                                   self.policy.flexible_power, self.production.gwh[i], plant * MONTH, uptime, bid)
                self.production.gwh[i] -= physics["shifted_gwh"]
                self.plant = plant * MONTH * uptime + extra
            self.months.append(self.month(month, physics))

        def annual(k):
            return fsum(m[k] for m, _ in self.months) / 1000

        self.last_orders = annual("ordinary_local_m") * 1000 / self.people
        if self.policy.basket_first:
            self.last_orders += fsum(m["current_issue_m"] / m["retail_price"]
                                     for m, _ in self.months) / self.people
        if t == 1:
            self.initial_orders = self.last_orders
        sourced = self.sourcing.close(self.months) if self.sourcing else {}
        city = free_city.annual(self.months) if self.city else {}
        investment = annual("investment_m")
        programme = annual("programme_capital_m")
        development = annual("venture_capital_m")
        industrial = annual("industrial_order_m") if self.industry else 0
        renewal = min(
            max(
                0, investment - programme - development - industrial - city.get("city_equity_bn", 0)
            ),
            self.upkeep / MONTH,
        )
        self.money.maintenance = renewal / (self.upkeep / MONTH) if self.upkeep else 1
        self.pool.close(self.money.maintenance)
        if self.relationships and self.relationships.outreach:
            self.relationships.plan_next(self.case["year"], flows)
        additional = annual("venture_exports_m")
        foreign = annual("venture_foreign_m")
        market_fx = annual("market_fx_m") if self.relationships else 0
        labour = {}
        if self.policy.dispatch_work:
            # The order signal has no cash value. Do not treat unused capacity
            # or pending purchases as deliveries, especially through an FX shock.
            home_gap = fsum(
                min(m["unstaffed_capacity_m"],
                    max(0, m["ordinary_orders_m"] - m["ordinary_filled_m"])
                    + m["real_shortage_m"]
                    + max(0, m["family_orders_m"] - m["family_issue_m"]) / m["retail_price"])
                for m, _ in self.months
            ) / 1000
            labour = dict(staff_home_gap_bn=home_gap, staff_export_gap_bn=staff_export_gap,
                          staffing_gap_bn=home_gap + staff_export_gap)
        if self.accommodation:
            review.update(interim_use_bn=annual("interim_use_m"), interim_issue_bn=annual("interim_issue_m"),
                          interim_reused_bn=annual("interim_reused_m"), interim_paid_bn=annual("interim_paid_m"),
                          total_issue_bn=annual("total_issue_m"))
        return dict(
            **labour,
            **(dict(market_fx_bn=market_fx, market_local_bn=annual("market_local_m"))
               if self.relationships else {}),
            annual_real_gdp_bn=annual("goods_and_services_va_m"),
            annual_real_consumption_bn=annual("private_use_m") + annual("public_use_m"),
            public_bn=annual("public_use_m"),
            inventory_bn=0,
            opening_adjustment_bn=0,
            **review,
            investment_bn=investment,
            industrial_order_bn=industrial,
            sales_investment_bn=annual("sales_investment_m"),
            sales_machinery_bn=annual("sales_machinery_m"),
            programme_capital_bn=programme,
            basket_short_months=sum(m["guarantee_gap_m"] > 1e-7 for m, _ in self.months),
            wallet_unfilled_bn=annual("ordinary_orders_m") - annual("ordinary_filled_m"),
            wallet_orders_bn=annual("ordinary_orders_m"),
            fallback_orders_bn=fsum(m.get("basket_fallback_m", 0) for m, _ in self.months) / 1000,
            payroll_netted_bn=fsum(m.get("payroll_netted_m", 0) for m, _ in self.months) / 1000,
            upkeep_bn=self.upkeep / MONTH,
            renewal_paid_bn=renewal,
            export_stock_bn=self.pool.cost,
            common_export_stock_bn=self.pool.cost * self.pool.share,
            export_margin_bn=self.pool.margin,
            owner_accrual_bn=self.pool.accrued,
            lease_bn=annual("lease_m"),
            common_dividend_bn=annual("common_dividend_m"),
            owner_due_bn=self.pool.due / 1000,
            food_orders_bn=annual("food_orders_m"),
            automated_bn=annual("automated_m"),
            food_rebate_bn=annual("food_rebate_m"),
            food_cost_gain_bn=annual("food_cost_gain_m"),
            unpaid_claims_bn=self.unpaid / 1000,
            producer_cash_bn=self.firm_cash / 1000,
            experiences_bn=fsum(h["experiences_m"] for h in self.residents.groups) / 1000,
            resident_savings_bn=self.state["hh_savings"] / 1000,
            local_order_bn=annual("local_order_m"),
            household_unmet_bn=annual("household_unmet_m"),
            protected_use_bn=START_USE
            * self.people
            / (OPEN.pop * 1e6)
            * (1 + p.floorGain / 100) ** t,
            exports_bn=annual("exports_m") - self.oil,
            legacy_bn=self.legacy,
            oil_bn=self.oil,
            programme_exports_bn=self.programme_exports / MONTH,
            **sourced,
            inputs_bn=annual("imported_inputs_m"),
            venture_exports_bn=additional,
            venture_foreign_bn=foreign,
            venture_tax_bn=annual("venture_tax_paid_m"),
            venture_capital_bn=development,
            venture_trial_bn=annual("venture_trial_m"),
            venture_research_bn=annual("venture_research_m"),
            venture_creators_bn=annual("venture_creator_paid_m"),
            **city,
            fees_bn=self.fees / MONTH + foreign + city.get("city_service_imports_bn", 0) + market_fx,
            net_exports_bn=(self.exports + self.programme_exports - self.inputs - self.fees) / MONTH
            + additional
            - foreign - market_fx
            + city.get("city_exports_bn", 0)
            - city.get("city_service_imports_bn", 0)
            + sourced.get("source_export_saving_bn", 0),
            imports_bn=annual("imports_m"),
            trade_bn=annual("exports_m") - annual("imports_m"),
            capital_imports_bn=annual("capital_imports_m"),
            use_imports_bn=annual("use_imports_m"),
            closing_fx_bn=self.state["fx"] / 1000,
            supplier_bn=supplier,
            replaced_bn=annual("replaced_m"),
            domestic_capacity_bn=annual("domestic_capacity_m"),
            unstaffed_capacity_bn=annual("unstaffed_capacity_m"),
            utilisation_limit=uptime,
            treasury_oil_bn=annual("oil_m"),
            guarantee_bn=annual("guarantee_m"),
            issued_bn=annual("issued_m"),
            real_issue_bn=annual("additional_local_m"),
            nominal_purchases_bn=annual("actual_purchases_m"),
            retired_bn=annual("retired_m"),
            issue_stock_bn=self.issuer.stock / 1000,
            living_gap_bn=annual("living_gap_m"),
            denied_bn=annual("denied_m"),
            **(
                {
                    k + "_bn": annual(k + "_m")
                    for k in (
                        "resident_distribution",
                        "partnership",
                        "partnership_local",
                        "partnership_foreign",
                        "partnership_domestic",
                        *prosperity.PURPOSES,
                    )
                }
                if self.policy.prosperity
                else {}
            ),
            uncollected_bn=sum(v["uncollected_bn"] for v in flows.values()),
        )

    def service_access(self, physics, paid, payroll_cover, supplied=1):
        anchor = self.data.a["household"]
        connection = min(anchor["water_connection"], anchor["grid_connection"])
        wet = 1 - physics["water_short_mm3"] / physics["water_need_mm3"]
        if self.policy.care_staffing:
            # Prior commissioned, occupied-home upgrades go first to premises
            # lacking connections. Irrigation deficits are separate.
            connection = self.contracts.connection
            wet = 1 - physics["municipal_short_mm3"] / max(1e-12, physics["municipal_need_mm3"])
        return (
            min(self.service_target, paid)
            * self.policy.staff
            * payroll_cover
            * supplied
            * physics["essential_ratio"]
            * wet
            * connection
        )

    def budget(self, pay, month, physics, service_fx):
        """Post collected receipts, continuing obligations and a distinct income floor."""
        d, s, rule = self.data, self.state, self.policy
        g, f, plan = d.g, self.f, self.plan
        gross = self.oil * MONTH
        due = gross * 0.92 * rule.oil_share
        receipt = self.oil_due if rule.remittance_lag else due
        pay("reserve oil proceeds", "firms", "oil payable", due)
        pay("oil receipts", "oil payable", "central", receipt)
        self.oil_due += due - receipt
        # Collect tax on net sales after a provision for export plant wear.
        exported = max(0, self.exports - self.inputs - self.fees - self.export_upkeep * MONTH)
        levy = exported * rule.export_tax + f["tax"] / 12
        self.export_levy = levy
        pay("export and programme tax", "firms", "central", levy)
        pay("domestic sales tax", "tax payable", "central", self.tax_due)
        if self.venture_tax:
            pay("venture export tax", "tax payable", "central", self.venture_tax)
        tax = self.tax_due + levy + self.venture_tax
        if rule.gateway:
            # Importers settle last month's cleared home-market invoices in IQD.
            pay("ordinary customs duty", "firms", "central", self.gateway.duty_due)
            tax += self.gateway.duty_due
        lease = self.pool.due if self.pool.lease else 0
        distribution = self.pool.due - lease
        if lease:
            pay("public lease", "owner payable", "central", lease)
        if distribution:
            pay("export equity distribution", "owner payable", "households", distribution)
        revenue = receipt + tax + lease
        interest = s["debt"] * s["rate"] / 12
        bills = dict(
            interest=interest,
            services=self.service,
            pensions=g["pensions"] / 12,
            transfers=g["transfers"] / 12,
            salary=g["salary"] / 12,
        )
        committed = {
            k: plan[k] / 12 for k in ("capital", "training", "overlap", "protection", "contract")
        }
        obligations = sum(bills.values()) + sum(committed.values())
        entitlement = self.residents.entitlement
        recurring = max(0, tax + lease - obligations - s["arrears"])
        bridge = rule.feedback and rule.receipt_bridge and rule.remittance_lag
        secured_due = self.receipt_advance
        room = max(0, revenue - obligations - s["arrears"] - secured_due)
        care = {}
        if "care" in rule.provision:
            # No forecast sales or anticipated borrowing. When surplus exists
            # all existing bills, including payroll, can be paid in full.
            deferred = rule.care_after_opening and not self.factory_open
            care = dict(care_room_m=0 if deferred else room, extra_care_m=0)
            if care["care_room_m"]:
                preview = care | {"salary_m": bills["salary"]}
                amount = self.contracts.deliver(
                    self,
                    physics,
                    preview,
                    self.service_access(physics, self.service, 1),
                    service_fx,
                    preview=True,
                )
                hire = preview.get("care_hire_pay_m", 0)
                require(amount + hire <= room + 1e-6, "unfunded care supplement")
                if rule.care_staffing:
                    care["care_hire_pay_m"] = hire
                bills["salary"] += hire
                obligations += hire
                room -= hire
                recurring = max(0, recurring - hire)
                care["extra_care_m"] = amount
                bills["services"] += amount
                obligations += amount
                room = max(0, room - amount)
                recurring = max(0, recurring - amount)
        # In the default system collected surplus retires outstanding money.
        # It never limits the release of new domestic purchasing power.
        fiscal = rule.issue_mode == "treasury"
        accessible = max(0, self.issuer.stock - self.money.saved)
        retire = min(room, accessible) if not fiscal else 0.0
        credit = min(room, entitlement) if fiscal else 0.0
        # Missed instalments survive as separate claims. Paying an old claim
        # raises wallet cash but cannot retroactively repair a failed month.
        catchup = min(self.unpaid, room - credit) if fiscal else 0.0
        cash = treasury(
            d,
            s,
            self.case,
            plan,
            f,
            appropriation=(receipt, revenue, obligations + credit + catchup + retire),
            receivable=self.oil_due if bridge else 0, secured_due=secured_due,
        )
        self.receipt_advance = cash.secured
        pay("term funding", "depositors", "banks", cash.bank_in)
        pay("loss provision", "banks", "loss reserve", cash.losses)
        pay("refinancing and draw", "banks", "central", cash.due + cash.net)
        pay("principal", "central", "banks", cash.due)
        pay("contingency draw", "contingency", "central", cash.draw)
        pay("contingency deposit", "central", "contingency", cash.deposit)
        pay("retire digital IQD", "central", "IQD issuer", retire)
        pay("guaranteed IQD", "central", "households", credit)
        pay("prior guarantee", "central", "households", catchup)
        for k, value in committed.items():
            pay(k, "central", "households" if k == "protection" else "firms", value)
        available = sum(bills.values()) + cash.old - cash.unpaid
        require(available >= -1e-6, "unfunded programme commitments")
        paid, prior = {}, {}
        recipients = dict(interest="banks", services="firms")
        for k, bill in bills.items():
            paid[k] = min(bill, max(0, available))
            available -= paid[k]
            pay(k, "central", recipients.get(k, "households"), paid[k])
        for k, bill in bills.items():
            prior[k] = min(max(0, available), self.arrears[k])
            available -= prior[k]
            self.arrears[k] += bill - paid[k] - prior[k]
            pay("prior " + k, "central", recipients.get(k, "households"), prior[k])
        require(abs(sum(self.arrears.values()) - cash.unpaid) < 1e-6, "unpaid commitments")
        pay("new credit", "banks", "firms", cash.advance)
        pay("credit repayment", "firms", "banks", cash.repayment)
        pay("credit interest", "firms", "banks", f["credit_service"] / 12)
        s["loans"] += cash.advance - cash.repayment
        self.backpay = self.residents.arrears(
            self.claims,
            (self.case["year"], month),
            catchup,
            bills,
            paid,
            prior,
        )
        for k in ("salary", "pensions", "transfers"):
            require(abs(self.claims.balance[k] - self.arrears[k]) < 1e-6, "unmatched prior " + k)
        history = sum(prior[k] for k in ("salary", "pensions", "transfers"))
        return cash, dict(
            crude_m=gross,
            oil_cost_m=gross * 0.08,
            oil_due_m=self.oil_due,
            **(
                dict(
                    receipt_draw_m=cash.secured,
                    receipt_repaid_m=secured_due,
                    receipt_interest_m=secured_due * s["rate"] / 12,
                    treasury_rate=s["rate"],
                    opening_contingency_m=cash.buffer,
                )
                if bridge
                else {}
            ),
            oil_m=receipt,
            oil_allocated_m=due,
            oil_retained_m=gross * 0.92 - due,
            tax_m=tax,
            venture_tax_paid_m=self.venture_tax,
            revenue_m=revenue,
            lease_m=lease,
            common_dividend_m=distribution,
            resident_distribution_m=0,
            obligations_m=cash.obligations,
            interest_m=paid["interest"],
            salary_m=paid["salary"],
            salary_gap_m=bills["salary"] - paid["salary"],
            pensions_m=paid["pensions"],
            transfers_m=paid["transfers"],
            service_target_m=self.service_target,
            service_paid_m=paid["services"],
            services_m=paid["services"],
            service_gap_m=bills["services"] - paid["services"],
            service_order_m=bills["services"] - g["services"] / 12,
            **care,
            cancelled_m=0,
            extra_paid_m=max(0, paid["services"] - g["services"] / 12),
            service_arrears_m=self.arrears["services"],
            old_services_settled_m=prior["services"],
            prior_support_m=history + catchup,
            salary_catchup_m=prior["salary"],
            salary_arrears_m=self.arrears["salary"],
            financing_m=cash.gap,
            guarantee_due_m=entitlement,
            guarantee_m=credit,
            treasury_credit_m=credit,
            public_retired_m=retire,
            retirement_room_m=room,
            opening_arrears_m=cash.old,
            guarantee_gap_m=entitlement - credit,
            recurring_room_m=recurring,
            guarantee_arrears_m=self.unpaid,
            guarantee_catchup_m=catchup,
            debt_m=s["debt"],
            arrears_m=cash.unpaid,
            delayed_m=max(0, cash.unpaid - cash.old),
            arrears_paid_m=sum(prior.values()),
            contingency_m=s["buffer"],
            principal_m=cash.due,
            gross_borrowing_m=cash.due + cash.net,
            credit_m=s["loans"] + d.credit,
            bank_cash_m=s["bank_cash"],
            bank_open_m=cash.bank_open,
            bank_funding_m=cash.bank_in,
            bank_loss_m=cash.losses,
            new_credit_m=cash.advance,
            repaid_credit_m=cash.repayment,
            working_credit_m=s["loans"],
            debt_residual=s["debt"]
            - cash.debt
            + cash.unpaid
            - cash.old
            + cash.draw
            - cash.gap
            - cash.deposit,
            bank_residual=cash.bank_open
            + cash.bank_in
            + cash.repayment
            - cash.losses
            - cash.advance
            - cash.net
            - s["bank_cash"],
        )

    def month(self, month, physics):
        d, s, plan, f, ai = self.data, self.state, self.plan, self.f, self.ai
        rule, p = self.policy, self.p
        ledger, balances = {}, Counter()

        def pay(item, source, target, amount):
            require(item not in ledger and amount >= -1e-7, "invalid payment " + item)
            ledger[item] = (source, target, amount)
            balances[source] -= amount
            balances[target] += amount

        loans = s["loans"]
        opening_wallet = sum(h["balance_m"] for h in self.residents.groups)
        exports = self.oil * MONTH + self.exports + self.programme_exports
        pay("export receipts", "external", "firms", exports)
        # Reserve contracted imports before clearing household and capital bids.
        capital = (plan["capital"] + plan["renewal"] + ai["renewal"]) / 12
        machinery = (plan["imports"] + ai["renewal"]) / 12
        operations = (ai["fx"] + f["operating_fx"]) / 12 + self.operating_fx
        equipment = plan["equipment"]
        equipment_fx = equipment["imported"] * equipment["rival_usd"] / 12e6
        external_cost = self.oil * MONTH * 0.08 + self.inputs + self.fees
        protected = external_cost + machinery + operations + equipment_fx
        available = s["fx"] + exports - protected
        # Do not consume later months' input contracts on the first order.
        available -= max(0, protected - exports) * (12 - month)
        if available < -1e-6:
            raise InputShortfall(
                f"{self.case['year']}-{month:02d} needs an additional USD {-available:.3f}m "
                "to cover protected production inputs",
                period=f"{self.case['year']}-{month:02d}", fx_gap_m=-available,
            )
        require(available >= -1e-6, "invalid production input balance")
        priced = rule.service_plan and rule.service_plan["order_fx"]
        cash, r = self.budget(pay, month, physics, 0 if self.strict else max(0, available))
        if rule.gateway:
            r["customs_paid_m"] = self.gateway.duty_due
        if rule.flexible_power or rule.flexible_orders is not None:
            # Actual scheduled use earns the utility tariff once, in IQD.
            r["shift_invoice_m"] = physics["shifted_gwh"] * d.t["grid_usd_kwh"]
            pay("off-peak electricity", "firms", "grid operators", r["shift_invoice_m"])
        pay("renewal contributions", "firms", "replacement fund", f["renewal_deposit"] / 12)
        pay("renewal purchases", "replacement fund", "firms", plan["renewal"] / 12)
        pay("reserve deposit", "firms", "operating reserves", f["reserve"] / 12)
        pay("reserve use", "operating reserves", "firms", f["draw"] / 12)
        pay("AI equipment provision", "firms", "host renewal fund", ai["levy"] / 12)
        pay("AI equipment replacement", "host renewal fund", "firms", ai["renewal"] / 12)
        pay(
            "domestic AI costs",
            "firms",
            "digital providers",
            (ai["cost"] - ai["fx"] - ai["levy"]) / 12,
        )
        pay("citizen distribution", "firms", "households", f["citizen"] / 12)
        pay("employee distribution", "firms", "households", f["worker"] / 12)

        if self.production:
            pay(
                "grid and task service",
                "firms",
                "technology providers",
                self.operating_cost - self.operating_fx,
            )
        service_order = 0 if priced else r["services_m"] * d.p["service_import_share"]
        service_room = 0 if self.strict else max(0, available)
        service_fx = service_room if priced else min(service_order, service_room)
        payroll_cover = r["salary_m"] / max(1e-9, r["salary_m"] + r["salary_gap_m"])
        direct = self.service_access(physics, r["services_m"], payroll_cover,
                                     service_fx / service_order if service_order else 1)
        if self.production:
            direct = self.contracts.deliver(self, physics, r, direct, service_fx)
            if priced:
                service_order = r["contract_bid_fx_m"]
                service_fx = r["contract_fx_m"]
        available -= service_fx
        public = (
            r["services_m"]
            + r["salary_m"]
            + (plan["contract"] + plan["training"] + plan["overlap"]) / 12
        )
        # Administration is produced by public staff. Domestic programme work
        # and provider purchases compete with other uses of fitted plant.
        local = self.plant - (capital - machinery) - (public - r["salary_m"] - service_fx)
        require(local >= -1e-6, "insufficient plant for contracted work")
        # Contracted services already have their own payroll. Only the
        # residual plant competes for unfilled private shifts.
        missing_shifts = local * (1 - self.production.work_cover) if self.production else 0
        local -= missing_shifts
        pay("export costs", "firms", "external", external_cost)
        pay("programme machinery", "firms", "external", machinery)
        pay("provider imports", "firms", "external", operations + equipment_fx + service_fx)
        # Wage offers use prior sales and collected foreign income. The
        # consolidated producer cannot distribute an unsupported wage bill.
        private = max(
            max(0, self.exports - self.fees - self.inputs) * 0.25,
            self.previous_sales * 0.32
            + self.supplier_sales * 0.25
            + max(0, self.exports - self.fees - self.inputs) * 0.25
            + (self.job_delta + ai["wages"]) * d.p["wage_usd_y"] / 12e6,
        )
        # Private offers can be declined. An optional restart draws only
        # opening firm cash for otherwise unfunded maintenance work.
        wage = d.p["wage_usd_y"] / 12e6
        hire = r.get("care_hire_pay_m", 0)
        public_posts = min(self.offers, (r["salary_m"] + r["salary_gap_m"] - hire) / wage)
        private_posts = self.offers - public_posts
        offered = self.offers
        if self.production:
            # Pay is shared across shorter shifts. Required and supplied
            # positions are annual full-time equivalents, not people.
            public_posts *= 1 - self.production.public
            if r["reassigned_h"]:
                public_posts += r["reassigned_h"] * 12 / (self.production.hours * payroll_cover)
            public_posts += r.get("care_posts_fte", 0)
            offered = public_posts + private_posts * self.production.required_ratio
        willing = min(offered - public_posts, private_posts * self.take_up)
        available_pay = max(0, self.firm_cash + balances["firms"])
        private *= (
            min(1, willing / max(1e-9, offered - public_posts)) if self.production else self.take_up
        )
        restart = min(
            rule.restart_share * self.firm_cash,
            max(0, willing * wage - private),
            max(0, available_pay - private),
            max(0, local) * 0.05,
        )
        earned = min(private, available_pay) + restart
        scale = 1 - (1 - self.t / N) ** p.early
        kit = mix(0.5, p.kit / 100, scale)
        price = self.money.price
        rate = mix(0.139, p.invest / 100, min(1, self.t / 6))
        # Move a fraction of the six-year ramp towards its mean. The sum of
        # target rates is unchanged. Actual orders still need cash and plant.
        if rule.front_load and self.t <= 6:
            rate = mix(rate, mix(0.139, p.invest / 100, 3.5 / 6), rule.front_load["advance"])

        if self.t > 6 and rule.later_investment_pct is not None:
            rate = rule.later_investment_pct / 100

        def investment_target(output):
            return max(0, (rate * output - capital) / (1 - rate * (1 - kit)))

        reserved = booked = netted = wage_topup = 0.0
        if rule.basket_first:
            self.issuer.stocked = stock_value(
                rule.basket_stock, self.case["year"], month
            )
            # Hold operating renewals first. The resident order is independent
            # of wages. A quote cannot authorise payment until it is delivered.
            due = self.residents.basket(direct, price)
            room = max(0, local - self.upkeep * (1 - kit))
            if rule.invoice_payroll:
                # Only work already funded can back payroll netting. Assume
                # no complementary imports for this conservative first quote.
                staffed = public_posts * payroll_cover + min(willing, earned / wage)
                ratios = self.money.availability(rule, staffed, public_posts + willing, 1, 0, 0)
                certified = self.issuer.quote(due, room, ratios["ready_fraction"], price)
                wage_topup = min(max(0, willing * wage - earned),
                                 max(0, available_pay - earned) + certified * (1 - rule.sales_tax))
                earned += wage_topup
                netted = max(0, earned - available_pay)
                r.update(payroll_certified_m=certified, payroll_initial_ready=ratios["ready_fraction"],
                         payroll_initial_jobs=staffed, payroll_unit_m=wage,
                         payroll_open_cash_m=available_pay)
        paid_posts = public_posts * payroll_cover + min(willing, earned / wage)
        pay("private earnings", "firms", "households", earned)
        support = r["pensions_m"] + r["transfers_m"] + plan["protection"] / 12
        creators = self.portfolio.pay_creators(pay) if self.portfolio else 0
        if rule.prosperity:
            pay("resident distribution", "resident payable", "households", self.resident_due)
            r["resident_distribution_m"] = self.resident_due
        # This variable return comes from the local repair invoice already
        # paid to technology providers. It never funds the basic entitlement.
        benefit = self.production.return_m / 12 if self.production else 0
        r["technology_return_m"] = benefit
        if benefit:
            require(benefit <= balances["technology providers"] + 1e-7, "unfunded technology return")
            pay("Iraqi technology return", "technology providers", "households", benefit)
        if rule.basket_first:
            # Bound actual orders, not the entire stock of long-term savings.
            # A household cannot draw more than its balance or order more
            # than the basket plus discretionary spending and withdrawals.
            draws = rule.savings_rate if self.case["year"] >= rule.savings_from else 0
            receipts = max(0, balances["households"])
            max_orders = min(opening_wallet + receipts,
                             due + rule.spend_surplus * receipts + draws * opening_wallet) / price
            max_orders *= USE_IMPORTS + (1 - USE_IMPORTS) * rule.import_fallback
            possible = 0 if self.strict else min(max_orders, max(0, available))
            ratios = self.money.availability(rule, paid_posts, public_posts + willing, max_orders, possible, 0)
            readiness = ratios["ready_fraction"]
            booked = self.issuer.quote(due, room, readiness, price)
            reserved = booked / (price * readiness) if readiness else 0
            r.update(
                basket_first=1, basket_pool_m=room, basket_reserved_m=reserved,
                basket_booked_m=booked, basket_ready=readiness, payroll_netted_m=netted,
                payroll_topup_m=wage_topup,
            )
        requests = self.residents.orders(
            creators + earned + r["salary_m"] + f["worker"] / 12,
            support,
            r["guarantee_m"],
            f["citizen"] / 12 + r["common_dividend_m"] + self.resident_due + benefit,
            self.backpay,
            direct,
            self.case["year"],
            self.money.price,
            booked_share=booked / due if rule.basket_first and due else 0,
            open_cash=self.wallet_due, decline=self.wallet_choice == "decline",
        )
        if rule.monthly_iqd is None:
            # Production orders are priced after usable services are known.
            r["guarantee_due_m"] = self.residents.entitlement
        price = self.money.price
        demand = sum(requests) / price
        # Imported finished needs are bounded by orders, never by an automatic
        # share of surplus FX. Domestic capacity substitutes only where installed.
        contest = self.residents.open_orders / price
        paired = 0 if self.wallet_choice == "decline" else min(contest, max(0, demand - equipment_fx))
        chosen = paired * {"foreign": 1, "split": 0.5}.get(self.wallet_choice, 0)
        base = demand - paired
        replacement = min(self.supplier, max(0, USE_IMPORTS - p.domestic / 100) * base * scale)
        repair = min(f["substitution"] / 12, max(0, base * USE_IMPORTS - replacement))
        imported_need = max(equipment_fx, base * USE_IMPORTS - replacement - repair) + chosen
        limit = max(0, local - reserved)
        if rule.basket_first:
            # During factory installation, keep the domestic part of the
            # scheduled bids and the investment implied by confirmed sales.
            # The later cash, FX and commissioning tests still apply.
            launch = (self.industry.request(self.case["year"]) * (1 - rule.industry["import_share"])
                      if self.industry and not self.strict else 0)
            planned = investment_target(public + booked / price + capital + exports
                                        - protected - service_fx + self.supplier_sales) if launch else 0
            limit = max(0, limit - max(self.upkeep, planned) * (1 - kit) - launch)
        home = min(limit, max(0, demand - imported_need))
        fallback = max(0, demand - imported_need - home) * rule.import_fallback
        ordinary = max(0, imported_need - equipment_fx) + fallback
        if rule.basket_first:
            r["basket_fallback_m"] = fallback
        cleared = 0 if self.strict else min(ordinary, max(0, available))
        selected_imports = chosen * (cleared / ordinary) if ordinary else 0
        if rule.open_wallet:
            r.update(wallet_paid_m=self.wallet_due, wallet_choice=self.wallet_choice,
                     wallet_paired_m=paired, wallet_import_order_m=chosen, wallet_import_paid_m=selected_imports,
                     wallet_declined_m=contest if self.wallet_choice == "decline" else 0)
        local_order = self.processors.dispatch(
            self.case["year"], month, ordinary, cleared, limit - home if rule.basket_first else local - home
        )
        home += local_order
        denied = ordinary - cleared - local_order + service_order - service_fx
        missing = equipment["unmet"] * equipment["rival_usd"] / 12e6
        denied += missing
        purchases = min(demand, home + cleared + equipment_fx)
        production = self.lines.charge(
            home,
            min(physics["served_gwh"] / physics["load_gwh"], physics["process_water_ratio"]),
            rule,
        )
        rebate = production["food_rebate_m"]
        home -= rebate
        purchases -= rebate
        pay("household purchases", "households", "firms", purchases * price)
        pay("household imports", "firms", "external", cleared)
        self.money.trace(
            rule,
            r,
            pay,
            self.residents,
            requests,
            earned,
            purchases * price,
            home * price,
            self.issuer.stock,
        )
        r.update(
            self.money.availability(
                rule,
                paid_posts,
                public_posts + willing if self.production else offered,
                ordinary,
                cleared,
                local_order,
            )
        )
        r["retail_price"] = price

        # Fund investment from actual retained sales. A domestic purchase
        # moves cash to builders, who return it to the consolidated producer
        # as receipts for construction. The imported share leaves the economy.
        remaining = max(0, local - home - reserved)
        # Domestic supplier value retained in the preceding month grows
        # the investment base once. No expenditure or output is booked here.
        value = (
            public
            + purchases
            + capital
            + exports
            - protected
            - service_fx
            - cleared
            + self.supplier_sales
        )
        wanted = investment_target(value)
        # Reserve the tax on ordinary sales before allocating investment.
        # Withhold it once, together with tax on the new delivery below.
        funds = self.firm_cash + balances["firms"] - home * price * rule.sales_tax
        if rule.basket_first:
            # Net proceeds are included once in the monthly cash test.
            funds += booked * (1 - rule.sales_tax)
        debt_service = industrial = imported = draw = 0
        if self.industry:
            # Pay contractual service from cash and collected net earnings
            # after protecting operations and ordinary household imports.
            debt_service = self.industry.service(
                self.case["year"], min(exports - external_cost, available - cleared, funds), pay, r
            )
            funds -= debt_service
            available -= debt_service
        pending = 0
        if self.fx_targets is not None:
            # An end-of-month cash objective, never a second FX account.
            # Current contracts, resident orders, debt and renewal go first.
            target = self.fx_targets[(self.t - 1) * 12 + month - 1]
            held = min(target, max(0, available - cleared - self.upkeep * kit))
            r.update(continuity_target_m=target, continuity_held_m=held)
            available -= held
            pending = target - held
        other = max(0, min(wanted, remaining / (1 - kit), (available - cleared) / kit, funds))
        if self.industry:
            other, industrial, imported, draw = self.industry.order(
                self.case["year"],
                not self.strict,
                other,
                self.upkeep,
                kit,
                remaining,
                available - cleared,
                funds,
                protected + ordinary + service_order,
                pay,
                r,
            )
            available -= imported - draw
            remaining -= industrial - imported
            funds -= industrial - draw
            denied += min(
                r["industrial_deferred_m"] * self.policy.industry["import_share"],
                max(
                    0,
                    r["industrial_requested_m"] * self.policy.industry["import_share"]
                    - r["industrial_available_m"]
                    - draw,
                ),
            )
        idle = remaining - other * (1 - kit) + reserved
        if rule.prosperity:
            # Defer only uncommitted expansion, never maintenance or a launch contract.
            need = max(0, r["guarantee_due_m"] / price - idle)
            priority = rule.prosperity["priority_share"]
            if rule.preopening_priority is not None and not self.factory_open:
                priority = rule.preopening_priority
            deferred = min(
                max(0, other - self.upkeep) * priority, need / (1 - kit)
            )
            r["household_priority_m"] = deferred
            other -= deferred
            idle += deferred * (1 - kit)
        # Only delivered resident sales can enlarge the plan.
        issue = self.issuer.clear(month, rule, pay, r, idle, home)
        if rule.basket_first:
            require(issue + 1e-6 >= booked and netted <= booked * (1 - rule.sales_tax) + 1e-6,
                    "reserved basket was not delivered")
        real_issue = issue / price
        idle -= real_issue
        home += real_issue
        self.previous_sales = home * price
        self.tax_due = self.previous_sales * rule.sales_tax
        pay("sales tax withheld", "firms", "tax payable", self.tax_due)
        ordinary_orders = demand
        ordinary_paid = purchases * price
        ordinary_filled = purchases + rebate
        purchases += real_issue
        demand += real_issue
        r["guarantee_m"] += issue
        r["guarantee_gap_m"] = max(0, r["guarantee_due_m"] - r["guarantee_m"])
        # Annual customer contracts settle in December. Neither speculative
        # proceeds nor vacant slots can displace existing household orders.
        orders = []
        flexible = max(0, other - self.upkeep)
        if self.portfolio and month == 12:
            orders = self.portfolio.season(
                self.case["year"],
                pay,
                max(0, idle + flexible * (1 - kit)) * 1e6,
                max(0, self.firm_cash + balances["firms"] - other) * 1e6,
                max(0, available - cleared - other * kit) * 1e6,
                self.parent_sales,
                self.collection,
                rule.export_tax,
                ai["quality"] if self.case["spares_available"] else 0,
                self.strict,
            )

        for order in orders:
            if order["next_route"]:
                self.knowledge.add(order["team"] + "/" + order["next_route"])
            if order["research_route"]:
                self.knowledge.add("study/" + order["research_route"])

        def amount(*fields):
            return fsum(row[k + "_usd"] for row in orders for k in fields) / 1e6

        development = amount("development")
        running = amount("trial", "marketing", "production", "maintenance", "research")
        # Consolidated service providers pass through invoiced costs once.
        # No second sale or payroll credit is created by these allocations.
        if running + development:
            upkeep = amount("maintenance")
            pay("facility maintenance", "shared facilities", "maintenance suppliers", upkeep)
            pay(
                "facility delivery",
                "shared facilities",
                "local suppliers",
                running + development - upkeep,
            )
        additional = amount("exports")
        foreign = amount("foreign")
        self.venture_tax = amount("tax")
        # A paid pilot can bid for a slot otherwise used by discretionary
        # capital orders. Cancel the corresponding machine order as well.
        # Household deliveries, programme contracts and FX commitments stand.
        displacement = min(flexible, max(0, running + development - max(0, idle)) / (1 - kit))
        other -= displacement
        idle += displacement * (1 - kit) - running - development
        extra = 0.0
        if rule.responsive and rule.invest_sales:
            revised = investment_target(value + real_issue)
            funds = self.firm_cash + balances["firms"] - (industrial - imported)
            extra = max(
                0,
                min(
                    revised - wanted,
                    funds - other,
                    idle / (1 - kit),
                    (available - cleared - foreign) / kit - other,
                ),
            )
            wanted = revised
            other += extra
            idle -= extra * (1 - kit)
        if self.city:
            self.city.settle(self, month, physics, idle, earned, pay, r)
            idle -= r["city_suppliers_m"]
        partner_fx = 0
        if rule.prosperity:
            # Use opening savings only. No expected savings on optional
            # import substitution or future customer receipts finance this work.
            if rule.attainment and rule.attainment["tender"]:
                from .attainment import tender
                r["attainment_bid_m"] = tender(self.case["year"], self.people, self.gateway.available, rule.attainment)
            if "joint_bids_m" in rule.prosperity:
                r["joint_bid_m"] = rule.prosperity["joint_bids_m"][(self.t-1)*12+month-1]
            local_work, partner_fx, reassigned = prosperity.commission(
                rule.prosperity,
                r,
                pay,
                cash=min(self.firm_cash, self.firm_cash + balances["firms"] - other),
                fx=available - cleared - foreign - other * kit,
                bills=protected + service_order + cleared + other * kit + imported + foreign,
                idle=idle,
                flexible=max(0, other - self.upkeep - extra),
                experience=self.partnership_months,
                kit=kit,
                capacity=self.plant - missing_shifts,
                permitted=not self.strict
                and draw == 0
                and denied < 1e-7
                and r.get("bridge_interest_arrears_m", 0) + r.get("bridge_principal_arrears_m", 0)
                < 1e-7,
            )
            if partner_fx > 1e-7:
                self.partnership_months += 1
            other -= reassigned
            idle += reassigned * (1 - kit) - local_work
            public += local_work + partner_fx
            service_order += partner_fx
            service_fx += partner_fx
        # Keep protected orders and signed import contracts intact. Price
        # further production against the actual FX content of a local machine.
        if self.sourcing:
            if self.shops:
                self.shops.start_month(self.production, month - 1)
            hold = 0
            if rule.local_value:
                # Reserve only repeat household business before inviting optional
                # import replacement. It must still clear against the actual mix.
                repeat = rule.local_value["repeat"]
                if repeat == "always" or (repeat == "covered" and self.state["fx"] > r["partnership_floor_m"]):
                    hold = min(max(0, idle), self.previous_family, self.family_orders / price)
                r["repeat_hold_m"] = hold
            added = self.sourcing.clear(
                r,
                idle,
                self.supplier,
                replacement,
                other * kit,
                cleared - selected_imports,
                not self.strict,
                kit=kit,
                unfunded=min(wanted, funds) - other - displacement,
                foreign_cash=available - cleared - foreign - other * kit - partner_fx,
                repeat_hold=hold, pending=pending, renewal=max(0, self.upkeep - other),
                water=physics["farm_mm3"],
                service=r.get("service_tool_bid_m", 0),
                import_machines=bool(rule.technology_progress and rule.technology_progress["procurement"] == "import_all"),
                foreign_systems=self.production.system_offer_m / 12
                if rule.technology_progress and rule.technology_progress["procurement"] == "import_systems"
                else None,
            )
            if self.shops:
                self.shops.finish_month(self.production, month - 1, r, physics)
            if rule.local_service_tools or rule.routine_tools:
                self.contracts.tools.settle(r, self.contracts.by_id, rule.sourcing)
                service_fx -= r["source_service_saving_m"]
                service_order -= r["source_service_saving_m"]
            other += added
            idle -= r["source_saved_m"] + added * (1 - kit)
            r["source_prior_sales_m"] = self.supplier_sales
            self.supplier_sales = r["source_saved_m"]
            for item, redirected in (
                ("export costs", r["source_factory_m"] + r["source_business_m"]),
                ("household imports", r["source_household_m"]),
                ("provider imports", r["source_service_m"]),
            ):
                payer, recipient, original = ledger[item]
                require(redirected <= original + 1e-6, "sourcing exceeded invoice")
                ledger[item] = payer, recipient, original - redirected
                balances[payer] += redirected
                balances[recipient] -= redirected
        caught = Counter()
        if rule.family_orders is not None:
            further = self.issuer.expand(
                month, pay, r, idle, max(0, self.unpaid), self.family_orders
            )
            caught = self.claims.settle(
                (self.case["year"], month), "guarantee", 0, r["claim_issue_m"], {}
            )
            self.previous_family = r["family_issue_m"] / price
            volume = further / price
            idle -= volume
            home += volume
            purchases += volume
            demand += volume
            self.previous_sales += further
            tax = further * rule.sales_tax
            r["family_sales_tax_m"] = tax
            self.tax_due += tax
            pay("family sales tax withheld", "firms", "tax payable", tax)
        required, gap = self.residents.deliver(
            requests, ordinary_paid, direct, rebate * price,
            issue, price, caught, r["family_issue_m"], benefit
        )
        self.unpaid += r["guarantee_gap_m"] - r["guarantee_catchup_m"]
        self.residents.record_shortfall(
            self.claims, (self.case["year"], month), r["guarantee_gap_m"]
        )
        require(
            abs(self.claims.balance["guarantee"] - self.unpaid) < 1e-6, "unmatched resident claims"
        )
        r["guarantee_arrears_m"] = self.unpaid
        if r["guarantee_gap_m"] > 1e-7 and self.first_deficit is None:
            self.first_deficit = f"{self.case['year']}-{month:02}"
        require(
            abs(balances["IQD issuer"] + r["issued_m"] - r["retired_m"]) < 1e-6, "issuer liability mismatch"
        )
        pay("capital order", "firms", "builders", other)
        pay("domestic construction", "builders", "firms", other * (1 - kit))
        if self.sourcing:
            pay("Iraqi machinery", "builders", "firms", r["source_machines_m"])
            pay("raw materials for local orders", "firms", "external", r["source_raw_m"])
            pay(
                "specialist components for local orders",
                "firms",
                "external",
                r["source_advanced_m"],
            )
        pay(
            "machinery imports", "builders", "external", other * kit - r.get("source_machines_m", 0)
        )
        city_capital = r.get("city_equity_m", 0)
        remitted = r.get("city_returns_m", 0)
        capital_fx = machinery + kit * other + imported + r.get("city_build_imports_m", 0)
        capital_fx -= r.get("source_machine_saving_m", 0)
        room = max(0, remaining + reserved - real_issue - running - development)
        denied += max(
            0,
            min(wanted, room / (1 - kit), funds) * kit
            - (available - cleared - foreign)
            - r.get("source_extra_capital_m", 0) * kit,
        )
        cleared -= r.get("source_household_saving_m", 0)
        external_cost -= r.get("source_export_saving_m", 0)
        protected -= r.get("source_export_saving_m", 0)
        use_fx = operations + service_fx + equipment_fx + cleared
        if rule.gateway:
            # Only the household final-import proxy. Bonded inputs and investment enter free.
            self.gateway.duty_due = cleared * rule.gateway["duty"]
            r["customs_due_m"] = self.gateway.duty_due
        selling_cost = foreign + r.get("city_service_imports_m", 0)
        if self.relationships:
            # No launch on projected exports or an equipment loan. Only
            # available cash after this month's firm and FX commitments.
            market_fx = self.relationships.commission(
                self, r, month, available - cleared - foreign - other * kit - partner_fx,
                min(self.firm_cash, self.firm_cash + balances["firms"] - draw - cash.advance), pay
            )
            selling_cost += market_fx
        imports = use_fx + external_cost + capital_fx + selling_cost
        exports += additional + r.get("city_exports_m", 0)
        financing = draw - debt_service + city_capital - remitted
        income = 0
        if rule.outward:
            if month == 12:
                income = outward.income(rule.outward, self.case["year"], self.years)
            pay("income from overseas holdings", "external", "firms", income)
            r.update(outward_income_m=income, outward_purchase_m=0)
        closing = cash.fx + exports - imports + financing + income
        require(closing >= -1e-6, "foreign currency overdrawn")
        s["fx"] = max(0, closing)
        free = balances["firms"] + partner_fx - cash.advance - f["draw"] / 12
        eligible = self.pool.reserve(pay, free)
        if rule.prosperity:
            # Reserve only current operating cash left after the export
            # owners' claim. Pay it next month, equally per resident.
            protected_cash = 0
            deduction = 0
            if self.handover:
                # Use opening supplier cash after existing invoices, payroll,
                # equipment borrowing and prior claims. Nothing is issued here.
                liquidity = max(0, self.firm_cash + min(0, free - self.pool.due - partner_fx - draw)
                                - earned - s["loans"])
                protected_cash = self.handover.settle(
                    self, month, pay, r, earned,
                    f["citizen"] / 12 + r["common_dividend_m"] + self.resident_due + benefit,
                    liquidity, (wage, public_posts, private_posts, willing, paid_posts),
                )
                closing += r["personal_conversion_m"]
                s["fx"] = max(0, closing)
                # Free cash already reflects operating costs, imports, actual
                # investment and loan service. Reserve unpaid replacement too.
                renewal_gap = max(0, self.upkeep - other)
                # Outstanding worker rights and late debt service suspend
                # optional distributions, including releases from old cash.
                r["senior_unpaid_m"] = r["worker_senior_m"] + r.get("bridge_interest_arrears_m", 0)
                deduction = draw + partner_fx + protected_cash + renewal_gap
                if rule.gateway:
                    deduction += self.gateway.tuition(month, free - self.pool.due - deduction, pay, r)
                r.update(worker_cash_m=protected_cash, worker_liquidity_m=liquidity,
                         renewal_reserve_m=renewal_gap, return_deduction_m=deduction)
            distributable = max(0, free - self.pool.due - deduction)
            if self.handover:
                if r["senior_unpaid_m"] > 1e-7:
                    distributable = 0
                r.update(net_productive_m=distributable, dividend_rate=self.resident_rate,
                         dividend_reserved_m=self.resident_rate * distributable)
            self.resident_due = self.resident_rate * distributable
            # Reuse only opening retained cash still available after this
            # month's deficits, principal, payroll and contracted import cover.
            # This is a domestic liquidity provision. It cannot generate FX.
            months = rule.industry["cover_months"] if rule.industry else 1
            reserve = earned + s["loans"]
            before = self.firm_cash + min(0, free - self.pool.due - partner_fx - draw) - protected_cash
            # Only the expected imported component of an optional distribution
            # competes with equipment principal and the existing cover policy.
            # The transfer is paid next month. For feedback use one observed
            # import cycle plus outstanding principal and overdue interest.
            cover = imports * (1 if rule.feedback else months) + r.get("bridge_debt_m", 0)
            if rule.feedback:
                cover += r.get("bridge_interest_arrears_m", 0)
                # Next year's export default screen uses the most recent
                # settled obligations, independently in each currency.
                self.export_reserves = cover, reserve
            room = max(0, closing - cover) / USE_IMPORTS
            liquid = max(0, before - reserve)
            # A distribution is an ordinary wallet receipt next month. Reprice
            # uncommitted, ready domestic output only, after the last order.
            spare = max(0, min(idle * r["ready_fraction"] * price,
                               r["ready_local_m"] * price - r["issued_m"]))
            queue = max(0, ordinary_orders - ordinary_filled) * price
            if rule.retained_payout is None:
                target = max(0, spare - queue - self.unpaid) if self.unpaid < 1e-7 else 0
            else:
                target = rule.retained_payout * liquid
            if self.handover and r["senior_unpaid_m"] > 1e-7:
                target = 0
            released = min(room, target, liquid)
            r.update(release_space_m=spare, release_queue_m=queue, release_target_m=target)
            r.update(producer_open_m=self.firm_cash, producer_reserve_m=reserve,
                     producer_available_m=before, retained_release_m=released,
                     producer_fx_cover_m=cover)
            if self.handover:
                seller_inputs = self.inputs - r.get("source_export_saving_m", 0)
                seller_fx = self.exports - seller_inputs - self.fees
                r.update(seller_collected_m=self.exports, seller_inputs_m=seller_inputs,
                         seller_fees_m=self.fees, seller_shortfall_m=max(0, -seller_fx))
                self.handover.gains(r, production, price, self.resident_due,
                                    max(0, free - self.pool.due - draw - partner_fx), earned,
                                    max(0, seller_fx), self.resident_rate)
                r["export_payroll_iqd_m"] = r["export_payroll_exchange_m"] * self.data.fx
            self.resident_due += released
            pay("earmark resident distribution", "firms", "resident payable", self.resident_due)
            r["resident_due_m"] = self.resident_due
        # Contracted sellers can redeem previously circulating IQD. Protect
        # opening working cash, household savings, payroll, all commitments
        # and owner allocations. Do not redeem a loan or this month's issue.
        retained = max(0, balances["firms"] - cash.advance - f["draw"] / 12 - draw)
        untagged = max(0, r["issue_open_m"] - r["tracked_open_m"]
                       - r["public_retired_m"] - r["tracked_wages_m"])
        redeemed = min(untagged, retained, r["further_issue_m"] * (1 - rule.sales_tax) * rule.family_return)
        if rule.open_wallet:
            # Redirect eligible old supplier cash once. Catch-up orders do not qualify.
            eligible_return = min(redeemed, r["family_issue_m"] * (1 - rule.sales_tax) * rule.family_return)
            self.wallet_due = eligible_return * rule.open_wallet["share"]
            redeemed -= self.wallet_due
            pay("open wallet allocation", "firms", "resident payable", self.wallet_due)
            self.resident_due += self.wallet_due
            r.update(wallet_due_m=self.wallet_due, wallet_share=rule.open_wallet["share"])
        if rule.family_return:
            pay("family supplier redemption", "firms", "IQD issuer", redeemed)
        self.issuer.stock -= redeemed
        r.update(family_enabled=int(rule.family_orders is not None),
                 family_retired_m=redeemed, family_return=rule.family_return,
                 family_retained_m=retained, issue_stock_m=self.issuer.stock,
                 retired_m=r["retired_m"] + redeemed)
        if self.accommodation:
            # Additional serviced premises are dedicated to housing. They
            # cannot supply generic production or back a second family issue.
            public += self.accommodation.settle(self, month, other, price, pay, r)
        closing_wallet = sum(h["balance_m"] for h in self.residents.groups)
        require(
            abs(closing_wallet - opening_wallet - balances["households"]) < 1e-6,
            "wallet cash discrepancy",
        )
        s["hh_savings"] = closing_wallet
        investment = capital + other + development + industrial + city_capital
        va = public + purchases + investment + exports - imports
        r.update(
            **production,
            free_operating_m=max(0, free),
            eligible_margin_m=eligible,
            owner_due_m=self.pool.due,
            foreign_returns_m=remitted,
            exports_m=exports,
            imports_m=imports,
            reserves_m=s["fx"],
            opening_fx_m=cash.fx,
            fees_m=self.fees + selling_cost,
            venture_exports_m=additional,
            venture_foreign_m=foreign,
            venture_capital_m=development,
            venture_running_m=running,
            venture_trial_m=amount("trial"),
            venture_research_m=amount("research"),
            venture_creator_paid_m=creators,
            venture_creator_due_m=amount("creator"),
            venture_tax_due_m=self.venture_tax,
            venture_reserve_m=fsum(team.reserve for team in self.portfolio.teams.values()) / 1e6
            if self.portfolio
            else 0,
            imported_inputs_m=self.inputs - r.get("source_export_saving_m", 0),
            machinery_m=machinery,
            operating_imports_m=operations,
            equipment_imports_m=equipment_fx,
            capital_imports_m=capital_fx,
            use_imports_m=use_fx,
            household_imports_m=cleared,
            service_import_order_m=service_order,
            equipment_gap_m=missing,
            essential_gap_m=ordinary
            - cleared
            - local_order
            - r.get("source_household_saving_m", 0)
            + service_order
            - service_fx
            + missing,
            service_imports_m=service_fx,
            other_investment_m=other,
            sales_investment_m=extra,
            sales_machinery_m=extra * kit,
            investment_rate=rate,
            machinery_share=kit,
            investment_m=investment,
            programme_capital_m=capital,
            deferred_investment_m=wanted - other,
            denied_m=denied,
            protected_m=protected,
            import_orders_m=imports + denied,
            blocked_m=ordinary - local_order + service_order + missing if self.strict else 0,
            household_order_m=ordinary,
            local_order_m=local_order,
            household_unmet_m=ordinary
            - cleared
            - local_order
            - r.get("source_household_saving_m", 0),
            substitution_m=repair,
            replaced_m=replacement,
            digital_exports_m=f["digital_exports"] / 12,
            oil_volume=self.case["oil_volume"],
            oil_price=self.case["oil_price"],
            private_use_m=purchases,
            public_use_m=public,
            goods_and_services_va_m=va,
            domestic_capacity_m=self.plant - missing_shifts,
            unstaffed_capacity_m=missing_shifts,
            home_delivered_m=home,
            idle_m=idle,
            venture_reallocated_m=displacement,
            actual_purchases_m=purchases * price,
            unfilled_orders_m=demand - purchases - rebate,
            household_gap_m=self.residents.cash_short + (demand - purchases - rebate) * price,
            unmet_survey_m=self.residents.cash_short,
            savings_m=closing_wallet,
            savings_draw_m=max(0, opening_wallet - closing_wallet),
            savings_orders_m=self.residents.savings_orders,
            savings_spent_m=self.residents.savings_spent,
            opening_wallet_m=opening_wallet,
            household_cash_change_m=balances["households"],
            firm_cash_change_m=balances["firms"],
            required_m=required,
            living_gap_m=gap,
            direct_service_m=direct,
            missed_service_m=self.service_target - direct,
            contract_paid_m=plan["contract"] / 12,
            offered_jobs=offered,
            conventional_jobs=self.offers,
            labour_dispatch=int(self.production is not None),
            task_upkeep_m=self.operating_cost,
            task_imports_m=self.operating_fx,
            accepted_jobs=public_posts + willing,
            paid_jobs=paid_posts,
            restart_m=restart,
            wage_short_m=max(0, private - earned),
            private_earnings_m=earned,
            cash_residual=fsum(balances.values()),
            government_residual=balances["central"],
            credit_residual=s["loans"] - loans - cash.advance + cash.repayment,
            goods_residual=va + imports - purchases - public - investment - exports,
            fx_residual=s["fx"] - cash.fx + imports - exports - financing - income - r.get("personal_conversion_m", 0),
        )
        self.firm_cash += balances["firms"]
        if self.firm_cash < -1e-6 and rule.feedback:
            raise InputShortfall(
                f"{self.case['year']}-{month:02d} needs an additional USD {-self.firm_cash:.3f}m "
                "equivalent in domestic producer cash to settle existing obligations",
                period=f"{self.case['year']}-{month:02d}",
            )
        require(self.firm_cash >= -1e-6, "producer liquidity exhausted")
        self.money.close(r, rule, ordinary_orders, ordinary_filled)
        r["firm_cash_m"] = self.firm_cash
        return r, ledger

    def close(self, y, activities, uses):
        if self.production:
            self.contracts.close(y)
        self.issuer.close_year(
            y["tooling_bn"] - y["plant_paid_bn"] - y.get("dedicated_bn", 0),
            y["domestic_capacity_bn"], uses, adapt=self.policy.family_tooling
        )
        if self.policy.forward_tools:
            from .resilience import retool

            retool(self, y, uses)
        if self.portfolio:
            self.portfolio.observe(activities, y["automation_bn"])
        # A commissioned processor reduces a specific foreign bill. Adjust
        # those invoices before posting. Never create a receipt for a saving.
        if y["local_input_saving_bn"]:
            from .resources import BILLS

            released = 0
            for month, (m, entries) in enumerate(self.months, 1):
                saved = parts = returns = 0
                for line in self.processors.current:
                    if line["month"] != month:
                        continue
                    channel = line["channel"]
                    label = BILLS[channel]
                    src, dest, amount = entries[label]
                    gross = line["displaced_m"]
                    require(gross <= amount + 1e-7, "processor exceeded foreign invoice")
                    entries[label] = (src, dest, max(0, amount - gross))
                    change = line["saving_m"]
                    parts += line["imported_parts_m"]
                    returns += line["remitted_m"]
                    saved += change
                    if channel == "asset":
                        key = "local_capital_saving_m"
                        m["capital_imports_m"] -= change
                        src, dest, bill = entries["domestic construction"]
                        entries["domestic construction"] = (src, dest, bill + gross)
                    elif channel == "use":
                        key = "local_use_saving_m"
                        m["use_imports_m"] -= change
                        m["household_imports_m"] -= change
                    else:
                        key = "local_export_saving_m"
                        m["imported_inputs_m"] -= change
                        m["protected_m"] -= change
                    m[key] = m.get(key, 0) + change
                entries["processor parts"] = ("firms", "external", parts)
                m["imports_m"] -= saved
                m["import_orders_m"] -= saved
                m["goods_and_services_va_m"] += saved
                m["processor_pending_m"] = released
                m["processor_returns_m"] = returns
                m["opening_fx_m"] += released
                released += saved - returns
                m["reserves_m"] += released
                m["firm_cash_m"] += released
                m["foreign_returns_m"] += returns
                m["firm_cash_change_m"] += saved - returns
                entries["foreign returns"] = ("firms", "external", returns)
            self.state["fx"] += released
            self.firm_cash += released
        y["foreign_returns_bn"] += y.get("city_returns_bn", 0)
        if self.policy.prosperity and "mature_share" in self.policy.prosperity:
            y["resident_share"] = self.resident_rate
        if self.policy.outward:
            outward.close(self, y)
        external.separate(y, [m for m, _ in self.months])
        if self.policy.delivery_records is not None:
            from .fx_continuity import close_year

            self.closed_fx.extend(close_year(y, [m for m, _ in self.months]))
        y.update(producer_cash_bn=self.firm_cash / 1000)
        y.update(
            activity_queue_m=sum(v["capacity_queue_m"] for v in activities.values()),
            activity_unfunded_m=sum(v["unfunded_m"] for v in activities.values()),
        )

    def summary(self, summary, records, groups):
        summary.update(
            common_dividend_m=fsum(m["common_dividend_m"] for m in records),
            export_claim_m=self.pool.cost * self.pool.share * 1000,
            lease_m=fsum(m["lease_m"] for m in records),
            food_rebate_m=fsum(m["food_rebate_m"] for m in records),
        )
        if self.accommodation:
            summary.update(interim_issue_m=fsum(m["interim_issue_m"] for m in records),
                           interim_reused_m=fsum(m["interim_reused_m"] for m in records),
                           interim_paid_m=fsum(m["interim_paid_m"] for m in records),
                           total_issue_m=fsum(m["total_issue_m"] for m in records))
        living_test(
            summary,
            records,
            groups,
            self.policy,
            self.data.fx,
            self.data.p["national"]["annual_basket_usd_resident"],
        )
        summary.update(
            first_deficit=self.first_deficit,
            funded_extra_m=sum(r["extra_paid_m"] for r in records),
            deferred_programme_m=self.ceiling - self.data.p["annual_ceiling_m"],
            unallocated_programme_m=summary["legacy"],
        )
