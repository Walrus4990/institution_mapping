"""Step 26: the client's unmatched-universities list (v8 row order) with the current outcome and reason.
Usage: step26_unmatched_list.py CLIENT_V8_XLSX MAPPING_V9 MAPPING_V10B MAPPING_V11 OUT_XLSX"""
import sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
V8, M9, M10, M11, OUT = sys.argv[1:6]
u = pd.read_excel(V8, sheet_name="unmatched", keep_default_na=False)
rd = lambda f: pd.read_csv(f, keep_default_na=False, dtype={"institution_id": str}).set_index(["raw_institution", "country"])
m, v9, v10 = rd(M11), rd(M9), rd(M10)
rows = []
for k, r in u.iterrows():
    key = (r.raw_institution, r.country); x = m.loc[key]
    if x.institution_id:
        out = "coded " + x.id_kind + (" (website found)" if (x.verified_uni_16_oct == "yes" or (x.get("known_org_16_oct", "") == "yes" and "confirmed" in x.rule)) else " (2+ learners)" if x.id_kind == "LOCAL" else "")
    elif x.org_type in ("NOT_SPECIFIED", "NOT_APPLICABLE"):
        out = x.org_type
    elif "verified" in x.rule:
        out = "name verified, not in ROR"
    else:
        out = "uncoded"
    ch = lambda p: (x.institution_id != p.institution_id) or (x.canonical_name != p.canonical_name) or (x.org_type != p.org_type)
    rows.append(dict(excel_row=k + 2, category=r.category, country=r.country, raw_institution=r.raw_institution, learners=r.learners,
                     outcome=out, canonical_name=x.canonical_name, institution_id=x.institution_id, org_type=x.org_type,
                     reason_and_source=x.rule, changed_since_v9="yes" if ch(v9.loc[key]) else "", new_in_latest="yes" if ch(v10.loc[key]) else ""))
d = pd.DataFrame(rows)
wb = Workbook(); ws = wb.active; ws.title = "unmatched"; ws.append(list(d.columns))
Y = PatternFill("solid", fgColor="FFF2CC"); G = PatternFill("solid", fgColor="E2EFDA"); H = PatternFill("solid", fgColor="DDDDDD")
for r in d.itertuples(index=False):
    ws.append(list(r))
for c in ws[1]:
    c.font = Font(name="Arial", size=10, bold=True); c.fill = H
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.font = Font(name="Arial", size=10); c.alignment = Alignment(vertical="top", wrap_text=c.column in (4, 7, 10))
    f = G if row[11].value == "yes" else Y if row[10].value == "yes" else None
    if f:
        for c in row:
            c.fill = f
for col, w in zip("ABCDEFGHIJKL", [9, 12, 8, 42, 9, 26, 42, 14, 18, 70, 10, 10]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "E2"; ws.auto_filter.ref = ws.dimensions
s = wb.create_sheet("summary", 0); s.append(["outcome", "spellings", "learners"])
for k, g in d.groupby("outcome"):
    s.append([k, len(g), int(g.learners.sum())])
s.append([]); s.append(["yellow = changed since v9; green = changed in the latest step"])
wb.save(OUT)
print(d.outcome.value_counts().to_dict())
