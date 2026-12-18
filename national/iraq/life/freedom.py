"""National work, resident receipts and the remaining capacity of Iraqi industries."""

from collections import Counter
from math import fsum, isclose

from .gateway import INDUSTRIES


def reconcile(name, actual, expected):
    if not isclose(actual, expected, abs_tol=1e-5, rel_tol=1e-10):
        raise ValueError(f"National {name} discrepancy {actual} vs {expected}")


def account(y, period, months):
    """Summarise one complete settlement year without creating another entitlement."""
    calendar = [(y["year"], m) for m in range(1, 13)]
    for rows in (period, months):
        if [(r["year"], r["month"]) for r in rows] != calendar:
            raise ValueError("Incomplete freedom account")

    def total(key):
        return fsum(m[key] for m in months)

    def hours(key):
        return fsum(m[key] for m in period)

    # The opening payment comes from last December. Keep the new December
    # reserve payable into next year, including at the projection boundary.
    opening = period[0]["dividend_m"]
    closing = months[-1]["dividend_reserved_m"]
    paid = fsum(p["dividend_m"] for p in period)
    reconcile("dividend carry", opening + total("dividend_reserved_m"), paid + closing)
    for m, p in zip(months, period, strict=True):
        due = max(0, m["free_operating_m"] - m["owner_due_m"] - m["return_deduction_m"])
        if m["senior_unpaid_m"] > 1e-7:
            due = 0
        reconcile("surplus", m["net_productive_m"], due)
        reconcile("common reserve", m["dividend_reserved_m"], due * m["dividend_rate"])
        reconcile("dividend paid", m["dividend_paid_m"], p["dividend_m"])
        reconcile("workload", p["paid_h"], p["paid_fte"] * p["full_time_month_h"])

    offered = y["private_offered_h"]
    available = y["private_available_h"]
    assigned = y["private_assigned_h"]
    if not -1e-5 <= assigned <= available + 1e-5 or available > offered + 1e-5:
        raise ValueError("Private shift allocation")
    output = dict(
        offered_private_mh=offered / 1e6,
        available_private_mh=available / 1e6,
        assigned_private_mh=assigned / 1e6,
        declined_private_mh=(offered - available) / 1e6,
        unused_private_mh=(available - assigned) / 1e6,
        available_pct=100 * available / offered if offered else None,
        paid_mh=hours("paid_h") / 1e6,
        paid_h_per_resident=hours("paid_h") / (y["residents_m"] * 1e6),
        reference_mh=hours("work_h") / 1e6,
        saved_mh=hours("saved_h") / 1e6,
        support_mh=hours("operation_h") / 1e6,
        reassigned_mh=hours("reassigned_h") / 1e6,
        hired_care_mh=hours("care_hire_h") / 1e6,
        unserved_task_mh=y["task_unserved_h"] / 1e6,
        free_operating_bn=total("free_operating_m") / 1000,
        owner_claim_bn=total("owner_due_m") / 1000,
        deductions_bn=total("return_deduction_m") / 1000,
        eligible_surplus_bn=total("net_productive_m") / 1000,
        opening_dividend_bn=opening / 1000,
        reserved_dividend_bn=total("dividend_reserved_m") / 1000,
        paid_dividend_bn=paid / 1000,
        closing_dividend_bn=closing / 1000,
        transition_paid_bn=total("worker_bridge_m") / 1000,
        bridge_unpaid_bn=months[-1]["worker_claim_m"] / 1000,
        paid_payroll_bn=total("worker_payroll_m") / 1000,
        basic_delivery_bn=fsum(p["basic_m"] for p in period) / 1000,
        price_index=period[-1]["national_price"],
        public_local_iqd_tn=total("partnership_local_m") * period[-1]["rate"] / 1e6,
        public_fx_bn=total("partnership_foreign_m") / 1000,
        conditional_life_years=y["life_years"],
        learning_h_per_adult=y["learning_provided_h"],
        culture_h_per_adult=y["cultural_provided_h"],
        voluntary_service_mh=y["contract_voluntary_h"] / 1e6,
        water_short_months=sum(not p["water_met"] for p in period),
        essential_power_short_months=sum(not p["power_met"] for p in period),
    )
    reconcile(
        "actual work",
        y["required_work_h"] / 1e6,
        output["reference_mh"]
        - output["saved_mh"]
        + output["support_mh"]
        + output["reassigned_mh"]
        + output["hired_care_mh"],
    )
    # The purpose columns in the public ledger already include both
    # currencies. Split each by that month's settled invoice mix.
    purpose = ("environment", "science", "technology", "culture")
    for m in months:
        reconcile(
            "public purposes",
            fsum(m[k + "_m"] for k in purpose),
            m["partnership_local_m"] + m["partnership_foreign_m"],
        )
    for name in purpose:

        def part(m, side):
            amount = m["partnership_m"]
            return m[name + "_m"] * (m["partnership_" + side + "_m"] / amount) if amount else 0

        output[name + "_iqd_bn"] = (
            fsum(part(m, "local") * p["rate"] for m, p in zip(months, period, strict=True)) / 1000
        )
        output[name + "_fx_m"] = fsum(part(m, "foreign") for m in months)
    reconcile(
        "Iraqi partnership work",
        fsum(output[k + "_iqd_bn"] for k in purpose),
        output["public_local_iqd_tn"] * 1000,
    )
    reconcile(
        "external partnership work",
        fsum(output[k + "_fx_m"] for k in purpose),
        output["public_fx_bn"] * 1000,
    )
    return output


