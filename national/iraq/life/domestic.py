"""Paid projects enter service only at delivery. Activity revenue is a subset of use."""

from collections import defaultdict
from . import housing
from .catalogue import (
    WORKS,
    FORMATS,
    OPEN,
    DESIGN,
    HH,
    N,
    POP,
    mix,
    counts,
    residents,
    cohorts,
    settings,
)
import json
from pathlib import Path

FAMILY_SHARE = 171813982599982 / 247052733225465
# Power connections are priced separately by the energy engine.
NETWORK_WORKS = {"roads", "rail", "transit", "sanitation", "factories", "food", "digital"}
AGES = json.loads((Path(__file__).resolve().parents[2] / "inputs" / "anchors.json").read_bytes())[
    "census"
]["ages"]


def requirements(p):
    end = cohorts(p, AGES)[POP["end"]]
    return dict(
        residents=end["residents_m"],
        households=end["households_m"],
        children=end["ages"][0],
        working=end["ages"][1],
        older=end["ages"][2],
    )


class Places:
    def __init__(self, p, housing_plan=None):
        self.p = p
        self.housing_plan = housing_plan
        self.stock = (OPEN.pop / HH - p.gap) * 1e6
        self.started = defaultdict(float)
        self.active = defaultdict(float)
        self.value = defaultdict(float)
        self.queue = defaultdict(float)
        self.costs = defaultdict(float)
        self.cement = None
        if housing_plan and "cement" in housing_plan:
            from .housing_cement import Cement

            self.cement = Cement(housing_plan["cement"])
        self.pipeline = None
        if housing_plan and "pipeline" in housing_plan:
            from .housing_pipeline import Pipeline

            self.pipeline = Pipeline(housing_plan["pipeline"], self)
        self.targets = {w["id"]: w["quantity"] for w in WORKS}
        self.targets["repairs"] = min(p.recover, p.gap) * 1e6
        if self.pipeline:
            self.targets["repairs"] = min(self.targets["repairs"], max(0, p.gap*1e6 - self.pipeline.available))
        if p.resizeServices:
            needs, base = requirements(p), requirements(settings("medium"))
            for key, assets in DESIGN["demand_links"].items():
                for asset in assets:
                    self.targets[asset] *= needs[key] / base[key]
            for f in FORMATS:
                self.targets[f["site"]] *= needs["residents"] / base["residents"]
            if not p.flow:
                self.targets["schools"] *= needs["children"] / base["children"]
        if p.flow and (p.resize or p.resizeServices):
            # The 2050 ages 6–17 sensitivity uses 2033–44 births.
            self.targets["schools"] *= sum(counts(p, t)[0] for t in range(7, 19)) / (
                12 * POP["births"]
            )
        for f in FORMATS:
            self.targets[f["site"]] *= p.venues / 100

    def goal(self, t):
        return residents(self.p, t)["households_m"] * 1.04e6

    def factory_limit(self, t):
        if not self.p.outputPerMetre:
            return float("inf")
        ready = self.active["factories"] + self.queue["factories", t]
        return ready * self.p.operatingCoverage / 100 * self.p.outputPerMetre / 1e9

    def lead(self, w, t):
        offer = housing.tender(self.housing_plan, t) if w["id"] == "homes" else None
        return (int(offer["years"]) if offer else w["lag"]) + self.p.delay

    def price(self, w, t):
        offer = housing.tender(self.housing_plan, t) if w["id"] == "homes" else None
        if offer:
            return offer["unit_usd"] * (1 - offer["annual_saving"]) ** (OPEN.year + t - offer["first"])
        p = self.p
        return (p.price * 1000 if w["id"] == "homes" else w["cost"]) * (
            1 - p.learning / 100 * min(1, p.robot / 12)
        ) ** max(0, t - 1)

    def network_bids(self, t, earlier=0, *, social_year=None):
        """Price new starts in USD bn. Count work under construction against the target."""
        bids = {}
        for w in WORKS:
            k = w["id"]
            social = social_year is not None and k in ("schools", "clinics", "campuses", "beds")
            if k not in NETWORK_WORKS and not social:
                continue
            lag = w["lag"] + self.p.delay
            remaining = max(0, self.targets[k] - self.started[k])
            # Mobilise over the construction lead time. Spread any backlog over
            # the remaining start dates, including the last on-time start.
            finish = social_year - POP["start"] if social else N - earlier
            slots = max(1, finish - lag - t + 1)
            qty = remaining / slots * min(1, t / max(1, lag))
            bids[k] = qty * self.price(w, t) / 1e9
        return bids

    def shelter_bids(self, t, coverage):
        """Quote only shortages remaining at delivery, net of orders in the pipeline."""
        if self.housing_plan:
            return housing.bids(self, t, coverage)
        specs = housing.STANDARD
        retire = self.p.retire / 100
        future = self.stock * (1 - retire - (1 - coverage) * 0.01)
        bids = {}
        for year in range(t, t + max(w["lag"] for w in specs.values()) + self.p.delay + 1):
            if year > t:
                future *= 1 - retire
            future += self.queue["homes", year] + self.queue["repairs", year]
            for key in ("repairs", "homes"):
                w = specs[key]
                if year != t + w["lag"] + self.p.delay:
                    continue
                shortage = max(0, residents(self.p, year)["households_m"] * 1e6 - future)
                if key == "repairs":
                    shortage = min(shortage, max(0, self.targets[key] - self.started[key]))
                bids[key] = shortage * self.price(w, t) / 1e9
                future += shortage
        return bids

    def closing_stock(self, t, coverage):
        retired = self.stock * (self.p.retire / 100 + (1 - coverage) * 0.01) if t else 0
        return self.stock + (self.queue["homes", t] + self.queue["repairs", t] - retired)

    def step(self, t, demo, capital, coverage, *, works_share=None, housing_priority=None,
             network=None):
        p = self.p
        network = network or {}
        shelter = self.shelter_bids(t, coverage) if "homes" in network else {}
        retired = self.stock * (p.retire / 100 + (1 - coverage) * 0.01) if t else 0
        if self.housing_plan:
            self.targets["repairs"] += retired * self.housing_plan["recovery"]
        carried = {}
        if self.pipeline and t:
            carried = self.pipeline.award(self, t, network.get("finishing", 0))
        self.stock = self.closing_stock(t, coverage)
        gap = max(0, demo["households_m"] * 1e6 - self.stock)
        requests = {}
        prices = {}
        operating_shares = {}
        income = 0
        for w in WORKS:
            k = w["id"]
            self.active[k] += self.queue[k, t]
            self.value[k] += self.costs[k, t]
            available_share = (
                1 if k in ("homes", "repairs", "upgrades") else p.operatingCoverage / 100
            )
            operating_shares[k] = available_share
            income += self.costs[k, t] * w["output"] * available_share
            price = self.price(w, t)
            prices[k] = price
            end = t + self.lead(w, t)
            stretch = 1 if k in ("upgrades", "repairs") else 1 + 0.025 * max(0, end - N)
            qty = max(0, self.targets[k] * stretch - self.started[k])
            if k in shelter:
                qty = shelter[k] * 1e9 / price
            elif k == "homes":
                future = self.stock
                for j in range(t + 1, end + 1):
                    future = (
                        future * (1 - p.retire / 100) + self.queue[k, j] + self.queue["repairs", j]
                    )
                qty = min(max(0, self.goal(end) - future), p.ramp * 1000 * 1.135 ** max(0, t - 1))
            elif k == "repairs":
                qty = min(qty, 300000, gap)
            requests[k] = qty * price / 1e9 if t else 0
            if k in network:
                if not 0 <= network[k] <= requests[k] + 1e-7:
                    raise ValueError(f"Construction order exceeds remaining target for {k}")
                requests[k] = 0

        share = p.buildShare if works_share is None else works_share
        priority = p.priority if housing_priority is None else housing_priority
        committed = sum(network.values())
        if committed > capital + 1e-7:
            raise ValueError("Construction commitment exceeds settled capital")
        available = max(0, capital - committed) * share / 100 if t else 0
        repairs = min(requests["repairs"], available * 0.26)
        left = available - repairs
        needed = sum(v for k, v in requests.items() if k not in ("homes", "repairs"))
        homes = min(requests["homes"], max(left * priority / 100, left - needed))
        other = min(needed, max(0, left - homes))
        items = {}
        for w in WORKS:
            k = w["id"]
            spend = other * requests[k] / needed if needed else 0
            spend = {"homes": homes, "repairs": repairs}.get(k, spend)
            spend += network.get(k, 0)
            starts = spend * 1e9 / prices[k]
            end = t + self.lead(w, t)
            self.started[k] += starts
            self.queue[k, end] += starts
            self.costs[k, end] += spend
            if k == "homes":
                # This work uses the same civil crews and investment envelope,
                # but is already in the delivery queue and is never a new start.
                spend += carried.get("finishing_bn", 0)
            available_share = operating_shares[k]
            items[k] = dict(
                id=k,
                asset=w["name"],
                unit=w["unit"],
                price_usd=prices[k],
                starts=starts,
                due_year=POP["start"] + end,
                ready=self.queue[k, t],
                cumulative=self.active[k],
                operational=self.active[k] * available_share,
                investment_bn=spend,
                civil_bn=spend * w["civil"],
                operating_screen_bn=self.value[k] * w["operations"],
                uncovered_bn=self.value[k] * w["operations"] * (1 - available_share),
            )
        items["homes"].update(carried)
        return items, dict(
            adequate_homes_stock=self.stock,
            retired_homes=retired,
            remaining_gap=gap,
            new_homes_completed_cumulative=self.active["homes"],
            restored_homes=self.active["repairs"],
            school_buildings_added_cumulative=self.active["schools"],
            programmes_bn=homes + other + repairs + committed,
            commissioned_output_bn=income,
            operations_gap_bn=sum(x["uncovered_bn"] for x in items.values()),
            operations_screen_bn=sum(x["operating_screen_bn"] for x in items.values()),
        )


