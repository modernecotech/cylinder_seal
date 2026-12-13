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
