"""Admit documented customer orders in a separate, conservative national replay.

All money is in 2024 USD except local_iqd. Source references must be checked
outside the simulator. Never infer a buyer from the size of an audience.
"""

from collections import defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import check
from .markets import identity


def record(row, fields):
    require(isinstance(row, dict) and row.keys() == set(fields.split()), f"expected {fields}")


def unique(seen, value):
    key = identity(value)
    require(key not in seen, "duplicate source or claim")
    seen.add(key)


def quantity(row, key):
    return check(row[key], key, 0)


def foreign_costs(offer, price):
    """An optional invoice split. USD-equivalent prices alone do not identify FX uses."""
    if "fx_costs" not in offer:
        return None
    split = offer["fx_costs"]
    record(split, "service freight insurance duty carry compliance trial_extra repeat_extra")
    bounds = dict(
        service=offer["unit_service"],
        freight=offer["unit_freight"],
        insurance=offer["unit_insurance"],
        duty=price * offer["duty"],
        carry=offer["daily_carry"] * offer["delay_days"],
        compliance=offer["unit_compliance"],
        trial_extra=offer["trial"]["extra_cost_usd"],
        repeat_extra=offer["repeat"]["extra_cost_usd"] if offer["repeat"] else 0,
    )
    for key, limit in bounds.items():
        check(split[key], "foreign " + key, 0, limit)
    return offer["unit_imports"] + fsum(split[k] for k in bounds if not k.endswith("_extra"))


def lead(offer, sources, project):
    """Only a traceable sequence can support a commercial attribution."""
    if "lead" not in offer:
        return False
    path = offer["lead"]
    record(path, "programme buyer reached aware trusted qualified")
    require(identity(path["programme"]) == identity(project["reference"]), "wrong lead programme")
    require(identity(path["buyer"]) == identity(offer["buyer"]), "wrong lead buyer")
    last = 1
    for step in ("reached", "aware", "trusted", "qualified"):
        event = path[step]
        record(event, "reference year")
        unique(sources, event["reference"])
        last = check(event["year"], step, last, project["review_year"], integer=True)
    require(last <= offer["trial"]["year"], "lead follows paid trial")
    return True


