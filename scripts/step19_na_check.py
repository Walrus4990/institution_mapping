"""Step 19: re-check NOT_APPLICABLE against the rule (16 Oct):
NOT_APPLICABLE = the person has no organisation (none, n/a, self-employed, freelance, unemployed, retired).
NOT_SPECIFIED  = the person has an organisation that is not named, or the answer does not tell us
                 (a type only, a place, a person's name, a code, junk).
Real organisations hidden in NOT_APPLICABLE get their name back (and a ROR ID where one exists).
Usage: step19_na_check.py MAPPING_CSV OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

M, OUT = sys.argv[1:3]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})

# answer gives no information, or names a type / place / person instead of an organisation
TO_NS = set(common.ledger("na_check_16oct").query("target == 'NS'").clean)   # rule 4.2 case decisions (ledger)
# real organisations: (raw lower, country) -> (canonical_name, org_type, institution_id)
TO_ORG = {(r.clean, r.country): (r["name"], r.org_type, "" if r.target == "NAME" else r.target)   # rule 4.1 (ledger)
          for _, r in common.ledger("na_check_16oct").query("target != 'NS'").iterrows()}
key = m.raw_institution.str.strip().str.lower()
_in = set(zip(key, m.country))   # v24: case decisions for answers that are not in this input are skipped
TO_ORG = {k: v for k, v in TO_ORG.items() if k in _in}
TO_NS &= set(key)
na = m.org_type == "NOT_APPLICABLE"
m["na_check_16_oct"] = ""
ns_idx = m[na & key.isin(TO_NS)].index
m.loc[ns_idx, "org_type"] = "NOT_SPECIFIED"
m.loc[ns_idx, "rule"] = "16 Oct NA check: no organisation not stated -> NOT_SPECIFIED"
m.loc[ns_idx, "na_check_16_oct"] = "NS"
for (k, cc), (name, otype, rid) in TO_ORG.items():
    idx = m[na & (key == k) & (m.country == cc)].index
    assert len(idx) == 1, k
    i = idx[0]
    m.at[i, "canonical_name"] = name; m.at[i, "org_type"] = otype
    m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = "ROR" if rid else ""
    m.at[i, "ror_url"] = f"https://ror.org/{rid}" if rid else ""
    m.at[i, "status"] = "final" if rid else "uncoded"
    m.at[i, "rule"] = "16 Oct NA check: real organisation"
    m.at[i, "na_check_16_oct"] = "ORG"
missing = TO_NS - set(key[ns_idx])
assert not missing, missing
m.to_csv(OUT, index=False)
c = m[m.na_check_16_oct != ""]
print(c.groupby("na_check_16_oct").agg(rows=("learners", "size"), learners=("learners", "sum")).to_string())
for t in ["NOT_APPLICABLE", "NOT_SPECIFIED"]:
    x = m[m.org_type == t]; print(t, len(x), x.learners.sum())
