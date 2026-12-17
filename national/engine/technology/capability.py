"""Funded annual equipment, testing and maintenance decisions. All money USD m."""

import json
from math import isfinite

from engine import NATIONAL
from inputs.transition import require

D = json.loads((NATIONAL / "adaptive" / "routes.json").read_bytes())
PRODUCTS = D["products"]
ROUTES = D["routes"]
PRECURSORS = D["precursors"]
ACCESS = ("parts", "chips", "software")
LIMITS = ("cash_m", "fx_m", "hours", "gwh", "mm3")
STRATEGIES = {"imports": 1, "repair": 2, "selective": 4, "broad": 6, "adaptive": 6}
WAGE = D["wage_usd_h"] / 1e6


def opening():
    # Inherited equipment has three service years left. Its retirement is prepaid.
    return {
        "capabilities": D["capability"].copy(),
        "qualified": {},
        "failures": {},
        "observed": {},
        "cost_rejections": {},
        "spares": dict.fromkeys(PRODUCTS, 0.0),
        "cores": dict.fromkeys(PRODUCTS, 0.0),
        "installed": [(k, "import", 0.50, 3, 3, 0.0) for k in PRODUCTS],
        "year": None,
        "previous": {},
        "lab": 0.0,
    }


class _Budget:
    def __init__(self, limits, kwh):
        self.room = [limits[k] for k in LIMITS]
        self.price = kwh
        self.innovation = None
        self.spent = [0.0] * 5
        self.capital = 0.0

    def ask(self, local, fx, hours, power, water):
        return (local + fx + WAGE * hours + self.price * power, fx, hours, power, water)

    def fraction(self, request):
        return min(
            1.0,
            min(
                (max(0, x) / y for x, y in zip(self.room, request) if y > 0),
                default=1.0,
            ),
        )

    def pay(self, request, quantity=1.0, capital=False):
        for i, v in enumerate(request):
            self.room[i] -= v * quantity
            self.spent[i] += v * quantity
        if capital:
            self.capital += request[0] * quantity


def _tests(s, w, p, b, engineering, lab, learning, out):
    strategy = p["strategy"]
    if STRATEGIES[strategy] < 3:
        return
    candidates = []
    if strategy in ("broad", "adaptive"):
        for key, trial in PRECURSORS.items():
            candidates.append(
                (key, trial["skills"], trial["gate"], trial["test"], trial["cost_m"])
            )
    for mode, r in list(ROUTES.items())[2 : STRATEGIES[strategy]]:
        for name, t in PRODUCTS.items():
            candidates.append(
                (
                    name + "/" + mode,
                    t["skills"],
                    r["gate"],
                    t["test"],
                    1.8 + r["skill"] * 2,
                )
            )
    research = b.innovation
    # Historical buyers wait for a change in test conditions or market terms.
    for key, skills, gate, test, cost in candidates:
        if key in s["qualified"]:
            continue
        # Adaptive buyers can pause repeat development when the last delivered
        # bid was uncompetitive and market conditions have not improved.
        if (
            strategy == "adaptive"
            and not (research and research.repeat)
            and key in s["cost_rejections"]
            and w["market"] * w["imports"] * p["hurdle"] <= s["cost_rejections"][key]
        ):
            continue
        score = research.score(key) if research else w["quality"]
        # A failed result is evidence against paying for an identical trial.
        # Domestic learning can justify a retry at unchanged external quality.
        increment = 0 if research and research.repeat else 0.015
        if key in s["failures"] and score <= s["failures"][key] + increment:
            continue
        required = cost * 1120 / engineering
        effort = cost * 57000 / engineering
        req = b.ask(
            cost * 0.38,
            cost * (0.30 + (research.fee if research else 0)) * w["imports"],
            effort,
            cost * 0.11,
            cost * 0.0012,
        )
        if (
            required > lab
            or req[0] + out["research_m"] > p["research_m"]
            or b.fraction(req) < 1
        ):
            continue
        if w["parts"] < 0.10 or w["chips"] < 0.05:
            continue
        lab -= required
        b.pay(req)
        out["lab_used_h"] += required
        out["trials"] += 1
        out["research_m"] += req[0]
        if research:
            research.trial(key, skills, cost)
        passed = score >= gate
        if passed:
            s["qualified"][key] = w["year"]
        else:
            s["failures"][key] = score
            out["failed"] += 1
            out["failed_m"] += req[0]
        for skill in skills:
            learning[skill] += 0.058 if passed else 0.009
        out["decisions"].append(
            f"{key} {'passed' if passed else 'failed'} {test} ({req[0]:.2f}m)."
        )
        out["tests"][key] = {
            "cost_m": req[0],
            "score": score,
            "gate": gate,
            "passed": passed,
        }


