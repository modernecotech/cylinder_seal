"""Industrial orders and a non-revolving foreign buyer credit.

Amounts are constant USD millions. A draw pays a delivered equipment invoice.
A construction cohort enters the domestic plant stock once, in its opening year.
"""

from collections import Counter
from math import fsum

from inputs.transition import require
from .catalogue import check


def validate(terms):
    if terms is None:
        return
    fields = {
        "start",
        "orders_bn",
        "import_share",
        "build_years",
        "line_bn",
        "rate",
        "term",
        "cover_months",
    }
    require(isinstance(terms, dict) and set(terms) == fields, "invalid industrial credit terms")
    check(terms["start"], "start", 2027, 2050, integer=True)
    orders = terms["orders_bn"]
    require(
        isinstance(orders, list) and 0 < len(orders) <= 2051 - terms["start"],
        "invalid industrial orders",
    )
    for v in orders:
        check(v, "industrial order")
    check(terms["import_share"], "import_share", 0, 1)
    require(0 < terms["import_share"] < 1, "need both machinery and local installation")
    check(terms["build_years"], "build_years", 1, integer=True)
    check(terms["term"], "term", 1, integer=True)
    check(terms["line_bn"], "line_bn")
    check(terms["cover_months"], "cover_months")
    check(terms["rate"], "rate")


class IndustrialCredit:
    def __init__(self, terms):
        self.terms = terms
        self.remaining = terms["line_bn"] * 1000
        self.debt = self.late_interest = self.late_principal = 0
        self.construction = Counter()
        self.draws = Counter()

    def service(self, year, funds, pay, r):
        """Service opening debt out of collected earnings. Carry any unpaid amounts."""
        term = self.terms["term"]
        due = fsum(
            v / (term * 12) for start, v in self.draws.items() if start <= year < start + term
        )
        accrued = self.debt * self.terms["rate"] / 12
        funds = max(0, funds)
        interest = min(accrued + self.late_interest, funds)
        principal = min(self.debt, due + self.late_principal, funds - interest)
        pay("foreign loan interest", "firms", "external", interest)
        pay("foreign loan principal", "firms", "external", principal)
        self.late_interest += accrued - interest
        self.late_principal += due - principal
        r.update(
            bridge_open_m=self.debt,
            bridge_interest_due_m=accrued,
            bridge_scheduled_m=due,
            bridge_interest_m=interest,
            bridge_principal_m=principal,
            bridge_interest_arrears_m=self.late_interest,
            bridge_principal_arrears_m=self.late_principal,
        )
        self.debt -= principal
        return interest + principal

    def request(self, year):
        index = year - self.terms["start"]
        orders = self.terms["orders_bn"]
        return orders[index] * 1000 / 12 if 0 <= index < len(orders) else 0

    def order(self, year, permitted, ordinary, renewal, kit, room, fx, cash, basket, pay, r):
        """Keep maintenance and the domestic part of existing work in the budget.

        Installation can take the place of discretionary local building. Release
        the associated imported kit before measuring the remaining FX gap.
        """
        t = self.terms
        request = self.request(year)
        share = t["import_share"]
        # Cover is a reason to use available credit earlier, never a ban
        # on spending reserves. Even without credit every dollar can be used.
        cover = basket * t["cover_months"]
        keep = min(ordinary, renewal)
        room, fx, cash = max(0, room), max(0, fx), max(0, cash)

        def quote(size):
            local = size * (1 - share)
            normal = max(0, min(ordinary, (room - local) / (1 - kit)))
            own = max(0, fx - normal * kit)
            draw = min(self.remaining, max(0, size * share - max(0, own - cover)))
            return normal, own, draw

        def feasible(size):
            normal, own, draw = quote(size)
            return size * share <= own + draw and normal + size - draw <= cash

        # Once local installation displaces other construction, cancel the
        # associated imported kit as well. Search only within physical space.
        amount = 0
        if permitted and request:
            maximum = min(request, max(0, room - keep * (1 - kit)) / (1 - share))
            if feasible(maximum):
                amount = maximum
            else:
                low, high = 0, maximum
                for _ in range(52):
                    mid = (low + high) / 2
                    if feasible(mid):
                        low = mid
                    else:
                        high = mid
                amount = low
        normal, own, draw = quote(amount)
        if amount < 1e-7:
            amount = draw = 0
            normal = ordinary
            own = max(0, fx - normal * kit)
        imported = amount * share
        pay("foreign equipment credit", "external", "firms", draw)
        pay("industrial order", "firms", "builders", amount)
        pay("industrial installation", "builders", "firms", amount - imported)
        pay("industrial machinery", "builders", "external", imported)
        opens = year + t["build_years"]
        self.construction[opens] += amount
        self.draws[opens] += draw
        self.remaining -= draw
        self.debt += draw
        r.update(
            industrial_requested_m=request,
            industrial_order_m=amount,
            industrial_imports_m=imported,
            industrial_deferred_m=request - amount,
            industrial_reallocated_m=ordinary - normal,
            industrial_available_m=own,
            industrial_cover_m=cover,
            bridge_draw_m=draw,
            bridge_debt_m=self.debt,
            bridge_unused_m=self.remaining,
        )
        return normal, amount, imported, draw


