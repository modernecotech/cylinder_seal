"""Generic allocation checks. Callers choose the units, scope and policy."""

from math import fsum, isclose, isfinite


def _amount(value):
    if type(value) not in (int, float) or not isfinite(value) or value < 0:
        raise ValueError("expected finite non-negative amount")
    return value


def allocation(sources, uses):
    """Sources and uses include opening and closing stocks, respectively."""
    if not sources or not uses:
        raise ValueError("empty allocation")
    left, right = (fsum(map(_amount, side.values())) for side in (sources, uses))
    if not isclose(left, right, abs_tol=1e-7, rel_tol=1e-12):
        raise ValueError(f"unbalanced allocation {left} vs {right}")
    return left


def same_production(reference, alternative, quantities):
    """Compare matched paths. Never infer a causal contrast across different supplies."""
    if not quantities or not reference or len(reference) != len(alternative):
        raise ValueError("incomplete comparison")
    for a, b in zip(reference, alternative, strict=True):
        if a["year"] != b["year"]:
            raise ValueError("unmatched date")
        for k in quantities:
            if not isclose(_amount(a[k]), _amount(b[k]), abs_tol=1e-7, rel_tol=1e-12):
                raise ValueError(f"changed production at {a['year']}, {k}")


def rollforward(records, opening=0.0):
    """Verify one stock over consecutive integer periods and return its final balance."""
    balance = _amount(opening)
    previous = None
    required = {"period", "opening", "additions", "reductions", "closing"}
    for row in records:
        if not isinstance(row, dict) or not required.issubset(row):
            raise ValueError("incomplete stock record")
        period = row["period"]
        if type(period) is not int or (previous is not None and period != previous + 1):
            raise ValueError(f"expected consecutive integer periods, got {period!r}")
        if not isclose(_amount(row["opening"]), balance, abs_tol=1e-7, rel_tol=1e-12):
            raise ValueError(f"opening balance mismatch at {period}")
        allocation(
            {"opening": row["opening"], "additions": row["additions"]},
            {"reductions": row["reductions"], "closing": row["closing"]},
        )
        previous, balance = period, row["closing"]
    if previous is None:
        raise ValueError("empty stock history")
    return balance
