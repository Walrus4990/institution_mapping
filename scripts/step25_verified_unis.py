"""Step 25 (client, 16 Oct): a university or college whose existence is confirmed by a website found in the
search gets a local ID even with one learner (rule 7 otherwise needs 2+ learners). Applies to the NAME rows of the
client review and the web search with org_type EDUCATION. Secondary schools are not universities or colleges.
Spellings with the same verified name in the same country share one ID.
Usage: step25_verified_unis.py MAPPING_CSV SCRIPTS_DIR OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
M, SCR, OUT = sys.argv[1:4]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
dec = pd.concat([common.ledger(b) for b in ("client_unis_16oct", "search_16oct")])
dec = dec[(dec.target == "NAME") & (dec.org_type == "EDUCATION")]
SCHOOLS = set(common.ledger("not_a_university_16oct").raw_institution)     # secondary schools (ledger)
dec = dec[~dec.raw_institution.isin(SCHOOLS)]
# earlier research log (14 Oct): website found, not in ROR, still uncoded
dec = pd.concat([dec, common.ledger("verified_unis_extra_16oct")])
# client, 16 Oct: websites she found for entries the search had left open (new IDs come after the earlier ones)
dec = pd.concat([dec, common.ledger("client_urls_16oct")])
dec = common.present(dec, m, "verified universities 16 Oct")
REG = common.Register(f"{SCR}/local_ids.csv")
m["verified_uni_16_oct"] = ""
for _, r in dec.iterrows():
    idx = m[(m.raw_institution == r.raw_institution) & (m.country == r.country)].index
    assert len(idx) == 1, (r.raw_institution, r.country)
    i = idx[0]
    # v23: with more learners an earlier rule may already have given the same LOCAL ID (rule engine, 2+ learners)
    if m.at[i, "status"] != "uncoded" and m.at[i, "institution_id"] and m.at[i, "institution_id"] == REG.find(r["name"], r.country):
        continue
    assert m.at[i, "status"] == "uncoded" and m.at[i, "institution_id"] == "", r.raw_institution
    name = r["name"]
    src = r.note.replace("client: ", "").replace("; not in ROR", "")
    lid = REG.issue(name, r.country, source=f"website found (16 Oct): {src}; 1 learner, ID because existence is confirmed")
    m.at[i, "institution_id"] = lid; m.at[i, "id_kind"] = "LOCAL"; m.at[i, "ror_url"] = ""
    m.at[i, "canonical_name"] = name; m.at[i, "status"] = "final"
    m.at[i, "rule"] = m.at[i, "rule"] + " -> local ID: university/college confirmed by its website (client, 16 Oct)"
    m.at[i, "verified_uni_16_oct"] = "yes"
# IDs issued here and then found in ROR under an older name: the number stays reserved (never reused), the rows go to ROR
RETIRE = {r.ror_id: (r.target, r["name"], r.note) for _, r in common.ledger("local_to_ror_16oct_b").iterrows()}
for name, (rid, rname, why) in RETIRE.items():
    lid = REG.find(name, any_country=True)
    for i in m[m.institution_id == lid].index:
        m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{rid}"
        m.at[i, "canonical_name"] = rname; m.at[i, "rule"] = f"16 Oct web search: {why}"; m.at[i, "verified_uni_16_oct"] = ""
    REG.retire(lid, rid, "organisation is in ROR")
    REG.new = [x for x in REG.new if x["local_id"] != lid]
REG.save(OUT.replace(".csv", "_new_local_ids.csv"))
m.to_csv(OUT, index=False)
x = m[m.verified_uni_16_oct == "yes"]
print("rows", len(x), "| learners", x.learners.sum(), "| new local IDs", len(REG.new), [d["local_id"] for d in REG.new][:1], [d["local_id"] for d in REG.new][-1:])
