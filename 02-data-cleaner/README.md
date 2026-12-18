# Spreadsheet cleaner

Takes a messy customer list (Excel or CSV) and returns a cleaned-up version. It's aimed at Dutch data: +31 phone numbers, postcodes like 1234 AB, dates written day-first, and amounts like € 1.234,56.

Some examples from the demo file:

| Before | After |
|---|---|
| `PIETER visser` | `Pieter Visser` |
| `sophie van den Berg` | `Sophie van den Berg` |
| `06-31322817` / `0031612345678` / `(06) 67800837` | `+31 6 3132 2817` |
| `1647am` | `1647 AM` |
| `2/11/2025`, `5 mrt 2024` | `2025-11-02`, `2024-03-05` |
| `€ 3.914,70` | `3914.7` |

It works out which column is which from the header names (`naam`, `e-mail`, `telefoon`, `postcode`, ...), so the columns don't need to be in a fixed order. It also removes empty rows and duplicates, where a duplicate means the same email address, or the same name and phone number if there's no email.

If it can't fix a value, for example an email without an @ or a postcode like `123`, it leaves that value alone. The cell is marked yellow and also listed on a separate "Needs review" sheet, so someone can check it by hand. I think that's better than having the script guess.

```bash
python make_messy_sample.py             # makes klanten_rommelig.xlsx (fake data)
python clean.py klanten_rommelig.xlsx   # writes klanten_rommelig_clean.xlsx
```

On the demo file: 145 rows in, 120 rows out (4 empty rows and 21 duplicates removed).

## Limitations
- Column detection only works if the headers are named something sensible. With headers like "Column1" every column is treated as plain text.
- The duplicate check doesn't catch the same person with two different email addresses.
- Names are capitalised by rules, so unusual names can come out wrong.
