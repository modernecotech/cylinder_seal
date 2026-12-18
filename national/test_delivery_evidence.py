"""National replays and contract-level fault injection. No fixture is published as evidence."""
from unittest import TestCase

from iraq.life import gateway_terms, replay
from iraq.life.delivery_evidence import grid_packages, site_limits, terms
from iraq.life.fieldwork import books, documented
from iraq.life.settlement import InputShortfall, Policy
from iraq.life.trade import register
from iraq.life.visitors import ROUTES, TRAVEL, Visitors
from test_calibration import pilot


def project():
    return dict(project="Test package", site="Test site", funding_ref="funding", equipment_ref="parts",
                crew_ref="work", connection_ref="connection", acceptance_ref="operating certificate",
                replacement_ref="renewal", accepted=True, start=2027, online=2031, nameplate_mw=600,
                connected_mw=500, local_m=1500, fx_m=1500, hours=3e7, annual_upkeep_m=100,
                annual_fx_m=100, annual_hours=3e6)


def site():
    return dict(order_ref="PO", route=ROUTES[0].name, site="site",
                approved_year=2030, year=2045, opened=2044, consent=True,
                booking_ref="book", construction_ref="build", water_ref="water", staff_ref="staff",
                access_ref="access", consent_ref="local decision", funded_trips=100, measured_trips=90,
                staff_trips=70, access_trips=80, water_per_night=1, water_m3=ROUTES[0].nights * 60,
                rooms=50, peak_days=100, peak_occupancy=0.8, other_occupancy=0.6,
                peak_resident_nights=1000, other_resident_nights=1000, guests_per_room=2)


