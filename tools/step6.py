import sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
sys.path.insert(0, sys.argv[3])
from fz import score

W, ROR_DIR, _, OUT = sys.argv[1:5]
sp = pd.read_csv(f"{W}/spellings.csv", keep_default_na=False)
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
nh = pd.read_csv(f"{W}/norhed.csv", dtype=str, keep_default_na=False)
norhed_ids = set(nh.institution_id)
local_norhed = nh[nh.institution_id.str.startswith("LOCAL")]

r2 = pd.read_csv(f"{W}/review_flags_step2.csv", keep_default_na=False).assign(multi="")
r3 = pd.read_csv(f"{W}/review_flags_step3.csv", keep_default_na=False)
flags = pd.concat([r2, r3])[["clean", "reason", "candidate_ids", "multi"]].drop_duplicates("clean")
m2 = pd.read_csv(f"{W}/matched_step2.csv", keep_default_na=False)
partial = m2[m2.country != ""].groupby("clean").country.apply(lambda s: ",".join(s)).to_dict()
un = set(pd.read_csv(f"{W}/unmatched_after4.csv", keep_default_na=False).clean)
cand = pd.read_csv(f"{W}/candidates_step5.csv", keep_default_na=False).set_index("clean")
web = pd.read_csv(f"{W}/web_suggestions.csv", keep_default_na=False).set_index("clean")

def lab(i):
    if i.startswith("LOCAL"):
        r = nh[nh.institution_id == i].iloc[0]
        return f"{r.institution_name} (—, {r.country}) [NORHED, not in ROR]"
    t = f"{o.at[i,'display_name']} ({o.at[i,'city']}, {o.at[i,'country']})"
    return t + (" [NORHED]" if i in norhed_ids else "")

rows = []
for c in sorted((un | set(flags.clean)) - {""}):
    s = sp[sp.clean == c].iloc[0]
    ids, notes = [], []
    if c in set(flags.clean):
        f = flags[flags.clean == c].iloc[0]
        fl = [i for i in f.candidate_ids.split(";") if i]
        if len(fl) > 3:  # e.g. 'ministry of health': keep only records in the users' countries
            done_cc = set(partial.get(c, "").split(","))
            fl = [i for i in fl if o.at[i, "country_code"] in set(s.user_countries.split(";")) - done_cc]
        ids += fl
        notes.append(f.reason.split(";")[0])
        if f.multi == "yes":
            notes.append("multi=yes")
    if c in partial:
        rest = [x for x in s.user_countries.split(";") if x and x not in partial[c].split(",")]
        notes.append(f"decide only for users in {','.join(rest)}")
    if c in cand.index:
        for j in (1, 2, 3):
            i = cand.at[c, f"c{j}_id"] if f"c{j}_id" in cand.columns else ""
            if i and i not in ids:
                ids.append(i)
    # NORHED partners not in ROR can only be found here
    for _, n in local_norhed.iterrows():
        if score(c, n.institution_name) >= 85 and n.institution_id not in ids:
            ids.insert(0, n.institution_id)
    ids = ids[:3]
    nor = [lab(i) for i in ids if i in norhed_ids]
    w = web.loc[c] if c in web.index else None
    rows.append({
        "raw_spelling": s.example_raw_spelling, "user_count": int(s.user_count), "user_countries": s.user_countries,
        "previous_correction": "",
        **{f"candidate_{j}": (lab(ids[j - 1]) if len(ids) >= j else "") for j in (1, 2, 3)},
        "web_suggestion": w.web_suggestion if w is not None else "",
        "norhed_candidate": "; ".join(nor), "notes": "; ".join(notes), "reviewer_decision": "",
        # hidden helper columns used in step 7
        "clean_spelling": c, **{f"candidate_{j}_id": (ids[j - 1] if len(ids) >= j else "") for j in (1, 2, 3)},
        "web_kind": w.web_kind if w is not None else "", "web_value": w.web_value if w is not None else "",
    })

df = pd.DataFrame(rows).sort_values(["user_count", "raw_spelling"], ascending=[False, True])
df.to_csv(f"{W}/review_sheet_data.csv", index=False)

