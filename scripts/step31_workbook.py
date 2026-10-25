"""Step 31: the delivered workbook.
Usage: step31_workbook.py FINAL_MAPPING_CSV LEDGER_CSV LOCAL_REGISTER_CSV OUT_XLSX TITLE"""
import re, sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
M, LEDGER, REG, OUT, TITLE = sys.argv[1:6]
m = pd.read_csv(M, keep_default_na=False, dtype=str)
m["learners"] = m.learners.astype(int)
# research log: every recorded decision (ledger.csv) - web searches, reviewer, client and human-review decisions
led = pd.read_csv(LEDGER, keep_default_na=False, dtype=str)
log = led.rename(columns={"raw_institution": "user_entered_name", "clean": "cleaned_spelling", "target": "decision",
                          "org_country": "organisation_country"})[
    ["id", "date", "batch", "user_entered_name", "country", "cleaned_spelling", "decision", "ror_id", "name", "org_type",
     "organisation_country", "source", "note", "rationale_type", "extra"]].rename(columns={"extra": "remark"})
reg = pd.read_csv(REG, keep_default_na=False, dtype=str)
coded = m[m.institution_id != ""]
# organisations: one row per ROR ID or LOCAL ID; the name is the coded name without a teaching-hospital/campus suffix
orgs = coded.groupby(["institution_id", "id_kind"]).agg(
    coded_name=("canonical_name", lambda s: common.shortest(s)),
    other_coded_names=("canonical_name", lambda s: " | ".join(sorted(set(s), key=lambda x: (len(x), x))[1:])),
    org_type=("org_type", lambda s: sorted(set(s) - {"TEACHING_HOSPITAL"})[0] if set(s) - {"TEACHING_HOSPITAL"} else "TEACHING_HOSPITAL"),
    learners=("learners", "sum"), user_entered_names=("raw_institution", "size"),
    learner_countries=("country", lambda s: ", ".join(sorted(set(s) - {""}))),
    ror_parent_ids=("ror_parent_ids", "first")).reset_index()
orgs = orgs.rename(columns={"institution_id": "ROR ID or LOCAL ID", "id_kind": "kind"}).sort_values("learners", ascending=False)
# LOCAL IDs in use: name from the mapping, country and source from the register (local_ids.csv)
loc = coded[coded.id_kind == "LOCAL"].groupby("institution_id").canonical_name.agg(lambda s: common.shortest(s))
regi = reg.set_index("local_id")
local = pd.DataFrame({"local_id": loc.index, "name": loc.values,
                      "country": [regi.country.get(i, "") for i in loc.index],
                      "source": [re.sub(r"\s*\(?1[4-7] Oct\)?:?\s*", " ", regi.source.get(i, "")).strip() for i in loc.index]})
# retired LOCAL IDs: straight from the register's status / replaced_by / reason columns
ret = reg[reg.status == "retired"].rename(columns={"replaced_by": "replaced by"})[["local_id", "replaced by", "reason"]]

F = lambda **k: Font(name="Arial", size=10, **k)
HEAD = PatternFill("solid", fgColor="DDDDDD")
wb = Workbook(); ws = wb.active; ws.title = "read me"
N = len(m) + 1
col = {c: chr(65 + i) for i, c in enumerate(m.columns)}
rng = lambda c: f"mapping!${col[c]}$2:${col[c]}${N}"
ws.append([TITLE]); ws.append([])
ws.append(["Outcome", "User-entered names (rows)", "Learners"])
def cnt(cond): return f"=COUNTIFS({cond})", f"=SUMIFS({rng('learners')},{cond})"
lines = [
    ("Coded with a ROR ID", f'{rng("id_kind")},"ROR"'),
    ("Coded with a LOCAL ID", f'{rng("id_kind")},"LOCAL"'),
    ("No organisation: NOT_APPLICABLE", f'{rng("org_type")},"NOT_APPLICABLE"'),
    ("Organisation not named: NOT_SPECIFIED", f'{rng("org_type")},"NOT_SPECIFIED"'),
    ("Type only, no organisation named (rule TYPE)", f'{rng("rule")},"TYPE"'),
    ("Uncoded: not found, ambiguous, or in ROR only abroad", f'{rng("status")},"not identified"'),
]
for label, cond in lines:
    a, b = cnt(cond); ws.append([label, a, b])
