"""Constant output. Retiring principal, new subscriptions and distributions are distinct."""

from math import isclose

from .. import DESIGN, coverage


def production(response, automation, competition, p):
    rule = p["responses"][response]
    if not 0 <= automation <= 1 or not 0 <= competition <= 1:
        raise ValueError("Automation and margin compression must be fractions")
    if (
        min(rule[k] for k in ("shorter", "reassign", "discount", "share")) < 0
        or max(rule["shorter"] + rule["reassign"], rule["share"], rule["discount"]) > 1
    ):
        raise ValueError("Cannot allocate more than the released time or surplus")
    hours = p["workers"] * p["annual_hours"]
    released = automation * hours
    shorter = released * rule["shorter"]
    redeployed = released * rule["reassign"]
    lost = max(0, released - shorter - redeployed)
    original_pay = p["workers"] * p["wage_usd"]
    saved = original_pay * lost / hours
    payroll = original_pay - saved
    renewal = p["plant_usd"] * p["replacement"]
    base_sales = p["bundles"] * p["base_price_usd"]
    running = p["inputs_usd"] + automation * p["automation_cost_usd"]
    costs = payroll + running + renewal
    # Never promise a price cut or bonus against a gross saving already spent on equipment.
    gain = max(0, saved - automation * p["automation_cost_usd"])
    discount = rule["discount"] * gain
    margin = base_sales - discount - costs
    if margin < 0:
        raise ValueError("Revenue cannot cover the assumed costs and plant renewal")
    profit = margin * (1 - competition)
    bonus = min(profit, (gain - discount) * (1 - competition) * rule["share"])
    price = (costs + profit) / p["bundles"]
    return dict(
        required_h=hours - released,
        shorter_h=shorter,
        redeployed_h=redeployed,
        lost_h=lost,
        payroll=payroll,
        inputs=running,
        renewal=renewal,
        profit=profit,
        price=price,
        bonus=bonus,
        sales=price * p["bundles"],
    )


def transition(
    institution, response, automation, budget, competition=0, floor=0, p=DESIGN["economy"]
):
    """Twenty-five identical production years. Only the claims on plant roll forward."""
    rule = p["institutions"][institution]
    if (
        min(rule["resident"], rule["member"], budget) < 0
        or rule["resident"] + rule["member"] > 1
        or not 0 <= p["opening_resident_share"] <= 1
        or not 0 <= p["replacement"] <= 1
        or not 0 <= p["payroll_limit"] <= 1
        or not 0 <= floor <= 1
        or not 0 < p["residents"] <= p["bundles"]
    ):
        raise ValueError("Invalid ownership, subscription or provision terms")
    book = production(response, automation, competition, p)
    renewal = book["renewal"]
    residents = p["residents"]
    target = floor * residents * book["price"]
    missed = 0
    resident, member = p["opening_resident_share"], 0
    for year in range(1, 26):
        # A contract shares incremental gains equally with workers and residents.
        # Ordinary dividends go to opening title. Retired capital does not earn twice.
        ordinary = book["profit"] - book["bonus"]
        dividend = ordinary * resident + book["bonus"] / 2
        member_return = ordinary * member + book["bonus"] / 2
        private_return = ordinary * (1 - resident - member)
        public_cash = budget + resident * renewal
        public_buy = min(max(0, public_cash - target), rule["resident"] * renewal)
        member_buy = min(
            rule["member"] * renewal, member * renewal + book["payroll"] * p["payroll_limit"]
        )
        contribution = max(0, member_buy - member * renewal)
        # Private savers underwrite the unsubscribed balance with their own funds.
        private_buy = renewal - public_buy - member_buy
        remaining = 1 - p["replacement"]
        new_resident = resident * remaining + public_buy / p["plant_usd"]
        new_member = member * remaining + member_buy / p["plant_usd"]
        service = min(public_cash - public_buy, residents * book["price"])
        missed += service < target - 1e-7
        # Public orders replace commercial orders within the same fixed output.
        commercial = book["sales"] - service
        cash = dividend / residents
        provision = coverage(book["price"], service / residents, cash)
        if not (
            isclose(dividend + member_return + private_return, book["profit"], abs_tol=1e-7)
            and new_resident + new_member <= 1 + 1e-12
            and min(private_buy, commercial) >= -1e-7
        ):
            raise ValueError("Unbalanced claims or orders")
        yield dict(
            year=year,
            **book,
            **provision,
            resident_open=resident,
            member_open=member,
            resident=new_resident,
            member=new_member,
            public_buy=public_buy,
            member_buy=member_buy,
            private_buy=private_buy,
            contribution=contribution,
            wages_after_subscription=book["payroll"] - contribution,
            resident_dividend=dividend,
            member_return=member_return,
            private_return=private_return,
            public_orders=service,
            commercial_orders=commercial,
            service_shortfall=max(0, target - service),
            years_below_floor=missed,
            public_unspent=public_cash - public_buy - service,
        )
        resident, member = new_resident, new_member
