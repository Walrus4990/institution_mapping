"""Step 10: write the deliverable workbook from the step-8 outputs.
Usage: step10_workbook.py WORKDIR OUTDIR"""
import sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

W, OUT = sys.argv[1:3]
mp = pd.read_csv(f"{OUT}/mapping_by_raw_spelling.csv", keep_default_na=False).drop(columns=["clean"])
inst = pd.read_csv(f"{OUT}/institutions.csv", keep_default_na=False)
loc = pd.read_csv(f"{OUT}/local_id_register.csv", keep_default_na=False)
res = pd.read_csv(f"{W}/rules/research.csv", keep_default_na=False)[["clean", "outcome", "ror_id", "name", "country", "org_type", "evidence", "source", "note", "date"]]

L = lambda d: int(d.learners.sum())
tot = L(mp)
summary = [
    ["Institution mapping", ""], ["", ""],
    ["Learners", tot], ["Raw spellings (spelling x country rows)", len(mp)],
    ["Learners with a ROR ID", L(mp[mp.id_kind == "ROR"])], ["Learners with a local ID", L(mp[mp.id_kind == "LOCAL"])],
    ["Learners with no organisation (NOT_APPLICABLE / NOT_SPECIFIED)", L(mp[mp.org_type.isin(["NOT_APPLICABLE", "NOT_SPECIFIED"])])],
    ["Learners with a pre-filled suggestion awaiting review", L(mp[mp.status == "suggested"])],
    ["Learners uncoded (name kept, no ID)", L(mp[mp.status == "uncoded"])], ["", ""],
    ["Columns (mapping sheet)", ""],
    ["canonical_name", "Proper name: ROR name, the institution's own spelling, or the tidied most common spelling. Country/city added where two IDs share a name."],
    ["institution_id", "ROR ID or LOCAL-xxxx (unique organisation verified online, not in ROR). Empty = no ID."],
    ["org_type", "EDUCATION, TEACHING_HOSPITAL, HOSPITAL, RESEARCH, GOVERNMENT, COMPANY_OR_NGO, NOT_SPECIFIED, NOT_APPLICABLE (empty = unknown)."],
    ["status", "final = settled; suggested = P3/P4 match waiting for review (see review_sheet_v2); uncoded = no ID yet."],
    ["rule", "Which step or rule produced the row (see rulebook in the project)."],
    ["Method", "Steps 1-10 are Python scripts reading settings.json, research.csv and the reviewer's decisions; web research is the only manual input and is logged on the 'research log' sheet."],
]
wb = Workbook()
ws = wb.active; ws.title = "read me"
for r in summary: ws.append(r)
ws["A1"].font = Font(name="Arial", size=13, bold=True)
for sheet_name, df in [("mapping", mp), ("institutions", inst), ("local IDs", loc), ("research log", res)]:
    s = wb.create_sheet(sheet_name)
    s.append(list(df.columns))
    for row in df.itertuples(index=False): s.append(list(row))
    for c in s[1]:
        c.font = Font(name="Arial", size=10, bold=True); c.fill = PatternFill("solid", fgColor="DDDDDD")
    s.freeze_panes = "B2"; s.auto_filter.ref = s.dimensions
    for col in s.columns:
        w = max(len(str(c.value or "")) for c in list(col)[:300])
        s.column_dimensions[col[0].column_letter].width = min(max(10, w + 2), 55)
for s in wb.worksheets:
    for row in s.iter_rows(min_row=2 if s.title != "read me" else 1):
        for c in row:
            if not c.font.bold: c.font = Font(name="Arial", size=10)
ws.column_dimensions["A"].width = 58; ws.column_dimensions["B"].width = 110
for row in ws.iter_rows():
    for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
ws["A1"].font = Font(name="Arial", size=13, bold=True); ws["A11"].font = Font(name="Arial", size=10, bold=True)
wb.save(f"{OUT}/institution_mapping.xlsx")
print("saved; learners", tot)
