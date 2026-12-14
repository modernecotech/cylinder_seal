"""Explicitly reconcile the historical Baghdad envelope. Never run during a simulation."""

import argparse
import csv
import io
import json
from pathlib import Path

INPUTS = Path(__file__).resolve().parents[1] / "national/inputs"


def extract():
    proposal = json.loads((INPUTS / "rail.json").read_bytes())
    rows = []
    for name in ("city.csv", "city-tail.csv"):
        with (INPUTS / name).open() as source:
            for raw in csv.DictReader(source):
                row = {k: v for k, v in raw.items() if not k.startswith("rail_")
                       and k not in ("metropolitan_option", "source_public_cash_usd", "integrated_public_cash_usd")}
                age = int(row["year"]) - 2038
                operation = proposal["annual_operations_usd_m"] * 1e6 if age > 0 else 0
                renewal = sum(e["usd_m"] * 1e6 for e in proposal["renewals_by_operating_year"]
                              if e["year"] == age)
                if abs(float(raw.get("rail_operations_usd", operation)) - operation) > .01 or abs(
                    float(raw.get("rail_renewal_usd", renewal)) - renewal
                ) > .01:
                    raise ValueError("Unreconciled rail tail")
                known = float(row["replacement_district_public_cash_usd"]) + float(row["city_records_host_cost_usd"])
                net = float(raw["integrated_public_cash_usd"]) - float(raw["rail_capital_usd"]) - operation - renewal
                row["unallocated_city_usd"] = net - known
                if row["unallocated_city_usd"] < 0:
                    raise ValueError("Negative unassigned municipal cash")
                rows.append(row)
    data = io.StringIO()
    writer = csv.DictWriter(data, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return data.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    path = INPUTS / "existing-city.csv"
    if parser.parse_args().refresh:
        path.write_text(extract())
    elif path.read_text() != extract():
        raise SystemExit("Reconciliation changed. Review inputs before explicitly refreshing.")
