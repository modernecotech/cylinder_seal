"""All examples are synthetic. They are never inputs to published reference sales."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

from iraq.life import default_terms, replay
from iraq.life.access import ESSENTIALS, local_checks
from iraq.life.calibration import annual, products
from iraq.life.fieldwork import allocate, books, documented, settle_costs
from iraq.life.trade import register


def pilot():
    trial = dict(
        receipt="R1", year=2027, delivered=100, returned=10, collected_usd=350, extra_cost_usd=8
    )
    order = dict(
        order_ref="PO",
        lot_ref="line A",
        facility="packaging line 1",
        capacity_ref="certified 2045",
        line_units=9000000,
        signed_year=2030,
        delivery_year=2045,
        requested_units=10000000,
        plant_units=9000000,
        materials_units=8000000,
        skills_units=7000000,
        power_units=6000000,
        water_units=5000000,
    )
    offer = dict(
        buyer="B",
        supplier="S",
        destination="Market A",
        product="Branded packaged food",
        unit="half-kilo packs",
        price=4,
        rival_delivered=5,
        unit_local=1,
        unit_imports=0.2,
        unit_service=0.1,
        unit_freight=0.2,
        unit_insurance=0.04,
        duty=0.05,
        delay_days=3,
        daily_carry=0.02,
        market_file="M",
        cleared=True,
        trial=trial,
        repeat=trial | dict(receipt="R2", year=2029),
        comparison_ref="C",
        comparison_usd=150,
        contracts=[order],
    )
    return dict(
        reference="F",
        review_year=2029,
        channel="education",
        objective="training",
        outcome="two completions",
        local_iqd=13000,
        foreign_usd=20,
        reached=20,
        aware=10,
        trusted=4,
        qualified=1,
        offers=[offer],
    )


def household():
    services = {
        k: dict(
            reference=k,
            unit="booking",
            needed=1,
            reserved=1,
            price_iqd=100,
            wait_days=1,
            agreed_days=1,
            reachable=True,
            quality_ok=True,
            declined=False,
        )
        for k in ESSENTIALS
    }
    return dict(
        household="H1",
        year=2027,
        month=1,
        area="Duhok",
        group="Lower income",
        unconditional_iqd=900,
        may_decline_work=True,
        may_decline_purchases=True,
        services=services,
    )


class Evidence(unittest.TestCase):
    def setUp(self):
        self.p = pilot()
        self.offer = self.p["offers"][0]
        self.products = register([])

    def evaluate(self):
        return books([self.p], self.products, 1300)

    def test_paid_trials_costs_and_resources(self):
        orders, (row,) = self.evaluate()
        self.assertEqual(row["incremental_usd"], 550)
        self.assertEqual(row["repeat_usd"], 350)
        self.assertAlmostEqual(row["surplus_usd"], 144)
        bid = dict(demand_bn=3, repeat_bn=1)

        def demand(year, delivery=2045):
            return documented(orders, self.offer["product"], year, delivery, bid)["demand_bn"]

        self.assertEqual(demand(2030), 0)
        self.assertEqual(demand(2031), 0.02)
        self.assertEqual(demand(2031, 2046), 0)
        self.assertEqual(bid["demand_bn"], 3)

    def test_pilot_fx_costs_are_charged_on_returns_and_programme_work_only_once(self):
        markets = []
        self.offer.update(
            unit_compliance=0.05,
            fx_costs=dict(
                service=0.03,
                freight=0.2,
                insurance=0.04,
                duty=0.2,
                carry=0.02,
                compliance=0.01,
                trial_extra=3,
                repeat_extra=2,
            ),
        )
        orders, (row,) = books([self.p], self.products, 1300, markets=markets)
        self.assertAlmostEqual(row["surplus_usd"], 134)
        self.assertAlmostEqual(markets[0]["net_fx_usd"], 700 - 200 * 0.70 - 5)
        self.assertEqual(markets[0]["destination"], "Market A")
        self.assertAlmostEqual(row["net_fx_usd"], markets[0]["net_fx_usd"] - 20)
        self.assertAlmostEqual(markets[0]["eligible_bn"], 0.02)
        k = self.offer["product"]
        flows = {
            k: dict(sold_bn=0.003, delivered_bn=0.004, repeat_bn=0, inputs_bn=0.0005, fees_bn=0.0004)
        }
        _, (sale,) = allocate(orders, 2045, flows, {})
        settle_costs([sale], flows)
        self.assertAlmostEqual(sale["delivered_units"], 1000000)
        self.assertAlmostEqual(sale["paid_units"], 750000)
        self.assertAlmostEqual(sale["net_fx_bn"], 0.0021)
        self.assertAlmostEqual(sale["quote_net_fx_bn"], 0.0023)
        self.offer["fx_costs"]["service"] = 1
        with self.assertRaisesRegex(ValueError, "foreign service"):
            self.evaluate()

    def test_attention_alone_cannot_sell(self):
        self.p["offers"] = []
        orders, (row,) = self.evaluate()
        self.assertFalse(orders)
        self.assertEqual(row["surplus_usd"], -30)
        self.assertEqual(row["outcome"], "two completions")

    def test_uncompetitive_unpaid_or_inaccessible(self):
        for k, v in (
            ("repeat", None),
            ("cleared", False),
            ("comparison_usd", 700),
            ("duty", 0.3),
            ("delay_days", 100),
            ("unit_service", 2),
        ):
            with self.subTest(k):
                self.p = pilot()
                self.p["offers"][0][k] = v
                self.assertFalse(self.evaluate()[0])
        self.p = pilot() | dict(foreign_usd=300)
        self.assertFalse(self.evaluate()[0])

    def test_aliases_do_not_create_another_order(self):
        duplicate = deepcopy(self.offer)
        duplicate.update(buyer=" b ", destination="Elsewhere", market_file="M2", comparison_ref="C2")
        self.p["offers"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "buyer already"):
            self.evaluate()
        duplicate.update(buyer="another")
        with self.assertRaisesRegex(ValueError, "duplicate source"):
            self.evaluate()

    def test_invalid_records(self):
        for change in (dict(qualified=6), dict(review_year=2028), dict(foreign_usd=float("nan"))):
            with self.assertRaises(ValueError):
                books([self.p | change], self.products, 1300)
        self.offer["trial"]["collected_usd"] = 400
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_order_reaches_factory_and_settlement_once(self):
        terms = default_terms()
        # Keep crude receipts in this fixture to isolate catalogue demand.
        terms["changes"]["oil"] = 98.4
        terms["policy"]["documented_orders"] = [self.p]
        r = replay(**terms)
        sold = [s for s in r["trade"] if s["sold_bn"]]
        self.assertEqual([(s["year"], s["product"]) for s in sold], [(2045, self.offer["product"])])
        self.assertLessEqual(sold[0]["paid_units"], 5000000)
        self.assertGreater(sold[0]["capacity_bn"], 0)
        self.assertTrue(
            all(s["product"] == self.offer["product"] for s in r["trade"] if s["investment_bn"])
        )
        self.assertEqual(len(r["programme_field_results"]), 1)
        (row,) = r["programme_field_collections"]
        self.assertAlmostEqual(row["collected_bn"], sold[0]["sold_bn"])
        self.assertAlmostEqual(row["net_fx_bn"], sold[0]["net_bn"])
        self.assertIsNone(row["quote_net_fx_bn"])
        self.assertIsNone(r["programme_field_results"][0]["net_fx_usd"])

    def test_shared_capacity_cannot_be_relabelled(self):
        orders = self.offer["contracts"]
        orders.append(orders[0] | dict(order_ref="PO2", lot_ref="B2"))
        with self.assertRaisesRegex(ValueError, "overbooked export line"):
            self.evaluate()
        orders[1]["line_units"] = 15000000
        with self.assertRaisesRegex(ValueError, "inconsistent annual facility"):
            self.evaluate()

    def test_customer_switch_and_expired_orders(self):
        orders = self.offer["contracts"]
        orders.append(
            orders[0]
            | dict(order_ref="PO2", lot_ref="B2", capacity_ref="certified 2046", delivery_year=2046)
        )
        book, _ = self.evaluate()
        product = self.offer["product"]
        first, _ = allocate(
            book, 2045, {product: dict(sold_bn=0.008, repeat_bn=0, delivered_bn=0.008)}, {}
        )
        flows = {product: dict(sold_bn=0.018, repeat_bn=0.016, delivered_bn=0.018)}
        _, (row,) = allocate(book, 2046, flows, first)
        self.assertAlmostEqual(row["paid_units"], 4500000)
        self.assertAlmostEqual(row["repeat_collected_bn"], 0.008)
        self.assertAlmostEqual(row["new_collected_bn"], 0.010)
        self.assertEqual(row["facility"], "packaging line 1")
        self.assertEqual(row["repeat_receipt"], "R2")
        self.assertEqual(row["rival_delivered"], 5)
        self.assertAlmostEqual(flows[product]["repeat_bn"], 0.008)
        allocate(book, 2046, flows, {(product, "unrelated"): 0.02})
        self.assertEqual(flows[product]["repeat_bn"], 0)
        with self.assertRaises(ValueError):
            allocate(book, 2047, flows, first)


class AccessAndScale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = default_terms()
        cls.result = replay(**cls.terms)
        cls.census = json.loads((Path(__file__).parent / "inputs/anchors.json").read_bytes())["census"]

    def test_integrity(self):
        self.assertEqual(len(annual(self.result, self.terms, self.census, "reference")), 24)
        rows = products(self.result)
        self.assertEqual(len(rows), 1440)
        self.assertTrue(all(r["paid_equivalent_units"] is None for r in rows if not r["unit_price_usd"]))
        self.assertEqual(local_checks(self.result, []), [])

    def test_bad_units_and_double_counting_fail(self):
        bad = self.result["trade"][-60:]
        with self.assertRaises(ValueError):
            products(self.result | dict(trade=self.result["trade"] + bad))
        path = self.result["national"].copy()
        for k in ("closing_fx_bn", "births_proxy", "annual_real_gdp_bn"):
            with self.subTest(k), self.assertRaises(ValueError):
                annual(
                    self.result | dict(national=path[:-1] + [path[-1] | {k: path[-1][k] + 10}]),
                    self.terms,
                    self.census,
                    "bad",
                )

    def test_refusal_and_affordability(self):
        h = household()
        h["services"]["food"]["declined"] = True
        row = local_checks(self.result, [h])[0]
        self.assertEqual(row["declined"], ["food"])
        self.assertEqual(row["offer"], "accessible")
        for change in (
            dict(unconditional_iqd=899),
            dict(may_decline_work=False),
            dict(may_decline_purchases=False),
        ):
            self.assertEqual(local_checks(self.result, [h | change])[0]["offer"], "short")

    def test_cannot_impute_or_reassign_access(self):
        h = household()
        del h["services"]["care"]
        self.assertEqual(local_checks(self.result, [h])[0]["offer"], "unknown")
        h["services"]["housing"].update(wait_days=2, quality_ok=False, reserved=0, reachable=False)
        row = local_checks(self.result, [h])[0]
        self.assertEqual(len(row["failed"]), 4)
        self.assertEqual(row["offer"], "short")
        for change in (dict(area="Elsewhere"), dict(group="Higher income"), dict(household="H2")):
            with self.assertRaises(ValueError):
                local_checks(self.result, [h, h | change])
