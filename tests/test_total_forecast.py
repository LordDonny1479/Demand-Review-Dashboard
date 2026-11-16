import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("total_forecast", ROOT / "scripts/build_total_forecast_data.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)


class TotalForecastTests(unittest.TestCase):
    def test_case_reader_preserves_negatives_and_rejects_errors(self):
        self.assertEqual(t.numeric(-6.25, "test"), -6.25)
        self.assertEqual(t.numeric(None, "sparse export", blank_zero=True), 0)
        for value in (None, "#DIV/0!", "NaN", True):
            with self.assertRaises(ValueError):
                t.numeric(value, "test")

    def test_description_matching_does_not_merge_pack_formats(self):
        self.assertEqual(t.normalized("*TDL COFFEE 6/300 GR"), t.normalized("TDL COFFEE 6/300G"))
        self.assertNotEqual(t.normalized("SS KCOMP 6/12CT"), t.normalized("SS KCOMP 6/10CT"))

    def test_source_hierarchy_does_not_count_subtotals_twice(self):
        groups = t.read_exceedra()
        self.assertEqual(len(groups), 82)
        self.assertEqual(sum(len(g["children"]) for g in groups), 192)
        for group in groups:
            for month in range(12):
                self.assertEqual(group["values"][month], sum(c["values"][month] for c in group["children"]))

    def test_snapshot_scope_and_totals(self):
        rows = t.read_demand()
        self.assertEqual(len(rows), 357)
        self.assertTrue(all(r["country"] == "Canada" for r in rows))
        for row in rows:
            self.assertAlmostEqual(sum(float(row[field]) for field in t.MONTH_FIELDS), float(row["annual_total"]), places=6)

    def test_generated_comparison_preserves_scope_and_unassigned_cases(self):
        payload = json.loads(t.PUBLIC.read_text())
        self.assertEqual(payload["stats"]["fy25"], 7692409)
        self.assertEqual(payload["stats"]["fy26"], 7500411)
        self.assertEqual(payload["stats"]["delta"], -191998)
        self.assertEqual(payload["stats"]["banners"], 62)
        self.assertEqual(payload["META"]["pending_display_cases"], 4000)
        self.assertEqual(payload["META"]["unassigned_innovation_count"], 15)
        self.assertEqual(payload["META"]["negative_forecast_cells_retained"], 15)
        self.assertTrue(any(r["label"] == t.PENDING_GROUP for r in payload["rows"]))
        self.assertTrue(any(r["label"] == t.INNOVATION_GROUP for r in payload["rows"]))
        syrup_rows = [r for r in payload["rows"] if r.get("is_mpg") and r["label"] == "Syrups 12/470ml"]
        self.assertEqual(len(syrup_rows), 1)
        self.assertEqual(syrup_rows[0]["parent_key"], "group::Syrups")
        manifest = json.loads(t.MANIFEST.read_text())
        for file, digest in manifest["promo_payload_hashes"].items():
            self.assertEqual(t.digest(ROOT / "public/data" / file), digest)


if __name__ == "__main__":
    unittest.main()
