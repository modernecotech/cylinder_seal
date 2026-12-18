"""Fund the existing technology and grid contracts in the monthly economy.

Cash and FX in USD millions, energy in GWh, water in million cubic metres.
Opening capacity serves current orders. At close the same service is replayed
with the actual residual investment budget to commit next year's equipment.
"""

from copy import deepcopy
from functools import lru_cache
import json
from math import fsum, isclose

from engine import NATIONAL
from engine.technology import tasks
from inputs.transition import require


@lru_cache
def terms():
    def read(path):
        return json.loads((NATIONAL / path).read_bytes())

    return (
        read("development/network.json")["policy"],
        read("adaptive/worlds.json"),
        read("adaptive/plans.json")["defaults"],
    )


def check_same(a, b, label):
    require(isclose(a, b, rel_tol=1e-10, abs_tol=1e-6), label)


def dispatch(row, amount):
    """Run flexible loads on surplus power first, then on unreserved supply."""
    extra = min(amount, max(0, row["curtailed_gwh"]))
    row["curtailed_gwh"] -= extra
    for k in ("load_gwh", "served_gwh", "production_gwh"):
        row[k] += extra
    row["reserved_gwh"] += amount
    return extra


class Production:
    def __init__(self, rule):
        from engine.technology import energy

        self.config = tasks.profile(rule.task_profile)
        from .local_technology import LocalFleet

        self.fleet = LocalFleet(self.config, rule) if rule.local_technology else None
        from .technology_progress import Progress

        self.progress = Progress(rule.technology_progress) if rule.technology_progress else None
        self.tasks = tasks.opening()
        self.grid = energy.opening()
        self.projects = None
        if rule.grid_projects is not None:
            from .delivery_evidence import grid_packages

            self.projects = grid_packages(rule.grid_projects)
        self.policy, worlds, self.power = terms()
        self.hours = self.policy["hours"]
        self.world = worlds["defaults"]
        self.events = worlds["events"][rule.technology_path]
        self.records = []
        self.hour_yield = 1

    def grid_order(self, state, limits, build):
        from engine.technology import energy

        if not build:
            self.operating_limits = limits
        policy = self.power | dict(energy="grid" if build else "none", power_m=limits["cash_m"])
        return energy.step(
            state,
            self.world,
            policy,
            limits,
            grid_demand_gwh=self.demand_gwh if build else None,
            packages=None if self.projects is None else self.projects.get(self.world["year"], []),
            operating_limits=self.operating_limits if build else None,
        )

    def operate(self, book):
        d, year = book.data, book.case["year"]
        self.world = self.world | self.events.get(str(year), {}) | dict(year=year)
        if self.progress:
            self.progress.open(year, self.fleet, self.world, book.trials)
        if self.fleet:
            self.config = self.fleet.open(book, self.tasks["stock"], year)
        if self.progress:
            self.progress.configure(year, self.config, self.tasks["stock"])
        self.wage = d.p["wage_usd_y"] / self.hours
        if book.t == 1:
            self.opening_output_per_hour = book.years[0][0]["annual_real_gdp_bn"] / (
                book.offers * self.hours
            )
        # Include last year's constrained orders once. No cumulative queue,
        # future sales or GDP target. Paid modernisation improves hour yield.
        self.gross = max(
            book.offers * self.hours,
            (book.years[-1][0]["annual_real_gdp_bn"] + book.years[-1][0].get("staffing_gap_bn", 0))
            / (self.opening_output_per_hour * self.hour_yield),
        )

        scope = self.policy["scope"]
        # Apply the national workload mix to actual offers. A separate AI
        # seat programme is switched off so it cannot save the same hour.
        public = min(self.gross, d.g["salary"] * 1e6 / self.wage)
        self.demand = {
            k: w * hours * book.eligibility
            for key, hours in (("public_mix", public), ("private_mix", self.gross - public))
            for k, w in scope[key].items()
        }
        self.available = max(0, book.offers * self.hours - public) * book.take_up
        self.private_scale = (self.gross - public) / max(1, book.offers * self.hours - public)
        self.gwh = [max(0, r["served_gwh"] - r["reserved_gwh"]) for r in book.physics]
        self.water = [
            max(
                0,
                min(
                    r["spill_mm3"],
                    r.get("water_schedule_mm3", d.t["abstraction_cap_km3"] * 1000 / 12)
                    - r["withdrawn_mm3"],
                ),
            )
            for r in book.physics
        ]
        cash = max(0, book.firm_cash)
        # Crude and legacy collections settle in equal monthly instalments.
        # Match their net cash against monthly operating invoices, never against
        # future factory sales or an undrawn loan commitment.
        fx = (
            book.state["fx"] + (0.92 * book.oil + 0.72 * book.legacy) * 1000
            if book.case["spares_available"]
            else 0
        )
        grid = self.grid_order(
            deepcopy(self.grid),
            dict(cash_m=cash, fx_m=fx, hours=self.available, gwh=0, mm3=fsum(self.water)),
            False,
        )
        self.supply = grid
        # Net supply is measured after the grid model's own use and losses.
        for i, r in enumerate(book.physics):
            new = grid["supply_gwh"] / 12
            used = min(new, r["unserved_gwh"])
            r["solar_gwh"] += new
            r["curtailed_gwh"] += new - used
            r["served_gwh"] += used
            r["unserved_gwh"] -= used
            # Dispatch the commissioned fleet to unmet essential loads first.
            # This part of the new output is unavailable to task machinery.
            if r.get("essential_short_gwh", 0) > 0:
                priority = min(used, r["essential_short_gwh"])
                r["essential_short_gwh"] -= priority
                r["essential_gwh"] += priority
                r["reserved_gwh"] += priority
                r["essential_ratio"] = r["essential_gwh"] / (
                    r["essential_gwh"] + r["essential_short_gwh"]
                )
                used -= priority
            self.gwh[i] += used + max(0, r["curtailed_gwh"])
        limits = dict(
            cash_m=max(0, cash - grid["upkeep_m"]),
            fx_m=max(0, fx - grid["input_m"]),
            hours=max(0, self.available - grid["hours"]),
            gwh=fsum(self.gwh),
            mm3=max(0, fsum(self.water) - grid["mm3"]),
        )
        self.requested = self.gross
        self.public_hours = public
        self.order_demand = self.demand

        def preview(fraction):
            demand = self.order_demand.copy()
            for use in scope["private_mix"]:
                demand[use] *= fraction
            bills = {}
            service = tasks.step(
                self.tasks.copy(), self.config, self.world, limits, demand, self.wage, payments=bills
            )
            private = fsum(w * service["rates"][k] for k, w in scope["private_mix"].items())
            manual = (self.requested - public) * fraction * (1 - private * book.eligibility)
            hours = manual + grid["hours"] + bills["operation"]["hours"]
            return hours, service, bills["operation"], demand

        full = preview(1.0)
        # The opening bid is known before procurement. Final awards use
        # actual year-end activity, installers and paid investment instead.
        self.system_offer_m = fsum(r["equipment_fx_m"] for r in full[1]["by_task"].values())
        self.private_need = full[0]
        fraction, selected = 1.0, full
        if book.policy.dispatch_work and self.private_need > self.available:
            # Reprice the actual bundle against the same installed fleet.
            # Public contracts retain their hours. Smaller private runs can
            # still use the machines already installed, up to their task limits.
            fraction, high = 0.0, 1.0
            selected = preview(0)
            # Round toward the feasible side to floating-point precision.
            while high - fraction > 1e-15:
                trial = (fraction + high) / 2
                result = preview(trial)
                if result[0] <= self.available:
                    fraction, selected = trial, result
                else:
                    high = trial
            self.gross = public + (self.requested - public) * fraction
        self.assigned, self.service, self.ops, self.demand = selected
        self.return_m = (self.service["repair_local_m"] * self.fleet.terms["resident_return"]
                         if self.fleet else 0)
        self.cost = grid["upkeep_m"] + self.ops["cash_m"]
        self.imports = grid["input_m"] + self.ops["fx_m"]
        self.support = grid["hours"] + self.ops["hours"]
        self.saved = self.service["saved_h"]

        # Use-specific rates retain supervision, errors and hands-on work.
        def saved_rate(group):
            return (
                fsum(w * self.service["rates"][k] for k, w in scope[group].items())
                * book.eligibility
            )

        self.public = saved_rate("public_mix")
        self.private = saved_rate("private_mix")
        self.relief = self.private - self.support / max(1, self.gross - public)
        self.required_ratio = self.private_scale * (1 - self.relief)
        self.work_cover = min(1, book.take_up / max(1e-9, self.required_ratio))
        if book.policy.dispatch_work:
            self.work_cover = fraction
            if fraction < 1:
                self.required_ratio = self.private_need / max(1, book.offers * self.hours - public)
        # Installation is a subset of construction work already offered and
        # paid. Unavailable technicians delay orders, never today's service.
        self.build_hours = (
            (self.gross - public)
            * scope["private_mix"]["build"]
            * (1 if book.policy.dispatch_work else self.work_cover)
            * (1 - self.service["rates"]["build"] * book.eligibility)
        )
        self.operating = self.service["rates"]["operating"] * book.eligibility
        self.background = self.service["rates"]["background"] * book.eligibility
        self.operating = max(0, self.operating - self.support / max(1, self.gross - public))
        self.background = max(0, self.background - self.support / max(1, self.gross - public))
        self.task_energy = self.ops["gwh"]
        available_gwh = fsum(self.gwh)
        for i, r in enumerate(book.physics):
            energy = self.task_energy * self.gwh[i] / available_gwh if available_gwh else 0
            r["task_gwh"] = energy
            r["task_surplus_gwh"] = dispatch(r, energy)
            self.gwh[i] -= energy
        # Size the grid for the highest monthly shortfall at commissioning.
        # Local population growth is known to the case. No future sales are assumed.
        from .catalogue import N, residents
        from engine.technology import energy

        opens = min(N, book.t + len(energy.PROFILE["grid"]["stages"]))
        growth = residents(book.p, opens)["residents_m"] / (book.people / 1e6)

        def spare(row):
            if "power" not in book.policy.provision:
                return row["curtailed_gwh"]
            # Off-peak energy without storage cannot supply a coincident peak.
            off_peak = max(0, d.t["offpeak_gwh_y"] / 12 - row["charge_gwh"])
            if book.policy.care_staffing:
                off_peak = max(0, off_peak - row["task_surplus_gwh"])
            return max(0, row["curtailed_gwh"] - off_peak)

        self.demand_gwh = 12 * max(
            0,
            max(
                (r["load_gwh"] - r["task_surplus_gwh"]) * growth
                + r["task_gwh"]
                # Dispatch added surplus used by machines to both served and
                # load. Remove it from both before adding the task bill once.
                + (r["task_surplus_gwh"] if book.policy.care_staffing else 0)
                - (r["served_gwh"] + spare(r) - grid["supply_gwh"] / 12)
                for r in book.physics
            ),
        )

        if getattr(book, "shops", None):
            # The previous peak includes eligible machine-shop requests
            # that could not be dispatched. It is a grid bid, never output.
            self.demand_gwh += 12 * getattr(self, "shop_peak", 0) * growth
        if book.policy.care_staffing:
            # Previous care contracts identified a recurring peak load beyond
            # the base service allocation. Buy capacity at the normal grid lead.
            self.demand_gwh += 12 * getattr(self, "care_peak", 0) * growth
        if "power" in book.policy.provision:
            # Allow for the observed decline of incumbent generation during
            # construction. No prospective customer orders enter the estimate.
            supply = fsum(m["generation_gwh"] - m["network_loss_gwh"] for m in book.physics)
            lead = len(energy.PROFILE["grid"]["stages"])
            if book.policy.care_staffing:
                # Allow for the observed growth in metered machine demand
                # during the same construction lead as incumbent decline.
                peak = max(r["task_gwh"] for r in book.physics)
                self.task_growth = max(0, peak - getattr(self, "task_peak", peak)) * lead
                self.task_peak = peak
                self.demand_gwh += 12 * self.task_growth
            self.decline = max(0, getattr(self, "incumbent", supply) - supply) * lead
            self.incumbent = supply
            # Start replacing a large retiring cohort over the preceding
            # construction cycle. The grid ledger nets off committed MW.
            opens = year + lead
            cap, _, unit, _ = energy._quote("grid", self.world, self.power["autonomy"])

            def advance(plant):
                # A retiring cohort can need more crew-years than the
                # minimum stage calendar, even with every installer on it.
                window = lead
                if book.policy.dispatch_work and self.build_hours:
                    mw = plant["mw"]
                    if book.policy.care_staffing:
                        # Neighbouring retirements compete for the same crews.
                        # Plan the crew-years of all overlapping replacements.
                        mw = fsum(
                            v["mw"]
                            for v in self.grid["fleet"]
                            if abs(v["retire"] - plant["retire"]) < lead
                        )
                    window = max(lead, mw * cap["hours"] / self.build_hours)
                if book.policy.gateway and book.policy.gateway["early_replacement"]:
                    # Offer a second construction cycle for a parallel replacement
                    # before the old plant retires. Actual cash and crews still clear.
                    window += lead
                return max(0, 1 - (plant["retire"] - opens) / window)

            self.replacement = fsum(
                plant["mw"] * advance(plant)
                for plant in self.grid["fleet"]
                if opens < plant["retire"]
            )
            self.demand_gwh += self.decline + self.replacement * unit["supply_gwh"] * self.world["parts"]

    def site_hours(self, book, bids):
        from .catalogue import WORKS

        civil = fsum(bids[w["id"]] * w["civil"] for w in WORKS if w["id"] in bids)
        if "finishing" in bids:
            civil += bids["finishing"] * next(w["civil"] for w in WORKS if w["id"] == "homes")
        if "cement_works" in bids:
            from .housing_cement import CIVIL

            civil += bids["cement_works"]*CIVIL
        manual = 1 - self.service["rates"]["build"] * book.eligibility
        return civil * 1000 * book.policy.civil_hours_per_m * manual

    def shelter_award(self, book, y, bids):
        """Reorder the paid site package without drawing another dinar or installer."""
        balance = y["network_paid_bn"]
        hours = max(0, y["task_build_pool_h"] - y["task_setup_h"])
        awards = {}
        other = bids.copy()
        order = ["repairs", "homes"]
        if "finishing" in bids:
            order.insert(0 if book.policy.housing_plan["pipeline"]["finish_first"] else 1, "finishing")
        for key in order:
            amount = other.pop(key)
            unit = self.site_hours(book, {key: 1})
            paid = min(balance, amount, hours / unit if unit else amount)
            awards[key] = paid
            balance = max(0, balance - paid)
            hours = max(0, hours - unit * paid)
        if (book.policy.housing_plan or {}).get("cement"):
            book.sites.cement.reserve(book.sites, y, awards)
            balance = max(0, y["network_paid_bn"] - fsum(awards.values()))
            hours = max(0, y["task_build_pool_h"] - y["task_setup_h"] - self.site_hours(book, awards))
        work = self.site_hours(book, other)
        cost = fsum(other.values())
        share = min(1, balance / cost if cost else 1, hours / work if work else 1)
        awards.update({k: v * share for k, v in other.items()})
        total = fsum(awards.values())
        # Sum both sides in billions. A round trip through millions can
        # make a fully awarded package appear larger than its tender.
        bid = fsum(bids.values())
        y.update(network_paid_bn=total, network_site_h=self.site_hours(book, awards),
                 network_fill=total / bid if bid else 0)
        return awards

    def grid_commitment(self, preview, unit):
        """Separate old invoices from this year's feasible new grid starts."""
        from engine.technology import energy

        starts = preview["started_mw"] * energy.PROFILE["grid"]["stages"][0]
        prior = max(0, preview["capital_m"] - starts * unit["cash_m"])
        prior_h = max(0, preview["hours"] - self.supply["hours"] - starts * unit["hours"])
        return starts, prior, prior_h

    def schedule_works(self, book, y, bids, limits, remaining, unit):
        """Share paid expansion and installation hours with new grid orders.

        The preview advances a copy only. Invoices for previously ordered
        stages retain priority. New bids compete on the same year's cost.
        """
        from engine.technology import energy

        preview = self.grid_order(deepcopy(self.grid), limits, True)
        stage = energy.PROFILE["grid"]["stages"][0]
        starts, prior, prior_h = self.grid_commitment(preview, unit)
        available = max(0, remaining - prior)
        hours = max(0, limits["hours"] - self.supply["hours"] - prior_h)
        request = 1000 * fsum(bids.values())
        crew = self.site_hours(book,bids)
        # If the grid is limited by parts, FX, water or energy, release the
        # unavailable stages to other bidders instead of reserving the cash.
        grid = preview["requested_mw"] * stage if starts else 0
        for field, used in (("fx_m", "input_m"), ("mm3", "mm3"), ("gwh", "gwh")):
            if unit[field]:
                grid = min(grid, starts + max(0, limits[field] - preview[used]) / unit[field])
        fraction = min(
            1, available / max(1e-12, request + grid * unit["cash_m"]),
            hours / max(1e-12, crew + grid * unit["hours"]),
        )
        # A joint offer also has to leave room for housing and enterprise.
        # Apply the same domestic works and tooling fractions as the annual
        # allocator to the pool left after the grid's affordable first stage.
        # Any balance goes back to ordinary orders, never to a second invoice.
        _, works, _ = book.policy.allocation(
            book.p, y["year"], fsum(book.issuer.real_short) > 1e-9
        )
        tooling = book.p.tooling * (1 if book.t <= 9 else book.policy.tooling_retention)
        share = works / 100 * (1 - tooling / 100)
        joint = request * fraction if share else 0
        remaining_for_sites = max(0, available - grid * unit["cash_m"] * fraction)
        fraction = min(fraction, share * remaining_for_sites / request) if request else 0
        if "homes" in bids:
            # A large housing backlog must not crowd out the power needed
            # to serve those homes. Reserve only feasible grid stages.
            after_grid = max(0, remaining - preview["capital_m"])
            after_crews = max(0, limits["hours"] - preview["hours"])
            affordable = min(1, share * after_grid / request) if request else 1
            fraction = min(affordable, after_crews / crew) if crew else affordable
            if book.policy.dispatch_work:
                # Share remaining installer time between affordable site
                # work and new starts. Check the largest follow-up stage
                # against crews observed throughout the construction cycle.
                total = crew * affordable + starts * unit["hours"]
                fraction = affordable * min(1, hours / total) if total else 0
                phases = energy.PROFILE["grid"]["stages"]
                past = book.years[max(1, book.t + 1 - len(phases)):]
                sustained = min([self.build_hours] + [r[0]["task_build_pool_h"] for r in past])
                current = limits["hours"] - self.supply["hours"] - crew * fraction
                followup = max(0, current - (self.build_hours - sustained))
                start_h = followup * stage / max(phases)
                # Unbuilt MW remain in the next tender. Release surplus
                # hours to affordable one-year civil orders straight away.
                spare = max(0, hours - crew * fraction - start_h)
                extra = min(spare, crew * (affordable - fraction))
                if crew:
                    fraction += extra / crew
                limits["hours"] -= spare - extra
                y.update(grid_followup_pool_h=followup, grid_stage_h_per_mw=unit["hours"],
                         grid_start_offer_mw=preview["started_mw"])
            joint = request * fraction
        # A fully allocated joint bid can exceed the available float by one ULP.
        require(joint <= remaining + 1e-7, "civil work exceeded spendable capital")
        limits["cash_m"] = min(limits["cash_m"], self.supply["upkeep_m"] + max(0, remaining - joint))
        limits["hours"] = max(0, limits["hours"] - crew * fraction)
        y.update(
            network_bid_bn=request / 1000,
            network_paid_bn=request * fraction / 1000,
            network_site_h=crew * fraction,
            network_fill=fraction,
            grid_prior_bn=prior / 1000,
        )

    def invest(self, book, y, limit, expansion, fx, local, network=None):
        # Only part of the builders' already paid order can be assigned.
        # Do not respend either the imported or the domestic component.
        if book.strict or not book.case["spares_available"]:
            limit = expansion = 0
        if book.policy.care_staffing:
            self.care_peak = max(m["care_requested_gwh"] for m, _ in book.months)
            y["care_peak_gwh"] = self.care_peak
            y["task_peak_growth_gwh"] = self.task_growth
        ops = self.ops
        # Allocate equipment first. The pro rata task allocator is linear in
        # the order fraction, including installation and substitute hardware.
        left = min(self.build_hours, max(0, self.available - self.support))

        # At year end the just-settled volume is known. Size next year's
        # orders against it without changing operation or this year's work.
        scale = 1
        if book.policy.plan_equipment:
            volume = (y["annual_real_gdp_bn"] + y.get("staffing_gap_bn", 0)) / (
                self.opening_output_per_hour * self.hour_yield
            )
            scale = max(1, volume / self.requested)
            y["task_order_scale"] = scale

        def order(stock, cap, foreign, installers):
            bills = {}
            limits = ops | dict(
                cash_m=ops["cash_m"] + cap, fx_m=ops["fx_m"] + foreign, hours=ops["hours"] + installers
            )
            result = tasks.step(
                stock,
                self.config,
                self.world,
                limits,
                self.demand,
                self.wage,
                payments=bills,
                order_scale=scale,
                order_demand=self.order_demand,
            )
            return result, bills["investment"]

        # Grid stages have the same import fraction for each MW.
        from engine.technology import energy

        unit = energy._quote("grid", self.world, self.power["autonomy"])[0]
        share = unit["fx_m"] / unit["cash_m"]
        installers, competing, prior = left, 0, 0
        if network and "homes" in network:
            # Protect paid civil work from the rush to replace an ageing
            # grid cohort. Use a copy so no order or equipment is paid twice.
            budget = min(expansion, local / (1 - share)) if book.policy.dispatch_work else expansion
            preview = self.grid_order(
                deepcopy(self.grid),
                dict(
                    cash_m=self.supply["upkeep_m"] + budget,
                    fx_m=self.supply["input_m"] + fx,
                    hours=self.supply["hours"] + left,
                    gwh=fsum(self.gwh),
                    mm3=max(self.supply["mm3"], fsum(self.water) - ops["mm3"]),
                ),
                True,
            )
            hours = self.site_hours(book, network)
            # Only reserve the portion of this work affordable after the
            # equipment bid. Unused hours revert to the task programme.
            room = max(0, expansion - limit - preview["capital_m"])
            fraction = min(1, room / (fsum(network.values()) * 1000)) if any(network.values()) else 0
            if book.policy.dispatch_work:
                # Reserve prior stage labour, domestic cash and imported
                # components before pricing a competing machinery order.
                starts, prior, prior_h = self.grid_commitment(preview, unit)
                installers = max(0, left - prior_h)
                limit = min(limit, max(0, expansion - prior))
                competing = starts * unit["hours"] + hours * fraction
            else:
                installers = max(0, left - (preview["hours"] - self.supply["hours"]) - hours * fraction)

        foreign = max(0, fx - prior * share)
        domestic = max(0, local - prior * (1 - share))
        if self.progress and self.progress.rule["procurement"] == "import_systems":
            # A foreign system needs a paid, unassigned finished machine
            # import. Component invoices belong to the Iraqi suppliers.
            foreign = min(foreign, max(0, y["source_machines_orders_bn"] - y["source_machines_bn"]) * 1000)
        _, quote = order(self.tasks.copy(), limit, foreign, installers)
        local_cost = quote["cash_m"] - quote["fx_m"]
        fraction = min(1, domestic / local_cost) if local_cost else 1
        crew = quote["hours"] * fraction + competing
        if competing and crew > installers:
            fraction *= installers / crew
        work, bill = order(self.tasks, quote["cash_m"] * fraction, foreign, installers)
        check_same(work["saved_h"], self.saved, "new machines changed past work")
        check_same(work["upkeep_m"], ops["cash_m"], "changed service bill")
        check_same(work["input_m"] - bill["fx_m"], ops["fx_m"], "changed service imports")
        grid = self.supply
        grid_limit = max(
            0,
            min(expansion - bill["cash_m"], (local - bill["cash_m"] + bill["fx_m"]) / (1 - share)),
        )
        limits = dict(
            cash_m=grid["upkeep_m"] + grid_limit,
            fx_m=grid["input_m"] + max(0, fx - bill["fx_m"]),
            hours=grid["hours"] + max(0, left - bill["hours"]),
            gwh=fsum(self.gwh),
            mm3=max(grid["mm3"], fsum(self.water) - ops["mm3"]),
        )
        if network:
            self.schedule_works(book, y, network, limits, max(0, expansion - bill["cash_m"]), unit)
        build = self.grid_order(self.grid, limits, True)
        require(build["capital_m"] + 1e-5 >= y.get("grid_prior_bn", 0) * 1000,
                "new construction displaced prior grid stages")
        for key in ("supply_gwh", "upkeep_m"):
            check_same(grid[key], build[key], "changed grid service")
        spent = build["capital_m"] + work["capital_m"]
        foreign = build["input_m"] - grid["input_m"] + bill["fx_m"]
        require(
            spent <= expansion + 1e-6 and foreign <= fx + 1e-6 and spent - foreign <= local + 1e-6,
            "investment overspent",
        )
        setup = bill["hours"] + build["hours"] - grid["hours"]
        require(setup + y.get("network_site_h", 0) <= left + 1e-5, "overbooked construction hours")
        water = ops["mm3"] + build["mm3"]
        for i, (r, (m, _)) in enumerate(zip(book.physics, book.months, strict=True)):
            build_energy = build["gwh"] * self.gwh[i] / fsum(self.gwh) if fsum(self.gwh) else 0
            dispatch(r, build_energy)
            extra = water * self.water[i] / fsum(self.water) if fsum(self.water) else 0
            r["withdrawn_mm3"] += extra
            r["consumed_mm3"] += extra
            r["spill_mm3"] -= extra
            r["water_need_mm3"] += extra
            m.update(
                task_grid_gwh=grid["supply_gwh"] / 12,
                task_build_gwh=build_energy,
                task_water_mm3=extra,
            )
            require(
                r["reserved_gwh"] <= r["served_gwh"] + 1e-6 and r["spill_mm3"] >= -1e-6,
                "technology resources",
            )
        for k, r in work["by_task"].items():
            self.records.append(dict(year=y["year"], task=k, managed_h=0, managed_order_h=0, **r))
        reassigned = fsum(m["reassigned_h"] for m, _ in book.months)
        hired = fsum(m.get("care_hire_h", 0) for m, _ in book.months)
        if book.policy.care_staffing:
            y.update(
                care_hire_h=hired, care_hire_bn=fsum(m["care_hire_pay_m"] for m, _ in book.months) / 1000
            )
        y.update(
            service_reassigned_h=reassigned,
            task_capital_bn=work["capital_m"] / 1000,
            grid_capital_bn=build["capital_m"] / 1000,
            task_grid_imports_bn=foreign / 1000,
            task_grid_upkeep_bn=self.cost / 1000,
            task_grid_service_fx_bn=self.imports / 1000,
            task_grid_gwh=grid["supply_gwh"],
            task_gwh=self.task_energy,
            task_build_gwh=build["gwh"],
            task_water_mm3=water,
            grid_online_mw=build["grid_mw"],
            grid_completed_mw=build["completed_mw"],
            grid_demand_gwh=self.demand_gwh,
            grid_requested_mw=build["requested_mw"],
            grid_pipeline_mw=build["pipeline_mw"],
            grid_started_mw=build["started_mw"],
            grid_retired_mw=build["retired_mw"],
            task_service_rate=self.service["rates"]["service"] * book.eligibility,
            task_private_rate=self.private,
            task_public_rate=self.public,
            task_work_h=self.gross,
            task_eligible_h=work["gross_h"],
            task_saved_h=self.saved,
            task_support_h=self.support,
            task_setup_h=setup,
            task_build_pool_h=self.build_hours,
            required_work_h=self.gross - self.saved + self.support + reassigned + hired,
        )
        if book.policy.gateway:
            y.update(grid_build_fx_m=build["input_m"] - grid["input_m"],
                     grid_crew_h=build["hours"] - grid["hours"],
                     grid_upkeep_m=grid["upkeep_m"], grid_service_fx_m=grid["input_m"],
                     grid_operation_h=grid["hours"], grid_renewal_m=build["renewal_m"],
                     grid_unmatched_mw=build.get("unmatched_mw", 0))
            y.update(private_offered_h=max(0, book.offers * self.hours - self.public_hours))
        if book.policy.dispatch_work:
            y.update(task_requested_h=self.requested, task_public_h=self.public_hours,
                     private_available_h=self.available, private_needed_h=self.private_need,
                     private_assigned_h=self.assigned, private_work_share=self.work_cover,
                     task_unserved_h=self.requested - self.gross,
                     output_usd_h=self.opening_output_per_hour * self.hour_yield * 1e9)
            if "grid_followup_pool_h" in y:
                y["grid_peak_stage_h"] = build["started_mw"] * unit["hours"] * max(
                    energy.PROFILE["grid"]["stages"]
                )
        if "power" in book.policy.provision:
            y.update(grid_advance_replacement_mw=self.replacement, grid_decline_gwh=self.decline)
        return work["capital_m"] / 1000
