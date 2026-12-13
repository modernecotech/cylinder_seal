"""Assumed gross dry material flows for new domestic products, never imported kits."""

from math import isfinite

# Unit orders provide 3,500 million m²-hours of shade (1,000 h/year,
# 0.31 kg/m²) or 135 million useful kWh (300 full cycles/year, 12 t/MWh).
TONNES = {"shade": 1085.0, "storage": 5400.0}
MWH = 450.0
YIELDS = {
    "pet": 0.76,
    "fibre": 0.92,
    "salt": 0.77,
    "residue_carbon": 0.19,
    "refinery_carbon": 0.55,
    "cells": 0.92,
}
LIMITS = {
    "pet": 4500.0,
    "salt": 2000.0,
    "residue_carbon": 5500.0,
    "refinery_carbon": 2300.0,
}


def validate(values, default, fractions=False):
    if not isinstance(values, dict) or values.keys() - default.keys():
        raise ValueError("unknown materials assumption")
    for k, v in values.items():
        if (
            type(v) not in (int, float)
            or not isfinite(v)
            or v < 0
            or (fractions and not 0 < v <= 1)
        ):
            raise ValueError("invalid materials assumption " + k)
    return default | values


def batch(product, carbon="residue_carbon", *, yields=None, limits=None):
    """Inputs per delivered unit order. Max units reflects annual local feed supply."""
    y = validate({} if yields is None else yields, YIELDS, True)
    caps = validate({} if limits is None else limits, LIMITS)
    if product not in TONNES:
        raise ValueError("unsupported product")
    mass = TONNES[product]
    if product == "shade":
        fibre = mass * 0.9 / y["fibre"]
        raw = {"pet": fibre / y["pet"]}
        other = mass * 0.1
        inputs = raw["pet"]
        mwh = inputs * 0.41 + fibre * 0.75
        wash = inputs * 2.8 + fibre * 1.4
        purchase = inputs * 220 + fibre * 180
    else:
        if carbon not in ("residue_carbon", "refinery_carbon"):
            raise ValueError("unknown carbon source")
        precursors = mass / y["cells"]
        raw = {
            "salt": precursors * 0.11 / y["salt"],
            carbon: precursors * 0.12 / y[carbon],
        }
        other = precursors * 0.77
        inputs = sum(raw.values())
        mwh = raw["salt"] * 1.7 + raw[carbon] * 2.4 + precursors * 2.5
        wash = raw["salt"] * 4.1 + raw[carbon] * 5.8 + precursors * 1.7
        purchase = raw["salt"] * 240 + raw[carbon] * (
            180 if carbon == "residue_carbon" else 350
        )
    reject = inputs + other - mass
    return dict(
        feed=raw,
        other_t=other,
        product_t=mass,
        reject_t=reject,
        gwh=mwh / 1000,
        mm3=wash / 1e6,
        local_m=(purchase + reject * 65) / 1e6,
        max_units=min(caps[k] / v for k, v in raw.items()),
    )


def retirement(product, units, dust):
    """Return potential secondary material at collection, without assuming a buyer."""
    if not all(
        type(v) in (float, int) and v >= 0 and isfinite(v) for v in (units, dust)
    ):
        raise ValueError("invalid retirement")
    mass = TONNES[product] * units
    yield_fraction = (
        0.7 * 0.62 / max(1, dust) ** 0.25 if product == "shade" else 0.81 * 0.56
    )
    return dict(
        retired_t=mass,
        recovered_t=mass * yield_fraction,
        residual_t=mass * (1 - yield_fraction),
    )
