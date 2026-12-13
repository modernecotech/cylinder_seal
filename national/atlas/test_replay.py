"""Tests for place spillovers, irrigation, liabilities and repeated experiments."""

import unittest

try:
    import numpy as np
except ModuleNotFoundError:
    np = None
else:
    from atlas.__main__ import ledger
    from atlas.campaign import pack, rank, replay, specifications
    from atlas.engine import backdrop, run
    from atlas.register import register


@unittest.skipIf(np is None, "NumPy required for spatial replay")
class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = backdrop("central")
        cls.names = [a["id"] for a in register()]
        cls.n, cls.h, _ = run(cls.b, ["combined"], detail=True)

    def test_shared_basin_under_complete_abstraction_loss(self):
        b = backdrop("central", {"abstraction_cap_km3": 0})
        n, h, _ = run(b, ["industry"], detail=True)
        self.assertEqual(n["water_mm3"][0], 0)
        self.assertEqual(n["generation_gwh"][0], 0)
        for record in h:
            grain = record["local"]["harvest_t"][0]
            self.assertEqual(grain[self.names.index("Wasit")], 0)
            self.assertGreater(grain[self.names.index("Nineveh")], 0)
        self.assertEqual(
            run(backdrop("central", {"inflow": 0}), ["industry"])[0]["harvest_t"][0], 0
        )

    def test_earlier_restoration_uses_more_water(self):
        n, h, _ = run(self.b, ["combined"], {"starts": {"restore": 2027}}, detail=True)
        j = self.names.index("Dhi Qar")
        self.assertGreater(
            h[-1]["local"]["habitat_pct"][0, j],
            self.h[-1]["local"]["habitat_pct"][0, j],
        )
        self.assertGreater(n["water_mm3"][0], self.n["water_mm3"][0])

    def test_funding_one_place_can_displace_another(self):
        n, h, _ = run(self.b, ["combined"], {"location": {"Basra": 3}}, detail=True)
        j = self.names.index("Basra")
        self.assertGreater(
            h[-1]["local"]["food_t"][0, j], self.h[-1]["local"]["food_t"][0, j]
        )
        self.assertLess(n["food_t"][0], self.n["food_t"][0])
        self.assertEqual(n["allocated_m"][0], self.n["allocated_m"][0])

    def test_delivery_subtracts_freight_and_needs_buyers(self):
        b = backdrop("central", {"cost": 4})
        _, h, _ = run(b, ["industry"], detail=True)
        j = self.names.index("Nineveh")
        end = h[-1]["local"]
        self.assertGreater(end["packed_t"][0, j], 0)
        self.assertEqual(end["routed_t"][0, j], 0)
        self.assertGreater(end["grain_value_m"][0, j], 0)
        self.assertLess(end["delivered_t"][0, j], end["packed_t"][0, j])

    def test_tail_covers_all_debt_retirement_and_replacement(self):
        rows = ledger(self.h, self.names)
        self.assertEqual(len(rows["years"]), 25)
        for key, total in [
            ("settlement_m", "debt_m"),
            ("renewal_m", "renewal_m"),
            ("deposit_release_m", "decommission_fund_m"),
        ]:
            self.assertAlmostEqual(
                sum(sum(r[key].values()) for r in rows["after"]), self.n[total][0]
            )
        pv = sum(
            sum(r["renewal_m"].values()) / 1.03 ** (r["year"] - 2027)
            for r in rows["after"]
        )
        self.assertAlmostEqual(pv, self.n["tail_0.03_m"][0])

    def test_overnight_debt_freeze_falls_due_after_end(self):
        n, h, _ = run(
            self.b, ["combined"], {"term": 1, "budget_path": {"2049": 0}}, detail=True
        )
        self.assertGreater(n["overdue_m"][0], 0)
        self.assertAlmostEqual(
            h[-1]["inherited"][0]["settlement_m"].sum(), n["debt_m"][0]
        )

    def test_same_technology_different_returns_and_area_bounds(self):
        for design in ["automation", "mixed-003"]:
            a, _, _ = run(self.b, [design], {"ownership": 0})
            b, _, _ = run(self.b, [design], {"ownership": 1})
            self.assertEqual(a["shared_m"][0], 0)
            self.assertEqual(b["other_owners_m"][0], 0)
            self.assertGreater(b["shared_m"][0], 0)
            self.assertAlmostEqual(
                a["income_m"][0] + a["other_owners_m"][0], b["income_m"][0]
            )
            self.assertEqual(a["delivered_t"][0], b["delivered_t"][0])

    def test_published_instructions_survive_singleton_replay(self):
        keys = specifications()
        self.assertEqual(len(keys), 3072)
        subset = keys[0:4]
        n, _, d = run(self.b, subset)
        batch = pack("central", d, n)
        for key, row in zip(subset, batch, strict=True):
            single, _, plans = run(self.b, [key], detail=True)
            replay(pack("central", plans, single), [row])

    def test_preference_reversal_is_transparent(self):
        x = [
            {"min_access_pct": 40, "max_cost_m": 40},
            {"min_access_pct": 50, "max_cost_m": 60},
        ]
        self.assertEqual(rank(x, {"min_access_pct": 1})[0]["min_access_pct"], 50)
        self.assertEqual(rank(x, {"max_cost_m": 1})[0]["min_access_pct"], 40)
        self.assertEqual(len(rank(x, {"min_access_pct": 1, "max_cost_m": 1})), 2)
        with self.assertRaises(ValueError):
            rank(x, {"max_cost_m": -1})
