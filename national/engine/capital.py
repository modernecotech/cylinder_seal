"""Workshop capital on top of the ordinary public programme. Constant model USD millions."""

from math import fsum

from engine.profiles import SHOP
from inputs.transition import check_operator, require

TOL = 1e-6


class Enterprise:
    """Borrowers start with a finite owner commitment, no debt and no accumulated profits."""

    def __init__(self, rule):
        self.r = rule
        self.equity = rule["equity_m"]
        self.held = rule["held_fx_m"]
        self.working = 0
        self.cash = self.earmarked = self.overdue = self.experience = 0
        self.reliability = 0.75
        self.income = 1
        self.loans = []
        self.premium = 0
        self.draw = {}
        self.price = self.productivity = self.wage = 1

    def quote(
        self, state, case, item, installed, price, net, available_credit, tax_rate
    ):
        """Offer only when prior demand, delivery and cash support another vintage."""
        r = self.r
        self.draw = {}
        self.premium = r["risk_premium"] if state["arrears"] > TOL else 0
        self.productivity = 1 + r["learning"] * min(
            1, self.experience / item["market_m"]
        )
        self.productivity *= max(
            0, 1 + r["reliability_gain"] * (self.reliability - 0.75)
        )
        demand = r["demand"] * max(0, 1 + r["income_response"] * (self.income - 1))
        room = max(0, item["market_m"] * demand - installed * self.productivity)
        self.price = 1 + r["price_response"] * min(1, room / item["market_m"])
        self.sales_capacity = item["market_m"] * demand / self.price
        room = max(0, self.sales_capacity - installed * self.productivity)
        self.wage = 1 + r["wage_response"] * min(1, installed / item["market_m"])
        rate = sum(
            r[k + "_share"] * (r[k + "_rate"] + self.premium)
            for k in ("bank", "foreign")
        )
        margin = net + item["fee_share"] * case["performance"] * (
            self.productivity * self.price - 1
        )
        margin -= (self.wage - 1) * item["service_jobs_m"] * self.base_wage / 1e6
        margin -= max(0, margin) * tax_rate
        margin -= price * (1 / item["life_y"] + rate)
        trial = r["workshops_m"]
        experience = state["performance"].get(SHOP, 1) if installed else 1
        potential = trial * min(1, max(0, experience))
        # A willing sponsor can hold back liquid capital for debt before expanding.
        self.protected = 0
        if r["callable_equity"] or r["debt_first"]:
            for x in self.loans:
                rate = (1 if x["source"] == "bank" else 1 + r["depreciation"]) / (
                    1 + r["inflation"]
                )
                self.protected += rate * (
                    x["balance"] * x["rate"]
                    + min(x["balance"], x["instalment"] + x["missed"])
                )
        limits = {
            "customer demand": room * price / max(TOL, self.productivity),
            "entry": potential,
        }
        if margin <= 0:
            limits["negative workshop margin"] = 0
        if self.overdue > TOL:
            limits["unpaid project debt"] = 0
        if self.frozen:
            limits["selected procurement hold"] = 0
        sponsor = max(0, 1 - fsum((r["bank_share"], r["foreign_share"])))
        # Equity cannot pay existing debt unless the sponsor has agreed to a call.
        self.reserved_cash = (
            min(self.cash, self.protected) if not r["callable_equity"] else 0
        )
        if sponsor > 0:
            protected = self.protected if r["callable_equity"] else self.reserved_cash
            limits["owner funds"] = (
                max(0, self.cash + self.equity - protected) + self.earmarked
            ) / sponsor
        self.credit_bound = False
        self.capacity = {}
        for source in ("bank", "foreign"):
            share = r[source + "_share"]
            debt = sum(x["balance"] for x in self.loans if x["source"] == source)
            self.capacity[source] = max(0, r[source + "_line_m"] - debt)
            if source == "bank":
                self.credit_bound = available_credit < min(
                    self.capacity[source], state["bank_cash"]
                )
                self.capacity[source] = min(self.capacity[source], available_credit)
            if share:
                limits[source + " project funds"] = self.capacity[source] / share
        self.reason = min(limits, key=limits.get)
        self.proposed = trial
        self.margin = margin
        return min(limits.values())

    def allocate(self, amount, held=0):
        """Use yesterday's earmark and profits before calling on committed owners."""
        r = self.r
        self.draw = {k: amount * r[k + "_share"] for k in ("bank", "foreign")}
        needed = max(0, amount - fsum(self.draw.values()))
        require(held <= min(needed, self.held) + TOL, "unavailable project currency")
        needed = max(0, needed - held)
        self.equity = max(0, self.equity - held)
        for key in ("earmarked", "cash", "equity"):
            reserved = self.reserved_cash if key == "cash" else 0
            use = min(needed, getattr(self, key) - reserved)
            self.draw[key] = use
            setattr(self, key, max(0, getattr(self, key) - use))
            needed -= use
        self.draw["equity"] += held
        require(
            needed < TOL and abs(sum(self.draw.values()) - amount) < TOL,
            "unfunded investment",
        )

    def settle(self, d, sectors, flows, plan, state, worker_share=None):
        """Old debt first. New loans start repayment next year. Overdue principal stays on book."""
        r = self.r
        s = sectors.get(SHOP, {})
        profit = s.get("retained_profit", 0)
        available = profit + self.cash
        opening_cash = self.cash + self.draw.get("cash", 0)
        previously_due = self.overdue
        self.overdue = 0
        cure = 0
        out = {}
        for k in ("bank", "foreign"):
            loans = [x for x in self.loans if x["source"] == k]
            factor = (1 if k == "bank" else 1 + r["depreciation"]) / (
                1 + r["inflation"]
            )
            opening = fsum(x["balance"] for x in loans)
            due = paid = interest = cost = 0
            for x in loans:
                x["balance"] *= factor
                x["instalment"] *= factor
                x["missed"] *= factor
                running = x["balance"] * x["rate"]
                cost += running
                if r["callable_equity"]:
                    need = running + min(x["balance"], x["instalment"] + x["missed"])
                    amount = min(self.equity, max(0, need - available))
                    self.equity -= amount
                    available += amount
                    cure += amount
                charge = min(available, running)
                available -= charge
                interest += charge
                instalment = min(x["balance"], x["instalment"] + x["missed"])
                due += instalment
                pay = min(available, instalment)
                available -= pay
                paid += pay
                x["missed"] = instalment - pay
                x["balance"] += running - charge - pay
                # Unpaid interest is capitalised, added to the next instalment and blocks entry.
                x["missed"] += running - charge
                self.overdue += x["missed"]
            issue = self.draw.get(k, 0)
            if issue:
                self.loans.append(
                    {
                        "source": k,
                        "balance": issue,
                        "instalment": issue / r["years_to_repay"],
                        "rate": r[k + "_rate"] + self.premium,
                        "missed": 0,
                    }
                )
            closing = fsum(x["balance"] for x in self.loans if x["source"] == k)
            movement = opening * (factor - 1) + cost - interest
            require(
                abs(opening + movement + issue - paid - closing) < TOL, "loan stock"
            )
            out.update(
                {
                    k + "_" + label + "_m": v
                    for label, v in {
                        "opening": opening,
                        "new": issue,
                        "revaluation": opening * (factor - 1),
                        "interest_due": cost,
                        "interest": interest,
                        "due": due,
                        "paid": paid,
                        "closing": closing,
                    }.items()
                }
            )
        self.loans = [x for x in self.loans if x["balance"] > 1e-10]
        # Current cash after operating costs, tax, renewal, reserves, debt and
        # reinvestment. No distribution of old savings or sponsor contributions.
        payout = 0
        if worker_share is not None:
            service = fsum(
                out[k + "_" + j + "_m"]
                for k in ("bank", "foreign")
                for j in ("paid", "interest")
            )
            eligible = min(available, max(0, profit - service - s.get("reinvest", 0)))
            if (
                self.overdue
                + cure
                + s.get("unprovided", 0)
                + s.get("contract", 0)
                + s.get("draw", 0)
            ) > 1e-7:
                eligible = 0
            payout = eligible * worker_share
            available -= payout
            if payout:
                for account in (s, flows):
                    account["worker"] += payout
                    account["retained_profit"] -= payout
                check_operator(s)
            out.update(worker_distribution_m=payout, distributable_m=eligible)
        self.cash = available if r["retain"] else 0
        self.experience += s.get("delivered", 0) / d.industries[SHOP]["units_m"]
        tax = flows["tax"] * r["tax_recycle"]
        prior = self.earmarked + self.draw.get("earmarked", 0)
        self.earmarked += tax
        out.update(
            customer_purchases_m=s.get("fee", 0),
            operating_cost_m=s.get("cash_cost", 0),
            operating_reserve_draw_m=s.get("draw", 0),
            reserve_deposit_m=s.get("reserve", 0),
            renewal_deposit_m=s.get("renewal_deposit", 0),
            renewal_spent_m=s.get("renewal_paid", 0),
            equity_cure_m=cure,
            equity_m=self.draw.get("equity", 0),
            remaining_equity_m=self.equity,
            prior_cash_m=opening_cash,
            retained_used_m=self.draw.get("cash", 0),
            prior_tax_m=prior,
            earmark_used_m=self.draw.get("earmarked", 0),
            tax_saved_m=tax,
            closing_tax_m=self.earmarked,
            closing_cash_m=self.cash,
            profit_m=profit,
            owner_distribution_m=available - self.cash,
            opening_overdue_m=previously_due,
            overdue_m=self.overdue,
            expansion_m=plan["enterprise"],
            orders=s.get("delivered", 0),
            sales_m=s.get("fee", 0),
            productivity=self.productivity,
            wage_factor=self.wage,
            price_factor=self.price,
            workshop_tax_m=s.get("tax", 0),
            activity=s.get("activity", 0),
            markup=self.premium,
            service_jobs=s.get("jobs", 0),
            workshop_power_gwh=s.get("process", 0),
            workshop_water_mm3=s.get("wash", 0),
        )
        # Dedicated currency is a subset of the owner's commitment. Any
        # balance converted for local spending or debt service also leaves it.
        out["held_open_m"] = self.held
        out["held_used_m"] = plan["held_used"]
        self.held = max(0, min(self.held - plan["held_used"], self.equity))
        out["held_converted_m"] = max(
            0, out["held_open_m"] - self.held - plan["held_used"]
        )
        out["held_close_m"] = self.held
        self.draw = {}
        out.update(
            working_open_m=self.working,
            working_tied_m=plan["working_tied"],
            working_returned_m=plan["working_returned"],
        )
        self.working += plan["working_tied"] - plan["working_returned"]
        out["working_close_m"] = self.working
        require(
            -TOL <= self.working <= (r["working_cash_m"] or 0) + TOL,
            "working funds exceeded",
        )
        require(
            abs(
                out["customer_purchases_m"]
                + out["operating_reserve_draw_m"]
                - sum(
                    out[k]
                    for k in (
                        "profit_m",
                        "operating_cost_m",
                        "workshop_tax_m",
                        "renewal_deposit_m",
                        "reserve_deposit_m",
                    )
                )
            )
            < TOL,
            "workshop operating cash",
        )
        plan["facility"] = out
        require(
            abs(
                out["expansion_m"]
                - sum(
                    out[k]
                    for k in (
                        "equity_m",
                        "retained_used_m",
                        "earmark_used_m",
                        "bank_new_m",
                        "foreign_new_m",
                    )
                )
            )
            < TOL,
            "sources and uses",
        )
        require(
            abs(
                opening_cash
                + cure
                + out["profit_m"]
                - out["retained_used_m"]
                - available
                - payout
                - sum(
                    out[k + "_" + j + "_m"]
                    for k in ("bank", "foreign")
                    for j in ("paid", "interest")
                )
            )
            < TOL,
            "profit uses",
        )
        return out


