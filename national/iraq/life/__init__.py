"""One monthly settlement for national production and household provision."""

import json
from pathlib import Path

from .accounts import trajectory as trajectory
from .catalogue import PATHS as PATHS, settings
from .prices import price_table
from .settlement import Policy, Settlement

DEFAULT_CASE = "basketFirst"
SHARED_CASE = "sharedProsperity"


def default_terms():
    """Fresh national assumptions for a run without an explicit scenario."""
    return transition_terms()


def handover_terms(*, expand=True):
    """Basket first with the full national payroll, employer protection and resident FX."""
    from .handover import terms

    case = equipped_terms() if expand else default_terms()
    case["population"] = "wpp2024"
    case["policy"]["handover"] = terms()
    if expand:
        from .provision import staffing_terms

        case["policy"]["care_staffing"] = staffing_terms()
        # Seek standby coverage for actual imported launch equipment only.
        industry = case["policy"]["industry"]
        industry["line_bn"] = sum(industry["orders_bn"]) * industry["import_share"]
    return case


def technology_terms():
    """National handover with separately dated AI and physical robotics bids."""
    from .technology_progress import transition

    case = handover_terms()
    case["policy"]["technology_progress"] = transition()
    # Dated offers already phase in adoption. Invite bids for the feasible
    # amount from the outset, without a second eight-year tender ramp.
    case["policy"]["local_technology"]["ramp_years"] = 1
    return case


def machine_terms():
    """Follow the machinery that equips Iraq's machine-making industries."""
    from .machine_tools import terms

    case = technology_terms()
    case["policy"]["machine_tools"] = terms()
    case["policy"]["protect_quantities"] = True
    return case


def gateway_terms(*, expansion=0.05, duty=0., outreach=True):
    """A national open-market path, retaining resident claims and the machinery transition."""
    from .gateway import processors, terms

    case = machine_terms()
    case["policy"]["later_investment_pct"] = case["changes"]["invest"]
    case["changes"]["invest"] = care_terms()["changes"]["invest"]
    wallet = wallet_terms()["policy"]["open_wallet"]
    wallet["foreign"]["duty"] = duty
    case["policy"].update(gateway=terms() | dict(duty=duty), open_wallet=wallet)
    if outreach:
        case["policy"]["international"] = outreach_terms()["policy"]["international"]
    case["plants"] = processors(expansion)
    return case


def international_terms():
    """An explicitly hypothetical, funded market trial within Basket first."""
    terms = default_terms()
    terms["policy"]["international"] = json.loads(
        (Path(__file__).with_name("data") / "relationships.json").read_bytes()
    )
    return terms


def wallet_terms():
    """Compare two bids for discretionary purchases out of recirculated supplier cash."""
    terms = international_terms()
    common = dict(life=4, quality=1, brand=1, delivery=2, documents=0, delay=2, maintenance=12)
    terms["policy"]["open_wallet"] = dict(
        share=0.05, willingness=32, home=dict(common, price=100),
        foreign=dict(common, price=90, duty=0, preference=0, origin_verified=False, utilisation=0),
    )
    return terms


def outreach_terms(*, wallet=False, reinvestment=0.5, wider=True):
    """Leave ordinary bids open and test additional sales to unreached customers."""
    from .outreach import expand

    terms = wallet_terms() if wallet else international_terms()
    market = terms["policy"]["international"]
    market.update(wait_for_capacity=True, reinvestment=reinvestment)
    if wider:
        expand(market)
    return terms


def shared_terms():
    """Historical Shared prosperity comparison, kept on its own calendar."""
    return json.loads(Path(__file__).with_name("prosperity.json").read_bytes())


def advance_orders(orders, share):
    """Move the same fraction of each 2030/31 lot two years earlier, once."""
    from .catalogue import check

    check(share, "launch transfer", 0, 1)
    if len(orders) != 5:
        raise ValueError("Expected five annual factory bids")
    bids = list(orders)
    for i in (3, 4):
        transfer = share * bids[i]
        bids[i - 2] += transfer
        bids[i] -= transfer
    return bids


def investment_schedule():
    return json.loads(Path(__file__).with_name("front_load.json").read_bytes())


def early_terms():
    """Same household rules and credit line, with different procurement dates."""
    terms = shared_terms()
    timing = investment_schedule()
    terms["changes"]["outputPerMetre"] = timing["outputPerMetre"]
    terms["policy"]["front_load"] = timing["front_load"]
    industry = terms["policy"]["industry"]
    industry["orders_bn"] = advance_orders(industry["orders_bn"], timing["launch_transfer"])
    industry["cover_months"] = timing["cover_months"]
    return terms


