"""Beneficial ownership of a new plant, including retained earnings and losses."""

from inputs.transition import require


def claims(weights, equity, dividend, loss):
    require(
        len(weights) == 3 and min(weights) >= 0 and abs(sum(weights) - 1) < 1e-9,
        "ownership shares must sum to one",
    )
    return {
        "claims": [share * equity for share in weights],
        "payouts": [share * dividend for share in weights],
        "losses": [share * loss for share in weights],
    }
