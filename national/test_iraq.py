"""Acceptance paths exercise the same coordinator and monthly postings as the report."""

from collections import Counter
from unittest import TestCase

from iraq import run, DESIGN
from engine.strategy import desalination
from engine.validation import check


class Iraq(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = run("integrated")
        cls.volume = run("integrated", "oil-volume", rights="limited", ownership=0.5)
        cls.price = run("integrated", "oil-price", rights="limited", ownership=0.5)

    def test_price_and_volume(self):
        a, b = self.price["annual"], self.volume["annual"]
        self.assertEqual(a[2]["reserves"], b[2]["reserves"])
        self.assertEqual(self.price["monthly"][36]["oil_m"], self.volume["monthly"][36]["oil_m"])
        self.assertGreater(a[3]["gas_gwh"], b[3]["gas_gwh"])
        self.assertGreater(b[3]["unserved_gwh"], a[3]["unserved_gwh"])

    def test_imports_and_expiring_assets(self):
        r = self.volume
        self.assertEqual((len(r["monthly"]), len(r["regions"])), (300, 450))
        for m in r["monthly"]:
            check(m)
            self.assertAlmostEqual(m["imports_m"] + m["denied_m"], m["import_orders_m"])
            self.assertGreaterEqual(m["imports_m"], m["protected_m"])
            self.assertAlmostEqual(m["fx_gap_m"], 0)
        self.assertGreater(r["annual"][-1]["denied_m"], 0)
        self.assertLess(r["annual"][-1]["private_availability"], 1)
        failed = {
            (x["year"], x["id"])
            for x in r["applications"]
            if x["expiring_m"] and x["detail"] == "available currency"
        }
        self.assertTrue(any((x["year"], x["id"]) in failed and x["lapsed"] > 0 for x in r["firms"]))

    def test_zero_surplus_service_and_competing_power(self):
        plant = desalination(365e6, DESIGN["water"])
        self.assertAlmostEqual(plant["desal"], 279.225)
        self.assertAlmostEqual(plant["process"], 1478.25)
        firms = [r for r in self.base["firms"] if r["id"] == "desal" and r["delivered"]]
        self.assertTrue(firms)
        for r in firms:
            self.assertEqual(r["jobs"] + r["fee"] + r["citizen"] + r["worker"], 0)
            self.assertGreater(r["contract"], 0)
        hot = run("integrated", "hot-drought")
        self.assertGreater(
            hot["annual"][3]["peak_water_short_mm3"], self.base["annual"][3]["peak_water_short_mm3"]
        )
        self.assertGreater(
            hot["annual"][3]["peak_short_gwh"], self.base["annual"][3]["peak_short_gwh"]
        )
        for m in hot["monthly"]:
            self.assertAlmostEqual(m["desal_gwh"], 4.5 * (m["desal_mm3"] + m["pipe_loss_mm3"]))
            self.assertAlmostEqual(
                m["intake_mm3"], m["brine_mm3"] + m["desal_mm3"] + m["pipe_loss_mm3"]
            )

    def test_export_expiry(self):
        r = run("export", "export-loss")["annual"]
        self.assertGreater(r[4]["digital_exports_m"], 0)
        self.assertEqual(sum(y["digital_exports_m"] for y in r[5:]), 0)
        self.assertGreater(self.base["annual"][5]["digital_exports_m"], 0)

    def test_claims_and_funded_delivery(self):
        owner = run("integrated", ownership=1)["annual"]
        protected = run("integrated", rights="limited")["annual"]
        for y, b in zip(owner, self.base["annual"], strict=True):
            self.assertEqual(y["service_paid_m"], b["service_paid_m"])
            self.assertGreater(y["beneficial_m"], b["beneficial_m"])
            self.assertIsNone(y["joint_access"])
            self.assertLessEqual(y["covered"], 1)
        self.assertGreater(protected[5]["service_paid_m"], owner[5]["service_paid_m"])
        self.assertGreater(protected[5]["cancelled_m"], 0)
        self.assertGreater(protected[5]["direct"], owner[5]["direct"])
        self.assertTrue(
            any(y["service_gap"] > 0 and y["service_funded"] < 1 for y in self.price["annual"])
        )

    def test_transfer_and_counterparties(self):
        r = self.base
        ledger = Counter()
        for t in r["transactions"]:
            if t["year"] == 2027 and t["month"] == 1:
                ledger[t["payer"]] -= t["usd_m"]
                ledger[t["recipient"]] += t["usd_m"]
        m = r["monthly"][0]
        self.assertAlmostEqual(sum(ledger.values()), 0)
        self.assertAlmostEqual(ledger["central"], 0)
        self.assertAlmostEqual(ledger["households"], m["household_cash_change_m"])
        self.assertGreater(m["transfers_m"], 0)
        self.assertAlmostEqual(m["goods_residual"], 0)

    def test_no_proposals_and_input_rejection(self):
        baseline = run()
        self.assertFalse(baseline["applications"])
        self.assertFalse(any(r["rail"] or r["committed"] for r in baseline["annual"]))
        for args in (
            dict(plan="unknown"),
            dict(ownership=2),
            dict(automation=-1),
            dict(rights="unknown"),
        ):
            with self.assertRaises(ValueError):
                run(**args)

    def test_equivalent_equipment_and_competitor(self):
        from engine.living_costs import equipment_order, basket_price

        spec = DESIGN["equipment"]
        old = equipment_order(spec, 100, 0)
        better = equipment_order(spec, 100, 100)
        rival = equipment_order(spec, 100, 100, True)
        self.assertEqual(old["delivered"], better["delivered"])
        self.assertEqual(old["payment_m"], 2 * better["payment_m"])
        self.assertEqual(better["payment_m"], better["renewal_m"] + better["running_m"])
        self.assertEqual(better["surplus_m"], 0)
        self.assertEqual(rival["idle_slots"], 100)
        self.assertEqual(rival["payment_m"], better["payment_m"])
        self.assertEqual(equipment_order(spec, 100, 100, qualified=False)["saved_m"], 0)
        self.assertGreater(90 / basket_price(200, 100), 100)
        result = run("production", "rival")
        a, b = result["annual"][10:12]
        self.assertLess(b["low_cash"], a["low_cash"])
        self.assertGreater(b["low_real"], a["low_real"])
        self.assertGreater(a["equipment_local"], 0)
        self.assertEqual(b["equipment_local"], 0)
        for row in result["supply"]:
            self.assertAlmostEqual(
                row["domestic"] + row["imported"], row["exports"] + row["home_use"]
            )
        for row in result["households"]:
            if row["people"]:
                self.assertAlmostEqual(row["basket_usd"] + row["bill_relief_usd_person"], 2000)

    def test_software_price_and_asset_life_are_separate(self):
        standard = run("export", "software", ownership=0.7)
        durable = run("export", "durable", ownership=0.7)
        private = run("export", "durable", ownership=0)
        for year in range(2027, 2030):
            self.assertEqual(
                standard["annual"][year - 2027]["reserves"],
                durable["annual"][year - 2027]["reserves"],
            )
        self.assertEqual(standard["annual"][8]["dividend"], 0)
        paid = durable["annual"][8]["dividend"]
        self.assertGreater(paid, 0)
        self.assertEqual(private["annual"][8]["dividend"], 0)
        self.assertGreater(durable["annual"][8]["low_cash"], private["annual"][8]["low_cash"])
        transfers = sum(
            t["usd_m"]
            for t in durable["transactions"]
            if t["year"] == 2035 and t["item"] == "citizen distribution"
        )
        self.assertAlmostEqual(transfers, paid)
        for firm in durable["firms"]:
            if firm["id"] == "digital" and firm["year"] >= 2030:
                self.assertLessEqual(firm["digital_units"], 496100)
                if firm["year"] >= 2043:
                    self.assertEqual(firm["digital_exports"], 0)
                if firm["citizen"] > 0:
                    self.assertAlmostEqual(firm["renewal_deposit"], firm["replacements"])
                    self.assertEqual(firm["contract"], 0)