def capabilities(lines, works, network_intensity=1):
    """Screen potential shared facilities. Protect all requests, even unfilled ones.

    These are USD equivalents of annual line capacity. Matching equipment,
    technicians and network room is necessary but cannot authorise a sale.
    """
    network = {(w["year"], w["network"]): w["operating"] for w in works}
    if len(network) != len(works):
        raise ValueError("Duplicate network capacity")
    encumbered, bids = Counter(), Counter()
    plan = {}
    for line in lines:
        key = (line["year"], line["product"])
        if key in plan:
            raise ValueError("Repeated production line")
        industry = INDUSTRIES[line["industry"]]
        link = (line["year"], line.get("network", industry["network"]))
        units = line.get("units_per_bn", float(industry["units_per_bn"]) * network_intensity)
        encumbered[link] += line["network_units"]
        # Protect booked network slots lost later to payment or input problems.
        protected = max(0, line.get("reserved_bn", 0) - line["delivered_bn"])
        encumbered[link] += max(0, line["other_gap_bn"] - protected) * units
        spare = max(0, line["available_bn"] - line["requested_bn"])
        rate = line["specialists_per_bn"]
        staffed = (
            min(spare, max(0, line["qualified"] - line["requested_bn"] * rate) / rate) if rate else spare
        )
        held = min(staffed, max(0, line.get("reserved_bn", 0)-line["requested_bn"]))
        bids[link] += (staffed-held) * units
        plan[key] = (line, link, units, spare, staffed, held)
    output = []
    for (year, product), (line, link, units, spare, staffed, held) in plan.items():
        room = max(0, network[link] - encumbered[link])
        if encumbered[link] > network[link] + 1e-5:
            raise ValueError("Industry network overcommitted")
        matched = held + (staffed-held) * min(1, room / bids[link]) if bids[link] else staffed
        output.append(
            dict(
                year=year,
                product=product,
                industry=line["industry"],
                network=link[1],
                installed_bn=line["available_bn"],
                requested_bn=line["requested_bn"],
                delivered_bn=line["delivered_bn"],
                paid_bn=line["receipts_bn"],
                repeat_bn=line["repeat_bn"],
                net_fx_bn=line["net_fx_bn"],
                unused_line_bn=spare,
                staffed_room_bn=staffed,
                shared_room_bn=matched,
                shared_network_units=(matched-held) * units,
                skills_gap_bn=line["skills_gap_bn"],
                network_gap_bn=line["network_gap_bn"],
                other_gap_bn=line["other_gap_bn"],
            )
        )
    return output
