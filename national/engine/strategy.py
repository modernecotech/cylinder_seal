"""Investment signals and physical coefficients for the Iraq comparison."""


def priorities(weights, previous):
    """Increase relative bids in response to last year's observed shortages."""
    if not previous:
        return weights
    adjustments = {}
    for k, v in weights.items():
        if k in ("water", "desal", "crops"):
            pressure = previous["water"]
        elif k in ("grid", "gas", "battery", "roof", "solar"):
            pressure = previous["power"]
        elif k == "care":
            pressure = previous["service"]
        else:
            pressure = previous["trade"]
        adjustments[k] = v * (1 + pressure)
    return {k: v / sum(adjustments.values()) for k, v in adjustments.items()}


def desalination(service, spec):
    gross = service * spec["availability"] / 1e6
    intake = gross / spec["recovery"]
    return dict(
        desal=gross * (1 - spec["loss"]),
        brine=intake - gross,
        intake=intake,
        pipe_loss=gross * spec["loss"],
        process=gross * spec["kwh_m3"],
    )


def qualify(config, state, year, sectors):
    """Replace the foreign portion of digital fees with qualified, dated orders."""
    terms = config["digital"]
    expiry = config["shock"].get("expiry", terms["expiry"])
    if "digital" in sectors:
        s = sectors["digital"]
        years = year - terms["opens"]
        foreign = terms["foreign_share"]
        qualified = min(foreign * s["capacity"], state.get("places", 0) * terms["users_per_place"])
        competition = (1 + terms["annual_competitor_gain"]) ** max(0, years)
        accepted = qualified / competition if 0 <= years and year < expiry else 0
        bid = config["shock"].get("software_offer_usd") if year >= config["start"] else None
        if bid and 0 <= years and year < expiry:
            # Match a falling overseas price instead of losing market share.
            accepted = min(qualified, config["shock"]["foreign_buyers"])
        fraction = accepted / s["capacity"] if s["capacity"] else 0
        s["digital_units"] = accepted
        if bid:
            s["digital_exports"] = accepted * bid / competition / 1e6
            s["fee"] = s["fee"] * (1 - foreign) + s["digital_exports"]
        else:
            s["digital_exports"] = s["fee"] * fraction
            s["fee"] *= 1 - foreign + fraction
        s["capacity"] *= 1 - foreign + fraction
        s["process"] *= 1 - foreign + fraction
    if "repair" in sectors:
        s = sectors["repair"]
        spec = config["repair"]
        s["substitution"] = min(
            spec["annual_market_m"], s["capacity"] * spec["replacement_usd"] / 1e6
        )
