"""Annual national uses, production and trade in billions of constant 2024 USD."""

from math import fsum, isclose
from .catalogue import OPEN, N, mix, residents
from .domestic import Places, participation
from .prosperity import PURPOSES
from .trade import Trade, progress
from .resources import Suppliers

START_USE = OPEN.gdp * 247052733225465 / 363533634900000
INVENTORY = OPEN.gdp * 47516072060267 / 363533634900000
ABSORPTION = OPEN.gdp - OPEN.i - OPEN.oil - OPEN.x + OPEN.imp
ADJUSTMENT = ABSORPTION - START_USE - INVENTORY
DOMESTIC = OPEN.gdp - 0.92 * OPEN.oil - 0.72 * OPEN.x
USE_IMPORTS = 1 - (DOMESTIC - 0.5 * OPEN.i) / ABSORPTION


def balance(p, t, oil, pop, plant, buffer, legacy, trade, flows, supplier):
    """Choose investment under the supply, FX, renewal and consumption constraints."""
    r = t / N
    progress_local = 1 - (1 - r) ** p.early
    stock_rate = mix(INVENTORY / ABSORPTION, p.stockRate / 100, min(1, t / 9))
    adjustment = 0 if t else ADJUSTMENT
    protection = START_USE * pop / OPEN.pop * (1 + p.floorGain / 100) ** t
    floor = (protection + adjustment) / (1 - stock_rate)
    rate = mix(0.139, p.invest / 100, min(1, t / 6))
    upkeep = 0.07 * (plant + 0.92 * oil) + sum(
        0.05 * trade.products[k]["capital"] * v["capacity_bn"] for k, v in flows.items()
    )
    exports = legacy + sum(v["sold_bn"] for v in flows.values())
    fees = sum(v["fees_bn"] for v in flows.values())
    initial = sum((trade.products[k]["inputs"] + 0.08) * v["sold_bn"] for k, v in flows.items())

    def solve(fraction):
        mc = mix(USE_IMPORTS, p.domestic / 100, progress_local * fraction)
        mi = mix(0.5, p.kit / 100, progress_local * fraction)
        replaced = (exports - legacy) * 0.08 * r * fraction
        imported = 0.28 * legacy + initial - replaced
        net = exports - imported - fees
        external = net + 0.92 * oil
        available = external + buffer

        def consume(inv):
            local = (plant - (1 - mi) * inv) / (1 - mc)
            regular = max(0, (external - mi * inv) / mc)
            use = (
                ABSORPTION
                if not t
                else max(
                    0,
                    min(
                        (plant - (1 - mi) * inv) / 0.58,
                        (available - mi * inv) / mc,
                        plant + available - inv,
                        max(floor, min(local, regular)),
                    ),
                )
            )
            share = max(mc, 1 - (plant - (1 - mi) * inv) / use) if use else mc
            return use, share, (1 - mi) * inv + (1 - share) * use + external

        inv = (
            OPEN.i
            if not t
            else max(
                0,
                min(
                    rate * (plant + external),
                    (available - mc * floor) / mi,
                    (plant - 0.58 * floor) / (1 - mi),
                    plant + available - floor,
                    rate * (external + available * (1 - mc) / mc) / (1 - rate * (1 - mi / mc)),
                ),
            )
        )
        if inv > consume(inv)[2] * rate + 1e-9:
            lo, hi = 0, inv
            for _ in range(40):
                mid = (lo + hi) / 2
                if mid > consume(mid)[2] * rate:
                    hi = mid
                else:
                    lo = mid
            inv = lo
        use, share, gdp = consume(inv)
        saved = max(0, USE_IMPORTS - share) * use + (0.5 - mi) * inv + replaced
        return dict(
            saved=saved,
            gdp=gdp,
            inv=inv,
            use=use,
            share=share,
            mi=mi,
            imported=imported,
            net=net,
            fraction=fraction,
        )

    result = solve(1)
    if result["saved"] > supplier + 1e-8:
        lo, hi = 0, 1
        for _ in range(32):
            mid = (lo + hi) / 2
            if solve(mid)["saved"] <= supplier:
                lo = mid
            else:
                hi = mid
        result = solve(lo)
    for k, v in flows.items():
        v["inputs_bn"] = v["sold_bn"] * (
            trade.products[k]["inputs"] + 0.08 * (1 - r * result["fraction"])
        )
        v["net_bn"] = v["sold_bn"] - v["inputs_bn"] - v["fees_bn"]
    inv, use, share, mi, net = (result[k] for k in ("inv", "use", "share", "mi", "net"))
    spare = max(0, net + 0.92 * oil - share * use - mi * inv - max(0, p.fx - buffer))
    extra = max(0, min(spare, spare * p.recycle / 100, use * (0.42 - share) / 0.58)) if t else 0
    inventory = (use + extra) * stock_rate
    final = use + extra - inventory - adjustment
    imports = share * use + extra + mi * inv + oil * 0.08 + exports - net
    balance = exports + oil - imports
    closing = buffer + balance if t else buffer
    if closing < -1e-7:
        raise ValueError(f"Unfunded imports in {2026 + t}")
    return dict(
        annual_real_gdp_bn=result["gdp"],
        annual_real_consumption_bn=final,
        inventory_bn=inventory,
        opening_adjustment_bn=adjustment,
        investment_bn=inv,
        upkeep_bn=upkeep,
        renewal_paid_bn=min(inv, upkeep),
        protected_use_bn=protection,
        exports_bn=exports,
        legacy_bn=legacy,
        oil_bn=oil,
        inputs_bn=result["imported"],
        fees_bn=fees,
        net_exports_bn=net,
        imports_bn=imports,
        trade_bn=balance,
        capital_imports_bn=mi * inv,
        use_imports_bn=share * use + extra,
        closing_fx_bn=max(0, closing),
        supplier_bn=supplier,
        replaced_bn=result["saved"],
        domestic_capacity_bn=plant,
    )


