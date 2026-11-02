import importlib.util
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


if __name__ == "__main__":
    unittest.main()
