import re, sys
from collections import defaultdict, Counter
from difflib import get_close_matches
import pandas as pd
sys.path.insert(0, sys.argv[3])
from fz import score as token_set_ratio

W, ROR_DIR = sys.argv[1:3]
sc = pd.read_csv(f"{W}/spelling_country.csv", keep_default_na=False)
sp = pd.read_csv(f"{W}/spellings.csv", keep_default_na=False)
rn = pd.read_csv(f"{W}/ror_names_clean.csv", dtype=str, keep_default_na=False)
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")

todo = set(pd.read_csv(f"{W}/unmatched_after4.csv", keep_default_na=False).clean)
for f in ["review_flags_step2", "review_flags_step3"]:
    todo |= set(pd.read_csv(f"{W}/{f}.csv", keep_default_na=False).clean)
todo.discard("")

def key(s): return re.sub(r"\s+", " ", re.sub(r"[^0-9a-z]+", " ", s)).strip()

ok_types = {"education", "facility", "healthcare"}
keep = {r for r in o.index[o.status == "active"] if ok_types & set(o.at[r, "types"].split(";"))}
names = rn[rn.ror_id.isin(keep) & rn.name_kind.isin(["display", "label", "alias"])].copy()
names["key"] = names.clean.map(key)
names = names.drop_duplicates(["ror_id", "key"])
names["cc"] = names.ror_id.map(o.country_code)

df = Counter(w for k in names.key for w in set(k.split()))
COMMON = {w for w, n in df.items() if n > 1500} | {"of", "the", "and", "de", "la", "for", "in"}
inv = defaultdict(set)
vocab_cc = defaultdict(set)
rows = list(zip(names.ror_id, names.key, names.cc))
for i, (rid, k, cc) in enumerate(rows):
    for w in set(k.split()) - COMMON:
        inv[w].add(i)
        vocab_cc[cc].add(w)
vocab_all = list(inv)

ucs = sc[sc.country != ""].groupby("clean").country.apply(lambda s: list(dict.fromkeys(s))).to_dict()

def cands(c):
    U = set(ucs.get(c, []))
    ws = set(key(c).split()) - COMMON
    hit = set()
    for w in ws:
        if w in inv:
            hit |= inv[w]
        else:  # typo: look for close words, first among the user's countries
            pool = set().union(*(vocab_cc[cc] for cc in U)) if U else set()
            close = get_close_matches(w, pool, n=3, cutoff=0.8) if pool and len(w) > 3 else []
            if not close and len(w) > 4:
                close = get_close_matches(w, vocab_all, n=3, cutoff=0.85)
            for cw in close:
                hit |= inv[cw]
    best = {}
    for i in sorted(hit):                 # fixed order (was: set order, so ties came out at random)
        rid, k, cc = rows[i]
        s = token_set_ratio(c, k)
        if s > best.get(rid, (0,))[0]:
            best[rid] = (s, cc in U)
    ranked = sorted(best.items(), key=lambda x: (-(x[1][0] + (10 if x[1][1] else 0)), x[0]))[:3]   # equal scores: by ROR ID
    return [(rid, round(s), inc) for rid, (s, inc) in ranked]

out = []
for n, c in enumerate(sorted(todo)):
    cs = cands(c)
    row = {"clean": c, "best_score": max([s for _, s, _ in cs], default=0)}
    for j, (rid, s, inc) in enumerate(cs, 1):
        row[f"c{j}_id"] = rid
        row[f"c{j}_label"] = f"{o.at[rid,'display_name']} ({o.at[rid,'city']}, {o.at[rid,'country']})"
        row[f"c{j}_score"] = s
        row[f"c{j}_in_country"] = inc
    out.append(row)

r5 = pd.DataFrame(out).merge(sp[["clean", "user_count", "user_countries", "example_raw_spelling"]], on="clean")
r5.to_csv(f"{W}/candidates_step5.csv", index=False)
u4 = set(pd.read_csv(f"{W}/unmatched_after4.csv", keep_default_na=False).clean)
x = r5[r5.clean.isin(u4)]
bands = pd.cut(x.best_score, [-1, 0.5, 79.5, 89.5, 101], labels=["no candidate", "below 80", "80-89", "90+"])
print("unmatched spellings:", len(x))
print(x.groupby(bands, observed=False).agg(spellings=("clean", "size"), learners=("user_count", "sum")).to_string())
print("review rows from steps 2-3 also given candidates:", len(r5) - len(x))
need = x[x.best_score < 90]
print("for web research (step 5b):", len(need), "spellings,", need.user_count.sum(), "learners; top 200 cover", need.nlargest(200, "user_count").user_count.sum())
print("\nexamples:")
for _, r in x.sample(15, random_state=8).iterrows():
    print(f"  {r.example_raw_spelling!r} ({r.user_countries}) -> 1) {r.get('c1_label','-')} [{r.get('c1_score','')}] | 2) {r.get('c2_label','-')} [{r.get('c2_score','')}]")
