"""Create a daily sales report with orders and revenue by SKU."""
# Отчёт по артикулам и дням: количество заказов и выручка.

import argparse
import csv
import sys
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


INPUT_COLUMNS = ("order_id", "order_date", "sku", "quantity", "price", "status")
OUTPUT_COLUMNS = ("sku", "order_date", "orders", "revenue")


def clean_order(row, line_number):
    """Очистить строку; при ошибке указать её номер в исходном файле.
    Clean one row; report its source line number if validation fails.
    """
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

    # Исправляем только известные варианты статусов; остальные считаем ошибкой.
    # Correct only known status variations; reject unrecognized statuses.
    status = order["status"].lower()
    if status == "canceled":
        status = "cancelled"
    if status not in ("delivered", "cancelled"):
        raise ValueError(f"Line {line_number}: unknown status {order['status']!r}")
    order["status"] = status

    # Отменённые заказы учитываем даже при пропуске количества или цены.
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
            # Для денег используем Decimal, чтобы избежать ошибок float.
            # Use Decimal for money to avoid floating-point errors.
            try:
                price = Decimal(value)
            except InvalidOperation:
                raise ValueError(f"Line {line_number}: price must be a number") from None
            if not price.is_finite() or price < 0:
                raise ValueError(f"Line {line_number}: price must be finite and nonnegative")
            order[name] = price

    return order


def read_orders(input_path):
    """Прочитать и проверить заказы; вернуть уникальные записи и счётчики.
    Read and validate orders; return unique records and input counters.
    """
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

            # Одинаковые повторы пропускаем; противоречивые записи отклоняем.
            # Skip matching duplicates; reject conflicting records.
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


def aggregate_orders(orders):
    """Учесть каждый уникальный заказ; выручку начислять только при выкупе.
    Count every unique order; add revenue only for delivered orders.
    """
    daily = {}
    for order in orders:
        key = (order["sku"], order["order_date"])
        if key not in daily:
            daily[key] = {"orders": 0, "revenue": Decimal("0")}
        # Один заказ даёт +1 независимо от количества товара и отмены.
        # Each order adds one, regardless of item quantity or cancellation.
        daily[key]["orders"] += 1
        if order["status"] == "delivered":
            daily[key]["revenue"] += order["quantity"] * order["price"]
    return daily


def write_report(output_path, daily):
    """Записать существующие группы: сортировка по артикулу, затем по дате.
    Write observed groups, sorted by SKU and then date.
    """
    with open(output_path, "w", encoding="utf-8", newline="") as destination:
        writer = csv.writer(destination)
        writer.writerow(OUTPUT_COLUMNS)
        for (sku, order_date), totals in sorted(daily.items()):
            writer.writerow(
                (sku, order_date, totals["orders"], format(totals["revenue"], "f"))
            )


def main():
    """Получить пути из командной строки и выполнить расчёт отчёта.
    Read command-line paths and generate the sales report.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=Path("sales.csv"))
    parser.add_argument("-o", "--output", type=Path, default=Path("daily_by_sku.csv"))
    args = parser.parse_args()

    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("Input and output paths must be different")
        orders, stats = read_orders(args.input)
        daily = aggregate_orders(orders)
        # Сначала проверяем весь входной файл, затем открываем файл результата.
        # Read and validate the entire input before opening the output file.
        write_report(args.output, daily)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(
        f"Read {stats['input_rows']} rows; ignored {stats['duplicate_rows']} duplicates; "
        f"normalized {stats['normalized_status_rows']} status values."
    )
    print(
        f"Unique orders: {len(orders)} "
        f"(delivered: {stats['delivered']}, cancelled: {stats['cancelled']})."
    )
    print(
        f"Kept cancelled orders with missing quantity: {stats['cancelled_missing_quantity']}; "
        f"missing price: {stats['cancelled_missing_price']}."
    )
    revenue = sum((totals["revenue"] for totals in daily.values()), Decimal("0"))
    print(f"Wrote {len(daily)} rows to {args.output}; total revenue: {revenue} RUB.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
