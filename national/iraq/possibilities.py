"""An inverse test of the 20% premise, in physical units per model community.

Annual domestic bundles and foreign purchasing power have separate ledgers.
Only delivered export orders finance next year's imports. This small experiment
has no conversion from a national dollar value to a person's service access.
"""

from math import isclose, isfinite
from pathlib import Path
from itertools import product
import json

DESIGN = json.loads(Path(__file__).with_suffix(".json").read_bytes())
YEARS = 25
TRADE = ("expand", "learn", "renew", "opening", "none")
SCHEDULES = ("share", "concentrate")
EPS = 1e-8


def _number(x, name, *, fraction=False, positive=False):
    if (
        type(x) not in (int, float)
        or not isfinite(x)
        or x < 0
        or positive
        and x <= 0
        or fraction
        and x > 1
    ):
        raise ValueError("invalid " + name)


def _validate(d, offers, rights):
    for k, v in d.items():
        if k == "accepted_share" and v is None:
            continue
        _number(
            v,
            k,
            fraction=k
            in (
                "resident_share",
                "replacement",
                "accepted_share",
                "rival_cut",
                "installed_per_person",
            ),
            positive=k
            in (
                "workers",
                "owners",
                "carers",
                "kit_fx",
                "upkeep_fx",
                "manual_work",
                "studio_kit_fx",
                "studio_life",
                "studio_staff_work",
                "studio_resource",
            ),
        )
    if type(d["studio_life"]) is not int:
        raise ValueError("invalid studio lifetime")
    if d["assisted_work"] > d["manual_work"]:
        raise ValueError("assistance uses more work than the fallback")
    for k in ("resident", "member"):
        _number(rights[k], k, fraction=True)
    if rights["member"] + rights["resident"] > 1:
        raise ValueError("overlapping subscription rights")
    names = set()
    for o in offers:
        if not isinstance(o, dict) or o.keys() - {"buyer_id", "evidence"} != DESIGN["markets"][0].keys():
            raise ValueError("incomplete or unknown market terms")
        name = []
        for k in ("product", "destination"):
            if not isinstance(o[k], str) or not o[k].strip() or o[k].strip()[0] in "=+-@":
                raise ValueError("invalid " + k)
            name.append(o[k].strip().casefold())
        if tuple(name) in names:
            raise ValueError("duplicate product and destination")
        names.add(tuple(name))
        if type(o["qualified"]) is not bool:
            raise ValueError("missing qualification result")
        for k in ("discovered", "lead"):
            if type(o[k]) is not int or o[k] < 1:
                raise ValueError("invalid " + k)
        for k in o.keys() - {"product", "destination", "qualified", "lead", "discovered", "buyer_id", "evidence"}:
            _number(o[k], k, fraction=k == "renewal", positive=k in ("price", "work", "resource"))


