"""Order additional public services against measured shortages and paid resources."""

from math import fsum

from engine.social import services
from inputs.transition import require


def staffing_terms():
    # Scenario inputs for community support work. No clinical qualification
    # or individual enrolment is inferred from these FTE equivalents.
    return dict(
        mentor_hours=40,
        seasonal_water=True,
        paid_transfers=True,
        mentor_share=1,
        completion=0.9,
        annual_retention=0.98,
        take_up=1,
        targeted_upgrades=1,
    )


def validate_rosters(rosters):
    """Provider filings cover additional shifts after all existing commitments."""
    from .register import CALENDAR, fields, reference
    from .catalogue import check

    require(isinstance(rosters, dict), "care rosters by month")
    seen = set()
    for date, providers in rosters.items():
        require(date in CALENDAR and isinstance(providers, list), "care roster month")
        sites = set()
        for p in providers:
            fields(p, "site source equipped_h qualified_h accepted_h")
            site, source = reference(p["site"]), reference(p["source"])
            require(source not in seen and site not in sites, "duplicate care roster")
            seen.add(source)
            sites.add(site)
            equipped = check(p["equipped_h"], "equipped hours")
            qualified = check(p["qualified_h"], "qualified hours", 0, equipped)
            check(p["accepted_h"], "accepted hours", 0, qualified)


def roster_hours(policy, year, month):
    rows = policy["rosters"].get(f"{year}-{month:02d}", [])
    return {
        "care_roster_" + k: fsum(r[k] for r in rows) for k in ("equipped_h", "qualified_h", "accepted_h")
    }


def hire_offer(contracts, book, staff, work, inputs, room, rest):
    """Quote only voluntary, qualified time beyond paid public shifts.

    Inputs cost I per unit of fill and staff require H hours. After free
    redeployment S, the bill at fill f is I*f + wage*max(0,H*f-S).
    """
    tech = book.production
    policy = book.policy.care_staffing
    monthly = tech.hours / 12
    retained = tech.public_hours / tech.hours
    private = max(0, book.offers - retained) * min(book.take_up, tech.required_ratio)
    pool = max(0, book.workforce - retained - private) * policy["take_up"]
    eligible = min(contracts.qualified, pool)
    evidence = {}
    if "rosters" in policy:
        # The budget preview and final settlement use the same month.
        evidence = roster_hours(policy, book.case["year"], len(book.months) + 1)
        eligible = min(eligible, evidence["care_roster_accepted_h"] / monthly)
    shifts = eligible * monthly / 1e6
    cost = tech.wage
    needed = work + rest
    # Time off is for redeployed staff only.
    affordable = min(
        services.coverage(room, inputs), services.coverage(room + staff * cost, inputs + needed * cost)
    )
    return dict(
        treasury=affordable,
        staff=min(services.coverage(staff, rest), services.coverage(staff + shifts, needed)),
    ), dict(
        **evidence,
        care_willing_fte=pool,
        care_qualified_fte=contracts.qualified,
        care_vacancy_h=max(0, needed - staff) * 1e6,
        care_hour_usd=cost,
        care_input_quote_m=inputs,
        care_required_staff_h=work * 1e6,
        care_spare_h=staff * 1e6,
        care_connection=contracts.connection,
    )


def placement(book, hire, pay, room):
    """Offer available paid shifts at the higher of scale and protected pay.

    Retain existing ordinary hires. Allow private re-entry first. Book only
    a funded wage premium after purchasing care and paying base salaries.
    The next settlement reassesses the full rights if the job disappears.
    """
    transition = book.handover
    prior = transition.previous
    policy = book.policy.care_staffing
    monthly = book.production.hours / 12
    posts = hire * 1e6 / monthly
    uptake = transition.rule["transfer_uptake"] if policy["paid_transfers"] else 0
    openings = posts
    candidates = premium = 0
    if prior:
        retained = (prior["care_posts_fte"] - prior["care_transfer_fte"]) * policy[
            "annual_retention"
        ] ** (1 / 12)
        openings = max(0, posts - retained)
        if transition.exposed:
            private = max(0, book.offers - book.production.public_hours / book.production.hours)
            willing = private * min(book.take_up, book.production.required_ratio)
            returning = (
                max(0, willing - prior["private_accepted_fte"]) * transition.rule["transfer_uptake"]
            )
            candidates = max(0, transition.exposed - returning) * uptake
            indexed = transition.lost_pay * book.money.price / transition.exposed
            premium = max(0, indexed - monthly * book.production.wage / 1e6)
    matched = min(openings, candidates)
    if premium:
        matched = min(matched, max(0, room - pay) / premium)
    return dict(
        care_posts_fte=posts,
        care_openings_fte=openings,
        care_candidates_fte=candidates,
        care_transfer_fte=matched,
        care_premium_m=matched * premium,
        care_hire_pay_m=pay + matched * premium,
    )


