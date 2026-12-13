"""Annual restoration cohort in equivalent hectares, with one growing season lag."""

from math import isfinite


def restore(area, healthy, pending, treated, pressure, survival):
    """Mature last season's work, then admit new work on the degraded remainder.

    Treated is a capacity, so surplus effort cannot create extra land. A site can be
    treated again after failure. Pressure is the loss fraction of mature opening stock.
    The caller supplies the site boundary and all response assumptions.
    """
    if (
        not all(
            type(x) in (float, int) and isfinite(x) and x >= 0
            for x in (area, healthy, pending, treated, pressure, survival)
        )
        or pressure > 1
        or survival > 1
        or healthy + pending > area + 1e-7
    ):
        raise ValueError("invalid habitat stock or rate")
    loss = healthy * pressure
    established = pending * survival
    closing = min(area, healthy - loss + established)
    admitted = min(treated, area - closing)
    return {
        "healthy_ha": closing,
        "pending_ha": admitted,
        "degraded_ha": area - closing - admitted,
        "loss_ha": loss,
        "established_ha": established,
        "failed_ha": pending - established,
        "unused_ha": treated - admitted,
    }