def _supply(name, mode, w, spare=0):
    t, r = PRODUCTS[name], ROUTES[mode]
    # A materials inventory can substitute only for unavailable spare parts.
    exposures = {k: t["dependencies"][k] * r[k] for k in ACCESS}
    if name == "compute":
        exposures["chips"] = max(0.78, exposures["chips"])
    missing = {k: x * (1 - w[k]) for k, x in exposures.items()}
    used = min(spare, missing["parts"])
    missing["parts"] -= used
    performance = max(0, 1 - max(missing.values()))
    stress = max(1, w["dust"]) ** (0.30 if name == "shade" else 0.06) * max(
        1, w["heat"]
    ) ** (0.26 if name == "storage" else 0.1)
    return performance * r["availability"] / stress, missing, used


def service_fraction(name, mode, world, age, spare=0):
    """Return surviving service, missing inputs and spares consumed for an active machine."""
    available, missing, used = _supply(name, mode, world, spare)
    return available * (1 - 0.012 * age), missing, used


def _operate(b, name, mode, w):
    t, r = PRODUCTS[name], ROUTES[mode]
    amount = t["capital_m"] * t["upkeep"] * r["upkeep"]
    return b.ask(
        0.22 * amount,
        amount * 0.46 * r["fx"] * w["imports"],
        0.32 * amount / WAGE,
        t["gwh"] * r["power"] * max(1, w["heat"] ** 0.2),
        t["mm3"],
    )


def _capital(b, name, mode, w, skill, engineering):
    t, r = PRODUCTS[name], ROUTES[mode]
    amount = t["capital_m"] * r["cost"]
    applied = 0 if mode == "import" else skill
    technology = w["robots"] if name == "compute" else w["machinery"]
    fx = amount * r["fx"] * w["imports"] * (0.36 + 0.64 * technology)
    hours = amount * r["labour"] / WAGE / (engineering * (1 + 0.4 * applied))
    local = amount * (1 - r["fx"] - r["labour"]) / (1 + 0.3 * applied)
    disposal = amount * D["disposal_share"]
    if b.innovation and mode != "import":
        cost_factor = b.innovation.conversion(name + "/" + mode)
        local *= cost_factor
        hours *= cost_factor
        if mode == "independent" and name in b.innovation.batches:
            batch = b.innovation.batches[name]
            return b.ask(
                local + disposal + batch["local_m"],
                fx,
                hours,
                hours * 1e-6 + batch["gwh"],
                hours * 3e-9 + batch["mm3"],
            ), disposal
    return b.ask(local + disposal, fx, hours, hours * 1e-6, hours * 3e-9), disposal


def _maintain(s, w, b, demand, out, learning):
    stock = []
    for name, mode, q, left, life, deposit in s["installed"]:
        if not left:
            if b.innovation and mode == "independent" and name in b.innovation.batches:
                b.innovation.retire(name, q)
            else:
                s["cores"][name] += q
            out["disposal_m"] += deposit
        else:
            stock.append(
                (name, mode, q, left, life, deposit, _operate(b, name, mode, w))
            )
    required = [sum(x[2] * x[-1][i] for x in stock) for i in range(5)]
    support = b.fraction(required)
    b.pay(required, support)
    out["deferred_m"] = required[0] * (1 - support)
    out["operation_m"] = required[0] * support
    s["installed"] = []
    for name, mode, q, left, life, deposit, _ in stock:
        supplied = q * support
        spare = s["spares"][name] / supplied if supplied else 0
        aged, missing, used = service_fraction(name, mode, w, life - left, spare)
        s["spares"][name] = max(0, s["spares"][name] - used * supplied)
        out["spares_used"] += used * supplied
        out["by_product"][name] += supplied * aged / demand
        if b.innovation:
            b.innovation.production(name, mode, supplied * aged)
        for item, lack in missing.items():
            out["shortfalls"][item] += lack * supplied
        key = name + "/" + mode
        if supplied:
            s["observed"][key] = 0.55 * s["observed"].get(key, 1.0) + 0.45 * aged
        if mode != "import":
            for skill in PRODUCTS[name]["skills"]:
                learning[skill] += 0.025 * aged * supplied
        s["installed"].append((name, mode, q, left - 1, life, deposit))
    for name in PRODUCTS:
        out["by_product"][name] = min(1.0, out["by_product"][name])
    out["service"] = sum(out["by_product"].values()) / len(PRODUCTS)


