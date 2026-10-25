"""Step 14: group uncoded spellings that name the same organisation (same country), so groups with
2+ learners fall under the 2+ learner rule (R5). Also lists the best in-country ROR candidates per group.
Usage: step14_clusters.py MAPPING_CSV ROR_DIR OUT_CSV"""
import re, sys, html, unicodedata
from collections import defaultdict
from difflib import SequenceMatcher
import pandas as pd

M, ROR, OUT = sys.argv[1:4]
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from fz import score

m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
u = m[(m.status == "uncoded") & (m.country != "")].copy()

TYPO = {"univeristy": "university", "universty": "university", "unversity": "university", "univ": "university",
        "uni": "university", "collage": "college", "institue": "institute", "insitute": "institute",
        "centre": "center", "organisation": "organization", "programme": "program"}
GEN = set("""university college institute school faculty department dept of the and for in at center hospital
national state federal health sciences science technology research medical teaching general district
regional international public private community foundation organization association society ltd limited
company group network trust initiative program project services service ministry government council
agency board office unit campus nigeria kenya ghana uganda ethiopia tanzania india pakistan""".split())

def norm(s):
    s = html.unescape(str(s)).replace("&", " and ").lower()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"['’`.]", "", s)
    return " ".join(TYPO.get(w, w) for w in re.sub(r"[^0-9a-z]+", " ", s).split())

def distinct(k):
    return [w for w in k.split() if w not in GEN and len(w) > 2]

def same(a, b):
    """same organisation: one is a truncation of the other, or close spelling sharing all distinctive words"""
    if a == b:
        return True
    da, db = distinct(a), distinct(b)
    if not da or not db:
        return False
    short, long_ = sorted([a, b], key=len)
    if len(short) >= 25 and long_.startswith(short[:max(25, len(short) - 3)]):
        return True
    sd, ld = sorted([da, db], key=len)
    if not all(any(SequenceMatcher(None, x, y).ratio() >= 0.85 for y in ld) for x in sd):
        return False
    return score(a, b) >= 85

u["key"] = u.raw_institution.map(norm)
groups = []
for cc, g in u.groupby("country"):
    keys = list(dict.fromkeys(g.key))
    parent = {k: k for k in keys}
    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]; k = parent[k]
        return k
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if find(a) != find(b) and same(a, b):
                parent[find(b)] = find(a)
    cl = defaultdict(list)
    for k in keys:
        cl[find(k)].append(k)
    for ks in cl.values():
        rows = g[g.key.isin(ks)]
        if len(rows) > 1 or rows.learners.sum() > 1:
            groups.append((cc, rows))

# ROR candidates per group (in country)
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False)
o = o[o.status == "active"]
n = pd.read_csv(f"{ROR}/ror_names.csv", dtype=str, keep_default_na=False)
n = n[n.name_kind.isin(["display", "label", "alias", "acronym"])].merge(o[["ror_id", "country_code", "display_name", "city"]], on="ror_id")
n["key"] = n.name.map(norm)
by_cc = {cc: list(zip(g.key, g.ror_id, g.display_name, g.city, g.name_kind)) for cc, g in n.groupby("country_code")}

def candidates(keys, cc):
    best = {}
    for k in keys:
        dk = distinct(k)
        for key, rid, dn, city, kind in by_cc.get(cc, ()):
            if kind == "acronym":
                s = 100 if key == k else 0
            elif dk and any(w in key.split() for w in dk):
                s = score(k, key)
            else:
                continue
            if s > best.get(rid, (0,))[0]:
                best[rid] = (s, dn, city)
    top = sorted(best.items(), key=lambda x: -x[1][0])[:3]
    return [(rid, s, dn, city) for rid, (s, dn, city) in top if s >= 70]

out = []
for gid, (cc, rows) in enumerate(sorted(groups, key=lambda x: -x[1].learners.sum()), 1):
    cands = candidates(list(dict.fromkeys(rows.key)), cc)
    for _, r in rows.iterrows():
        out.append(dict(group=gid, country=cc, group_learners=int(rows.learners.sum()), group_spellings=len(rows),
                        raw_institution=r.raw_institution, learners=r.learners, canonical_name=r.canonical_name,
                        org_type=r.org_type, rule=r.rule,
                        **{f"ror_{j+1}": (f"{dn} ({city}) [{rid}] {s:.0f}" if j < len(cands) else "")
                           for j, (rid, s, dn, city) in enumerate(cands + [("", 0, "", "")] * (3 - len(cands)))}))
pd.DataFrame(out).to_csv(OUT, index=False)
d = pd.DataFrame(out)
multi = d[d.group_spellings > 1]
print("uncoded rows", len(u), "learners", u.learners.sum())
print("groups with 2+ learners:", d.group.nunique(), "| of which merge 2+ spellings:", multi.group.nunique(),
      "rows", len(multi), "learners", multi.learners.sum())
print("single spellings already 2+ learners:", d[d.group_spellings == 1].group.nunique())
