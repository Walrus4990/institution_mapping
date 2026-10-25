"""Step 27 (client, 16 Oct): NGO/company exception made consistent, and "if we know an organisation exists it gets an ID".
1. Acronyms / short names are never coded abroad by the NGO-company exception. Ones checked by hand stay (INASP, ARROW).
2. Country branches of a network roll up to the network's ROR record ("Baylor ... Foundation Lesotho"), unless ROR has a
   record for that branch. Shared network names (AIMS: 6 records) follow the shared-name rule.
3. Any organisation whose existence is confirmed (website or reliable page) gets an ID: ROR if it has one, otherwise a
   local ID, at any learner count and of any type (school, hospital, NGO, company, government body).
Usage: step27_known_orgs.py MAPPING_CSV ROR_DIR SCRIPTS_DIR OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
M, ROR, SCR, OUT = sys.argv[1:5]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
m["known_org_16_oct"] = ""

def row(raw, cc):
    idx = m[(m.raw_institution == raw) & (m.country == cc)].index
    assert len(idx) == 1, (raw, cc, len(idx))
    return idx[0]

def uncode(i, why):
    m.at[i, "institution_id"] = ""; m.at[i, "id_kind"] = ""; m.at[i, "ror_url"] = ""; m.at[i, "status"] = "uncoded"
    raw = m.at[i, "raw_institution"].strip(); m.at[i, "canonical_name"] = raw.upper() if len(raw.split()) == 1 and raw.islower() else raw   # rule 6a: acronym capitals
    m.at[i, "rule"] = "16 Oct NGO rule: " + why; m.at[i, "known_org_16_oct"] = "yes"

def code(i, rid, why, kind="ROR", name=""):
    m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = kind
    m.at[i, "ror_url"] = f"https://ror.org/{rid}" if kind == "ROR" else ""
    m.at[i, "canonical_name"] = name or o.at[rid, "display_name"]; m.at[i, "status"] = "final"
    m.at[i, "rule"] = "16 Oct NGO rule: " + why; m.at[i, "known_org_16_oct"] = "yes"

# 1-2. case decisions (ledger batch known_orgs_16oct): acronyms / common names coded abroad without a check -> uncoded;
#      a government acronym = the learner's own country's body; INASP associate and Baylor country branches roll up
_k = common.ledger("known_orgs_16oct")
_in = set(zip(m.raw_institution, m.country))   # v24: decisions for answers not in this input are skipped (KEEP rows name several answers)
_k = _k[[t == "KEEP" or (a, b) in _in for t, a, b in zip(_k.target, _k.raw_institution, _k.country)]]
for _, d in _k.iterrows():
    if d.target == "UNC":
        uncode(row(d.raw_institution, d.country), d.note)
    elif d.target == "KEEP":   # checked by hand: stays as coded
        names = {n.upper() for n in d.raw_institution.split("|")}
        for i in m[m.raw_institution.str.upper().isin(names)].index:
            m.at[i, "rule"] += " | 16 Oct: " + d.note
    else:
        i = row(d.raw_institution, d.country)
        kind = "LOCAL" if d.target.startswith("LOCAL-") else "ROR"
        code(i, d.target, d.note, kind, d["name"])
        if d.org_type:
            m.at[i, "org_type"] = d.org_type
# 3. confirmed organisations still without an ID -> local ID (any type, any learner count)
REG = common.Register(f"{SCR}/local_ids.csv")
known = m[(m.institution_id == "") & (m.status == "uncoded")
          & m.rule.str.contains(r"(?<!not )verified|R5 not in ROR", regex=True)]
src = pd.read_excel(sys.argv[5], sheet_name="research log", keep_default_na=False) if len(sys.argv) > 5 else None
for i, r in known.iterrows():
    name = r.canonical_name
    s = r.rule
    if src is not None and "R5" in r.rule:
        h = src[src.name.str.lower() == name.lower()]
        s = h.source.iloc[0] if len(h) else s
    s = {"Adjoafua Community Senior High School": "https://ghanahighschools.com/ghs_schools/adjoafua-comm-senior-high/ (Western North)"}.get(name, s) or s
    lid = REG.issue(name, r.country, source=f"existence confirmed (16 Oct): {s}")
    code(i, lid, "existence confirmed -> local ID at any learner count (client)", "LOCAL", name)
    m.at[i, "rule"] = r.rule + " -> local ID: organisation confirmed to exist (client, 16 Oct)"
REG.save(OUT.replace(".csv", "_new_local_ids.csv"))
m.to_csv(OUT, index=False)
x = m[m.known_org_16_oct == "yes"]
print("rows", len(x), "| new local IDs", [(d["local_id"], d["name"]) for d in REG.new])
