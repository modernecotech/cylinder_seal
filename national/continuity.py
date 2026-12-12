"""Optional operator-funded renewals during an access hold and costed preventive visits."""

from math import fsum, isfinite

from inputs.transition import check_operator, require


def validate(policy, industries, tariff):
    require(type(policy["release"]) is bool, "replacement permission")
    require(set(policy["essential"]) <= set(industries), "unknown essential industry")
    rate = policy["rate"]
    workers = policy["workers"]
    require(type(workers) is int and workers >= 0, "invalid crew capacity")
    require(
        type(policy["reserve"]) is int and 0 <= policy["reserve"] <= workers, "invalid crew reservation"
    )
    require(type(policy["deposits_first"]) is bool, "invalid deposit priority")
    require(
        set(rate) == {"invoice_per_m", "wages_per_m", "imported_parts_m", "parts_t", "gwh"}
        and all(type(x) in (int, float) and isfinite(x) and x > 0 for x in rate.values()),
        "invalid maintenance inputs",
    )
    require(
        rate["invoice_per_m"]
        >= max(1, rate["wages_per_m"] + rate["imported_parts_m"] + tariff * rate["gwh"]),
        "unfunded maintenance inputs",
    )


def release(p, state, case, industry, workshop):
    """Exception to the access hold only. All ordinary shared bid limits still apply."""
    policy = p.get("continuity")
    return (
        policy
        and policy["release"]
        and industry in policy["essential"]
        and case["funded"]
        and case["renewal_first"]
        and state["access"] < p["access_floor"]
        and state["wage_cover"] >= p["wage_floor"]
        and state["on_time"] == 1
        and state["supplier"] >= 1
        and workshop > 0
        and state["arrears"] <= 1e-6
        and state["external_gap"] <= 1e-6
        and case["oil"] >= 1
        and case["remittance"] == 1
    )


def visits(data, state, sectors, flows, plan, ceiling, damage):
    """Extra visits after ordinary service, before discretionary deposit support.

    Inputs are specified per $1m of missed routine work. Split actual capacity
    proportionally, without using current savings or counting lost output as restored.
    """
    p = data.p
    policy = p["continuity"]
    rate = policy["rate"]
    price = rate["invoice_per_m"]
    power = rate["gwh"]
    wage = rate["wages_per_m"]
    jobs = wage * 1e6 / p["wage_usd_y"]
    bids = {
        k: max(0, s["deferred_upkeep"])
        for k, s in sectors.items()
        if s["installed"] > 0 and not (s["worker"] or s["citizen"])
    }
    demand = fsum(bids.values())
    spare = max(0, ceiling - flows["contract"]) if state["on_time"] == 1 else 0
    caps = {
        "work": demand,
        "contract": spare / price,
        "roster": policy["workers"] / jobs,
        "technicians": plan["free_technicians"] / jobs,
        "imports": plan["free_fx"] / rate["imported_parts_m"],
        "port": plan["free_port"] / rate["parts_t"],
        "offpeak": max(0, plan["offpeak"] - flows["charge"]) / power,
    }
    limit = min(caps, key=caps.get)
    fraction = caps[limit] / demand if demand else 0
    for k, s in sectors.items():
        done = bids.get(k, 0) * fraction
        cost = done * price
        tariff = power * data.t["charge_usd_kwh"]
        additions = {
            "visit_work": done,
            "visit_cost": cost,
            "visit_jobs": done * jobs,
            "visit_power": done * power,
            "visit_imports": done * rate["imported_parts_m"],
            "visit_parts": done * rate["parts_t"],
            "deferred_upkeep": -done,
            "contract": cost,
            "cash_cost": cost,
            "operating_fx": done * rate["imported_parts_m"],
            "jobs": done * jobs,
            "wages": done * wage,
            "utility": done * tariff,
            "upkeep": done * (price - wage - tariff),
            "margin": -cost,
            "unsubsidised": -cost,
        }
        for key, value in additions.items():
            s[key] += value
            flows[key] += value
        s["visit_limit"] = limit if bids.get(k) else "none"
        if done:
            # Replace the activity proxy for deterioration with actual work.
            maintained = min(1, s["activity"] + done / s["maintenance_due"])
            state["damage"][k] = min(
                0.5, max(0, damage[k] + 0.2 * (1 - maintained) - 0.08 * maintained)
            )
        require(s["deferred_upkeep"] >= -1e-6, "excess maintenance")
        check_operator(s)
    require(flows["contract"] <= ceiling + 1e-6, "contract ceiling breached")
    # One-for-one replacement parts are discarded in the same period.
    plan["feed"] += flows["visit_parts"]


def meter(row, demand):
    """Use only otherwise curtailed electricity after charging storage."""
    require(0 <= demand <= row["curtailed_gwh"] + 1e-7, "unavailable maintenance power")
    row["visit_gwh"] = demand
    for key in ("load_gwh", "served_gwh", "production_gwh", "reserved_gwh"):
        row[key] += demand
    row["curtailed_gwh"] -= demand
    row["energy_residual"] = fsum(
        [
            row["generation_gwh"],
            row["power_imports_gwh"],
            row["solar_gwh"],
            -row["network_loss_gwh"],
            -row["storage_loss_gwh"],
            -row["served_gwh"],
            -row["curtailed_gwh"],
        ]
    )