def service_terms(*, early=True):
    """Use the same catalogues and household rights on either construction calendar."""
    from .visitors import DATA

    terms = early_terms() if early else shared_terms()
    terms["changes"]["outputPerMetre"] = investment_schedule()["outputPerMetre"]
    terms["policy"]["service_push"] = DATA["policy"].copy()
    return terms


def competitive_terms(*, allowance_pct=None):
    """Use the gradual visitor schedule, delivered export bids and domestic supplier quotes."""
    from .competition import DATA

    terms = service_terms()
    terms["policy"]["service_push"].update(visitor_share=0.02, product_share=0.05)
    terms["policy"]["competition"] = DATA["policy"].copy()
    if allowance_pct is not None:
        terms["policy"]["competition"]["allowance_pct"] = allowance_pct
    return terms


def transition_terms():
    """Reserve the current basket during the industrial build-out."""
    terms = care_terms()
    terms["changes"]["invest"] = 52
    terms["policy"].update(
        basket_first=True, invoice_payroll=True, remittance_lag=0, import_fallback=0.85,
        demand_led=True, feedback=True, retained_payout=None,
    )
    terms["policy"]["industry"]["line_bn"] = 150
    return terms


def provision_terms():
    """Run the physical delivery rules on the same Basket first opening accounts."""
    terms = transition_terms()
    terms["policy"]["provision"] = ["water", "power", "housing", "care"]
    # An offer to all staff whose tasks have been automated. Test partial
    # willingness and qualification separately before relying on those shifts.
    terms["policy"]["local_technology"]["public_redeployment"] = 1
    return terms


def equipped_terms():
    """Pair the physical plan with metered service equipment and domestic suppliers."""
    terms = provision_terms()
    terms["policy"].update(routine_tools=True, local_service_tools=True)
    return terms


def care_terms():
    """One candidate from the multi-objective search, available in both readers."""
    terms = wellbeing_terms()
    terms["changes"]["invest"] = 48
    terms["policy"]["service_plan"]["care_share"] = 0.60
    terms["policy"]["service_push"]["export_pct"] = 15
    terms["policy"]["tooling_retention"] = 1
    return terms


def wellbeing_terms():
    """Buy the inputs that can be paid for and ask for services as population grows."""
    terms = development_terms()
    terms["policy"]["spares_floor_m"] = 0
    terms["policy"]["service_plan"] = dict(
        order_fx=True, fund_population=True, capacity=1, materials_kg=None,
        payroll_only=True, care_share=0.5, cover_all=True,
    )
    return terms


def development_terms():
    """Iraqi-owned technology, public service capacity and delivery-backed family income."""
    from .local_technology import DATA

    terms = family_terms()
    terms["policy"]["local_technology"] = DATA["policy"].copy()
    terms["changes"].update(DATA["investment"])
    terms["policy"]["prosperity"]["foreign_share"] = DATA["foreign_share"]
    return terms


def family_terms(demand=1.0, redemption=1.0, export_pct=21, *, adapt=True):
    """Reopen old claims, then clear new resident orders against residual supply."""
    terms = competitive_terms()
    terms["policy"].update(family_orders=demand, family_return=redemption, family_tooling=adapt)
    terms["policy"]["service_push"]["export_pct"] = export_pct
    return terms


# Only match values with common definitions. Programme money is in USD
# millions and follows the existing settlement conventions.
PROGRAMME_FIELDS = """population children working_age older workforce employment
offered_jobs accepted_jobs payroll_m salary_arrears_m guarantee_catchup_m
unmet_essentials_m voluntary_saving_m experiences_m enterprise_saving_m
common_dividend_m export_claim_m lease_m food_rebate_m
service_target_m service_paid_m service_unfunded_m service_powered service_funded
low_cash low_basket low_real low_margin price_index covered joint_access
distribution_usd reserves denied_m debt reliability water_fulfilled water_short unserved_gwh active_capital_m
capital_per_person places cultural_visits paid_care_places ai_shorter ai_displaced
savings_orders_m savings_spent_m  retail_index inflation ready_fraction real_credit_iqd tracked_spent_m tracked_saved_m
tracked_wages_m outside_stock_m merchant_retired_m public_retired_m
issued_m claim_issue_m family_orders_m family_issue_m family_retired_m family_iqd real_family_iqd retired_m issue_stock_m treasury_credit_m physical_gap_m real_shortage_m sales_investment_m sales_machinery_m
guarantee_due_m guarantee_paid_m guarantee_gap_m guarantee_iqd required_iqd reliable_iqd
living_gap_m choice_iqd first_deficit first_gap_month worst_cash_group worst_gap_iqd
cash_failed_people cash_failed_households access_unknown_people access_unknown_households
oil_receipts_m crude_m oil_due_m oil_cost_m tax_m investment_m deferred_investment_m
support_paid_m unpaid_salary_m blocked_m guarantee_arrears_m deferred_programme_m
revenue arrears va fx exports direct cash dividend beneficial_m overlap lapsed""".split()