wb = Workbook()
ws = wb.active
ws.title = "review"
cols = list(df.columns)
ws.append(cols)
for r in df.itertuples(index=False):
    ws.append(list(r))
base = Font(name="Arial", size=10)
for row in ws.iter_rows():
    for cell in row:
        cell.font = base
        cell.alignment = Alignment(vertical="top", wrap_text=cell.column_letter in "EFGHJ")
for cell in ws[1]:
    cell.font = Font(name="Arial", size=10, bold=True)
    cell.fill = PatternFill("solid", fgColor="DDDDDD")
dec = cols.index("reviewer_decision") + 1
yellow = PatternFill("solid", fgColor="FFF2CC")
for r in range(2, ws.max_row + 1):
    ws.cell(r, dec).fill = yellow
ws.cell(1, dec).fill = PatternFill("solid", fgColor="FFD966")
widths = {"raw_spelling": 38, "user_count": 8, "user_countries": 12, "previous_correction": 12, "candidate_1": 40, "candidate_2": 34,
          "candidate_3": 34, "web_suggestion": 60, "norhed_candidate": 22, "notes": 28, "reviewer_decision": 18}
for i, c in enumerate(cols, 1):
    L = ws.cell(1, i).column_letter
    if c in widths:
        ws.column_dimensions[L].width = widths[c]
    else:
        ws.column_dimensions[L].hidden = True
ws.freeze_panes = "B2"
ws.auto_filter.ref = f"A1:{ws.cell(1, dec).column_letter}{ws.max_row}"
dv = DataValidation(type="custom", formula1=f'OR(K2="",K2="1",K2="2",K2="3",K2=1,K2=2,K2=3,UPPER(K2)="W",UPPER(K2)="NONE",UPPER(K2)="SKIP",LEFT(UPPER(K2),6)="OTHER:")',
                    showErrorMessage=True, errorTitle="Not a valid decision", error="Type 1, 2, 3, W, NONE, SKIP or OTHER: name")
ws.add_data_validation(dv)
dv.add(f"K2:K{ws.max_row}")

g = wb.create_sheet("how to fill in", 0)
legend = [
    ["How to fill in the review sheet"],
    [],
    ["Work in the yellow column reviewer_decision on the 'review' tab. Rows with the most users are at the top."],
    ["Type one of:"],
    ["1, 2 or 3", "the right institution is candidate_1, candidate_2 or candidate_3"],
    ["W", "accept the web suggestion (read its reason and open its source link first)"],
    ["OTHER: name", "you know the right institution and it is not listed, e.g.  OTHER: University of Jos"],
    ["NONE", "not a real institution (e.g. 'self employed', 'test')"],
    ["SKIP", "not sure; leave it for someone else"],
    [],
    ["[NORHED] marks a NORHED partner. 'Cannot tell' in web_suggestion means the web search did not identify it."],
    ["previous_correction is empty: no earlier corrections file was supplied."],
    [],
    ["Example row (format only)"],
    ["raw_spelling", "leadcity university"],
    ["candidate_1", "University of Ibadan (Ibadan, Nigeria)"],
    ["web_suggestion", "ROR 043z5qa52: Lead City University (Ibadan, Nigeria) — Run-together spelling of Lead City University, Ibadan."],
    ["reviewer_decision", "W"],
]
for r in legend:
    g.append(r)
for row in g.iter_rows():
    for cell in row:
        cell.font = Font(name="Arial", size=10, bold=cell.row in (1, 14))
        cell.alignment = Alignment(wrap_text=True, vertical="top")
g["A1"].font = Font(name="Arial", size=13, bold=True)
g.column_dimensions["A"].width = 20
g.column_dimensions["B"].width = 100
wb.active = 1
wb.save(OUT)

print("rows:", len(df), "| learners:", df.user_count.sum())
print("with web suggestion:", (df.web_suggestion != "").sum(), "| with flagged reason:", (df.notes != "").sum(),
      "| no candidate at all:", ((df.candidate_1 == "") & (df.web_suggestion == "")).sum(), "| NORHED among candidates:", (df.norhed_candidate != "").sum())
print("top 300 rows cover", df.head(300).user_count.sum(), "learners")
