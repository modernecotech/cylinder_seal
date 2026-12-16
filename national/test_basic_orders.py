"""Regression cases for category starvation, return costs and timing of savings."""

from copy import deepcopy
from math import fsum
from unittest import TestCase
import json

from iraq.audit import verify_processors
from iraq.life import default_terms, equipped_terms, replay
from iraq.life.catalogue import DATA, DESIGN
from iraq.life.resources import validate
from iraq.life.security import assess, refinements, timing_margin
from iraq.life.settlement import Policy

FOOD, _, CLOTHES, *_ = DESIGN["householdTypes"]
PLANT = json.loads((DATA.parent / "example.json").read_bytes())["plants"][0]


class BasicOrders(TestCase):
    @classmethod
    def setUpClass(cls):
        mix = list(DESIGN["shares"]["household_end"])
        mix[1] += mix[0] + mix[2]
        mix[0] = mix[2] = 0
        cls.runs = []
        for model in default_terms, equipped_terms:
            t = model()
            t["policy"]["order_mix"] = mix
            cls.runs.append(replay(**t))

    def test_no_discretionary_demand_preserves_current_goods(self):
        for r in self.runs:
            score = assess(r)
            self.assertTrue(score["covered"])
            self.assertFalse(score["universal_access_verified"])
            rows = [x for x in r["uses"] if x["year"] == 2050 and x["category"] in (FOOD, CLOTHES)]
            self.assertEqual(len(rows), 2)
            for row in rows:
                self.assertEqual(row["order_share"], 0)
                self.assertGreater(row["basic_share"], 0)
                self.assertGreater(row["basic_delivery_bn"], 0)
                self.assertAlmostEqual(row["basic_delivery_bn"], row["use_bn"])
            lines = r["programme_necessities"]
            self.assertEqual(len(lines), 288 * 4 * 2)
            for line in lines:
                self.assertLess(line["short_units"], 1e-9)
                self.assertEqual(line["household_access"], "unknown")
                self.assertAlmostEqual(line["local_units"] * line["unit_iqd"], line["current_order_iqd"])

    def test_no_average_or_extra_wallet_can_clear_a_missing_line(self):
        run = self.runs[0]
        rows = list(run["programme_necessities"])
        first = rows[0]
        rows[0] = first | dict(local_units=0, current_order_iqd=0)
        rows[2] = rows[2] | dict(local_units=1e6)
        rich = [h | dict(opening_iqd=1e12, family_iqd=1e12) for h in run["programme_statements"]]
        score = assess(run | dict(programme_necessities=rows, programme_statements=rich))
        self.assertEqual(score["financial_short_months"], 0)
        self.assertEqual(score["short_group_months"], 1)
        self.assertEqual(score["first_missing_goods"], FOOD)
        self.assertFalse(score["covered"])
        self.assertFalse(score["timing_test_passed"])
        score = assess(run | dict(programme_necessities=rows[1:]))
        self.assertEqual(score["goods_unknown_months"], 1)
        self.assertFalse(score["covered"])
        with self.assertRaisesRegex(ValueError, "duplicate basic delivery"):
            assess(run | dict(programme_necessities=rows + [first]))

    def test_actual_outage_leaves_a_named_claim_despite_later_payment(self):
        t = default_terms()
        t["policy"].update(basket_stock={"2035-06": {FOOD: 0}}, family_orders=0, savings_rate=0)
        run = replay(**t)
        score = assess(run)
        self.assertEqual(score["first_goods_short"], "2035-06")
        self.assertEqual(score["first_missing_goods"], FOOD)
        self.assertFalse(score["covered"])
        missed = [
            x
            for x in run["programme_necessities"]
            if x["year"] == 2035 and x["month"] == 6 and x["category"] == FOOD
        ]
        self.assertEqual(len(missed), 4)
        self.assertTrue(all(x["current_order_iqd"] == 0 for x in missed))
        m = run["programme_monthly"]
        self.assertGreater(m[101]["guarantee_gap_m"], 0)
        self.assertGreater(fsum(x["claim_issue_m"] for x in m[102:]), 0)
        self.assertFalse(any(x["family_issue_m"] for x in m))

    def test_finite_lot_limits_the_invoice_and_leaves_no_second_credit(self):
        t = default_terms()
        t["policy"]["basket_stock"] = {"2035-06": {FOOD: 100}}
        r = replay(**t)
        lines = [x for x in r["programme_necessities"] if x["national_offer_m_units"] is not None]
        self.assertEqual(len(lines), 4)
        self.assertAlmostEqual(fsum(x["people"] * x["local_units"] for x in lines) / 1e6, 100)
        self.assertTrue(all(x["short_units"] > 0 for x in lines))
        self.assertEqual(assess(r)["first_missing_goods"], FOOD)
        self.assertEqual(r["programme_monthly"][101]["family_issue_m"], 0)

    def test_missing_supply_must_name_a_real_month_and_category(self):
        for bad in ({"2031-13": {FOOD: 1}}, {"2027-01": {"anything": 1}}, {"2028-03": {}}):
            with self.assertRaisesRegex(ValueError, "invalid basket stock"):
                Policy(**default_terms()["policy"], basket_stock=bad)

    def test_partial_import_offer_preserves_voluntary_staffing_and_services(self):
        t = equipped_terms()
        t["policy"]["local_technology"]["public_redeployment"] = 0.5
        t["policy"].update(take_up=0.2, take_up_from=2034)
        original = deepcopy(t)
        options = list(refinements(t))
        self.assertEqual(t, original)
        self.assertEqual(len(options), len({name for name, _ in options}))
        trial = next(
            x
            for _, x in options
            if x["changes"]["invest"] == DESIGN["build"]["invest"]
            and x["policy"]["import_fallback"] == t["policy"]["import_fallback"] / 2
        )
        self.assertEqual(trial["policy"] | dict(import_fallback=0.85), t["policy"])
        result = assess(replay(**trial))
        self.assertTrue(result["timing_test_passed"])
        self.assertFalse(result["universal_access_verified"])


