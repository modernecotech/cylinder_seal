"""Screen overlapping input opportunities, then settle only explicitly costed trials.

Each facility processes one common input in annual lots. Alternative uses of
the same lot compete for both plant time and a remaining import bill. Values
are model USD per lot except the aggregate balances in billions.
"""

from collections import Counter
from math import fsum
from .catalogue import ATLAS, DESIGN, N, mix, read, check

LINKS = read("links")
INDEX = {row["resource"]: row for row in ATLAS}
USES = ("asset", "use", "export")
BILLS = {"asset": "machinery imports", "use": "household imports", "export": "export costs"}


def open_bills(months):
    """Only the residual direct invoices are contestable. Parts already
    ordered by upstream suppliers and oil and marketing costs stay protected.
    """
    bills = {}
    for month, (row, entries) in enumerate(months, 1):
        for channel, label in BILLS.items():
            amount = entries[label][2]
            if channel == "export":
                amount = row["imported_inputs_m"] + row.get("source_export_saving_m", 0)
                amount -= row.get("source_factory_m", 0) + row.get("source_business_m", 0)
                amount = min(amount, entries[label][2])
            bills[channel, month] = max(0, amount)
    return bills


def budgets(y, assets, flows, uses):
    # Proportional exposure screens. A bill appears once even when many routes
    # could serve it. These upper bounds are not quantities of raw material.
    investment = y["capital_imports_bn"] / y["investment_bn"] if y["investment_bn"] else 0
    absorption = y["annual_real_consumption_bn"] + y["opening_adjustment_bn"] + y["inventory_bn"]
    household = y["use_imports_bn"] / absorption if absorption else 0
    return (
        {("asset", k): a["investment_bn"] * investment for k, a in assets.items()}
        | {("use", r["category"]): r["use_bn"] * household for r in uses}
        | {("export", k): v["inputs_bn"] for k, v in flows.items()}
    )


def channels(resource):
    parent = INDEX[resource]["existing_export_parent"]
    return LINKS[parent] | dict(export=parent)


def opportunities(limits):
    for name, row in INDEX.items():
        by = channels(name)
        yield dict(
            resource=name,
            parent=by["export"],
            asset=by["asset"],
            category=by["use"],
            asset_exposure_bn=limits["asset", by["asset"]],
            use_exposure_bn=limits["use", by["use"]],
            export_exposure_bn=limits["export", by["export"]],
            raw_exports_bn=0,
            evidence="needs local validation",
            proof_required=row["proof_required"],
        )


def validate(plants):
    if not isinstance(plants, list):
        raise ValueError("Expected a list of plant trials")
    names = set()
    for plant in plants:
        keys = {
            "resource",
            "year",
            "lead",
            "life",
            "capital_bn",
            "capacity",
            "supply_after_reserve",
            "yield_fraction",
            "qualified",
            "imported",
            "local",
            "repair",
            "foreign_share",
            "offers",
        }
        if not isinstance(plant, dict) or plant.keys() - {"return_fraction"} != keys:
            raise ValueError("Incomplete or unknown processing terms")
        name = plant["resource"]
        if (
            not isinstance(name, str)
            or name not in INDEX
            or name in names
            or type(plant["qualified"]) is not bool
        ):
            raise ValueError(
                "Use one shared facility per listed resource and specify qualification"
            )
        names.add(name)
        for k, lo, hi in (
            ("year", 2027, 2050),
            ("lead", 1, 24),
            ("life", 1, 100),
            ("yield_fraction", 0, 1),
            ("foreign_share", 0, 1),
            ("capital_bn", 1e-10, 1e6),
        ):
            check(plant[k], k, lo, hi, integer=k in ("year", "lead", "life"))
        for k in ("capacity", "supply_after_reserve", "imported", "local", "repair"):
            check(plant[k], k, 0, 1e12)
        check(plant.get("return_fraction", 0), "returned share", 0, 1)
        offers = plant["offers"]
        if not isinstance(offers, dict) or not offers or set(offers) - set(USES):
            raise ValueError("Use a construction, domestic use or finished export input offer")
        for v in offers.values():
            check(v, "comparable import price", 0.00001, 1e8)