def payments(book, pay):
    """Twelve equal instalments. Dedicated balances reconcile in the annual funding table."""

    def post(key, label, payer, payee):
        pay(label, payer, payee, book[key + "_m"] / 12)

    post(
        "working_returned",
        "release working cash",
        "inventory capital",
        "owner working account",
    )
    post(
        "working_tied",
        "tie up working cash",
        "owner working account",
        "inventory capital",
    )
    post("equity_cure", "owner debt support", "committed owners", "workshop")
    post("equity", "owner subscription", "committed owners", "workshop")
    post("tax_saved", "earmark collected tax", "central", "development account")
    post(
        "earmark_used", "prior revenue contribution", "development account", "workshop"
    )
    post("profit", "retained operating cash", "firms", "workshop")
    if "worker_distribution_m" in book:
        post(
            "worker_distribution",
            "workshop employee distribution",
            "workshop",
            "households",
        )
    post("owner_distribution", "owner withdrawal", "workshop", "committed owners")
    post("expansion", "enterprise investment", "workshop", "firms")
    for k, party in (("bank", "banks"), ("foreign", "external")):
        post(k + "_new", k + " term loan", party, "workshop")
        post(k + "_paid", k + " amortisation", "workshop", party)
        post(
            k + "_interest",
            k + " term interest",
            "workshop",
            "lender income" if k == "bank" else party,
        )
    return (
        book["foreign_new_m"]
        + book["held_used_m"]
        + book["held_converted_m"]
        - book["foreign_paid_m"]
        - book["foreign_interest_m"]
    ) / 12
