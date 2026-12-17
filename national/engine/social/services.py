"""Pay for annual service units, including equipment leases and displaced time."""


def coverage(available, request):
    return min(1, available / request) if request > 0 else 1


def operate(bundle, p, a, auto, money, needs, consent, power, detail, *, prepaid_staff=False):
    # Allocate care places by requested contact time. Other contracts divide the
    # remainder by service weight. Common limits scale concurrent orders together.
    # Only the national supplementary care order can use previously paid
    # public shifts. Hours still enter the physical staffing test.
    wage = 0 if prepaid_staff else 4
    prices = []
    routines = p.get("routine_rates", {})
    assisted = {}
    care = other = green = 0
    for r, w in bundle:
        original = r["paid_h"] + r["volunteer_h"]
        machine = r["paid_h"] * r["automation"] * auto
        original_machine = machine
        specialist = routines.get(r["id"], 0)
        # A redesigned routine can move additional work onto separately
        # metered equipment. Unlisted services keep their original human time.
        scope = r["automation"]
        if specialist:
            scope += (1 - scope) * p.get("routine_upgrade", 0)
            machine = max(machine, r["paid_h"] * scope * specialist)
        paid = r["paid_h"] - machine
        voluntary = r["volunteer_h"] + paid * p["local"] * 0.45
        paid *= 1 - p["local"] * 0.45
        # A second, costed offer can replace uncovered voluntary shifts
        # with paid work. It is still subject to staff and funding limits.
        if p.get("paid_cover") and (p.get("cover_all") or r["family"] in ("care", "learning")):
            cover = voluntary * p["paid_cover"]
            paid += cover
            voluntary -= cover
            # Newly contracted routine time can use the same equipment.
            # Exclude paid hours temporarily delegated to volunteers, which
            # have already been adjusted once above.
            if specialist:
                additional = r["volunteer_h"] * p["paid_cover"] * scope * specialist
                paid -= additional
                machine += additional
        if specialist:
            assisted[r["id"]] = machine - original_machine
        kwh = r["power_kwh"] + machine * 0.25
        material = r["material_kg"]
        upkeep = r["maintenance_usd"] * p["maintenance"]
        rental = r["capital_usd"] * a["cost"] / r["life_y"]
        imports = (
            rental * 0.6 + material * 0.3 * a["cost"] + machine * p["equipment_cost"]
        )
        cost = (
            paid * wage
            + upkeep
            + rental
            + kwh * 0.10
            + r["water_l"] * 0.001
            + material * 0.3 * a["cost"]
            + machine * p["equipment_cost"]
        )
        family = r["family"]
        if family == "care":
            care += w
        elif family == "ecology":
            green += w
        else:
            other += w
        prices.append(
            (r, w, original, paid, voluntary, kwh, cost, imports, upkeep, rental)
        )
    orders = []
    care_bid = 0
    for r, w, h, _, _, _, cost, *_ in prices:
        if r["family"] == "care":
            if not h:
                raise ValueError("care requires contact hours")
            care_bid += needs * p["care"] * 52 * w / care / h * cost
    left = money - min(money * p["care_budget"], care_bid)
    care_scale = coverage(money * p["care_budget"], care_bid)
    demand = voltage = water = mass = volunteer = labour = 0
    for row in prices:
        r, w, h, paid, vol, kwh, cost, *_ = row
        if r["family"] == "care":
            q = care_scale * needs * p["care"] * 52 * w / care / h
        else:
            eco = r["family"] == "ecology"
            pct = (p["green"] if eco else 1 - p["green"]) if green and other else 1
            budget = left * pct * w / (green if eco else other)
            # A no-cost commons needs a quantity definition even when cash is zero.
            q = budget / cost if cost else 52 * w
        orders.append(q)
        demand += q * cost
        voltage += q * kwh
        water += q * r["water_l"] * 0.001
        mass += q * r["material_kg"]
        volunteer += q * vol
        labour += q * paid
    limits = {
        "cash": coverage(money, demand),
        "energy": coverage(power, voltage),
        "water": coverage(a["wet"] * p["water"], water),
        # National procurement can instead price every kg on the import
        # invoice and check it against the already settled monthly FX.
        "materials": coverage(p["materials"] / a["cost"], mass) if p["materials"] is not None else 1,
        "volunteers": coverage(consent * 52, volunteer),
        "staff": 1 if p.get("payroll_only") else coverage(3 * 52, labour),
    }
    scale = min(limits.values()) * p["capacity"]
    independent = p["delivery"] == "independent"
    spent = usage = withdrawn = inputs = hours = offers = 0
    results = {}
    treated = 0
    lines = []
    imports = maintenance = leases = 0
    for row, q in zip(prices, orders, strict=True):
        r, _, h, paid, vol, kwh, cost, fx, upkeep, rental = row
        if independent:
            # Each service gets its pro rata entitlement only on inputs it consumes.
            # An unused entitlement remains available to the original budget.
            fractions = (
                v
                for k, v in limits.items()
                if {
                    "cash": cost,
                    "energy": kwh,
                    "water": r["water_l"],
                    "materials": r["material_kg"],
                    "volunteers": vol,
                    "staff": paid,
                }[k]
            )
            n = q * min(fractions, default=1) * p["capacity"]
            spent += n * cost
            usage += n * kwh
            withdrawn += n * r["water_l"] * 0.001
            inputs += n * r["material_kg"]
            hours += n * paid
            offers += n * vol
        else:
            n = q * scale
        # A poorly maintained lease still consumes resources, with fewer useful units.
        quality = 1 if not r["maintenance_usd"] else 0.5 + 0.5 * p["maintenance"]
        f = r["family"]
        if r["id"] in {
            "ecology_riverbank",
            "ecology_reeds",
            "ecology_soil",
            "ecology_pollinators",
        }:
            treated += n * quality
        results[f] = results.get(f, 0) + n * h * quality
        imports += n * fx
        maintenance += n * upkeep
        leases += n * rental
        if detail:
            lines.append(
                {
                    "id": r["id"],
                    "ordered": q,
                    "delivered": n * quality,
                    "paid_h": n * paid,
                    "voluntary_h": n * vol,
                    "water_m3": n * r["water_l"] * 0.001,
                    "power_kwh": n * kwh,
                    "material_kg": n * r["material_kg"],
                    "cash": n * cost,
                    "imports": n * fx,
                    "upkeep": n * upkeep,
                    "lease": n * rental,
                    **(dict(machine_h=n * (r["paid_h"] * r["automation"] * auto
                                           + assisted.get(r["id"], 0)),
                            routine_h=n * assisted.get(r["id"], 0)) if "routine_rates" in p else {}),
                }
            )
    if not independent:
        spent, usage, withdrawn = demand * scale, voltage * scale, water * scale
        inputs, hours, offers = mass * scale, labour * scale, volunteer * scale
    return {
        "cost": spent,
        "requested": demand + care_bid * (1 - care_scale),
        "volunteer_coverage": limits["volunteers"],
        "treated": treated,
        "care_gap": care_bid * (1 - care_scale),
        "imports": imports,
        "maintenance": maintenance,
        "leases": leases,
        "pay": hours * wage,
        "voluntary": offers / 52,
        "work": hours / 52,
        "water": withdrawn,
        "energy": usage,
        "materials": inputs,
        "services": results,
        "limit": min(limits, key=limits.get)
        if min(limits.values()) < 1 - 1e-8
        else ("delivery" if p["capacity"] < 1 else "none"),
        "lines": lines,
    }