def coupled(
    p,
    plan="integrated",
    future="reference",
    rights="limited",
    ownership=1.0,
    automation=0.32,
    policy=None,
    proposals=None,
    plants=None,
    ventures=None,
    *,
    include_statements=False,
):
    from iraq import run
    from iraq.audit import verify_settlement, verify_claims, verify_external, verify_prosperity

    terms = {"monthly_iqd": 0} if plan == "continuation" else {}
    if policy is not None:
        if not isinstance(policy, dict) or set(policy) - Policy.__dataclass_fields__.keys():
            raise ValueError("Unknown settlement policy")
        terms.update(policy)
    book = Settlement(
        p,
        Policy(**terms),
        [] if proposals is None else proposals,
        [] if plants is None else plants,
        ventures,
    )
    result = run(
        plan,
        future,
        rights=rights,
        ownership=ownership,
        automation=automation,
        population=p,
        settlement=book,
    )
    book.stream.close()
    if book.policy.gateway:
        if book.policy.makers is not None:
            book.gateway.makers.verify(book.years, book.gateway.freight.rows)
            result.update(makers=book.gateway.makers.history, maker_sites=book.gateway.makers.locations)
        if book.gateway.processing:
            book.gateway.processing.verify(book.years, book.gateway.freight.rows, book.policy.sourcing)
            result["transit_work"] = book.gateway.processing.rows
        if book.gateway.freight:
            result["freight"] = book.gateway.freight.rows
        result.update(gateway_lines=book.gateway.lines, gateway_skills=book.gateway.skills,
                      gateway_works=book.gateway.works)
    if book.handover:
        if book.handover.register.decisions:
            result["appeal_decisions"] = [r.copy() for r in book.handover.register.decisions]
        if book.handover.employers.history:
            result["employer_receipts"] = book.handover.employers.history
        if book.handover.register.history:
            result["linked_residents"] = book.handover.register.history
        result.update(worker_roles=book.handover.work, resident_provision=book.handover.provision,
                      transition_support=book.handover.support, personal_fx=book.handover.fx,
                      regional_provision=book.handover.regions)
    if book.policy.delivery_records is not None:
        from .delivery_evidence import closed_years

        result["evidence_years"] = closed_years(book)
        result["closed_fx"] = book.closed_fx
    if book.policy.documented_orders is not None:
        result["field_results"] = book.field_results
        result["field_collections"] = book.field_collections
    if book.relationships:
        from .markets import verify

        result.update(market_work=book.relationships.work, buyer_orders=book.relationships.sales,
                      market_attribution=book.relationships.credits)
        if book.relationships.outreach:
            result["market_plans"] = book.relationships.plans
        verify(result, book.years, book.policy.international, book.data.fx)
    result["claims"] = book.claims.events
    verify_claims(result, book.data.fx)
    if book.policy.feedback and book.policy.receipt_bridge and book.policy.remittance_lag:
        from iraq.audit import verify_receipts

        verify_receipts(result["monthly"])
    if plants:
        from iraq.audit import verify_processors

        result["processor_invoices"] = book.processors.invoices
        verify_processors(book.years, result["monthly"], book.processors.invoices, plants)
    result["input_orders"] = []
    for order in book.processors.orders:
        for area in book.data.areas:
            share = area["residents"] / book.data.a["census"]["people"]
            result["input_orders"].append(
                dict(
                    area=area["area"],
                    **{k: v * share if k.endswith("_m") else v for k, v in order.items()},
                )
            )
    partnership = (0, 0)
    prior_sales = (0, 0)
    fx, payable, unpaid = p.fx * 1000, 0, 0
    for i, (annual, (y, *_)) in enumerate(zip(result["annual"], book.years[1:], strict=True)):
        months = result["monthly"][12 * i : 12 * (i + 1)]
        if book.policy.flexible_power or book.policy.flexible_orders is not None:
            from iraq.audit import verify_rescheduling

            orders = book.policy.flexible_orders
            verify_rescheduling(y, months, book.policy.flexible_power, book.data.t,
                                orders[12*i:12*i+12] if orders is not None else None)
        if book.policy.family_orders is not None:
            from iraq.audit import verify_family, verify_deliveries
            from .catalogue import DESIGN

            prior_sales = verify_family(
                months, annual["population"], book.policy.family_orders,
                book.policy.family_return, prior_sales,
            )
            supply = ([v / 100 for v in DESIGN["shares"]["household_start"]] if not i else
                      [r["next_supply_share"] for r in book.years[i][3] if r["payer"] == "household"])
            categories = [r for r in book.years[i+1][3] if r["payer"] == "household"]
            verify_deliveries(categories, months, supply, y, family=True,
                              adapt=book.policy.family_tooling, policy=book.policy)
        if book.policy.front_load or book.policy.service_push:
            from iraq.audit import verify_allocation

            verify_allocation(y, annual, p, terms, months)
        verify_external(
            y, months, book.policy.industry,
            {v["year"]: v for v, *_ in book.years[1 : i + 1]},
            outward=book.policy.outward, continuity=book.fx_targets,
        )
        if book.policy.prosperity:
            partnership = verify_prosperity(
                y, months, book.policy.prosperity, *partnership, previous=book.years[i][0],
                retained_payout=book.policy.retained_payout
            )
        previous = result["annual"][i - 1]["issue_stock_m"] if i else 0.0
        before = result["annual"][i - 1] if i else {}
        verify_settlement(
            y,
            annual,
            months,
            fx,
            payable,
            unpaid,
            previous,
            before.get("tracked_saved_m", 0),
            before.get("retail_index", 1),
        )
        fx, payable, unpaid = annual["reserves"], annual["oil_due_m"], annual["guarantee_arrears_m"]
    if book.accommodation:
        from iraq.audit import verify_accommodation

        verify_accommodation(book.years, result["monthly"], result["annual"], book.accommodation, book.data.fx)
    if book.policy.housing_plan or book.policy.continuity_rule == "construction":
        from iraq.audit import verify_housing

        verify_housing(book.years, result["monthly"], book.policy, p, book.data.fx)
    if book.visitors:
        from iraq.audit import verify_visitors

        verify_visitors(book.years[1:], book.visitors.records, book.visitors)
        result["visitor_routes"] = book.visitors.records
    if book.competition:
        from iraq.audit import verify_competition

        result["domestic_bids"] = book.competition.records
        shops = book.shops.rows if book.shops else None
        verify_competition(book.years[1:], result["domestic_bids"], result["monthly"], book.policy, shops)
        if shops is not None:
            from .machine_tools import verify

            verify(book.policy, p.kit / 100, [y for y, *_ in book.years[1:]],
                   result["domestic_bids"], result["monthly"], shops)
            result["machine_tools"] = shops
    if book.production:
        from iraq.audit import verify_productivity, verify_development
        from .human import SITES, indicators

        previous, prior_tasks, vintages = None, None, {}
        n, m = len(book.production.config), len(book.contracts.lines)
        for i, (y, assets, *_) in enumerate(book.years[1:]):
            tasks = book.production.records[i * n : (i + 1) * n]
            services = book.contracts.records[i * m : (i + 1) * m]
            for site in SITES:
                y["open_" + site] = assets[site]["operational"]
                y[site + "_investment_bn"] = assets[site]["investment_bn"]
            target = 1 if "care" in book.policy.provision else (book.policy.service_plan or {}).get("care_target")
            y.update(indicators(y, result["annual"][i], services, previous, care_target=target))
            verify_productivity(
                y, result["monthly"][i * 12 : (i + 1) * 12], tasks, services, previous, prior_tasks
            )
            verify_development(y, result["annual"][i], result["monthly"][12*i:12*(i+1)],
                               tasks, services, previous, terms, vintages)
            previous, prior_tasks = y, tasks
        if book.policy.attainment is not None:
            from .attainment import account
            national = [y for y, *_ in book.years[1:]]
            result["attainment"] = account(national, result["monthly"], book.policy.attainment,
                                           book.policy.prosperity["weights"]["science"], book.data.fx)
            for y, line in zip(national, result["attainment"], strict=True):
                y.update(hdi_programme=line["hdi"], hdi_programme_gap=line["gap"])
        if book.production.progress:
            from .technology_progress import verify

            verify(book.policy, [y for y, *_ in book.years[1:]], book.production.records, result["monthly"])
        if book.trials:
            from .trials import verify as verify_trials

            result["production_trials"] = verify_trials(book.policy, shops, book.production.records)
        result["automation"] = book.production.records
        result["services"] = book.contracts.records
    if book.sourcing:
        from iraq.audit import verify_sourcing

        experience = sales = 0
        for i, (y, *_) in enumerate(book.years[1:]):
            experience, sales = verify_sourcing(
                y, result["monthly"][12 * i : 12 * i + 12], book.policy.sourcing, experience, sales
            )
        result["sourcing"] = [
            {k: v for k, v in m.items() if k in ("year", "month") or k.startswith("source_")}
            for m in result["monthly"]
        ]
    if book.city:
        from iraq.audit import verify_city

        verify_city(result["monthly"], book.policy.free_city)
        result["free_city"] = [
            {k: v for k, v in m.items() if k in ("year", "month") or k.startswith("city_")}
            for m in result["monthly"]
        ]
    if book.portfolio:
        from iraq.audit import verify_ventures

        result["ventures"] = book.portfolio.records
        verify_ventures(result["ventures"], result["monthly"], book.portfolio.rule)
    if include_statements:
        from .external import statements

        result.update(statements(result["monthly"], book.data.fx))
        if book.policy.basket_first:
            from .necessities import deliveries

            result["necessities"] = list(deliveries(
                result["monthly"], result["statements"], book.issuer.batches, book.data.fx, book.policy.basket_stock
            ))
        if book.handover:
            from .handover import audit

            audit(result, book.policy.handover, book.data.fx)
            if book.policy.care_staffing:
                from .provision import verify_expansion

                verify_expansion(result, book.policy.care_staffing)
    return book.years, result


