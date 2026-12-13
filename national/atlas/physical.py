"""Conserve available fresh water across two upstream pools and a receiving reach."""

import numpy as np

from inputs.transition import require


def ratio(available, need):
    return np.minimum(
        1,
        np.divide(
            available,
            np.maximum(need, 1e-15),
            where=need > 0,
            out=np.ones(np.broadcast_shapes(np.shape(available), np.shape(need))),
        ),
    )


def sum_place(x):
    return x.sum(axis=1, keepdims=True)


def flow(request, reuse, available, groups, reserve):
    # Pooled reaches serve independently of administrative ordering. The reserve
    # bypasses abstraction. Only unconsumed return water can be supplied again.
    fresh = np.zeros_like(request)
    recycled = np.minimum(reuse, request)
    rest = request - recycled
    downstream = np.zeros((len(request), 1))
    for name, portion in (("tigris", 0.54), ("euphrates", 0.33), ("south", 0.13)):
        mask = groups == name
        pool = available * portion * (1 - reserve)
        if name == "south":
            pool = pool + downstream
        fresh[:, mask] = rest[:, mask] * ratio(pool, sum_place(rest[:, mask]))
        out = pool - 0.72 * sum_place(fresh[:, mask])
        downstream = out if name == "south" else downstream + out
    require(
        np.allclose(
            0.72 * sum_place(fresh) + downstream + available * reserve,
            available,
            rtol=1e-10,
            atol=1e-7,
        ),
        "water does not reconcile",
    )
    return fresh, recycled, downstream + available * reserve


def totals(data):
    return np.sum(data, axis=(1, 2))[:, None]


def fractions(a):
    return np.clip(a, 0, 1)
