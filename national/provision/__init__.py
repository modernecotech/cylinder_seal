"""Iraq's employment-independent provision study. No additional national postings."""

import csv
import json
from hashlib import sha256
from pathlib import Path

if __package__ == "national.provision":
    from ..releases import artifact, OUTPUT
else:
    from releases import artifact, OUTPUT

ROOT = Path(__file__).resolve().parent
NATIONAL = ROOT.parent
DESIGN = json.loads((ROOT / "design.json").read_bytes())


def checked(path):
    """Use the same saved settlement and assumptions as the development reader."""
    receipt = json.loads((NATIONAL / "development/receipt.json").read_bytes())
    if path == "development/national.csv":
        expected = receipt["outputs"]["national.csv"]
    else:
        expected = receipt["sources"][path]
    data = artifact(path) if path == "development/national.csv" else (NATIONAL / path).read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Input differs from development receipt: {path}")
    return data.decode()


def coverage(basket, services, cash):
    """Direct delivery first. Spend unrestricted cash only on the remainder."""
    if basket <= 0 or min(services, cash) < 0:
        raise ValueError("Expected a positive basket and non-negative provision")
    direct = min(services, basket)
    extra = min(cash, basket - direct)
    return dict(direct=direct / basket, cash=extra / basket, covered=(direct + extra) / basket)


def accounts(service_credit=1, *, settled=None):
    """One conservative eligibility rule for the five matched national policies."""
    spec = DESIGN["national"]
    if not 0 <= service_credit <= 1:
        raise ValueError("Service credit must be a fraction")
    network = json.loads(checked("development/network.json"))
    common = network["plans"]["broad"]
    base = {k: v for k, v in common.items() if k != "name"}
    universal = set()
    for key in spec["plans"]:
        plan = network["plans"][key]
        if {k: v for k, v in plan.items() if k not in ("name", "route")} != base:
            raise ValueError(f"Unmatched development settings for {key}")
        if plan.get("route") in ("public", "levy", "contract"):
            universal.add(key)
    rows = {}
    if settled is None:
        settled = csv.DictReader(checked("development/national.csv").splitlines())
    for r in settled:
        plan, future, year = r["plan"], r["future"], int(r["year"])
        if plan not in spec["plans"] or future not in spec["futures"]:
            continue
        key = future, plan, year
        if key in rows:
            raise ValueError(f"Duplicate observation {key}")
        person = 1e6 / float(r["population"])
        # 'access' already includes the service funding ratio and physical constraints.
        services = service_credit * min(
            float(r["service_paid"]), float(r["service_target"]) * float(r["access"])
        )
        payout = float(r["trust_payout"]) if plan in universal else 0
        rows[key] = dict(
            **coverage(spec["annual_basket_usd_resident"], services * person, payout * person),
            services=services * person,
            distribution=payout * person,
            lower=float(r["low"]),
            saved=float(r["national_rate"]),
            chosen=float(r["chosen"]),
            idle=float(r["idle"]),
            share=float(r["trust_share"]),
            debt_bn=float(r["national_debt"]) / 1000,
            arrears_bn=float(r["arrears"]) / 1000,
            habitat=float(r["healthy_ha"]),
            trade_bn=(float(r["national_exports"]) - float(r["national_imports"])) / 1000,
        )
    expected = {
        (f, p, y) for f in spec["futures"] for p in spec["plans"] for y in range(2027, 2052)
    }
    if rows.keys() != expected:
        raise ValueError("Incomplete or out-of-range national comparison")
    return rows
