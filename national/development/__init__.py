"""National development scenarios, with the ordinary payment profile in every run."""

import json
from pathlib import Path

from engine.development import Portfolio
from engine.profiles import configure
from model import Data, simulate

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "assumptions.json").read_bytes())


def run(plan, future, spec=SPEC):
    settings, world = spec["plans"][plan], spec["futures"][future]
    portfolio = None
    if settings["owner"]:
        portfolio = Portfolio(
            spec["lines"],
            spec["policy"],
            spec["owners"][settings["owner"]],
            settings["automation"],
            world["market"],
        )
    return simulate(
        configure(Data()),
        "reference",
        "Central",
        {"funded": True},
        paths=world["paths"],
        portfolio=portfolio,
    )
