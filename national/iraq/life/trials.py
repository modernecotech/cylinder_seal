"""Paid acceptance and dated expansion lots for the national procurement replay.

Receipts describe completed tests outside the forward accounts. They are never
posted to national revenue. The reviewer must authenticate the underlying records.
"""

from collections import defaultdict
from math import fsum

from engine.technology.tasks import TASKS
from inputs.transition import require
from .catalogue import check
from .fieldwork import record, unique
from .markets import identity
from .machine_tools import MACHINES
from .technology_progress import family

LINES = {line.name: "machines" for line in MACHINES} | {k: family(k) for k in TASKS}
RESOURCES = ("hours", "kwh", "water_m3", "imports_usd")
FIELDS = """line facility supplier buyer unit test_ref capacity_ref trial_ref repeat_ref
    trial_year repeat_year review_year order_year accepted repair_passed"""
MEASURES = """tested_units accepted_units repeat_units collected_usd repeat_usd
    local_cost_usd warranty_usd operator_hours hours kwh water_m3 imports_usd
    reserved_units reserved_hours reserved_kwh reserved_water_m3 reserved_imports_usd"""


def evaluate(row, group):
    """A dated expansion bid can use only the demonstrated rate and reserved inputs."""
    record(row, FIELDS + " " + MEASURES)
    line = row["line"]
    require(isinstance(line, str) and LINES.get(line) == group, "unknown trial line or family")
    for key in ("supplier", "buyer", "facility", "unit"):
        identity(row[key])
    for key in ("accepted", "repair_passed"):
        require(type(row[key]) is bool, "trial decision")
    start = check(row["trial_year"], "trial year", 1, 2049, integer=True)
    repeat = check(row["repeat_year"], "repeat year", start, 2049, integer=True)
    review = check(row["review_year"], "review year", repeat, 2049, integer=True)
    year = check(row["order_year"], "order after review", max(review + 1, 2027), 2050, integer=True)
    for key in MEASURES.split():
        check(row[key], key)
    require(row["tested_units"] > 0 and row["hours"] > 0, "missing throughput measurement")
    require(row["accepted_units"] <= row["tested_units"], "more accepted units than tested")
    if line in TASKS:
        require(row["unit"] == TASKS[line]["unit"], "wrong task unit")
    accepted = row["accepted_units"]
    margin = row["collected_usd"] - row["local_cost_usd"] - row["imports_usd"] - row["warranty_usd"]
    # Modelled physical task units per conventional hour come from the existing
    # task definitions. Reviewer and operator time is charged against accepted work.
    frequency = TASKS[line]["units"] if line in TASKS else None
    yield_share = (
        (accepted - row["operator_hours"] * frequency) / row["tested_units"] if frequency else 0
    )
    bounds = {"contract": row["reserved_units"]}
    for k in RESOURCES:
        if row[k]:
            bounds[k] = accepted * row["reserved_" + k] / row[k]
    limiting = min(bounds, key=bounds.get)
    units = bounds[limiting]
    failures = []
    if not row["accepted"] or not accepted:
        failures.append("acceptance")
    if not row["collected_usd"]:
        failures.append("collection")
    if not row["repeat_units"] or not row["repeat_usd"]:
        failures.append("repeat")
    if not row["repair_passed"]:
        failures.append("repair")
    if frequency and yield_share <= 0:
        failures.append("no net time saved")
    if not units:
        failures.append(limiting)
    if failures:
        capacity = 0
    elif frequency:
        capacity = units / frequency
    else:
        price = min(row["collected_usd"] / accepted, row["repeat_usd"] / row["repeat_units"])
        capacity = units * price / 1e9
    check(capacity, "supported capacity")
    return dict(
        year=year,
        line=line,
        family=group,
        decision=", ".join(failures) or "eligible",
        binding_input=limiting,
        accepted_per_h=accepted / row["hours"],
        accepted_share=accepted / row["tested_units"],
        kwh_per_accepted=row["kwh"] / accepted if accepted else None,
        water_m3_per_accepted=row["water_m3"] / accepted if accepted else None,
        foreign_inputs_per_accepted_usd=row["imports_usd"] / accepted if accepted else None,
        repair_passed=row["repair_passed"],
        warranty_usd=row["warranty_usd"],
        # A first production trial may cost more than its price. Leave the
        # financing decision to the normal domestic procurement rules.
        trial_margin_usd=margin,
        capacity=capacity,
        unit="annual task hours" if frequency else "annual USD bn",
        net_share=max(0, yield_share),
    )


class TrialBook:
    """An omitted family keeps its scenario assumptions. An empty list admits no new lots."""

    def __init__(self, rule):
        require(
            isinstance(rule, dict) and rule and rule.keys() <= set(LINES.values()),
            "invalid trial families",
        )
        self.groups = set(rule)
        self.rows = []
        self.lots = defaultdict(list)
        self.sources, self.facilities = set(), set()
        for group, entries in rule.items():
            require(isinstance(entries, list), "trial register must be a list")
            for row in entries:
                item = evaluate(row, group)
                for k in ("test_ref", "trial_ref", "repeat_ref", "capacity_ref"):
                    unique(self.sources, row[k])
                # One facility identifier denotes one separately metered line.
                key = identity(row["facility"]), item["year"]
                require(key not in self.facilities, "facility-year already reserved")
                self.facilities.add(key)
                self.rows.append(item)
                self.lots[item["line"], item["year"]].append(item)

    def offer(self, line, year):
        lots = self.lots.get((line, year), ())
        capacity = fsum(r["capacity"] for r in lots)
        quality = fsum(r["capacity"] * r["net_share"] for r in lots) / capacity if capacity else 0
        return capacity, quality


def verify(policy, shops, tasks):
    """Independently compare awards and realised savings with previously accepted lots."""
    book = TrialBook(policy.production_trials)
    history = defaultdict(list)
    for r in shops:
        if "machines" in book.groups:
            available, _ = book.offer(r["line"], r["year"])
            require(0 <= r["installed_next_bn"] <= available + 1e-9, "unsupported machine award")
    if {"ai", "robotics"} & book.groups:
        from .technology_progress import offers

        for r in tasks:
            line, year = r["task"], r["year"]
            if family(line) not in book.groups:
                continue
            available, quality = book.offer(line, year)
            require(0 <= r["orders_h"] <= available + 1e-6, "unsupported task award")
            active = [(qty, share) for expiry, qty, share in history[line] if expiry >= year]
            total = fsum(qty for qty, _ in active)
            rate = fsum(qty * share for qty, share in active) / total if total else 0
            require(r["saved_h"] <= rate * r["attempt_h"] + 1e-5, "unproven time saving")
            life = offers(policy.technology_progress, year)[line]["life"]
            history[line].append((year + life, r["orders_h"], quality))
    return book.rows
