"""Conditional annual incidence model. National salaries, pensions and city are upstream."""

from inputs.habitat import restore
from inputs.transition import require
from engine.social.policy import bundle, schedule
from engine.social.services import coverage, operate

GROUPS = ("low", "care", "middle", "owner")
WEIGHTS = (0.175, 0.15, 0.475, 0.20)
RESPONSES = {"steady": (1, 1), "participation": (1.08, 1.35), "retreat": (0.82, 0.62)}
METRICS = [
    "essential_pct",
    "secure_h",
    "paid_h",
    "forced_h",
    "chosen_care_h",
    "care_gap_h",
    "free_h",
    "idle_h",
    "disposable",
    "programme_volunteer_h",
]


def mean(values):
    return sum(x * w for x, w in zip(values, WEIGHTS, strict=True))


def distribute(amount, priorities):
    """Per adult, respecting both the population weights and group demand."""
    scale = amount / mean(priorities) if amount else 0
    return [scale * x for x in priorities]


def regional(rows, exposure, geography):
    # Mean-zero gradient uses the actual rural and vulnerability crosswalk.
    # Keep probabilities within bounds even for custom geographies.
    out = []
    for area, weight, e in exposure:
        delta = min(1, max(-1, geography * e))

        def prob(g, delta=delta):
            x = g["essential_pct"] / 100
            return x + delta * x * (1 - x)

        out.append(
            {
                "id": area,
                "weight": weight,
                "essential_pct": 100 * mean(prob(g) for g in rows),
                "secure_h": mean(prob(g) * g["free_h"] for g in rows),
            }
        )
    return out


def market(a, p, step, prior, knowledge):
    """Recompose a slice of existing income. Labour-saving tasks release a residual."""
    low, other, owner = a["incomes"]
    baseline = [low, 0.72 * other, other * (0.625 - 0.15 * 0.72) / 0.475, owner]
    early = min(1, step / p["rollout"])
    # All existing salary & pension flows remain in the national backdrop.
    reserve = max(
        0.55, (a["salaries_m"] + a["pensions_m"]) / (a["adult_m"] * mean(baseline))
    )
    require(
        reserve < 1,
        "inherited public payroll exhausts income, check household boundary",
    )
    protected = [reserve * x for x in baseline]
    task = [(1 - reserve) * x for x in baseline]
    pool = mean(task)
    supply, willingness = RESPONSES[p["response"]]
    offer = 1 + (supply - 1) * prior
    power = p["energy"] * a["reliability"]
    productive = p["productivity"] * (1 + knowledge)
    potential = p["automation"] * p["access"] * early * a["ai"]
    capacity = potential * (0.5 * a["reliability"] + 0.5 * a["quality"])
    # Grid exposure and leases bind even for nearly complete technical automation.
    auto = min(capacity, power / p["task_power"] if p["task_power"] else 1)
    unit_cost = 145 * a["cost"] * p["equipment_cost"] + 0.10 * p["task_power"]
    if unit_cost > pool * (0.42 + 0.58 * a["firm"]):
        auto = 0  # no lease can recover its cost from the work it performs
    rental = auto * unit_cost
    required = 14 * (1 - auto) / productive
    hours = min(required, p["week"] * 0.36 * offer)
    output = min(1, auto + hours * productive / 14) * min(1, 0.42 + 0.58 * a["firm"])
    actual = auto * min(1, 0.42 + 0.58 * a["firm"])
    receipts = pool * output
    expense = rental
    if receipts + 1e-8 < rental:
        raise ValueError("automation lease exceeds funded output")
    wages = min(receipts - expense, pool * hours / 14)
    surplus = max(0, receipts - expense - wages)
    benefit = surplus * p["public"]
    staff = distribute(surplus * p["worker"], task)
    gross = [
        wages * x / pool
        + staff[i]
        + benefit
        + (surplus * (1 - p["public"] - p["worker"]) / WEIGHTS[-1] if i == 3 else 0)
        for i, x in enumerate(task)
    ]
    require(abs(mean(gross) + expense - receipts) < 1e-6, "unbalanced automated income")
    levy = mean(gross) * p["levy"]
    take = [z + g * (1 - p["levy"]) for z, g in zip(protected, gross)]
    # Bridge a portion of lost income while the new allocation is phased in.
    bridge = [
        max(0, b - x) * 0.35 if step <= p["overlap"] else 0
        for b, x in zip(baseline, take)
    ]
    budget = levy + p["grant"]
    due = mean(bridge)
    paid = coverage(budget, due)
    take = [x + b * paid for x, b in zip(take, bridge)]
    remaining = max(0, budget - due * paid)
    gap = [max(0, p["floor"] - x) for x in take]
    top = coverage(remaining, mean(gap))
    take = [x + b * top for x, b in zip(take, gap)]
    money = max(0, remaining - mean(gap) * top)
    return {
        "take": take,
        "baseline": baseline,
        "chosen": willingness,
        "output": output * 100,
        "hours": hours,
        "task": task,
        "power": power,
        "auto": auto,
        "actual": actual,
        "expense": expense,
        "gross": receipts + mean(protected),
        "dividend": benefit,
        "surplus": surplus,
        "levy": levy,
        "bridge": due * paid,
        "money": money,
        "topup": mean(gap) * top,
        "unfunded": mean(
            max(b * (1 - paid), g * (1 - top)) for b, g in zip(bridge, gap)
        ),
    }


