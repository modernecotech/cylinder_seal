"""Seasonal venture orders. One row per team per December, all prices in 2024 USD.

The order book uses expected numbers of customers. It spends retained producer
cash and available plant after household orders. Only the ledger boundary uses
millions. A customer's licence and optional products have separate prices.
"""

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path

from .catalogue import ATLAS, FORMATS, N, OPEN, PRODUCTS, check, read

ROUTES = {r["key"]: r for r in read("ventures")}


@dataclass(frozen=True)
class Product:
    route: str
    name: str
    development: int
    take: float
    price: int
    cost: int


@dataclass(frozen=True)
class Pilot:
    name: str
    customer: str
    market: str
    price: int
    cost: int
    products: tuple[Product, Product]


PILOTS = {
    "palm": Pilot(
        "Date range",
        "Retailer",
        "Branded packaged food",
        4200,
        1900,
        (
            Product("vision", "Inspection cell design", 60000, 0.25, 2400, 900),
            Product("kitchen", "Kitchen franchise", 90000, 0.2, 3600, 850),
        ),
    ),
    "river": Pilot(
        "River Lines season",
        "Club",
        "International sport & live events",
        3000,
        700,
        (
            Product("wear", "Team kits", 45000, 0.40, 1800, 850),
            Product("play", "League app", 75000, 0.55, 900, 200),
        ),
    ),
    "ur": Pilot(
        "Living city exhibition",
        "Museum",
        "Higher education & learning",
        3600,
        1200,
        (
            Product("play", "Interactive lessons", 50000, 0.50, 1200, 300),
            Product("stage", "Touring performance rights", 80000, 0.25, 3000, 900),
        ),
    ),
}


@dataclass(frozen=True)
class Terms:
    teams: tuple = tuple(PILOTS)
    leads: int = 180
    wins: float = 16
    renew: float = 75
    abroad: float = 15
    save: float = 50
    returns: float = 0
    overlap: float = 0
    slots: int = 2
    trial_budget: int = 200000
    close_after: dict = field(default_factory=dict)
    research: bool = True
    public_only: bool = False
    reuse: bool = True

    def __post_init__(self):
        if (
            not isinstance(self.teams, (list, tuple))
            or not self.teams
            or any(type(k) is not str or k not in PILOTS for k in self.teams)
            or len(set(self.teams)) != len(self.teams)
        ):
            raise ValueError("Choose distinct pilot teams")
        if not isinstance(self.close_after, dict) or self.close_after.keys() - set(self.teams):
            raise ValueError("Unknown pilot to close")
        for year in self.close_after.values():
            check(year, "last trading season", 2027, 2050, integer=True)
        for k in ("save", "renew", "returns", "overlap"):
            check(getattr(self, k), k, 0, 100)
        check(self.wins, "wins", 0, 50)
        check(self.abroad, "abroad", 0, 60)
        check(self.leads, "leads", 0, 600, integer=True)
        check(self.slots, "slots", 0, 100, integer=True)
        check(self.trial_budget, "trial budget", 0, 1e9, integer=True)
        if any(type(x) is not bool for x in (self.public_only, self.reuse, self.research)):
            raise ValueError("Expected boolean venture switches")


@dataclass
class Team:
    status: str = "waiting"
    customers: float = 0
    reserve: float = 0
    stage: int = 0
    evidence: dict = field(default_factory=dict)


