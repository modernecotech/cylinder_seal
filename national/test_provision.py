"""Physical orders must consume resources and reach people before they count."""

from math import fsum
from unittest import TestCase

from iraq.audit import verify_provision
from iraq.life import provision_terms, replay, transition_terms
from iraq.life.publish import OPTIONS, TESTS
from iraq.life.security import alternatives, assess
from iraq.life.settlement import Policy


class PhysicalProvision(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = provision_terms()
        cls.result = replay(**cls.terms)
        cls.months = cls.result["programme_monthly"]
        cls.years = cls.result["national"][1:]
        cls.reference = replay(**transition_terms())

    def test_readers_offer_the_same_physical_plan(self):
        self.assertEqual(self.terms["changes"], TESTS["physicalProvision"][1])
        self.assertEqual(self.terms["policy"], OPTIONS["physicalProvision"]["policy"])
        self.assertNotIn("provision", transition_terms()["policy"])
        for invalid in ("water", ["other"], ["care", "care"]):
            with self.assertRaisesRegex(ValueError, "physical provision"):
                Policy(**(self.terms["policy"] | dict(provision=invalid)))
        with self.assertRaisesRegex(ValueError, "deferred care"):
            Policy(**(self.terms["policy"] | dict(provision=["water"], care_after_opening=True)))

    def test_income_cannot_certify_an_unconnected_home(self):
        score = assess(self.result)
        self.assertTrue(score["timing_test_passed"])
        self.assertFalse(score["universal_access_verified"])
        self.assertEqual(score["months_short_municipal"], 0)
        self.assertEqual(score["months_short_process"], 0)
        self.assertGreater(score["months_short_farm"], 0)
        self.assertEqual(score["months_short_essential_power"], 0)
        self.assertEqual(score["months_short_care"], 288)
        self.assertEqual(score["years_with_unknown_joint_access"], 24)
        self.assertGreater(score["years_with_housing_gap"], 0)
        self.assertLess(
            score["years_with_housing_gap"], assess(self.reference)["years_with_housing_gap"]
        )

    def test_repairs_and_new_builds_arrive_once_after_commissioning(self):
        rows = self.result["construction"]
        for key, bid in (("homes", "home_bid_bn"), ("repairs", "repair_bid_bn")):
            orders = [r for r in rows if r["id"] == key and r["year"] >= 2027]
            self.assertEqual(len(orders), 24)
            for order, y in zip(orders, self.years, strict=True):
                self.assertGreater(order["due_year"], y["year"])
                self.assertLessEqual(order["investment_bn"], y[bid] + 1e-7)
                self.assertAlmostEqual(
                    order["ready"], fsum(r["starts"] for r in orders if r["due_year"] == y["year"])
                )
        self.assertTrue(all(y["remaining_gap"] < 1e-6 for y in self.years if y["year"] >= 2037))

    def test_housing_continuity_uses_existing_site_resources(self):
        case = provision_terms()
        case["policy"]["maintain_housing"] = False
        other = replay(**case)
        shared = other["national"][1:]
        self.assertTrue(any(y["remaining_gap"] > 1 for y in shared if y["year"] >= 2037))
        # Check the first year when the two strategies actually diverge.
        def housing(result):
            return {
                r["year"]: r["investment_bn"]
                for r in result["construction"] if r["id"] == "homes"
            }

        keep, plain = housing(self.result), housing(other)
        y, old = next(
            (a, b) for a, b in zip(self.years, shared, strict=True)
            if keep[a["year"]] > plain[a["year"]] + 1e-6
        )
        self.assertAlmostEqual(y["task_build_pool_h"], old["task_build_pool_h"], places=4)
        self.assertLessEqual(y["network_paid_bn"], old["network_paid_bn"] + 1e-6)
        self.assertLessEqual(y["network_site_h"] + y["task_setup_h"], old["task_build_pool_h"] + 1e-5)

    def test_replacement_and_civil_orders_share_installers(self):
        self.assertGreater(max(y["grid_advance_replacement_mw"] for y in self.years), 0)
        for y in self.years:
            self.assertLessEqual(y["task_setup_h"] + y["network_site_h"], y["task_build_pool_h"] + 1e-5)
        for field in ("unserved_gwh", "water_short"):
            self.assertLess(
                self.result["programme_annual"][-1][field], self.reference["programme_annual"][-1][field]
            )
        # In this path incumbent supply alone cannot cover the summer peak.
        run = replay(**(self.terms | dict(population="medium")))
        july = next(m for m in run["programme_monthly"] if (m["year"], m["month"]) == (2048, 7))
        self.assertGreater(july["task_grid_gwh"], 0)
        self.assertAlmostEqual(july["essential_short_gwh"], 0)
        self.assertAlmostEqual(july["essential_ratio"], 1)
        self.assertLessEqual(july["reserved_gwh"], july["served_gwh"] + 1e-6)

    def test_supplement_reuses_only_released_payroll(self):
        self.assertTrue(any(m["extra_care_m"] > 0 for m in self.months))
        self.assertTrue(any(m["care_room_m"] == 0 for m in self.months))
        for m in self.months:
            self.assertLessEqual(m["extra_care_m"], m["care_room_m"] + 1e-6)
            self.assertLessEqual(m["extra_care_staff_h"], m["reassigned_h"] + 1e-6)
            self.assertLessEqual(m["reassigned_h"], m["available_service_h"] + 1e-6)
            self.assertAlmostEqual(m["contract_cost_m"], m["direct_service_m"] + m["extra_care_m"])
            self.assertLessEqual(m["extra_care_fx_m"], m["service_imports_m"] + 1e-6)
            if m["care_room_m"] == 0:
                self.assertEqual(m["extra_care_h"], 0)
        for y in self.years:
            self.assertEqual(y["care_need_h"], y["care_target_h"])
        self.assertGreater(
            self.years[-1]["care_need_share"], self.reference["national"][-1]["care_need_share"]
        )
        self.assertGreater(
            self.years[-1]["paid_h_per_adult"], self.reference["national"][-1]["paid_h_per_adult"]
        )

    def test_unavailable_shifts_are_not_replaced_by_imaginary_volunteers(self):
        terms = provision_terms()
        terms["policy"]["local_technology"]["public_redeployment"] = 0
        run = replay(**terms)
        self.assertTrue(
            all(m["extra_care_h"] == m["extra_care_m"] == 0 for m in run["programme_monthly"])
        )

    def test_delayed_completion_can_require_staging_extra_services(self):
        terms = provision_terms()
        terms["policy"]["industry"]["build_years"] = 4
        offers = dict(alternatives(terms))
        first = offers["No extra wallet imports"]
        deferred = offers["No extra wallet imports / extra care after opening"]
        self.assertGreater(assess(replay(**first))["short_months"], 0)
        run = replay(**deferred)
        score = assess(run)
        self.assertEqual(score["financial_short_months"], 0)
        self.assertEqual(score["exposed_months"], 0)
        self.assertEqual(score["goods_short_months"], 32)
        self.assertEqual(score["first_missing_goods"], "Clothing and footwear")
        self.assertFalse(score["timing_test_passed"])
        opening = next(y["year"] for y in run["national"][1:] if y["industrial_opened_bn"] > 0)
        for m in run["programme_monthly"]:
            if m["year"] < opening:
                self.assertEqual(m["extra_care_limit"], "opening")
                self.assertEqual(m["extra_care_h"], 0)
                self.assertGreater(m["base_care_h"], 0)
        self.assertGreater(run["programme_monthly"][-1]["extra_care_h"], 0)

    def test_tampering_with_physical_delivery_fails_the_audit(self):
        months = self.months[-12:]
        for k in (
            "farm_mm3",
            "extra_care_h",
            "extra_care_staff_h",
            "extra_care_fx_m",
            "essential_short_gwh",
        ):
            altered = [months[0] | {k: months[0][k] + 1e10}, *months[1:]]
            with self.assertRaises(ValueError):
                verify_provision(self.years[-1], self.result["programme_annual"][-1], altered, True)