def participation(
    p,
    t,
    demo,
    consumption,
    assets,
    flows,
    prior,
    signals,
    *,
    paid_public=None,
    extra_experiences=0,
    repeat_booking_share=0,
    issuer=None,
    demand_led=False,
):
    r = t / N
    public = consumption * mix(1 - FAMILY_SHARE, p.publicShare / 100, r)
    if paid_public is not None:
        public = paid_public
    family = consumption - public
    rows = []
    shares = DESIGN["shares"]
    for payer, categories, total in (
        ("household", DESIGN["householdTypes"], family),
        ("public", DESIGN["civicTypes"], public),
    ):
        for name, a, b in zip(
            categories, shares[payer + "_start"], shares[payer + "_end"], strict=True
        ):
            i = len(rows)
            order = issue = shortage = real = 0.0
            if payer == "household" and issuer is not None:
                order = issuer.ordered[i]
                issue = issuer.settled[i]
                shortage = issuer.short[i]
                real = issuer.real[i]
                ordinary = total - sum(issuer.real)
            else:
                ordinary = total
            discretionary = extra_experiences if payer == "household" else 0
            if demand_led and payer == "household":
                value = (ordinary - discretionary) * issuer.wants[i] + real
            else:
                value = (ordinary - discretionary) * mix(a, b, r) / 100 + real
            if payer == "household" and name == categories[8]:
                value += discretionary
            rows.append(
                dict(
                    payer=payer,
                    category=name,
                    use_bn=value,
                    resident_order_bn=order,
                    order_share=0.0,
                    basic_share=0.0,
                    basic_delivery_bn=0.0,
                    supply_share=0.0,
                    next_supply_share=0.0,
                    targeted_tooling_bn=0.0,
                    issued_for_delivery_bn=issue,
                    real_delivery_bn=real,
                    unavailable_bn=shortage,
                    real_shortage_bn=issuer.real_short[i] if payer == "household" and issuer else 0,
                    per_person_usd=value * 1000 / demo["residents_m"],
                )
            )

    travel = flows["Tourism & hospitality"]
    visits = travel["sold_bn"]
    trips = travel.get("visitor_trips_m", visits / 1.5)
    trials = []
    for f in FORMATS:
        capacity = assets[f["site"]]["operational"] * f["slots"] / 1e6
        people = demo["residents_m"] * f["local"]
        home = min(capacity, people * p.attend / 100)
        guest = min(capacity - home, trips * f["trips"])
        trials.append((f, capacity, people, home, guest))
    bill = sum(home * f["price"] / 1000 for f, _, _, home, _ in trials)
    guest_bill = sum(guest * f["visitor"] / 1000 for f, _, _, _, guest in trials)
    fund = min(
        1,
        rows[8]["use_bn"] * 0.30 / max(bill * 0.75, 1e-12),
        rows[len(DESIGN["householdTypes"]) + 3]["use_bn"] * 0.55 / max(bill * 0.25, 1e-12),
    )
    visitors = min(1, visits * 0.12 / max(guest_bill, 1e-12))
    # Existing household purchases can pay for another local visit at full
    # price. Preserve first bookings, public support and overseas reservations.
    eligible = [f for f in FORMATS if f["unit"] not in ("account-years", "game purchases")]
    weight = sum(f["price"] * f["local"] for f in eligible)
    budget = min(
        extra_experiences * repeat_booking_share,
        max(0, rows[8]["use_bn"] * 0.30 - bill * 0.75 * fund),
    )
    activities = {}
    next_signals = defaultdict(lambda: 1.0)
    for f, capacity, people, home, guest in trials:
        name, key = f["name"], f["parent"]
        local, foreign = home * fund, guest * visitors
        wanted = min(local, budget * 1000 * f["local"] / weight) if f in eligible else 0
        repeat = min(wanted, max(0, capacity - home - guest))
        first = local
        local += repeat
        prior_row = prior.get(name, {})
        parent = flows[key]
        carried = parent["repeat_bn"] * prior_row.get("rights_ratio", 0)
        available = carried + parent["new_bn"] * f["share"] * prior_row.get("signal", 0) / max(
            0.0001, signals[key]
        )
        orders = prior_row.get("resident_uses_m", 0) * f["licences"] * p.reachRights / 100
        rights = min(available, orders * f["royalty"] / 1e9)
        signal = min(1, local / max(0.001, people * 0.75))
        next_signals[key] -= f["share"] * (1 - signal)
        activities[name] = dict(
            activity=name,
            parent=key,
            capacity_m=capacity,
            requested_m=people * p.attend / 100 + wanted,
            capacity_queue_m=people * p.attend / 100 - home + (wanted - repeat),
            unfunded_m=home - first,
            resident_uses_m=local,
            visitor_uses_m=foreign,
            households_bn=first * f["price"] * 0.75 / 1000 + repeat * f["price"] / 1000,
            public_bn=first * f["price"] * 0.25 / 1000,
            visitor_bn=foreign * f["visitor"] / 1000,
            rights_bn=rights,
            overseas_units=rights * 1e9 / f["royalty"],
            signal=signal,
            rights_ratio=rights / parent["sold_bn"] if parent["sold_bn"] else 0,
        )
        if repeat_booking_share:
            activities[name].update(
                repeat_requests_bn=wanted * f["price"] / 1000,
                repeat_bookings_bn=repeat * f["price"] / 1000,
                repeat_uses_m=repeat,
            )
    return family, public, rows, activities, next_signals
