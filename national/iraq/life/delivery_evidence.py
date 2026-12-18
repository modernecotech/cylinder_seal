"""Evidence-only national replay. References are supplied by an external reviewer.

Reservations can inform bids. Only deliveries with receipts can support realised
sales. Project envelopes constrain existing accounts and never inject cash.
"""
from collections import defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import check
from .fieldwork import record, unique
from .markets import identity
from .visitors import ROUTES, TRAVEL


def terms(evidence=None):
    from . import gateway_terms

    if evidence is None:
        evidence = dict(initiatives=[], deliveries=[], sites=[], grid=[],
                        trials=dict(ai=[], robotics=[], machines=[]))
    record(evidence, "initiatives deliveries sites grid trials")
    require(all(isinstance(evidence[k], list) for k in ("deliveries", "initiatives", "sites", "grid")),
            "missing evidence register")
    case = gateway_terms(outreach=False)
    policy = case["policy"]
    policy.update(documented_orders=evidence["initiatives"], production_trials=evidence["trials"],
                  grid_projects=evidence["grid"],
                  delivery_records={k: evidence[k] for k in ("sites", "deliveries")})
    # The site register replaces the itinerary quotas, not the construction bills.
    policy["service_push"]["expand_routes"] = True
    return case


def grid_packages(rows, sources=None):
    """One reservation per project and connection. All budgets use million 2024 USD."""
    if sources is None:
        sources = set()
    require(isinstance(rows, list), "expected grid packages")
    fields = """project site funding_ref crew_ref equipment_ref connection_ref acceptance_ref
                replacement_ref start online accepted"""
    amounts = """nameplate_mw connected_mw local_m fx_m hours annual_upkeep_m annual_fx_m annual_hours"""
    packages = defaultdict(list)
    for row in rows:
        record(row, fields + " " + amounts)
        for key in fields.split()[:8]:
            if key == "site":
                identity(row[key])
            else:
                unique(sources, row[key])
        start = check(row["start"], "start year", 2027, 2050, integer=True)
        check(row["online"], "first operating year", start + 1, integer=True)
        require(type(row["accepted"]) is bool, "grid acceptance")
        for k in amounts.split():
            check(row[k], k)
        if row["accepted"]:
            packages[start].append(row.copy())
    return {year: sorted(items, key=lambda x: identity(x["project"])) for year, items in packages.items()}


def site_limits(rows, sources):
    """Independent seasonal reservations for a specified end order, site and year."""
    require(isinstance(rows, list), "expected visitor sites")
    routes = {r.name: r for r in ROUTES}
    output, taken = {}, set()
    for row in rows:
        refs = "booking_ref construction_ref water_ref staff_ref access_ref consent_ref"
        amounts = """funded_trips measured_trips access_trips staff_trips water_m3 water_per_night
                     rooms peak_days peak_occupancy other_occupancy peak_resident_nights
                     other_resident_nights guests_per_room"""
        record(row, "order_ref route site approved_year year opened consent " + refs + " " + amounts)
        for k in refs.split():
            unique(sources, row[k])
        year = check(row["year"], "visitor year", 2027, 2050, integer=True)
        approved = check(row["approved_year"], "site approval", 1, year, integer=True)
        opened = check(row["opened"], "site opening", 1, integer=True)
        key = identity(row["order_ref"])
        site = identity(row["site"]), year
        require(key not in output and site not in taken, "duplicate visitor site or order")
        taken.add(site)
        require(type(row["consent"]) is bool and row["route"] in routes, "invalid site terms")
        route = routes[row["route"]]
        for k in amounts.split():
            check(row[k], k)
        peak = check(row["peak_days"], "peak days", 0, 365, integer=True)
        require(row["guests_per_room"] > 0 and row["water_per_night"] > 0, "missing site inputs")
        limits = [row[k] for k in ("measured_trips", "funded_trips", "access_trips", "staff_trips")]
        limits.append(row["water_m3"] / row["water_per_night"] / route.nights)
        for season, days, share in (("peak", peak, route.peak_share),
                                    ("other", 365 - peak, 1 - route.peak_share)):
            occupancy = check(row[season + "_occupancy"], "measured occupancy", 0, 1)
            nights = days * row["rooms"] * row["guests_per_room"] * occupancy
            remaining = max(0, nights - row[season + "_resident_nights"])
            if share:
                limits.append(remaining / (route.nights * share))
        trips = min(limits) if row["consent"] and opened <= year else 0
        output[key] = (route, year, approved, trips)
    return output


def cleared(orders, records, sources):
    """Do not let later delivery evidence leak into investment decisions."""
    sites = site_limits(records["sites"], sources)
    receipts = {}
    for row in records["deliveries"]:
        record(row, """order_ref delivery_ref receipt year delivered returned collected_usd verified""")
        key = identity(row["order_ref"])
        require(key not in receipts and type(row["verified"]) is bool, "duplicate or invalid delivery")
        for k in ("delivery_ref", "receipt"):
            unique(sources, row[k])
        check(row["year"], "delivery year", 2027, 2050, integer=True)
        check(row["delivered"], "delivered units")
        check(row["returned"], "returned units", 0, row["delivered"])
        check(row["collected_usd"], "collection")
        receipts[key] = row

    reserved, paid = defaultdict(list), defaultdict(list)
    for (product, year), lots in orders.items():
        for signed, buyer, ref, price, trace, amount in lots:
            key = identity(ref)
            if trace["quoted_unit_fx_usd"] is None:
                continue
            if product == TRAVEL:
                if key not in sites:
                    continue
                route, when, approved, trips = sites[key]
                require(when == year and price == route.price, "wrong itinerary year or price")
                amount = min(amount, trips * price / 1e9)
                signed = max(signed, approved)
                trace = trace | dict(route=route.name)
            if not amount:
                continue
            entry = signed, buyer, ref, price, trace
            reserved[product, year].append((*entry, amount))
            row = receipts.get(key)
            if not row or not row["verified"]:
                continue
            require(row["year"] == year, "wrong collection year")
            accepted = row["delivered"] - row["returned"]
            collected = check(row["collected_usd"], "net receipt", 0, accepted * price)
            value = min(amount, collected / 1e9)
            if value:
                paid[product, year].append((*entry, value))
    return dict(reserved), dict(paid)


def closed_years(book):
    """Publish only aggregate results of completed years if settlement later stops."""
    if book.policy.delivery_records is not None:
        for y, _, lines, *_ in book.years[1:]:
            accounted = y["legacy_bn"] + fsum(line["sold_bn"] for line in lines.values())
            require(abs(y["exports_bn"] - accounted) < 1e-6, "unattributed evidence receipts")
    return [
        dict(year=y["year"], residents_m=y["residents_m"], legacy_bn=y["legacy_bn"],
             receipts_bn=fsum(line["sold_bn"] for line in lines.values()),
             net_fx_bn=fsum(line["net_bn"] for line in lines.values()),
             service_exports_bn=y["service_exports_bn"], closing_fx_bn=y["closing_fx_bn"],
             grid_online_mw=y["grid_online_mw"], grid_completed_mw=y["grid_completed_mw"])
        for y, _, lines, *_ in book.years[1:]
    ]
