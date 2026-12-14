"""Delivered charges for unchanged quality. All flows use the national ledger."""

from math import isclose, isfinite
from inputs.transition import require


def basket_price(reference, bill_relief):
    """Reprice once. A lower charge never increases cash receipts."""
    require(
        isfinite(reference) and isfinite(bill_relief) and reference > 0 and bill_relief < reference,
        "invalid basket or bill saving",
    )
    return (reference - bill_relief) / reference


def equipment_order(terms, need, slots, rival=False, *, qualified=True):
    """An annual maintenance-inclusive household equipment service.

    Original contracts import the entire service. A shared design uses existing
    trained capacity and imported kits. Both bids include prepaid replacement.
    A tie releases local capacity. No second use is credited without an order.
    """
    base = terms["base_usd"]
    local = terms["improved_usd"]
    foreign = local if rival else base
    reserve = terms["renewal_share"]
    require(0 < local <= base and 0 < reserve < 1 and need >= 0 and slots >= 0, "equipment bid")
    domestic = min(slots, need) if qualified and local < foreign else 0
    imports = need - domestic
    payment = (local * domestic + foreign * imports) / 1e6
    return dict(
        required=need,
        domestic=domestic,
        imported=imports,
        delivered=need,
        idle_slots=slots - domestic,
        price_usd=payment * 1e6 / need if need else 0,
        rival_usd=foreign,
        renewal_m=payment * reserve,
        running_m=payment * (1 - reserve),
        payment_m=payment,
        surplus_m=0,
        saved_m=base * need / 1e6 - payment,
    )


def order(config, state, year, people):
    spec = config["equipment"]
    return equipment_order(
        spec,
        people * spec["per_resident"],
        state.get("places", 0) * spec["units_per_place"],
        year >= config["shock"].get("rival_year", 9999),
        qualified=year >= spec["first_year"],
    )


def supply_use(data, sectors, equipment, save):
    """Physical annual service flows. Net stocks of non-storable services are zero."""

    def post(product, unit, domestic, imports, foreign, capacity, need):
        local = domestic + imports - foreign
        require(
            min(local, foreign, imports, capacity - domestic) >= -1e-6, "service balance " + product
        )
        save(
            "supply",
            dict(
                product=product,
                unit=unit,
                capacity=capacity,
                domestic=domestic,
                imported=imports,
                home_use=local,
                exports=foreign,
                inventory_change=0,
                need=need,
                unmet=None if need is None else max(0, need - local),
            ),
        )

    post(
        "equipment",
        "service years",
        equipment["domestic"],
        equipment["imported"],
        0,
        equipment["domestic"] + equipment["idle_slots"],
        equipment["required"],
    )
    for k, s in sectors.items():
        # Qualified digital subscriptions use the same tariff in either market.
        abroad = s["digital_exports"] if k == "digital" else s["visitor_exports"]
        foreign = s["delivered"] * abroad / s["fee"] if s["fee"] else 0
        post(k, data.industries[k]["unit"], s["delivered"], 0, foreign, s["capacity"], None)


def living_standard(y, households, reference, equipment):
    """Annual USD per resident. No imputation of joint service eligibility."""
    groups = [h for h in households if h["people"]]
    for row in groups:
        price = basket_price(reference, row["bill_relief_usd_person"])
        cash = row["income_usd_person"]
        row.update(
            price_index=price,
            real_income_usd=cash / price,
            basket_usd=reference * price,
            cash_after_basket_usd=cash - reference * price,
        )
    total = sum(h["bill_relief_usd_person"] * h["people"] for h in groups) / 1e6
    require(isclose(y["bill_relief"], total, abs_tol=1e-6), "household charges counted twice")
    low = groups[0]
    y.update(
        price_index=basket_price(reference, total * 1e6 / y["population"]),
        real_income=sum(h["real_income_usd"] * h["people"] for h in groups) / y["population"],
        low_cash=low["income_usd_person"],
        low_basket=low["basket_usd"],
        low_real=low["real_income_usd"],
        low_margin=low["cash_after_basket_usd"],
        distribution_usd=y["dividend"] * 1e6 / y["population"],
        equipment_local=equipment["domestic"],
        equipment_price=equipment["price_usd"],
        equipment_saving_m=equipment["saved_m"],
        equipment_renewal_m=equipment["renewal_m"],
        equipment_idle=equipment["idle_slots"],
        equipment_rival=equipment["rival_usd"],
    )