# Flows sum over months. Balance-sheet stocks use the last observation.
CREDIT_FLOWS = """industrial_requested industrial_order industrial_imports industrial_deferred
industrial_reallocated bridge_draw bridge_interest_due bridge_scheduled bridge_principal bridge_interest""".split()
CREDIT_STOCKS = (
    """bridge_debt bridge_unused bridge_interest_arrears bridge_principal_arrears""".split()
)
CREDIT_FIELDS = [k + "_m" for k in CREDIT_FLOWS + CREDIT_STOCKS] + [
    "bridge_open_m",
    "industrial_available_m",
    "industrial_cover_m",
]
HOME_FLOWS = """local_household local_public local_investment domestic_value net_export_fx
consumer_imports operating_imports service_imports net_financing essential_gap""".split()


def separate(y, months):
    """Split the paired accounts after final supplier substitutions settle."""
    for m in months:
        consumer = m["equipment_imports_m"] + m["household_imports_m"]
        local = m["private_use_m"] - consumer
        public = m["public_use_m"] - m["service_imports_m"]
        investment = m["investment_m"] - m["capital_imports_m"]
        earnings = m["exports_m"] - m["oil_cost_m"] - m["imported_inputs_m"] - m["fees_m"]
        m.update(
            consumer_imports_m=consumer,
            local_household_m=local,
            local_public_m=public,
            local_investment_m=investment,
            net_export_fx_m=earnings,
            domestic_value_m=local + public + investment - m["operating_imports_m"],
            net_financing_m=m.get("city_equity_m", 0)
            + m.get("bridge_draw_m", 0)
            - m.get("bridge_principal_m", 0)
            - m.get("bridge_interest_m", 0)
            - m.get("outward_purchase_m", 0),
        )
    if "personal_conversion_m" in months[0]:
        for key in ("personal_conversion", "worker_rights", "worker_bridge", "worker_payroll"):
            y[key + "_bn"] = fsum(m[key + "_m"] for m in months) / 1000
    for key in HOME_FLOWS + CREDIT_FLOWS:
        y[key + "_bn"] = fsum(m.get(key + "_m", 0) for m in months) / 1000
    for key in CREDIT_STOCKS:
        y[key + "_bn"] = months[-1].get(key + "_m", 0) / 1000
    y.update(
        opening_fx_bn=months[0]["opening_fx_m"] / 1000,
        minimum_fx_bn=min(m["reserves_m"] for m in months) / 1000,
        empty_fx_months=sum(m["reserves_m"] <= 1e-6 for m in months),
        net_reserves_bn=y["closing_fx_bn"] - y["bridge_debt_bn"] - y["bridge_interest_arrears_bn"],
    )


def statements(months, rate):
    """Reader exports of the settled entries. Conversion is for comparison only."""
    domestic, foreign = [], []
    for m in months:
        date = dict(year=m["year"], month=m["month"])
        domestic.append(
            date
            | {
                k + "_real_iqd_m": m[k + "_m"] * rate
                for k in (
                    "private_use",
                    "consumer_imports",
                    "local_household",
                    "public_use",
                    "service_imports",
                    "local_public",
                    "local_investment",
                    "operating_imports",
                    "domestic_value",
                )
            }
            | dict(
                issued_nominal_iqd_m=m.get("total_issue_m", m["issued_m"]) * rate,
                **({"interim_issue_iqd_m": m["interim_issue_m"] * rate} if "interim_issue_m" in m else {}),
                **({
                    "current_issue_iqd_m": m["current_issue_m"] * rate,
                    "claim_issue_iqd_m": m["claim_issue_m"] * rate,
                    "family_issue_iqd_m": m["family_issue_m"] * rate,
                    "family_retired_iqd_m": m["family_retired_m"] * rate,
                } if m["family_enabled"] else {}),
                retired_nominal_iqd_m=m["retired_m"] * rate,
                outstanding_nominal_iqd_m=m["issue_stock_m"] * rate,
            )
        )
        foreign.append(
            date
            | {
                k: v
                for k, v in m.items()
                if k.startswith(("source_", "partnership_", "outward_", "processor_", "personal_", "seller_", "export_payroll_"))
                or k in ("local_use_saving_m", "local_capital_saving_m", "local_export_saving_m")
                or k
                in (
                    "city_equity_m",
                    "city_returns_m",
                    "city_exports_m",
                    "city_build_imports_m",
                    "city_service_imports_m",
                )
            }
            | dict(other_exports_m=m["exports_m"] - m["crude_m"])
            | {
                k: m.get(k, 0)
                for k in [
                    "opening_fx_m",
                    "crude_m",
                    "oil_cost_m",
                    "imported_inputs_m",
                    "fees_m",
                    "net_export_fx_m",
                    "consumer_imports_m",
                    "service_imports_m",
                    "operating_imports_m",
                    "capital_imports_m",
                    "foreign_returns_m",
                    "net_financing_m",
                    "reserves_m",
                    "denied_m",
                    "essential_gap_m",
                    *CREDIT_FIELDS,
                ]
            }
        )
    return dict(domestic_account=domestic, foreign_account=foreign)
