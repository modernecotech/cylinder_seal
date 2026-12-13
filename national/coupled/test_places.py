"""Physical bounds, carry-over and attribution for the three regional examples."""

import math
import unittest

from coupled.places import PILOTS, SITES, TERMS, update

BASE = {
    "year": 2027,
    "units": 1,
    "heat": 1,
    "irrigation": 1,
    "inflow": 1,
    "reliability": 0.8,
    "rail_open": 1,
    "cost": 1,
    "survival": 0.72,
    "pressure": 0.03,
}


def run(area, state=None, **changes):
    return update(area, state, **(BASE | changes))


class Sites(unittest.TestCase):
    def test_common_schema_and_trade_hours(self):
        schema = run("Baghdad").keys()
        self.assertEqual(set(PILOTS), set(TERMS))
        for area in PILOTS:
            term = TERMS[area]
            self.assertEqual(sum(term["trades"].values()), term["build_h"])
            self.assertTrue(all(v is None for v in SITES[area]["unknown"].values()))
            row = run(area, units=0)
            self.assertEqual(schema, row.keys())
            for value in row.values():
                self.assertIs(type(value), float)
                self.assertTrue(math.isfinite(value))
            for key in (
                "care_h",
                "travel_saved_h",
                "food_t",
                "food_value_m",
                "treated_ha",
                "established_ha",
                "maintained",
                "participants",
                "seasonal_mm3",
            ):
                self.assertEqual(row[key], 0)
            # The caller already paid for power or cut the operating blocks.
            self.assertEqual(run(area, reliability=0.5), run(area, reliability=1))

    def test_rail_changes_travel_only(self):
        walk = run("Baghdad", units=0.5, rail_open=0)
        link = run("Baghdad", units=0.5, rail_open=0.5)
        self.assertEqual(walk["travel_saved_h"], 0)
        self.assertEqual(link["travel_saved_h"], 3300)
        self.assertEqual(walk["care_h"], 330000)
        self.assertEqual(walk["care_h"], link["care_h"])
        self.assertEqual(link["care_places"], 500)

    def test_cultural_work_carries_forward_and_stops_when_done(self):
        for area, opening, due, visits in (
            ("Baghdad", 65, 95, 240),
            ("Dhi Qar", 48, 60, 72),
        ):
            stalled = run(area, units=0)
            self.assertEqual(stalled["backlog"], opening + due)
            saved = stalled.copy()
            working = run(area, stalled, year=2028, units=21)
            self.assertEqual(working["backlog"], opening + 2 * due - 21)
            self.assertEqual(working["participants"], 21 * visits)
            self.assertEqual(stalled, saved)
            clear = run(area, working, year=2029, units=1000)
            self.assertEqual(clear["backlog"], 0)
            self.assertEqual(clear["maintained"], working["backlog"] + due)
            self.assertEqual(clear["participants"], clear["maintained"] * visits)

    def test_mill_counts_only_new_grain_and_haul(self):
        row = run("Nineveh")
        self.assertEqual(row["harvest_t"], 1393738)
        self.assertEqual(row["milled_t"], 5000)
        self.assertAlmostEqual(row["food_t"], 225)
        self.assertAlmostEqual(row["haul_m"] * 1e6, 225 * 0.65 * 830 * 0.09)
        self.assertAlmostEqual((row["food_value_m"] + row["haul_m"]) * 1e6, 225 * 210)
        expensive = run("Nineveh", cost=2)
        self.assertEqual(expensive["food_t"], row["food_t"])
        self.assertAlmostEqual(
            expensive["food_value_m"], row["food_value_m"] - row["haul_m"]
        )
        self.assertLess(run("Nineveh", cost=5)["food_value_m"], 0)

    def test_mill_limited_by_contractible_harvest(self):
        full = run("Nineveh", units=150)
        self.assertEqual(full["milled_t"], 1393738 / 2)
        self.assertEqual(run("Nineveh", inflow=0)["harvest_t"], 438040)
        self.assertEqual(run("Nineveh", irrigation=0)["harvest_t"], 955698)
        hot = run("Nineveh", units=150, heat=1.5)
        self.assertLess(hot["food_t"], full["food_t"])
        dry = run("Nineveh", units=150, inflow=0, irrigation=0)
        self.assertEqual(dry["milled_t"], 0)
        self.assertEqual(dry["food_t"], 0)

    def test_marsh_matures_once_then_can_be_lost(self):
        original = run("Dhi Qar", units=0)
        first = run("Dhi Qar")
        self.assertEqual(first["healthy_ha"], original["healthy_ha"])
        self.assertAlmostEqual(first["healthy_ha"], 63000 * 0.97)
        self.assertEqual(first["pending_ha"], 400)
        second = run("Dhi Qar", first, year=2028, units=0)
        self.assertEqual(second["treated_ha"], 0)
        self.assertAlmostEqual(second["established_ha"], 288)
        self.assertAlmostEqual(second["failure_ha"], 112)
        self.assertAlmostEqual(second["healthy_ha"], first["healthy_ha"] * 0.97 + 288)
        third = run("Dhi Qar", second, year=2029, units=0, pressure=1)
        self.assertEqual(third["established_ha"], 0)
        self.assertEqual(third["healthy_ha"], 0)

    def test_marsh_season_and_lost_cohort(self):
        first = run("Dhi Qar", inflow=0.75, heat=1.5)
        self.assertEqual(first["seasonal_mm3"], 0.163)
        self.assertEqual(first["treated_ha"], 200)
        dry = run("Dhi Qar", first, year=2028, inflow=0)
        self.assertEqual(dry["failure_ha"], 200)
        for key in ("treated_ha", "established_ha", "connectivity_pct", "seasonal_mm3"):
            self.assertEqual(dry[key], 0)

    def test_marsh_cannot_outgrow_registered_boundary(self):
        row = None
        for year in range(2027, 2052):
            row = run("Dhi Qar", row, year=year, units=150, pressure=0, survival=1)
            self.assertAlmostEqual(
                sum(row[k] for k in ("healthy_ha", "pending_ha", "degraded_ha")), 180000
            )
            self.assertAlmostEqual(row["unused_ha"] + row["treated_ha"], 60000)
        self.assertEqual(row["healthy_ha"], 180000)
        self.assertEqual(row["treated_ha"], 0)
        self.assertEqual(row["connectivity_pct"], 100)

    def test_invalid_site_state_or_drivers(self):
        prior = run("Baghdad")
        with self.assertRaises(ValueError):
            run("Nineveh", prior, year=2028)
        with self.assertRaises(ValueError):
            run("Baghdad", prior, year=2029)
        for changes in (
            {"units": -1},
            {"inflow": math.nan},
            {"survival": 1.1},
            {"heat": True},
        ):
            with self.assertRaises(ValueError):
                run("Dhi Qar", **changes)
