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
options = parser.parse_args()
sys.path.insert(0, str(options.source.resolve() / "national"))
from development import NETWORK, integrated
from development.publish import annual

data = json.JSONDecoder().raw_decode(
    (ROOT / "archive/2026-12-14/Cylinder_Seal_Iraq_National_Stress_Tests.html")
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


def verify(key):
    f, p = key.split("/")
    run = integrated(p, f, spec)
    assert len(run["monthly"]) == 300 and len(run["regions"]) == 450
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
        for metric, v in zip(data["measures"], want, strict=True):
            if abs(row[metric] - v) > 1e-6:
                diffs.setdefault(metric, (key, 2027 + i, row[metric], v))
    return diffs


if __name__ == "__main__":
    assert set(data["series"]) == {f"{f}/{p}" for p in spec["plans"] for f in spec["futures"]}
    with multiprocessing.Pool(options.jobs) as pool:
        for i, r in enumerate(pool.imap_unordered(verify, data["series"])):
            if r:
                raise ValueError(r)
            if (i + 1) % 13 == 0:
                print("Compared", i + 1, "of 78", flush=True)
