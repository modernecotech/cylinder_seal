"""A route solves a service problem only after funded awards, tests and operation."""

import json
import unittest
from copy import deepcopy
from math import fsum

from adaptive.capability import PRODUCTS, ROUTES, D, opening, step
from adaptive.scenarios import path, policy

ROOM = {"cash_m": 500, "fx_m": 500, "hours": 25e6, "gwh": 500, "mm3": 20}
START = path("normal")[0]


def run(future="normal", plan="adaptive", years=25, **changes):
    state = opening()
    return [step(state, w | changes, policy(plan), ROOM) for w in path(future)[:years]]


class Procurement(unittest.TestCase):
    def test_all_accounts_and_deferred_obligations(self):
        for future in ("normal", "embargo", "research", "failure", "climate"):
            balance = 0
            for r in run(future):
                cash = r["capital_m"] + r["upkeep_m"]
                self.assertLessEqual(cash, ROOM["cash_m"] + 1e-7)
                self.assertLessEqual(r["input_m"], ROOM["fx_m"] + 1e-7)
                self.assertGreaterEqual(
                    cash + 1e-7, r["input_m"] + 4.35 * r["hours"] / 1e6
                )
                self.assertAlmostEqual(
                    r["upkeep_m"], r["operation_m"] + r["research_m"] + r["inventory_m"]
                )
                self.assertAlmostEqual(
                    r["research_m"], fsum(x["cost_m"] for x in r["tests"].values())
                )
                self.assertLessEqual(r["research_m"], policy("adaptive")["research_m"])
                self.assertLessEqual(r["lab_used_h"], r["lab_h"] + 1e-7)
                for key in ("hours", "gwh", "mm3"):
                    self.assertTrue(0 <= r[key] <= ROOM[key] + 1e-7)
                balance += r["deposit_m"] - r["disposal_m"]
                self.assertAlmostEqual(balance, r["disposal_fund_m"])
                self.assertAlmostEqual(
                    r["service"], fsum(r["by_product"].values()) / len(PRODUCTS)
                )
                self.assertEqual(r["options"], sum(map(len, r["viable"].values())))
                self.assertTrue(all(0 <= v <= 1 for v in r["capabilities"].values()))
                for k, mode in r["routes"].items():
                    self.assertEqual(set(r["comparison"][k]), set(ROUTES))
                    if mode != "none":
                        self.assertIn(mode, r["viable"][k])
                    self.assertTrue(0 <= r["by_product"][k] <= 1)
            self.assertGreater(balance, 0)
            self.assertGreater(r["renewal_m"], 0)
            self.assertGreater(r["next_upkeep_m"], 0)

    def test_no_unfunded_service_or_instant_commissioning(self):
        p = policy("adaptive")
        for key in ROOM:
            s = opening()
            unavailable = step(s, START, p, ROOM | {key: 0})
            for field in ("capital_m", "upkeep_m", "trials", "service", "options"):
                self.assertEqual(unavailable[field], 0)
            self.assertGreater(unavailable["deferred_m"], 0)
        state = opening()
        initial = step(state, START, p, ROOM)
        self.assertGreater(initial["capital_m"], 0)
        self.assertAlmostEqual(initial["service"], 0.50 * 0.98)
        restored = step(state, START | {"year": 2028}, p, ROOM)
        self.assertGreater(restored["service"], initial["service"])
        self.assertEqual(initial["by_product"]["compute"], 0.49)

    def test_price_of_useful_service_includes_recurring_inputs_and_ageing(self):
        first = run(years=1)[0]
        for name, t in PRODUCTS.items():
            c = first["comparison"][name]["import"]
            life = t["life"]
            discount = [(1 + D["discount"]) ** -i for i in range(1, life + 1)]
            cost = c["capital_m"] + fsum(discount) * c["operation_m"]
            delivery = (
                t["quantity"]
                * 0.98
                * (0.80 + 0.20 * (0.55 + 0.45 * 0.98))
                * fsum(x * (1 - 0.012 * i) for i, x in enumerate(discount))
            )
            self.assertAlmostEqual(c["unit_usd"], cost / delivery)
        dear = run(years=1, kwh=0.45)[0]
        for name in PRODUCTS:
            self.assertGreater(
                dear["comparison"][name]["import"]["unit_usd"],
                first["comparison"][name]["import"]["unit_usd"],
            )

    def test_costed_negative_results_and_an_alternative_carbon_source(self):
        normal = run(plan="broad", years=8)
        tests = [
            k for r in normal for k, row in r["tests"].items() if not row["passed"]
        ]
        self.assertCountEqual(tests, ["refinery_carbon", "residue_carbon", "salt"])
        self.assertGreater(sum(r["failed_m"] for r in normal), 0)
        self.assertEqual(
            normal[-1]["comparison"]["storage"]["independent"]["reason"], "precursors"
        )
        better = run(plan="broad", years=8, quality=1.06)
        self.assertIn("refinery_carbon", better[-1]["negative_results"])
        self.assertIn("residue_carbon", better[-1]["qualified"])
        self.assertIn("salt", better[-1]["qualified"])
        self.assertIn("independent", better[-1]["viable"]["storage"])
        self.assertNotIn("independent", better[0]["viable"]["storage"])

    def test_requalification_and_learning_need_labs_and_paid_experience(self):
        normal = run("research")
        failed = run("failure")
        self.assertEqual(normal[:4], failed[:4])
        self.assertGreater(
            sum(t["failed"] for t in failed), sum(t["failed"] for t in normal)
        )
        self.assertLess(
            sum(t["options"] for t in failed), sum(t["options"] for t in normal)
        )
        imports = run(plan="imports")
        self.assertEqual(sum(t["research_m"] for t in imports), 0)
        for k, v in imports[-1]["capabilities"].items():
            self.assertLess(v, D["capability"][k])
            self.assertGreater(normal[-1]["capabilities"][k], v)

    def test_partial_embargo_spares_cannot_restore_processors(self):
        state = opening()
        p = policy("adaptive")
        base = step(state, START, p, ROOM)
        self.assertGreater(base["inventory_m"], 0)
        bare = deepcopy(state)
        bare["spares"] = dict.fromkeys(PRODUCTS, 0)
        w = START | {"year": 2028, "parts": 0, "chips": 0, "ai": 8}
        dry = step(bare, w, p, ROOM)
        stocked = step(state, w, p, ROOM)
        self.assertGreater(stocked["by_product"]["pumps"], dry["by_product"]["pumps"])
        self.assertGreater(stocked["spares_used"], 0)
        self.assertEqual(stocked["by_product"]["compute"], 0)
        self.assertEqual(stocked["engineering"], 1)
        self.assertEqual(stocked["trials"], 0)
        self.assertIsNone(stocked["comparison"]["compute"]["import"]["unit_usd"])
        json.dumps(stocked, allow_nan=False)

    def test_strategy_hurdle_and_market_are_selectable(self):
        adaptive = run(years=8)
        cheap = run("cheap", years=8)
        self.assertEqual(adaptive[:4], cheap[:4])
        self.assertLess(cheap[-1]["options"], adaptive[-1]["options"])
        self.assertTrue(all(mode == "import" for mode in cheap[-1]["routes"].values()))
        self.assertNotEqual(cheap[-1]["routes"], adaptive[-1]["routes"])
        initial = opening()
        for w in path("normal")[:6]:
            step(initial, w, policy("broad"), ROOM)
        w = path("normal")[6]
        strict = step(deepcopy(initial), w, policy("broad", {"hurdle": 0.1}), ROOM)
        relaxed = step(initial, w, policy("broad", {"hurdle": 2}), ROOM)
        self.assertGreater(relaxed["options"], strict["options"])
        self.assertEqual(relaxed["service"], strict["service"])

    def test_sequential_reproducible_and_invalid_input(self):
        self.assertEqual(run("embargo"), run("embargo"))
        s = opening()
        for w in (
            START | {"parts": -1},
            START | {"chips": 1.1},
            START | {"kwh": float("nan")},
        ):
            with self.assertRaises(ValueError):
                step(s, w, policy("broad"), ROOM)
        self.assertEqual(s, opening())
        step(s, START, policy("adaptive"), ROOM)
        with self.assertRaises(ValueError):
            step(s, START, policy("adaptive"), ROOM)
