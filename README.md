# Продажи по артикулам и дням / Daily sales by SKU

[Русский](#русский) | [English](#english)

## Русский

### Что делает скрипт

Для задания я использую небольшой скрипт на Python. Он читает `sales.csv`
и сохраняет продажи по артикулам и дням в `daily_by_sku.csv`:

| Колонка | Значение |
| --- | --- |
| `sku` | Артикул товара |
| `order_date` | Дата заказа, `ГГГГ-ММ-ДД` |
| `orders` | Число уникальных заказов, **включая отменённые** |
| `revenue` | Сумма `quantity × price` **только для выкупленных заказов** (`delivered`), в рублях |

В отчёте одна строка на артикул за день. Строки отсортированы по артикулу и дате.
Если в заказе три товара, это всё равно один заказ. Отменённые заказы тоже
учитываются, но не добавляют выручку. Повторы одного заказа считаются один раз.

### Как запустить

Решение доступно на [GitHub](https://github.com/arahmani25/sales-report).
Для запуска нужен Python 3.10 или новее. Устанавливать дополнительные пакеты не нужно.

Сначала скачайте проект:

```sh
git clone https://github.com/arahmani25/sales-report.git
cd sales-report
```

Исходный `sales.csv` из задания не включён в репозиторий. Скопируйте его
без изменений в папку проекта рядом с `sales_report.py`, затем запустите:

```sh
python sales_report.py
```

Отчёт появится в текущей папке как `daily_by_sku.csv`. В терминале будут
количество обработанных строк, заказов и общая выручка. Если отчёт уже есть,
при успешном запуске скрипт заменит его.

Чтобы указать другой входной файл и путь результата:

```sh
python sales_report.py "path/to/sales.csv" -o "path/to/report.csv"
```

Замените пути из примера на свои. `--output` — полная форма `-o`;
справка: `python sales_report.py --help`.

### Что было в данных

- **60 повторных строк.** Скрипт убирает повторы по `order_id`. Если у одного
  заказа разные данные, он сообщает об ошибке, а не выбирает запись наугад.
- **35 статусов с другим написанием.** Скрипт убирает пробелы, приводит статус
  к нижнему регистру и заменяет `canceled` на `cancelled`.
  Пустой или неизвестный статус считается ошибкой.
- **4 пропуска количества.** Все они в отменённых заказах. Такие заказы остаются
  в отчёте с нулевой выручкой, без подстановки количества.
- **5 пар артикул/день только с отменами.** Они тоже остаются в отчёте с нулевой выручкой.
- Других пропусков, некорректных дат, количеств или цен не обнаружено.

Скрипт проверяет заголовки, число полей в строке, номера заказов, артикулы, даты
и числа. Количество должно быть целым и больше нуля, а цена — конечным числом
не меньше нуля. Количество или цена могут отсутствовать только у отменённых
заказов. Если значение заполнено неправильно, скрипт сообщит об ошибке.
При ошибке во входных данных старый отчёт сохраняется.
Для денег использую `Decimal`, чтобы избежать ошибок округления при расчёте.

### Проверка результата

Запуск тестов:

```sh
python -m unittest -v
```

Все **11 тестов прошли**. Они проверяют повторы, отмены, статусы, ошибки в данных,
дробные цены и готовый отчёт. Результат также проверен отдельным расчётом
в SQLite, без вызова функций скрипта: **совпали все 631 строки**.
Для этой проверки использовались целые числа, так как все цены в исходном файле целые.

| Показатель | Результат на исходном файле |
| --- | ---: |
| Входные строки | 13 858 |
| Удалённые повторные копии | 60 |
| Уникальные заказы | 13 798 |
| Выкупленные / отменённые заказы | 12 047 / 1 751 |
| Выручка, руб. | 10 276 540 |
| Строки результата | 631 |

Пример для проверки: `UYT-0012` за `2026-09-19` — одна выкупленная единица по 490
рублей и один отменённый заказ. Итого: **2 заказа, 490 рублей выручки**.

### Использование ИИ и ограничения

Я использовал OpenAI Codex при разборе задания, планировании, написании скрипта,
тестов и README, а также для проверки результата. Он также помог с финальной
проверкой и текстом README перед сдачей. Тесты и отдельный расчёт не выявили
ошибок в расчётах, поэтому менять логику после проверки не понадобилось.

В этом решении один номер заказа соответствует одной записи, как в исходном
файле. Если данные одного заказа расходятся или статус неизвестен, нужно уточнить
данные. Все заказы хранятся в памяти — для этого файла этого достаточно.
Известных недоделок по заданию нет.

## English

### What the script does

For this assignment, I used a small Python script to read `sales.csv`
and save daily sales by SKU to `daily_by_sku.csv`:

| Column | Meaning |
| --- | --- |
| `sku` | Product identifier |
| `order_date` | Order date, `YYYY-MM-DD` |
| `orders` | Unique orders, **including cancelled orders** |
| `revenue` | Sum of `quantity × price` for **delivered orders only**, in rubles |

The report has one row for each SKU and day, sorted by SKU and date.
Three items in one order still count as one order. Cancelled orders count too,
but add no revenue. Repeated copies of the same order are counted once.

### How to run

The solution is available on [GitHub](https://github.com/arahmani25/sales-report).
You need Python 3.10 or newer. There are no extra packages to install.

First, clone the project:

```sh
git clone https://github.com/arahmani25/sales-report.git
cd sales-report
```

The `sales.csv` supplied with the assignment is excluded from the repository.
Copy that file, without changing it, into the project directory next to
`sales_report.py`. Then run:

```sh
python sales_report.py
```

The script saves `daily_by_sku.csv` in the current directory and prints the
row count, order count and total revenue. If a report already exists,
a successful run replaces it.

To choose another input file and output path:

```sh
python sales_report.py "path/to/sales.csv" -o "path/to/report.csv"
```

Replace these example paths with your actual paths. `--output` is the long form
of `-o`; for help, run `python sales_report.py --help`.

### What I found in the data

- **60 duplicate rows.** The script removes repeats by `order_id`. If the same
  order has different data, it reports an error instead of picking a record.
- **35 status values with different spelling or formatting.** The script removes
  surrounding spaces, converts them to lowercase and changes `canceled` to
  `cancelled`. Empty or unknown statuses cause an error.
- **4 missing quantities.** All are in cancelled orders. These orders stay
  in the report with zero revenue, without filling in a quantity.
- **5 SKU/day pairs with only cancellations.** These stay in the report with zero revenue too.
- No other missing values or invalid dates, quantities or prices were found.

The script checks headers, the number of fields, order IDs, SKUs, dates and
numbers. Quantities must be whole numbers above zero, and prices must be finite
and at least zero. Quantity or price can be missing only for cancelled orders.
An invalid value still causes an error. If the input fails these checks,
the existing report stays unchanged. I use `Decimal` for money to avoid
floating-point rounding errors.

### Checking the result

Run the tests:

```sh
python -m unittest -v
```

All **11 tests passed**. They cover duplicates, cancellations, statuses, invalid
data, decimal prices and the finished report. The result was also checked with
a separate SQLite calculation, without calling the script's functions:
**all 631 rows matched**. This check used whole numbers because all prices
in the supplied file are integers.

| Measure | Result for the original file |
| --- | ---: |
| Input rows | 13,858 |
| Duplicate copies removed | 60 |
| Unique orders | 13,798 |
| Delivered / cancelled orders | 12,047 / 1,751 |
| Revenue, RUB | 10,276,540 |
| Output rows | 631 |

Example to check: `UYT-0012` on `2026-09-19` has one delivered unit at 490 and one
cancelled order. Result: **2 orders, 490 rubles revenue**.

### AI assistance and limitations

I used OpenAI Codex to help understand the assignment, plan the work, write
the script, tests and README, and check the result. It also helped with the
final review and README wording before submission. The tests and separate
calculation found no calculation errors, so no changes to the calculation
logic were needed after those checks.

This solution assumes one order ID represents one record, as in the supplied
file. Conflicting records or unknown statuses need clarification. All orders
are kept in memory, which is enough for this dataset. There are no known
unfinished parts of the assignment.