class Evidence(TestCase):
    def setUp(self):
        self.policy = terms()["policy"]
        self.records = self.policy["delivery_records"]
        self.project = pilot()
        self.offer = self.project["offers"][0]
        self.offer.update(unit_compliance=0.05,
                          fx_costs=dict(service=0.03, freight=0.2, insurance=0.04, duty=0.2,
                                        carry=0.02, compliance=0.01, trial_extra=3, repeat_extra=2))
        self.receipt = dict(order_ref="PO", delivery_ref="dispatch", receipt="collection", year=2045,
                            delivered=100, returned=10, collected_usd=300, verified=True)

    def review(self):
        (bids, receipts), _ = books([self.project], register([]), 1300, evidence=Policy(**self.policy))
        return bids, receipts

    def test_sales_require_collection_but_bids_cannot_anticipate_it(self):
        bids, sales = self.review()
        self.assertFalse(sales)
        k = self.offer["product"]
        quote = dict(demand_bn=1, repeat_bn=0)
        self.assertEqual(documented(bids, k, 2030, 2045, quote)["demand_bn"], 0)
        self.assertAlmostEqual(documented(bids, k, 2031, 2045, quote)["demand_bn"], 0.02)
        self.records["deliveries"].append(self.receipt)
        same, sales = self.review()
        self.assertEqual(bids, same)
        self.assertEqual(sales[k, 2045][0][-1], 300 / 1e9)
        self.receipt["verified"] = False
        self.assertFalse(self.review()[1])
        self.offer["repeat"] = None
        self.offer["fx_costs"]["repeat_extra"] = 0
        self.assertFalse(self.review()[0])

    def test_returns_duplicate_evidence_and_incomplete_records_fail_closed(self):
        self.records["deliveries"].append(self.receipt)
        for key, value in (("receipt", "R1"), ("delivery_ref", "PO"), ("collected_usd", 361),
                           ("year", 2044), ("returned", 101)):
            self.records["deliveries"][0] = self.receipt | {key: value}
            with self.assertRaises(ValueError):
                self.review()
        for field in ("documented_orders", "grid_projects", "production_trials"):
            with self.assertRaises(ValueError):
                Policy(**(self.policy | {field: None}))

    def test_sites_respect_seasons_local_reservations_and_real_inputs(self):
        s = site()
        self.assertEqual(site_limits([s], set())["po"][-1], 60)
        for key, value in (("consent", False), ("opened", 2046), ("other_occupancy", 0),
                           ("peak_resident_nights", 8000), ("funded_trips", 0),
                           ("measured_trips", 0), ("access_trips", 0), ("staff_trips", 0),
                           ("water_m3", 0)):
            self.assertEqual(site_limits([s | {key: value}], set())["po"][-1], 0)
        with self.assertRaises(ValueError):
            site_limits([s, s], set())

    def test_customer_does_not_become_another_routes_visitor(self):
        route = ROUTES[0]
        self.offer.update(product=TRAVEL, price=route.price, rival_delivered=2 * route.price,
                          unit=register([])[TRAVEL]["unit"])
        for stage in ("trial", "repeat"):
            self.offer[stage]["collected_usd"] = route.price * 90
        self.records["deliveries"].append(self.receipt | dict(collected_usd=route.price * 90))
        self.assertEqual(self.review(), ({}, {}))
        self.records["sites"].append(site())
        bids, sales = self.review()
        lots = sales[TRAVEL, 2045]
        self.assertAlmostEqual(lots[0][-1], 60 * route.price / 1e9)
        portfolio = Visitors(self.policy["service_push"],
                             dict(peak_capacity_share=0.4, resident_reservation=0.2), 12)
        offer = dict(demand_bn=1, repeat_bn=0)
        self.assertEqual(portfolio.documented(offer, 2042, 1, [])[0], 0)
        portfolio.settle(dict(delivered_bn=0, sold_bn=0))
        cost = portfolio.propose(2042, 1, bids, 1)
        self.assertGreater(cost, 0)
        portfolio.record(2042, dict(investment_bn=cost))
        self.assertTrue(all(r["capital_bn"] == 0 for r in portfolio.records[1:]))
        self.assertEqual(portfolio.documented(offer, 2044, 1, lots)[0], 0)
        booked, _ = portfolio.documented(offer, 2045, 1, lots)
        portfolio.settle(dict(delivered_bn=booked, sold_bn=booked))
        self.assertGreater(portfolio.current[0]["trips"], 0)
        self.assertLessEqual(portfolio.current[0]["trips"], 60)
        self.assertFalse(any(r["trips"] for r in portfolio.current[1:]))

        country = terms()
        country["changes"]["oil"] = 98.4
        country["policy"] = self.policy | {"documented_orders": [self.project]}
        run = replay(**country)
        starts, = [r for r in run["programme_visitor_routes"] if r["capital_bn"]]
        visit, = [r for r in run["programme_visitor_routes"] if r["trips"]]
        paid, = run["programme_field_collections"]
        market, = [r for r in run["trade"] if r["sold_bn"]]
        self.assertEqual((starts["route"], starts["due_year"]), (route.name, visit["year"]))
        self.assertAlmostEqual(market["paid_units"], paid["paid_units"])
        self.assertAlmostEqual(market["unit_price"], route.price)
        self.assertAlmostEqual(visit["trips"], paid["delivered_units"])

    def test_power_requires_both_payment_and_connection(self):
        inputs = gateway_terms()
        row = project()
        with self.assertRaises(ValueError):
            grid_packages([row, row])
        inputs["policy"]["grid_projects"] = [row, {
            **{k: "other " + v if type(v) is str else v for k, v in row.items()}, "fx_m": 0,
        }]
        run = replay(**inputs)
        years = {y["year"]: y for y in run["national"][1:]}
        self.assertEqual(len(run["programme_monthly"]), 288)
        self.assertAlmostEqual(sum(y["grid_started_mw"] for y in years.values()), 500)
        self.assertGreater(years[2027]["grid_build_fx_m"], 0)
        self.assertEqual(years[2030]["grid_completed_mw"], 500)
        self.assertTrue(all(y["task_grid_gwh"] == 0 for k, y in years.items() if k < 2031))
        self.assertGreater(years[2031]["task_grid_gwh"], 0)
        self.assertEqual(years[2046]["grid_retired_mw"], 500)
        self.assertEqual(years[2046]["grid_online_mw"], 0)
        self.assertEqual(row, project())

    def test_paid_reservation_can_train_before_commissioning_and_settle_once(self):
        country = terms()
        # Retain crude sales in this test to isolate the catalogue transaction.
        country["changes"]["oil"] = 98.4
        self.policy["documented_orders"] = [self.project]
        self.receipt.update(delivered=5e6, returned=100, collected_usd=19e6)
        self.records["deliveries"].append(self.receipt)
        country["policy"] = self.policy
        run = replay(**country)
        self.assertEqual(len(run["programme_monthly"]), 288)
        skills = next(r for r in run["programme_gateway_skills"]
                      if r["year"] == 2044 and r["product"] == self.offer["product"])
        self.assertGreater(skills["qualified_next_year"], 0)
        self.assertGreater(skills["tuition_m"], 0)
        sale, = run["programme_field_collections"]
        self.assertGreater(sale["collected_bn"], 0)
        self.assertLessEqual(sale["collected_bn"], self.receipt["collected_usd"] / 1e9)
        year, = [r for r in run["programme_evidence_years"] if r["receipts_bn"]]
        self.assertEqual(year["year"], self.receipt["year"])
        self.assertAlmostEqual(year["receipts_bn"], sale["collected_bn"])
        self.assertAlmostEqual(year["net_fx_bn"], sale["net_fx_bn"])

    def test_empty_national_register_only_publishes_completed_years(self):
        with self.assertRaises(InputShortfall) as stop:
            replay(**terms())
        rows = stop.exception.closed_years
        self.assertEqual([r["year"] for r in rows], list(range(2027, 2050)))
        self.assertTrue(all(r["receipts_bn"] == r["grid_online_mw"] == 0 for r in rows))
        self.assertGreater(rows[0]["legacy_bn"], 0)
