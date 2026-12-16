"""Regression checks for Iraqi technology, human outcomes and service constraints."""

from copy import deepcopy
from math import fsum
from unittest import TestCase

from iraq.audit import verify_development
from iraq.life import development_terms, family_terms, replay
from iraq.life.catalogue import settings
from iraq.life.human import IRAQ, SITES, indicators, indices
from iraq.life.publish import OPTIONS, TESTS
from iraq.life.settlement import Policy


class HumanOutcomes(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = development_terms()
        cls.run_data = replay(**cls.terms)
        cls.years = cls.run_data["national"][1:]

    def test_unrounded_undp_components_and_score_bounds(self):
        inputs = {k: IRAQ[k] for k in ("life_years", "expected_school_years", "mean_school_years", "gni_ppp")}
        self.assertEqual(round(indices(**inputs)["hdi"], 3), IRAQ["hdi"])
        self.assertEqual(indices(20, 0, 0, 100)["hdi"], 0)
        self.assertEqual(indices(85, 18, 15, 75000)["hdi"], 1)
        self.assertEqual(indices(85, 18, 15, 150000)["hdi"], 1)
        self.assertEqual(indices(85, 9, 15, 100)["education_index"], 0.75)
        with self.assertRaises(ValueError):
            indices(75, 13, 8, float("nan"))

    def test_goal_never_increases_entitlement_or_scores_an_unbuilt_school(self):
        first = self.years[0]
        self.assertEqual(first["life_years"], IRAQ["life_years"])
        self.assertEqual(first["mean_school_years"], IRAQ["mean_school_years"])
        self.assertEqual(first["hdi_conditional"], first["hdi_income_only"])
        latest = self.years[-1]
        before = latest.copy()
        frozen = indicators(latest, self.run_data["programme_annual"][-1],
                            self.run_data["programme_services"][-94:], self.years[-2], effect=0)
        self.assertEqual(frozen["hdi_conditional"], frozen["hdi_income_only"])
        self.assertEqual(before, latest)
        self.assertLess(latest["hdi_income_only"], latest["hdi_half_response"])
        self.assertLess(latest["hdi_half_response"], latest["hdi_conditional"])
        for y in self.years:
            if not y["open_schools"] or not y["open_campuses"]:
                self.assertEqual(y["education_delivery"], 0)
            self.assertLessEqual(y["health_delivery"], y["care_delivery"])
            self.assertLessEqual(y["education_delivery"], y["learning_delivery"])

    def test_paid_equipment_and_local_management_start_in_different_years(self):
        self.assertEqual(self.years[0]["managed_share"], 0)
        first = next(i for i, r in enumerate(self.years) if r["local_module_bn"])
        self.assertGreater(first, 0)
        self.assertEqual(self.years[first]["managed_share"], 0)
        self.assertGreater(self.years[first + 1]["managed_share"], 0)
        for i, y in enumerate(self.years):
            tasks = self.run_data["programme_automation"][12*i:12*(i+1)]
            self.assertAlmostEqual(y["task_capital_bn"], y["equipment_iraqi_bn"] + y["equipment_fx_bn"])
            self.assertLessEqual(y["local_module_bn"], y["integration_orders_bn"] + 1e-7)
            self.assertLessEqual(y["technology_return_bn"], y["repair_local_bn"])
            self.assertLessEqual(y["service_reassigned_h"], y["contract_paid_h"])
            self.assertAlmostEqual(y["task_work_h"] - y["task_saved_h"] + y["task_support_h"]
                                   + y["service_reassigned_h"], y["required_work_h"])
            self.assertTrue(all(0 <= r["managed_order_h"] <= r["orders_h"] + 1e-6 for r in tasks))

    def test_rollout_changes_new_orders_before_it_changes_hours(self):
        terms = development_terms()
        rule = terms["policy"]["local_technology"]
        years = rule["ramp_years"]
        rule["ramp_years"] = 1
        self.assertEqual(terms["policy"], OPTIONS["immediateDevelopment"]["policy"])
        fast = replay(**terms)
        self.assertGreater(years, 1)
        for initial, now in zip(self.run_data["programme_automation"][:12], fast["programme_automation"][:12]):
            self.assertAlmostEqual(initial["orders_h"] * years, now["orders_h"], delta=1e-5)
            self.assertEqual(initial["saved_h"], now["saved_h"])
        self.assertLess(fast["national"][2]["required_work_h"], self.years[1]["required_work_h"])
        self.assertEqual(self.terms["policy"]["local_technology"]["ramp_years"], years)

    def test_design_is_required_and_controls_have_an_operating_effect(self):
        terms = development_terms()
        terms["policy"]["local_technology"]["design_share"] = 0
        imported = replay(**terms)["national"][1:]
        self.assertTrue(all(y["managed_share"] == y["technology_return_bn"] == 0 for y in imported))
        self.assertGreater(fsum(y["task_service_fx_bn"] for y in imported),
                           fsum(y["task_service_fx_bn"] for y in self.years))
        self.assertLess(self.years[-1]["required_work_h"], imported[-1]["required_work_h"])

    def test_service_time_is_optional_and_counted(self):
        terms = development_terms()
        terms["policy"]["local_technology"]["public_redeployment"] = 0
        other = replay(**terms)["national"][-1]
        self.assertEqual(other["service_reassigned_h"], 0)
        self.assertLess(other["learning_delivery"], self.years[-1]["learning_delivery"])
        self.assertLess(other["hdi_conditional"], self.years[-1]["hdi_conditional"])

    def test_infrastructure_bids_use_the_actual_construction_schedule(self):
        old = replay(**family_terms())
        self.assertGreater(self.years[8]["open_schools"], old["national"][9]["open_schools"])
        for i, y in enumerate(self.years):
            sites = {v["id"]: v for v in self.run_data["construction"] if v["year"] == y["year"]}
            for site in SITES:
                self.assertEqual(y["open_" + site], sites[site]["operational"])
                self.assertEqual(y[site + "_investment_bn"], sites[site]["investment_bn"])
            self.assertLessEqual(y["network_paid_bn"], y["programmes_bn"] + 1e-6)

    def test_return_already_in_other_income_and_not_in_guarantee(self):
        for h in self.run_data["programme_statements"]:
            self.assertAlmostEqual(h["issued_iqd"], h["current_issue_iqd"] + h["claim_issue_iqd"]
                                   + h["family_iqd"])
            self.assertAlmostEqual(h["no_earnings_gap_iqd"], max(0, h["required_iqd"] - h["guaranteed_iqd"]))
        final = self.run_data["programme_statements"][-4:]
        self.assertGreater(final[0]["technology_return_iqd"], 0)
        for h in final:
            self.assertAlmostEqual(final[0]["technology_return_iqd"], h["technology_return_iqd"])

    def test_reviewed_controls_and_reference_path(self):
        self.assertEqual(self.terms["policy"], OPTIONS["humanDevelopment"]["policy"])
        self.assertEqual(self.terms["changes"], TESTS["humanDevelopment"][1])
        self.assertNotIn("local_technology", family_terms()["policy"])
        settings(changes={"invest": 50, "robot": 65, "eff": 8})
        for bad in ({"invest": 101}, {"robot": -1}, {"eff": float("inf")}):
            with self.assertRaises(ValueError):
                settings(changes=bad)
        policy = self.terms["policy"]
        for field, x in (("ramp_years", 0), ("ramp_years", 1.5), ("order_fraction", 1.1),
                         ("qualification_cost", 0), ("design_share", 1.1), ("scope_gain", -1),
                         ("paid_cover", True), ("resident_return", 2), ("public_redeployment", -1)):
            with self.assertRaises(ValueError):
                Policy(**(policy | dict(local_technology=policy["local_technology"] | {field: x})))

    def test_audit_detects_inventory_income_or_outcome_tampering(self):
        r, policy = self.run_data, self.terms["policy"]
        lots = {}
        for i, y in enumerate(self.years):
            args = (r["programme_annual"][i], r["programme_monthly"][12*i:12*(i+1)],
                    r["programme_automation"][12*i:12*(i+1)],
                    r["programme_services"][94*i:94*(i+1)], self.years[i-1] if i else None, policy)
            if i == 23:
                for k in ("hdi_conditional", "equipment_fx_bn", "local_module_bn",
                          "technology_return_bn", "qualification_stock_bn", "managed_share"):
                    with self.assertRaises(ValueError):
                        verify_development(y | {k: y[k]+1}, *args, deepcopy(lots))
                bad = deepcopy(args)
                bad[2][0]["managed_h"] += 10000
                with self.assertRaises(ValueError):
                    verify_development(y, *bad, deepcopy(lots))
            verify_development(y, *args, lots)