class ProcessorInvoices(TestCase):
    def test_supplied_plant_and_partial_returns_in_both_plans(self):
        for factory in default_terms, equipped_terms:
            for returned in (0, 0.2):
                p = PLANT | (dict(return_fraction=returned) if returned else {})
                r = replay(**factory(), plants=[p])
                y = r["national"][5]
                line = r["processors"][5]
                self.assertEqual(y["year"], 2031)
                self.assertEqual(line["used_lots"], 80000)
                self.assertEqual(line["returned_lots"], 80000 * returned)
                self.assertAlmostEqual(y["local_input_saving_bn"], 0.0832 * (1 - returned) - 0.008)
                self.assertAlmostEqual(line["imported_bn"], 0.008)
                self.assertAlmostEqual(line["local_and_repair_bn"], 0.020)
                bills = [x for x in r["programme_processor_invoices"] if x["year"] == 2031]
                self.assertAlmostEqual(fsum(x["ordered_lots"] for x in bills), 80000)
                self.assertAlmostEqual(fsum(x["accepted_units"] for x in bills), 64000 * (1 - returned))
                ms = r["programme_monthly"][48:60]
                self.assertAlmostEqual(
                    fsum(m["local_use_saving_m"] for m in ms), 1000 * y["local_input_saving_bn"]
                )
                for m in ms:
                    self.assertAlmostEqual(
                        m["household_order_m"],
                        m["household_imports_m"]
                        + m["source_household_saving_m"]
                        + m["household_unmet_m"]
                        + m["local_order_m"]
                        + m["local_use_saving_m"],
                    )
                    self.assertAlmostEqual(m["issued_m"], m["current_issue_m"] + m["further_issue_m"])
                self.assertEqual(ms[0]["processor_pending_m"], 0)
                self.assertGreater(ms[-1]["processor_pending_m"], 0)
                self.assertAlmostEqual(
                    timing_margin(ms[-1] | dict(processor_pending_m=0)) - timing_margin(ms[-1]),
                    ms[-1]["processor_pending_m"],
                )
                self.assertAlmostEqual(
                    y["closing_fx_bn"],
                    r["national"][4]["closing_fx_bn"]
                    + y["trade_bn"]
                    + y["net_financing_bn"]
                    - y["foreign_returns_bn"],
                )
                with self.assertRaisesRegex(ValueError, "processor invoice"):
                    verify_processors([], [], [bills[0], bills[0]], [p])
                with self.assertRaisesRegex(ValueError, "displaced bill"):
                    verify_processors([], [], [bills[0] | dict(displaced_m=0)], [p])

    def test_asset_and_export_bills_also_reconcile_after_a_return(self):
        for channel in ("asset", "export"):
            plant = PLANT | dict(offers={channel: PLANT["offers"][channel]}, return_fraction=0.2)
            r = replay(**default_terms(), plants=[plant])
            self.assertGreater(sum(v[channel + "_lots"] for v in r["processors"]), 0)
            self.assertEqual({v["channel"] for v in r["programme_processor_invoices"]}, {channel})

    def test_rejected_lot_cannot_create_an_import_saving(self):
        for value in (-0.1, 1.1, True):
            with self.assertRaises(ValueError):
                validate([PLANT | dict(return_fraction=value)])
        run = replay(**default_terms(), plants=[PLANT | dict(return_fraction=1)])
        self.assertEqual(run["programme_processor_invoices"], [])
        self.assertFalse(any(y["local_input_saving_bn"] for y in run["national"]))
