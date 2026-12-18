"""Reconcile the new commercial pathways against all national settlement years."""

from copy import deepcopy
from math import fsum
from unittest import TestCase

from iraq.life import crossroads, desert, gateway_terms, makers, replay
from iraq.life.freedom import capabilities
from iraq.life.settlement import Policy


class ProposalTest(TestCase):
    def test_ambition_cannot_enter_documented_orders(self):
        policy = gateway_terms()["policy"]
        for change in (dict(freight=None), dict(freight=crossroads.terms(), documented_orders=[]),
                       dict(freight=crossroads.terms(), service_plan=None)):
            with self.assertRaises(ValueError):
                Policy(**(policy | change), makers=makers.terms())

    def test_require_unique_work_customers_and_offers(self):
        rule = makers.terms()
        for change in (dict(offer="new label"), dict(source="none"), dict(win=1.1),
                       dict(source_units_per_bid=0), dict(offer="Existing"),
                       dict(buyer="  GULF WHOLESALE MARKETS "), dict(renew=-1),
                       dict(source=rule["lines"][3]["source"]), dict(industry="unknown")):
            invalid = deepcopy(rule)
            invalid["lines"][2].update(change)
            if change.get("offer") == "new label":
                invalid["lines"].append(rule["lines"][2] | dict(buyer="Different name"))
            with self.subTest(change=change), self.assertRaises(ValueError):
                makers.Network(invalid, crossroads.terms(), ["existing"])

    def test_price_and_evidence_control_new_and_repeat_orders(self):
        rule = makers.terms()
        q = rule["lines"][0]
        name = q["offer"]
        for ratio in (.95, 1.1):
            q["price_usd"] = q["rival_usd"]*ratio
            book = makers.Network(rule, crossroads.terms(), [])
            self.assertEqual(book.bid(name, 0)["demand_bn"], 0)
            book.source_units[q["source"]] = q["source_units_per_bid"]
            bid = book.bid(name, 1)
            self.assertAlmostEqual(bid["repeat_bn"], q["renew"] if ratio < 1 else 0)
            self.assertAlmostEqual(bid["won_bn"], q["units_per_contract"]*q["win"]*q["price_usd"]/1e9
                                   if ratio < 1 else 0)


class EconomyTest(TestCase):
    @classmethod
    def setUpClass(cls):
        t = gateway_terms()
        p = t["policy"]
        p.update(makers=makers.terms(), freight=crossroads.terms())
        p["service_push"]["match_bids"] = True
        p["service_plan"]["alternatives"] = desert.offers()
        p["gateway"]["train_ahead"] = True
        cls.run_data = replay(**t)
        cls.policy = p

    def test_three_generations_require_real_prior_quantities(self):
        r = self.run_data
        rows = r["programme_makers"]
        self.assertEqual(len(r["programme_monthly"]), 288)
        self.assertEqual(len(rows), len(self.policy["makers"]["lines"])*24)
        self.assertEqual({x["stage"] for x in rows if x["paid"] > 0}, {1, 2, 3})
        prior = {(x["year"], x["offer"]): x for x in rows}
        for x in rows:
            old, source = x["year"]-1, x["source"]
            if x["stage"] > 1:
                amount = prior[old, source]["first_paid"] if old >= 2027 else 0
            elif source in {q["book"] for q in self.policy["freight"]["lanes"]}:
                loads = [a["paid_loads"] for a in r["programme_freight"]
                         if a["book"] == source and a["year"] <= old]
                increase = max(loads, default=0)-max(loads[:-1], default=0)
                amount = increase * self.policy["freight"]["on_time"]
            else:
                amount = fsum(a["delivered"] for a in r["programme_maker_sites"]
                              if a["use"] == source and a["year"] == old)
            self.assertAlmostEqual(x["source_units"], amount)
            if old == 2026:
                self.assertEqual(x["paid"] + x["investment_bn"], 0)

    def test_only_undelivered_first_orders_can_wait(self):
        r = self.run_data
        rates = {q["offer"]: q["renew"] for q in self.policy["makers"]["lines"]}
        pending = {}
        self.assertTrue(any(x["carried"] > 0 for x in r["programme_makers"]))
        for x in r["programme_makers"]:
            name = x["offer"]
            self.assertAlmostEqual(x["carried"], pending.get(name, 0))
            self.assertLessEqual(x["unfilled_first"]+x["delivered"], x["requested"]+1e-6)
            pending[name] = x["unfilled_first"]*rates[name]

    def test_plant_skills_and_cash_are_already_in_the_national_totals(self):
        r = self.run_data
        capabilities(r["programme_gateway_lines"], r["programme_gateway_works"])
        self.assertTrue(any(q["required_specialists"] > q["capacity_bn"]*s["specialists_per_bn"]+1e-6
                            for q, s in zip(r["programme_gateway_skills"], r["programme_gateway_lines"],
                                            strict=True) if q["product"] == s["product"]))
        for y in r["national"][1:]:
            year = y["year"]
            items = [x for x in r["programme_gateway_lines"] if x["year"] == year]
            other = fsum(y.get(k, 0) for k in ("legacy_bn", "programme_exports_bn", "city_exports_bn",
                                               "venture_exports_bn"))
            self.assertAlmostEqual(fsum(x["receipts_bn"] for x in items) + other, y["exports_bn"])
            for key, flow in (("receipts_bn", "sold_bn"), ("net_fx_bn", "net_bn"),
                              ("investment_bn", "investment_bn")):
                self.assertAlmostEqual(fsum(x[key] for x in items if "additional_factory" in x),
                                       fsum(x[flow] for x in r["programme_makers"] if x["year"] == year))

    def test_independent_reconciliation_rejects_false_sales(self):
        r = self.run_data
        book = makers.Network(self.policy["makers"], self.policy["freight"], [])
        book.locations = r["programme_maker_sites"]
        book.history = deepcopy(r["programme_makers"])
        years = [(y, None, {a["product"]: a for a in r["trade"] if a["year"] == y["year"]})
                 for y in r["national"]]
        book.verify(years, r["programme_freight"])
        for k in ("source_units", "carried", "unfilled_first", "paid", "repeat_paid", "net_bn", "investment_bn"):
            last = book.history[-1].copy()
            book.history[-1][k] += 1
            with self.subTest(k=k), self.assertRaises(ValueError):
                book.verify(years, r["programme_freight"])
            book.history[-1] = last
