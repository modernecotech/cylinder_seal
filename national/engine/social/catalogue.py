"""Offline activity descriptions. Ownership and funding belong to each scenario."""

import csv
import math
import re
from pathlib import Path

from engine import NATIONAL

PATH = (NATIONAL / "society" / "activities.csv")
FAMILIES = (
    "care",
    "learning",
    "culture",
    "ecology",
    "cooling",
    "food",
    "circular",
    "energy",
    "mobility",
    "heritage",
    "digital",
    "civic",
)
REFERENCES = frozenset({"cooling_pet_reference", "mobility_rail_reference"})
NUMBERS = (
    "paid_h",
    "volunteer_h",
    "power_kwh",
    "water_l",
    "material_kg",
    "capital_usd",
    "maintenance_usd",
    "life_y",
    "automation",
)
FIELDS = (
    "id",
    "family",
    "variant",
    "title",
    "unit",
    "beneficiaries",
    "participants",
    "outcome",
    "adverse_effect",
    "upkeep",
    "uncertainty",
    "evidence",
    "source",
    "status",
    "reference_only",
    *NUMBERS,
)


def _record(raw):
    if None in raw or any(not v or not v.strip() for v in raw.values()):
        raise ValueError("missing or extra activity fields")
    row = {k: v.strip() for k, v in raw.items()}
    key, family = row["id"], row["family"]
    if not (
        re.fullmatch("[a-z][a-z0-9]*", family)
        and re.fullmatch(family + "_[a-z][a-z0-9_]*", key)
    ):
        raise ValueError("expected a family-prefixed activity ID")
    if row["status"] != "assumed":
        raise ValueError("template coefficients are scenario assumptions")
    if row["reference_only"] not in {"true", "false"}:
        raise ValueError("reference_only must be true or false")
    row["reference_only"] = row["reference_only"] == "true"
    if key in REFERENCES and not row["reference_only"]:
        raise ValueError("existing supply cannot be booked twice")
    row["variant"] = int(row["variant"])
    for field in NUMBERS:
        value = int(row[field]) if field == "life_y" else float(row[field])
        if not math.isfinite(value) or value < 0:
            raise ValueError("invalid " + field)
        row[field] = value
    if row["variant"] < 1 or row["life_y"] < 1 or row["automation"] > 1:
        raise ValueError("invalid variant, lifetime or automation share")
    if row["reference_only"] and any(row[k] for k in NUMBERS if k != "life_y"):
        raise ValueError("references carry no incremental requirements")
    return row


def load(path=None):
    """Read a fresh ID-indexed mapping. Local subsets and new family variants are allowed."""
    rows = {}
    slots = set()
    source = Path(path) if path is not None else PATH
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(FIELDS) or set(headers) != set(FIELDS):
            raise ValueError("unexpected activity CSV header")
        for raw in reader:
            try:
                row = _record(raw)
                slot = (row["family"], row["variant"])
                if row["id"] in rows or slot in slots:
                    raise ValueError("duplicate activity ID or family variant")
                rows[row["id"]] = row
                slots.add(slot)
            except (ValueError, OverflowError) as exc:
                raise ValueError(
                    f"{source.name} line {reader.line_num} — {exc}"
                ) from exc
    if not rows:
        raise ValueError("empty activity catalogue")
    return rows


def primary():
    """Return the twelve starter services in the displayed family order."""
    return tuple(
        r["id"]
        for r in load().values()
        if r["variant"] == 1 and not r["reference_only"]
    )