def _orders(year, offers, strategy, pilots, last, work, resource, fx, required, rival_cut):
    """Screen rival offers, pay pilots, then fill affordable orders.

    Contract renewal is a fraction of last year's deliveries. New orders are a
    distinct quoted tranche. Every input is prepaid from the opening balance.
    """
    rows = []
    for i, o in enumerate(offers):
        if o["discovered"] > year:
            continue
        margin = o["price"] - o["foreign_inputs"] - o["support"]
        rival = o["rival"] * (1 - rival_cut)
        status = "eligible"
        if strategy == "none":
            status = "no export programme"
        elif strategy == "opening" and o["discovered"] > 1:
            status = "closed to new markets"
        elif margin <= 0:
            status = "foreign costs exceed receipts"
        elif o["price"] + o["switching"] > rival + EPS:
            status = "incumbent cheaper"
        rows.append(
            dict(
                index=i,
                product=o["product"],
                destination=o["destination"],
                status=status,
                margin=margin,
                rival=rival,
                bid=o["price"] + o["switching"],
                new=0,
                repeat=0,
                sold=0,
                gross=0,
                inputs=0,
                support=0,
                work=0,
                resource=0,
                pilot=0,
                pilot_work=0,
                demand=0,
                unfilled=0,
                ready=pilots.get(i),
            )
        )

    # The renewal case buys the FX needed to sustain the full opening stock.
    # Prioritise net FX per hour. This is a testable dispatch rule, not an optimum.
    receipts = 0
    for r in sorted(rows, key=lambda x: -x["margin"] / offers[x["index"]]["work"]):
        i = r["index"]
        o = offers[i]
        if r["status"] != "eligible":
            continue
        if i not in pilots:
            if year + o["lead"] > YEARS:
                r["status"] = "outside horizon"
            elif fx + EPS < o["pilot_fx"] or work + EPS < o["pilot_work"]:
                r["status"] = "pilot unfunded"
            else:
                r["pilot"], r["pilot_work"] = o["pilot_fx"], o["pilot_work"]
                work -= r["pilot_work"]
                fx -= r["pilot"]
                r["ready"] = pilots[i] = year + o["lead"]
                r["status"] = "trial paid"
            continue
        if year < pilots[i]:
            r["status"] = "waiting for trial"
            continue
        if not o["qualified"]:
            r["status"] = "trial failed"
            continue
        repeat = last.get(i, 0) * o["renewal"]
        demand = repeat + o["new_orders"]
        cost = o["foreign_inputs"] + o["support"]
        limits = {
            "orders": demand,
            "capacity": o["capacity"],
            "work": work / o["work"],
            "renewable input": resource / o["resource"],
        }
        if cost:
            limits["working currency"] = fx / cost
        if strategy == "renew":
            limits["renewal covered"] = max(0, required - receipts) / r["margin"]
        binding = min(limits, key=limits.get)
        sold = max(0, limits[binding])
        r.update(
            status=binding,
            demand=demand,
            unfilled=demand - sold,
            sold=sold,
            repeat=min(repeat, sold),
            new=max(0, sold - repeat),
            gross=sold * o["price"],
            inputs=sold * o["foreign_inputs"],
            support=sold * o["support"],
            work=sold * o["work"],
            resource=sold * o["resource"],
        )
        work -= r["work"]
        resource -= r["resource"]
        fx -= r["inputs"] + r["support"]
        receipts += sold * r["margin"]
    return rows


def distribute(d, title, labour, accepted, priority, schedule, assisted):
    """Issue competing claims on accepted output. Count each bundle at most once.

    A full working year earns one claim before any levy for shared provision.
    The manual fallback's residual goes to those doing the work. Asset rights
    attach only to the fraction of output actually made with the equipment.
    """
    workers, owners, carers = (d[k] for k in ("workers", "owners", "carers"))
    people = workers + owners + carers
    paid = workers if schedule == "share" and labour > 0 else workers * labour
    remote = workers - paid
    if accepted is None:
        return {
            "direct": None,
            "unconditional": None,
            "wages": None,
            "returns": None,
            "wage_reduction": None,
            "access": None,
            "worst": None,
            "unused": None,
            "released_with_access": None,
            "best_floor": None,
            "groups": [],
        }
    direct = min(accepted, people * priority)
    wage_due = workers * labour
    retained = 1 - direct / accepted if accepted else 0
    margin = max(0, accepted - wage_due)
    residual = margin * assisted * retained
    wages = accepted - direct - residual
    universal = direct / people + residual * title["resident"] / people
    member = residual * title["member"] / workers
    private = residual * title["private"] / owners
    groups = []
    for label, count, earned, other, open_time in (
        (
            "Working members",
            paid,
            wages / paid if paid else 0,
            member,
            1 - labour if schedule == "share" else 0,
        ),
        ("Members without shifts", remote, 0, member, 1),
        ("Unpaid carers", carers, 0, 0, 0),
        ("Private owners", owners, 0, private, 0),
    ):
        if count <= EPS:
            continue
        claim = universal + earned + other
        groups.append(
            dict(
                group=label,
                people=count,
                wage=earned,
                other=other,
                independent=universal,
                claim=claim,
                received=min(1, claim),
                released=open_time,
            )
        )
    used = sum(g["people"] * g["received"] for g in groups)
    secure = sum(g["people"] * g["released"] for g in groups if g["received"] >= 1 - EPS) / workers
    if not isclose(sum(g["people"] * g["claim"] for g in groups), accepted, abs_tol=EPS):
        raise ValueError("unbalanced bundle claims")
    # Upper bound under perfect transferability. It is not a guaranteed right.
    return dict(
        direct=direct / people,
        unconditional=universal,
        wages=wages,
        returns=residual,
        best_floor=min(1, accepted / people),
        wage_reduction=wage_due - min(accepted, wage_due) * retained,
        access=used / people,
        worst=min(g["received"] for g in groups),
        unused=max(0, accepted - used),
        released_with_access=secure,
        groups=groups,
    )


