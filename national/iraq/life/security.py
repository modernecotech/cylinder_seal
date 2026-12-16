"""Qualification for a national plan. Credit changes require a fresh settlement."""

from collections import defaultdict
from copy import deepcopy
from math import fsum, isfinite
from itertools import chain

from inputs.transition import require
from .settlement import InputShortfall
from .necessities import check_goods

EPS = 1e-6  # one dollar in the monthly accounts


def timing_margin(m):
    """Opening cash after immediate input, service and equipment payments, in $m."""
    return (
        m["opening_fx_m"]
        - m.get("processor_pending_m", 0)
        - m.get("local_export_saving_m", 0)
        - m["protected_m"]
        - m["contract_bid_fx_m"]
        - m["bridge_scheduled_m"]
        - m["bridge_interest_due_m"]
    )


def assess(run):
    """A later payment, salary or average surplus cannot compensate for a missed right."""
    people = defaultdict(dict)
    for h in run["programme_statements"]:
        key = (h["year"], h["month"])
        require(h["group"] not in people[key], "duplicate household statement")
        people[key][h["group"]] = h
    months = run["programme_monthly"]
    require(len(months) == len(people) == 288, "missing coverage periods")
    annual = run["programme_annual"]
    national = run["national"][1:]
    require(
        [a["year"] for a in annual] == [y["year"] for y in national] == list(range(2027, 2051)),
        "missing annual access evidence",
    )
    require(all(groups.keys() == people[(2027, 1)].keys() for groups in people.values()),
            "unrepresented residents in a household group")
    missing, goods = check_goods(run, people)
    failures = []
    financial_short = 0
    groups_short = unpaid = overdue = exposed = 0
    worst = float("inf")
    worst_date = ""
    for i, m in enumerate(months):
        key = (2027 + i // 12, i % 12 + 1)
        require(key == (m["year"], m["month"]), "out of sequence security assessment")
        date = "%d-%02d" % key
        residents = people[key].values()
        population = run["national"][i // 12 + 1]["residents_m"] * 1e6
        require(abs(fsum(h["people"] for h in residents) - population) < 1e-4, "unrepresented residents")
        short = []
        for h in residents:
            require(
                all(
                    isfinite(h[k])
                    for k in (
                        "required_iqd",
                        "guaranteed_iqd",
                        "no_earnings_gap_iqd",
                        "unmet_essential_iqd",
                        "current_issue_iqd",
                    )
                ),
                "invalid household evidence",
            )
            if (
                h["required_iqd"] > min(h["guaranteed_iqd"], h["current_issue_iqd"]) + EPS
                or h["no_earnings_gap_iqd"] > EPS
                or h["unmet_essential_iqd"] > EPS
            ):
                short.append(h["group"])
        unpaid_order = m["guarantee_gap_m"] > 1e-7 or m["guarantee_due_m"] - m["current_issue_m"] > EPS
        financial_short += bool(short or unpaid_order)
        short.extend(group for group in people[key] if (key, group) in missing and group not in short)
        if short or unpaid_order:
            failures.append((date, short))
            groups_short += len(short)
        unpaid += m["arrears_m"] > EPS
        overdue += m["bridge_principal_arrears_m"] + m["bridge_interest_arrears_m"] > EPS
        # Sensitivity only. Could opening cash cover protected inputs, the agreed
        # service input request and scheduled equipment service before exports settle?
        margin = timing_margin(m)
        require(isfinite(margin), "invalid monthly commitments")
        exposed += margin < -EPS
        if margin < worst:
            worst, worst_date = margin, date
    last = months[-1]
    remaining = last["bridge_debt_m"] + last["bridge_interest_arrears_m"] + last.get("receipt_draw_m", 0)
    covered = not failures
    settled = covered and not (overdue or unpaid) and remaining <= EPS
    physical = {"universal_access_verified": False}
    if "municipal_short_mm3" in months[0]:
        physical = dict(
            months_short_municipal=sum(m["municipal_short_mm3"] > EPS for m in months),
            months_short_process=sum(m["process_short_mm3"] > EPS for m in months),
            months_short_farm=sum(m["farm_need_mm3"] - m["farm_mm3"] > EPS for m in months),
            months_short_essential_power=sum(m["essential_short_gwh"] > EPS for m in months),
            months_short_care=sum(m.get("care_gap_h", 0) > EPS for m in months)
            if "care_gap_h" in months[0]
            else None,
        )
        physical["universal_access_verified"] = (
            covered
            and not any(physical.values())
            and physical["months_short_care"] is not None
            and all(y["remaining_gap"] <= EPS for y in national)
            and all(
                a["access_unknown_people"] <= EPS
                and a.get("joint_access") is not None
                and a["joint_access"] >= 1 - EPS
                for a in annual
            )
        )
    return dict(
        **physical,
        **goods,
        financial_short_months=financial_short,
        covered=covered,
        years_with_housing_gap=sum(y["remaining_gap"] > EPS for y in national),
        years_with_unserved_power=sum(a["unserved_gwh"] > EPS for a in annual),
        years_with_water_shortage=sum(a["water_short"] > EPS for a in annual),
        lowest_public_care_pct=100 * min(y["care_need_share"] for y in national),
        years_with_unknown_joint_access=sum(a["access_unknown_people"] > EPS for a in annual),
        short_months=len(failures),
        short_group_months=groups_short,
        first_short=failures[0][0] if failures else "",
        first_groups=", ".join(failures[0][1]) if failures else "",
        treasury_arrears_months=unpaid,
        late_equipment_months=overdue,
        bridges_repaid=remaining <= EPS,
        settled=settled,
        exposed_months=exposed,
        worst_timing_month=worst_date,
        minimum_timing_margin_bn=worst / 1000,
        timing_test_passed=settled and not exposed,
    )


def standby(terms):
    """Offer financing up to the import component of the proposed programme only."""
    option = deepcopy(terms)
    policy = option["policy"]
    credit = policy["industry"]
    eligible = fsum(credit["orders_bn"]) * credit["import_share"]
    credit["line_bn"] = max(credit["line_bn"], eligible)
    return option


def alternatives(terms):
    """Ordered, independent offers. Retain access to the ordinary import market."""
    from . import care_terms, transition_terms

    p = terms.get("policy") or {}
    require(
        p.get("feedback") and p.get("industry") and (p.get("service_plan") or {}).get("order_fx"),
        "protecting basics needs a Basket first plan with equipment and service orders",
    )
    offers = [("As proposed", terms)]
    standard = transition_terms()["policy"]["industry"]["line_bn"]
    extended = standby(terms)
    if p["industry"]["line_bn"] < standard < extended["policy"]["industry"]["line_bn"]:
        existing = deepcopy(terms)
        existing["policy"]["industry"]["line_bn"] = standard
        offers.append(("Standard credit", existing))
    if extended != terms:
        offers.append(("Invoice standby", extended))

    # Preserve access to household imports while trying both construction
    # schedules. A slower schedule can work with standby when neither alone
    # is sufficient. Each offer starts from the original, unmodified terms.
    earlier = care_terms()["changes"]["invest"]
    can_stage = terms.get("changes", {}).get("invest", 0) > earlier
    for restrict in [False, True] if p.get("import_fallback") else [False]:
        for stage in [False, True] if can_stage else [False]:
            for name, offer in offers:
                if not (restrict or stage):
                    yield name, offer
                    continue
                changed = deepcopy(offer)
                if restrict:
                    changed["policy"]["import_fallback"] = 0
                    label = "Staged investment" if stage else "No extra wallet imports"
                else:
                    label = "Staging alone" if name == "As proposed" else "Staging"
                if stage:
                    changed["changes"]["invest"] = earlier
                if name != "As proposed":
                    label = name + " + " + label.lower()
                yield label, changed

    # Only try this after exhausting offers that preserve the additional care.
    # Existing services continue. The first actual completion releases the order.
    if "care" in p.get("provision", ()) and not p.get("care_after_opening"):
        staged = deepcopy(terms)
        staged["policy"]["care_after_opening"] = True
        for name, offer in alternatives(staged):
            yield name + " / extra care after opening", offer


def refinements(terms):
    """If standard offers fail, revisit the construction catalogue and adjacent bids.

    Use the published investment increment and fractions of the proposed
    import fallback. Preserve participation, technology, loan and care terms.
    This is a reproducible local search, not an estimate of the optimum.
    """
    from .catalogue import DESIGN

    control = DESIGN["controls"]["invest"]
    anchor, step = DESIGN["build"]["invest"], control["step"]
    current = terms.get("changes", {}).get("invest", anchor)
    fallback = terms["policy"].get("import_fallback", 0)
    for delta in (0, -step, step, -2 * step, 2 * step):
        rate = anchor + delta
        if not control["min"] <= rate <= min(current, control["max"]):
            continue
        for share in dict.fromkeys((fallback, fallback / 2, 0)):
            if rate == current and share in (0, fallback):
                continue
            option = deepcopy(terms)
            option.setdefault("changes", {})["invest"] = rate
            option["policy"]["import_fallback"] = share
            yield f"Construction sensitivity / {rate:g}% investment / {100 * share:g}% fallback", option


def plan(terms):
    """Select the first funded offer meeting the goods tests. Keep access separate."""
    from . import replay

    trials, best, rank = [], None, None
    for name, offer in chain(alternatives(terms), refinements(terms)):
        trial = dict(
            offer=name,
            line_bn=offer["policy"]["industry"]["line_bn"],
            investment_pct=offer.get("changes", {}).get("invest"),
            import_fallback=offer["policy"].get("import_fallback", 0),
        )
        trials.append(trial)
        try:
            run = replay(**offer)
        except InputShortfall as exc:
            trial["failure"] = str(exc)
            continue
        score = assess(run)
        trial.update(
            score,
            drawn_bn=fsum(y["bridge_draw_bn"] for y in run["national"][1:]),
            interest_paid_bn=fsum(m["bridge_interest_m"] for m in run["programme_monthly"]) / 1000,
            unfilled_wallet_2027_30_bn=fsum(y["wallet_unfilled_bn"] for y in run["national"][1:5]),
        )
        # The ranking only selects a diagnostic if every offer is deficient.
        status = (
            score["covered"],
            score["settled"],
            score["timing_test_passed"],
            -score["short_months"],
            -score["short_group_months"],
            -(score["treasury_arrears_months"] + score["late_equipment_months"]),
            -score["exposed_months"],
        )
        if best is None or status > rank:
            best, rank = (offer, run, score | {"offer": name}), status
        if score["timing_test_passed"]:
            break
    if best is None:
        raise InputShortfall("No offer can settle. " + " / ".join(t["failure"] for t in trials))
    return (*best, trials)
