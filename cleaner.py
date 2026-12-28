#!/usr/bin/env python3
"""CSV Cleaner Toolkit — tidy up messy CSV lists with zero dependencies.

Reads a messy CSV (contact lists, customer exports, sign-up sheets),
cleans it, and writes:
  * a cleaned CSV
  * an issues CSV listing every row/cell that could not be cleaned,
    with the reason — nothing is silently dropped or invented.

What it does
------------
* Trims whitespace in every cell; normalises headers (lowercase, _).
* Phone numbers: strips spaces/dashes/brackets; Hong Kong 8-digit
  numbers get the +852 prefix; numbers already in +<country> form are
  kept; anything else is flagged as an issue.
* Emails: lowercased and format-checked; invalid ones are flagged.
* Dates: common formats (2026-01-05, 05/01/2026, 05-01-2026,
  2026/01/05, 5 Jan 2026) are rewritten as ISO YYYY-MM-DD;
  unparseable dates are flagged.
* Duplicates: rows are de-duplicated by a key column (default:
  email, falling back to phone). The first occurrence wins.
* A summary report is printed: rows in/out, duplicates removed,
  and per-type issue counts.

Column detection is by header name: any header containing "phone",
"tel" or "mobile" is treated as a phone column; "email" as email;
"date" or "dob" as a date. Everything else is trimmed only.

Usage
-----
    python3 cleaner.py messy.csv -o cleaned.csv
    python3 cleaner.py messy.csv -o cleaned.csv --key phone
    python3 cleaner.py messy.csv -o cleaned.csv --issues problems.csv

Pure Python 3.9+ standard library. No pip installs, ever.
A free seed from TheSeedWorks (https://github.com/zero04251991).
MIT License.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import datetime

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y", "%d %B %Y")


# ---------------------------------------------------------------- normalisers

def normalize_header(name: str) -> str:
    """'  Phone Number ' -> 'phone_number'"""
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def normalize_phone(raw: str) -> tuple[str, str | None]:
    """Return (cleaned, issue). issue is None when the number looks fine."""
    value = raw.strip()
    if not value:
        return "", "empty"
    has_plus = value.startswith("+")
    digits = re.sub(r"\D", "", value)
    if has_plus:
        if 8 <= len(digits) <= 15:
            return "+" + digits, None
        return value, "invalid_phone"
    # Hong Kong local number: 8 digits.
    if len(digits) == 8:
        return "+852" + digits, None
    # Hong Kong number written without the plus: 852 + 8 digits.
    if len(digits) == 11 and digits.startswith("852"):
        return "+" + digits, None
    if 7 <= len(digits) <= 15:
        # Plausible length but no country code we can safely assume.
        return digits, "missing_country_code"
    return value, "invalid_phone"


def normalize_email(raw: str) -> tuple[str, str | None]:
    value = raw.strip().lower()
    if not value:
        return "", "empty"
    if EMAIL_RE.match(value):
        return value, None
    return value, "invalid_email"


def normalize_date(raw: str) -> tuple[str, str | None]:
    value = raw.strip()
    if not value:
        return "", "empty"
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date().isoformat(), None
        except ValueError:
            continue
    return value, "invalid_date"


def column_kind(header: str) -> str:
    h = header.lower()
    if "email" in h:
        return "email"
    if any(k in h for k in ("phone", "tel", "mobile")):
        return "phone"
    if "date" in h or "dob" in h:
        return "date"
    return "text"


# ---------------------------------------------------------------- core

def clean_rows(rows: list[dict], key: str = "email") -> tuple[list[dict], list[dict], dict]:
    """Clean a list of row dicts (headers already normalised).

    Returns (cleaned_rows, issues, stats). Each issue is a dict:
    {row: <1-based data row number>, column, value, reason}.
    """
    issues: list[dict] = []
    stats = {"rows_in": len(rows), "duplicates_removed": 0, "cells_flagged": 0}
    cleaned: list[dict] = []
    seen: dict[str, int] = {}

    normalisers = {"email": normalize_email, "phone": normalize_phone, "date": normalize_date}

    for idx, row in enumerate(rows, start=1):
        out: dict[str, str] = {}
        for header, cell in row.items():
            value = (cell or "").strip()
            kind = column_kind(header)
            if kind in normalisers and value:
                new_value, issue = normalisers[kind](value)
                out[header] = new_value
                if issue:
                    issues.append({"row": idx, "column": header, "value": value, "reason": issue})
                    stats["cells_flagged"] += 1
            else:
                out[header] = value

        # De-duplication key: chosen column, falling back to phone, then email.
        dedupe_value = (out.get(key) or "").strip()
        if not dedupe_value:
            dedupe_value = (out.get("phone") or out.get("email") or "").strip()
        if dedupe_value:
            if dedupe_value in seen:
                stats["duplicates_removed"] += 1
                issues.append({"row": idx, "column": key, "value": dedupe_value,
                               "reason": f"duplicate_of_row_{seen[dedupe_value]}"})
                continue
            seen[dedupe_value] = idx
        cleaned.append(out)

    stats["rows_out"] = len(cleaned)
    return cleaned, issues, stats


# ---------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean a messy CSV list (zero dependencies).")
    parser.add_argument("input", help="input CSV file")
    parser.add_argument("-o", "--output", required=True, help="where to write the cleaned CSV")
    parser.add_argument("--key", default="email",
                        help="column used to detect duplicates (default: email)")
    parser.add_argument("--issues", default=None,
                        help="where to write the issues CSV (default: <output>.issues.csv)")
    args = parser.parse_args(argv)

    with open(args.input, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            print("error: input has no header row", file=sys.stderr)
            return 2
        headers = [normalize_header(h) for h in reader.fieldnames]
        rows = [
            {headers[i]: (raw.get(orig) or "") for i, orig in enumerate(reader.fieldnames)}
            for raw in reader
        ]

    key = normalize_header(args.key)
    cleaned, issues, stats = clean_rows(rows, key=key)

    with open(args.output, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        writer.writerows(cleaned)

    issues_path = args.issues or (args.output + ".issues.csv")
    with open(issues_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["row", "column", "value", "reason"])
        writer.writeheader()
        writer.writerows(issues)

    print(f"Rows in:            {stats['rows_in']}")
    print(f"Rows out:           {stats['rows_out']}")
    print(f"Duplicates removed: {stats['duplicates_removed']}")
    print(f"Cells flagged:      {stats['cells_flagged']} (see {issues_path})")
    print(f"Cleaned file:       {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
