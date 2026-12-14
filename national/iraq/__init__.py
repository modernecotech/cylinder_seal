"""Current Iraq comparison. No archived run or neighbouring source tree required."""

import json
from pathlib import Path
from math import fsum

from engine.profiles import prepare
from engine.public_services import configure
from inputs.transition import require
from model import Data, simulate
from .audit import verify_programme, verify_wallets

DESIGN = json.loads(Path(__file__).with_name("design.json").read_bytes())
PLANS = DESIGN["plans"]
FUTURES = DESIGN["futures"]


def run(
    plan="continuation",
    future="reference",
    *,
    rights="fixed",
    ownership=0.0,
    automation=0.32,
    rail=None,
    import_cap_m=None,
    opening_reserves_m=None,
    population=None,
    settlement=None,
):
    require(plan in PLANS and future in FUTURES, "unknown plan or future")
    base = Data.independent(rail)
    base.industries["desal"] = DESIGN["desal"].copy()
    base.weights["desal"] = {a["area"]: float(a["area"] == "Basra") for a in base.areas}
    weights = PLANS[plan]
    mix = {k: v / fsum(weights.values()) for k, v in weights.items()} or None
    shock = FUTURES[future]
    volume = shock.get("volume", 1)
    factors = dict(
        oil=shock.get("price", 1) * volume,
        generation=1 - DESIGN["oil_linked_power_share"] * (1 - volume),
        **{k: shock.get(k, 1) for k in ("heat", "inflow", "visitors", "cost")},
    )
    paths = {key: [[DESIGN["start"], value]] for key, value in factors.items()}
    changes = dict(
        public_m=DESIGN["annual_budget_m"] if mix else 0,
        contract_share=DESIGN["service_reserve"],
        survey_feedback=True,
        opening_reserves_m=opening_reserves_m,
        renewal_first=True,
        import_cap_m=DESIGN["import_cap_m"] if import_cap_m is None else import_cap_m,
    )
    data = configure(prepare(base, "reference", changes, paths, mix), "model", rights)
    data.p["national"] = DESIGN | {"shock": shock}
    if population is not None:
        from iraq.life.catalogue import cohorts

        series = cohorts(population, data.a["census"]["ages"])
        data.p["national"]["cohorts"] = series
    data.validate()
    options = dict(
        funded=True,
        renewal_first=True,
        ai=automation,
        dividend_share=ownership,
        audited=True,
        adults_only=False,
    )
    result = simulate(
        data, "reference", "Central", options, paths=paths, settlement_book=settlement
    )
    verify_programme(result, DESIGN["annual_basket_usd_resident"])
    if settlement:
        verify_wallets(result, data.fx)
    for rows in result.values():
        for row in rows:
            row.update(package=plan, scenario=future, rights=rights, ownership=ownership)
    return result
