"""Step 17: ROR candidates for each uncoded spelling (user's country), for manual review / quick search.
Sources: acronym in brackets or whole answer = ROR acronym; a ROR name (2+ words) contained in the text;
fuzzy score on names sharing a distinctive word. Usage: step17_candidates.py WORKLIST_CSV ROR_DIR OUT_CSV"""
import html, re, sys, unicodedata
from collections import defaultdict
import pandas as pd
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from fz import score

W, ROR, OUT = sys.argv[1:4]
GEN = set("""university college institute school faculty department of the and for in at center centre hospital national
state federal health sciences science technology research medical teaching general district regional international public
private community foundation organization organisation association society ltd limited company group network trust program
programme services service ministry government council agency board office unit campus de la du des del y et""".split())
def norm(s):
    s = html.unescape(str(s)).replace("&", " and ").lower()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"['’`.]", "", s)
    return " ".join(re.sub(r"[^0-9a-z]+", " ", s).split())

o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False)
o = o[o.status == "active"].set_index("ror_id")
n = pd.read_csv(f"{ROR}/ror_names.csv", dtype=str, keep_default_na=False)
n = n[n.ror_id.isin(o.index)]
n["cc"] = n.ror_id.map(o.country_code); n["key"] = n.name.map(norm)
acr = defaultdict(set); names = defaultdict(list); byword = defaultdict(lambda: defaultdict(set))
for k, cc, rid, kind in zip(n.key, n.cc, n.ror_id, n.name_kind):
    if kind == "acronym":
        acr[(cc, k.replace(" ", ""))].add(rid)
    else:
        names[cc].append((k, rid))
        for w in set(k.split()) - GEN:
            if len(w) > 2:
                byword[cc][w].add(len(names[cc]) - 1)

w = pd.read_csv(W, keep_default_na=False)
rows = []
for _, r in w.iterrows():
    cc, raw = r.country, r.raw_institution
    k = norm(raw); best = {}
    def add(rid, s, how):
        if s > best.get(rid, (0, ""))[0]:
            best[rid] = (s, how)
    for a in re.findall(r"\(([A-Za-z][A-Za-z0-9\- ]{1,12})\)", raw) + ([raw.strip()] if len(k.split()) == 1 else []) + re.findall(r"\b[A-Z]{3,8}\b", raw):
        for rid in acr.get((cc, norm(a).replace(" ", "")), ()):
            add(rid, 90 if len(acr[(cc, norm(a).replace(" ", ""))]) == 1 else 70, "acronym " + a)
    cand_idx = set()
    for t in set(k.split()) - GEN:
        if len(t) > 2:
            cand_idx |= byword[cc].get(t, set())
    for j in sorted(cand_idx):
        key, rid = names[cc][j]
        if len(key.split()) >= 2 and len(set(key.split()) - GEN) and re.search(rf"(^| ){re.escape(key)}( |$)", k):
            add(rid, 88 + min(len(key), 40) / 10, "contained")
        add(rid, score(k, key), "fuzzy")
    top = sorted(best.items(), key=lambda x: -x[1][0])[:3]
    rec = dict(row=r.row, raw=raw, country=cc, learners=r.learners, org_type=r.org_type, priority=r.priority)
    for i in range(3):
        if i < len(top):
            rid, (s, how) = top[i]
            rec[f"c{i+1}"] = f"{o.at[rid,'display_name']} ({o.at[rid,'city']}) [{rid}] {s:.0f} {how}"
            rec[f"c{i+1}_id"] = rid; rec[f"c{i+1}_s"] = round(s)
        else:
            rec[f"c{i+1}"] = rec[f"c{i+1}_id"] = ""; rec[f"c{i+1}_s"] = 0
    rows.append(rec)
d = pd.DataFrame(rows); d.to_csv(OUT, index=False)
print(len(d), "| with a candidate >= 80:", (d.c1_s >= 80).sum(), "| 60-79:", d.c1_s.between(60, 79).sum(), "| none:", (d.c1_s < 60).sum())
