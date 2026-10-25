"""Step 9: review sheet v2 - spellings still without an ID: P3/P4 suggestions pre-filled, plus uncoded names.
Usage: step9_review_sheet.py WORKDIR ROR_DIR OUT_XLSX"""
import json, sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

W, ROR_DIR, OUT = sys.argv[1:4]
S = json.load(open(f"{W}/rules/settings.json"))
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
f = pd.read_csv(f"{W}/rules/final_pairs.csv", keep_default_na=False)
sp = pd.read_csv(f"{W}/spellings.csv", keep_default_na=False).set_index("clean")
cand = pd.read_csv(f"{W}/candidates_step5.csv", keep_default_na=False).set_index("clean")
res = pd.read_csv(f"{W}/rules/research.csv", keep_default_na=False).set_index("clean")
lab = lambda i: f"{o.at[i,'display_name']} ({o.at[i,'city']}, {o.at[i,'country']})"

todo = f[f.status.isin(["suggested", "uncoded"])]
rows = []
for c, g in todo.groupby("clean"):
    ccs = sorted(set(g.country) - {""})
    sug = [i for i in dict.fromkeys(g.suggestion_id) if i]
    ids = list(sug)
    if c in cand.index:  # R8b: only in-country candidates scoring 85+
        for j in (1, 2, 3):
            i = cand.at[c, f"c{j}_id"]
            if i and i not in ids and o.at[i, "country_code"] in ccs and float(cand.at[c, f"c{j}_score"] or 0) >= S["fuzzy_in_country_alternative"]:
                ids.append(i)
    ids = ids[:3]
    r0 = g.iloc[0]
    if not ids and "step-4 type" in r0.rule: continue   # settled: named organisation typed in step 4, nothing to match
    research = ""
    if c in res.index:
        rr = res.loc[c]
        research = f"{rr.outcome} {rr['name'] or rr.ror_id} — {rr.evidence}" + (f" — {rr.source}" if rr.source else "")
    rows.append({
        "raw_spelling": sp.at[c, "example_raw_spelling"], "user_count": int(g.learners.sum()), "user_countries": ";".join(ccs),
        "status": "SUGGESTED" if sug else "uncoded",
        "result_if_left": f"{r0.canonical_name or '-'} / {r0.org_type or 'no type'} / no ID",
        **{f"candidate_{j}": (lab(ids[j - 1]) if len(ids) >= j else "") for j in (1, 2, 3)},
        "research": research, "rule": r0.rule,
        "reviewer_decision": "1" if sug else "",
        "clean_spelling": c, **{f"candidate_{j}_id": (ids[j - 1] if len(ids) >= j else "") for j in (1, 2, 3)},
    })
df = pd.DataFrame(rows)
df["has_cand"] = df.candidate_1 != ""
df = df.sort_values(["status", "has_cand", "user_count", "raw_spelling"], ascending=[True, False, False, True]).drop(columns="has_cand")
df.to_csv(f"{W}/rules/review_sheet_v2_data.csv", index=False)

wb = Workbook(); ws = wb.active; ws.title = "review"
cols = list(df.columns); ws.append(cols)
for r in df.itertuples(index=False): ws.append(list(r))
for row in ws.iter_rows():
    for cell in row:
        cell.font = Font(name="Arial", size=10); cell.alignment = Alignment(vertical="top", wrap_text=cell.column_letter in "EFGHI")
for cell in ws[1]:
    cell.font = Font(name="Arial", size=10, bold=True); cell.fill = PatternFill("solid", fgColor="DDDDDD")
dec = cols.index("reviewer_decision") + 1
for r in range(2, ws.max_row + 1):
    ws.cell(r, dec).fill = PatternFill("solid", fgColor="FFE699" if ws.cell(r, 4).value == "SUGGESTED" else "FFF2CC")
widths = {"raw_spelling": 38, "user_count": 8, "user_countries": 12, "status": 12, "result_if_left": 34, "candidate_1": 40, "candidate_2": 32,
          "candidate_3": 32, "research": 40, "rule": 26, "reviewer_decision": 16}
for i, c in enumerate(cols, 1):
    L = ws.cell(1, i).column_letter
    if c in widths: ws.column_dimensions[L].width = widths[c]
    else: ws.column_dimensions[L].hidden = True
ws.freeze_panes = "B2"; ws.auto_filter.ref = f"A1:{ws.cell(1, dec).column_letter}{ws.max_row}"
L = ws.cell(1, dec).column_letter
dv = DataValidation(type="custom", formula1=f'OR({L}2="",{L}2="1",{L}2="2",{L}2="3",{L}2=1,{L}2=2,{L}2=3,UPPER({L}2)="NONE",UPPER({L}2)="SKIP",LEFT(UPPER({L}2),6)="OTHER:")',
                    showErrorMessage=True, error="Type 1, 2, 3, NONE, SKIP or OTHER: note")
ws.add_data_validation(dv); dv.add(f"{L}2:{L}{ws.max_row}")
g = wb.create_sheet("how to fill in", 0)
for r in [["Review sheet v2"], [],
          ["SUGGESTED rows", "The rules found one likely ROR match (word coverage P3 or close spelling P4). It is pre-filled as 1 = candidate_1. Leave it if right; change it if wrong."],
          ["uncoded rows", "No ID yet. result_if_left shows what the mapping keeps if you do nothing (name / type, no ID)."],
          ["1, 2, 3", "the right institution is that candidate"], ["NONE", "keep it uncoded"], ["SKIP", "not sure"],
          ["OTHER: note", "a note or instruction for Claude, as before"], [],
          ["Order", "SUGGESTED first, then uncoded rows with candidates, then uncoded rows without candidates; most learners first within each."],
          ["Hidden columns", "clean spelling and candidate IDs used when your decisions are applied in code."]]:
    g.append(r)
for row in g.iter_rows():
    for cell in row: cell.font = Font(name="Arial", size=10); cell.alignment = Alignment(wrap_text=True, vertical="top")
g["A1"].font = Font(name="Arial", size=13, bold=True); g.column_dimensions["A"].width = 18; g.column_dimensions["B"].width = 100
wb.active = 1; wb.save(OUT)
print(df.status.value_counts().to_dict(), "| uncoded with candidates:", int(((df.status == "uncoded") & (df.candidate_1 != "")).sum()),
      "| learners:", int(df.user_count.sum()))
