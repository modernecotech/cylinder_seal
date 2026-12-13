"""Opt-in, deterministic trial learning and domestic production costs."""

from math import isfinite

from engine.technology import materials
from inputs.transition import require


BASE = {
    "progress": 0.035,
    "transfer": 0.0,
    "ceiling": 0.16,
    "retention": 0.98,
    "practice": 0.025,
    "conversion": 0.36,
    "yields": {},
    "limits": {},
    "response": {},
}
PROFILES = {
    "stagnant": {"progress": 0.0, "practice": 0.0},
    "failure": {"progress": 0.005, "ceiling": 0.018},
    "learning": {},
    "partner": {"transfer": 0.06},
}


def profile(name, overrides=None):
    """Mixable research assumptions, independent of externally specified quality."""
    require(isinstance(name, str) and name in PROFILES, "unknown research profile")
    if overrides is None:
        overrides = {}
    require(
        isinstance(overrides, dict) and not overrides.keys() - BASE.keys(),
        "unknown research setting",
    )
    config = BASE | PROFILES[name] | overrides
    for key in BASE.keys() - {"limits", "yields", "response"}:
        value = config[key]
        require(
            type(value) in (int, float) and isfinite(value) and value >= 0,
            "invalid research setting " + key,
        )
    for key in ("retention", "conversion"):
        require(config[key] <= 1, "research fraction " + key)
    config["yields"] = materials.validate(config["yields"], materials.YIELDS, True)
    config["limits"] = materials.validate(config["limits"], materials.LIMITS)
    response = dict.fromkeys(
        (
            "salt",
            "refinery_carbon",
            "residue_carbon",
            "pumps",
            "machinery",
            "compute",
            "storage",
            "shade",
        ),
        1.0,
    )
    config["response"] = materials.validate(config["response"], response)
    return config


class Programme:
    """Track separate technology vintages. Paid experience matures next year."""

    def __init__(self, state, world, plan, out):
        self.cfg = c = (
            profile("learning", plan) if isinstance(plan, dict) else profile(plan)
        )
        self.world = world
        self.out = out
        self.skills = state["capabilities"]
        self.stock = state.setdefault("knowledge", {})
        self.scores = state.setdefault("last_scores", {})
        self.growth = {}
        self.access = min(world["software"], world["parts"], world["chips"])
        self.transfer = c["transfer"] * self.access
        self.repeat = bool(c["progress"] + self.transfer)
        self.fee = 0.25 * self.transfer / 0.06
        self.batches = {}
        # Only evidence available when the year opens can support an award.
        passed = state["qualified"]
        sources = []
        for carbon in ("residue_carbon", "refinery_carbon"):
            batch = materials.batch(
                "storage", carbon, yields=c["yields"], limits=c["limits"]
            )
            price = batch["local_m"] + batch["gwh"] * world["kwh"]
            sources.append(
                (carbon not in passed, batch["max_units"] <= 0, price, carbon, batch)
            )
        _, _, _, source, self.batches["storage"] = min(sources)
        self.batches["shade"] = materials.batch(
            "shade", yields=c["yields"], limits=c["limits"]
        )
        out.update(
            cell_ready="salt" in passed
            and source in passed
            and "storage/independent" in passed,
            carbon_source=source if source in passed else None,
            cell_orders_mwh=0.0,
            shade_orders_t=0.0,
            process_gwh=0.0,
            process_mm3=0.0,
            reject_t=0.0,
            recovered_t=0.0,
            retired_t=0.0,
            residual_t=0.0,
            transfer_m=0.0,
            learning_gain=0.0,
            production={},
            retirement={},
        )

    def score(self, key):
        return self.world["quality"] + self.stock.get(key, 0.0)

    def trial(self, key, skills, cost):
        """Only called on full payment, including any foreign partnership charge."""
        strength = min(self.skills[k] for k in skills)
        gain = (
            (self.cfg["progress"] + self.transfer)
            * self.cfg["response"][key.partition("/")[0]]
            * self.out["by_product"]["machinery"]
            * (0.5 + 0.5 * strength)
        )
        self.growth[key] = self.growth.get(key, 0.0) + gain
        self.scores[key] = self.score(key)
        self.out["transfer_m"] += self.fee * cost * self.world["imports"]

    def production(self, name, mode, service):
        if mode == "import":
            return
        key = name + "/" + mode
        self.growth[key] = self.growth.get(key, 0.0) + service * self.cfg["practice"]

    def conversion(self, key):
        # Only local transformation cost and staff time respond to learning.
        return 1 - self.cfg["conversion"] * min(1, self.stock.get(key, 0.0) / 0.08)

    def retire(self, name, quantity):
        row = materials.retirement(name, quantity, self.world["dust"])
        data = self.out["retirement"].setdefault(name, dict.fromkeys(row, 0.0))
        for key, value in row.items():
            self.out[key] += value
            data[key] += value

    def award(self, name, q):
        unit = self.batches[name]
        batch = {
            k: unit[k] * q
            for k in ("gwh", "mm3", "reject_t", "other_t", "product_t", "local_m")
        }
        batch["feed"] = {k: v * q for k, v in unit["feed"].items()}
        self.out["production"][name] = batch
        self.out["process_gwh"] += batch["gwh"]
        self.out["process_mm3"] += batch["mm3"]
        self.out["reject_t"] += batch["reject_t"]
        if name == "shade":
            self.out["shade_orders_t"] = batch["product_t"]
        else:
            require(self.out["cell_ready"], "local cells without qualification")
            self.out["cell_orders_mwh"] = materials.MWH * q

    def close(self):
        for k in sorted(self.growth.keys() | self.stock.keys()):
            old = self.stock.get(k, 0.0)
            retained = old * self.cfg["retention"]
            self.stock[k] = min(self.cfg["ceiling"], retained + self.growth.get(k, 0.0))
            self.out["learning_gain"] += max(0, self.stock[k] - retained)
        self.out.update(
            knowledge=self.stock.copy(),
            last_scores=self.scores.copy(),
            salt_score=self.scores.get("salt"),
            residue_score=self.scores.get("residue_carbon"),
            refinery_score=self.scores.get("refinery_carbon"),
        )
