"""Delete rows holding personal data (rulebook step 0 patterns) from every CSV/XLSX under the given folders.
Usage: python tools/purge_personal.py coding/coding_rules.json FOLDER...   (step 0 clean-up of stored files)
Prints only file names and counts, never the rows removed.
"""

import json
import os
import sys
import csv
from institution_mapping.core.personal_data import DATE_RE, ROR_ID_RE, personal_data
import openpyxl

with open(sys.argv[1], encoding="utf-8") as fh:
    PD = json.load(fh)["personal_data"]


def bad(v):
    if not isinstance(v, str) or not v.strip():
        return False
    for p in [v] + v.split(" | "):
        p = p.strip()
        if ROR_ID_RE.fullmatch(p) or DATE_RE.fullmatch(p) or p.startswith("LOCAL-"):
            continue
        if personal_data(p, PD):
            return True
    return False


for folder in sys.argv[2:]:
    for root, _, files in os.walk(folder):
        for fn in files:
            f = os.path.join(root, fn)
            if fn.endswith(".csv"):
                with open(f, encoding="utf-8-sig", errors="replace", newline="") as fh:
                    rows = list(csv.reader(fh))
                keep = [r for r in rows if not any(bad(v) for v in r)]
                if len(keep) < len(rows):
                    with open(f, "w", encoding="utf-8", newline="") as fh:
                        csv.writer(fh, lineterminator="\n").writerows(keep)
                    print(f, "rows removed:", len(rows) - len(keep))
            elif fn.endswith(".xlsx"):
                wb = openpyxl.load_workbook(f)
                n = 0
                for ws in wb:
                    for r in range(ws.max_row, 1, -1):
                        if any(bad(c.value) for c in ws[r]):
                            ws.delete_rows(r)
                            n += 1
                if n:
                    wb.save(f)
                    print(f, "rows removed:", n)
