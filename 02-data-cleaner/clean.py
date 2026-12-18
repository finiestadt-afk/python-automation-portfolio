"""
Messy spreadsheet -> clean spreadsheet + report.

Detects column types from the header (name, email, phone, postcode, city,
date, amount), normalises every value, removes duplicates and empty rows,
and flags whatever it can't fix instead of silently guessing.

Usage:
    python clean.py klanten_rommelig.xlsx
    python clean.py export.csv --out klanten_schoon.xlsx
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

# --- column type detection -------------------------------------------------

COLUMN_HINTS = {
    "email": ["email", "e-mail", "mail"],
    "phone": ["phone", "telefoon", "tel", "mobiel", "mobile"],
    "postcode": ["postcode", "zip", "postal"],
    "date": ["date", "datum", "sinds", "since", "geboren", "created"],
    "amount": ["amount", "bedrag", "omzet", "price", "prijs", "revenue", "total", "totaal"],
    "city": ["city", "plaats", "stad", "woonplaats"],
    "name": ["name", "naam"],
}


def detect_type(column: str) -> str | None:
    col = column.lower()
    for kind, hints in COLUMN_HINTS.items():
        if any(h in col for h in hints):
            return kind
    return None


# --- cleaners: each returns (clean_value, problem_or_None) ----------------

NL_MONTHS = {"jan": 1, "feb": 2, "mrt": 3, "maa": 3, "mar": 3, "apr": 4, "mei": 5, "may": 5,
             "jun": 6, "jul": 7, "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "dec": 12}
LOWER_PARTICLES = {"van", "de", "der", "den", "het", "ter", "ten", "te", "op", "in", "'t"}
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)*\.[a-z]{2,}$")


def is_blank(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""


def clean_name(v):
    words = str(v).split()
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        # Dutch particles stay lowercase, except as the first word
        out.append(lw if (lw in LOWER_PARTICLES and i > 0) else lw[:1].upper() + lw[1:])
    # "El Amrani", "O'Brien", "Jansen-Smit": capitalise after hyphen/apostrophe too
    name = " ".join(out)
    name = re.sub(r"(?<=\w)([-'])(\w)", lambda m: m.group(1) + m.group(2).upper(), name)
    return name, None


def clean_city(v):
    city = " ".join(str(v).split()).lower()
    if city.startswith("'s-"):  # 's-Hertogenbosch, 's-Gravenhage
        return "'s-" + city[3:].title(), None
    if city.startswith("den ") or city.startswith("de "):
        parts = city.split(" ", 1)
        return f"{parts[0].capitalize()} {parts[1].title()}", None
    return city.title(), None


def clean_email(v):
    e = str(v).strip().lower().replace(" ", "").replace(",", ".")
    if EMAIL_RE.match(e):
        return e, None
    return e, f"invalid email '{str(v).strip()}'"


def clean_phone(v):
    raw = str(v).strip()
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("0031"):
        digits = digits[4:]
    elif digits.startswith("31") and len(digits) == 11:
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 9:
        return f"+31 {digits[0]} {digits[1:5]} {digits[5:]}" if digits[0] == "6" \
            else f"+31 {digits[:2]} {digits[2:5]} {digits[5:]}", None
    return raw, f"invalid phone '{raw}'"


def clean_postcode(v):
    raw = str(v)
    pc = re.sub(r"\s", "", raw).upper()
    if re.fullmatch(r"[1-9]\d{3}[A-Z]{2}", pc):
        return f"{pc[:4]} {pc[4:]}", None
    return raw.strip(), f"invalid postcode '{raw.strip()}'"


def clean_date(v):
    if isinstance(v, pd.Timestamp):
        return v.date(), None
    raw = str(v).strip()
    m = re.fullmatch(r"(\d{1,2})\s+([a-zA-Z]+)\.?\s+(\d{4})", raw)  # 5 jan 2024
    if m and m.group(2)[:3].lower() in NL_MONTHS:
        return pd.Timestamp(int(m.group(3)), NL_MONTHS[m.group(2)[:3].lower()], int(m.group(1))).date(), None
    if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", raw):  # ISO
        ts = pd.to_datetime(raw, format="%Y-%m-%d", errors="coerce")
    else:  # Dutch/European order: day first
        ts = pd.to_datetime(raw, dayfirst=True, errors="coerce")
    if pd.isna(ts):
        return raw, f"unreadable date '{raw}'"
    return ts.date(), None


def clean_amount(v):
    if isinstance(v, (int, float)):
        return round(float(v), 2), None
    raw = str(v).strip()
    s = re.sub(r"[^\d,.\-]", "", raw)
    if "," in s and "." in s:
        # whichever separator comes last is the decimal one
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        # "1234,56" -> decimal comma; "1,234" -> thousands
        s = s.replace(",", ".") if re.search(r",\d{1,2}$", s) else s.replace(",", "")
    elif s.count(".") > 1 or re.search(r"\.\d{3}$", s):
        s = s.replace(".", "")  # "1.234" or "1.234.567" -> thousands separators
    try:
        return round(float(s), 2), None
    except ValueError:
        return raw, f"unreadable amount '{raw}'"


CLEANERS = {"name": clean_name, "city": clean_city, "email": clean_email, "phone": clean_phone,
            "postcode": clean_postcode, "date": clean_date, "amount": clean_amount}
MISSING_MARKERS = {"n/a", "na", "-", "--", "onbekend", "unknown", "none", "null", "?"}


# --- pipeline ----------------------------------------------------------------

def load(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        # sniff ; vs , delimiters (Dutch Excel exports use ;)
        return pd.read_csv(path, sep=None, engine="python", dtype=str, encoding="utf-8-sig")
    return pd.read_excel(path, dtype=object)


def clean(df: pd.DataFrame):
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    types = {c: detect_type(c) for c in df.columns}
    stats = {"rows_in": len(df)}

    # 1. empty rows
    blank_mask = df.apply(lambda r: all(is_blank(v) for v in r), axis=1)
    df = df[~blank_mask]
    stats["empty_rows_removed"] = int(blank_mask.sum())

    # 2. clean every cell, collect problems per row
    issues = []
    cleaned_rows = []
    for idx, row in df.iterrows():
        new = {}
        for col, val in row.items():
            kind = types[col]
            if is_blank(val) or str(val).strip().lower() in MISSING_MARKERS:
                new[col] = None
                continue
            if kind is None:
                new[col] = " ".join(str(val).split())
                continue
            value, problem = CLEANERS[kind](val)
            new[col] = value
            if problem:
                issues.append({"source_row": idx + 2, "column": col, "problem": problem})
        new["_source_row"] = idx + 2  # +2 = header row + 1-based, matches Excel row numbers
        cleaned_rows.append(new)
    out = pd.DataFrame(cleaned_rows)

    # 3. duplicates: same email, or same name+phone when email is missing
    email_col = next((c for c, t in types.items() if t == "email"), None)
    name_col = next((c for c, t in types.items() if t == "name"), None)
    phone_col = next((c for c, t in types.items() if t == "phone"), None)
    if email_col:
        key = out[email_col].where(out[email_col].notna(),
                                   out[name_col].astype(str) + "|" + out[phone_col].astype(str)
                                   if name_col and phone_col else out["_source_row"].astype(str))
    else:
        key = out.drop(columns="_source_row").astype(str).agg("|".join, axis=1)
    dup_mask = key.duplicated(keep="first")
    duplicates = out[dup_mask]
    out = out[~dup_mask]
    stats["duplicates_removed"] = int(dup_mask.sum())

    issues_df = pd.DataFrame(issues, columns=["source_row", "column", "problem"])
    issues_df = issues_df[issues_df["source_row"].isin(out["_source_row"])]  # only rows we kept
    stats["rows_out"] = len(out)
    stats["rows_with_issues"] = int(issues_df["source_row"].nunique())
    stats["column_types"] = {c: t or "text" for c, t in types.items()}

    out = out.rename(columns={"_source_row": "Source row"})
    duplicates = duplicates.rename(columns={"_source_row": "Source row"})
    return out, duplicates, issues_df, stats


def write_report(out, duplicates, issues, stats, path: Path):
    summary = pd.DataFrame([
        ("Rows in original file", stats["rows_in"]),
        ("Empty rows removed", stats["empty_rows_removed"]),
        ("Duplicates removed", stats["duplicates_removed"]),
        ("Rows in clean file", stats["rows_out"]),
        ("Rows that still need a human check", stats["rows_with_issues"]),
    ], columns=["", "Count"])
    types = pd.DataFrame(stats["column_types"].items(), columns=["Column", "Detected as"])

    with pd.ExcelWriter(path, engine="openpyxl") as xl:
        summary.to_excel(xl, sheet_name="Report", index=False)
        types.to_excel(xl, sheet_name="Report", index=False, startrow=len(summary) + 2)
        out.to_excel(xl, sheet_name="Clean data", index=False)
        issues.to_excel(xl, sheet_name="Needs review", index=False)
        duplicates.to_excel(xl, sheet_name="Removed duplicates", index=False)
        for ws in xl.book.worksheets:
            ws.freeze_panes = "A2"
            for col in ws.columns:
                width = max(len(str(c.value or "")) for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 10), 50)
        # highlight cells that need review in the clean sheet
        from openpyxl.styles import PatternFill
        yellow = PatternFill("solid", fgColor="FFF2A8")
        ws = xl.book["Clean data"]
        header = [c.value for c in ws[1]]
        row_of = {r[header.index("Source row")].value: r for r in ws.iter_rows(min_row=2)}
        for _, issue in issues.iterrows():
            row = row_of.get(issue["source_row"])
            if row is not None:
                row[header.index(issue["column"])].fill = yellow


def main():
    ap = argparse.ArgumentParser(description="Clean a messy Excel/CSV file.")
    ap.add_argument("input", type=Path)
    ap.add_argument("--out", type=Path, help="output .xlsx (default: <input>_clean.xlsx)")
    args = ap.parse_args()
    if not args.input.exists():
        sys.exit(f"File not found: {args.input}")

    out_path = args.out or args.input.with_name(f"{args.input.stem}_clean.xlsx")
    out, duplicates, issues, stats = clean(load(args.input))
    write_report(out, duplicates, issues, stats, out_path)

    print(f"{stats['rows_in']} rows in -> {stats['rows_out']} clean rows "
          f"({stats['empty_rows_removed']} empty, {stats['duplicates_removed']} duplicates removed, "
          f"{stats['rows_with_issues']} rows flagged for review)")
    print(f"Written to {out_path}")


if __name__ == "__main__":
    main()
