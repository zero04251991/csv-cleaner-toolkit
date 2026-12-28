# CSV Cleaner Toolkit

🌱 A free seed from [TheSeedWorks](https://github.com/zero04251991) — *free seeds, open worlds.*

Messy CSV lists are everywhere: customer exports with mixed phone formats, sign-up sheets with duplicates, dates in five different styles. This toolkit cleans them up with **plain Python — zero dependencies, nothing to install**.

```bash
python3 cleaner.py examples/messy_contacts.csv -o cleaned.csv
```

```
Rows in:            8
Rows out:           7
Duplicates removed: 1
Cells flagged:      3 (see cleaned.csv.issues.csv)
Cleaned file:       cleaned.csv
```

(That output is real — it is what the tool prints on the bundled example.)

## What it fixes

| Problem | What happens |
|---|---|
| Stray spaces everywhere | Every cell trimmed; headers normalised (`Phone Number` → `phone_number`) |
| Phones like `9123 4567`, `(852) 9876 5432`, `+44 20 ...` | HK 8-digit numbers get `+852`; international `+` numbers kept as-is; too-short numbers flagged |
| Emails like `USER@Example.COM`, `not-an-email` | Lowercased; invalid formats flagged |
| Dates like `05/01/2026`, `9 Jan 2026`, `2026/01/05` | Rewritten as ISO `2026-01-05`; impossible dates (`32/13/2026`) flagged |
| The same person listed twice | De-duplicated by email (or `--key phone`); first occurrence wins |
| Bad data | **Never silently dropped or invented.** Every problem lands in an *issues CSV* with row, column, value and reason |

## Usage

```bash
python3 cleaner.py INPUT.csv -o OUTPUT.csv [--key email] [--issues PATH]
```

- Columns are detected by header name: contains `phone`/`tel`/`mobile` → phone, `email` → email, `date`/`dob` → date. Other columns are trimmed only.
- The issues file defaults to `<output>.issues.csv`.
- Requires Python 3.9+. Standard library only — no `pip install` anything.

## Try it

The `examples/` folder has a deliberately messy contact list (fictional people), plus the cleaned output the tool produces from it. The `tests/` folder has the unit tests:

```bash
python3 -m unittest discover -s tests -v
```

## Build on it

Obvious next steps if you fork it: more regions for phone rules, a `--fill` option for blank cells, JSON output, or a tiny GUI. The normaliser functions in `cleaner.py` are deliberately small and separate so you can lift just the ones you need.

## License

MIT — free to use, copy, modify and use commercially. A ⭐ helps other people find it.

---

## 繁體中文簡介

零依賴嘅 Python CSV 清洗工具：唔使裝任何套件，食一份亂糟糟嘅名單（電話格式唔統一、電郵大細楷亂、日期五種寫法、重複行），出一份乾淨 CSV，加一份「問題清單」逐格列明邊啲資料有咩問題 — 唔會靜靜雞丟資料或者作資料。香港電話自動加 +852。附範例同單元測試，MIT 授權。
