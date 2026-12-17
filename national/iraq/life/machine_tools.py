"""Match the paid precision-tool lots to the six Iraqi machine suppliers.

Capital in constant 2024 USD bn, operating flows in USD m. Tool hours are
productive spindle time, separate from workers' hours or AI task equivalents.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import fsum

from engine.technology import capability
from inputs.transition import require
from .catalogue import check
from .competition import LINES
from .productivity import dispatch

MACHINES = tuple(line for line in LINES if line.order == "machines")
TOOLS = next(line for line in MACHINES if line.name == "Precision machine tools")
DRIVES = next(line for line in MACHINES if line.name == "Electrical drives and cooling")
SPEC = capability.PRODUCTS["machinery"]
MODES = ("import", "assemble", "manufacture", "independent")


def terms():
    return dict(procurement="managed", anticipate=True, priority=True, machining=1.0)


def validate(rule):
    require(isinstance(rule, dict) and rule.keys() == terms().keys(), "machine tool settings")
    require(rule["procurement"] in ("import", "assembly", "managed"), "precision tool procurement")
    require(check(rule["machining"], "machining requirement") > 0, "missing machining requirement")
    for k in ("anticipate", "priority"):
        require(type(rule[k]) is bool, "invalid tooling choice")


def split(rule, local, drives, control):
    # Match complementary invoices without reusing drive deliveries. A drive
    # and a tool are different goods, each measured against its own order.
    paired = min(local, drives) if rule["procurement"] == "managed" else 0
    return {
        "import": 1 - local,
        "assemble": local - paired,
        "manufacture": paired * (1 - control),
        "independent": paired * control,
    }


def recipe(rule, kit):
    # Reference bill derived from the existing parity cost, the staged
    # machinery fraction and the unweighted precision line in the catalogue.
    tools = 1.5 * kit * TOOLS.pct / 100 * rule["machining"]
    drives = 1.5 * kit * DRIVES.pct / 100
    return tools, drives


def hours_per_m(rule, kit):
    return recipe(rule, kit)[0] * SPEC["quantity"] * 1e6 / SPEC["capital_m"]


def life(mode):
    return round(SPEC["life"] * capability.ROUTES[mode]["life"])


@dataclass
class Lot:
    year: int
    mode: str
    rated: float
    tools: float

    def service(self, year, world):
        # Same route and age losses as the adaptive machinery study.
        age = year - self.year - 1
        require(0 <= age < life(self.mode), "machine outside service life")
        return capability.service_fraction("machinery", self.mode, world, age)[0]


def target(rule, current, prior):
    if not rule["anticipate"] or prior is None:
        return current
    return max(0, current + (current - prior))


class MachineWorks:
    def __init__(self, rule):
        self.rule = rule
        self.stock = defaultdict(list)
        self.prior = {}
        self.rows = []

    def open(self, book):
        self.year = book.case["year"]
        self.kit = book.p.kit / 100
        require(self.kit > 0, "machine shops need a positive equipment fraction")
        # Change the capital quote as well as the physical bill. Do not
        # charge the reference precision component twice.
        for k in MACHINES:
            book.competition.prices[k] += (self.rule["machining"] - 1) * self.kit * TOOLS.pct / 100
        self.tested = {}
        if book.trials and "machines" in book.trials.groups:
            self.tested = {k: book.trials.offer(k.name, self.year)[0] for k in MACHINES}
        self.peak = 0.0
        self.hours_per_m = hours_per_m(self.rule, self.kit)
        self.world = book.production.world
        self.stats = {}
        # Spread opening stock over the year. An import disruption can affect
        # existing equipment even when a replacement order has already been paid.
        for k in MACHINES:
            lots = self.stock[k]
            active = Counter()
            hours = power = water = 0.0
            for lot in lots:
                factor = lot.service(self.year, self.world)
                units = lot.tools * 1000 / SPEC["capital_m"] * factor
                active[lot.mode] += units * SPEC["quantity"] * 1000 / self.hours_per_m
                hours += units * SPEC["quantity"] * 1e6
                power += (
                    units
                    * SPEC["gwh"]
                    * capability.ROUTES[lot.mode]["power"]
                    * max(1, self.world["heat"] ** 0.2)
                )
                water += units * SPEC["mm3"]
            capacity = fsum(active.values())
            self.stats[k] = dict(
                hours_per_m=self.hours_per_m,
                available_bn=capacity,
                available_h=hours,
                full_gwh=power,
                full_mm3=water,
                **{mode + "_capacity_bn": active[mode] for mode in MODES},
                tool_h=0.0,
                power_gwh=0.0,
                water_mm3=0.0,
                utility_short_bn=0.0,
            )
        tech = book.production
        water = fsum(tech.water)
        # Preserve the water already contracted for running the grid and tasks.
        self.free_water = max(0, 1 - (tech.supply["mm3"] + tech.ops["mm3"]) / water) if water else 0

    def start_month(self, tech, i):
        self.requested_gwh = self.used_hours = 0.0
        self.gwh = self.start_gwh = max(0, tech.gwh[i])
        self.mm3 = self.start_mm3 = tech.water[i] * self.free_water

    def fill(self, line, offer):
        s = self.stats[line]
        annual = s["available_bn"] * 1000
        if not annual:
            return 0.0
        offer = min(offer, annual / 12)
        self.requested_gwh += s["full_gwh"] * offer / annual
        fraction = min(
            offer / annual,
            self.gwh / s["full_gwh"] if s["full_gwh"] else 1,
            self.mm3 / s["full_mm3"] if s["full_mm3"] else 1,
        )
        power = s["full_gwh"] * fraction
        water = s["full_mm3"] * fraction
        self.gwh = max(0, self.gwh - power)
        self.mm3 = max(0, self.mm3 - water)
        s["power_gwh"] += power
        s["water_mm3"] += water
        s["tool_h"] += s["available_h"] * fraction
        self.used_hours += s["available_h"] * fraction
        s["utility_short_bn"] += max(0, offer - annual * fraction) / 1000
        return annual * fraction

    def finish_month(self, tech, i, r, physics):
        gwh = self.start_gwh - self.gwh
        water = self.start_mm3 - self.mm3
        self.peak = max(self.peak, self.requested_gwh)
        tech.shop_peak = self.peak
        tech.gwh[i] -= gwh
        tech.water[i] -= water
        dispatch(physics, gwh)
        physics["withdrawn_mm3"] += water
        physics["consumed_mm3"] += water
        physics["water_need_mm3"] += water
        physics["spill_mm3"] -= water
        r.update(
            shop_tool_h=self.used_hours,
            shop_requested_gwh=self.requested_gwh,
            shop_power_gwh=gwh,
            shop_water_mm3=water,
            shop_available_gwh=self.start_gwh,
            shop_available_mm3=self.start_mm3,
        )

    def prepare(self, competition, y, wear):
        self.bids = {}
        for k in MACHINES:
            retained = []
            retired = 0
            for lot in self.stock[k]:
                lot.rated *= wear
                lot.tools *= wear
                if lot.year + life(lot.mode) == self.year:
                    retired += lot.rated
                else:
                    retained.append(lot)
            self.stock[k] = retained
            competition.stock[k] = fsum(lot.rated for lot in retained)
            requested = competition.orders[k]
            self.bids[k] = target(self.rule, requested, self.prior.get(k))
            self.prior[k] = requested
            self.stats[k].update(retired_bn=retired, forecast_bn=self.bids[k])
        # Keep the grid and AI share of the same machinery invoices out of
        # the two component lots available to equip the new machine lines.
        pool = y["source_machines_orders_bn"]
        free = max(0, 1 - y["task_grid_equipment_bn"] / pool) if pool else 0
        self.tool_bill, self.drive_bill = recipe(self.rule, self.kit)
        self.room = min(
            competition.orders[TOOLS] * free / self.tool_bill,
            competition.orders[DRIVES] * free / self.drive_bill,
        )

    def priority(self, k):
        return self.rule["priority"] and k in (TOOLS, DRIVES)

    def accept(self, k, price):
        return (
            self.room > 0
            and self.tool_bill + self.drive_bill <= 1.5 * price
            and (k != TOOLS or self.rule["procurement"] != "import")
        )

    def close(self, competition, y, source):
        lines = {r["line"]: r for r in competition.records[-len(LINES) :]}

        def share(k):
            return competition.filled[k] / competition.orders[k] if competition.orders[k] else 0

        local = min(1, share(TOOLS))
        routes = split(self.rule, local, min(1, share(DRIVES)), y["managed_share"])
        component = source["raw_share"] + source["advanced_share"]
        for k in MACHINES:
            record = lines[k.name]
            installed = record["installed_next_bn"]
            tools = installed * self.tool_bill
            drives = installed * self.drive_bill
            for mode, part in routes.items():
                if installed * part > 0:
                    self.stock[k].append(Lot(self.year, mode, installed * part, tools * part))
            s = self.stats[k]
            usage = competition.filled[k] / s["available_bn"] if s["available_bn"] else 0
            local_work = usage * fsum(s[m + "_capacity_bn"] for m in MODES if m != "import")
            built = tools * local
            local_drives = drives * share(DRIVES)
            self.rows.append(
                dict(
                    year=self.year,
                    line=k.name,
                    area=k.area,
                    requested_bn=competition.orders[k],
                    delivered_bn=competition.filled[k],
                    made_on_iraqi_tools_bn=local_work,
                    **s,
                    capital_bn=record["capital_bn"],
                    installed_next_bn=installed,
                    hardware_bn=tools + drives,
                    hardware_fx_bn=tools + drives - (built + local_drives) * (1 - component),
                    tool_orders_bn=tools,
                    tool_local_bn=built,
                    tool_import_bn=tools - built,
                    tool_parts_bn=built * component,
                    tool_fx_bn=tools - built + built * component,
                    drive_orders_bn=drives,
                    drive_local_bn=local_drives,
                    **{m + "_next_bn": installed * routes[m] for m in MODES},
                )
            )


def verify(policy, kit, years, bids, months, rows):
    """Reconstruct the plants from paid prior awards and reconcile both supplier lots."""
    from iraq.audit import equal
    from .productivity import terms as inputs

    rule = policy.machine_tools
    source = policy.sourcing
    parts = source["raw_share"] + source["advanced_share"]
    _, worlds, _ = inputs()
    world = worlds["defaults"]
    names = {k.name for k in MACHINES}
    orders = {(b["year"], b["line"]): b for b in bids if b["line"] in names}
    keyed = {(r["year"], r["line"]): r for r in rows}
    require(
        len(rows) == len(keyed) == len(names) * len(years) and orders.keys() == keyed.keys(),
        "missing or duplicate machine supplier",
    )
    require(len(months) == len(years) * 12, "machine operating months")
    tool_rate, drive_rate = recipe(rule, kit)
    prior = defaultdict(list)
    for i, y in enumerate(years):
        year = y["year"]
        world = world | worlds["events"][policy.technology_path].get(str(year), {})
        period = months[12 * i : 12 * i + 12]
        tools = orders[year, TOOLS.name]
        drives = orders[year, DRIVES.name]

        def ratio(bid):
            return bid["filled_bn"] / bid["requested_bn"] if bid["requested_bn"] else 0

        if rule["procurement"] == "import":
            equal("precision imports", tools["filled_bn"] + tools["capital_bn"], 0)
        routes = split(rule, ratio(tools), ratio(drives), y["managed_share"])
        held = y["task_grid_equipment_bn"]
        pool = y["source_machines_orders_bn"]
        unassigned = max(0, 1 - held / pool) if pool else 0
        group = [keyed[year, k.name] for k in MACHINES]
        for component, invoice in (("tool", tools), ("drive", drives)):
            for field, bill in (("orders", "requested"), ("local", "filled")):
                allocated = fsum(r[component + "_" + field + "_bn"] for r in group)
                require(
                    allocated <= invoice[bill + "_bn"] * unassigned + 1e-7, "equipment invoice reused"
                )
        for m in period:
            for resource in ("gwh", "mm3"):
                used = m["shop_" + ("power_gwh" if resource == "gwh" else "water_mm3")]
                require(
                    -1e-8 <= used <= m["shop_available_" + resource] + 1e-7, "unavailable shop utilities"
                )
            equal(
                "machine output from hours",
                m["shop_tool_h"],
                m["dedicated_machines_m"] * hours_per_m(rule, kit),
            )
        for field in ("power_gwh", "water_mm3", "tool_h"):
            equal(
                "metered " + field,
                fsum(r[field] for r in group),
                fsum(m["shop_" + field] for m in period),
            )
        wear = 1 - 0.05 * (1 - min(1, y["renewal_paid_bn"] / y["upkeep_bn"])) if y["upkeep_bn"] else 1
        for r in group:
            name = r["line"]
            b = orders[year, name]
            for key, ref in (
                ("delivered", "filled"),
                ("requested", "requested"),
                ("capital", "capital"),
                ("installed_next", "installed_next"),
            ):
                equal("paid " + key, r[key + "_bn"], b[ref + "_bn"])
            last = orders.get((year - 1, name), {}).get("requested_bn")
            equal("order forecast", r["forecast_bn"], target(rule, b["requested_bn"], last))
            installed = b["installed_next_bn"]
            required = installed * tool_rate
            motors = installed * drive_rate
            equal("tool purchase", r["tool_orders_bn"], required)
            equal("drive purchase", r["drive_orders_bn"], motors)
            equal("local tools", r["tool_local_bn"], required * ratio(tools))
            equal("local drives", r["drive_local_bn"], motors * ratio(drives))
            equal("foreign tools", r["tool_import_bn"], required * (1 - ratio(tools)))
            equal("foreign parts", r["tool_parts_bn"], r["tool_local_bn"] * parts)
            equal("tool FX", r["tool_fx_bn"], r["tool_import_bn"] + r["tool_parts_bn"])
            equal("machine bill", r["hardware_bn"], required + motors)
            equal(
                "net machine FX",
                r["hardware_fx_bn"],
                r["tool_fx_bn"] + motors - (1 - parts) * r["drive_local_bn"],
            )
            require(r["hardware_bn"] <= r["capital_bn"] + 1e-7, "unfunded machine hardware")
            active = Counter()
            retired = power = 0
            for entry in prior[name]:
                start, mode, qty = entry
                route = capability.ROUTES[mode]
                age = year - start - 1
                require(0 <= age < life(mode), "expired tools operating")
                performance = capability.service_fraction("machinery", mode, world, age)[0]
                active[mode] += qty * performance
                power += qty * performance * route["power"]
                entry[2] *= wear
                if year - start == life(mode):
                    retired += entry[2]
            prior[name] = [v for v in prior[name] if year - v[0] < life(v[1])]
            for mode in MODES:
                equal("surviving " + mode, r[mode + "_capacity_bn"], active[mode])
                equal("new " + mode, r[mode + "_next_bn"], installed * routes[mode])
                if installed * routes[mode]:
                    prior[name].append([year, mode, installed * routes[mode]])
            available = fsum(active.values())
            units = tool_rate * 1000 / SPEC["capital_m"]
            equal("retirement", r["retired_bn"], retired)
            equal("operating capacity", r["available_bn"], available)
            equal("conforming hours per million", r["hours_per_m"], hours_per_m(rule, kit))
            equal("hours available", r["available_h"], available * units * SPEC["quantity"] * 1e6)
            equal(
                "full shop power",
                r["full_gwh"],
                power * units * SPEC["gwh"] * max(1, world["heat"] ** 0.2),
            )
            equal("full shop water", r["full_mm3"], available * units * SPEC["mm3"])
            require(
                r["delivered_bn"] + r["utility_short_bn"] <= available + 1e-6
                and r["utility_short_bn"] >= -1e-7,
                "overworked machinery",
            )
            usage = r["delivered_bn"] / available if available else 0
            equal(
                "local machine origin",
                r["made_on_iraqi_tools_bn"],
                usage * (available - active["import"]),
            )
            equal("productive hours", r["tool_h"], r["delivered_bn"] * 1000 * hours_per_m(rule, kit))
            equal("machine power", r["power_gwh"], usage * r["full_gwh"])
            equal("machine water", r["water_mm3"], usage * r["full_mm3"])