class Suppliers:
    def __init__(self, plants):
        validate(plants)
        self.plants = plants
        self.stock = {}
        self.orders = []
        self.invoices = []
        self.lots = Counter()
        self.screen = Counter()
        self.use_lines = {channels(p["resource"])["use"] for p in plants if "use" in p["offers"]}

    def dispatch(self, year, month, requested, imported, spare):
        """Compete for a small explicit input order within each affected category.

        Only the open, unfilled part can be supplied here. Funded import
        substitution continues to clear against invoices at the year end.
        """
        if not self.use_lines:
            return 0
        if month == 1:
            self.lots.clear()
            self.screen.clear()
        delivered = 0
        for category in sorted(self.use_lines):
            i = DESIGN["householdTypes"].index(category)
            mixs = DESIGN["shares"]
            weight = (
                mix(mixs["household_start"][i], mixs["household_end"][i], (year - 2026) / N) / 100
            )
            # One percent is an illustrative line item within this category.
            order = requested * weight * 0.01
            cleared = imported * weight * 0.01
            gap = order - cleared
            self.screen[category] += gap / 1000
            bids = []
            for p in self.plants:
                name = p["resource"]
                start = self.stock.get(name)
                if (
                    "use" not in p["offers"]
                    or channels(name)["use"] != category
                    or not start
                    or not start <= year < start + p["life"]
                    or p["imported"]
                    or p["foreign_share"]
                ):
                    continue
                price = p["offers"]["use"] * p["yield_fraction"] * (1 - p.get("return_fraction", 0))
                cost = p["local"] + p["repair"]
                if price > cost:
                    bids.append((cost / price, name, price, p))
            supplies = []
            for _, name, price, p in sorted(bids):
                available = min(p["capacity"], p["supply_after_reserve"]) / 12
                paid = min(max(0, spare - delivered), max(0, gap), available * price / 1e6)
                if paid:
                    self.lots[name] += paid * 1e6 / price
                    supplies.append(name)
                    gap -= paid
                    delivered += paid
            self.orders.append(
                dict(
                    year=year,
                    month=month,
                    category=category,
                    suppliers=" | ".join(supplies),
                    requested_m=order,
                    imported_m=cleared,
                    delivered_m=order - cleared - gap,
                    unmet_m=gap,
                )
            )
        return delivered

    def serve(self, y, assets, flows, uses, months=()):
        limits = budgets(y, assets, flows, uses)
        catalogue = list(opportunities(limits))
        self.current = []
        bills = open_bills(months) if self.plants else {}
        remaining = {k: fsum(b for (channel, _), b in bills.items() if channel == k) / 1000
                     for k in USES} if bills else dict.fromkeys(USES, float("inf"))
        rows = []
        spent = saved = transfers = 0
        year = y["year"]
        for plant in self.plants:
            name = plant["resource"]
            by = channels(name)
            cost = plant["local"] + plant["imported"] + plant["repair"]
            # Returns consume plant time, material and repair costs. Only
            # accepted output replaces an import at the original unit price.
            rejected = plant.get("return_fraction", 0)
            prices = {k: plant["yield_fraction"] * price * (1 - rejected)
                      for k, price in plant["offers"].items()}
            lots = min(plant["capacity"], plant["supply_after_reserve"])
            # Domestic contracts get first call. Within that class, use the
            # higher delivered saving first. Rank fresh bids again every year.
            order = sorted(prices, key=lambda k: (k == "export", -prices[k]))
            active = self.stock.get(name)
            if active and year >= active + plant["life"]:
                del self.stock[name]
                active = None
            potential = 0
            available = lots
            for k in order:
                if prices[k] > cost:
                    market = min(limits[k, by[k]], remaining[k])
                    if k == "use" and not plant["imported"] and not plant["foreign_share"]:
                        market += self.screen[by[k]]
                    amount = min(available, market * 1e9 / prices[k])
                    potential += amount * (prices[k] - cost) / 1e9
                    available -= amount
            status = "available"
            pay = 0
            if not plant["qualified"] or lots <= 0 or not plant["yield_fraction"]:
                status = "unqualified supply"
            elif year < plant["year"]:
                status = "undiscovered"
            elif active is None:
                if year + plant["lead"] > 2050:
                    status = "outside horizon"
                elif potential * plant["life"] <= plant["capital_bn"]:
                    status = "insufficient operating saving"
                elif plant["capital_bn"] > y["tooling_bn"] - spent:
                    status = "unfunded"
                else:
                    pay = plant["capital_bn"]
                    spent += pay
                    active = self.stock[name] = year + plant["lead"]
            if active and year < active:
                status = "commissioning"
            row = dict(
                resource=name,
                status=status,
                opening_year=active,
                plant_paid_bn=pay,
                used_lots=self.lots[name],
                returned_lots=self.lots[name] * rejected,
                unmet_market_bn=self.screen[by["use"]] if "use" in prices else 0,
                filled_local_bn=self.lots[name] * prices.get("use", 0) / 1e9,
                blocked_order_lots=self.lots[name],
                avoided_bn=0,
                imported_bn=0,
                local_and_repair_bn=self.lots[name] * (plant["local"] + plant["repair"]) / 1e9,
                foreign_returns_bn=0,
                raw_exports_bn=0,
                asset_lots=0,
                use_lots=self.lots[name],
                export_lots=0,
            )
            if status == "available":
                for k in order:
                    key = (k, by[k])
                    if prices[k] <= cost:
                        continue
                    eligible = min(limits[key], remaining[k])
                    qty = min(lots - row["used_lots"], eligible * 1e9 / prices[k])
                    if qty <= 0:
                        continue
                    avoided = qty * prices[k] / 1e9
                    limits[key] = max(0, limits[key] - avoided)
                    imported = qty * plant["imported"] / 1e9
                    local = qty * (plant["local"] + plant["repair"]) / 1e9
                    remitted = max(0, avoided - imported - local) * plant["foreign_share"]
                    if bills:
                        # Allocate once, in proportion to the still-open
                        # invoice. The next bidder sees the residual only.
                        for (channel, month), bill in bills.items():
                            if channel != k or not bill:
                                continue
                            share = bill / (remaining[k] * 1000)
                            displaced = avoided * 1000 * share
                            bills[k, month] = max(0, bill - displaced)
                            self.current.append(dict(
                                year=year, month=month, resource=name, channel=k, buyer=by[k],
                                ordered_lots=qty * share, returned_lots=qty * rejected * share,
                                accepted_units=qty * (1 - rejected) * plant["yield_fraction"] * share,
                                unit_usd=plant["offers"][k], opening_bill_m=bill,
                                displaced_m=displaced, remaining_bill_m=bills[k, month],
                                imported_parts_m=imported * 1000 * share,
                                local_and_repair_m=local * 1000 * share,
                                remitted_m=remitted * 1000 * share,
                                saving_m=(avoided - imported) * 1000 * share,
                            ))
                        remaining[k] = max(0, remaining[k] - avoided)
                    row["returned_lots"] += qty * rejected
                    row[k + "_lots"] += qty
                    row["used_lots"] += qty
                    row["avoided_bn"] += avoided
                    row["imported_bn"] += imported
                    row["local_and_repair_bn"] += local
                    row["foreign_returns_bn"] += remitted
                    change = avoided - imported
                    transfers += remitted
                    saved += change
                    if k == "export":
                        flows[by[k]]["inputs_bn"] -= change
                        flows[by[k]]["net_bn"] += change
                        y["net_exports_bn"] += change
                        y["inputs_bn"] -= change
                    else:
                        y["capital_imports_bn" if k == "asset" else "use_imports_bn"] -= change
            rows.append(row)
        self.invoices.extend(self.current)
        # Keep delivered prices and orders constant this year. Released FX
        # enters the following year's balance. No new sale or dividend is booked.
        y.update(plant_paid_bn=spent, local_input_saving_bn=saved, foreign_returns_bn=transfers)
        y["annual_real_gdp_bn"] += saved
        y["imports_bn"] -= saved
        y["trade_bn"] += saved
        y["closing_fx_bn"] += saved - transfers
        return catalogue, rows
