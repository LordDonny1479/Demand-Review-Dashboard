import importlib.util
import copy
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("builder", Path(__file__).resolve().parents[1] / "scripts/build_dashboard_data.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class Sheet:
    def __init__(self, headers, row):
        self.headers, self.row = headers, row

    def iter_rows(self, min_row, max_row=None, values_only=True):
        return iter([self.headers] if min_row == 6 else [self.row])


class Book:
    def __init__(self, sheet):
        self.sheet = sheet

    def __getitem__(self, name):
        return self.sheet

    def close(self):
        pass


class BuilderTests(unittest.TestCase):
    def test_2027_mom_uses_distinct_frozen_and_current_pulls(self):
        mom = b.COMPARISON_CONFIGS_BY_YEAR[2027]["mom"]
        self.assertEqual([s["actual_year"] for s in mom["sheets"]], [2027, 2027])
        self.assertEqual([s["period_key"] for s in mom["sheets"]], ["base", "comparison"])
        self.assertEqual(mom["sheets"][0]["workbook"], b.PREVIOUS_2027_XLSX)
        self.assertEqual(mom["sheets"][1]["workbook"], b.NOVEMBER_2027_XLSX)
        self.assertNotEqual(b.PREVIOUS_2027_XLSX, b.NOVEMBER_2027_XLSX)
        self.assertEqual(mom["period_labels"]["base"], "Nov 9")
        self.assertEqual(mom["period_labels"]["comparison"], "Nov 13")

    def parse(self, headers, row):
        with patch.object(b, "load_workbook", return_value=Book(Sheet(headers, row))):
            return b.raw_demand_rows({}, {}, [{"workbook": Path("test.xlsx"), "name": "Rebates", "actual_year": 2027, "period_key": "comparison", "label": "2027"}])[0]

    def test_reordered_columns_and_distinct_sales_metric(self):
        headers = ["Market", "Execution Start", "Execution End", "TLS Ship End", "Promo ID", "TLS Ship Start", "Description", "Approval Status", "Promo Status", "Product ID", "Product", "Promotion Type", "Fcst Base Cases", "Fcst Inc Cases", "Fcst Total Cases", "Fcst Inc"]
        row = ["NA-FED CO-OP", datetime(2027, 1, 1), datetime(2027, 1, 4), datetime(2027, 1, 1), "000JKE4R6", datetime(2027, 1, 1), "Loaded soup", "To Approve", "Planned", "TDSHLS-288/540", "LOADED SOUPS 288/540ML", "TPR/ISF", 0, 76, 76, 84706.56]
        result = self.parse(headers, row)
        self.assertEqual(result["forecast_incremental_cases"], 76)
        self.assertEqual(result["promo_id"], "000JKE4R6")
        self.assertEqual(result["tls_ship_start"], date(2027, 1, 1))
        self.assertTrue(result["is_display_product"])
        conversion = b.conversion_for_row(result, {})
        self.assertEqual(conversion["conversion"], 24)
        self.assertEqual(conversion["base_pack_size"], "LOADED SOUPS 12/540ML")

    def test_product_level_incremental_column_wins(self):
        headers = ["Fcst Inc Cases", "Market", "Execution Start", "Execution End", "Description", "Promo ID", "Approval Status", "Promo Status", "Product ID", "Product", "Promotion Type", "Fcst Base Cases", "Fcst Inc Cases", "Fcst Total Cases"]
        row = [999999, "NA-FED CO-OP", datetime(2027, 1, 1), datetime(2027, 1, 4), "Regular soup", "ID", "Approved", "Committed", "TUSSKC-4/24", "SS KCOMP 4/24CT", "TPR/ISF", 0, 38, 38]
        self.assertEqual(self.parse(headers, row)["forecast_incremental_cases"], 38)

    def test_inventory_lifecycle_and_reversed_ship_dates(self):
        moves = b.inventory_movement_splits(date(2027, 7, 1), date(2027, 8, 1), date(2027, 8, 31))
        self.assertEqual([m["movement_sign"] for m in moves], [1, -1])
        for move in moves:
            self.assertAlmostEqual(sum(s[1] for s in move["splits"]), 1)
        same = b.inventory_movement_splits(date(2027, 7, 1), date(2027, 7, 15), date(2027, 7, 31))
        self.assertEqual(sum(m["movement_sign"] * sum(s[1] for s in m["splits"]) for m in same), 0)
        reversed_ship = b.inventory_movement_splits(date(2027, 2, 1), date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(reversed_ship[0]["splits"][0][0], 1)
        self.assertEqual(reversed_ship[0]["splits"][0][1], 1)

    def test_excludes_only_requested_promo_for_all_years(self):
        headers = ["Market", "Execution Start", "Execution End", "TLS Ship Start", "Description", "Promo ID", "Approval Status", "Promo Status", "Product ID", "Product", "Promotion Type", "Fcst Base Cases", "Fcst Inc Cases", "Fcst Total Cases"]
        source = ["NA-JEAN COUTU", datetime(2026, 2, 4), datetime(2026, 2, 10), datetime(2026, 1, 28), "Jean Coutu regular promo", "000JLNZBT", "Approved", "Committed", "TUSSKC-4/24", "SS KCOMP 4/24CT", "TPR/ISF", 0, 38, 38]
        for year in (2025, 2026, 2027):
            excluded = self.parse(headers, source)
            excluded["year"] = year
            kept = copy.deepcopy(excluded)
            kept["promo_id"] = "KEEP-JC"
            kept["source_row"] = 8
            result = b.transform_comparison("yoy", b.COMPARISON_CONFIGS_BY_YEAR[2027]["yoy"], [excluded, kept], {}, {"NA-JEAN COUTU": "Jean Coutu"})
            self.assertEqual(len(result["excluded_rows"]), 1)
            self.assertEqual(result["excluded_rows"][0]["reason"], "Promo explicitly excluded by user")
            self.assertTrue(result["detail_rows"])
            self.assertTrue(result["inventory_detail_rows"])
            self.assertTrue(all(r["promo_id"] == "KEEP-JC" and r["banner"] == "Jean Coutu" for r in result["detail_rows"]))
            self.assertTrue(all(r["promo_id"] == "KEEP-JC" for r in result["inventory_detail_rows"]))


if __name__ == "__main__":
    unittest.main()
