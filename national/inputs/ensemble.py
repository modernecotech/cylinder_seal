"""Portable checks for paired experiments. No scenario probabilities or welfare weights."""

from concurrent.futures import ProcessPoolExecutor
from math import isfinite


def batches(evaluate, items, jobs):
    """Bound memory by passing batches. Preserve caller order at any worker count."""
    if type(jobs) is not int or jobs < 1:
        raise ValueError("jobs must be a positive integer")
    if jobs == 1:
        yield from map(evaluate, items)
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            yield from pool.map(evaluate, items)


def paired(rows, designs, futures, metrics):
    """Check a complete rectangle, including explicit failures. Never drop a failed run."""
    designs, futures, metrics = list(designs), list(futures), list(metrics)
    if not all(x and len(x) == len(set(x)) for x in (designs, futures, metrics)):
        raise ValueError("empty or duplicate axis")
    missing = {(d, f) for d in designs for f in futures}
    failures = {}
    for row in rows:
        key = row["design"], row["future"]
        if key not in missing:
            raise ValueError(f"duplicate or unexpected case {key}")
        missing.remove(key)
        if row["status"] == "failed" and row.get("error"):
            failures[key] = row["error"]
        elif row["status"] != "ok" or not all(
            type(row.get(k)) in (int, float) and isfinite(row[k]) for k in metrics
        ):
            raise ValueError(f"invalid status or metrics at {key}")
    if missing:
        raise ValueError(f"missing {len(missing)} cases")
    return failures


def frontier(values):
    """IDs not strictly dominated. All axes maximise, exact ties remain peers."""
    active = {}
    n = None
    for key, point in values.items():
        n = n or len(point)
        if not n or len(point) != n or not all(map(isfinite, point)):
            raise ValueError("invalid objective vector")
        remove = []
        for other, rival in active.items():
            if point == rival:
                continue
            if all(x >= y for x, y in zip(rival, point)):
                break
            if all(x >= y for x, y in zip(point, rival)):
                remove.append(other)
        else:
            for other in remove:
                del active[other]
            active[key] = point
    return set(active)
