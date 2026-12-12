"""Reprice the battery service in the reference Storage case. Rebalance the full model."""

from math import fsum

from inputs.transition import require
from model import Data
from renewal.batch import conditions, measure
from upkeep import run


def sensitivity(reference, screen):
    setting = next(conditions())
    base = run(Data(), setting[1], "Continuation", 0, "standard")["annual"]
    controls = {r["mode"]: r for r in reference if r["package"] == "Storage" and r["limit_m"] == 130}
    rows = []
    for mode, percent in [("standard", 100)] + [("combined", v) for v in range(100, -1, -10)]:
        data = Data()
        item = data.industries["battery"]
        item["fee_share"] *= percent / 100
        x = run(data, setting[1], "Storage", 130, mode)
        r = measure(data, setting, "Storage", 130, "half", base, x)[0]
        r["min_wage_cover"] = min(y["wage_cover"] for y in x["annual"])
        r["extra_unmet_spending_m"] = fsum(
            y["household_gap"] - b["household_gap"] for y, b in zip(x["annual"], base, strict=True)
        )
        if percent == 100:
            require(all(v == controls[mode][k] for k, v in r.items()), "fee control mismatch")
        rows.append(
            {
                "mode": mode,
                "fee_percent": percent,
                "fee_share": item["fee_share"],
                "discharged_gwh": fsum(y["discharge"] for y in x["annual"]),
                "household_fees_m": fsum(y["fees"] for y in x["annual"]),
                "energy_relief_m": fsum(y["energy_relief"] for y in x["annual"]),
                **{
                    k: r[k]
                    for k in (
                        "contract_m",
                        "existing_m",
                        "extra_job_years",
                        "extra_bill_relief_m",
                        "extra_unmet_spending_m",
                        "unfunded_renewal_provision_m",
                        "maintenance_deferred_m",
                        "peak_unmet_household_m",
                    )
                },
                **{k: int(v) for k, v in screen(r).items()},
            }
        )
    return rows
