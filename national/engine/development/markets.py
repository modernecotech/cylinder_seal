"""Contestable orders in physical units. Unserved buyers go to other suppliers."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Orders:
    price: float
    domestic: float
    foreign: float
    rival: float

    @property
    def demand(self):
        return self.domestic + self.foreign

    def sell(self, supply):
        volume = min(supply, self.demand)
        abroad = volume * self.foreign / self.demand if self.demand else 0
        return {
            "price": self.price,
            "orders": self.demand,
            "units": volume,
            "domestic": (volume - abroad) * self.price / 1e6,
            "exports": abroad * self.price / 1e6,
            "sales": volume * self.price / 1e6,
            "other_suppliers": self.rival + self.demand - volume,
        }


def quote(line, variable, access, income, market, age):
    # Pass on half of the change in unit cost. The rival keeps its benchmark price.
    benchmark = line["price"]
    price = benchmark + 0.5 * (variable - line["normal_cost"])
    if "contracts" in line:
        return Orders(benchmark, line["contracts"], 0, 0)
    ratio = benchmark / price
    pool = line["buyers"] * 1.012**age * market
    share = min(1, 0.65 * ratio**1.4 * access)
    local = pool * (1 - line["foreign"]) * income**0.7
    if "elasticity" in line:
        local *= ratio ** line["elasticity"]
    foreign = pool * line["foreign"] * access
    domestic = local * share
    if "software_m" in line:
        domestic += line["software_m"] * 1e6 / price
    return Orders(price, domestic, foreign * share, (local + foreign) * (1 - share))