def compare(
    population="fall1",
    package="build",
    changes=None,
    proposals=None,
    plants=None,
    plan="integrated",
    future="reference",
    rights="limited",
    ownership=1.0,
    policy=None,
    automation=None,
    ventures=None,
):
    """Start from Basket first. Explicit policies and other plans select their own rules."""
    if plan == "integrated" and policy is None:
        terms = default_terms()
        policy = terms["policy"]
        if changes is not None and not isinstance(changes, dict):
            raise ValueError("Unknown national controls")
        changes = terms["changes"] | (changes or {})
        if automation is None:
            automation = terms["automation"]
    return replay(
        population,
        package,
        changes,
        proposals,
        plants,
        plan,
        future,
        rights,
        ownership,
        policy,
        0.32 if automation is None else automation,
        ventures,
    )


def replay(
    population="fall1",
    package="build",
    changes=None,
    proposals=None,
    plants=None,
    plan="integrated",
    future="reference",
    rights="limited",
    ownership=1.0,
    policy=None,
    automation=0.32,
    ventures=None,
):
    """Run a complete scenario without inheriting the opening national assumptions."""
    from .catalogue import PROJECTIONS

    if population in PROJECTIONS:
        if {"migration", "flow", "birthChange", "deathChange", "pop"}.intersection(changes or {}):
            raise ValueError("Select either a dated population projection or demographic overrides")
        p = settings("medium", package, changes)
        p.projection = population
        p.pop = PROJECTIONS[population]
    else:
        p = settings(population, package, changes)
    inactive = sorted({"recycle", "stockRate"}.intersection(changes or {}))
    if inactive:
        import warnings

        warnings.warn(
            "Annual replay only, unused by monthly settlement: " + ", ".join(inactive), stacklevel=2
        )
    rows = {
        key: []
        for key in (
            "national",
            "construction",
            "trade",
            "uses",
            "activities",
            "opportunities",
            "processors",
        )
    }
    years, settled = coupled(
        p,
        plan,
        future,
        rights,
        ownership,
        automation,
        policy,
        proposals,
        plants,
        ventures,
        include_statements=True,
    )
    for year, assets, trade, uses, activities, opportunities, processors in years:
        label = dict(
            population_case=population, package=package, year=year["year"], currency="2024 USD"
        )
        rows["national"].append(label | year)
        for key, data in (
            ("construction", assets.values()),
            ("trade", trade.values()),
            ("uses", uses),
            ("activities", activities.values()),
            ("opportunities", opportunities),
            ("processors", processors),
        ):
            rows[key].extend(label | r for r in data)
    rows["prices"] = price_table(rows["national"])
    for actual, annual in zip(rows["national"][1:], settled["annual"], strict=True):
        if (
            actual["year"] != annual["year"]
            or abs(actual["residents_m"] * 1e6 - annual["population"]) > 1e-5
        ):
            raise ValueError("Settlement and domestic planning use different populations")
    for k, v in settled.items():
        rows["programme_" + k] = v
    return rows
