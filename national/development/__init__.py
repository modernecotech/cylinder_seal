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


NETWORK = json.loads((ROOT / "network.json").read_bytes())
NETWORK["futures"] = {k: SPEC["futures"][k] for k in ("central", "shock")}
NETWORK["futures"]["chips"] = dict(
    name="Task equipment disruption", market=1, paths={}, technology="chips"
)
NETWORK["owners"] = SPEC["owners"]


def integrated(plan, future, spec=NETWORK):
    from engine import profiles, public_services, wallets
    from engine.development.network import Network
    from engine.technology.scenarios import path

    settings, world = spec["plans"][plan], spec["futures"][future]
    active = settings["owner"] is not None
    data = profiles.prepare(
        wallets.configure(Data(), "bands"),
        "reference",
        spec["public"] if active else {},
        world["paths"],
        spec["mix"] if active else None,
    )
    data = public_services.configure(data, "model", settings["services"])
    projects = Network(
        spec["lines"] if active else [],
        spec["policy"],
        spec["owners"][settings["owner"] or "private"],
        settings,
        world["market"],
        path(world.get("technology", "normal")),
    )
    return simulate(
        data,
        "reference",
        "Central",
        {"funded": True, "ai": 0},
        paths=world["paths"],
        portfolio=projects,
    )
