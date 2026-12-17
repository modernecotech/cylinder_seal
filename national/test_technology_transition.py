"""Country-wide comparisons using the same resident, work and procurement accounts."""

import unittest
from math import fsum

from engine.technology import tasks
from iraq.life import replay, technology_terms
from iraq.life.handover_report import national_rows
from iraq.life.service_tools import ROUTINES
from iraq.life.settlement import Policy
from iraq.life.technology_progress import offers, transition, validate, verify


def national_run(**settings):
    inputs = technology_terms()
    inputs["policy"]["technology_progress"].update(settings)
    return replay(**inputs)


class TechnologyPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.managed = national_run()
        cls.lines = cls.managed["programme_automation"]

    def test_independent_bids(self):
        path = transition()
        bid = offers(path, 2031)
        self.assertEqual(bid["administration"], tasks.profile("extensive")["administration"])
        self.assertAlmostEqual(bid["manufacturing"]["capital_factor"], (1 + 0.52) / 2)
        self.assertEqual(offers(path, 2050), tasks.profile("near"))
        for change in (
            dict(ai={}),
            dict(robotics={"2027": "never"}),
            dict(procurement="unknown"),
            dict(learning=1),
            dict(routine_upgrade=-0.1),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(path | change)

    def test_national_coverage_and_commissioning(self):
        months = list(national_rows(self.managed))
        self.assertEqual(len(months), 288)
        self.assertEqual(len(self.managed["programme_regional_provision"]), 18 * 288)
        self.assertTrue(all(m["minimum_without_pay"] for m in months))
        self.assertFalse(months[0]["provision_met"])
        self.assertTrue(months[-1]["provision_met"])
        for k, p in tasks.profile("modest").items():
            lines = [r for r in self.lines if r["task"] == k]
            self.assertEqual(len(lines), 24)
            self.assertEqual(lines[0]["attempt_h"], 0)
            self.assertEqual(lines[1]["installed_h"], lines[0]["orders_h"])
            self.assertAlmostEqual(lines[1]["running_potential"], p["potential"])
            self.assertAlmostEqual(lines[p["life"] + 1]["retired_h"], lines[0]["orders_h"])
        self.assertGreater(sum(r["orders_h"] for r in self.lines if r["year"] == 2027), 0)
        self.assertTrue(any(r["local_support_factor"] < 1 and r["managed_h"] > 0 for r in self.lines))

    def test_audit_rebuilds_paid_fleet_and_fx(self):
        policy = Policy(**technology_terms()["policy"])
        for field in (
            "running_potential",
            "bid_quality_factor",
            "managed_h",
            "running_stock_capital",
            "opening_local_experience_h",
            "support_hours_per_unit",
            "system_fx_m",
            "parts_import_m",
        ):
            records = self.lines.copy()
            records[-1] = records[-1] | {field: records[-1][field] * 1.01 + 1}
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(policy, self.managed["national"][1:], records, self.managed["programme_monthly"])

    def test_imports_assembly_and_engineering_are_different(self):
        def costs(mode):
            result = national_run(procurement=mode)
            self.assertTrue(all(r["managed_h"] == 0 for r in result["programme_automation"]))
            if mode == "import_systems":
                self.assertGreater(
                    fsum(m["foreign_system_lot_m"] for m in result["programme_monthly"]), 0
                )
                self.assertTrue(all(r["parts_import_m"] == 0 for r in result["programme_automation"]))
                self.assertGreater(result["national"][-1]["source_machines_bn"], 0)
            return fsum(r["system_fx_m"] for r in result["programme_automation"])

        self.assertGreater(costs("import_systems"), costs("assembly"))
        self.assertGreater(fsum(r["parts_import_m"] for r in self.lines), 0)
        self.assertGreater(fsum(r["controlled_invoice_m"] for r in self.lines), 0)

    def test_equipment_changes_routines_and_still_requires_care_staff(self):
        more = national_run(routine_upgrade=0.5)
        for r in more["programme_services"]:
            if r["activity"] not in ROUTINES:
                self.assertEqual(r["routine_h"], 0)
        base = list(national_rows(self.managed))[-1]
        final = list(national_rows(more))[-1]
        self.assertGreater(final["care_posts_fte"], 0)
        self.assertLess(final["care_posts_fte"], base["care_posts_fte"])
        self.assertTrue(final["care_met"])
        self.assertLess(final["paid_fte"], base["paid_fte"])
