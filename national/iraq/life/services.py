"""Identify delivered public services inside existing spending and utility reservations."""

from collections import Counter
from functools import lru_cache
from math import fsum

from engine.social import catalogue, policy, services
from engine.social.economy import mean
from inputs.transition import require
from .catalogue import check


def validate_plan(plan):
    switches = {"fund_population", "cover_all", "payroll_only", "order_fx"}
    required = switches | {"capacity", "materials_kg", "care_share"}
    require(isinstance(plan, dict) and plan.keys() - {"care_target", "alternatives"} == required,
            "service plan terms")
    if "alternatives" in plan:
        from .everyday import validate_offers

        validate_offers(plan["alternatives"], contracts()[1])
    if "care_target" in plan:
        check(plan["care_target"], "care target", 0, 1)
        require(plan["care_target"] > 0, "care target must be positive")
    for key in switches:
        require(type(plan[key]) is bool, "service switch " + key)
    for key in ("capacity", "care_share"):
        check(plan[key], key, 0, 1)
    if plan["materials_kg"] is not None:
        check(plan["materials_kg"], "annual service materials per adult")


@lru_cache
def contracts():
    # Use all executable offers. The two municipal reference activities
    # already have their own accounts and cannot bid for a second payment.
    book = catalogue.load()
    active = [k for k, r in book.items() if not r["reference_only"]]
    p = policy.resolve(
        "mixed", {"portfolio": dict.fromkeys(active, 1 / len(active)), "delivery": "independent"}
    )
    return p, policy.bundle(p, book)


def care_need(children, adults):
    """Weekly hours per adult before limiting public provision to a share of need."""
    return mean([6, 20, 5, 4]) * (0.75 + 0.5 * (children / adults)) * contracts()[0]["formation"]


