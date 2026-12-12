"""Optional source check. Pass the original CBI 2024 and 2025 PDFs in that order."""

import csv
import hashlib
import re
import subprocess
import sys
from pathlib import Path

from inputs.transition import require

HASH = {
    2024: "c2a70963a617f18b7335cc5810bebb6fc88e097fca410904f8c3983bf79b74dd",
    2025: "0b4bd197297fc4607068785ee2e93a7ffe2131ece46365a1da94013a83702641",
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def extract(year, path):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == HASH[year], f"unexpected {year} PDF")
    text = subprocess.check_output(["pdftotext", "-layout", str(path), "-"]).decode()
    lines = [" ".join(re.sub(r"[^\x00-\x7f]", "", line).split()) for line in text.splitlines()]

    def numbers(line):
        return [int(n.replace(",", "")) for n in re.findall(r"-?\d[\d,]*", line)]

    def monthly(table):
        start = next(i for i, s in enumerate(lines) if re.search(rf"Table No\. \( ?{table}\b", s))
        data = [s for s in lines[start:] if s[:3] in MONTHS and len(numbers(s)) >= 3][:12]
        require([s[:3] for s in data] == MONTHS, f"check table {table} layout")
        return [numbers(s) for s in data]

    # Table 33 splits the two half-years across panels, with the label in the first.
    first = next(
        numbers(s) for s in lines if "Kurdistan Regional Government" in s and len(numbers(s)) == 6
    )
    july = "6,570,613" if year == 2024 else "6,245,494"
    krg = first + next(numbers(s) for s in lines if s.startswith(july))
    tables = [monthly(t) for t in (31, 32, 34, 35, 36)]
    for month, (budget, revenue, current, investment, debt, region) in enumerate(
        zip(*tables, krg, strict=True), 1
    ):
        require(revenue[-1] == budget[0], "receipt total")
        yield [
            year,
            month,
            *budget,
            revenue[0],
            region,
            current[0],
            current[3],
            current[-2],
            current[-1],
            *investment,
            debt[-1],
        ]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with Path(__file__).with_name("inputs").joinpath("cbi_budget.csv").open() as f:
        rows = [[int(v) for v in row] for row in list(csv.reader(f))[1:]]
    expected = [r for year, path in zip(HASH, sys.argv[1:]) for r in extract(year, Path(path))]
    require(rows == expected, "differences from CBI bulletins")
    print("All 24 monthly records match the pinned bulletins.")
