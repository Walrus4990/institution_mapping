"""Step 28 (client, 16 Oct): web search of every remaining unchecked entry (country + raw name), results in
ledger.csv (batch search_all_16oct): user-entered name + country, target, name, source. (Was: keyed by row number.)
target: LOCAL (confirmed, not in ROR -> local ID; same name = same ID, also across countries for a network),
ROR:<id> (in ROR, or rolls up to it), TH:<id> (teaching hospital of that university/college, rule 5),
NS (type only / not an organisation), UNC (not found or not confirmed: stays uncoded, reason recorded).
Usage: step28_search_all.py MAPPING_CSV LEDGER_BATCH ROR_DIR SCRIPTS_DIR OUT_CSV"""
import sys
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

guess_type = common.type_from_name   # rulebook 3.3 step 3
import pandas as pd
M, BATCH, ROR, SCR, OUT = sys.argv[1:6]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
d = common.present(common.ledger(BATCH), m, BATCH)
d["row"] = [str(common.row_of(m, a, b)) for a, b in zip(d.raw_institution, d.country)]
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
TYPE = common.ROR_TYPE
REG = common.Register(f"{SCR}/local_ids.csv")
assert not d.row.duplicated().any(), d[d.row.duplicated()].row.tolist()
m["search_all_16_oct"] = ""
for _, r in d.iterrows():
    i = int(r.row); t = r.target; src = r.source
    m.at[i, "search_all_16_oct"] = "yes"
    if t == "UNC":
        m.at[i, "rule"] = f"16 Oct search (country + name): {src}"; continue
    if t in ("NS", "NA"):
        m.at[i, "institution_id"] = ""; m.at[i, "id_kind"] = ""; m.at[i, "ror_url"] = ""; m.at[i, "canonical_name"] = ""
        m.at[i, "org_type"] = "NOT_SPECIFIED" if t == "NS" else "NOT_APPLICABLE"; m.at[i, "status"] = "final"; m.at[i, "rule"] = f"16 Oct search: {src}"; continue
    if t == "LOCAL":
        name = r["name"]
        lid = REG.issue(name, m.at[i, "country"], source=f"web search 16 Oct: {src}", any_country=True)
        m.at[i, "institution_id"] = lid; m.at[i, "id_kind"] = "LOCAL"; m.at[i, "ror_url"] = ""; m.at[i, "canonical_name"] = name
        m.at[i, "status"] = "final"; m.at[i, "rule"] = f"16 Oct search: confirmed, not in ROR -> local ID ({src})"
        if m.at[i, "org_type"] in ("", "NOT_SPECIFIED", "NOT_APPLICABLE"):
            m.at[i, "org_type"] = guess_type(name)
        continue
    kind, rid = t.split(":", 1)
    assert rid in o.index and o.at[rid, "status"] == "active", (i, rid)
    m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{rid}"; m.at[i, "status"] = "final"
    if kind == "TH":
        m.at[i, "canonical_name"] = r["name"]; m.at[i, "org_type"] = "TEACHING_HOSPITAL"
        m.at[i, "rule"] = f"16 Oct search: teaching hospital, not in ROR -> the university/college's ID (rule 5) ({src})"
    else:
        m.at[i, "canonical_name"] = o.at[rid, "display_name"]
        m.at[i, "org_type"] = next((TYPE[x] for x in o.at[rid, "types"].split(";") if x in TYPE), m.at[i, "org_type"])
        m.at[i, "rule"] = f"16 Oct search: {src}"
REG.save(OUT.replace(".csv", "_new_local_ids.csv"))
m.to_csv(OUT, index=False)
x = m[m.search_all_16_oct == "yes"]
print("searched", len(x), "| ROR", (x.id_kind == "ROR").sum(), "| LOCAL", (x.id_kind == "LOCAL").sum(),
      "| NS", (x.org_type == "NOT_SPECIFIED").sum(), "| still uncoded", (x.status == "uncoded").sum(), "| new local IDs", len(REG.new))
