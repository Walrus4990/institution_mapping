"""Coverage and change report for a full run. Usage: python3 -I tools/report_coverage.py OUT_DIR V22_REFERENCE.xlsx"""
import sys, pandas as pd
OUT, REF = sys.argv[1:3]
m = pd.read_csv(f"{OUT}/mapping_final.csv", dtype=str, keep_default_na=False); m["n"] = m.learners.astype(int)
T = m.n.sum()
def cat(r):
    if r.id_kind == "ROR": return "ROR"
    if r.id_kind == "LOCAL": return "LOCAL"
    if r.status != "not identified" and r.org_type in ("NOT_APPLICABLE", "NOT_SPECIFIED"): return "NA/NS"
    if r.status != "not identified": return "TYPE"
    return "uncoded"
m["cat"] = m.apply(cat, axis=1)
s = m.groupby("cat").n.sum()
print("learners", T, "rows", len(m)); print((s / T * 100).round(1).to_string())
named = T - s.get("NA/NS", 0)
coded = s.get("ROR", 0) + s.get("LOCAL", 0)
print(f"coded (ROR+LOCAL+NA/NS/TYPE): {(T - s.get('uncoded', 0)) / T * 100:.1f}% | ROR+LOCAL of learners who named something: {coded / named * 100:.1f}%")
print("uncoded by rule:", m[m.cat == "uncoded"].groupby("rule").n.sum().to_dict())
r = pd.read_excel(REF, sheet_name="mapping", dtype=str, keep_default_na=False)
r["status"] = r.status.map({"final": "coding complete", "uncoded": "not identified"})
j = r.merge(m, on=["raw_institution", "country"], suffixes=("_v22", "_v23"))
ch = j[(j.institution_id_v22 != j.institution_id_v23) | (j.status_v22 != j.status_v23)]
print("v22 rows:", len(r), "found in v23:", len(j), "changed ID or status:", len(ch))
ch[["raw_institution", "country", "learners_v23", "institution_id_v22", "canonical_name_v22", "institution_id_v23", "canonical_name_v23", "status_v22", "status_v23", "rule_v23", "evidence_v23"]].to_csv(f"{OUT}/v22_rows_changed.csv", index=False)
print(ch.rule_v23.str[:40].value_counts().head(15).to_string())