def _quotes(s, w, p, b, name, engineering, tools, out):
    t = PRODUCTS[name]
    skill = min(s["capabilities"][k] for k in t["skills"])
    quotes = {}
    out["comparison"][name] = {}
    for i, (mode, r) in enumerate(ROUTES.items()):
        key = name + "/" + mode
        build, deposit = _capital(b, name, mode, w, skill, engineering)
        current = _operate(b, name, mode, w)
        quality, missing, _ = _supply(name, mode, w)
        quality *= 0.80 + 0.20 * s["observed"].get(key, 1)
        life = max(1, round(t["life"] * r["life"]))
        pv = [(1 + D["discount"]) ** (-j) for j in range(1, life + 1)]
        annual = build[0] / sum(pv) + current[0]
        delivered = (
            quality * t["quantity"] * sum(x * (1 - 0.012 * j) for j, x in enumerate(pv))
        )
        unit = (build[0] + sum(pv) * current[0]) / delivered if delivered else None
        reason = ""
        if i >= STRATEGIES[p["strategy"]]:
            reason = "strategy"
        elif mode in ("adapt", "repair") and s["cores"][name] <= 1e-9:
            reason = "no retired core"
        elif skill < r["skill"]:
            reason = "skills"
        elif r["gate"] and s["qualified"].get(key, w["year"]) >= w["year"]:
            reason = "test"
        elif (
            name == "storage"
            and mode == "independent"
            and not (
                s["qualified"].get("salt", w["year"]) < w["year"]
                and any(
                    s["qualified"].get(x, w["year"]) < w["year"]
                    for x in ("residue_carbon", "refinery_carbon")
                )
            )
        ):
            reason = "precursors"
        elif (
            b.innovation
            and mode == "independent"
            and name in b.innovation.batches
            and b.innovation.batches[name]["max_units"] == 0
        ):
            reason = "feedstock"
        elif not quality or (mode != "import" and tools <= 0):
            reason = "supply"
        elif b.fraction(build) <= 0:
            reason = "funding or resources"
        quotes[mode] = (build, deposit, life, quality, unit, reason)
        out["comparison"][name][mode] = {
            "unit_usd": unit,
            "physical_unit": t["service"].removeprefix("million "),
            "capital_m": build[0],
            "operation_m": current[0],
            "pv_service_m": delivered,
            "missing": missing,
            "reason": reason,
            "availability": quality,
            "life_y": life,
            "annual_cost_m": annual,
        }
    return quotes


def _purchase(s, w, p, b, engineering, tools, out, learning, demand):
    orders = []
    for name, t in PRODUCTS.items():
        quotes = _quotes(s, w, p, b, name, engineering, tools, out)
        preferred = []
        benchmark = quotes["import"][4]
        for mode, (build, deposit, life, quality, unit, reason) in quotes.items():
            if reason:
                continue
            if (
                mode != "import"
                and benchmark
                and unit > p["hurdle"] * w["market"] * benchmark
            ):
                out["comparison"][name][mode]["reason"] = "cost"
                s["cost_rejections"][name + "/" + mode] = (
                    w["market"] * w["imports"] * p["hurdle"]
                )
                continue
            s["cost_rejections"].pop(name + "/" + mode, None)
            out["options"] += 1
            out["viable"][name].append(mode)
            score = unit * (1 + p["autonomy"] * ROUTES[mode]["fx"])
            preferred.append((score, mode))
        if not preferred:
            out["decisions"].append(f"{name} has no admissible offer.")
            continue
        _, mode = min(preferred)
        build, deposit, life, quality, unit, _ = quotes[mode]
        out["routes"][name] = mode
        if s["previous"].get(name) != mode:
            out["decisions"].append(
                f"{name} selected {mode} at {unit:.4f} USD per service unit."
            )
        left = sum(
            q * _supply(n, m, w)[0] * (1 - 0.012 * (span - y))
            for n, m, q, y, span, _ in s["installed"]
            if n == name and y
        )
        q = max(0, demand * (1 + D["annual_growth"]) - left) / quality
        if mode in ("repair", "adapt"):
            q = min(q, s["cores"][name])
        if mode != "import":
            q = min(q, tools * (0.25 + min(s["capabilities"][k] for k in t["skills"])))
        q = min(q, quality / ROUTES[mode]["availability"] * demand)
        if b.innovation and mode == "independent" and name in b.innovation.batches:
            q = min(q, b.innovation.batches[name]["max_units"])
        if q > 1e-9:
            orders.append((name, mode, q, build, life, deposit))
    factor = b.fraction([sum(x[2] * x[3][i] for x in orders) for i in range(5)])
    for name, mode, q, build, life, deposit in orders:
        q *= factor
        if not q:
            continue
        b.pay(build, q, True)
        if b.innovation and mode == "independent" and name in b.innovation.batches:
            b.innovation.award(name, q)
        out["orders"][name] = q
        out["deposit_m"] += q * deposit
        if mode in ("repair", "adapt"):
            s["cores"][name] -= q
        s["installed"].append((name, mode, q, life, life, deposit * q))
        if mode != "import":
            for k in PRODUCTS[name]["skills"]:
                learning[k] += 0.13 * q
    s["previous"] = out["routes"].copy()


