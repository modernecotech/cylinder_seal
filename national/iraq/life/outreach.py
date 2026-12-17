"""Costed sales programmes that can approach buyers missed by ordinary distribution."""

import csv
from math import fsum

from inputs.transition import require
from .catalogue import DATA, PRODUCTS

# Leads and activities are proposals. Amounts are annual USD million equivalents.
PARTNERS = {
    "Saudi Arabia": (
        "Iraqi architects and hotel engineers",
        "Resort layouts and booking support",
        "Fit a cabin and train the hotel team",
        2,
        4,
    ),
    "Kuwait": (
        "Iraqi clubs and designers",
        "Family venues and local leagues",
        "Demonstrate shaded venues and co-produce a game",
        1,
        1,
    ),
    "Kenya": (
        "Iraqi cold-chain engineers",
        "Local repair skills and less spoilage",
        "Test packing equipment and a cold store",
        2,
        1,
    ),
    "Türkiye": (
        "Iraqi machine builders",
        "Interoperable plant controls",
        "Compare throughput and simulate changeovers",
        2,
        4,
    ),
    "Germany": (
        "Iraqi manufacturing and creative chambers",
        "New lines and co-production rights",
        "Test packers and dresses and license films",
        2,
        5,
    ),
    "Japan": (
        "Iraqi optics laboratories",
        "Joint metrology and local calibration",
        "Validate inspection kits and contract studies",
        2,
        4,
    ),
    "South Korea": (
        "Iraqi controls institutes",
        "Shared inspection tools",
        "Demonstrate a sensor kit and negotiate software rights",
        2,
        4,
    ),
    "United Kingdom": (
        "Iraqi publishers and designers",
        "Translated catalogues and design partnerships",
        "Test book renewals and garment returns",
        1,
        2,
    ),
}


def routes():
    """One historical comparison per importer and customs line. No inferred market share."""
    with (DATA / "outreach.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def expand(policy):
    """Add eight project budgets and distinct hypothetical final buyer lists."""
    # Use the same seven cost lines as the three original projects.
    lines = policy["projects"]["Jordan"]["lines"]
    cost = fsum(sum(v) for v in lines.values())
    for key, (lead, benefit, activity, lag, bid) in PARTNERS.items():
        policy["projects"][key] = dict(
            lead=lead,
            benefit=benefit,
            activity=activity,
            start=2027,
            end=2050,
            lag=lag,
            lines={k: [round(q * bid / cost, 8) for q in v] for k, v in lines.items()},
        )
    products = {p["name"]: p for p in PRODUCTS}
    for item in routes():
        name = item["partner"]
        goods = products[item["product"]]["factory"]
        price = float(item["price"])
        buyers = int(item["prospects"])
        units = int(item["renewal"])
        # A prospect budget is the value of one maximum order per buyer.
        # Historical imports are a scale comparison only.
        budget = price * buyers * units / 1e6
        if goods:
            require(item["hs"] and float(item["imports_2024_usd_m"]) > 0, "missing goods reference")
        route = item["route"]
        policy["buyers"].append(
            dict(
                id=item["id"],
                project=name,
                destination=name,
                distributor=route,
                evidence="Hypothetical prospect list " + item["id"],
                buyer=item["buyer"],
                alternative=item["rival"],
                product=item["product"],
                unit=item["unit"],
                price=price,
                rival=float(item["rival_price"]),
                budget_m=budget,
                buyers=buyers,
                contacts=int(item["contacts"]),
                qualification=0.5,
                trial_units=int(item["trial"]),
                repeat_units=units,
                renewal=0.72,
                returns=0.03 if goods else 0.01,
                collection=0.97,
                duty=0,
                preference=0,
                origin_verified=False,
                utilisation=0,
                delivery=0.06 * price if goods else 0,
                documents=0.01 * price,
                delay=0,
                testing=0,
                permitted=True,
                channels={"Commercial office": 0.2, route: 0.35, policy["projects"][name]["lead"]: 0.45},
            )
        )


def cases():
    """Isolate the household, national distribution and partner decisions."""
    from copy import deepcopy
    from . import default_terms, outreach_terms, wallet_terms

    for response in (100, 50, 0):
        base = default_terms()
        base["changes"]["uplift"] = response
        yield "Reference", response, 130, base
        for channel in (130, 135, 136, 140, 145, 150, 155, 160, 165, 170, 175, 180, 190, 200):
            terms = wallet_terms()
            del terms["policy"]["international"]
            terms["changes"].update(channel=channel, uplift=response)
            service = terms["policy"]["service_push"]
            service["channel_pct"] = max(service["channel_pct"], channel)
            yield "Open wallet", response, channel, terms
            cheaper_service = deepcopy(terms)
            cheaper_service["policy"]["open_wallet"]["home"]["maintenance"] = 0
            yield "Local service", response, channel, cheaper_service
    for name, wallet, wide, renewal in [
        ("Three partners", False, False, None),
        ("Eleven partners", False, True, None),
        ("Earnings based", False, True, 0.5),
        ("Wallet and partners", True, True, None),
        ("Wallet and earnings", True, True, 0.5),
        ("No trial response", True, True, 0.5),
        ("Maintenance", True, True, None),
        ("Unpaid orders", True, True, 0.5),
    ]:
        terms = outreach_terms(wallet=wallet, wider=wide, reinvestment=renewal)
        policy = terms["policy"]
        if name == "No trial response":
            policy["international"]["response"] = 0
        if name == "Unpaid orders":
            for b in policy["international"]["buyers"]:
                b["collection"] = 0
        if name == "Maintenance":
            policy["open_wallet"]["home"]["maintenance"] = 0
        yield name, 100, 130, terms


def compare(row, reference, wallet):
    """A paired FX bridge. Domestic credit, foreign borrowing and oil are not extra sales."""
    from iraq.audit import equal

    def delta(k, base=reference):
        return row[k] - base[k]

    extra_household = delta("consumer_imports_bn")
    earned = delta("retained_noncrude_bn")
    other = delta("other_imports_bn")
    change = delta("balance_bn")
    equal("change in trade balance", earned - extra_household - other, change)
    equal(
        "costs and sales",
        row["exports_bn"] - row["fees_bn"] - row["inputs_bn"],
        row["retained_noncrude_bn"],
    )
    programme = delta("retained_noncrude_bn", wallet)
    return dict(
        additional_consumer_imports_bn=extra_household,
        additional_retained_bn=earned,
        export_gain_vs_wallet_bn=programme,
        additional_other_imports_bn=other,
        balance_change_bn=change,
        reserves_change_bn=delta("closing_fx_bn"),
        investment_change_bn=delta("investment_bn"),
        purchases_change_bn=delta("household_bn"),
        household_gap_bn=max(0, extra_household - earned),
        needed_net_exports_bn=max(0, extra_household + other - earned),
        covers_household=earned >= max(0, extra_household),
        covers_all=earned >= max(0, extra_household) and change >= 0,
    )