def reconcile(y, flows, items, uses, activity):
    def same(a, b):
        if not isclose(a, b, rel_tol=1e-10, abs_tol=1e-7):
            raise ValueError(f"Unbalanced accounts in {y['year']}: {a} differs from {b}")

    same(
        y["annual_real_gdp_bn"],
        y["household_bn"]
        + y["public_bn"]
        + y["investment_bn"]
        + y["inventory_bn"]
        + y["opening_adjustment_bn"]
        + y["trade_bn"],
    )
    same(y["annual_real_consumption_bn"], sum(row["use_bn"] for row in uses))
    same(
        y["investment_bn"],
        y["home_bn"]
        + y["automation_bn"]
        + y.get("grid_capital_bn", 0)
        + y.get("industrial_order_bn", 0)
        + y.get("city_equity_bn", 0)
        + y["export_capital_bn"]
        + y["renewal_paid_bn"]
        + y["qualification_bn"]
        + y.get("programme_capital_bn", 0)
        + y.get("venture_capital_bn", 0),
    )
    if "owner_accrual_bn" in y:
        same(y["owner_accrual_bn"], sum(v["owner_accrual_bn"] for v in flows.values()))
        same(
            y["export_margin_bn"],
            y["owner_accrual_bn"] + sum(v["retained_margin_bn"] for v in flows.values()),
        )
        same(y["common_export_stock_bn"], sum(v["common_cost_bn"] for v in flows.values()))
    same(y["programmes_bn"], sum(v["investment_bn"] for v in items.values()))
    same(y["export_capital_bn"], sum(v["investment_bn"] for v in flows.values()))
    same(
        y["exports_bn"],
        y["new_sales_bn"]
        + y["repeat_sales_bn"]
        + y["legacy_bn"]
        + y.get("programme_exports_bn", 0)
        + y.get("city_exports_bn", 0)
        + y.get("venture_exports_bn", 0),
    )
    same(
        y["net_exports_bn"],
        sum(v["net_bn"] for v in flows.values())
        + 0.72 * y["legacy_bn"]
        + y.get("programme_exports_bn", 0)
        + y.get("city_exports_bn", 0)
        + y.get("venture_exports_bn", 0)
        - y.get("city_service_imports_bn", 0)
        - y.get("venture_foreign_bn", 0)
        - y.get("market_fx_bn", 0),
    )
    same(
        y["imports_bn"],
        y["use_imports_bn"]
        + y["capital_imports_bn"]
        + y["inputs_bn"]
        + y["fees_bn"]
        + 0.08 * y["oil_bn"],
    )
    if any(
        v["resident_uses_m"] + v["visitor_uses_m"] > v["capacity_m"] + 1e-7
        for v in activity.values()
    ):
        raise ValueError("Double-booked venue")
    for k in {a["parent"] for a in activity.values()}:
        if (
            sum(a["rights_bn"] for a in activity.values() if a["parent"] == k)
            > flows[k]["sold_bn"] + 1e-7
        ):
            raise ValueError("Licences exceed parent receipts")


