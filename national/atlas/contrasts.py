"""Matched single-change experiments. Write local and national results together."""

import argparse
import csv
import io
import json

from atlas.engine import backdrop, run
from atlas.register import ROOT, register
from inputs.transition import require

CASES = {
    "combined": ("combined", {}),
    "Basra priority": ("combined", {"location": {"Basra": 3}}),
    "earlier restoration": ("combined", {"starts": {"restore": 2027}}),
    "earlier care": ("combined", {"starts": {"care": 2027}}),
    "later water": ("combined", {"starts": {"water": 2041}}),
    "no loans": ("combined", {"loan_share": 0}),
    "industry": ("industry", {}),
    "later repairs": ("industry", {"starts": {"repair": 2041}}),
    "more freight available": ("industry", {"freight_t": 2500000}),
}
FIELDS = [
    "spend_m",
    "allocated_m",
    "unused_m",
    "borrowing_m",
    "grants_m",
    "interest_m",
    "imports_m",
    "debt_m",
    "overdue_m",
    "upkeep_m",
    "future_upkeep_m",
    "renewal_m",
    "pv_0_m",
    "tail_0_m",
    "pv_0.03_m",
    "tail_0.03_m",
    "pv_0.07_m",
    "tail_0.07_m",
    "water_mm3",
    "reused_mm3",
    "power_gwh",
    "redirected_grid_gwh",
    "generation_gwh",
    "food_t",
    "harvest_t",
    "installed_store_t",
    "operating_store_t",
    "packed_t",
    "delivered_t",
    "income_m",
    "wage_m",
    "shared_m",
    "other_owners_m",
    "access_pct",
    "habitat_pct",
    "culture_pct",
    "time_h",
]


def render():
    places = register()
    stream = io.StringIO()
    writer = csv.DictWriter(
        stream,
        ["future", "case", "base", "change", "year", "area", *FIELDS],
        lineterminator="\n",
    )
    writer.writeheader()
    for future in ("central", "compound"):
        b = backdrop(future)
        for case, (path, changes) in CASES.items():
            _, history, _ = run(b, [path], changes, places=places, detail=True)
            for h in history:
                if h["year"] not in (2031, 2040, 2051):
                    continue
                for j, name in enumerate([p["id"] for p in places] + ["Iraq"]):
                    national = name == "Iraq"
                    group = h["national"] if national else h["local"]
                    fields = {
                        k: round(float(group[k][0] if national else group[k][0, j]), 5)
                        for k in FIELDS
                        if k in group
                    }
                    writer.writerow(
                        dict(
                            future=future,
                            case=case,
                            base=path,
                            change=json.dumps(changes),
                            year=h["year"],
                            area=name,
                            **fields,
                        )
                    )
    return stream.getvalue().encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    path = ROOT / "experiments.csv"
    if parser.parse_args().check:
        require(
            path.read_bytes() == render(), "outdated timing and allocation comparisons"
        )
    else:
        path.write_bytes(render())
