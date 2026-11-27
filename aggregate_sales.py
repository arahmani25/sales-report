"""Validate a sales export and calculate daily orders and revenue by SKU."""

import csv
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation


INPUT_COLUMNS = ("order_id", "order_date", "sku", "quantity", "price", "status")
OUTPUT_COLUMNS = ("sku", "order_date", "orders", "revenue")


def clean_order(row, line_number):
    """Normalize one row, or raise an error with its source line number."""
    if None in row or any(value is None for value in row.values()):
        raise ValueError(f"Line {line_number}: wrong number of CSV fields")

    order = {name: row[name].strip() for name in INPUT_COLUMNS}
    for name in ("order_id", "sku", "order_date"):
        if not order[name]:
            raise ValueError(f"Line {line_number}: missing {name}")

    try:
        parsed_date = date.fromisoformat(order["order_date"])
        if parsed_date.isoformat() != order["order_date"]:
            raise ValueError()
    except ValueError:
        raise ValueError(f"Line {line_number}: order_date must be YYYY-MM-DD") from None

    status = order["status"].lower()
    if status == "canceled":
        status = "cancelled"
    if status not in ("delivered", "cancelled"):
        raise ValueError(f"Line {line_number}: unknown status {order['status']!r}")
    order["status"] = status

    # Cancelled orders still count, even when quantity or price is missing.
    for name in ("quantity", "price"):
        value = order[name]
        if not value:
            if status == "delivered":
                raise ValueError(f"Line {line_number}: delivered order has no {name}")
            order[name] = None
            continue

        if name == "quantity":
            if not value.isascii() or not value.isdecimal() or int(value) <= 0:
                raise ValueError(f"Line {line_number}: quantity must be a positive integer")
            order[name] = int(value)
        else:
            try:
                price = Decimal(value)
            except InvalidOperation:
                raise ValueError(f"Line {line_number}: price must be a number") from None
            if not price.is_finite() or price < 0:
                raise ValueError(f"Line {line_number}: price must be finite and nonnegative")
            order[name] = price

    return order


def read_orders(input_path):
    """Return unique, validated orders and counters describing the input."""
    orders = {}
    stats = Counter()
    with open(input_path, encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        headers = reader.fieldnames or []
        missing = set(INPUT_COLUMNS) - set(headers)
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
        if len(headers) != len(set(headers)):
            raise ValueError("Duplicate column names in CSV header")

        for row in reader:
            stats["input_rows"] += 1
            order = clean_order(row, reader.line_num)
            if row["status"] != order["status"]:
                stats["normalized_status_rows"] += 1

            order_id = order["order_id"]
            if order_id in orders:
                if order != orders[order_id]:
                    raise ValueError(
                        f"Line {reader.line_num}: conflicting data for order {order_id!r}"
                    )
                stats["duplicate_rows"] += 1
                continue

            orders[order_id] = order
            stats[order["status"]] += 1
            if order["status"] == "cancelled" and order["quantity"] is None:
                stats["cancelled_missing_quantity"] += 1
            if order["status"] == "cancelled" and order["price"] is None:
                stats["cancelled_missing_price"] += 1

    return list(orders.values()), stats
