# Spreadsheet Cleaner (Excel / CSV)

Turns a messy customer export into a clean, deduplicated spreadsheet, plus a report of what changed and what still needs a human check.

## Before → after
| Before | After |
|---|---|
| `PIETER visser` | `Pieter Visser` |
| `sophie van den Berg` | `Sophie van den Berg` (Dutch particles kept lowercase) |
| ` PIETER.DEJONG@EXAMPLE.COM ` | `pieter.dejong@example.com` |
| `06-31322817`, `0031612345678`, `(06) 67800837` | `+31 6 3132 2817` (one format) |
| `1647am`, ` 9570  fn ` | `1647 AM`, `9570 FN` |
| `15-08-2023`, `2/11/2025`, `5 mrt 2024` | real dates: `2023-08-15`, `2025-11-02`, `2024-03-05` |
| `€ 3.914,70`, `EUR 2985.45`, `1.481,79` | numbers: `3914.70`, `2985.45`, `1481.79` |
| `ROTTERDAM`, `den haag` | `Rotterdam`, `Den Haag` |
| `onbekend`, `n/a` | empty |

## What it does
- **Detects column types from the header** (Dutch and English): name, email, phone, postcode, city, date, amount
- **Normalises** each value: casing, whitespace, phone format, Dutch postcodes, dates (day first), amounts with `.` and `,` in either role
- **Removes** empty rows and duplicates (same email, or same name + phone when there's no email)
- **Never guesses silently**: anything it can't fix (an email without `@`, a postcode like `123`) is kept as it was, listed on a *Needs review* sheet and highlighted yellow
- Reads `.xlsx` and `.csv`, and detects `;` vs `,` separators (Dutch Excel exports use `;`)

## Output (one Excel file)
1. **Report**: rows in/out, empties and duplicates removed, rows that need review, and the type detected for each column
2. **Clean data**: the result, with a *Source row* column so every row traces back to the original
3. **Needs review**: row, column and problem
4. **Removed duplicates**: so nothing disappears without a trace

## Run it
```bash
pip install pandas openpyxl
python make_messy_sample.py            # creates klanten_rommelig.xlsx (demo data, all fake)
python clean.py klanten_rommelig.xlsx  # -> klanten_rommelig_clean.xlsx
```
Demo result: 145 rows in → 120 clean rows (4 empty and 21 duplicates removed; problem cells flagged).
