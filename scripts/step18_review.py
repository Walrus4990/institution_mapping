"""Step 18: apply the 16 Oct review of uncoded spellings (ROR candidates checked by hand, quick searches).
Decisions: one ledger batch (review_16oct, review_unis_16oct, review_16oct_b): user-entered name + country, target
(ROR id | NS = NOT_SPECIFIED | NA = NOT_APPLICABLE), org_type, name, note. (Was: a CSV keyed by row number.)
Checks: ROR id exists and is active; in the user's country unless international (nonprofit/company) or NHS.
Usage: step18_review.py MAPPING_CSV LEDGER_BATCH ROR_DIR OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

M, BATCH, ROR, OUT = sys.argv[1:5]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
d = common.present(common.ledger(BATCH), m, BATCH)
d["row"] = [str(common.row_of(m, a, b)) for a, b in zip(d.raw_institution, d.country)]
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
TYPE = common.ROR_TYPE
NHS = "02wnqcb97"
import json
INTL = set(json.load(open(__file__.rsplit("/", 1)[0] + "/settings.json"))["international"]["ror_ids"]) | {"04xkhqm66", "006kxhp52"}   # UN Women, United Nations (rule 4: UN agencies -> HQ record)
assert not d.row.duplicated().any(), d[d.row.duplicated()].row.tolist()
typ = common.coded_lookups(m)[1]
problems = []
m["review_16_oct"] = ""
for _, r in d.iterrows():
    i = int(r.row)
    if m.at[i, "status"] != "uncoded" and m.at[i, "institution_id"] == r.target:
        continue                     # decision already applied by an earlier rule
    assert m.at[i, "status"] == "uncoded", (i, m.at[i, "raw_institution"], m.at[i, "status"])
    t = r.target
    if t in ("NS", "NA"):
        m.at[i, "institution_id"] = ""; m.at[i, "id_kind"] = ""; m.at[i, "canonical_name"] = ""; m.at[i, "ror_url"] = ""
        m.at[i, "org_type"] = "NOT_SPECIFIED" if t == "NS" else "NOT_APPLICABLE"
    else:
        if t not in o.index or o.at[t, "status"] != "active":
            problems.append((i, t, "not an active ROR id")); continue
        cc, types = o.at[t, "country_code"], o.at[t, "types"]
        intl = any(x in types for x in ("nonprofit", "company")) or t in INTL
        if m.at[i, "country"] and cc != m.at[i, "country"] and not intl and t != NHS and "client:" not in r.note:
            problems.append((i, t, f"ROR country {cc} vs user {m.at[i, 'country']}")); continue
        m.at[i, "institution_id"] = t; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{t}"
        m.at[i, "canonical_name"] = r["name"] or o.at[t, "display_name"]
        m.at[i, "org_type"] = r.org_type or typ.get(t) or next((TYPE[x] for x in types.split(";") if x in TYPE), "")
    m.at[i, "status"] = "final"
    m.at[i, "rule"] = "16 Oct review" + (f": {r.note}" if r.note else "")
    m.at[i, "review_16_oct"] = "yes"
common.add_place_suffix(m, o)   # rulebook 8.1: a name shared by two IDs gets (City, Country) / (Country)
for p in problems:
    print("SKIPPED", p, m.at[p[0], "raw_institution"])
m.to_csv(OUT, index=False)
x = m[m.review_16_oct == "yes"]
print("applied", len(x), "| learners", x.learners.sum(), "| with ID", (x.institution_id != "").sum())