class PublicServices:
    def __init__(self):
        self.p, self.lines = contracts()
        self.records = []
        self.qualified = self.growth = 0
        self.current_posts = []

    def open(self, book):
        self.year = book.case["year"]
        offers = (book.policy.service_plan or {}).get("alternatives")
        self.lines = contracts()[1]
        self.awards = {}
        if offers:
            from .everyday import select

            self.lines, self.awards = select(
                self.lines, offers, self.year, book.production.world["imports"]
            )
        ages = book.data.p["national"]["cohorts"][self.year]["ages"]
        self.adults = sum(ages[1:]) / 1e6
        if book.policy.care_staffing:
            self.last_posts, self.current_posts = self.current_posts, []
            p = book.policy.care_staffing
            households = book.data.p["national"]["cohorts"][self.year]["households_m"] * 1e6
            anchor = book.data.a["household"]
            self.upgrades = book.years[-1][1]["upgrades"]["operational"] if book.t > 1 else 0
            self.connection = min(
                1,
                min(anchor["water_connection"], anchor["grid_connection"])
                + self.upgrades * p["targeted_upgrades"] / households,
            )
        self.needs = care_need(ages[0], self.adults * 1e6)
        self.by_id = {r["id"]: Counter() for r, _ in self.lines}
        self.tools = None
        if book.policy.routine_tools or book.policy.local_service_tools:
            from .service_tools import Tools
            self.tools = Tools(book, self.lines)

    def deliver(self, book, physics, row, accessible, fx, *, preview=False):
        """Annualise each month's funded offer per adult for the service engine."""
        p = self.p
        plan = book.policy.service_plan
        if plan:
            p = p | dict(capacity=plan["capacity"], materials=plan["materials_kg"],
                         care=plan.get("care_target", p["care"]),
                         payroll_only=plan["payroll_only"], care_budget=plan["care_share"],
                         cover_all=plan["cover_all"])
        tech = book.production
        factor = self.adults / 12
        price = accessible / factor
        # These are subsets of protected public bills, hours and basic utility
        # deliveries. No new sale, import or utility output is posted.
        power = min(p["energy"], physics["essential_gwh"] / factor)
        wet = 1 - physics["water_short_mm3"] / physics["water_need_mm3"]
        if book.policy.care_staffing:
            wet = 1 - physics["municipal_short_mm3"] / max(1e-12, physics["municipal_need_mm3"])
        a = dict(wet=wet, cost=tech.world["imports"])
        consent = book.policy.volunteer_hours
        if consent is None:
            consent = p["volunteering"]
        if not consent:
            # No delegated volunteer shifts. Services intrinsically needing
            # voluntary time may still be unavailable.
            p = p | dict(local=0)
        if self.tools:
            p = p | dict(routine_rates=self.tools.rates)
            if tech.progress:
                p["routine_upgrade"] = tech.progress.rule["routine_upgrade"]
        assisted = tech.service["rates"]["service"] * book.eligibility
        order = services.operate(
            self.lines, p, a, assisted, price, self.needs, consent, power, True
        )
        strategy = book.policy.local_technology
        if strategy and strategy["paid_cover"] and order["volunteer_coverage"] < 1:
            cover = strategy["paid_cover"] * (1 - order["volunteer_coverage"])
            order = services.operate(
                self.lines, p | dict(paid_cover=cover), a, assisted, price, self.needs, consent, power, True
            )
        # Annual salary divided by an hourly price yields hours. The salary
        # entry here is already monthly, so use the entire paid allocation.
        paid_pool = (row["salary_m"] - row.get("care_hire_pay_m", 0)) * 1e6 / tech.wage
        baseline = paid_pool * (1 - tech.public)
        # Shorter administrative shifts free paid time. Reassign only
        # willing, qualified hours for services with a funded order.
        available = paid_pool * tech.public * strategy["public_redeployment"] if strategy else 0
        labour = baseline + available
        local = order["cost"] - order["imports"]
        staffed = services.coverage(labour, order["work"] * 52 * factor * 1e6)
        if plan and plan["order_fx"]:
            # Ask for just the imports in the staffed offer. The entire order
            # already fits the accessible domestic and foreign budget together.
            row["contract_bid_fx_m"] = order["imports"] * factor * staffed
            scale = min(staffed, services.coverage(fx, order["imports"] * factor))
        else:
            scale = min(
                staffed, services.coverage(fx, order["imports"] * factor),
                services.coverage(max(0, row["services_m"] - fx), local * factor),
            )
        actual = factor * scale
        if "care" in book.policy.provision:
            spare = max(0, available - max(0, order["work"] * 52 * actual * 1e6 - baseline))
            care_power = power
            if book.policy.care_staffing:
                # Keep the original service allocation. Exclude power only
                # available off peak. Meter incremental demand after settlement.
                # Machines already consumed otherwise curtailed off-peak
                # electricity first. Only the unused balance is unavailable.
                offpeak = max(
                    0,
                    book.data.t["offpeak_gwh_y"] / 12
                    - physics["charge_gwh"]
                    - physics["task_surplus_gwh"] - physics.get("shifted_gwh", 0),
                )
                surplus = max(0, physics["curtailed_gwh"] - offpeak)
                care_power += surplus / factor
                row.update(
                    care_spare_gwh=surplus,
                    service_allocation_gwh=power * factor,
                    care_workforce_fte=book.workforce,
                    water_authorised_mm3=book.data.t["abstraction_cap_km3"] * 1000,
                )
            self.supplement(
                book,
                row,
                order,
                actual,
                spare,
                p,
                a,
                assisted,
                fx,
                care_power,
                factor,
                accessible,
                preview,
            )
            if preview:
                return row["extra_care_m"]
        for line in order["lines"]:
            totals = self.by_id[line["id"]]
            for key in (
                "delivered",
                "paid_h",
                "voluntary_h",
                "cash",
                "imports",
                "power_kwh",
                "water_m3",
                "material_kg",
                "upkeep",
                "lease",
            ):
                totals[key] += line[key] * actual
            totals["ordered"] += line["ordered"] * factor
        row.update(
            reassigned_h=max(0, order["work"] * 52 * actual * 1e6 - baseline) if strategy else 0,
            available_service_h=available,
            contract_cost_m=order["cost"] * actual,
            contract_fx_m=order["imports"] * actual,
            contract_paid_h=order["work"] * 52 * actual * 1e6,
            contract_voluntary_h=order["voluntary"] * 52 * actual * 1e6,
            contract_gwh=order["energy"] * actual,
            contract_mm3=order["water"] * actual,
            contract_material_t=order["materials"] * actual * 1000,
            contract_material_fx_m=order["materials"] * actual * 0.30 * a["cost"],
        )
        direct = row["contract_cost_m"]
        if "care" in book.policy.provision:
            row["contract_cost_m"] += row["extra_care_m"]
            row["contract_fx_m"] += row["extra_care_fx_m"]
            row["contract_bid_fx_m"] += row["extra_care_fx_m"]
            row["contract_paid_h"] += row["extra_care_staff_h"]
            row["reassigned_h"] += row["extra_care_staff_h"] - row.get("care_hire_h", 0)
            if book.policy.care_staffing:
                row["reassigned_h"] = max(0, row["reassigned_h"])
                labour += row["care_hire_h"]
                from .productivity import dispatch

                draw = max(0, row["contract_gwh"] + row["extra_care_gwh"] - power * factor)
                require(draw <= surplus + 1e-6, "care exceeds unused peak supply")
                row["care_grid_gwh"] = dispatch(physics, draw)
                tech.gwh[len(book.months)] -= draw
                self.prepare_staff(book, row, order, actual)
            row["contract_gwh"] += row["extra_care_gwh"]
            row["contract_mm3"] += row["extra_care_mm3"]
            row["contract_material_t"] += row["extra_care_material_t"]
            row["contract_material_fx_m"] = row["contract_material_t"] * 0.30 * a["cost"] / 1000
        require(
            row["contract_cost_m"] <= accessible + row.get("extra_care_m", 0) + 1e-6
            and row["contract_fx_m"] <= fx + 1e-6
            and row["contract_material_fx_m"] <= row["contract_fx_m"] + 1e-6
            and row["contract_paid_h"] <= labour + 1e-5
            and row["contract_gwh"] <= physics["essential_gwh"] + row.get("care_grid_gwh", 0) + 1e-6,
            "service delivery exceeds public commitments",
        )
        if self.tools:
            self.tools.order(row, order["lines"], actual, self.by_id)
        # Extra care is a separate benefit. It cannot reduce a household's
        # ordinary basket just because its neighbours received more visits.
        return direct

    def prepare_staff(self, book, row, order, actual):
        tech = book.production
        # Mentoring is a designated use of paid, delivered trainee
        # hours. It never creates extra service output or wages.
        policy = book.policy.care_staffing
        slots = (
            next(line["delivered"] for line in order["lines"] if line["id"] == "learning_mentor")
            * actual
            * 1e6
        )
        retained = self.qualified * policy["annual_retention"] ** (1 / 12)
        # Train ahead of January demand. Cover the largest annual
        # increase in paid positions observed to date, never a
        # guessed fraction of Iraq's workforce.
        posts = row["care_vacancy_h"] * 12 / tech.hours
        if book.t > 1:
            delta = posts - self.last_posts[len(book.months)]
            self.growth = max(self.growth, delta)
        row["care_training_target_fte"] = posts + self.growth
        self.current_posts.append(posts)
        posts = min(row["care_willing_fte"], posts + self.growth)
        # Request enough places to replace departures and incomplete
        # courses, limited by actual mentoring and willing applicants.
        places = max(0, posts - retained) / policy["completion"] if policy["completion"] else 0
        applicants = max(0, row["care_willing_fte"] - retained)
        hours = min(slots * policy["mentor_share"], min(applicants, places) * policy["mentor_hours"])
        qualified = hours * policy["completion"] / policy["mentor_hours"]
        self.qualified = retained + qualified
        row.update(
            care_training_h=hours,
            care_mentor_h=slots,
            care_graduated_fte=qualified,
            care_next_fte=self.qualified,
            care_completed_upgrades=self.upgrades,
        )

    def supplement(
        self, book, row, order, actual, spare, p, a, assisted, fx, power, factor, accessible, preview
    ):
        """Buy the remaining care hours after every existing service has its inputs."""
        from .provision import care_offer

        lines, limits = care_offer(
            self, book, row, order, actual, spare, p, a, assisted, fx, power, factor, accessible
        )
        if not preview:
            require(
                abs(limits.get("care_hire_pay_m", 0) - row.get("care_hire_pay_m", 0)) < 1e-6,
                "care payroll changed",
            )
            require(abs(limits["extra_care_m"] - row["extra_care_m"]) < 1e-6, "care invoice changed")
            if self.tools:
                self.tools.extra = {v["id"]: v for v in lines}
            for line in lines:
                target = self.by_id[line["id"]]
                for k, v in line.items():
                    if k not in ("id", "routine_h", "machine_h"):
                        target[k] += v
        row.update(limits)

    def close(self, y):
        for r, _ in self.lines:
            line = self.by_id[r["id"]]
            self.records.append(
                dict(
                    year=self.year,
                    activity=r["id"],
                    family=r["family"],
                    title=r["title"],
                    **self.awards.get(r["id"], {}),
                    unit=r["unit"],
                    ordered=line["ordered"] * 1e6,
                    delivered=line["delivered"] * 1e6,
                    paid_h=line["paid_h"] * 1e6,
                    voluntary_h=line["voluntary_h"] * 1e6,
                    cost_m=line["cash"],
                    imports_m=line["imports"],
                    power_gwh=line["power_kwh"],
                    water_mm3=line["water_m3"],
                    material_t=line["material_kg"] * 1000,
                    upkeep_m=line["upkeep"],
                    lease_m=line["lease"],
                    tool_order_m=line["tool_order"],
                    tool_bid_m=line["tool_bid"],
                    tool_local_m=line["tool_local"],
                    automation_m=line["automation"],
                    machine_h=line["machine_h"] * 1e6,
                    routine_h=line["routine_h"] * 1e6,
                )
            )

        def total(field):
            return fsum(r[field] for r in self.by_id.values())

        y.update(
            service_tools_bn=total("tool_order") / 1000,
            service_tool_bid_bn=total("tool_bid") / 1000,
            service_routine_h=total("routine_h") * 1e6,
            service_automation_bn=total("automation") / 1000,
            contract_cost_bn=total("cash") / 1000,
            contract_fx_bn=total("imports") / 1000,
            contract_paid_h=total("paid_h") * 1e6,
            contract_voluntary_h=total("voluntary_h") * 1e6,
            contract_gwh=total("power_kwh"),
            contract_mm3=total("water_m3"),
        )
