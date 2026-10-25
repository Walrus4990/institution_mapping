"""Step 23: client review of unmatched_universities (16 Oct, rows 2-162 of v8 list). Applied LAST so the client's
choice wins over any rule: ROR id = coded to that record (also abroad); NS / NA = NOT_SPECIFIED / NOT_APPLICABLE;
NAME = verified name, no ID (not in ROR); UNC = stays uncoded (too ambiguous, shared or common name).
Usage: step23_client_unis.py MAPPING_CSV LEDGER_BATCH ROR_DIR OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

M, BATCH, ROR, OUT = sys.argv[1:5]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
d = common.present(common.ledger(BATCH), m, BATCH)   # decisions recorded in ledger.csv
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
TYPE = common.ROR_TYPE
m["client_unis_16_oct"] = ""
for _, r in d.iterrows():
    idx = m[(m.raw_institution == r.raw_institution) & (m.country == r.country)].index
    assert len(idx) == 1, (r.raw_institution, r.country, len(idx))
    i = idx[0]
    t = r.target
    if t in ("NS", "NA", "UNC", "NAME"):
        m.at[i, "institution_id"] = ""; m.at[i, "id_kind"] = ""; m.at[i, "ror_url"] = ""
        if t == "NS" or t == "NA":
            m.at[i, "canonical_name"] = ""; m.at[i, "org_type"] = "NOT_SPECIFIED" if t == "NS" else "NOT_APPLICABLE"
            m.at[i, "status"] = "final"
        else:
            if t == "NAME":
                m.at[i, "canonical_name"] = r["name"]; m.at[i, "org_type"] = r.org_type or m.at[i, "org_type"]
            m.at[i, "status"] = "uncoded"
    else:
        assert t in o.index and o.at[t, "status"] == "active", t
        m.at[i, "institution_id"] = t; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{t}"
        m.at[i, "canonical_name"] = o.at[t, "display_name"]
        m.at[i, "org_type"] = next((TYPE[x] for x in o.at[t, "types"].split(";") if x in TYPE), m.at[i, "org_type"])
        m.at[i, "status"] = "final"
    m.at[i, "rule"] = "client review 16 Oct: " + r.note.replace("client: ", "")
    m.at[i, "client_unis_16_oct"] = "yes"
m.to_csv(OUT, index=False)
x = m[m.client_unis_16_oct == "yes"]
print("rows", len(x), "| coded", (x.institution_id != "").sum(), "| NS/NA", x.org_type.isin(["NOT_SPECIFIED", "NOT_APPLICABLE"]).sum(), "| uncoded", (x.status == "uncoded").sum())