def care_offer(
    contracts, book, row, order, actual, spare, p, a, assisted, fx, power, factor, accessible
):
    """Price only uncovered care. The regular order retains all its inputs.

    The service engine quotes per adult per year. Here paid hours and cash
    are in millions per month until the final conversion to clock hours.
    """
    care = [(r, w) for r, w in contracts.lines if r["family"] == "care"]
    original = {r["id"]: r["paid_h"] + r["volunteer_h"] for r, _ in care}
    need = contracts.needs * 52 * factor
    base = order["services"].get("care", 0) * actual
    # Access is an upper bound, not evidence of an individual receiving care.
    reach = min(1, accessible / book.service_target) if book.service_target else 0
    gap = max(0, need * reach - base)
    # Do not demand new volunteer shifts. Use willing paid staff remaining
    # after learning, culture, ecology and the original care programme.
    terms = p | dict(care=1, care_budget=1, local=0, paid_cover=1, cover_all=True, payroll_only=True)
    inputs = (care, terms, a, assisted)
    args = (gap / (52 * factor), 0, power, True)
    quote = services.operate(*inputs, 0, *args, prepaid_staff=True)
    proposal = services.operate(*inputs, quote["requested"], *args, prepaid_staff=True)
    # Staff can opt to take a share of the work avoided on *delivered*
    # additional services as time off. Quote both hours per unit, then
    # scale both by the same fill, including when a non-labour input binds.
    choice = book.policy.routine_time_off
    rest = choice * fsum(line.get("routine_h", 0) for line in proposal["lines"]) * factor
    staff = spare / 1e6
    available = dict(
        treasury=(row["care_room_m"], proposal["cost"] * factor),
        staff=(staff, proposal["work"] * 52 * factor + rest),
        imports=(max(0, fx - order["imports"] * actual), proposal["imports"] * factor),
        energy=(max(0, power * factor - order["energy"] * actual), proposal["energy"] * factor),
        water=(
            max(0, a["wet"] * p["water"] * factor - order["water"] * actual),
            proposal["water"] * factor,
        ),
    )
    if p["materials"] is not None:
        available["materials"] = (
            max(0, p["materials"] / a["cost"] * factor - order["materials"] * actual),
            proposal["materials"] * factor,
        )
    ratios = {k: services.coverage(have, want) for k, (have, want) in available.items()}
    staffing = {}
    if book.policy.care_staffing:
        hiring, staffing = hire_offer(
            contracts,
            book,
            staff,
            proposal["work"] * 52 * factor,
            proposal["cost"] * factor,
            row["care_room_m"],
            rest,
        )
        ratios.update(hiring)
    limiting = min(ratios, key=ratios.get)
    fill = ratios[limiting]
    rows = []
    for line in proposal["lines"]:
        rows.append(
            {
                k: v if k == "id" else v * factor * (1 if k == "ordered" else fill)
                for k, v in line.items()
            }
        )

    def total(key):
        return fsum(r[key] for r in rows)

    extra = fsum(r["delivered"] * original[r["id"]] for r in rows)
    require(extra <= gap + 1e-6 and total("voluntary_h") < 1e-6, "invalid extra care")
    if staffing:
        capacity = min(staffing["care_willing_fte"], contracts.qualified) * book.production.hours / 12e6
        if "care_roster_accepted_h" in staffing:
            capacity = min(capacity, staffing["care_roster_accepted_h"] / 1e6)
        hire = min(capacity, max(0, total("paid_h") + rest * fill - staff))
        staffing.update(
            care_requested_gwh=max(
                0, order["energy"] * actual + proposal["energy"] * factor - row["service_allocation_gwh"]
            ),
            care_hire_h=hire * 1e6,
            **placement(
                book, hire, hire * staffing["care_hour_usd"], row["care_room_m"] - total("cash")
            ),
            care_reachable_h=need * reach * 1e6,
            care_fill=fill,
        )
    deferred = book.policy.care_after_opening and not book.factory_open
    return rows, dict(
        **(
            dict(extra_care_routine_h=total("routine_h") * 1e6, care_time_off_h=rest * fill * 1e6)
            if choice
            else {}
        ),
        **staffing,
        care_need_h=need * 1e6,
        base_care_h=base * 1e6,
        extra_care_h=extra * 1e6,
        care_gap_h=max(0, need - base - extra) * 1e6,
        extra_care_limit="opening" if deferred else limiting if fill < 1 - 1e-8 else proposal["limit"],
        extra_care_bid_m=quote["requested"] * factor,
        extra_care_m=total("cash"),
        extra_care_fx_m=total("imports"),
        extra_care_staff_h=total("paid_h") * 1e6,
        extra_care_gwh=total("power_kwh"),
        extra_care_mm3=total("water_m3"),
        extra_care_material_t=total("material_kg") * 1000,
    )


