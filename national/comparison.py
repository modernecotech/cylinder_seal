"""Equal authorisations, independent comparisons, no synthetic welfare score."""

from math import fsum


def compare(package, scenario, years, baseline):
    def difference(key):
        return fsum(x[key] - b[key] for x, b in zip(years, baseline, strict=True))

    def total(key):
        return fsum(row[key] for row in years)

    def peak(key):
        return max(row[key] for row in years)

    joint = [
        r["year"]
        for r, b in zip(years, baseline, strict=True)
        if r["load"] < b["load"] and r["water"] < b["water"] and r["reliability"] > b["reliability"]
    ]
    return {
        "scenario": scenario,
        "package": package,
        "authorization_m": total("ceiling"),
        "capital_m": total("committed"),
        "milk_saved_t": total("milk_saved_t"),
        "paid_care_place_years": total("paid_care_places"),
        "additional_participant_years": total("additional_participants"),
        "sorted_debris_t": total("sorted_debris_t"),
        "road_base_t": total("road_base_t"),
        "rejects_t": total("rejects_t"),
        "freight_handled_t": total("freight_handled_t"),
        "mean_reliability_pct": 100 * total("reliability") / len(years),
        "peak_water_shortfall_mm3": peak("water_short"),
        "closing_employment": years[-1]["employment"],
        "other_transition_m": total("training") + total("overlap") + total("protection"),
        "existing_m": total("legacy"),
        "extra_job_years": difference("employment"),
        "extra_bill_relief_m": difference("bill_relief"),
        "extra_imports_m": difference("fx"),
        "extra_financing_m": difference("financing"),
        "extra_water_mm3": difference("water"),
        "extra_load_gwh": difference("load"),
        "mean_reliability_change_pp": 100 * difference("reliability") / len(years),
        "joint_improvement_years": len(joint),
        "contract_m": total("contract"),
        "late_contract_m": total("held"),
        "renewal_due_m": total("renewal_due"),
        "renewal_from_funds_m": total("renewal"),
        "renewal_from_budget_m": total("public_renewal"),
        "unreplaced_m": total("lapsed"),
        "first_renewal_year": next((r["year"] for r in years if r["renewal_due"] > 1e-6), None),
        "closing_replacement_fund_m": years[-1]["fund"],
        "lowest_service_access": min(r["access"] for r in years),
        "material_substitution_t": total("substitute"),
        "peak_unmet_household_m": peak("household_gap"),
        "unfunded_renewal_provision_m": total("unprovided"),
        "operator_gap_m": total("operating_gap"),
        "peak_service_gap_m": peak("service_gap"),
        "peak_arrears_m": peak("arrears"),
        "peak_external_shortfall_m": peak("external_gap"),
        "closing_debt_m": years[-1]["debt"],
        "outcome": "continuity breach"
        if peak("service_gap") > 1e-6
        else "financing breach"
        if peak("arrears") + peak("external_gap") > 1e-6
        else "essential power shortfall"
        if any(r["essential"] < 0.99 for r in years)
        else "service curtailed for cash"
        if total("operating_gap") > 1e-6
        else "renewal gap"
        if total("unprovided") + total("lapsed") > 1e-6
        else "all proposals held"
        if package != "Continuation" and total("committed") < 1e-6
        else "household funding unresolved"
        if peak("household_gap") > 0
        else "no breach in tested flows",
    }
