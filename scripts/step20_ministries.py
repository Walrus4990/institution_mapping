"""Step 20: ministries and central banks (client decision 16 Oct).
All ministries are handled like the Ministry of Health: one ID per ministry per country (national) or per
state (state/provincial), any learner count; ROR record where it exists, otherwise one LOCAL ID.
Units/services of a ministry roll up. Central banks follow the same rules.
Also: LOCAL IDs given to a Ministry of Health that has a ROR record are retired (LOCAL-0006 Cameroon, LOCAL-0008 Nigeria).
Usage: step20_ministries.py MAPPING_CSV ROR_DIR SCRIPTS_DIR OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

M, ROR, SCR, OUT = sys.argv[1:5]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")

# raw spelling, country -> ROR id or LOCAL:<name>, note
# raw spelling, country -> ROR id or LOCAL:<name>, note (ledger batch ministries_16oct; rule 6.5)
D = {(r.raw_institution, r.country): (r.target, r.note[len("rule 6.5 (ministries)"):].lstrip(": "))
     for r in common.present(common.ledger("ministries_16oct"), m, "ministries_16oct").itertuples(index=False)}
# LOCAL-0075/0076 (Zambia Fisheries and Livestock, Malawi Agriculture) were issued in v7 and retired 16 Oct: recorded in local_ids.csv
RETIRE = {r.ror_id: r.target for r in common.ledger("local_to_ror_16oct").itertuples(index=False)}   # MoH Cameroon / Nigeria have ROR records

REG = common.Register(f"{SCR}/local_ids.csv")
m["ministry_16_oct"] = ""

def set_ror(i, rid, note, name=""):
    m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{rid}"
    m.at[i, "canonical_name"] = name or o.at[rid, "display_name"]; m.at[i, "org_type"] = "GOVERNMENT"
    m.at[i, "status"] = "final"; m.at[i, "rule"] = "16 Oct ministry rule" + (f": {note}" if note else ""); m.at[i, "ministry_16_oct"] = "yes"

for (raw, cc), (t, note) in D.items():
    idx = m[(m.raw_institution == raw) & (m.country == cc)].index
    assert len(idx) == 1, (raw, cc, len(idx))
    i = idx[0]
    if t.startswith("LOCAL:"):
        name = t[6:]
        rid = REG.issue(name, cc, any_country=True,
                        source="ministry rule (16 Oct): one ID per ministry, any learner count" if "Bank" not in name else "central bank: ministry rules (16 Oct)")
        m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = "LOCAL"; m.at[i, "ror_url"] = ""
        m.at[i, "canonical_name"] = name; m.at[i, "org_type"] = "GOVERNMENT"; m.at[i, "status"] = "final"
        m.at[i, "rule"] = "16 Oct ministry rule" + (f": {note}" if note else ""); m.at[i, "ministry_16_oct"] = "yes"
    else:
        t, _, cname = t.partition("|")
        assert o.at[t, "country_code"] == cc and o.at[t, "status"] == "active", (raw, t)
        set_ror(i, t, note, cname)
        if cname:   # client: stable ROR ID, the ministry's current name for every row of that ID
            m.loc[m.institution_id == t, "canonical_name"] = cname

for old, rid in RETIRE.items():
    for i in m[m.institution_id == old].index:
        set_ror(i, rid, f"{old} retired: ROR record exists")
    REG.retire(old, rid, "organisation is in ROR")

# not ministries: church "ministries" are not government
for i in m[m.raw_institution.str.contains(r"\bInternational Ministries\b", case=False)].index:
    m.at[i, "org_type"] = "COMPANY_OR_NGO"
common.add_place_suffix(m, o)   # rulebook 8.1: a name shared by two IDs gets (City, Country) / (Country)
REG.save(OUT.replace(".csv", "_new_local_ids.csv"))
m.to_csv(OUT, index=False)
x = m[m.ministry_16_oct == "yes"]
print("rows", len(x), "| learners", x.learners.sum(), "| ROR", (x.id_kind == "ROR").sum(), "| LOCAL", (x.id_kind == "LOCAL").sum(), "| new local IDs", len(REG.new))
