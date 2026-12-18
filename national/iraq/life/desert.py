"""Site existing national work on consented land. Never add the same activity twice."""

from collections import Counter
from math import fsum, isclose

from inputs.transition import require
from .catalogue import check, read
from .fieldwork import unique
from .services import contracts

DATA = read("desert")


def offers():
    """Test two confirmed uses of each setup in the national service procurement."""
    price = {r["id"]: r["maintenance_usd"] for r, _ in contracts()[1]}
    return [dict(activity=u["activity"], method=u["method"], first=2027, last=2050,
                 turns=2, coordination_usd=price[u["activity"]], accepted=True) for u in DATA["uses"]]


def plan(*, consent=True, water=1, dry=False, scale=1, priority="proportional"):
    check(water, "non-potable supply")
    check(scale, "site offers")
    require(type(consent) is bool and type(dry) is bool, "expected host and design choices")
    sites = [s | dict(ha=s["ha"]*scale, reuse=s["reuse"]*water) for s in DATA["sites"]] if consent else []
    uses = [u | dict(m3_per_ha=0) if dry and u["id"] in ("solar", "ecology") else u
            for u in DATA["uses"]]
    require(priority in ("proportional", "area", "growing"), "unknown water priority")
    return dict(sites=sites, uses=uses, priority=priority)


def water_use(uses, area, offer, priority):
    """Redistribute within a host's own allocation. No inter-site water transfer."""
    demand = fsum(area[u["id"]]*u["m3_per_ha"] for u in uses)
    if priority == "proportional":
        fraction = min(1, offer/demand) if demand else 1
        return {u["id"]: area[u["id"]]*(fraction if u["m3_per_ha"] else 1) for u in uses}
    # Maximise hectares by taking the lowest water cost first. In the
    # alternative, meet the host's farm request first, then maximise area.
    order = sorted(uses, key=lambda u: (priority == "growing" and u["id"] != "growing",
                                       u["m3_per_ha"], u["id"]))
    served = {}
    for u in order:
        k, rate = u["id"], u["m3_per_ha"]
        served[k] = min(area[k], offer/rate) if rate else area[k]
        offer = max(0, offer-served[k]*rate)
    return served


def allocate(rule, y, assets, services, rate):
    """One operating year. Parcels and service units are reassessed, never accumulated."""
    places, uses = rule["sites"], rule["uses"]
    names, ids, orders = set(), set(), set()
    for s in places:
        unique(names, s["place"])
        check(s["ha"], "released land")
        check(s["reuse"], "water allocation")
    for u in uses:
        unique(ids, u["id"])
        unique(orders, u["activity"])
        for k in ("ha_per_100", "m3_per_ha", "orders_per_ha", "units_per_ha"):
            check(u[k], k)
        require(u["orders_per_ha"] and u["units_per_ha"], "empty project recipe")
    require(isclose(fsum(u["ha_per_100"] for u in uses), 100), "overlapping or missing land")
    active = [s for s in places if s["first"] <= y["year"]]
    area = fsum(s["ha"] for s in active)
    works = {k: a["operational"] for k, a in assets.items()} | {"grid": y["grid_online_mw"]}
    need = Counter()
    for u in uses:
        need[u["asset"]] += area*u["ha_per_100"]/100*u["units_per_ha"]
    # Split each shared asset once. A repair workshop and a cold store
    # cannot each claim the full stock of industrial floor space.
    per_ha = {}
    for u in uses:
        fraction = u["ha_per_100"]/100
        k = u["asset"]
        requests = area*fraction*u["orders_per_ha"]
        available = services[u["activity"]]["delivered"]
        per_ha[u["id"]] = fraction*min(1, works[k]/need[k] if need[k] else 0,
                                       available/requests if requests else 0)
    # Only treated water after senior users. Treatment throughput and operating
    # costs must fit the commissioned sanitation account at the same time.
    sanitation = assets["sanitation"]
    money = max(0, sanitation["operating_screen_bn"]-sanitation["uncovered_bn"])*1e9
    cost = DATA["reuse_usd_per_m3"]
    supply = min(works["sanitation"]*DATA["reuse_m3_per_district"], money/cost)
    water = {}
    for s in active:
        demand = s["ha"]*fsum(per_ha[u["id"]]*u["m3_per_ha"] for u in uses)
        water[s["place"]] = min(s["reuse"]*1e6, demand)
    total = fsum(water.values())
    allocated = []
    for s in active:
        local = water[s["place"]]*min(1, supply/total) if total else 0
        offered = {k: v*s["ha"] for k, v in per_ha.items()}
        served = water_use(uses, offered, local, rule["priority"])
        for u in uses:
            row = services[u["activity"]]
            before = offered[u["id"]]
            ha = served[u["id"]]
            qty = ha*u["orders_per_ha"]
            part = qty/row["delivered"] if row["delivered"] else 0
            used = ha*u["m3_per_ha"]
            allocated.append(dict(
                year=y["year"], place=s["place"], use=u["id"], asset=u["asset"],
                bid_ha=s["ha"]*u["ha_per_100"]/100, before_water_ha=before, ha=ha,
                asset_units=ha*u["units_per_ha"], reuse_m3=used, treatment_m=used*cost/1e6,
                activity=u["activity"], unit=row["unit"], delivered=qty,
                paid_h=part*row["paid_h"], voluntary_h=part*row["voluntary_h"],
                power_gwh=part*row["power_gwh"], service_water_m3=part*row["water_mm3"]*1e6,
                local_iqd_bn=part*(row["cost_m"]-row["imports_m"])*rate/1000,
                service_fx_m=part*row["imports_m"],
            ))
    verify(allocated, active, services, works, supply)
    return allocated


def verify(rows, sites, services, works, supply):
    def fits(actual, limit):
        require(-1e-6 <= actual <= limit+1e-6, "desert orders exceed national or site supply")

    def total(key, group=None, name=None):
        return fsum(r[key] for r in rows if group is None or r[group] == name)

    fits(total("reuse_m3"), supply)
    for s in sites:
        fits(total("ha", "place", s["place"]), s["ha"])
        fits(total("reuse_m3", "place", s["place"]), s["reuse"]*1e6)
    for k in {r["asset"] for r in rows}:
        fits(total("asset_units", "asset", k), works[k])
    for k in {r["activity"] for r in rows}:
        for field in ("delivered", "paid_h", "voluntary_h", "power_gwh"):
            fits(total(field, "activity", k), services[k][field])
