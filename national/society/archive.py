"""One status row per design and future. DuckDB handles Parquet I/O and queries."""

import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from inputs.ensemble import paired
from inputs.transition import require
from society.anchors import FUTURES
from society.policy import resolve
from society.public import encode

METRICS = [
    "output",
    "essential_pct",
    "secure_h",
    "water_m3",
    "habitat_pct",
    "transition_m",
    "imports_m",
]


def validate(plans, rows):
    hashes = {encode(resolve(profile, opts)) for profile, opts in plans.values()}
    require(len(hashes) == len(plans), "duplicate economic design")
    return paired(rows, plans, FUTURES, METRICS)


def fingerprint(rows):
    return sha256(
        json.dumps(
            rows, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def save(path, rows):
    import duckdb

    with TemporaryDirectory() as d, duckdb.connect(config={"threads": 1}) as db:
        src = Path(d) / "results.ndjson"
        with src.open("wb") as f:
            for r in rows:
                f.write(encode(r))
        data = db.read_json(str(src), format="newline_delimited", sample_size=-1)
        data.write_parquet(str(path), compression="zstd", row_group_size=4096)


def read(path, design=None, future=None):
    import duckdb

    with duckdb.connect() as db:
        sql = "select * from read_parquet(?)"
        args = [str(path)]
        if design:
            sql += " where design=? and future=?"
            args.extend([design, future])
        cursor = db.execute(sql + " order by design,future", args)
        keys = [k[0] for k in cursor.description]
        return [
            {k: v for k, v in zip(keys, row, strict=True) if v is not None}
            for row in cursor.fetchall()
        ]