def households(a, p, m, s, demand, prior):
    results = []
    priorities = {
        "need": (1.6, 2, 1, 0.5),
        "community": (1.3, 1.6, 1, 0.8),
        "universal": (1, 1, 1, 1),
        "market": (0.65, 0.8, 1, 1.5),
    }[p["allocation"]]
    provision = distribute(
        s["services"].get("care", 0) * 0.72 / 52,
        [x * y for x, y in zip(demand, priorities)],
    )
    service = distribute(s["work"], (1.25, 0.6, 1, 0.9))
    public = distribute(
        sum(
            s["services"].get(f, 0)
            for f in ("mobility", "food", "energy", "cooling", "circular")
        ),
        priorities,
    )
    hours = distribute(m["hours"], m["task"])
    old = distribute(14, m["task"])
    for i, key in enumerate(GROUPS):
        cash = m["take"][i] + service[i] * 52 * 4
        paid = hours[i] + service[i]
        need = max(0, demand[i] - provision[i])
        willing = (2, 5, 2, 1)[i] * (1 + (m["chosen"] - 1) * prior)
        chosen = min(willing, need)
        forced = min((6, 12, 6, 5)[i], need - chosen)
        unmet = need - chosen - forced
        idle = max(0, old[i] - paid) * (1 - p["hours_choice"])
        # Sleep/personal care and unavoidable non-care work total 77 hours.
        free = 168 - 77 - paid - forced - idle - s["voluntary"]
        require(free >= chosen, "time budget exhausted")
        price = 1 if p["price"] == "fixed" else 1 + 0.55 * (1 - m["output"] / 100)
        basket = (
            p["basket"] * price * (1 + 0.22 * (a["dependents"] - 0.5)) * p["formation"]
        )
        # Uniform purchasing power within group over [.55, 1.45] times its mean.
        affordable = max(0, min(1, (1.45 - basket / max(cash, 1e-9)) / 0.9))
        # Potentially usable shaded time is a service, never additional clock time.
        shade = min(1.0, a["pet_m2"] / (a["adult_m"] * 1e6 * 2)) * a["reliability"]
        access = min(
            1,
            a["access"]
            + (1 - a["access"])
            * (public[i] + shade * 3)
            / (35 + public[i] + shade * 3),
        )
        secure = access * affordable * (1 - unmet / demand[i])
        remaining = free - chosen
        results.append(
            {
                "id": key,
                "shaded_h": shade * 7,
                "weight": WEIGHTS[i],
                "essential_pct": 100 * secure,
                "secure_h": free * secure,
                "free_h": free,
                "paid_h": paid,
                "forced_h": forced,
                "chosen_care_h": chosen,
                "idle_h": idle,
                "care_gap_h": unmet,
                "disposable": cash,
                "care_need_h": demand[i],
                "service_care_h": min(provision[i], demand[i]),
                "programme_volunteer_h": s["voluntary"],
                "study_h": remaining * p["study"],
                "recreation_h": remaining * p["recreation"],
                "enterprise_h": remaining * p["enterprise"],
                "social_h": remaining * p["social"],
                "unassigned_h": remaining
                * (
                    1
                    - sum(p[k] for k in ("study", "enterprise", "recreation", "social"))
                ),
            }
        )
    return results