def run(
    subscription="common",
    condition="reference",
    trade="expand",
    priority=0,
    schedule="share",
    *,
    markets=None,
    changes=None
):
    """Hold physical conditions fixed when testing alternative subscription rights."""
    if (
        condition not in DESIGN["conditions"]
        or subscription not in DESIGN["subscriptions"]
        or trade not in TRADE
        or schedule not in SCHEDULES
    ):
        raise ValueError("unknown comparison")
    _number(priority, "priority", fraction=True)
    edits = {} if changes is None else changes
    if not isinstance(edits, dict):
        raise ValueError("expected a dictionary of opening terms")
    if edits.keys() - DESIGN["opening"].keys():
        raise ValueError("unknown opening term")
    d = (
        DESIGN["opening"]
        | {k: v for k, v in DESIGN["conditions"][condition].items() if k != "label"}
        | edits
    )
    rights = DESIGN["subscriptions"][subscription]
    offers = DESIGN["markets"] if markets is None else markets
    if not isinstance(offers, list):
        raise ValueError("expected a list of market offers")
    _validate(d, offers, rights)
    from .life.markets import unique_offers

    offers = list(unique_offers(offers, "product"))
    people = d["workers"] + d["owners"] + d["carers"]
    total_work = people * d["manual_work"]
    target = people * d["installed_per_person"]
    stock = {
        "resident": target * d["resident_share"],
        "member": 0,
        "private": target * (1 - d["resident_share"]),
    }
    paid_by = {
        "resident": rights["resident"],
        "member": rights["member"],
        "private": 1 - rights["resident"] - rights["member"],
    }
    fx = d["opening_fx"]
    trials, last = {}, {}
    studios = {}
    previous_surplus = 0
    annual = []
    for year in range(1, YEARS + 1):
        opening = fx
        plant = sum(stock.values())
        # No powered kit can be used without its imported upkeep. A manual
        # process is available for each remaining bundle at the opening effort.
        resources = d["resource_per_person"] * people
        made = min(people, resources)
        running = min(made, plant, fx / d["upkeep_fx"])
        upkeep = running * d["upkeep_fx"]
        fx -= upkeep
        domestic = running * d["assisted_work"] + (made - running) * d["manual_work"]
        accepted = None if d["accepted_share"] is None else made * d["accepted_share"]
        title = (
            {k: v / plant for k, v in stock.items()}
            if plant > EPS
            else {"member": 0, "resident": 0, "private": 1}
        )
        surviving = {k: v * (1 - d["replacement"]) for k, v in stock.items()}
        due = max(0, target - sum(surviving.values()))
        built = min(due, max(0, fx) / d["kit_fx"])
        investment = built * d["kit_fx"]
        fx -= investment
        stock = {k: surviving[k] + built * paid_by[k] for k in stock}
        required = target * (d["upkeep_fx"] + d["replacement"] * d["kit_fx"])
        orders = _orders(
            year,
            offers,
            trade,
            trials,
            last,
            total_work - domestic,
            resources - made,
            fx,
            required,
            d["rival_cut"],
        )
        last = {o["index"]: o["sold"] for o in orders}

        def total(key):
            return sum(o[key] for o in orders)

        net = total("gross") - total("inputs") - total("support") - total("pilot")
        # Alternative use of realised export proceeds. Existing studios require
        # real staff and resources. Orders paid today first open next year.
        closed = studios.pop(year, 0)
        spaces = sum(studios.values())
        spare_work = max(0, total_work - domestic - total("work") - total("pilot_work"))
        spare_resource = max(0, resources - made - total("resource"))
        staffed = min(
            spaces, spare_work / d["studio_staff_work"], spare_resource / d["studio_resource"]
        )
        studio_work = staffed * d["studio_staff_work"]
        unspent = max(0, fx - total("inputs") - total("support") - total("pilot"))
        studio_cost = min(unspent, previous_surplus) if trade == "learn" and year < YEARS else 0
        studios[year + 1 + d["studio_life"]] = studio_cost / d["studio_kit_fx"]
        fx -= studio_cost
        previous_surplus = max(0, net - required)
        fx += net
        external_work = total("work") + total("pilot_work")
        fraction = (domestic + external_work + studio_work) / total_work
        used = made + total("resource") + staffed * d["studio_resource"]
        if fx < -EPS or fraction > 1 + EPS or used > resources + EPS:
            raise ValueError("overcommitted inputs")
        fx = max(0, fx)
        labour = min(1, fraction)
        distribution = distribute(
            d, title, labour, accepted, priority, schedule, running / made if made else 0
        )
        shortage = max(0, people - accepted) if accepted is not None else None
        annual.append(
            dict(
                year=year,
                people=people,
                opening_fx=opening,
                closing_fx=fx,
                plant=plant,
                active=running,
                retired=plant * d["replacement"],
                built=built,
                closing_plant=sum(stock.values()),
                resident=title["resident"],
                member=title["member"],
                private=title["private"],
                resource_used=used,
                resource_limit=resources,
                made=made,
                accepted=accepted,
                studio_work=studio_work / total_work,
                studio_cost=studio_cost,
                studio_capacity=spaces,
                studio_retired=closed,
                studio_places=staffed,
                studio_inherited=sum(studios.values()) - studios.get(year + 1, 0),
                shortage=shortage,
                upkeep=upkeep,
                investment=investment,
                gross=total("gross"),
                inputs=total("inputs"),
                max_domestic_work=0.20 - (external_work + studio_work) / total_work,
                fx_gap=max(0, required - net),
                hours_margin=0.20 - labour,
                resident_subscription=built * paid_by["resident"] * d["kit_fx"],
                member_subscription=built * paid_by["member"] * d["kit_fx"],
                private_subscription=built * paid_by["private"] * d["kit_fx"],
                support=total("support"),
                pilots=total("pilot"),
                net=net,
                full_renewal_fx=required,
                domestic=domestic / total_work,
                external_work=external_work / total_work,
                required=labour,
                released=1 - labour,
                without_shift=(1 - labour if schedule == "concentrate" else 0),
                orders=orders,
                **distribution
            )
        )
    return annual


