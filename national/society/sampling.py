"""Use a common Latin hypercube across eight centres. The seed selects designs only."""

from society.anchors import FUTURES
from society.catalogue import load
from society.economy import simulate
from society.policy import DESIGN, resolve
from society.public import rounded

SEED = 20261213


def bounded(x):
    """The sampler folds perturbations back at share boundaries. User input never clips."""
    return 1 - abs(1 - x % 2)


def policies(count=384):
    from ema_workbench import RealParameter
    from ema_workbench.em_framework.samplers import LHSSampler

    parameters = [RealParameter(k, *limits) for k, limits in DESIGN["sampling"].items()]
    space = LHSSampler().generate_samples(parameters, count - 1, rng=SEED)
    samples = [{k: float(v) for k, v in r.items()} for r in space]
    plans = {}
    for profile in DESIGN["profiles"]:
        base = resolve(profile)
        plans[profile + "-000"] = (profile, {})
        for i, x in enumerate(samples, 1):
            public = bounded(base["public"] + x["public_shift"])
            worker = bounded(base["worker"] + x["worker_shift"])
            overrides = {
                k: x[k]
                for k in [
                    "green",
                    "grant",
                    "capacity",
                    "maintenance",
                    "access",
                    "geography",
                ]
            }
            overrides.update(
                public=public / max(1, worker + public),
                worker=worker / max(1, worker + public),
                levy=bounded(base["levy"] * x["tax_factor"]),
                week=base["week"] + x["week_shift"],
                floor=base["floor"] + x["floor_extra"],
                care=bounded(base["care"] * x["care_factor"]),
                volunteering=base["volunteering"] * x["volunteer_factor"],
                hours_choice=bounded(base["hours_choice"] + x["hours_shift"]),
                variant=int(x["slot"]),
                overlap=round(x["overlap"]),
                rollout=round(x["rollout"]),
                automation=bounded(base["automation"] + x["automation_shift"]),
            )
            changes = rounded(overrides)
            # Remove any rounding excess after proportionally normalising competing claims.
            if changes["public"] + changes["worker"] > 1:
                changes["worker"] = 1 - changes["public"]
            resolve(profile, changes)
            plans[f"{profile}-{i:03d}"] = (profile, changes)
    return plans


class Evaluation:
    """EMA policies are full sets of twelve matched external worlds."""

    def __init__(self, plans, anchors):
        self.plans = list(plans.items())
        self.anchors = anchors
        self.catalogue = load()

    def __call__(self, design):
        import numpy as np

        key, (profile, changes) = self.plans[design]
        batch = []
        for a in self.anchors:
            meta = {"design": key, "future": a["future"], "profile": profile}
            try:
                row = rounded(simulate(a, profile, changes, catalogue=self.catalogue))
                batch.append(meta | {"status": "ok", "error": ""} | row)
            except (ValueError, ArithmeticError) as exc:
                batch.append(meta | {"status": "failed", "error": str(exc)})
        return {"cases": np.array(batch, dtype=object)}


def run(plans, anchors, jobs):
    import ema_workbench as ema
    from ema_workbench.em_framework.points import Sample

    model = ema.Model("Society", function=Evaluation(plans, anchors))
    model.levers = [ema.IntegerParameter("design", 0, len(plans) - 1)]
    model.outcomes = [ema.ArrayOutcome("cases", shape=(len(FUTURES),), dtype=object)]
    with ema.MultiprocessingEvaluator(model, n_processes=jobs) as evaluator:
        _, data = ema.perform_experiments(
            model,
            policies=[Sample(design=i) for i in range(len(plans))],
            evaluator=evaluator,
            log_progress=True,
        )
    return sorted(data["cases"].ravel(), key=lambda r: (r["design"], r["future"]))