def simulate(anchor, profile, changes=None, *, catalogue=None, trace=False):
    policies = schedule(profile, changes)
    contracts = bundle(policies[0], catalogue)
    area = 1800000
    healthy = area * policies[0]["initial_habitat"]
    pending = knowledge = prior = 0
    totals = {}
    worst = 100
    history = []
    for i, (p, a) in enumerate(zip(policies, anchor["years"], strict=True)):
        m = market(a, p, i + 1, prior, knowledge)
        needs = [
            x * (0.75 + 0.5 * a["dependents"]) * p["formation"] for x in (6, 20, 5, 4)
        ]
        consent = p["volunteering"] * (1 + (m["chosen"] - 1) * prior)
        power = m["power"] - m["auto"] * p["task_power"]
        s = operate(
            contracts,
            p,
            a,
            m["actual"],
            m["money"],
            mean(needs),
            consent,
            max(0, power),
            trace,
        )
        groups = households(a, p, m, s, needs, prior)
        people = a["adult_m"]
        # PET take-back and city power are already in the national accounts.
        loss = min(
            1, 0.019 * a["heat"] + 0.045 * (1 - a["wet"]) + s["materials"] * 0.00035
        )
        site = restore(
            area,
            healthy,
            pending,
            s["treated"] * people * 100,
            loss,
            p["survival"] * a["wet"],
        )
        healthy, pending = site["healthy_ha"], site["pending_ha"]
        prior = mean(g["essential_pct"] for g in groups) / 100
        knowledge = knowledge * 0.85 + min(
            0.012, s["services"].get("learning", 0) * 0.0006
        )
        worst = min(worst, 100 * prior)
        retained = m["money"] - s["cost"]
        flow = {
            "transition_m": m["bridge"],
            "levy_m": m["levy"],
            "grants_m": p["grant"],
            "water_m3": s["water"],
            "imports_m": s["imports"] + m["expense"] * 0.7,
            "unmet_m": m["unfunded"] + max(0, s["requested"] - s["cost"]),
            "income_gap_m": m["unfunded"],
            "care_budget_gap_m": s["care_gap"],
            "delivery_gap_m": max(0, s["requested"] - s["care_gap"] - s["cost"]),
            "power_gwh": s["energy"] + m["auto"] * p["task_power"],
            "materials_kt": s["materials"],
            "maintenance_m": s["maintenance"],
            "leases_m": s["leases"],
            "service_m": s["cost"],
            "dividend_m": m["dividend"],
            "equipment_m": m["expense"],
            "topup_m": m["topup"],
            "unspent_m": retained,
        }
        for k, v in flow.items():
            totals[k] = totals.get(k, 0) + v * people
        cash = (
            mean(g["disposable"] for g in groups)
            + s["cost"]
            - s["pay"]
            + retained
            + m["expense"]
        )
        require(
            abs(m["gross"] + p["grant"] - cash) < 1e-6 and retained >= -1e-7,
            "household settlement",
        )
        require(
            s["water"] <= p["water"] * a["wet"] + 1e-7
            and flow["power_gwh"] <= m["power"] + 1e-7
            and s["materials"] <= p["materials"] / a["cost"] + 1e-7,
            "physical budget",
        )
        if trace or i == 24:
            stats = {k: mean(g[k] for g in groups) for k in METRICS}
            regions = regional(groups, anchor["areas"], 0.65 * p["geography"] - 0.35)
            stats["regional_spread"] = max(r["essential_pct"] for r in regions) - min(
                r["essential_pct"] for r in regions
            )
            row = stats | dict(
                profile=profile,
                future=anchor["future"],
                year=a["year"],
                inequality=groups[-1]["disposable"] - groups[0]["disposable"],
                public_pct=100 * p["public"],
                worker_pct=100 * p["worker"],
                auto_pct=100 * m["actual"],
                week_h=p["week"],
                care_pct=p["care"] * 100,
                output=m["output"],
                habitat_pct=100 * healthy / area,
                worst_pct=worst,
                secure_m=prior * people,
                pet_m2=a["pet_m2"],
                pet_jobs=a["pet_jobs"],
                learning_h=s["services"].get("learning", 0),
                culture_h=s["services"].get("culture", 0),
                limit=s["limit"],
                low_cash=groups[0]["disposable"],
                carer_secure_h=groups[1]["secure_h"],
                agency_pct=100 * (p["worker"] + p["public"]),
                **totals,
            )
            if trace:
                history.append(
                    dict(
                        **row,
                        groups=groups,
                        regions=regions,
                        annual={k: v * people for k, v in flow.items()},
                        site=site,
                        contracts=s["lines"],
                        backdrop=a,
                    )
                )
    return history if trace else row
