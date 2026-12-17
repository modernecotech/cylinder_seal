"""Contracts for the national open-trade and industry transition."""

from collections import Counter
from math import fsum
import unittest

from iraq.life import gateway_terms, replay
from iraq.life.catalogue import PRODUCTS
from iraq.life.gateway import BRANCHES, INDUSTRIES, IREM_BN, IREM_KM
from iraq.life.security import assess
from iraq.life.settlement import Policy


class GatewayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = replay(**gateway_terms())
        cls.tariff = replay(**gateway_terms(duty=0.02))

    def test_country_and_unconditional_order(self):
        self.assertEqual(set(BRANCHES), {p["name"] for p in PRODUCTS})
        self.assertEqual(set(BRANCHES.values()), set(INDUSTRIES))
        run = self.base
        self.assertEqual(len(run["programme_gateway_lines"]), 24 * 60)
        self.assertEqual(len(run["programme_gateway_skills"]), 24 * 60)
        self.assertEqual(len(run["programme_monthly"]), 288)
        check = assess(run)
        self.assertTrue(check["timing_test_passed"])
        self.assertFalse(check["universal_access_verified"])
        self.assertGreater(check["months_short_care"], 0)

    def test_real_courses_and_single_use_of_staff_and_connections(self):
        qualified = Counter()
        seats = Counter()
        fees = Counter()
        network = Counter()
        mentors = Counter()
        for row in self.base["programme_gateway_skills"]:
            year, k = row["year"], row["product"]
            self.assertAlmostEqual(qualified[k], row["available_specialists"])
            self.assertAlmostEqual(
                max(0, row["required_specialists"] - qualified[k]),
                sum(row[f] for f in ("awaiting_mentor", "awaiting_seat", "awaiting_funds", "enrolled")),
            )
            qualified[k] += row["qualified_next_year"]
            seats[year] += row["enrolled"]
            fees[year] += row["tuition_m"]
            mentors[year, row["industry"]] += row["enrolled"] - 0.01 * row["available_specialists"]
        for (_, industry), mentored in mentors.items():
            self.assertLessEqual(mentored, 0.01 * int(INDUSTRIES[industry]["employed_2021"]) + 1e-7)
        for line in self.base["programme_gateway_lines"]:
            self.assertLessEqual(line["specialists_used"], line["qualified"] + 1e-7)
            network[line["year"], INDUSTRIES[line["industry"]]["network"]] += line["network_units"]
            self.assertAlmostEqual(
                line["requested_bn"],
                sum(
                    line[k] for k in ("skills_gap_bn", "network_gap_bn", "other_gap_bn", "delivered_bn")
                ),
            )
            self.assertAlmostEqual(
                line["net_fx_bn"], line["receipts_bn"] - line["imported_inputs_bn"] - line["selling_bn"]
            )
        for work in self.base["programme_gateway_works"]:
            year, k = work["year"], work["network"]
            self.assertLessEqual(network[year, k], work["operating"] + 1e-6)
            if k == "campuses":
                self.assertLessEqual(seats[year], work["operating"] * 500 + 1e-6)
            if work["added_target"] > 1e-6:
                self.assertGreaterEqual(
                    work["base_units"] + work["added_target"] + 1e-6, work["required_operating"]
                )
        self.assertGreater(sum(fees.values()), 0)
        for year, paid in fees.items():
            self.assertAlmostEqual(
                paid,
                fsum(
                    m["specialist_paid_m"] for m in self.base["programme_monthly"] if m["year"] == year
                ),
            )

    def test_rail_and_materials_are_paid_before_use(self):
        due = Counter()
        paid = 0
        for y in self.base["national"][1:]:
            year = y["year"]
            rail = next(a for a in self.base["construction"] if a["year"] == year and a["id"] == "rail")
            paid += y["rail_upgrade_bn"]
            self.assertLessEqual(y["rail_upgrade_bn"], rail["investment_bn"])
            due[rail["due_year"]] += y["rail_upgrade_bn"]
            complete = sum(a for k, a in due.items() if k <= year) >= IREM_BN - 1e-9
            self.assertEqual(y["rail_reopened_km"], IREM_KM if complete else 0)
        self.assertAlmostEqual(paid, IREM_BN)
        plants = self.base["processors"]
        self.assertTrue(any(p["avoided_bn"] for p in plants))
        for p in plants:
            self.assertEqual(p["raw_exports_bn"], 0)
            if p["used_lots"]:
                self.assertLessEqual(p["opening_year"], p["year"])
        self.assertAlmostEqual(
            fsum(p["avoided_bn"] - p["imported_bn"] for p in plants),
            fsum(y["local_input_saving_bn"] for y in self.base["national"][1:]),
        )

    def test_duty_is_domestic_and_protection_does_not_force_a_wallet_choice(self):
        for run, rate in ((self.base, 0), (self.tariff, 0.02)):
            due = 0
            for m in run["programme_monthly"]:
                self.assertAlmostEqual(m["customs_paid_m"], due)
                due = m["household_imports_m"] * rate
                self.assertAlmostEqual(m["customs_due_m"], due)
                self.assertAlmostEqual(m["fx_residual"], 0, places=6)
            self.assertEqual(any(m["customs_paid_m"] > 0 for m in run["programme_monthly"]), bool(rate))
        buyers = {m["wallet_choice"] for m in self.base["programme_monthly"] if m["wallet_paired_m"] > 0}
        self.assertEqual(buyers, {"home", "foreign"})
        for i, y in enumerate(self.base["national"][1:]):
            prev = self.base["national"][i]
            installed = next(
                m
                for m in self.base["programme_automation"]
                if m["year"] == y["year"] and m["task"] == "manufacturing"
            )
            saving = installed["saved_h"] / installed["gross_h"] if installed["gross_h"] else 0
            local = (
                prev["source_machines_bn"] / prev["source_machines_orders_bn"]
                if prev.get("source_machines_orders_bn")
                else 0
            )
            self.assertAlmostEqual(y["gateway_maintenance"], 12 * (1 - local * saving))

    def test_invalid_bids_and_qualifications_fail_closed(self):
        for change in (
            dict(duty=0.1),
            dict(completion=1.01),
            dict(course_usd=0),
            dict(additional_products={"new": "missing"}),
            dict(network_intensity=-1),
        ):
            p = gateway_terms()["policy"]
            p["gateway"].update(change)
            with self.assertRaises(ValueError):
                Policy(**p)
        self.assertEqual(gateway_terms()["policy"]["gateway"]["duty"], 0)

    def test_early_grid_orders_cover_peak_care_from_paid_plant(self):
        def combined(early):
            t = gateway_terms()
            p = t["policy"]
            p["technology_progress"].update(
                ai={"2027": "extensive", "2032": "near"}, robotics={"2027": "extensive", "2037": "near"}
            )
            p["gateway"].update(supervisor_share=0.05, early_replacement=early)
            return replay(**t)

        same_year, earlier = combined(False), combined(True)

        def summer(run):
            return [m for m in run["programme_monthly"] if m["year"] == 2046 and m["month"] in (7, 8)]

        self.assertTrue(all(m["care_gap_h"] > 0 and m["care_spare_gwh"] < 1e-9 for m in summer(same_year)))
        self.assertTrue(all(m["care_gap_h"] < 1e-6 and m["care_grid_gwh"] > 0 for m in summer(earlier)))
        self.assertTrue(assess(earlier)["timing_test_passed"])
        changes = [
            y["grid_capital_bn"] - x["grid_capital_bn"]
            for x, y in zip(same_year["national"][1:], earlier["national"][1:], strict=True)
            if x["year"] < 2046
        ]
        self.assertGreater(max(changes), 0)
