"""Reconcile service material, time, care need and policy comparisons."""

from copy import deepcopy
from math import fsum
from unittest import TestCase

from iraq.audit import verify_productivity
from iraq.life import care_terms, development_terms, replay, wellbeing_terms
from iraq.life.catalogue import settings
from iraq.life.human import indicators
from iraq.life.publish import FEATURED, OPTIONS, TESTS
from iraq.life.settlement import InputShortfall, Policy


class Wellbeing(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.care = replay(**care_terms())
        cls.earlier = replay(**development_terms())

    def test_readers_replay_the_selected_budget(self):
        for key, t in ((FEATURED, care_terms()), ("serviceCosts", wellbeing_terms())):
            self.assertEqual(t["policy"], OPTIONS[key]["policy"])
            self.assertEqual(t["changes"], TESTS[key][1])
        self.assertNotIn("service_plan", development_terms()["policy"])
        self.assertEqual(wellbeing_terms()["policy"]["service_plan"]["care_share"], 0.5)

    def test_care_denominator_survives_smaller_orders(self):
        y, prior = self.earlier["national"][-1], self.earlier["national"][-2]
        annual = self.earlier["programme_annual"][-1]
        lines = deepcopy(self.earlier["programme_services"][-94:])
        self.assertGreater(y["care_delivery"], y["care_target_share"])
        for r in lines:
            if r["family"] == "care":
                r["ordered"] = r["delivered"]
        changed = indicators(y, annual, lines, prior)
        self.assertEqual(changed["care_delivery"], 1)
        for k in ("care_provided_h", "care_need_share", "care_target_share", "target_health_delivery"):
            self.assertEqual(changed[k], y[k])

    def test_annual_hours_are_per_adult_and_separate_from_outputs(self):
        for y, a in zip(self.care["national"][1:], self.care["programme_annual"], strict=True):
            adults = a["population"] - a["children"]
            self.assertAlmostEqual(y["care_need_share"], y["care_target_share"] * 0.18)
            self.assertAlmostEqual(y["recorded_h_per_adult"],
                                   (a["employment"] * 1600 + y["contract_voluntary_h"]) / adults)
            self.assertGreaterEqual(y["hdi_conditional"] + 1e-9, y["hdi_care_target"])
        self.assertGreater(self.care["national"][-1]["care_provided_h"],
                           self.earlier["national"][-1]["care_provided_h"])

    def test_service_fx_funds_real_inputs_once(self):
        r = self.care
        for m in r["programme_monthly"]:
            self.assertAlmostEqual(m["service_imports_m"], m["contract_fx_m"] + m["partnership_foreign_m"])
            self.assertLessEqual(m["contract_fx_m"], m["contract_bid_fx_m"] + 1e-6)
            self.assertLessEqual(m["contract_material_fx_m"], m["contract_fx_m"] + 1e-6)
            self.assertAlmostEqual(m["contract_material_t"] * 0.0003, m["contract_material_fx_m"])
        adult = r["programme_annual"][-1]["population"] - r["programme_annual"][-1]["children"]
        self.assertGreater(fsum(m["contract_material_t"] for m in r["programme_monthly"][-12:])*1000/adult, 14)
        months = deepcopy(r["programme_monthly"][:12])
        months[0]["contract_material_t"] += 1
        with self.assertRaisesRegex(ValueError, "service materials"):
            verify_productivity(r["national"][1], months, r["programme_automation"][:12],
                                r["programme_services"][:94], None, None)

    def test_no_compulsory_volunteer_hours(self):
        t = wellbeing_terms()
        t["policy"]["volunteer_hours"] = 0
        for y in replay(**t)["national"][1:]:
            self.assertAlmostEqual(y["contract_voluntary_h"], 0)
            self.assertEqual(y["recorded_h_per_adult"], y["paid_h_per_adult"])

    def test_timed_offer_never_changes_prior_years(self):
        t = care_terms()
        t["policy"]["later_investment_pct"] = 100
        later = replay(**t)
        self.assertEqual(self.care["programme_monthly"][:72], later["programme_monthly"][:72])
        self.assertTrue(all(m["investment_rate"] == 1 for m in later["programme_monthly"][72:]))

    def test_invalid_shares_are_rejected(self):
        settings(changes=dict(exportFund=0, tooling=100))
        settings(changes=dict(exportFund=100, tooling=0))
        for key in ("exportFund", "tooling"):
            with self.assertRaises(ValueError):
                settings(changes={key: 101})
        p = care_terms()["policy"]
        for key in ("later_investment_pct", "spares_floor_m", "tooling_retention"):
            with self.assertRaises(ValueError):
                Policy(**(p | {key: -1}))
        for key, value in (("care_share", 1.1), ("capacity", 2), ("materials_kg", -1), ("order_fx", 1)):
            with self.assertRaises(ValueError):
                Policy(**(p | {"service_plan": p["service_plan"] | {key: value}}))

    def test_unfunded_imports_remain_infeasible(self):
        t = wellbeing_terms()
        t["changes"]["tooling"] = 0
        with self.assertRaisesRegex(InputShortfall, "2050-01.*protected production"):
            replay(**t)
