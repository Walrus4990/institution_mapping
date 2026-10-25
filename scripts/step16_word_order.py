"""Step 16: word-order pass. An uncoded spelling whose words (after typo correction, ignoring of/the/and...)
are exactly the words of one ROR name in the user's country gets that ID ("Bonn University" = "University of Bonn").
Also strips "student at/of", "I am a student in" before matching.
Usage: step16_word_order.py MAPPING_CSV ROR_DIR OUT_CSV"""
import html, re, sys, unicodedata
from collections import defaultdict
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

M, ROR, OUT = sys.argv[1:4]
TYPO = {"univeristy": "university", "universty": "university", "unversity": "university", "univesity": "university",
        "univercity": "university", "universiy": "university", "univerity": "university", "universit": "university",
        "universisty": "university", "univerisity": "university", "univrsity": "university", "univ": "university",
        "uni": "university", "universitas": "university", "universiti": "university", "universidad": "university",
        "universidade": "university", "universite": "university", "universita": "university", "universitat": "university",
        "collage": "college", "institue": "institute", "insitute": "institute", "institut": "institute", "instituto": "institute",
        "centre": "center", "centro": "center", "programme": "program", "organisation": "organization",
        "hopital": "hospital", "hospitalier": "hospital", "national": "national", "nacional": "national", "nationale": "national",
        "sciences": "science", "studies": "study"}
STOP = {"of", "the", "and", "at", "in", "for", "de", "du", "la", "le", "des", "del", "di", "degli", "studi", "da", "do", "dos", "y", "et", "a", "e"}

def toks(s):
    s = html.unescape(str(s)).replace("&", " and ").lower()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"['’`.]", "", s)
    s = re.sub(r"^(i am a student (in|at)|student (at|of|in)|i am a student)\s+", "", s.strip())
    w = [TYPO.get(t, t) for t in re.sub(r"[^0-9a-z]+", " ", s).split()]
    return frozenset(t for t in w if t not in STOP)

m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False)
o = o[o.status == "active"].set_index("ror_id")
n = pd.read_csv(f"{ROR}/ror_names.csv", dtype=str, keep_default_na=False)
n = n[n.name_kind.isin(["display", "label", "alias"]) & n.ror_id.isin(o.index)]
idx = defaultdict(set)
for name, rid in zip(n.name, n.ror_id):
    t = toks(name)
    if len(t) >= 2:
        idx[(o.at[rid, "country_code"], t)].add(rid)

TYPE = common.ROR_TYPE
canon = common.coded_lookups(m)[0]
cand = m[(m.status == "uncoded") & m.rule.str.startswith("no match")]
hits = 0
for i, r in cand.iterrows():
    ids = idx.get((r.country, toks(r.raw_institution)))
    if not ids or len(ids) != 1:
        continue
    rid = next(iter(ids))
    if re.search(r"hospital|clinic", r.raw_institution, re.I) and "healthcare" not in o.at[rid, "types"]:
        continue
    m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = "ROR"
    m.at[i, "canonical_name"] = canon.get(rid) or o.at[rid, "display_name"]
    m.at[i, "org_type"] = next((TYPE[t] for t in o.at[rid, "types"].split(";") if t in TYPE), m.at[i, "org_type"])
    m.at[i, "status"] = "final"; m.at[i, "ror_url"] = f"https://ror.org/{rid}"
    m.at[i, "rule"] = "16 Oct word-order match"
    hits += 1
    print(f"  {r.raw_institution[:60]:60} {r.country} -> {m.at[i, 'canonical_name']}")
m.to_csv(OUT, index=False)
print("coded", hits)
