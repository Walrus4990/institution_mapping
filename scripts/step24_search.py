"""Step 24: web search of every remaining unmatched university/college (16 Oct, client asked for a full re-check).
Keyed by raw_institution + country. target: ROR id (name optional: teaching hospital / campus in another town),
LOCAL:<name> (verified, not in ROR, 2+ learners -> new local ID), NAME (verified name, no ID), UNC (not found).
Usage: step24_search.py MAPPING_CSV LEDGER_BATCH ROR_DIR SCRIPTS_DIR OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
M, BATCH, ROR, SCR, OUT = sys.argv[1:6]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
d = common.present(common.ledger(BATCH), m, BATCH)   # decisions recorded in ledger.csv
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
TYPE = common.ROR_TYPE
REG = common.Register(f"{SCR}/local_ids.csv")
m["search_16_oct"] = ""
for _, r in d.iterrows():
    idx = m[(m.raw_institution == r.raw_institution) & (m.country == r.country)].index
    assert len(idx) == 1, (r.raw_institution, r.country, len(idx))
    i, t = idx[0], r.target
    if m.at[i, "status"] != "uncoded":      # already settled by the client review
        continue
    if t in ("UNC", "NAME"):
        if t == "NAME":
            m.at[i, "canonical_name"] = r["name"]; m.at[i, "org_type"] = r.org_type or m.at[i, "org_type"]
    elif t.startswith("LOCAL:"):
        name = t[6:]
        lid = REG.issue(name, r.country, source="web search 16 Oct: " + r.note, any_country=True)
        m.at[i, "institution_id"] = lid; m.at[i, "id_kind"] = "LOCAL"; m.at[i, "ror_url"] = ""
        m.at[i, "canonical_name"] = name; m.at[i, "org_type"] = r.org_type; m.at[i, "status"] = "final"
    else:
        assert t in o.index and o.at[t, "status"] == "active", t
        m.at[i, "institution_id"] = t; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{t}"
        m.at[i, "canonical_name"] = r["name"] or o.at[t, "display_name"]
        m.at[i, "org_type"] = r.org_type or next((TYPE[x] for x in o.at[t, "types"].split(";") if x in TYPE), m.at[i, "org_type"])
        m.at[i, "status"] = "final"
    m.at[i, "rule"] = "16 Oct web search: " + r.note
    m.at[i, "search_16_oct"] = "yes"
REG.save(OUT.replace(".csv", "_new_local_ids.csv"))
m.to_csv(OUT, index=False)
x = m[m.search_16_oct == "yes"]
print("rows", len(x), "| ROR", (x.id_kind == "ROR").sum(), "| LOCAL", (x.id_kind == "LOCAL").sum(),
      "| named, no ID", ((x.institution_id == "") & x.rule.str.contains("verified")).sum(), "| new local", REG.new)