def step(state, world, policy, limits):
    """Mutate a single annual state. Commission purchases and test results next year."""
    s, w, p = state, world, policy
    require(
        s["year"] is None or w["year"] == s["year"] + 1,
        "non-consecutive capability year",
    )
    require(p["strategy"] in STRATEGIES, "unknown procurement strategy")
    require(type(w["year"]) is int and w["year"] >= 2027, "unsupported capability year")
    require(
        all(
            isfinite(w[k]) and w[k] >= 0
            for k in ("market", "quality", "kwh", "heat", "dust")
        ),
        "invalid conditions",
    )
    require(all(0 <= w[k] <= 1 for k in ACCESS), "supplier access")
    require(
        all(isfinite(limits[k]) and limits[k] >= 0 for k in LIMITS), "resource envelope"
    )
    require(
        all(
            isfinite(w[k]) and w[k] > 0
            for k in ("robots", "machinery", "imports", "ai")
        ),
        "price or productivity",
    )
    require(
        all(isfinite(p[k]) and p[k] >= 0 for k in ("inventory", "hurdle", "research_m"))
        and 0 <= p["autonomy"] <= 1,
        "policy",
    )
    demand = (1 + D["annual_growth"]) ** (w["year"] - 2027)
    out = {
        "options": 0,
        "trials": 0,
        "failed": 0,
        "research_m": 0.0,
        "failed_m": 0.0,
        "lab_used_h": 0.0,
        "disposal_m": 0.0,
        "deposit_m": 0.0,
        "decisions": [],
        "routes": dict.fromkeys(PRODUCTS, "none"),
        "viable": {key: [] for key in PRODUCTS},
        "comparison": {},
        "tests": {},
        "by_product": dict.fromkeys(PRODUCTS, 0.0),
        "orders": dict.fromkeys(PRODUCTS, 0.0),
        "spares_used": 0.0,
        "shortfalls": dict.fromkeys(ACCESS, 0.0),
    }
    b = _Budget(limits, w["kwh"])
    s["qualified"] = {
        k: y for k, y in s["qualified"].items() if w["year"] - y <= D["test_life"]
    }
    if "innovation" in p:
        from engine.technology.innovation import Programme

        b.innovation = Programme(s, w, p["innovation"], out)
    learning = dict.fromkeys(s["capabilities"], 0.0)
    for name in PRODUCTS:
        s["cores"][name] *= 0.90
    _maintain(s, w, b, demand, out, learning)
    tools = out["by_product"]["machinery"]
    engineering = 1 + (w["ai"] - 1) * out["by_product"]["compute"] * 0.46
    lab = (D["lab_h"] + s["lab"]) * tools
    out.update(engineering=engineering, lab_h=lab)
    _tests(s, w, p, b, engineering, lab, learning, out)
    _purchase(s, w, p, b, engineering, tools, out, learning, demand)
    out["inventory_m"] = 0.0
    renewal = upkeep = fund = 0.0
    for name, mode, q, left, life, deposit in s["installed"]:
        fund += deposit
        if not left:
            continue
        skill = min(s["capabilities"][k] for k in PRODUCTS[name]["skills"])
        renewal += _capital(b, name, mode, w, skill, engineering)[0][0] * q
        upkeep += _operate(b, name, mode, w)[0] * q
    for name, t in PRODUCTS.items():
        wanted = max(0, p["inventory"] * demand - s["spares"][name])
        charge = D["spares_share"] * t["capital_m"] * w["imports"]
        buy = b.ask(0.08 * charge, 0.87 * charge, 0.05 * charge / WAGE, 0.01, 0.0001)
        q = min(wanted, w["parts"] * demand, b.fraction(buy))
        b.pay(buy, q)
        s["spares"][name] += q
        out["inventory_m"] += buy[0] * q
    s["lab"] = s["lab"] * 0.92 + out["lab_used_h"] * 0.16
    for k, x in s["capabilities"].items():
        s["capabilities"][k] = min(1.0, x * 0.966 + min(0.24, learning[k]))
    if b.innovation:
        b.innovation.close()
    s["year"] = w["year"]
    cash, fx, hours, power, water = b.spent
    out.update(
        capital_m=b.capital,
        upkeep_m=cash - b.capital,
        input_m=fx,
        hours=hours,
        gwh=power,
        mm3=water,
        renewal_m=renewal,
        next_upkeep_m=upkeep,
        disposal_fund_m=fund,
        capabilities=s["capabilities"].copy(),
        spares=s["spares"].copy(),
        qualified=sorted(s["qualified"]),
        negative_results=sorted(s["failures"]),
    )
    require(
        min(b.room) > -1e-6 and cash + 1e-7 >= fx + hours * WAGE,
        "capability settlement",
    )
    return out
