"""Secondary trades between the founding investors and a resident or employee trust.

Current owners receive this year's distribution and bear this year's impairment.
The price buys a fraction of the entire remaining portfolio and its task licence.
The seller receives liquid savings. No money from the sale enters the firms.
"""

from math import fsum, isclose

from inputs.transition import require


class Acquisition:
    def __init__(self, settings, policy):
        self.route = settings.get("route")
        self.p = p = policy["transfer"]
        self.share = int(settings["owner"] == "citizen")
        self.paid = 0
        self.received = 0
        self.losses = 0
        require(
            self.route in (None, "levy", "public", "employees", "contract"), "unknown owner route"
        )
        require(
            not self.route or settings["owner"] == "private", "purchases require private founders"
        )
        require(
            all(
                0 <= p[k] <= 1
                for k in ("annual_max", "target", "payroll", "levy", "seed_share", "contract_share")
            )
            and min(p[k] for k in ("ask", "premium", "public_m", "income_years", "min_yield")) >= 0,
            "invalid ownership terms",
        )
        require(
            type(p["contract_years"]) is int
            and p["contract_years"] >= 1
            and 0 < p["contract_share"] <= 1
            and p["seed_share"] > 0,
            "invalid participation terms",
        )

    def participants(self, d):
        cohorts = list(d.p["cohorts"].values())[:3]
        weights = [r[0] * (r[3] if self.route == "employees" else 1) for r in cohorts]
        self.members = [w / fsum(weights) for w in weights]

    def weights(self, share):
        return [share * w + (1 - share if i == 2 else 0) for i, w in enumerate(self.members)]

    def settle(self, rows, work, totals, age, case, state):
        p, route, opening = self.p, self.route, self.share
        equity = fsum(r["equity"] for r in rows)
        distribution = totals["dividend"] + work["task_return"]
        loss = fsum(fsum(r["losses"]) for r in rows)
        task_assets = work["task_book"] + work["task_reserve"]
        book_price = (equity + task_assets) * (1 + p["premium"])
        price = book_price + p["income_years"] * work["task_return"]
        offer = public = employee = levy = seed = fraction = 0
        task_share = opening
        if route == "contract":
            # Cash at inception for a finite share of realised returns alone.
            seed = work["seed"] * p["seed_share"]
            if 1 <= age <= p["contract_years"]:
                task_share = p["contract_share"]
        elif route:
            if route == "employees":
                offer = totals["wages"] * p["payroll"]
            elif route == "levy":
                offer = (1 - opening) * distribution * p["levy"]
            elif not state["arrears"] and case["oil"] >= 1:
                offer = p["public_m"]
            # Founders require a premium. Buyers require a cash yield on the offer
            # and pause in years with equipment write-downs. No borrowing by the trust.
            if (
                age
                and price > 0
                and equity > 0
                and distribution > 0
                and distribution >= p["min_yield"] * price
                and p["premium"] >= p["ask"]
                and not any(r["impairment"] for r in rows)
            ):
                fraction = max(0, min(p["annual_max"], p["target"] - opening, offer / price))
                self.share += fraction
                if route == "employees":
                    employee = fraction * price
                else:
                    public = fraction * price
                    if route == "levy":
                        levy = public
        cost = public + employee
        paid = opening * totals["dividend"] + task_share * work["task_return"]
        self.received += paid
        self.paid += cost + seed
        self.losses += opening * loss
        if route:
            # Dividends and losses still use opening weights. Only closing title moves.
            closing = self.weights(self.share)
            for row in rows:
                row["claims"] = [w * row["equity"] for w in closing]
        require(
            isclose(cost, fraction * price, abs_tol=1e-7)
            and levy <= (1 - opening) * distribution + 1e-7
            and 0 <= self.share <= 1,
            "unfunded transfer",
        )
        return {
            "share_open": opening,
            "bought_share": fraction,
            "trust_share": self.share,
            "bid_budget": offer,
            "full_price": price if route and route != "contract" else 0,
            "purchase": cost,
            "public_buy": public,
            "employee_buy": employee,
            "levy": levy,
            "resident_seed": seed,
            "trust_equity": equity * self.share,
            "trust_task_assets": task_assets * self.share,
            "trust_loss": opening * loss,
            "licence_share": task_share,
            "trust_payout": paid,
            "cumulative_paid": self.paid,
            "cumulative_payout": self.received,
            "cumulative_loss": self.losses,
        }