def books(initiatives, products, iqd_per_usd, *, markets=None, trials=None, evidence=None):
    """One buyer/product attribution, one use of each reserved production lot."""
    require(isinstance(initiatives, list), "expected a list of field programmes")
    sources, buyers, results = set(), set(), []
    if trials:
        sources.update(trials.sources)
    if evidence is not None:
        from .delivery_evidence import grid_packages
        from .visitors import TRAVEL

        grid_packages(evidence.grid_projects, sources)
    contracts = defaultdict(list)
    lines, booked = {}, defaultdict(float)
    for project in initiatives:
        record(
            project,
            """reference review_year channel objective outcome local_iqd foreign_usd
                            reached aware trusted qualified offers""",
        )
        unique(sources, project["reference"])
        cutoff = check(project["review_year"], "review year", 1, 2050, integer=True)
        for key in ("channel", "objective", "outcome"):
            identity(project[key])
        funnel = [
            check(project[k], k, integer=True) for k in ("reached", "aware", "trusted", "qualified")
        ]
        require(funnel == sorted(funnel, reverse=True), "inconsistent lead counts")
        require(isinstance(project["offers"], list), "missing offer records")
        programme_cost = quantity(project, "local_iqd") / iqd_per_usd + quantity(project, "foreign_usd")
        receipts = repeat = incremental = costs = 0
        attributed = 0
        traced = set()
        leads, candidates, reviewed = set(), [], []
        foreign = project["foreign_usd"]
        for offer in project["offers"]:
            record(
                offer,
                """buyer supplier destination product unit price rival_delivered unit_local unit_imports
                           unit_service unit_freight unit_insurance duty delay_days daily_carry
                           market_file cleared trial repeat comparison_ref comparison_usd contracts"""
                + (
                    " unit_compliance fx_costs"
                    if isinstance(offer, dict) and "fx_costs" in offer
                    else ""
                )
                + (" lead" if isinstance(offer, dict) and "lead" in offer else ""),
            )
            product = offer["product"]
            require(isinstance(product, str) and product in products, "unknown field product")
            for key in ("supplier", "destination", "unit"):
                identity(offer[key])
            unique(sources, offer["market_file"])
            unique(sources, offer["comparison_ref"])
            require(type(offer["cleared"]) is bool, "market access decision missing")
            buyer = identity(offer["buyer"])
            leads.add(buyer)
            require((buyer, product) not in buyers, "buyer already attributed")
            buyers.add((buyer, product))
            price = quantity(offer, "price")
            item = products[product]
            require(price > 0 and quantity(offer, "rival_delivered") > 0, "invalid quote")
            if item.get("unit_price"):
                require(
                    (price == item["unit_price"] or (evidence is not None and product == TRAVEL))
                    and offer["unit"] == item["unit"],
                    "catalogue unit mismatch",
                )
            border = (
                quantity(offer, "unit_freight")
                + quantity(offer, "unit_insurance")
                + price * quantity(offer, "duty")
                + quantity(offer, "daily_carry") * quantity(offer, "delay_days")
            )
            cost = border + sum(
                quantity(offer, k) for k in ("unit_local", "unit_imports", "unit_service")
            )
            if "fx_costs" in offer:
                cost += quantity(offer, "unit_compliance")
            cash = shipped_units = delivery_cost = 0
            last = 0
            paid = []
            for stage in ("trial", "repeat"):
                lot = offer[stage]
                if lot is None:
                    require(stage == "repeat", "missing trial")
                    break
                record(lot, "receipt year delivered returned collected_usd extra_cost_usd")
                unique(sources, lot["receipt"])
                last = check(lot["year"], "settled year", last or 1, cutoff, integer=True)
                shipped = quantity(lot, "delivered")
                accepted = shipped - quantity(lot, "returned")
                collected = check(lot["collected_usd"], "net collection", 0, accepted * price)
                paid.append(collected)
                shipped_units += shipped
                delivery_cost += shipped * cost + quantity(lot, "extra_cost_usd")
                cash += collected
                if stage == "repeat":
                    repeat += collected
            costs += delivery_cost
            unit_fx = foreign_costs(offer, price)
            if unit_fx is not None:
                split = offer["fx_costs"]
                paid_fx = shipped_units * unit_fx + split["trial_extra"] + split["repeat_extra"]
                if foreign is not None:
                    foreign += paid_fx
            else:
                foreign = paid_fx = None
            linked = lead(offer, sources, project)
            if linked:
                traced.add(buyer)
            receipts += cash
            incremental += cash - quantity(offer, "comparison_usd")
            require(isinstance(offer["contracts"], list), "expected dated orders")
            attributable = linked and offer["cleared"] and len(paid) == 2 and min(paid) > 0
            if attributable:
                attributed += cash - offer["comparison_usd"]
            start = len(candidates)
            for order in offer["contracts"]:
                record(
                    order,
                    """order_ref lot_ref facility capacity_ref line_units signed_year delivery_year requested_units plant_units
                                  materials_units skills_units power_units water_units""",
                )
                unique(sources, order["order_ref"])
                unique(sources, order["lot_ref"])
                signed = check(order["signed_year"], "signed after pilot", cutoff, 2049, integer=True)
                year = check(
                    order["delivery_year"], "delivery year", max(2027, signed + 1), 2050, integer=True
                )
                line = identity(order["facility"]), year
                require(
                    not trials or line not in trials.facilities,
                    "facility already reserved for production",
                )
                capacity = quantity(order, "line_units")
                reservation = identity(order["capacity_ref"]), product, offer["unit"], capacity
                if line not in lines:
                    unique(sources, order["capacity_ref"])
                    lines[line] = reservation
                require(lines[line] == reservation, "inconsistent annual facility record")
                limits = {k: quantity(order, k) for k in order if k.endswith("_units")}
                units = min(limits.values())
                # Reservations use the same physical line across all proposals,
                # even when a second distributor submits a different lot ID.
                booked[line] += units
                require(booked[line] <= capacity + 1e-8, "overbooked export line")
                trace = dict(
                    source_programme=project["reference"] if attributable else None,
                    source_channel=project["channel"] if attributable else None,
                    supplier=offer["supplier"],
                    destination=offer["destination"],
                    facility=order["facility"],
                    capacity_ref=order["capacity_ref"],
                    lot_ref=order["lot_ref"],
                    market_file=offer["market_file"],
                    trial_receipt=offer["trial"]["receipt"],
                    repeat_receipt=offer["repeat"]["receipt"] if offer["repeat"] else None,
                    rival_delivered=offer["rival_delivered"],
                    delivered_quote=price + border,
                    cost_per_unit=cost,
                    quoted_unit_fx_usd=unit_fx,
                    unit=offer["unit"],
                    **limits,
                )
                if (
                    offer["cleared"]
                    and len(paid) == 2
                    and min(paid) > 0
                    and price > cost
                    and price + border <= offer["rival_delivered"]
                    and cash > offer["comparison_usd"]
                    and units
                ):
                    candidates.append(
                        (
                            product,
                            signed,
                            year,
                            buyer,
                            order["order_ref"],
                            price,
                            trace,
                            units * price / 1e9,
                        )
                    )
            reviewed.append(
                dict(
                    product=product,
                    destination=offer["destination"],
                    unit=offer["unit"],
                    trial_usd=paid[0],
                    repeat_usd=paid[1] if len(paid) == 2 else 0,
                    incremental_usd=cash - offer["comparison_usd"],
                    shipped_units=shipped_units,
                    cost_usd=delivery_cost,
                    cleared=offer["cleared"],
                    delivered_quote=price + border,
                    rival_delivered=offer["rival_delivered"],
                    net_fx_usd=cash - paid_fx if paid_fx is not None else None,
                    signed_orders=len(offer["contracts"]),
                    qualified_bn=fsum(c[-1] for c in candidates[start:]),
                )
            )
        require(len(leads) <= funnel[-1], "buyers exceed qualified leads")
        surplus = incremental - costs - programme_cost
        approved = bool(candidates and surplus > 0)
        if approved:
            for product, signed, year, buyer, ref, price, trace, value in candidates:
                contracts[product, year].append((signed, buyer, ref, price, trace, value))
        if markets is not None:
            markets.extend(r | dict(eligible_bn=r["qualified_bn"] if approved else 0) for r in reviewed)
        results.append(
            dict(
                reference=project["reference"],
                channel=project["channel"],
                objective=project["objective"],
                outcome=project["outcome"],
                reached=funnel[0],
                aware=funnel[1],
                trusted=funnel[2],
                qualified=funnel[3],
                traced_buyers=len(traced),
                traced_incremental_usd=attributed,
                local_iqd=project["local_iqd"],
                paid_usd=receipts,
                foreign_work_usd=project["foreign_usd"],
                net_fx_usd=receipts - foreign if foreign is not None else None,
                repeat_usd=repeat,
                incremental_usd=incremental,
                work_usd=programme_cost,
                delivery_usd=costs,
                surplus_usd=surplus,
                eligible_orders_bn=fsum(c[-1] for c in candidates) if approved else 0,
            )
        )
    if evidence is not None:
        from .delivery_evidence import cleared

        return cleared(contracts, evidence.delivery_records, sources), results
    return dict(contracts), results


