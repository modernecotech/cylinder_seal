"""Publish demographic sensitivities under matched national conditions."""

import json
from math import isclose
from . import programme, PROGRAMME_FIELDS
from .catalogue import DESIGN, WORKS, FORMATS, PRODUCTS, ATLAS, PATHS, settings
from .accounts import trajectory
from .resources import LINKS
from .prices import price_table, factors, INFLATION

# Compare one change at a time with the supplied case, then combine them.
TESTS = {
    "linked": (
        "Service demand and shared factories",
        {"resizeServices": 1, "outputPerMetre": 2500},
    ),
    "staff": (
        "Same plan with 70% operating capacity",
        {"resizeServices": 1, "outputPerMetre": 2500, "operatingCoverage": 70},
    ),
    "needs": ("Scale services to people and households", {"resizeServices": 1}),
    "ambition": ("Investment ambition", {}),
    "space": ("Share commissioned factory space", {"outputPerMetre": 2500}),
    "costs": ("No construction cost gains", {"learning": 0}),
    "delay": ("Two extra years to open", {"delay": 2}),
    "rival": ("Rivals cut prices 10%", {"reaction": 10}),
    "trade": ("Direct 45% of expansion funds to exports", {"exportFund": 45}),
    "investment": ("Limit investment to 30% of GDP", {"invest": 30}),
    "productivity": ("Limit productivity gains to 2% a year", {"eff": 2}),
    "both": ("Apply both the 30% and 2% limits", {"invest": 30, "eff": 2}),
    "oil": ("Stop crude exports", {"halt": 1}),
}

FIELDS = """year residents_m households_m household_size adequate_homes_stock remaining_gap
 new_homes_completed_cumulative school_buildings_added_cumulative household_bn public_bn
 annual_combined_use_per_resident_usd annual_real_gdp_bn investment_bn inventory_bn
 opening_adjustment_bn exports_bn oil_bn imports_bn net_exports_bn inputs_bn fees_bn
 first_shortfall""".split()


def build(folder, write_csv):
    rows = []
    matched = []
    output = []
    paths = {}
    for name in ("fall1", *(key for key in PATHS if key != "fall1")):
        label = PATHS[name]["label"]
        records = []
        projection = programme(settings(name))["annual"]
        for row in projection:
            matched.append(
                dict(population_case=name, year=row["year"]) | {f: row[f] for f in PROGRAMME_FIELDS}
            )
        for test, (_, changes) in TESTS.items():
            path = []
            for j, (y, assets, flows, uses, activities, opportunities, _) in enumerate(
                trajectory(settings(name, changes=changes), [])
            ):
                rows.append(dict(population_case=name, experiment=test, currency="2024 USD") | y)
                if test == "ambition":
                    records.append({k: y[k] for k in FIELDS})
                    if j and not isclose(
                        projection[j - 1]["population"], y["residents_m"] * 1e6, abs_tol=1e-5
                    ):
                        raise ValueError("Mismatched population")
                # One exposure per parent product. Atlas rows can share it.
                screens = {
                    x["parent"]: [x[k + "_exposure_bn"] for k in ("asset", "use", "export")]
                    for x in opportunities
                }
                path.append(
                    dict(
                        annual=y,
                        assets=[
                            [
                                v["starts"],
                                v["ready"],
                                v["cumulative"],
                                v["investment_bn"],
                                v["operational"],
                            ]
                            for v in assets.values()
                        ],
                        uses=[v["use_bn"] for v in uses],
                        screens=screens,
                        leisure=[
                            [
                                v[k]
                                for k in (
                                    "resident_uses_m",
                                    "visitor_uses_m",
                                    "households_bn",
                                    "public_bn",
                                    "visitor_bn",
                                    "rights_bn",
                                )
                            ]
                            for v in activities.values()
                        ],
                        trade=[
                            [v[k] for k in ("capacity_bn", "sold_bn", "net_bn", "investment_bn")]
                            for v in flows.values()
                        ],
                    )
                )
            paths[name + "/" + test] = path
        output.append(dict(id=name, label=label, years=records))
    write_csv(folder / "domestic.csv", rows)
    write_csv(folder / "prices.csv", price_table(rows))
    write_csv(folder / "matched.csv", matched)
    bridge = dict(
        schema="cylinder-seal/iraq/1", kind="illustrative", currency="2024 USD", cases=output
    )
    (folder / "national.json").write_text(
        json.dumps(bridge, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8"
    )
    return dict(
        paths=paths,
        inflation=INFLATION,
        factors={year: factors(year) for year in range(2026, 2051)},
        programmes=matched,
        design=DESIGN,
        experiments={k: dict(label=v[0], changes=v[1]) for k, v in TESTS.items()},
        works=WORKS,
        formats=FORMATS,
        products=PRODUCTS,
        atlas=ATLAS,
        links=LINKS,
    )