class Portfolio:
    def __init__(self, terms):
        if not isinstance(terms, dict) or terms.keys() - Terms.__dataclass_fields__.keys():
            raise ValueError("Unknown venture terms")
        self.rule = Terms(**terms)
        self.teams = {k: Team() for k in self.rule.teams}
        self.records = []
        self.creators = 0
        self.tools = 0
        self.last_study = {}

    def observe(self, activities, tools):
        # Evidence comes from a completed domestic season. These payments
        # were posted in the household and public accounts at the time.
        for key, team in self.teams.items():
            team.evidence = activities[ROUTES[key]["formats"][0]]
        self.tools = tools

    def pay_creators(self, pay):
        amount = self.creators
        if amount:
            pay("creator income", "creator payable", "households", amount)
            self.creators = 0
        return amount

    def season(self, year, pay, room, funds, fx, parents, collection, levy, quality, strict):
        """Clear a season against available USD-equivalent plant and opening liquidity."""
        c = self.rule
        slots, budget = c.slots, c.trial_budget

        # Charge the same prototyping bench for each trial or new design.
        # Incumbents can serve existing customers without a new design slot.
        # Untried entrants first, then the largest paid repeat customer base.
        def priority(k):
            team = self.teams[k]
            return (
                team.status != "waiting",
                -team.customers,
                -team.evidence.get("households_bn", 0),
                k,
            )

        saving = min(0.2, 0.1 * max(0, quality) + 0.1 * min(1, self.tools))
        for key in sorted(self.teams, key=priority):
            team, pilot = self.teams[key], PILOTS[key]
            evidence = team.evidence
            uses = evidence.get("resident_uses_m", 0) * 1e6
            household = evidence.get("households_bn", 0) * 1e9
            row = dict(
                year=year,
                month=12,
                team=key,
                activity=ROUTES[key]["formats"][0],
                market=pilot.market,
                customer=pilot.customer,
                offer=pilot.name,
                prior_uses=uses,
                prior_household_usd=household,
                prior_public_usd=evidence.get("public_bn", 0) * 1e9,
                opening_usd=team.reserve,
                opening_customers=team.customers,
                products=team.stage,
                status=team.status,
                reason="",
                research_usd=0,
                research_from="",
                research_route="",
                next_product="",
                next_route="",
                leads=0,
                won=0,
                renewed=0,
                returned=0,
                paid=0,
                first_units=0,
                second_units=0,
                base_usd=0,
                first_usd=0,
                second_usd=0,
                invoice_usd=0,
                lost_usd=0,
                received_usd=0,
                displaced_usd=0,
                exports_usd=0,
                foreign_usd=0,
                marketing_usd=0,
                maintenance_usd=0,
                production_usd=0,
                efficiency_usd=0,
                trial_usd=0,
                loss_funding_usd=0,
                profit_usd=0,
                tax_usd=0,
                creator_usd=0,
                released_usd=0,
                development_usd=0,
                reuse_usd=0,
                closing_usd=team.reserve,
            )
            self.records.append(row)
            if year > c.close_after.get(key, 2050):
                row["status"] = team.status = "closed"
                row["reason"] = "Original distribution contract ended"
                team.customers = 0
                continue
            if team.status in ("failed", "public"):
                team.customers = 0.0
                continue
            launch = team.status == "waiting"
            trial = 100000 if launch else 0
            if not uses or not household:
                row["reason"] = "Waiting for domestic use"
            elif launch and (not slots or budget < trial):
                row["reason"] = "Trial queue"
            elif strict and c.abroad and not c.public_only:
                row["reason"] = "Foreign services restricted"
            if row["reason"]:
                team.customers = 0
                continue

            # One prospect per 500 local visits to a paid activity, capped
            # by the outreach team's budget. Offers are optional and unbundled.
            leads = 0 if c.public_only else min(c.leads, uses / 500)
            renewed = team.customers * c.renew / 100
            won = min(400 - renewed, leads * c.wins / 100)
            orders = won + renewed
            returned = orders * (c.returns / 100)
            accepted = orders - returned
            a, b = pilot.products
            first = accepted * a.take if team.stage >= 1 else 0
            second = accepted * b.take if team.stage >= 2 else 0
            base = accepted * pilot.price
            invoice = base + first * a.price + second * b.price
            received = invoice * collection
            # Parent receipts already in the national ledger are transferred
            # by the incumbent. Their sunk input and selling costs remain.
            displaced = min(parents[pilot.market], received * (c.overlap / 100))
            exports = received - displaced
            foreign = invoice * c.abroad / 100
            marketing = leads * 100
            maintenance = 0 if c.public_only else 18000
            production = orders * pilot.cost + first * a.cost + second * b.cost
            efficiency = production * saving
            production -= efficiency
            running = production + marketing + maintenance
            profit = received - foreign - running
            loss = max(0, -profit - team.reserve)
            # Require cash for losses before signing. Only the first season
            # is underwritten. Later uncovered losses close the venture.
            if not launch and loss > 0:
                team.status = row["status"] = "failed"
                row["reason"] = "Operating bid unfunded"
            elif funds < trial + loss + displaced:
                row["reason"] = "Producer finance unavailable"
            elif room < trial + running:
                row["reason"] = "Insufficient plant"
            elif fx < foreign:
                row["reason"] = "Foreign inputs unavailable"
            if row["reason"]:
                team.customers = 0
                continue

            slots -= int(launch)
            budget -= trial
            funds -= trial + loss + displaced
            room -= trial + running
            fx -= foreign
            parents[pilot.market] -= displaced
            tax = levy * max(0, profit - displaced)
            surplus = max(0, profit - tax)
            saved = min(surplus, surplus * c.save / 100)
            creator = (surplus - saved) * 0.25
            released = surplus - saved - creator
            team.reserve += saved + min(profit, 0) + loss
            team.customers = accepted * collection
            team.status = "public" if c.public_only else "failed" if loss else "trading"

            # A paid repeat customer validates reuse of the specific design
            # and channel. Commission at most one new product for next year.
            development = 0
            if (
                team.stage < 2
                and year < OPEN.year + N
                and team.status == "trading"
                and renewed * collection * (1 - c.returns / 100) > 0
            ):
                product = pilot.products[team.stage]
                discount = product.development * 0.2 if c.reuse else 0
                cost = product.development * 1.2 - discount
                if team.reserve >= cost:
                    if slots and room >= cost:
                        slots -= 1
                        room -= cost
                        development = cost
                        team.reserve -= cost
                        team.stage += 1
                        row.update(
                            next_product=product.name, next_route=product.route, reuse_usd=discount
                        )
                    else:
                        row["reason"] = "Development queue"

            account = "venture " + key

            def post(label, source, target, amount):
                if amount:
                    pay(key + " " + label, source, target, amount / 1e6)

            post("trial finance", "firms", account, trial + loss)
            post("domestic trial", account, "shared facilities", trial)
            post("sales", "external", account, exports)
            post("existing invoice", "firms", account, displaced)
            post("foreign costs", account, "external", foreign)
            post("operations", account, "shared facilities", running)
            post("tax", account, "tax payable", tax)
            post("creator share", account, "creator payable", creator)
            post("producer return", account, "firms", released)
            post("development", account, "shared facilities", development)
            self.creators += creator / 1e6
            row.update(
                status=team.status,
                leads=leads,
                won=won,
                renewed=renewed,
                returned=returned,
                paid=team.customers,
                first_units=first,
                second_units=second,
                base_usd=base,
                first_usd=first * a.price,
                second_usd=second * b.price,
                invoice_usd=invoice,
                lost_usd=invoice - received,
                received_usd=received,
                displaced_usd=displaced,
                exports_usd=exports,
                foreign_usd=foreign,
                marketing_usd=marketing,
                maintenance_usd=maintenance,
                production_usd=production,
                efficiency_usd=efficiency,
                trial_usd=trial,
                loss_funding_usd=loss,
                profit_usd=profit,
                tax_usd=tax,
                creator_usd=creator,
                released_usd=released,
                development_usd=development,
                closing_usd=team.reserve,
            )

        rows = self.records[-len(self.teams) :]
        if c.research:
            self.research(rows, slots, room, pay)
        return rows

    def research(self, rows, slots, room, pay):
        """Offer spare benches to connected teams. No sales credit for research.

        One new open commission per sponsor and destination per season.
        Rotate across the least recently funded proposals. Every candidate
        needs a paying sponsor with both follow-on products in service.
        """
        cost = 100000
        bids = []
        for r in rows:
            if not (
                r["second_units"] and r["paid"] and r["profit_usd"] > 0 and r["closing_usd"] >= cost
            ):
                continue
            for product in PILOTS[r["team"]].products:
                for dest in ROUTES[product.route]["links"]:
                    if dest not in PILOTS:
                        bids.append(
                            (
                                self.last_study.get(dest, 0),
                                -r["closing_usd"],
                                r["team"],
                                product.route,
                                dest,
                            )
                        )
        recipients = set()
        sponsors = {r["team"]: r for r in rows}
        for _, _, key, source, dest in sorted(bids):
            if not slots or room < cost:
                break
            r = sponsors[key]
            if r["research_usd"] or dest in recipients:
                continue
            pay(key + " open study " + dest, "venture " + key, "shared facilities", cost / 1e6)
            self.teams[key].reserve -= cost
            r.update(
                research_usd=cost,
                research_from=source,
                research_route=dest,
                closing_usd=self.teams[key].reserve,
            )
            slots -= 1
            room -= cost
            recipients.add(dest)
            self.last_study[dest] = r["year"]


def render(folder, results):
    """Resolve named catalogue references against the same inputs as the model."""
    routes = []
    for item in ROUTES.values():
        route = item.copy()
        for key, rows, column in (
            ("resources", ATLAS, "resource"),
            ("parents", PRODUCTS, "name"),
            ("formats", FORMATS, "name"),
        ):
            names = [x[column] for x in rows]
            route[key] = [names.index(name) + 1 for name in item[key]]
        routes.append(route)

    payload = dict(
        pilots={k: asdict(p) for k, p in PILOTS.items()},
        routes=routes,
        materials=ATLAS,
        existing=FORMATS,
        markets=[x["name"] for x in PRODUCTS],
        results=results,
    )
    template = Path(__file__).with_name("create.html").read_text(encoding="utf-8")
    data = json.dumps(payload, allow_nan=False, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    (folder / "create.html").write_text(template.replace("__VENTURES__", data), encoding="utf-8")
