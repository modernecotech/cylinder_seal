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
        "operator_gap_m": total("operating_gap"),
        "peak_service_gap_m": peak("service_gap"),
        "peak_arrears_m": peak("arrears"),
        "peak_external_shortfall_m": peak("external_gap"),
        "closing_debt_m": years[-1]["debt"],
        "outcome": "continuity breach"
        if peak("service_gap") > 1e-6
        else "financing breach"
        if peak("arrears") + peak("external_gap") > 1e-6
        else "operating support needed"
        if total("operating_gap") > 1e-6
        else "renewal gap"
        if any(r["unsubsidised"] < -1e-6 for r in years)
        else "all proposals held"
        if package != "Continuation" and total("committed") < 1e-6
        else "no breach in tested flows",
    }
