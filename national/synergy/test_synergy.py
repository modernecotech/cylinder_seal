"""Resource competition, matched benchmarks and isolated freight diagnostics."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from model import Data
from renewal.batch import conditions
from synergy import MODE, PAIRS, ROOT, configure, mix, policies
from synergy.analyse import paired, read
from synergy.batch import evaluate
from synergy.case import export
from synergy.explore import check_translation, languages
from upkeep import run


class Synergy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Data()
        cls.cells = dict(conditions())

    def test_language_variables_and_key_figures(self):
        text = languages()
        self.assertEqual(set(text), {"en", "ar", "ckb"})
        for lang, content in text.items():
            self.assertEqual(len(set(content["names"])), 9)
            self.assertEqual(len(set(content["metrics"])), 12)
            self.assertEqual(len(content["grade"]), 5)
            self.assertIn("1.2%", content["effect"])
            self.assertIn("480", content["intro"])
            self.assertIn("2027", content["kicker"])
            self.assertIn("2051", content["kicker"])
            if lang != "en":
                self.assertRegex(content["question"], r"[\u0600-\u06FF]")
        for invalid in ("{jobs}", "{bills} {jobs} {jobs}", "", "Wrong budget 650"):
            with self.assertRaises(ValueError):
                check_translation("65 {jobs} {bills}", invalid)
        with self.assertRaises(ValueError):
            check_translation(text["en"], text["ar"] | {"names": []})
        with self.assertRaises(ValueError):
            check_translation(text["en"], text["ckb"] | {"intro": "4800"})

    def test_overlap_has_one_operator_and_one_budget(self):
        self.assertEqual(len(PAIRS), 36)
        self.assertEqual(len(set(policies())), 100)
        name = "Maintenance + Trade and reuse"
        d = configure(self.base, name)
        weights = d.p["packages"][name]
        self.assertNotIn(name, self.base.p["packages"])
        self.assertAlmostEqual(weights["repair"], 0.58)
        self.assertAlmostEqual(sum(weights.values()), 1)
        x = run(d, self.cells[0], name, 130, MODE)
        for y in x["annual"]:
            self.assertAlmostEqual(y["ceiling"], 1000)
            self.assertLessEqual(y["contract"], 480 + 1e-6)
            self.assertAlmostEqual(
                sum(
                    y[k]
                    for k in ("committed", "training", "overlap", "protection", "contract", "legacy")
                ),
                1000,
            )
            self.assertEqual(sum(r["year"] == y["year"] and r["id"] == "repair" for r in x["firms"]), 1)
            monthly = [
                r
                for r in x["transactions"]
                if r["year"] == y["year"] and r["item"] in ("rail capital", "Baghdad service")
            ]
            self.assertAlmostEqual(
                sum(r["usd_m"] for r in monthly),
                self.base.city[y["year"]]["integrated_public_cash_usd"] / 1e6,
            )

    def test_reverse_order_and_inputs(self):
        p = self.base.p["packages"]
        self.assertEqual(mix(p, "Mixed", "Cooling", 30), mix(p, "Cooling", "Mixed", 70))
        for pct in (-1, 0, 100, True, 0.5):
            with self.assertRaises(ValueError):
                mix(p, "Maintenance", "Cooling", pct)
        for name in ("Cooling", "invalid", "Maintenance + Mixed"):
            with self.assertRaises(ValueError):
                configure(self.base, name, False)
        with self.assertRaises(ValueError):
            mix(p, "Storage", "Storage", 50)

    def test_freight_is_lagged_and_only_helps_when_binding(self):
        name = "Storage + Trade and reuse"
        with_hub = configure(self.base, name)
        without = configure(self.base, name, False)
        self.assertEqual(without.p["extensions"]["hub_share"], 0)
        self.assertEqual(self.base.p["extensions"]["hub_share"], 0.012)
        for cell in (0, 530):
            a, b = (run(d, self.cells[cell], name, 130, MODE) for d in (with_hub, without))
            self.assertEqual(a["annual"][0], b["annual"][0])
            self.assertGreater(a["annual"][0]["freight_handled_t"], 0)
            if not cell:
                self.assertEqual(a["annual"], b["annual"])
                continue

            def used(case, year):
                return sum(r["port"] for r in case["applications"] if r["year"] == year) + sum(
                    r["visit_parts"] for r in case["firms"] if r["year"] == year
                )

            # Customs operates in both cases. Only the freight term changes.
            customs = next(r for r in b["firms"] if r["year"] == 2027 and r["id"] == "customs")
            common = 4500 + 15 * customs["installed"] * customs["activity"]
            self.assertAlmostEqual(used(b, 2028), common)
            self.assertGreater(used(a, 2028), used(b, 2028))
            self.assertLessEqual(
                used(a, 2028), common + 0.012 * a["annual"][0]["freight_handled_t"] + 1e-6
            )
            self.assertGreater(
                sum(r["employment"] for r in a["annual"]), sum(r["employment"] for r in b["annual"])
            )

    def test_custom_export_and_orientation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "case"
            export(out, 530, "Trade and reuse", "Storage", 130, 60)
            config = json.loads((out / "case.json").read_text())
            self.assertEqual((config["first"], config["first_percent"]), ("Storage", 40))
            self.assertAlmostEqual(config["weights"]["freight"], 0.132)
            for key, n in (
                ("monthly", 300),
                ("first_share", 25),
                ("second_full", 25),
                ("without_hub_effect", 25),
            ):
                with (out / (key + ".csv")).open() as f:
                    self.assertEqual(len(list(csv.DictReader(f))), n)
            with self.assertRaises(ValueError):
                export(out, 1, "Trade and reuse", "Storage", 130, 50)

    def test_published_replay_and_scale(self):
        selected = {
            (0, "Maintenance + Trade and reuse", 130, 1),
            (530, "Storage + Trade and reuse", 130, 0),
            (274, "Cooling + Mixed", 65, 1),
        }
        rows = {}
        for r in read(ROOT / "data/runs.csv"):
            cell, name, cap, link = r["cell"], r["package"], r["limit_m"], r["freight_link"]
            if cell == 0 and link:
                rows[cell, name, cap] = r
            key = (cell, name, cap, link)
            if key in selected:
                settings = self.cells[cell]
                base = run(self.base, settings, "Continuation", 0, "standard")["annual"]
                result = evaluate(self.base, (cell, settings), name, cap, bool(link), base)[0]
                self.assertEqual(result, r)
                selected.remove(key)
        self.assertFalse(selected)
        name = "Maintenance + Trade and reuse"
        entry = paired(rows[0, name, 130], rows)
        self.assertTrue(entry["above_midpoint"])
        self.assertFalse(entry["above_split"])
        self.assertGreater(entry["vs_mean_extra_job_years"], 8200)
        self.assertLess(entry["vs_split_extra_job_years"], 0)
        self.assertEqual(paired(rows[0, name, 65], rows)["above_split"], "")