def trajectory(p, proposals, plants=None, *, settlement=None):
    trade = Trade(p, proposals, settlement.policy if settlement else None)
    processors = Suppliers([] if plants is None else plants)
    if settlement is not None:
        settlement.processors = processors
    places = Places(p, settlement.policy.housing_plan if settlement else None)
    if places.cement and any(plant["resource"] == "Cement" for plant in processors.plants):
        raise ValueError("cement cannot also replace generic imports in the housing trial")
    if settlement is not None and (settlement.accommodation or places.cement):
        settlement.sites = places
    buffer, plant, supplier, trial, prior = p.fx, DOMESTIC, 0, 0, {}
    failure = None
    for t in range(N + 1):
        demo = residents(p, t)
        pop = demo["residents_m"]
        oil = 0 if t and p.halt else mix(OPEN.oil, p.oil, max(0, (t - p.hold) / (N - p.hold)))
        legacy = OPEN.x * max(0, 1 - progress(t))
        limit = places.factory_limit(t)
        live = t and settlement is not None
        if live:
            oil = settlement.oil
            legacy = settlement.legacy
            # Include the operating grid after last year's productivity carry-over.
            if settlement.production:
                settlement.production.operate(settlement)
            if settlement.competition:
                settlement.competition.open(t, trade, places, settlement.physics)
            if settlement.policy.service_push:
                from .visitors import Visitors

                if t == 1:
                    settlement.visitors = Visitors(
                        settlement.policy.service_push, settlement.data.p, p.visitor
                    )
                    trade.enable_visitors(settlement.visitors)
                trade.visit_factor = settlement.case["visitors"] * trade.visitors.rule["demand_factor"]
            if settlement.policy.gateway:
                if t == 1:
                    from .gateway import Gateway

                    settlement.gateway = trade.gateway = Gateway(settlement, trade, places)
                    plant *= settlement.policy.gateway["non_oil_factor"]
                trade.gateway.open(t, settlement, places, trade)
        if live and settlement.policy.demand_led:
            if t == 1 and settlement.policy.documented_orders is not None:
                from .fieldwork import books

                settlement.field_collections = []
                settlement.field_previous = {}
                strict = settlement.policy.delivery_records is not None
                records, settlement.field_results = books(
                    settlement.policy.documented_orders, trade.products, settlement.data.fx,
                    trials=settlement.trials, evidence=settlement.policy if strict else None,
                )
                if strict:
                    trade.reservations, trade.book = records
                else:
                    trade.book = records
            if trade.book is not None:
                # An expired order cannot generate a new customer's renewal.
                for name in trade.products:
                    buyers = {b for _, b, *_ in trade.book.get((name, demo["year"]), ())}
                    trade.previous[name] = fsum(
                        settlement.field_previous.get((name, b), 0) for b in sorted(buyers)
                    )
            trade.feedback = settlement.policy.feedback
            trade.relationships = settlement.relationships
            trade.price_bids()
        if live and settlement.portfolio:
            for item in trade.products.values():
                if item.get("source"):
                    item["ready"] = item["source"] in settlement.knowledge
        flows = trade.sell(t, buffer + 0.92 * oil + 0.72 * legacy, trial, limit)
        if live:
            # Only paid cohorts that have completed construction enter plant.
            opened = (
                settlement.industry.construction.pop(demo["year"], 0) / 1000
                if settlement.industry
                else 0
            )
            plant += opened / p.ratio
            supplier += opened * p.tooling / 100 / 1.5
            if opened > 0:
                settlement.factory_open = True
            y = demo | settlement.clear(plant, trade, flows, supplier)
            y.update(
                industrial_opened_bn=opened,
                industrial_pipeline_bn=fsum(settlement.industry.construction.values()) / 1000
                if settlement.industry
                else 0,
            )
        else:
            y = demo | balance(p, t, oil, pop, plant, buffer, legacy, trade, flows, supplier)
        coverage = min(1, y["renewal_paid_bn"] / y["upkeep_bn"]) if y["upkeep_bn"] else 1
        # Programme assets already enter the monthly vintage register.
        growth = max(
            0,
            y["investment_bn"]
            - y["renewal_paid_bn"]
            - y.get("programme_capital_bn", 0)
            - y.get("venture_capital_bn", 0)
            - y.get("industrial_order_bn", 0)
            - y.get("city_equity_bn", 0),
        )
        qualify = min(1 - trial, 0.05 * growth) if t and p.lead else 0
        trial += qualify
        tools = (growth - qualify) * p.robot / 100 if t else 0
        equipment = 0
        network = {}
        early = settlement.policy.front_load if live else None
        if early and y["year"] > early["through"]:
            early = None
        if live:
            if settlement.production:
                # Reconcile both halves against the machinery and domestic
                # invoices already paid this year. No second import charge.
                fx = fsum(
                    m["capital_imports_m"]
                    - m["machinery_m"]
                    - m.get("industrial_imports_m", 0)
                    - m.get("city_build_imports_m", 0)
                    + m.get("source_machine_saving_m", 0)
                    for m, _ in settlement.months
                )
                invoices = (
                    y["investment_bn"]
                    - y["programme_capital_bn"]
                    - y["venture_capital_bn"]
                    - y["industrial_order_bn"]
                    - y.get("city_equity_bn", 0)
                ) * 1000
                expansion = min(1, (growth - qualify) * 1000 / invoices) if invoices else 0
                if settlement.policy.civil_hours_per_m is not None:
                    strategy = settlement.policy.local_technology
                    network = places.network_bids(
                        t, early["works_years"] if early else 0,
                        social_year=strategy["social_completion"] if strategy else None,
                    )
                    if "housing" in settlement.policy.provision:
                        housing = places.shelter_bids(t, coverage)
                        network.update(housing)
                        y.update(repair_bid_bn=housing["repairs"], home_bid_bn=housing["homes"])
                        if "finishing" in housing:
                            y["finishing_bid_bn"] = housing["finishing"]
                # A larger offer applies only to quoted task machines. Unused
                # capacity remains available to other projects this year.
                task_offer = max(tools, (growth - qualify) * early["task_pct"] / 100) if early else tools
                equipment = settlement.production.invest(
                    settlement,
                    y,
                    task_offer * 1000,
                    (growth - qualify) * 1000,
                    max(0, fx) * expansion,
                    max(0, invoices - fx) * expansion,
                    network=network,
                )
                # Compare replacing homes after clearing the shortage with
                # giving repairs and housing priority from the first invoice.
                if (
                    network and "homes" in network and settlement.policy.dispatch_work
                    and settlement.policy.maintain_housing
                    and (settlement.years[-1][0]["remaining_gap"] <= 1e-6
                         or (settlement.policy.gateway or {}).get("shelter_first"))
                ):
                    network = settlement.production.shelter_award(settlement, y, network)
                elif network:
                    network = {k: cost * y["network_fill"] for k, cost in network.items()}
                    if "homes" in network:
                        # Keep the funded housing total. Repair the existing
                        # stock before paying for costlier new starts.
                        transfer = min(network["homes"], housing["repairs"] - network["repairs"])
                        network["repairs"] += transfer
                        network["homes"] -= transfer
                        y["network_site_h"] = settlement.production.site_hours(settlement, network)
                if settlement.sourcing:
                    # The task engine quotes a machine package. The procurement
                    # mix determines its actual imported content.
                    y["task_grid_equipment_bn"] = y["task_grid_imports_bn"]
                    if fx > 0:
                        y["task_grid_imports_bn"] *= max(
                            0, 1 - y["source_machine_saving_bn"] * 1000 / fx
                        )
                from .local_technology import accounts

                tech = settlement.production
                accounts(y, tech.records[-len(tech.config):], settlement, max(0, fx) / 1000)
                free = growth - qualify - y["grid_capital_bn"] - fsum(network.values())
                left = max(0, min(tools, free) - equipment)
                food = settlement.lines.invest(left)
                # Restore the national study's paid plant improvements. Extra
                # capacity has to fit the existing plant and actual paid orders.
                retrofit = min(
                    max(0, left - food), max(0, plant * (p.eff / 100 - 0.005) * coverage / 1.2)
                )
                y.update(food_tools_bn=food, retrofit_bn=retrofit)
                tools = equipment + food + retrofit
            else:
                tools = settlement.lines.invest(tools)
        reserved = fsum(network.values())
        room = max(0, growth - qualify - tools - y.get("grid_capital_bn", 0) - reserved)
        # Settle the year before allocating expansion capital. A shortage above
        # one 2024 dollar can redirect future plant, never this year's deliveries.
        export_share, works_share, priority = p.exportFund, p.buildShare, p.priority
        if live:
            export_share, works_share, priority = settlement.policy.allocation(
                p, y["year"], fsum(settlement.issuer.real_short) > 1e-9
            )
        export = trade.invest(
            t,
            flows,
            room * export_share / 100,
            trial,
            coverage,
            net_priority=bool(live and settlement.policy.net_priority),
            collection=settlement.collection if live else 1,
            goods_share=early["goods_share"] if early else (
                settlement.competition.rule["factory_first_share"] if live and settlement.competition else 0
            ),
        )
        home = room - export + reserved
        if live and settlement.visitors:
            from .visitors import TRAVEL

            travel = flows[TRAVEL]
            settlement.visitors.record(y["year"], travel)
            y.update(
                travel_trips_m=travel["visitor_trips_m"],
                travel_sales_bn=travel["sold_bn"],
                travel_investment_bn=travel["investment_bn"],
                travel_rooms=fsum(r["open_rooms"] for r in settlement.visitors.current),
            )
        retention = settlement.policy.tooling_retention if live else 0.6
        tooling = (room - export) * p.tooling / 100 * (1 if t <= 9 else retention) if t else 0
        assets, works = places.step(
            t, demo, home - tooling, coverage, works_share=works_share, housing_priority=priority,
            network=network,
        )
        if live and places.cement:
            assets["cement_works"] = places.cement.asset(y)
        use = y["annual_real_consumption_bn"]
        interim = y.get("interim_use_bn", 0)
        projects = y.get("partnership_bn", 0) + interim
        family, civic, uses, activities, trade.signals = participation(
            p,
            t,
            demo,
            use - projects,
            assets,
            flows,
            prior,
            trade.signals,
            paid_public=y["public_bn"] - projects if "public_bn" in y else None,
            extra_experiences=y.get("experiences_bn", 0),
            repeat_booking_share=settlement.policy.repeat_booking_share if live else 0,
            issuer=settlement.issuer if live else None,
            demand_led=bool(live and settlement.policy.demand_led),
        )
        if "interim_use_bn" in y:
            uses.append(uses[-1] | dict(category="Interim accommodation", use_bn=interim,
                                        per_person_usd=interim * 1000 / pop))
            civic += interim
        if "partnership_bn" in y:
            civic += y["partnership_bn"]
            for name, label in PURPOSES.items():
                cost = y[name + "_bn"]
                uses.append(
                    uses[-1] | dict(category=label, use_bn=cost, per_person_usd=cost * 1000 / pop)
                )
        if live:
            for label, amount in (
                ("issued_for_delivery_bn", y["issued_bn"]),
                ("real_delivery_bn", y["real_issue_bn"]),
                ("unavailable_bn", sum(m["physical_gap_m"] for m, _ in settlement.months) / 1000),
                (
                    "real_shortage_bn",
                    sum(m["real_shortage_m"] for m, _ in settlement.months) / 1000,
                ),
            ):
                if not isclose(sum(row[label] for row in uses), amount, abs_tol=1e-7):
                    raise ValueError(f"Unbalanced category totals for {label}")
        prior = activities
        civil = sum(v["civil_bn"] for v in assets.values())
        construction = (
            civil
            + y.get("city_builders_bn", 0)
            + 0.35 * tooling
            + 0.2 * (home - works["programmes_bn"] - tooling)
            + 0.25 * export
            + 0.2 * y["renewal_paid_bn"]
            + (
                fsum(
                    m["industrial_order_m"] - m["industrial_imports_m"]
                    for m, _ in settlement.months
                )
                / 1000
                if live and settlement.industry
                else 0
            )
        )
        if not failure and (coverage < 0.999999 or use < y["protected_use_bn"] - 1e-5):
            failure = y["year"]
        y.update(
            works,
            home_bn=home,
            tooling_bn=tooling,
            automation_bn=tools,
            qualification_bn=qualify,
            blocked_by_space_bn=sum(v["blocked_by_space_bn"] for v in flows.values()),
            factory_limit_bn=limit if p.outputPerMetre else None,
            export_capital_bn=export,
            export_share_pct=export_share,
            works_share_pct=works_share,
            housing_priority_pct=priority,
            annual_building_works_bn=construction if t else None,
            household_bn=family,
            public_bn=civic,
            annual_combined_use_per_resident_usd=use * 1000 / pop,
            annual_household_use_per_resident_usd=family * 1000 / pop,
            first_shortfall=failure,
            new_sales_bn=sum(v["new_bn"] for v in flows.values()),
            service_exports_bn=y.get("city_exports_bn", 0)
            + fsum(v["sold_bn"] for k, v in flows.items() if not trade.products[k].get("factory")),
            repeat_sales_bn=sum(v["repeat_bn"] for v in flows.values()),
            visitor_bn=sum(v["visitor_bn"] for v in activities.values()),
            licences_bn=sum(v["rights_bn"] for v in activities.values()),
            domestic_leisure_bn=sum(
                v["households_bn"] + v["public_bn"] for v in activities.values()
            ),
        )
        catalogue, trials = processors.serve(y, assets, flows, uses, settlement.months if live else ())
        if live and settlement.competition:
            # The first claim on tooling is adaptation to outstanding household orders.
            available_tools = max(0, tooling - y["plant_paid_bn"])
            first = min(available_tools, fsum(settlement.issuer.real_short), y["domestic_capacity_bn"])
            source = settlement.policy.sourcing
            settlement.competition.invest(
                y, 0 if settlement.strict else available_tools - first, 1 - 0.05 * (1 - coverage),
                1 - source["raw_share"] - source["advanced_share"], flows,
            )
            if settlement.shops:
                settlement.shops.close(settlement.competition, y, source)
        if live:
            settlement.close(y, activities, uses)
            if settlement.policy.housing_plan:
                from .housing import funding

                funding(y, assets, [m for m, _ in settlement.months], settlement.data.fx)
            if trade.gateway:
                trade.gateway.plan(t, trade, places, y, assets, flows, settlement)
        if t:
            if not isclose(
                buffer + y["trade_bn"] - y["foreign_returns_bn"] + y.get("net_financing_bn", 0)
                + y.get("outward_income_bn", 0) + y.get("personal_conversion_bn", 0),
                y["closing_fx_bn"],
                abs_tol=1e-7,
            ):
                raise ValueError("Foreign balance discrepancy")
        buffer = y["closing_fx_bn"]
        reconcile(y, flows, assets, uses, activities)
        if live and trade.book is not None:
            from .fieldwork import settle_costs

            settle_costs(settlement.field_pending, flows)
            settlement.field_collections.extend(settlement.field_pending)
        yield y, assets, flows, uses, activities, catalogue, trials
        wear = 1 - 0.05 * (1 - coverage)
        if live and settlement.production:
            settlement.production.hour_yield *= 1 + 0.005 * coverage + 1.2 * retrofit / plant
        plant = (
            plant * (1 + 0.005 * coverage) * wear
            + (home - works["programmes_bn"] - y.get("forward_tools_bn", 0)) / (p.ratio if t else 3)
            + works["commissioned_output_bn"]
            + min(plant * (p.eff / 100 - 0.005) * coverage, (tools - equipment) * 1.2)
        )
        # Specialised conversions cannot also grow general supplier capacity.
        general = tooling - y["plant_paid_bn"] - y.get("dedicated_bn", 0) - y.get("forward_tools_bn", 0)
        supplier = supplier * wear + general / 1.5
