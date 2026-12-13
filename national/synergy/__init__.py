"""Joint scenarios on the common renewal grid."""

from engine import NATIONAL
from engine.programmes import (
    CAPS as CAPS,
    PACKAGES as PACKAGES,
    PAIRS as PAIRS,
    TRADE as TRADE,
    MODE as MODE,
    mix as mix,
    configure as configure,
)

ROOT = NATIONAL / "synergy"


def policies():
    yield "Continuation", 0, True
    for cap in CAPS:
        for name in (*PACKAGES, *PAIRS):
            yield name, cap, True
    for name in (TRADE, *(n for n, components in PAIRS.items() if TRADE in components)):
        yield name, 130, False
