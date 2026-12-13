from __future__ import annotations

import csv
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []
checked = 0

for path in sorted(ROOT.glob("*.csv")):
    checked += 1
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            header = next(reader, None)
            if not header or not any(cell.strip() for cell in header):
                raise ValueError("missing or empty header")
            if len(header) != len(set(header)):
                raise ValueError("duplicate column names")
            rows = sum(1 for row in reader if row)
            if rows == 0:
                raise ValueError("no data rows")
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        errors.append(f"{path.name}: {exc}")

for name in ("company_employee.xlsx", "dwh.pptx"):
    path = ROOT / name
    if path.exists():
        checked += 1
        if not zipfile.is_zipfile(path):
            errors.append(f"{name}: invalid Office Open XML archive")

pdf = ROOT / "Project Report.pdf"
if pdf.exists():
    checked += 1
    with pdf.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            errors.append(f"{pdf.name}: missing PDF signature")

if errors:
    print("\n".join(f"FAIL: {error}" for error in errors))
    sys.exit(1)

print(f"Validated {checked} deliverable files.")
