# Daily sales by SKU

Reads a sales CSV and writes `daily_by_sku.csv` with exactly these columns:
`sku,order_date,orders,revenue`. Each row is one observed SKU/day pair,
sorted by SKU and then date. `orders` counts unique orders including
cancellations; `revenue` is quantity times unit price for delivered orders only.

## Run

Python 3.10 or newer is required. There are no third-party dependencies.
From the project folder, run:

```sh
python aggregate_sales.py
```

The default input is `sales.csv`; the output appears in the current folder
as `daily_by_sku.csv`. The supplied dataset was copied byte-for-byte to
`sales.csv`, without editing the original. The submission ZIP includes this copy.
The input is ignored by Git, as permitted by the assignment. When using a
repository without the input file, copy the supplied CSV to `sales.csv` first.

Optional input and output paths:

```sh
python aggregate_sales.py "path/to/sales.csv" -o "path/to/daily_by_sku.csv"
```

Existing output is replaced on a successful run. The script prints input,
duplicate, status, cancellation and output counts, plus total revenue.
An invalid input produces an error and exit code 1. All input is validated
before the output is opened, so input validation errors leave an existing report
untouched. Input and output paths must be different.

## Data decisions

- **Duplicates:** the 13,858 source rows contain 60 duplicate copies, leaving
  13,798 unique orders. Deduplicate by `order_id` after normalizing the fields.
  Repeated IDs must have identical normalized data; otherwise stop and report
  the conflicting row. No conflicting IDs were found in this file.
- **Statuses:** strip whitespace, lowercase, and explicitly map `canceled`
  to `cancelled`. There are 35 affected source rows: `Delivered` (7),
  `DELIVERED` (7), `delivered ` (11), `Cancelled` (4), `CANCELLED` (3),
  and `canceled` (3). Other unknown or blank statuses are errors.
- **Missing quantities:** orders `1012637`, `1010495`, `1013303`, and
  `1013394` are cancelled and have no quantity. Keep them in order counts;
  their revenue is zero. No quantity is guessed. Missing quantity or price
  is allowed only for cancellations. Invalid supplied values still cause errors.
- **Other checks:** require the six assignment columns, unique header names,
  consistent CSV row lengths, nonempty order IDs/SKUs, and valid `YYYY-MM-DD`
  dates. Nonempty quantities must be positive whole numbers; prices must be
  finite and nonnegative. Zero price is allowed. No other missing values,
  invalid dates, or invalid supplied quantities/prices were found.
- **Money:** use `Decimal` to avoid binary floating-point rounding. Revenue
  is written as a plain decimal number in rubles without currency symbols.
- **Groups:** keep cancellation-only groups with zero revenue. Do not add
  SKU/day combinations that were absent from the input.

## Verification

Run the small, hand-checkable examples:

```sh
python -m unittest -v
```

All 11 tests passed. They cover duplicate removal, normalized duplicates,
status variants, order counts versus quantities, decimal and zero prices,
cancellations with missing values, conflicting IDs, invalid records, headers,
row lengths, sorting, custom paths, empty data, and output protection.

The supplied dataset produced these control figures:

| Check | Result |
| --- | ---: |
| Source data rows | 13,858 |
| Duplicate copies removed | 60 |
| Unique orders / sum of output `orders` | 13,798 |
| Delivered orders | 12,047 |
| Cancelled orders | 1,751 |
| Delivered units | 15,006 |
| Total revenue, RUB | 10,276,540 |
| Output SKU/day rows | 631 |
| Cancellation-only groups | 5 |

An independent check loaded the original CSV into an in-memory SQLite database,
removed exact duplicate rows with `SELECT DISTINCT`, and grouped by SKU/date
using `COUNT(DISTINCT order_id)` and conditional `SUM(quantity * price)`.
Status comparisons used `LOWER(TRIM(status))`. Integer price arithmetic was
appropriate for this check because every supplied price is an integer.
All 631 output rows matched, including order, values and headers; output keys
were unique. The copied source also matched the original byte-for-byte.

Source spot checks:

- `UYT-0012`, `2026-09-19`: order `1012156` delivered one unit at 490;
  order `1013589` cancelled. Result: **2 orders, 490 revenue**.
- `UYT-0011`, `2026-09-16`: cancelled order `1013394` has a missing
  quantity. Result: **1 order, 0 revenue**.
- `UYT-0003`, `2026-10-10`: 30 unique orders, 27 delivered.
  Result: **30 orders, 21,240 revenue**, despite a duplicate source row.

## AI assistance

OpenAI Codex assisted with inspecting the document and CSV, proposing the plan,
writing the script and tests, running verification, and drafting this README.
The plan and data rules were reviewed with the candidate before implementation.
The initial inspection needed UTF-8 console output to read Cyrillic filenames.
No calculation failures were found in the completed tests or independent check.

## Assumptions and limitations

One order ID represents one order record, as in the supplied file. Multiple
different lines for the same ID require clarification and are rejected.
Unknown statuses and conflicting duplicates are not resolved automatically.
Malformed data stops processing rather than silently dropping orders.
The script keeps unique orders in memory, which is sufficient for this dataset.
No required assignment feature is known to be unfinished.

The submission ZIP includes a normal `.git` directory with four incremental
commits. It was assembled in a temporary repository because the original
workspace's `.git` directory was read-only to the execution environment.
Extract the ZIP into a new folder to inspect its history with `git log --oneline`.
