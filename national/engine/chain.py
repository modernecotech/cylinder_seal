"""Cash-constrained orders for a chain of four independently owned PET businesses."""

import json
from collections import Counter
from math import fsum, isfinite

from engine import NATIONAL
from inputs.transition import require

DESIGN = json.loads((NATIONAL / "choices" / "chain.json").read_bytes())
STAGES = DESIGN["stages"]
EPS = 1e-7


def _limit(ceilings, resources, unit):
    """Return feasible output and the most restrictive input for this operation."""
    for name, available in resources.items():
        if unit[name] > 0:
            ceilings[name] = max(0, available) / unit[name]
    reason = min(ceilings, key=ceilings.get)
    return max(0, ceilings[reason]), reason


class Chain:
    """One batch per year. Firms must cover their own costs before receipts arrive."""

    def __init__(self, rule):
        self.scale = rule["chain_scale"]
        self.quality = rule["chain_quality"]
        self.orders = self.scale * rule["chain_demand"] * DESIGN["orders_m2"]
        self.equity = {
            s["id"]: self.scale * s.get("equity_m", rule["processor_equity_m"])
            for s in STAGES
        }
        require(
            0 <= self.quality <= 1
            and self.scale >= 0
            and self.orders >= 0
            and min(self.equity.values()) >= 0,
            "invalid PET business settings",
        )
        self.cash = Counter()
        self.expiry = 0
        self.cohorts = {}
        self.retirement = 0
        self.last_year = None

    def step(
        self,
        year,
        *,
        power_gwh,
        water_mm3,
        technicians,
        wage_usd,
        tax_rate,
        feed_t,
        capital_fx_m,
        frozen,
        grid_usd_kwh=0.025,
        water_usd_m3=0.38,
    ):
        require(
            self.last_year is None or year == self.last_year + 1, "missing shade year"
        )
        require(
            all(
                isfinite(v) and v >= 0
                for v in (
                    power_gwh,
                    water_mm3,
                    technicians,
                    wage_usd,
                    feed_t,
                    grid_usd_kwh,
                    water_usd_m3,
                )
            )
            and capital_fx_m >= 0
            and 0 <= tax_rate <= 1,
            "invalid shade inputs",
        )
        self.last_year = year
        spec = DESIGN
        scale = self.scale
        unit_t = spec["resin_kg_m2"] / 1000
        expired = self.cohorts.pop(year, 0)
        retired = expired * unit_t
        eligible = fsum(self.cohorts.values())
        available = {
            "power_gwh": power_gwh,
            "water_mm3": water_mm3,
            "jobs": technicians,
        }
        fund = "shade retirement fund"
        payments = []

        def pay(label, payer, recipient, value):
            if value > 0:
                payments.append((label, payer, recipient, value))

        def operation(s, amount):
            labor = amount * s["jobs"]
            kwh = amount * s["kwh"]
            water = amount * s["water_m3"]
            return Counter(
                jobs=labor,
                power_gwh=kwh / 1e6,
                water_mm3=water / 1e6,
                wages_m=labor * wage_usd / 1e6,
                services_m=(
                    amount * s["other_usd"] + kwh * grid_usd_kwh + water * water_usd_m3
                )
                / 1e6,
            )

        # Installed assets need service each year. Hand maintenance does not require
        # renewing the fabrication equipment. Lapsed contracts produce no usable area.
        installer = STAGES[-1]["id"]
        service = spec["maintenance"]
        clean = operation(service, 1)
        upkeep = clean["wages_m"] + clean["services_m"]
        liquid = {k: self.cash[k] + self.equity[k] for k in self.equity}
        maintained, service_limit = _limit(
            {
                "installed": eligible,
                "service cash": liquid[installer] / upkeep,
                "service margin": eligible if service["price"] / 1e6 >= upkeep else 0,
            },
            available,
            clean,
        )
        for key, value in available.items():
            available[key] = max(0, value - clean[key] * maintained)
        liquid[installer] = max(0, liquid[installer] - maintained * upkeep)

        # The matched orders run backwards from one delivered square metre.
        pellets = unit_t / spec["fabric_yield"]
        qualified = pellets / spec["process_yield"]
        raw = qualified / self.quality if self.quality else 0
        inputs = (raw, qualified, pellets, 1)
        outputs = (qualified, pellets, 1, 1)
        takeback = spec["retirement_usd_m2"] / 1e6
        purchases = 0
        units = {}
        ceilings = {
            "customer demand": self.orders,
            "sorting capacity": scale * spec["raw_capacity_t"] / raw if raw else 0,
            "PET feed": (feed_t + retired * spec["takeback"]) / raw if raw else 0,
        }
        if not self.quality:
            ceilings = {"no qualified PET": 0}
        replacements = year >= self.expiry
        capital = {}
        for s, amount, output in zip(STAGES, inputs, outputs, strict=True):
            k = s["id"]
            u = units[k] = operation(s, amount)
            u["purchases_m"] = purchases
            u["sales_m"] = output * s["price"] / 1e6
            u["takeback_m"] = takeback if k == installer else 0
            purchases = u["sales_m"]
            cap = capital[k] = scale * s["equipment_m"] if replacements else 0
            cost = u["wages_m"] + u["services_m"] + u["purchases_m"] + u["takeback_m"]
            if cost >= u["sales_m"]:
                ceilings[k + " margin"] = 0
            if cost:
                ceilings[k + " cash"] = max(0, liquid[k] - cap) / cost
        fx = fsum(capital[s["id"]] * s["import_share"] for s in STAGES)
        if replacements and frozen:
            ceilings["investment hold"] = 0
        if fx > capital_fx_m:
            ceilings["equipment currency"] = 0
        area, limit = _limit(
            ceilings,
            available,
            {k: fsum(u[k] for u in units.values()) for k in available},
        )
        if area <= EPS:
            area = 0
            capital = Counter()
        elif replacements:
            self.expiry = year + spec["equipment_years"]
        self.cohorts[year + spec["cloth_years"]] = area

        # Only output that reaches a qualified buyer displaces external feedstock.
        returned = min(retired * spec["takeback"], raw * area)
        fresh = raw * area - returned
        waste = (raw - unit_t) * area + retired - returned
        change = unit_t * area - retired
        require(
            abs(fresh - waste - change) < EPS and fresh <= feed_t + EPS,
            "shade material balance",
        )
        pay("shade removal", fund, "firms", expired * takeback)
        self.retirement += (area - expired) * takeback
        require(
            abs(self.retirement - (eligible + area) * takeback) < EPS,
            "shade take-back reserve",
        )

        firms = []
        totals = Counter()
        for i, s in enumerate(STAGES):
            k = s["id"]
            customer = STAGES[i + 1]["id"] if k != installer else "firms"
            row = Counter({key: v * area for key, v in units[k].items()})
            if k == installer:
                row.update({key: v * maintained for key, v in clean.items()})
                row["sales_m"] += service["price"] * maintained / 1e6
            cost = (
                row["purchases_m"]
                + row["wages_m"]
                + row["services_m"]
                + row["takeback_m"]
            )
            tax = max(0, row["sales_m"] - cost) * tax_rate
            opening = self.cash[k]
            retained = min(opening, capital[k] + cost)
            draw = max(0, capital[k] + cost - retained)
            require(draw <= self.equity[k] + EPS, "unfunded PET order")
            self.equity[k] = max(0, self.equity[k] - draw)
            self.cash[k] = max(0, opening - retained + row["sales_m"] - tax)
            pay(k + " subscription", s["owner"], k, draw)
            pay(k + " equipment", k, "firms", capital[k])
            pay(k + " wages", k, "households", row["wages_m"])
            pay(k + " services", k, "firms", row["services_m"])
            pay(k + " take-back", k, fund, row["takeback_m"])
            pay(k + " tax", k, "central", tax)
            pay(k + " orders", customer, k, row["sales_m"])
            row.update(
                capital_m=capital[k],
                imports_m=capital[k] * s["import_share"],
                equity_m=draw,
                retained_used_m=retained,
                cash_open_m=opening,
                cash_close_m=self.cash[k],
                uncalled_m=self.equity[k],
                tax_m=tax,
            )
            totals.update(row)
            firms.append(
                dict(
                    row,
                    id=k,
                    owner=s["owner"],
                    customer=customer,
                    worker=s["worker"],
                    input_unit=s["unit"],
                    input_quantity=inputs[i] * area,
                    output_quantity=outputs[i] * area,
                    maintained_m2=maintained if k == installer else 0,
                    constraint=limit,
                    service_limit=service_limit if k == installer else "",
                )
            )
        require(
            abs(totals["sales_m"] - totals["purchases_m"] - firms[-1]["sales_m"]) < EPS,
            "intermediate sales",
        )
        for r in firms:
            net = fsum(
                value * ((to == r["id"]) - (payer == r["id"]))
                for _, payer, to, value in payments
            )
            require(
                abs(net + r["cash_open_m"] - r["cash_close_m"]) < EPS,
                "shade business balance",
            )
        return {
            k: totals[k]
            for k in (
                "power_gwh",
                "water_mm3",
                "jobs",
                "wages_m",
                "tax_m",
                "capital_m",
                "imports_m",
            )
        } | {
            "firms": firms,
            "payments": payments,
            "feed_t": fresh,
            "qualified_t": qualified * area,
            "retired_t": retired,
            "reprocessed_t": returned,
            "shade_m2": area,
            "active_m2": area + maintained,
            "maintenance_m2": maintained,
            "unserved_m2": eligible - maintained,
            "installed_stock_t": (eligible + area) * unit_t,
            "waste_t": waste,
            "stock_change_t": change,
            "sales_m": firms[-1]["sales_m"],
            "retirement_m": self.retirement,
        }
