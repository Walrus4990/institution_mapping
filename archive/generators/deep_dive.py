"""Deep dive: are uncoded spellings similar to (1) each other or (2) an organisation already coded?"""
import re, sys
from collections import defaultdict
from difflib import SequenceMatcher, get_close_matches
import json
import pandas as pd
sys.path.insert(0, sys.argv[2])
from fz import score
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

W = sys.argv[1]
S = json.load(open(f"{W}/rules/settings.json"))
f = pd.read_csv(f"{W}/rules/final_pairs.csv", keep_default_na=False)
key = common.key
GEN = set(S["generic_words"]) | set(S["subject_words"]) | set(S["coverage_stopwords"]) | {"s", "nigeria", "kenya", "ghana", "uganda", "tanzania", "ethiopia", "pakistan", "india", "rwanda", "malawi"}
def dist(k): return {w for w in k.split() if w not in GEN and len(w) > 1}
def acr(n): return "".join(w[0] for w in key(n).split() if w not in {"of", "the", "and", "for", "in", "de", "at"})

unc = f[f.status == "uncoded"].copy()
cod = f[(f.institution_id != "")].copy()
# reference: every spelling and canonical name that carries an ID, per country
ref = pd.concat([cod[["clean", "country", "institution_id", "canonical_name"]].rename(columns={"clean": "text"}),
                 cod[["canonical_name", "country", "institution_id"]].assign(text=lambda d: d.canonical_name)])
ref["k"] = ref.text.map(key); ref = ref.drop_duplicates(["k", "country", "institution_id"])
ref_by_cc = defaultdict(list)
for r in ref.itertuples(index=False): ref_by_cc[r.country].append(r)
acr_by_cc = defaultdict(lambda: defaultdict(set))
for r in cod.drop_duplicates(["institution_id", "country"]).itertuples(index=False):
    a = acr(r.canonical_name)
    if len(a) >= 3: acr_by_cc[r.country][a].add(r.institution_id)

def words_ok(a, b):   # every distinctive word of a has a close match among b's words
    bw = list(dist(b)) or b.split()
    return all(get_close_matches(w, bw, n=1, cutoff=0.8) for w in dist(a))

links = []
for r in unc.itertuples(index=False):
    k = key(r.clean); d = dist(k)
    best = (0, None)
    for x in ref_by_cc.get(r.country, []):
        if d and not (d & dist(x.k)) and not any(get_close_matches(w, list(dist(x.k)), n=1, cutoff=0.8) for w in d): continue
        s_ = score(k, x.k)
        if s_ > best[0]: best = (s_, x)
    kind, target, sc = "", "", 0
    if best[1] is not None and best[0] >= 85 and d and words_ok(k, best[1].k) and words_ok(best[1].k, k):
        kind, target, sc = ("same org (spelling)" if best[0] >= 92 else "likely same org"), best[1].institution_id, round(best[0])
    else:   # acronym of a coded organisation in the same country (e.g. KNUST-IVI)
        for tok in k.split():
            ids = acr_by_cc[r.country].get(tok, set())
            if len(tok) >= 3 and len(ids) == 1:
                kind, target, sc = "acronym of coded org", next(iter(ids)), 0; break
    links.append(dict(clean=r.clean, country=r.country, learners=r.learners, link=kind, target_id=target, score=sc,
                      target_name=cod[cod.institution_id == target].canonical_name.iloc[0] if target else ""))
L = pd.DataFrame(links)

# uncoded <-> uncoded clusters (same country)
u = L[L.link == ""].copy()
u["k"] = u.clean.map(key)
parent = {}
def find(x):
    while parent.get(x, x) != x: x = parent[x]
    return x
rows = list(u.itertuples(index=False))
by_cc = defaultdict(list)
for r in rows: by_cc[r.country].append(r)
for cc, rs in by_cc.items():
    for a in range(len(rs)):
        for b in range(a + 1, len(rs)):
            x, y = rs[a], rs[b]
            if not (dist(x.k) and dist(y.k)): continue
            if not (dist(x.k) & dist(y.k)) and not any(get_close_matches(w, list(dist(y.k)), n=1, cutoff=0.8) for w in dist(x.k)): continue
            if score(x.k, y.k) >= 88 and words_ok(x.k, y.k) and words_ok(y.k, x.k):
                parent[find((x.clean, cc))] = find((y.clean, cc))
L["cluster"] = [find((c, cc)) if (c, cc) in parent or any(v == (c, cc) for v in parent.values()) else "" for c, cc in zip(L.clean, L.country)]
L["cluster"] = L.cluster.map(lambda t: f"{t[1]}|{t[0]}" if t else "")
L.to_csv(f"{W}/rules/deep_dive.csv", index=False)
print("uncoded pairs:", len(L), "| learners:", int(L.learners.sum()))
print(L.groupby(L.link.replace("", "no link to coded org")).learners.agg(["size", "sum"]).to_string())
cl = L[L.cluster != ""].groupby("cluster").agg(n=("clean", "size"), learners=("learners", "sum"))
print("uncoded clusters:", len(cl), "| spellings in clusters:", int(cl.n.sum()), "| clusters with >=2 learners:", int((cl.learners >= 2).sum()))
