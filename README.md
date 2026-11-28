# Продажи по артикулам и дням / Daily sales by SKU

[Русский](#русский) | [English](#english)

## Русский

### Что делает скрипт

Читает `sales.csv` и создаёт `daily_by_sku.csv`:

| Колонка | Значение |
| --- | --- |
| `sku` | Артикул товара |
| `order_date` | Дата заказа, `ГГГГ-ММ-ДД` |
| `orders` | Число уникальных заказов, **включая отменённые** |
| `revenue` | Сумма `quantity × price` **только для выкупленных заказов** (`delivered`), в рублях |

Каждая строка результата — один артикул за один день. Сортировка — по артикулу,
затем по дате. Три единицы товара в одном заказе считаются одним заказом.
Отмена тоже считается одним заказом, но даёт нулевую выручку.
Повторные строки заказа учитываются один раз.

### Как запустить

Решение сдаётся через [репозиторий GitHub](https://github.com/arahmani25/sales-report).
Требуется Python 3.10 или новее; дополнительные пакеты не нужны.

```sh
git clone https://github.com/arahmani25/sales-report.git
cd sales-report
```

Предоставленный `sales.csv` исключён из репозитория. Поместите исходный файл
без изменений в папку проекта рядом с `sales_report.py`, затем выполните:

```sh
python sales_report.py
```

Результат — `daily_by_sku.csv` в текущей папке. В терминале выводятся счётчики
и общая выручка. При успешном запуске предыдущий отчёт перезаписывается.

Чтобы указать другой входной файл и путь результата:

```sh
python sales_report.py "path/to/sales.csv" -o "path/to/report.csv"
```

Замените пути из примера на свои. `--output` — полная форма `-o`;
справка: `python sales_report.py --help`.

### Проблемы в данных и принятые решения

- **60 повторных копий строк:** убираем повторы по `order_id`. Если данные одного
  заказа противоречат друг другу, выдаём ошибку вместо произвольного выбора записи.
- **35 значений статуса требуют нормализации:** убираем пробелы, приводим к нижнему регистру,
  заменяем `canceled` на `cancelled`. Неизвестный или пустой статус — ошибка.
- **4 пропуска количества:** все относятся к отменённым заказам. Сохраняем
  заказы с нулевой выручкой; количество не придумываем.
- **5 групп содержат только отмены:** сохраняем их с нулевой выручкой.
- Других пропусков, некорректных дат, количеств или цен не обнаружено.

Скрипт также проверяет заголовки, число полей в строках, идентификаторы, даты и числа.
Количество должно быть целым положительным числом; цена — конечным неотрицательным
числом. Пропуск количества или цены допускается только для отменённых заказов.
Некорректное заполненное значение всё равно считается ошибкой.
Ошибка проверки входных данных не меняет существующий отчёт.
Для денежных расчётов используется `Decimal`, чтобы избежать ошибок вычислений
с числами с плавающей точкой.

### Как проверяли результат

Запуск тестов:

```sh
python -m unittest -v
```

Все **11 тестов прошли**. Проверены дубли, отмены, статусы, некорректные данные,
дробные цены и формирование отчёта. Дополнительно выполнен независимый расчёт
в SQLite: удалены дубли и рассчитаны показатели по артикулам и датам.
**Все 631 строки совпали**. В независимой проверке использовалась целочисленная
арифметика, поскольку в исходном файле все цены целые.

| Проверка | Ожидаемый результат для предоставленного файла |
| --- | ---: |
| Входные строки | 13 858 |
| Удалённые повторные копии | 60 |
| Уникальные заказы | 13 798 |
| Выкупленные / отменённые заказы | 12 047 / 1 751 |
| Выручка, руб. | 10 276 540 |
| Строки результата | 631 |

Ручная проверка: `UYT-0012` за `2026-09-19` — одна выкупленная единица по 490
рублей и один отменённый заказ. Итого: **2 заказа, 490 рублей выручки**.

### Использование ИИ и ограничения

OpenAI Codex помог изучить файлы, составить план, написать скрипт, тесты и README,
а также выполнить проверки, включая итоговую проверку перед сдачей.
После тестов и независимой проверки исправления расчётов не потребовались.

Предполагается, что один номер заказа соответствует одной записи, как в этом
наборе данных. Противоречия и неизвестные статусы требуют уточнения.
Заказы хранятся в памяти; для этого файла такого подхода достаточно.
Известных невыполненных требований задания нет.

## English

### What the script does

Reads `sales.csv` and creates `daily_by_sku.csv`:

| Column | Meaning |
| --- | --- |
| `sku` | Product identifier |
| `order_date` | Order date, `YYYY-MM-DD` |
| `orders` | Unique orders, **including cancelled orders** |
| `revenue` | Sum of `quantity × price` for **delivered orders only**, in rubles |

Each output row is one SKU/day pair, sorted by SKU and then date.
Three units in one order still count as one order. A cancellation counts as
one order with zero revenue. Repeated orders are counted once.

### How to run

The solution is submitted through the [GitHub repository](https://github.com/arahmani25/sales-report).
Python 3.10 or newer is required; no extra packages are needed.

```sh
git clone https://github.com/arahmani25/sales-report.git
cd sales-report
```

The supplied `sales.csv` is excluded from the repository. Place the unchanged
original dataset in the project directory beside `sales_report.py`, then run:

```sh
python sales_report.py
```

The result is `daily_by_sku.csv` in the current directory. The terminal shows
counts and total revenue. A successful run replaces the previous report.

To choose another input file and output path:

```sh
python sales_report.py "path/to/sales.csv" -o "path/to/report.csv"
```

Replace these example paths with your actual paths. `--output` is the long form
of `-o`; for help, run `python sales_report.py --help`.

### Data problems and decisions

- **60 duplicate copies:** remove repeats by `order_id`. Conflicting data for
  the same ID causes an error instead of choosing a record arbitrarily.
- **35 status values need normalization:** strip spaces, lowercase, and map `canceled` to
  `cancelled`. Unknown or empty statuses cause an error.
- **4 missing quantities:** all belong to cancelled orders. Keep the orders
  with zero revenue; do not invent quantities.
- **5 groups contain only cancellations:** include them with zero revenue.
- No other missing values or invalid dates, quantities or prices were found.

The script also checks headers, row lengths, identifiers, dates and numbers.
Quantities must be positive whole numbers; prices must be finite and nonnegative.
Missing quantity or price is allowed only for cancellations. Invalid supplied
values still cause errors. Input validation errors leave an existing report
untouched. Money is calculated with `Decimal` to avoid floating-point errors.

### How the result was checked

Run the tests:

```sh
python -m unittest -v
```

All **11 tests passed**, covering duplicates, cancellations, statuses, invalid
data, decimal prices and report output. A separate SQLite calculation removed
duplicates and grouped the source by SKU/date: **all 631 output rows matched**.
The independent check used integer arithmetic because the supplied prices are integers.

| Check | Expected result for the supplied file |
| --- | ---: |
| Input rows | 13,858 |
| Duplicate copies removed | 60 |
| Unique orders | 13,798 |
| Delivered / cancelled orders | 12,047 / 1,751 |
| Revenue, RUB | 10,276,540 |
| Output rows | 631 |

Hand check: `UYT-0012` on `2026-09-19` has one delivered unit at 490 and one
cancelled order. Result: **2 orders, 490 rubles revenue**.

### AI assistance and limitations

OpenAI Codex helped inspect the files, plan the solution, write the script,
tests and README, and run checks, including the final submission review.
No calculation fixes were needed after testing and the independent check.

One order ID is assumed to represent one record, as in this dataset.
Conflicts and unknown statuses need clarification. Orders are held in memory,
which is sufficient for this file. No required assignment feature is known
to be unfinished.
