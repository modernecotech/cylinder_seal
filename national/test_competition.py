"""Award capital only once, with different tests for foreign and home buyers."""

from collections import Counter
from math import fsum
from unittest import TestCase

from iraq.life import competitive_terms, investment_schedule, replay, service_terms
from iraq.life.catalogue import PRODUCTS
from iraq.life.competition import Competition, DATA, LINES, PROFILES, delivered, quote
from iraq.life.publish import OPTIONS, TESTS
from iraq.life.settlement import Policy
from iraq.planning import RATE, build, export_register


class InvestmentTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = competitive_terms()
        cls.policy = cls.terms["policy"]
        cls.run_data = replay(**cls.terms)
        cls.bids = cls.run_data["programme_domestic_bids"]
        cls.exports = [r for r in cls.run_data["trade"] if r["year"] > 2026]

    def test_inputs_and_isolation(self):
        self.assertEqual(OPTIONS["domesticAllowance"]["policy"], self.policy)
        self.assertNotIn("competition", OPTIONS["competitive"]["policy"])
        self.assertEqual(TESTS["domesticAllowance"][1], self.terms["changes"])
        self.assertNotIn("competition", service_terms()["policy"])
        self.assertEqual(PROFILES.keys(), {s["name"] for s in PRODUCTS if s["eligibility"] != "excluded"})
        self.assertFalse(any("quote" in s for s in PRODUCTS))
        for key, invalid in (("allowance_pct", -1), ("irrigation_share", 3), ("rival_price", 0),
                             ("screen_exports", 1), ("power_cost", float("nan")), ("factory_first_share", -1)):
            with self.assertRaises(ValueError):
                Policy(**(self.policy | {"competition": DATA["policy"] | {key: invalid}}))

    def test_export_priorities_never_override_competition(self):
        funded = [r for r in self.exports if r["investment_bn"] > 0]
        observed = {(r["product"], r["year"]): r for r in self.exports}
        self.assertTrue(funded)
        self.assertTrue(any(r["prospective_bn"] and r["commissioning_ratio"] > 1 for r in self.exports))
        for r in funded:
            self.assertLessEqual(r["commissioning_ratio"], 1)
            self.assertGreater(r["net_fx_per_capital"], 0)
            self.assertGreater(r["due_year"], r["year"])
            # Check this reference run again at opening. A shock in other
            # scenarios can still make a previously competitive line lose customers.
            if r["due_year"] <= 2050:
                opening = observed[r["product"], r["due_year"]]
                self.assertGreater(opening["commissioned_bn"], 0)
                self.assertLessEqual(opening["relative_cost"], 1)
        for r in self.exports:
            if (r["commissioning_ratio"] or 0) > 1:
                self.assertEqual(r["investment_bn"], 0)
        self.assertTrue(any(r["investment_bn"] for r in funded if r["product"] == "Branded packaged food"))
        self.assertTrue(any(r["investment_bn"] for r in funded if r["product"] == "Games & interactive media"))

    def test_domestic_only_and_premium_at_parity(self):
        panel = "Panel assembly and inverters"
        self.assertTrue(any(r["line"] == panel and r["premium_bn"] > 0 for r in self.bids))
        self.assertFalse(any(r["product"] == "Solar cells & panels" and r["investment_bn"] for r in self.exports))
        strict = replay(**competitive_terms(allowance_pct=0))
        for r in strict["programme_domestic_bids"]:
            self.assertAlmostEqual(r["premium_bn"], 0)
            if r["capital_bn"]:
                self.assertLessEqual(r["ratio"], 1)
        self.assertGreater(self.run_data["national"][-1]["source_machines_bn"],
                           strict["national"][-1]["source_machines_bn"])

    def test_exact_allowance_boundary_and_unfunded_supply(self):
        line = LINES[-1]
        for cost, accepted in ((1.15, True), (1.15000001, False)):
            book = Competition(DATA["policy"] | {"allowance_pct": 15})
            book.site = {}
            book.prices = {r: cost for r in LINES}
            book.orders = {r: float(r == line) for r in LINES}
            book.opening = book.stock.copy()
            book.filled = Counter()
            book.used = book.water = 0
            book.invest({"year": 2029}, 10, 1, 0.83, {})
            self.assertEqual(book.stock[line], int(accepted))

    def test_delivered_cost_and_no_automatic_resource_credit(self):
        rule = DATA["policy"]
        site = dict(route=0, cold=0, digital=0, outage=0, solar=0, scarcity=0, sourced=0)
        for product, benefit, burden in (
            ("Branded packaged food", "cold", "scarcity"),
            ("Industrial machinery", "sourced", "outage"),
            ("Logistics & distribution", "route", "outage"),
            ("Games & interactive media", "digital", "outage"),
            ("Solar cells & panels", "solar", "scarcity"),
        ):
            p = PROFILES[product]
            base = delivered(1, quote(p, site, rule))
            self.assertLess(delivered(1, quote(p, site | {benefit: 1}, rule)), base)
            self.assertGreater(delivered(1, quote(p, site | {burden: 1}, rule)), base)
            self.assertEqual(quote(p, site, rule)["saving"], 0)
            self.assertEqual(base, delivered(1, quote(p, site, rule | {"allowance_pct": 100})))

    def test_no_water_no_crop_and_no_early_supply(self):
        dry = competitive_terms()
        dry["policy"]["competition"]["irrigation_share"] = 0
        bids = replay(**dry)["programme_domestic_bids"]
        crops = {r.name for r in LINES if r.water}
        self.assertTrue(any(r["filled_bn"] for r in self.bids if r["line"] in crops))
        for r in bids:
            if r["line"] in crops:
                self.assertEqual(r["capital_bn"] + r["filled_bn"] + r["water_mm3"], 0)
            if r["year"] == 2027:
                self.assertEqual(r["filled_bn"], 0)

    def test_national_invoices_include_real_premiums(self):
        _, lines, _ = build(self.run_data, policy=self.policy,
                            transfer=investment_schedule()["launch_transfer"])
        export_register(self.run_data, lines)
        invoices = {(r["year"], r["project"]): r for r in lines if r["group"] == "Domestic supplier bids"}
        for r in self.bids:
            invoice = invoices.get((r["year"], r["line"]), {})
            self.assertAlmostEqual(invoice.get("local_iqd_bn", 0) / RATE + invoice.get("fx_usd_m", 0) / 1000,
                                   r["capital_bn"])
            self.assertLessEqual(r["filled_bn"], r["open_bn"] + 1e-7)
            if r["capital_bn"]:
                self.assertAlmostEqual(r["capital_bn"], 1.5 * r["ratio"] * r["installed_next_bn"])
        for row in self.run_data["national"][1:]:
            year = row["year"]
            paid = fsum(r["capital_bn"] for r in self.bids if r["year"] == year)
            self.assertLessEqual(paid, row["tooling_bn"] + 1e-7)
            savings = fsum(r["saved_fx_bn"] for r in self.bids if r["year"] == year)
            self.assertLessEqual(savings, row["source_household_saving_bn"] + row["source_machine_saving_bn"] + 1e-7)

    def test_published_fields_and_tampering(self):
        from iraq.audit import verify_domestic_invoices, verify_sourcing
        from iraq.life.publish import evaluate

        years, report = evaluate(("fall1", "domesticAllowance"))
        sourcing = self.policy["sourcing"]
        rule = self.policy["competition"]
        experience = prior = 0
        for i, (y, *_) in enumerate(years[1:]):
            bills = report["monthly"][i * 12:(i + 1) * 12]
            experience, prior = verify_sourcing(y, bills, sourcing, experience, prior)
            verify_domestic_invoices(y, bills, rule, sourcing)
        for key in ("dedicated_household_m", "dedicated_machines_orders_m", "dedicated_water_mm3"):
            with self.assertRaises(ValueError):
                verify_domestic_invoices(y, [bills[0] | {key: 1e9}, *bills[1:]], rule, sourcing)
