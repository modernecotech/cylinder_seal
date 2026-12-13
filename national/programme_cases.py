"""Bind the published renewal, maintenance and household studies to their design files."""

import json

from engine import NATIONAL
from engine.programmes import MODE as MODE, TRADE as TRADE, Programmes, mix as mix


def design(study):
    return json.loads((NATIONAL / study / "design.json").read_bytes())


SPEC, RENEWAL, MAINTENANCE = (design(k) for k in ("sweep", "renewal", "upkeep"))
cases = Programmes(SPEC, RENEWAL, MAINTENANCE)
PACKAGES = cases.packages
PAIRS = cases.pairs
RULES = cases.rules
MODES = cases.modes
CAPS = MAINTENANCE["programme_limits_m"]
configure = cases.configure
simulate_policy = cases.simulate_policy
run = cases.run
household_case = cases.household_case