ws.append(["Total", "=SUM(B4:B9)", "=SUM(C4:C9)"]); ws.append([])
ws.append(["Columns of the 'mapping' sheet", ""])
COLS = [
    ("raw_institution", "User-entered name: the answer exactly as the learner typed it. Read by the pipeline."),
    ("country", "Learner's country (ISO 2-letter code) as given by the learner; empty if not given. Read by the pipeline."),
    ("learners", "Number of learners who typed this user-entered name in this country."),
    ("canonical_name", "Coded name. With a ROR ID: the ROR name, or '<ROR name> Teaching Hospital' / '<ROR name> – <campus>' for a teaching hospital or a campus in another town. With a LOCAL ID: the organisation's own name. Uncoded: the tidied user-entered name. Empty for NOT_APPLICABLE, NOT_SPECIFIED and type-only rows. Read by the pipeline."),
    ("institution_id", "ROR ID or LOCAL ID (LOCAL-nnnn). Empty if the row has no organisation or is uncoded. Read by the pipeline."),
    ("id_kind", "ROR, LOCAL, or empty."),
    ("ror_url", "https://ror.org/<ROR ID> for ROR IDs."),
    ("ror_parent_ids", "Every ROR parent of the ROR record, followed upwards: each chain from the nearest parent to the top, IDs separated by '/'; a record with two or more parents has one chain per parent, separated by '|'. Empty for LOCAL IDs, rows without an ID, and ROR records that ROR lists without a parent (most universities are top-level records, so the column is mostly empty). Used by the pipeline to set the NORHED flag. Read by the pipeline."),
    ("org_type", "Kind of organisation; see the org_type list below. Read by the pipeline."),
    ("status", "Exactly two values. coding complete = the row is decided (coded with a ROR or LOCAL ID, or NOT_APPLICABLE / NOT_SPECIFIED / type only). not identified = an organisation is named but could not be identified safely; no ID. (The pipeline uses 'uncoded' for answers not yet in the mapping.) Read by the pipeline."),
    ("rule", "Code of the rule that decided the row; see the rule list below and section 3 of the rulebook."),
    ("rule_description", "The rule code in words."),
    ("evidence", "What the decision rests on for this row: the match found, the web source, or the reason it stays uncoded."),
]
for a, b in COLS: ws.append([a, b])
ws.append([]); ws.append(["org_type", ""])
TYPES = [
    ("EDUCATION", "University, college, polytechnic, school or other teaching institution."),
    ("TEACHING_HOSPITAL", "Teaching hospital of a university or medical college."),
    ("HOSPITAL", "Hospital, clinic or health centre that is not a teaching hospital."),
    ("RESEARCH", "Research institute or centre that is not part of a university."),
    ("GOVERNMENT", "Ministry, government agency, regulator, local government, intergovernmental body (UN agencies, WHO)."),
    ("COMPANY_OR_NGO", "Company, NGO, foundation, association, church or other non-governmental organisation."),
    ("NOT_APPLICABLE", "The person has no organisation (none, self-employed, unemployed, retired …)."),
    ("NOT_SPECIFIED", "The person has an organisation, but the answer does not name it ('University', 'student', a place, a person's name …)."),
    ("(empty)", "Uncoded row whose name does not show what kind of organisation it is."),
]
for a, b in TYPES: ws.append([a, b])
ws.append([]); ws.append(["rule", ""])
for code, desc in m.drop_duplicates("rule").set_index("rule").rule_description.sort_index().items(): ws.append([code, desc])
ws.append([]); ws.append(["Other sheets", ""])
for a, b in [("organisations", "One row per ROR ID or LOCAL ID: coded name, other coded names on the same ID (teaching hospital, campus), org_type, learners, number of user-entered names, learners' countries, ROR parent IDs."),
             ("local IDs", "Every LOCAL ID in use: name, organisation's country, source that confirms the organisation exists."),
             ("retired local IDs", "LOCAL IDs no longer used, what replaced them and why. Their numbers are never reused."),
             ("research log", "Every decision taken by hand, from ledger.csv: web searches (with source), reviewer, client and human-review decisions. One row per decision: date, batch (the pass it was taken in), the user-entered name and country (or the cleaned spelling for 14-15 Oct research), the decision, and what it rests on (rationale_type: source, rule, client decision, reviewer decision, searched not found, reason given, none recorded).")]:
    ws.append([a, b])
ws["A1"].font = Font(name="Arial", size=13, bold=True)
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.font = F(bold=c.column == 1 and (c.value in ("Outcome", "Total", "org_type", "rule", "Other sheets", "Columns of the 'mapping' sheet")))
        c.alignment = Alignment(wrap_text=True, vertical="top")
for r in range(4, 11):
    for c in "BC": ws[f"{c}{r}"].number_format = "#,##0"
ws.column_dimensions["A"].width = 48; ws.column_dimensions["B"].width = 110; ws.column_dimensions["C"].width = 12

def sheet(name, df, widths):
    s = wb.create_sheet(name); s.append(list(df.columns))
    for r in df.itertuples(index=False): s.append(list(r))
    for c in s[1]: c.font = F(bold=True); c.fill = HEAD
    for i, w in enumerate(widths): s.column_dimensions[chr(65 + i)].width = w
    s.freeze_panes = "A2"; s.auto_filter.ref = s.dimensions
sheet("mapping", m, [45, 8, 9, 50, 14, 8, 30, 24, 18, 9, 15, 50, 60])
sheet("organisations", orgs, [16, 8, 50, 50, 18, 9, 10, 25, 24])
sheet("local IDs", local, [12, 55, 8, 80])
sheet("retired local IDs", ret, [12, 22, 50])
sheet("research log", log, [8, 11, 22, 40, 8, 30, 14, 12, 40, 16, 8, 40, 60, 18, 30])
# rulebook 8.8: no sheet may hold personal data (step 0 patterns); the run stops before the workbook is saved
import json
_PD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json"), encoding="utf-8"))["personal_data"]
_hits = sum((common.personal_data_in_table(df, _PD, nm) for nm, df in
             (("mapping", m), ("organisations", orgs), ("local IDs", local), ("retired local IDs", ret), ("research log", log))), [])
assert not _hits, f"personal data in the workbook (rulebook 8.8): {_hits[:20]}"
wb.save(OUT)
print("saved", OUT, "| rows", len(m), "| organisations", len(orgs), "| local IDs", len(local), "| retired", len(ret))