def verify_expansion(result, policy):
    """Reconcile training, care payroll, power and water for the entire country."""
    from iraq.audit import equal

    trained = 0
    prior = None
    keep = policy["annual_retention"] ** (1 / 12)
    months = result["monthly"]
    for i, (m, w) in enumerate(zip(months, result["worker_roles"], strict=True)):
        monthly = w["full_time_month_h"]
        equal("opening care qualifications", m["care_qualified_fte"], trained)
        hours = m["care_training_h"]
        require(0 <= hours <= m["care_mentor_h"] * policy["mentor_share"] + 1e-6, "unfunded mentoring")
        graduates = hours * policy["completion"] / policy["mentor_hours"]
        equal("completed care preparation", m["care_graduated_fte"], graduates)
        posts = m["care_hire_h"] / monthly
        if "rosters" in policy:
            for key, value in roster_hours(policy, w["year"], w["month"]).items():
                equal("provider roster", m[key], value)
            require(m["care_hire_h"] <= m["care_roster_accepted_h"] + 1e-6, "unstaffed care shift")
        equal("hired care posts", m["care_posts_fte"], posts)
        equal("worker care posts", w["care_posts_fte"], posts)
        require(0 <= posts <= min(trained, m["care_willing_fte"]) + 1e-6, "care staff unavailable")
        trained = trained * keep + graduates
        equal("closing care qualifications", m["care_next_fte"], trained)
        standard = m["care_hour_usd"] * monthly / 1e6
        matched = w["care_transfer_fte"]
        incumbent = (prior["care_posts_fte"] - prior["care_transfer_fte"]) * keep if prior else 0
        openings = max(0, posts - incumbent)
        equal("care openings", m["care_openings_fte"], openings)
        require(
            0 <= matched <= min(openings, m["care_candidates_fte"]) + 1e-6
            and (policy["paid_transfers"] or not matched),
            "unsupported placement",
        )
        indexed = (
            prior["insured_real_m"] * w["price"] / prior["exposed_fte"]
            if prior and prior["exposed_fte"]
            else 0
        )
        equal("protected care pay", m["care_premium_m"], matched * max(0, indexed - standard))
        equal("care wages", m["care_hire_pay_m"], posts * standard + m["care_premium_m"])
        require(
            m["care_hire_pay_m"] <= min(m["salary_m"], m["care_room_m"] - m["extra_care_m"]) + 1e-6,
            "care payroll exceeds budget",
        )
        equal(
            "metered care load",
            m["care_grid_gwh"],
            max(0, m["contract_gwh"] - m["service_allocation_gwh"]),
        )
        require(0 <= m["care_grid_gwh"] <= m["care_spare_gwh"] + 1e-6, "unpowered care")
        equal("reachable care", m["care_need_h"], m["base_care_h"] + m["extra_care_h"] + m["care_gap_h"])
        require(
            m["base_care_h"] + m["extra_care_h"] <= m["care_reachable_h"] + 1e-5,
            "care exceeds connections",
        )
        limit = m["water_authorised_mm3"]
        schedule = m.get("water_schedule_mm3", limit / 12)
        require(
            m["withdrawn_mm3"] <= min(schedule, m["fresh_mm3"] - m["eco_mm3"]) + 1e-6,
            "excess river withdrawal",
        )
        if i % 12 == 11:
            year = months[i - 11 : i + 1]
            equal(
                "annual water schedule",
                fsum(r.get("water_schedule_mm3", limit / 12) for r in year),
                limit,
            )
            require(fsum(r["withdrawn_mm3"] for r in year) <= limit + 1e-6, "annual withdrawal")
        prior = w
