"""Step 29 (client, 17 Oct). Runs after step 28.
1. Duplicate local IDs: the same organisation got two local IDs from two passes. The older ID is kept, the newer one is
   retired (never reused) and its rows move to the older ID.
2. Country-level institution (rule): a spelling that matches a ROR record abroad, while an institution of that name exists
   in the user's own country, goes to the in-country institution (local ID). File country_level_17oct.csv.
3. Human-review case decisions (not rules; never applied to new names): human_review_17oct.csv.
Usage: step29_review_17oct.py MAPPING_CSV SCRIPTS_DIR OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
M, SCR, OUT = sys.argv[1:4]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
REG = common.Register(f"{SCR}/local_ids.csv")
m["review_17_oct"] = ""
# 1. merges: newer -> older, (kept name, reason)
MERGE = {r.ror_id: (r.target, r["name"], r.note) for _, r in common.ledger("merge_17oct").iterrows()}   # newer ID -> (older ID, kept name, reason)
for new, (old, name, why) in MERGE.items():
    for i in m[m.institution_id.isin([new, old])].index:
        moved = m.at[i, "institution_id"] == new
        m.at[i, "institution_id"] = old; m.at[i, "canonical_name"] = name
        if moved:
            m.at[i, "rule"] += f" | 17 Oct: duplicate local ID {new} retired -> {old} ({why})"; m.at[i, "review_17_oct"] = "merged"
    REG.rename(old, name)
    REG.retire(new, old, "same organisation as the LOCAL ID it was merged into")
# 1b. LOCAL IDs issued for organisations that are in ROR: the LOCAL ID is retired (never reused); its rows get the ROR ID and the ROR name
TO_ROR = {r.ror_id: (r.target, r["name"]) for _, r in common.ledger("local_to_ror_17oct").iterrows()}
for lid, (rid, rname) in TO_ROR.items():
    for i in m[m.institution_id == lid].index:
        m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{rid}"
        m.at[i, "canonical_name"] = rname
        m.at[i, "rule"] += f" | 17 Oct: in ROR -> LOCAL ID {lid} retired, ROR ID {rid}"; m.at[i, "review_17_oct"] = "local->ROR"
    REG.retire(lid, rid, "organisation is in ROR")
# 2. country-level institution
c = common.present(common.ledger("country_level_17oct"), m, "country_level_17oct").assign(source=lambda d: d.note)
for _, r in c.iterrows():
    idx = m[(m.raw_institution == r.raw_institution) & (m.country == r.country)].index
    assert len(idx) == 1, r.raw_institution
    i = idx[0]
    lid = REG.issue(r["name"], r.country, source=r.source)
    m.at[i, "institution_id"] = lid; m.at[i, "id_kind"] = "LOCAL"; m.at[i, "ror_url"] = ""
    m.at[i, "canonical_name"] = r["name"]; m.at[i, "status"] = "final"
    m.at[i, "rule"] = f"17 Oct: same-name institution in the user's country -> its local ID ({r.source})"
    m.at[i, "review_17_oct"] = "country-level"
# 3. human-review case decisions
h = common.present(common.ledger("human_review_17oct"), m, "human_review_17oct").assign(ror_id=lambda d: d.target)
for _, r in h.iterrows():
    idx = m[(m.raw_institution == r.raw_institution) & (m.country == r.country)].index
    assert len(idx) == 1, r.raw_institution
    i = idx[0]
    m.at[i, "institution_id"] = r.ror_id; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{r.ror_id}"
    m.at[i, "canonical_name"] = r["name"]; m.at[i, "status"] = "final"; m.at[i, "rule"] = r.note
    m.at[i, "review_17_oct"] = "human review"
REG.save(OUT.replace(".csv", "_new_local_ids.csv"))
m.to_csv(OUT, index=False)
print(m.review_17_oct.value_counts().to_dict(), "| new local IDs", [x["local_id"] for x in REG.new])
