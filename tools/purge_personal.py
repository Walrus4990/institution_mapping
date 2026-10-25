"""Delete rows holding personal data (rulebook step 0 patterns) from every CSV/XLSX under the given folders.
Usage: python3 -I tools/purge_personal.py SETTINGS_JSON FOLDER...  (step 0 clean-up of stored files; rulebook 9) ; prints only file names and counts."""
import json, os, sys, csv
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")); import common
import openpyxl
PD = json.load(open(sys.argv[1], encoding="utf-8"))["personal_data"]
def bad(v):
    if not isinstance(v, str) or not v.strip(): return False
    for p in [v] + v.split(" | "):
        p = p.strip()
        if common.ROR_ID_RE.fullmatch(p) or common.DATE_RE.fullmatch(p) or p.startswith("LOCAL-"): continue
        if common.personal_data(p, PD): return True
    return False
for folder in sys.argv[2:]:
    for root, _, files in os.walk(folder):
        for fn in files:
            f = os.path.join(root, fn)
            if fn.endswith(".csv"):
                rows = list(csv.reader(open(f, encoding="utf-8-sig", errors="replace", newline="")))
                keep = [r for r in rows if not any(bad(v) for v in r)]
                if len(keep) < len(rows):
                    csv.writer(open(f, "w", encoding="utf-8", newline=""), lineterminator="\n").writerows(keep)
                    print(f, "rows removed:", len(rows) - len(keep))
            elif fn.endswith(".xlsx"):
                wb = openpyxl.load_workbook(f); n = 0
                for ws in wb:
                    for r in range(ws.max_row, 1, -1):
                        if any(bad(c.value) for c in ws[r]): ws.delete_rows(r); n += 1
                if n: wb.save(f); print(f, "rows removed:", n)
