"""Build the worked comparisons in the public reader without research dependencies."""

import argparse
import json

from inputs.transition import require
from society.anchors import FUTURES, ROOT, anchor
from society.catalogue import load
from society.economy import simulate
from society.policy import PROFILES


def encode(obj):
    return (
        json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        + "\n"
    ).encode()


def rounded(row):
    return {k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()}


def build(anchors):
    rows = []
    examples = []
    book = load()
    for a in anchors:
        for profile in PROFILES:
            years = simulate(a, profile, trace=True, catalogue=book)
            final = years[-1]
            brief = rounded(
                {k: v for k, v in final.items() if type(v) in (int, float, str)}
            )
            for key in ("groups", "regions"):
                brief[key] = [rounded(item) for item in final[key]]
            rows.append(brief)
            if a["future"] == "rapid" and profile in ("private", "shared"):
                examples.extend(years)
    return {
        "public.json": encode(
            {"profiles": list(PROFILES), "futures": list(FUTURES), "rows": rows}
        ),
        "two-iraqs.json": encode(examples),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    for key, data in build([anchor(k) for k in FUTURES]).items():
        if parser.parse_args().check:
            require((ROOT / key).read_bytes() == data, "stale " + key)
        else:
            (ROOT / key).write_bytes(data)


if __name__ == "__main__":
    main()
