"""Step 13: apply the client's check of the 'to confirm' sheet (16 Oct 2026), recorded in ledger.csv.
Y = accept the suggested ID. N rows get the client's correction (ledger batch client_corrections_16oct).
Usage: step13_client_check.py MAPPING_AFTER_TYPO_CSV ROR_DIR OUT_CSV"""
import re, sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

M, ROR, OUT = sys.argv[1:4]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
c = common.present(common.ledger("client_check_16oct"), m, "client_check_16oct").rename(columns={"target": "decision", "extra": "suggestion"})
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
TYPE = common.ROR_TYPE

# N decisions: client's corrections; leading unit numbers removed from two names (rule 8.3)
CORRECTIONS = {(r.raw_institution, r.country): dict(institution_id="" if r.target == "NO_ID" else r.target, org_type=r.org_type)
               for r in common.present(common.ledger("client_corrections_16oct"), m, "client_corrections_16oct").itertuples(index=False)}
NAME_FIXES = {(r.raw_institution, r.country): r["name"] for _, r in common.present(common.ledger("name_fixes_16oct"), m, "name_fixes_16oct").iterrows()}

canon, typ = common.coded_lookups(m)

def ror_type(rid):
    for t in o.at[rid, "types"].split(";"):
        if t in TYPE:
            return TYPE[t]
    return ""

def set_id(i, rid, org_type, rule):
    m.at[i, "institution_id"] = rid
    m.at[i, "id_kind"] = "" if not rid else ("LOCAL" if rid.startswith("LOCAL") else "ROR")
    m.at[i, "canonical_name"] = "" if not rid else (canon.get(rid) or o.at[rid, "display_name"])
    m.at[i, "org_type"] = org_type or typ.get(rid) or (ror_type(rid) if rid in o.index else "")
    m.at[i, "ror_url"] = f"https://ror.org/{rid}" if rid and not rid.startswith("LOCAL") else ""
    m.at[i, "status"] = "final"
    m.at[i, "rule"] = rule
    m.at[i, "client_check"] = "yes"

m["client_check"] = ""
done = 0
for _, r in c.iterrows():
    d = str(r.decision).strip().upper()
    idx = m[(m.raw_institution == r.raw_institution) & (m.country == r.country) & (m.status == "suggested")].index
    assert len(idx) == 1, (r.raw_institution, r.country, len(idx))
    i = idx[0]
    if (r.raw_institution, r.country) in CORRECTIONS:
        d = "N"
    if d == "Y":
        rid = re.findall(r"\[([0-9a-zA-Z-]+)\]", r.suggestion)[-1]
        set_id(i, rid, "", "client check 16 Oct: suggestion accepted")
    elif d == "N":
        fix = CORRECTIONS[(r.raw_institution, r.country)]
        set_id(i, fix["institution_id"], fix["org_type"], "client check 16 Oct: corrected")
    else:
        continue
    done += 1

for (raw, cc), fix in CORRECTIONS.items():
    idx = m[(m.raw_institution == raw) & (m.country == cc)].index
    assert len(idx) == 1, raw
    if m.at[idx[0], "rule"] != "client check 16 Oct: corrected":
        set_id(idx[0], fix["institution_id"], fix["org_type"], "client check 16 Oct: corrected")
m["typo_pass"] = m.typo_pass.where(m.client_check != "yes", "")
# 16 Oct: uncoded names keep the user's capitals for acronym-like words (ABI, ACU, CSIR-ARI)
from collections import Counter
nm = pd.read_csv(f"{ROR}/ror_names.csv", dtype=str, keep_default_na=False).name
up, title = Counter(), Counter()   # how ROR writes each word: as an acronym or as a normal word
for t in nm:
    for w in re.findall(r"[A-Za-z][A-Za-z0-9]*", t):
        (up if w.isupper() and len(w) >= 2 else title)[w.lower()] += 1
def is_acr(w):
    l = w.lower()
    return up[l] > title[l] or (up[l] + title[l] == 0 and len(w) <= 5)
def acronyms(raw):
    toks = [t for t in re.findall(r"[A-Za-z0-9]+", raw) if len(t) >= 2 and not t.isdigit()]
    caps = [t for t in toks if t.isupper()]
    paren = set(re.findall(r"\(([A-Z][A-Z0-9]{1,9})\)", raw))   # (DAWASA)
    if not toks:                            # v23: one letter or digits only ("x", "5"): no acronym (crashed on new answers)
        return set()
    if len(re.findall(r"[A-Za-z0-9]+", raw)) == 1:                      # one word: always an acronym candidate (ABI, aiims)
        return {toks[0].upper()} if len(toks[0]) <= 6 and (toks[0].isupper() or toks[0].islower()) else set()
    if len(caps) < len(toks):               # mixed case: the user marked the acronyms
        return set(caps)
    return {t for t in caps if is_acr(t)} | paren   # all capitals: keep only words ROR treats as acronyms
SMALLW = {"of", "for", "and", "the", "de", "del", "des", "du", "la", "le", "in", "at", "on", "et", "y", "da", "do", "dos"}
for i in m[m.status == "uncoded"].index:
    name = m.at[i, "canonical_name"]
    for a in sorted(acronyms(m.at[i, "raw_institution"]), key=lambda x: (-len(x), x)):
        name = re.sub(rf"(?<![A-Za-z]){re.escape(a)}(?![A-Za-z])", a, name, flags=re.I)
    name = re.sub(r"(?<=\S )(Of|For|And|De|Del|Des|La|Le|In|At|On|Et)(?= )", lambda x: x.group(1).lower(), name)
    name = re.sub(r"(?<=[a-z])'S\b", "'s", name)   # Children'S -> Children's
    if name != m.at[i, "canonical_name"]:
        m.at[i, "canonical_name"] = name
        m.at[i, "client_check"] = "name"
for (raw, cc), name in NAME_FIXES.items():
    idx = m[(m.raw_institution == raw) & (m.country == cc)].index
    assert len(idx) == 1, raw
    m.at[idx[0], "canonical_name"] = name
    m.at[idx[0], "client_check"] = "name"

# rulebook 6: two IDs sharing a canonical name -> add the institution's country (from ROR)
ids = m[m.institution_id != ""]
dup = ids.groupby("canonical_name").institution_id.nunique()
for name in dup[dup > 1].index:
    for rid in ids[ids.canonical_name == name].institution_id.unique():
        if rid in o.index:
            m.loc[m.institution_id == rid, "canonical_name"] = f"{name} ({o.at[rid, 'country']})"
m.to_csv(OUT, index=False)
print("applied", done, "| still suggested", (m.status == "suggested").sum())
print(m[m.client_check == "yes"].rule.value_counts().to_string())