def documented(book, product, decision, delivery, bid):
    """Limit both commissioning bids and sales to orders known at decision time."""
    if book is None:
        return bid
    lots = book.get((product, delivery), ())
    amount = fsum(value for signed, _, _, _, _, value in lots if signed < decision)
    # Existing price, availability and competitive tests can still lose an order.
    demand = min(bid["demand_bn"], amount)
    return bid | dict(demand_bn=demand, repeat_bn=min(demand, bid["repeat_bn"]))


def allocate(book, year, flows, previous):
    """Apportion actual collections once. Only the same end buyer can renew."""
    current = defaultdict(float)
    rows = []
    for product, flow in flows.items():
        lots = book.get((product, year), ())
        total = fsum(lot[-1] for lot in lots)
        require(flow["sold_bn"] <= total + 1e-9, "collections exceed documented orders")
        if not total:
            continue
        for _, buyer, ref, price, trace, value in lots:
            share = value / total
            paid = flow["sold_bn"] * share
            # Charge all shipments, including unpaid ones. These national costs
            # already enter settlement. The quote is a separate sensitivity.
            delivered = flow["delivered_bn"] * share
            shipped = delivered * 1e9 / price
            unit_fx = trace["quoted_unit_fx_usd"]
            current[product, buyer] += paid
            rows.append(
                dict(
                    year=year,
                    product=product,
                    buyer_id=buyer,
                    order_ref=ref,
                    unit_price=price,
                    **trace,
                    eligible_bn=value,
                    delivered_units=shipped,
                    uncollected_bn=delivered - paid,
                    quote_net_fx_bn=paid - shipped * unit_fx / 1e9 if unit_fx is not None else None,
                    collected_bn=paid,
                    paid_units=paid * 1e9 / price,
                )
            )
    repeats = defaultdict(float)
    for key, paid in current.items():
        repeats[key[0]] += min(paid, previous.get(key, 0))
    for product, flow in flows.items():
        flow["repeat_bn"] = min(flow["repeat_bn"], repeats[product])
        flow["new_bn"] = flow["sold_bn"] - flow["repeat_bn"]
        if flow.get("unit_price"):
            flow["repeat_units"] = flow["repeat_bn"] * 1e9 / flow["unit_price"]
            flow["new_units"] = flow["paid_units"] - flow["repeat_units"]
    # Attribute exactly the repeat portion recognised by the national
    # accounts, bounded by what each end buyer previously paid.
    for row in rows:
        k = row["product"]
        key = k, row["buyer_id"]
        ceiling = min(current[key], previous.get(key, 0))
        share = row["collected_bn"] / current[key] if current[key] else 0
        ratio = flows[k]["repeat_bn"] / repeats[k] if repeats[k] else 0
        row["repeat_collected_bn"] = ceiling * share * ratio
        row["new_collected_bn"] = row["collected_bn"] - row["repeat_collected_bn"]
    # Itineraries have distinct prices. A generic catalogue price would
    # undercount low-cost trips and break agreement with the customer ledger.
    routed = [r for r in rows if "route" in r]
    if routed:
        flow = flows[routed[0]["product"]]
        units = fsum(r["paid_units"] for r in routed)
        repeat_units = fsum(r["repeat_collected_bn"] * 1e9 / r["unit_price"] for r in routed)
        if units:
            flow.update(unit_price=flow["sold_bn"] * 1e9 / units, paid_units=units,
                        repeat_units=repeat_units, new_units=units - repeat_units)
    return current, rows


def settle_costs(rows, flows):
    """Split final FX costs only after Iraqi sourcing and processing replace imports."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["product"]].append(r)
    for product, orders in groups.items():
        line = flows[product]
        total = fsum(r["eligible_bn"] for r in orders)
        for r in orders:
            share = r["eligible_bn"] / total
            r["inputs_bn"] = line["inputs_bn"] * share
            r["fees_bn"] = line["fees_bn"] * share
            r["net_fx_bn"] = r["collected_bn"] - r["inputs_bn"] - r["fees_bn"]
        require(
            abs(
                fsum(r["net_fx_bn"] for r in orders)
                - (line["sold_bn"] - line["inputs_bn"] - line["fees_bn"])
            )
            < 1e-8,
            "customer FX does not reconcile",
        )
