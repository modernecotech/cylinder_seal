import unittest
from math import fsum

from transition.tasks import TASKS, USES, opening, profile, step

WORLD = dict(
    year=2027, chips=1, software=1, parts=1, imports=1, robots=1, ai=1, kwh=0.12
)
DEMAND = dict(background=2e9, service=1e8, operating=5e7, build=2e7, training=1e7)
LIMITS = dict(cash_m=10000, fx_m=10000, hours=1e9, gwh=2000, mm3=100)


def run(changes=None, world=None, limits=None, name="near", years=2):
    state = opening()
    cfg = profile(name, changes)
    rows = []
    for i in range(years):
        w = WORLD | {"year": 2027 + i}
        final = i == years - 1
        rows.append(
            step(
                state,
                cfg,
                w | (world or {}) if final else w,
                LIMITS | (limits or {}) if final else LIMITS,
                DEMAND,
                4.35,
            )
        )
    return rows


class Tasks(unittest.TestCase):
    def test_lag_quality_and_hours(self):
        start, end = run()
        self.assertEqual(start["saved_h"], 0)
        self.assertGreater(start["capital_m"], 0)
        self.assertEqual(start["orders_h"], end["installed_h"])
        self.assertAlmostEqual(start["next_upkeep_m"], end["upkeep_m"])
        self.assertEqual(start["renewal_m"], start["capital_m"])
        self.assertEqual(set(end["by_task"]), set(TASKS))
        self.assertAlmostEqual(end["gross_h"], sum(DEMAND.values()))
        self.assertAlmostEqual(
            end["saved_h"],
            fsum(DEMAND[k] * end["rates"][k] for k in USES),
            delta=1e-5,
        )
        self.assertAlmostEqual(
            end["attempt_h"],
            end["saved_h"] + end["review_h"] + end["error_h"],
            delta=1e-5,
        )
        self.assertGreater(end["task_count"], end["verified_count"])
        self.assertGreater(end["hours"], 0)
        self.assertGreater(end["gwh"], 0)
        self.assertGreater(end["mm3"], 0)
        self.assertGreater(end["input_m"], 0)
        self.assertLessEqual(
            end["input_m"] + end["hours"] * 4.35 / 1e6,
            end["upkeep_m"] + end["capital_m"],
        )

    def test_all_roles_can_change(self):
        cases = [run(name=name)[-1] for name in ("modest", "extensive", "near")]
        self.assertLess(cases[0]["saved_h"], cases[1]["saved_h"])
        self.assertLess(cases[1]["saved_h"], cases[2]["saved_h"])
        for rate in cases[2]["rates"].values():
            self.assertGreater(rate, 0.95)
        perfect = run({"quality_factor": 0})[-1]
        self.assertEqual(perfect["saved_h"], perfect["gross_h"])
        partial = run({"quality_factor": 0, "tasks": {"care": {"potential": 0}}})[-1]
        self.assertEqual(partial["rates"]["build"], 1)
        self.assertAlmostEqual(partial["rates"]["service"], 0.72)
        self.assertEqual(partial["by_task"]["care"]["saved_h"], 0)
        zero = run({"potential": 0})[-1]
        self.assertEqual(zero["saved_h"], 0)
        self.assertEqual(zero["upkeep_m"], 0)

    def test_constraints_reach_production(self):
        normal = run()[-1]
        for field in LIMITS:
            with self.subTest(field=field):
                row = run(limits={field: 0})[-1]
                self.assertEqual(row["saved_h"], 0)
                self.assertEqual(row["upkeep_m"], 0)
                self.assertGreater(row["deferred_m"], 0)
        off = run({"offline": 0}, world={"software": 0})[-1]
        self.assertEqual(off["saved_h"], 0)
        local = run({"offline": 1}, world={"software": 0})[-1]
        self.assertEqual(local["attempt_h"], normal["attempt_h"])
        self.assertEqual(local["attempt_h"], local["offline_h"])
        self.assertEqual(run(world={"parts": 0})[-1]["saved_h"], 0)
        self.assertEqual(
            run({"substitute": 0}, world={"chips": 0}, years=1)[0]["orders_h"], 0
        )
        self.assertGreater(run(world={"chips": 0}, years=1)[0]["substitute_h"], 0)
        ai = run(world={"ai": 9})[-1]
        self.assertLess(ai["gwh"], normal["gwh"])
        self.assertEqual(ai["saved_h"], normal["saved_h"])

    def test_unfunded_retirement(self):
        state = opening()
        cfg = profile("near", {"life": 1})
        for offset in range(3):
            row = step(
                state,
                cfg,
                WORLD | {"year": 2027 + offset},
                LIMITS if offset == 0 else LIMITS | {"cash_m": 0},
                DEMAND,
                4.35,
            )
        self.assertGreater(row["retired_h"], 0)
        self.assertEqual(row["installed_h"], 0)
        self.assertEqual(row["renewal_m"], 0)
        self.assertEqual(row["saved_h"], 0)

    def test_domains(self):
        for change in (
            {"adoption": 1.1},
            {"capital": -1},
            {"tasks": {"care": {"review": 2}}},
            {"life": 0},
            {"tasks": {"cargo": {}}},
            {"pue": 0.5},
            {"energy_factor": float("nan")},
            {"potential": True},
            {"other": 1},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                profile("near", change)
        with self.assertRaisesRegex(ValueError, "consecutive"):
            run(world={"year": 2027})
