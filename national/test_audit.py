"""Reader price conversions and independent checks of the published accounts."""

import unittest

from iraq.audit import verify_domestic, verify_prices, verify_physical, verify_programme
from iraq.life import settings, trajectory
from iraq.life.prices import factors, price_table
from iraq.possibilities import run as experiment
from iraq import DESIGN, run


def record(y):
    return {k: "" if v is None else str(v) for k, v in y.items()}


class PublishedFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [
            dict(currency="2024 USD", population_case="fall1", experiment="ambition") | y
            for y, *_ in trajectory(settings(), [])
        ]

    def test_price_levels_do_not_change_real_output(self):
        self.assertEqual(factors(2026)["constant_2026"], factors(2026)["nominal"])
        self.assertAlmostEqual(factors(2050)["constant_2026"], 1.0816)
        self.assertAlmostEqual(factors(2050)["nominal"] / 1.0816, 1.04**24)
        original = [r.copy() for r in self.rows]
        views = price_table(self.rows)
        self.assertEqual(self.rows, original)
        self.assertEqual(len(views), 75)
        for view in views:
            verify_prices(record(view), record(self.rows[view["year"] - 2026]))
            self.assertNotIn("new_homes_completed_cumulative", view)
        self.assertIsNone(views[2]["building_works_bn"])
        real = [r for r in views if r["usd_basis"] == "constant_2026"]
        self.assertAlmostEqual(
            real[-1]["gdp_bn"] / real[0]["gdp_bn"],
            original[-1]["annual_real_gdp_bn"] / original[0]["annual_real_gdp_bn"],
        )

    def test_inflation_twice_and_extra_construction_fail(self):
        row = self.rows[-1]
        view = price_table([row])[-1]
        view["investment_bn"] *= 1.04**24
        with self.assertRaisesRegex(ValueError, "investment_bn"):
            verify_prices(record(view), record(row))
        changed = row | {
            "annual_real_gdp_bn": row["annual_real_gdp_bn"] + row["annual_building_works_bn"]
        }
        with self.assertRaisesRegex(ValueError, "GDP"):
            verify_domestic(record(changed), record(self.rows[-2]))

    def test_months_must_add_up_to_the_reported_year(self):
        result = run("integrated")
        result["annual"][0]["reserves"] += 1
        with self.assertRaisesRegex(ValueError, "closing reserves"):
            verify_programme(result, DESIGN["annual_basket_usd_resident"])

    def test_time_and_unknown_quality(self):
        r = record(experiment(condition="unknown")[-1])
        verify_physical(r)
        with self.assertRaisesRegex(ValueError, "quality evidence"):
            verify_physical(r | {"access": "0"})
        with self.assertRaisesRegex(ValueError, "time"):
            verify_physical(r | {"released": "2"})