def comparisons():
    for subscription, condition, trade, priority, schedule in product(
        DESIGN["subscriptions"], DESIGN["conditions"], TRADE, (0, 0.5, 1), SCHEDULES
    ):
        yield dict(
            subscription=subscription,
            condition=condition,
            trade=trade,
            priority=priority,
            schedule=schedule,
            years=run(subscription, condition, trade, priority, schedule),
        )


def totals(year):
    return {k: v for k, v in year.items() if k not in ("groups", "orders")}


def write_path(folder, years, terms, write_csv):
    write_csv(folder / "annual.csv", [totals(y) for y in years])
    for key in ("orders", "groups"):
        rows = [dict(year=y["year"], **row) for y in years for row in y[key]]
        if rows:
            write_csv(folder / (key + ".csv"), rows)
    (folder / "terms.json").write_text(json.dumps(terms, allow_nan=False, indent=2) + "\n")
    (folder / "assumptions.json").write_text(json.dumps(DESIGN, allow_nan=False, indent=2) + "\n")


def report(folder, write_csv):
    # Production is invariant to distribution in this experiment. Store the
    # common physical path only once. Keep all unrounded columns in the CSV.
    physical = {}
    claims = {}
    fields = "resident member private unconditional access worst direct unused wage_reduction released_with_access best_floor".split()
    rows = []
    for case in comparisons():
        years = case.pop("years")
        key = case["condition"] + "/" + case["trade"]
        if key not in physical:
            physical[key] = [
                {
                    k: v
                    for k, v in y.items()
                    if k not in fields
                    and k
                    not in (
                        "groups",
                        "returns",
                        "wages",
                        "without_shift",
                        "resident_subscription",
                        "member_subscription",
                        "private_subscription",
                    )
                }
                for y in years
            ]
        path = (
            key + "/" + case["subscription"] + "/" + str(case["priority"]) + "/" + case["schedule"]
        )
        claims[path] = [
            [
                *(y[k] for k in fields),
                [
                    [g[k] for k in ("group", "people", "wage", "other", "received", "released")]
                    for g in y["groups"]
                ],
            ]
            for y in years
        ]
        rows.extend(case | totals(y) for y in years)
    write_csv(folder / "possibilities.csv", rows)
    return dict(design=DESIGN, physical=physical, claims=claims, fields=fields + ["groups"])
