"""Step 12: deliverable workbook after the typo pass (step 11).
Usage: step12_workbook.py MAPPING_AFTER_CSV OLD_WORKBOOK_XLSX OUT_XLSX"""
import sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

NEW, OLD, OUT = sys.argv[1:4]
m = pd.read_csv(NEW, keep_default_na=False)
m["learners"] = m.learners.astype(int)
m["changed_15_oct"] = m.pop("typo_pass")
if "client_check" not in m:
    m["client_check"] = ""
m["client_check_16_oct"] = m.pop("client_check")
cols = ["raw_institution", "country", "learners", "canonical_name", "institution_id", "id_kind", "org_type",
        "status", "rule", "ror_url", "norhed_partner", "suggestion", "changed_15_oct", "client_check_16_oct"]
m = m[cols]
m["norhed_partner"] = m.norhed_partner.astype(str).str.lower().map({"true": "yes"}).fillna("")
old = pd.read_excel(OLD, sheet_name=None, keep_default_na=False)
# optional additions: new local IDs and research rows (argv 4, 5)
if len(sys.argv) > 4:
    old["local IDs"] = pd.concat([old["local IDs"], pd.read_csv(sys.argv[4], keep_default_na=False)], ignore_index=True)
    old["local IDs"] = old["local IDs"].drop_duplicates(old["local IDs"].columns[0], keep="last")  # later list wins (renames)
old["local IDs"] = old["local IDs"][old["local IDs"].local_id.isin(set(m.institution_id))]   # retired IDs drop out
if len(sys.argv) > 5:
    old["research log"] = pd.concat([old["research log"], pd.read_csv(sys.argv[5], keep_default_na=False)], ignore_index=True)

coded = m[(m.status == "final") & (m.institution_id != "")]
inst = coded.groupby(["institution_id", "id_kind"]).agg(
    canonical_name=("canonical_name", lambda s: common.shortest(s)),
    org_type=("org_type", lambda s: s.value_counts().index[0]),
    learners=("learners", "sum"), spellings=("raw_institution", "nunique"),
    user_countries=("country", lambda s: ";".join(sorted(set(s) - {""}))),
    norhed_partner=("norhed_partner", "max")).reset_index().sort_values("learners", ascending=False)

conf = m[m.status == "suggested"].sort_values("learners", ascending=False).copy()
conf.insert(0, "decision", "")

F = lambda **k: Font(name="Arial", size=10, **k)
HEAD = PatternFill("solid", fgColor="DDDDDD")
FILL = PatternFill("solid", fgColor="FFF2CC")
wb = Workbook()
ws = wb.active
ws.title = "read me"
N = len(m) + 1
rng = lambda c: f"mapping!${c}$2:${c}${N}"
ws.append(["Institution mapping – v19, ISPOR local IDs combined (17 Oct 2026)"])
ws.append([])
ws.append(["", "Spellings", "Learners"])
lines = [
    ("Coded: canonical name + ID (ROR or LOCAL)", f'=COUNTIFS({rng("H")},"final",{rng("E")},"<>")', f'=SUMIFS({rng("C")},{rng("H")},"final",{rng("E")},"<>")'),
    ("   of which with a ROR ID", f'=COUNTIFS({rng("H")},"final",{rng("F")},"ROR")', f'=SUMIFS({rng("C")},{rng("H")},"final",{rng("F")},"ROR")'),
    ("   of which added by the 15 Oct typo pass", f'=COUNTIFS({rng("M")},"yes")', f'=SUMIFS({rng("C")},{rng("M")},"yes")'),
    ("   of which settled by the 16 Oct client check", f'=COUNTIFS({rng("N")},"yes",{rng("E")},"<>")', f'=SUMIFS({rng("C")},{rng("N")},"yes",{rng("E")},"<>")'),
    ("No organisation / type only (NOT_APPLICABLE, NOT_SPECIFIED, generic)", f'=COUNTIFS({rng("H")},"final",{rng("E")},"")', f'=SUMIFS({rng("C")},{rng("H")},"final",{rng("E")},"")'),
    ("To confirm (see 'to confirm' sheet)", f'=COUNTIFS({rng("H")},"suggested")', f'=SUMIFS({rng("C")},{rng("H")},"suggested")'),
    ("Uncoded: name tidied, no ID", f'=COUNTIFS({rng("H")},"uncoded")', f'=SUMIFS({rng("C")},{rng("H")},"uncoded")'),
    ("Total", "=SUM(B4,B8:B10)", "=SUM(C4,C8:C10)"),
]
for l in lines:
    ws.append(list(l))
ws.append([])
notes = [
    ("Sheets", ""),
    ("mapping", "One row per raw spelling and country: canonical_name, institution_id (ROR or LOCAL-xxxx), org_type, status, and the rule that decided it (see rulebook in the project). changed_15_oct = yes for rows the typo pass coded; client_check_16_oct = yes for rows settled by the client check."),
    ("to confirm", "Pre-filled suggestions the rules could not confirm on their own. Type Y (accept), N (leave uncoded) or another ROR ID in the yellow column."),
    ("institutions", "One row per ID used, with learners and number of spellings."),
    ("local IDs / research log", "Unchanged from the 14 Oct run."),
    ("Uncoded rows", "Almost all are single-learner organisations not in ROR (NGOs, companies, small hospitals, schools). They keep a tidied name and org_type."),
]
for a, b in notes:
    ws.append([a, b])
ws["A1"].font = Font(name="Arial", size=13, bold=True)
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.font = F(bold=(c.row in (3, 11, 13))); c.alignment = Alignment(wrap_text=True, vertical="top")
for c in ("B", "C"):
    for r in range(4, 12):
        ws[f"{c}{r}"].number_format = "#,##0"
ws.column_dimensions["A"].width = 62; ws.column_dimensions["B"].width = 14; ws.column_dimensions["C"].width = 14

def sheet(name, df, widths=55, fill_col=None):
    s = wb.create_sheet(name)
    s.append(list(df.columns))
    for row in df.itertuples(index=False):
        s.append([bool(v) if isinstance(v, (bool,)) else v for v in row])
    for c in s[1]:
        c.font = F(bold=True); c.fill = HEAD
    for row in s.iter_rows(min_row=2):
        for c in row:
            c.font = F()
    if fill_col:
        for row in s.iter_rows(min_row=2, min_col=fill_col, max_col=fill_col):
            for c in row:
                c.fill = FILL
    s.freeze_panes = "B2"; s.auto_filter.ref = s.dimensions
    for col in s.columns:
        w = max(len(str(c.value or "")) for c in list(col)[:300])
        s.column_dimensions[col[0].column_letter].width = min(max(9, w + 2), widths)
    return s

sheet("mapping", m)
c = None if conf.empty else sheet("to confirm", conf[["decision", "raw_institution", "country", "learners", "suggestion", "rule"]], fill_col=1)
dv = DataValidation(type="list", formula1='"Y,N"', allow_blank=True, showErrorMessage=False)
if c is not None:
    c.add_data_validation(dv); dv.add(f"A2:A{c.max_row}")
sheet("institutions", inst)
for nm in ("local IDs", "research log"):
    if nm in old:
        sheet(nm, old[nm])
wb.save(OUT)
print("saved", OUT, "| to confirm", len(conf), "| institutions", len(inst))
