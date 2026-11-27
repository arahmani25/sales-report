"""Small examples that can be checked by hand: python -m unittest -v."""
# Небольшие примеры для ручной проверки. Запуск: python -m unittest -v.

import csv
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from sales_report import aggregate_orders, clean_order, read_orders


SCRIPT = Path(__file__).with_name("sales_report.py")


def sample_order(**changes):
    """Создать пример заказа, заменив только указанные поля.
    Create a sample order, replacing only the specified fields.
    """
    row = {
        "order_id": "1", "order_date": "2026-09-01", "sku": "A",
        "quantity": "1", "price": "590", "status": "delivered",
    }
    row.update(changes)
    return row


class SalesTests(unittest.TestCase):
    def setUp(self):
        # Каждый тест использует временную папку, не затрагивая исходные файлы.
        # Each test uses a temporary folder without changing the source files.
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.input = self.directory / "sales.csv"
        self.output = self.directory / "daily_by_sku.csv"

    def write_input(self, rows):
        with self.input.open("w", encoding="utf-8-sig", newline="") as source:
            writer = csv.DictWriter(source, fieldnames=list(sample_order()))
            writer.writeheader()
            writer.writerows(rows)

    def run_script(self, *arguments):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments], cwd=self.directory,
            capture_output=True, text=True,
        )

    def test_complete_report_counts_orders_not_units_and_sorts(self):
        self.write_input([
            sample_order(order_id="3", sku="B", status="cancelled"),
            sample_order(quantity="3"),
            sample_order(quantity="3", price="590.00", status=" DELIVERED "),
            sample_order(order_id="2", quantity="", price="", status="canceled"),
            sample_order(order_id="4", order_date="2026-08-31", price="10"),
        ])
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.output.open(encoding="utf-8", newline="") as report:
            self.assertEqual(list(csv.reader(report)), [
                ["sku", "order_date", "orders", "revenue"],
                ["A", "2026-08-31", "1", "10"],
                ["A", "2026-09-01", "2", "1770"],
                ["B", "2026-09-01", "1", "0"],
            ])
        orders, stats = read_orders(self.input)
        self.assertEqual(len(orders), 4)
        self.assertEqual(stats["duplicate_rows"], 1)
        self.assertEqual(stats["normalized_status_rows"], 2)
        self.assertEqual(stats["cancelled_missing_quantity"], 1)
        self.assertEqual(stats["cancelled_missing_price"], 1)

    def test_identical_duplicate_is_counted_once(self):
        self.write_input([sample_order(), sample_order()])
        orders, stats = read_orders(self.input)
        self.assertEqual(len(orders), 1)
        self.assertEqual(stats["duplicate_rows"], 1)
        self.assertEqual(aggregate_orders(orders)[("A", "2026-09-01")],
                         {"orders": 1, "revenue": Decimal("590")})

    def test_known_status_variations(self):
        for supplied, expected in [
            ("Delivered", "delivered"), ("DELIVERED", "delivered"),
            ("delivered ", "delivered"), ("Cancelled", "cancelled"),
            ("CANCELLED", "cancelled"), ("canceled", "cancelled"),
        ]:
            with self.subTest(status=supplied):
                self.assertEqual(clean_order(sample_order(status=supplied), 2)["status"],
                                 expected)

    def test_decimal_prices_and_zero_price(self):
        orders = [clean_order(sample_order(order_id=str(i), price=price), i + 2)
                  for i, price in enumerate(("0.10", "0.20", "0"))]
        self.assertEqual(aggregate_orders(orders)[("A", "2026-09-01")],
                         {"orders": 3, "revenue": Decimal("0.30")})

    def test_cancelled_order_without_quantity_still_counts(self):
        order = clean_order(sample_order(status="cancelled", quantity=""), 2)
        self.assertIsNone(order["quantity"])
        self.assertEqual(aggregate_orders([order])[("A", "2026-09-01")],
                         {"orders": 1, "revenue": Decimal("0")})

    def test_invalid_values_report_source_line(self):
        cases = [
            {"order_id": ""}, {"sku": ""}, {"order_date": ""},
            {"order_date": "2026-02-30"}, {"order_date": "20260901"},
            {"status": "pending"}, {"status": ""},
            {"quantity": ""}, {"quantity": "0"}, {"quantity": "-1"},
            {"quantity": "1.5"}, {"quantity": "oops"},
            {"price": ""}, {"price": "-1"}, {"price": "oops"},
            {"price": "NaN"}, {"price": "Infinity"},
            {"status": "cancelled", "quantity": "-1"},
            {"status": "cancelled", "price": "oops"},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(ValueError, "Line 7:"):
                    clean_order(sample_order(**changes), 7)

    def test_conflicting_order_id_is_rejected(self):
        self.write_input([sample_order(), sample_order(price="600")])
        with self.assertRaisesRegex(ValueError, "Line 3: conflicting data for order '1'"):
            read_orders(self.input)

    def test_bad_headers_and_row_lengths(self):
        header = "order_id,order_date,sku,quantity,price,status\n"
        for contents in [
            "", "order_id,status\n", header.rstrip() + ",status\n",
            header + "1,2026-09-01,A,1,590\n",
            header + "1,2026-09-01,A,1,590,delivered,extra\n",
        ]:
            with self.subTest(contents=contents):
                self.input.write_text(contents, encoding="utf-8")
                with self.assertRaises(ValueError):
                    read_orders(self.input)

    def test_invalid_input_does_not_replace_existing_report(self):
        self.write_input([sample_order(), sample_order(order_id="2", status="pending")])
        self.output.write_text("previous report\n", encoding="utf-8")
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Line 3: unknown status", result.stderr)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "previous report\n")

    def test_custom_paths_and_input_overwrite_protection(self):
        self.write_input([sample_order()])
        result = self.run_script(str(self.input), "-o", "custom.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.directory / "custom.csv").exists())
        original = self.input.read_bytes()
        result = self.run_script(str(self.input), "-o", str(self.input))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Input and output paths must be different", result.stderr)
        self.assertEqual(self.input.read_bytes(), original)

    def test_header_only_input_writes_header_only_output(self):
        self.write_input([])
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.output.open(encoding="utf-8", newline="") as report:
            self.assertEqual(list(csv.reader(report)),
                             [["sku", "order_date", "orders", "revenue"]])


if __name__ == "__main__":
    unittest.main()
