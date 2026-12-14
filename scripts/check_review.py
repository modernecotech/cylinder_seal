from pathlib import Path
import json, math, multiprocessing
from copy import deepcopy
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(
    description="Compare the archived stress report with its reviewed national engine"
)
parser.add_argument(
    "--source", type=Path, default=ROOT / ".releases/f4376925d6002bf2d4565d8aedbe00172aaae615"
)
parser.add_argument("--jobs", type=int, default=2)
parser.add_argument("--choices", action="store_true", help="verify the revised 154 paths")
options = parser.parse_args()
sys.path.insert(0, str(options.source.resolve() / "national"))
from development import NETWORK, integrated
from development.publish import annual

name = "National_Choices" if options.choices else "National_Stress_Tests"
data = json.JSONDecoder().raw_decode(
    (ROOT / f"archive/2026-12-14/Cylinder_Seal_Iraq_{name}.html")
    .read_text()
    .split("const DATA=", 1)[1]
)[0]
spec = deepcopy(NETWORK)


def sustained(n):
    return [[2027, 1], [2029, 1], [2030, n], [2051, n]]


oil = {"oil": sustained(0.8)}
dry = {"inflow": sustained(0.75)}
for k, p in [("oil80", oil), ("dry", dry), ("both", oil | dry)]:
    spec["futures"][k] = dict(name=k, market=1, paths=p)


if options.choices:
    spec["plans"] = data["meta"]
    spec["futures"] = data["worlds"]
    data["series"] = data["stocks"]
    data["measures"] = data["fields"]


def verify(key):
    f, p = key.split("/")
    settings = spec
    if options.choices:
        settings = spec | {"mix": data["mixes"][spec["plans"][p]["mix"]]}
    run = integrated(p, f, settings)
    assert len(run["monthly"]) == 300 and len(run["regions"]) == 450
    from drivers import schedule
    from model import Data

    calendar = schedule(Data(), settings["futures"][f]["paths"])
    diffs = {}
    for i, (a, x, want) in enumerate(
        zip(run["annual"], annual(run), data["series"][key], strict=True)
    ):
        months = run["monthly"][i * 12 : i * 12 + 12]
        gaps = [j + 1 for j, r in enumerate(months) if r["fx_gap_m"] > 1e-5]
        row = (
            x
            | {k: a[k] for k in ("load", "water", "water_short", "external_gap", "reserves")}
            | dict(
                unserved_gwh=math.fsum(m["unserved_gwh"] for m in months),
                eco_gap_mm3=math.fsum(m["eco_gap_mm3"] for m in months),
                service_unfunded=max(0, x["service_target"] - x["service_paid"]),
                trade_balance=x["national_exports"] - x["national_imports"],
                first_fx_gap_month=gaps[0] if gaps else 0,
                external_gap_months=len(gaps),
            )
        )
        if options.choices:
            person = 1e6 / a["population"]
            homes = run["households"][i * 4 : i * 4 + 3]
            firms = {r["id"]: r["delivered"] for r in run["firms"] if r["year"] == a["year"]}
            oil_sales = 98400 * calendar[a["year"]].get("oil", 1)
            row = a | row
            row.update(
                places=a["places"],
                dollars_per_person=x["trust_payout"] * person if p != "employees" else 0,
                services_per_person=x["service_paid"] * person,
                repair=firms.get("repair", 0),
                customs=firms.get("customs", 0),
                domestic_import_benefit=x["replaced"] - x["imports"] - x["task_imports"],
                project_balance=x["trade_change"],
                non_oil_sales=x["national_exports"] - oil_sales,
                budget_per_person=x["service_target"] * person,
                low_index=x["low"] + homes[0]["bill_relief_usd_person"],
                sum_income=a["income"] / person,
                cash_per_person=a["income"],
                low_weight=homes[0]["people"] / a["population"],
                gross_oil_exports=oil_sales,
            )
            for band, house in zip(("low", "middle", "high"), homes, strict=True):
                row[band + "_bills"] = house["bill_relief_usd_person"]
        for metric, v in zip(data["measures"], want, strict=True):
            if abs(row[metric] - v) > 1e-6:
                diffs.setdefault(metric, (key, 2027 + i, row[metric], v))
    return diffs


if __name__ == "__main__":
    assert set(data["series"]) == {f"{f}/{p}" for p in spec["plans"] for f in spec["futures"]}
    if options.choices:
        assert len(data["series"]) == 154 and len(data["measures"]) == 85
    with multiprocessing.Pool(options.jobs) as pool:
        for i, r in enumerate(pool.imap_unordered(verify, data["series"])):
            if r:
                raise ValueError(r)
            if (i + 1) % 13 == 0:
                print("Compared", i + 1, "of", len(data["series"]), flush=True)
    print(
        "Verified",
        len(data["series"]) * 25,
        "annual rows and",
        len(data["measures"]),
        "fields each",
    )

    if options.choices:
        source = ROOT / "archive/2026-12-14/Cylinder_Seal_Iraq_National_Choices.html"
        output = ROOT / "national/output/review/index.html"
        output.parent.mkdir(parents=True,exist_ok=True)
        css = ".columns>*{min-width:0}.controls>*{min-width:0}main{overflow-wrap:anywhere}"
        output.write_text(source.read_text().replace("</style>",css+"</style>",1))
        print(output)
