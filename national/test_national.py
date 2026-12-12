"""Regression and counterexample tests. Run from this directory with python3 -B -m unittest."""

import unittest
from collections import defaultdict
from math import fsum

import sync_inputs
from comparison import compare
from inputs.physical import catalogue
from inputs.transition import RESIDUALS, check
from model import Data, read_json, simulate
from run import historical


class National(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Data()
        cls.mix = simulate(cls.d, "Mixed", "Central")
        cls.base = simulate(cls.d, "Continuation", "Central")

    def test_snapshots_geography_and_coverage(self):
        sync_inputs.verify()
        self.assertEqual(set(read_json("map")), {r["area"] for r in self.d.areas})
        self.assertEqual(46118793, sum(r["residents"] for r in self.d.areas))
        self.assertEqual(
            ["Halabja", "Sulaymaniyah"],
            [r["governorate"] for r in self.d.climate if r["area"] == "Sulaymaniyah"],
        )
        self.assertAlmostEqual(self.d.income, 46118793 * 201300 * 12 / 1300 / 1e6)
        self.assertEqual(len(self.mix["regions"]), 450)
        d = Data()
        d.areas[1]["residents"] += 1
        with self.assertRaisesRegex(ValueError, "census"):
            d.validate()

    def test_rail_identity_and_timing(self):
        d = Data()
        self.assertEqual(len(d.rail["services"]), 8)
        self.assertEqual(d.rail["unique_stations"], 256)
        for year, field in ((2027, "rail_annual_grid_gwh"), (2039, "rail_capital_usd")):
            with self.subTest(year=year):
                shifted = Data()
                shifted.city[year][field] += 1
                with self.assertRaisesRegex(ValueError, "rail schedule"):
                    shifted.validate()

    def test_every_month_and_failed_checks(self):
        self.assertEqual(len(self.mix["monthly"]), 300)
        for row in self.mix["monthly"]:
            self.assertLess(max(abs(row[k + "_residual"]) for k in RESIDUALS), 1e-5)
            self.assertAlmostEqual(row["ceiling_m"], self.d.p["annual_ceiling_m"] / 12)
        for k in ("served_gwh", "cash_residual", "stocks_t"):
            with self.assertRaises(ValueError):
                check(self.mix["monthly"][0] | {k: -1000})

    def test_independent_counterparty_and_stock_rebuild(self):
        balances = defaultdict(float)
        for t in self.mix["transactions"]:
            for sign, k in ((-1, "payer"), (1, "recipient")):
                balances[(t["year"], t["month"], t[k])] += sign * t["usd_m"]
        prior = 129500
        loans = 0
        stocks = 0
        for m in self.mix["monthly"]:
            for account in ("central", "KRI", "governorates"):
                self.assertAlmostEqual(balances[(m["year"], m["month"], account)], 0)
            prior += m["gross_borrowing_m"] - m["principal_m"]
            loans += m["new_credit_m"] - m["repaid_credit_m"]
            stocks += m["inputs_t"] - m["recovered_t"] - m["residual_waste_t"]
            self.assertAlmostEqual(m["debt_m"], prior)
            self.assertAlmostEqual(m["working_credit_m"], loans)
            self.assertAlmostEqual(m["stocks_t"], stocks, places=5)

    def test_regional_and_household_rollups(self):
        for annual, reference in zip(self.mix["annual"], self.base["annual"], strict=True):
            areas = [r for r in self.mix["regions"] if r["year"] == annual["year"]]
            hh = [r for r in self.mix["households"] if r["year"] == annual["year"]]
            self.assertAlmostEqual(sum(r["allocation_m"] for r in areas), annual["committed"])
            self.assertAlmostEqual(sum(r["net_jobs"] for r in areas), annual["net_jobs"])
            self.assertAlmostEqual(
                sum(r["income_usd_person"] * r["people"] for r in hh) / annual["population"],
                annual["income"],
            )
            self.assertAlmostEqual(
                sum(r["bill_relief_usd_person"] * r["people"] for r in hh) / 1e6, annual["bill_relief"]
            )
            self.assertAlmostEqual(sum(r["city_cash_m"] for r in areas), annual["city"])
            self.assertAlmostEqual(
                sum(r["household_change_m"] for r in areas),
                annual["bill_relief"]
                + annual["worker"]
                + annual["dividend"]
                + (annual["income"] - self.d.income * 1e6 / 46118793) * annual["population"] / 1e6,
            )
            self.assertAlmostEqual(annual["ceiling"], reference["ceiling"])

    def test_baghdad_single_charge_and_tail(self):
        rail = sum(y["rail"] for y in self.mix["annual"])
        self.assertAlmostEqual(rail, 17532.28493529193)
        self.assertAlmostEqual(self.mix["annual"][-1]["city"], 498.13855025886554)
        self.assertAlmostEqual(self.mix["annual"][20]["city"], 498.6604650646603)
        self.assertNotEqual(self.mix["annual"][21]["host"], self.mix["annual"][19]["host"])
        self.assertAlmostEqual(fsum(m["rail_gwh"] for m in self.mix["monthly"]), 13 * 978.2819567920684)
        for y in self.mix["annual"]:
            self.assertAlmostEqual(
                y["existing"]
                - sum(m["interest_m"] for m in self.mix["monthly"] if m["year"] == y["year"]),
                (155.4 - 2.5) * 1e6 / 1300,
            )
        d = Data()
        d.city[2027]["integrated_public_cash_usd"] += 100
        with self.assertRaisesRegex(ValueError, "overlap"):
            d.validate()

    def test_non_cash_benefits_and_dividends(self):
        cooling = simulate(self.d, "Cooling", "Central")
        self.assertLess(cooling["annual"][0]["load"], self.base["annual"][0]["load"])
        self.assertAlmostEqual(cooling["annual"][0]["revenue"], self.base["annual"][0]["revenue"])
        self.assertFalse(any(r["dividend"] for r in self.mix["annual"]))
        paid = simulate(self.d, "Storage", "Worker ownership", {"audited": True, "performance": 1.6})
        self.assertGreater(sum(r["dividend"] for r in paid["annual"]), 0)
        for s in paid["firms"]:
            self.assertLessEqual(
                s["worker"] + s["citizen"],
                max(0, s["unsubsidised"] - s["reserve"] - s["reinvest"]) + 1e-7,
            )

    def test_physical_holds_and_limits(self):
        r = simulate(self.d, "Storage", "Central", {"storage": "integrated cells"})
        self.assertEqual(sum(x["discharge"] for x in r["annual"]), 0)
        self.assertTrue(
            all(x["limit"] == "qualification" for x in r["applications"] if x["id"] == "battery")
        )
        self.assertTrue(
            all(
                x["pet"] <= self.d.t["pet_feed_t_y"] and x["hdpe"] <= self.d.t["hdpe_feed_t_y"]
                for x in self.mix["annual"]
            )
        )
        d = Data()
        d.p["lab_hours"] = 0
        self.assertEqual(simulate(d, "Mixed", "Central")["annual"][0]["committed"], 0)
        held = simulate(self.d, "Cooling", "Commercial screen")
        self.assertTrue(all(r["legacy"] == 1000 for r in held["annual"]))

    def test_oil_water_and_ai_shocks(self):
        down = simulate(self.d, "Mixed", "Oil disruption")
        self.assertTrue(any(r["service_gap"] > 0 for r in down["annual"]))
        self.assertTrue(any(r["external_gap"] > 0 for r in down["annual"]))
        self.assertEqual(down["annual"][4]["committed"], 0)
        self.assertLess(
            simulate(self.d, "Mixed", "Drought")["annual"][4]["food_saved"],
            self.mix["annual"][4]["food_saved"],
        )
        ai = simulate(self.d, "Mixed", "Rapid AI")["annual"][-1]
        self.assertGreater(ai["ai_power"], self.mix["annual"][-1]["ai_power"])
        self.assertLessEqual(ai["ai_power"], self.d.host["max_facility_gwh_year"] + 1e-6)
        self.assertLess(ai["employment"], self.mix["annual"][-1]["employment"])

    def test_commercial_holds_are_reported(self):
        package = "Cooling"
        scenario = "Commercial screen"
        held = simulate(self.d, package, scenario)["annual"]
        report = compare(package, scenario, held, self.base["annual"])
        self.assertEqual(report["outcome"], "all proposals held")
        self.assertEqual(report["capital_m"], 0)
        self.assertEqual(report["authorization_m"], report["existing_m"])

    def test_calibration_and_tables(self):
        a, b = catalogue(self.d.t)
        self.assertEqual((len(a), len(b)), (210, 9))
        self.assertTrue(all(r["treasury_cash_usd"] == 0 for r in a))
        self.assertTrue(all(r["usd_per_useful_kwh"] > 0 for r in b))
        rows = historical(self.d)
        self.assertAlmostEqual(rows[0]["error"], -10.9)
        self.assertEqual(sum(r["comparison"].startswith("Grid") for r in rows), 8)
