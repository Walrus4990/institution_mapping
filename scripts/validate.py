"""Compare rule-engine output with the reviewer's expected outcomes."""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

W, ROR_DIR = sys.argv[1:3]
e = pd.read_csv(f"{W}/rules/decisions_expected.csv", keep_default_na=False)
g = pd.read_csv(f"{W}/rules/validation_engine.csv", keep_default_na=False)
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
x = e.merge(g, on=["clean", "country"], how="left").astype({"pending": str})
# P3/P4 suggestions count as the rule's answer here (the reviewer confirms them); overrides as in settings
import json
ov = common.overrides()
for j, r in x.iterrows():
    if r.suggestion_id: x.at[j, "id_kind"], x.at[j, "institution_id"] = "ROR", r.suggestion_id
    k = f"{r.clean}|{r.country}"
    if k in ov: x.at[j, "id_kind"], x.at[j, "institution_id"], x.at[j, "pending"] = ("ROR" if ov[k] else ""), ov[k], "False"

def status(r):
    pend = str(r.pending) == "True"
    if r.exp_kind == "MOH":
        id_ok = r.rule.startswith("R5 MoH")
    elif r.exp_kind == "?":
        id_ok = True
    elif r.exp_kind == "ROR":
        id_ok = r.id_kind == "ROR" and r.institution_id == r.exp_id
    elif r.exp_kind == "LOCAL":
        id_ok = r.id_kind == "LOCAL"
        if not id_ok and pend: return "PENDING_RESEARCH"
    else:
        id_ok = r.id_kind == ""
    type_ok = r.exp_type == "?" or r.exp_type == r.org_type
    if id_ok and type_ok: return "MATCH"
    return "MISMATCH_ID" if not id_ok else "MISMATCH_TYPE"

x["status"] = x.apply(status, axis=1)
lab = lambda i: f"{o.at[i,'display_name']} ({o.at[i,'country_code']})" if i in o.index else i
x["expected"] = x.apply(lambda r: (lab(r.exp_id) if r.exp_kind == "ROR" else {"": "no ID", "?": "any", "LOCAL": "local ID", "MOH": "MoH rule"}[r.exp_kind]) + f" / {r.exp_type}", axis=1)
x["engine"] = x.apply(lambda r: (lab(r.institution_id) if r.id_kind == "ROR" else (r.institution_id or "no ID")) + f" / {r.org_type or '-'}", axis=1)
x.to_csv(f"{W}/rules/validation_result.csv", index=False)
print(x.status.value_counts().to_dict())
print(x.groupby("status").clean.nunique().to_dict(), "(spellings)")
for st in ["MISMATCH_ID", "MISMATCH_TYPE", "PENDING_RESEARCH"]:
    print(f"\n== {st}")
    for _, r in x[x.status == st].iterrows():
        print(f"  {r.clean[:55]} [{r.country}] dec={r.decision[:25]!r} | expected: {r.expected} | engine: {r.engine} | rule: {r.rule}")
