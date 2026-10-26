"""ROR candidates for each not-identified answer, in the learner's country, to speed up the web search.

Sources: an acronym in brackets or the whole answer = a ROR acronym; a ROR name (2+ words) contained in the answer;
the fuzzy score on names sharing a distinctive word.

Usage: python tools/ror_candidates.py WORKLIST_CSV ROR_DIR OUT_CSV
  WORKLIST_CSV  columns raw_institution, country, learners, org_type, and optionally row and priority
                (e.g. the not-identified rows of OUT_DIR/mapping_final.csv)
"""

import re
import sys
from collections import defaultdict
import pandas as pd
from institution_mapping.core.fuzzy import score
from institution_mapping.core.text import fold

W, ROR, OUT = sys.argv[1:4]
GEN = set(
    [
        "university",
        "college",
        "institute",
        "school",
        "faculty",
        "department",
        "of",
        "the",
        "and",
        "for",
        "in",
        "at",
        "center",
        "centre",
        "hospital",
        "national",
        "state",
        "federal",
        "health",
        "sciences",
        "science",
        "technology",
        "research",
        "medical",
        "teaching",
        "general",
        "district",
        "regional",
        "international",
        "public",
        "private",
        "community",
        "foundation",
        "organization",
        "organisation",
        "association",
        "society",
        "ltd",
        "limited",
        "company",
        "group",
        "network",
        "trust",
        "program",
        "programme",
        "services",
        "service",
        "ministry",
        "government",
        "council",
        "agency",
        "board",
        "office",
        "unit",
        "campus",
        "de",
        "la",
        "du",
        "des",
        "del",
        "y",
        "et",
    ]
)

o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False)
o = o[o.status == "active"].set_index("ror_id")
n = pd.read_csv(f"{ROR}/ror_names.csv", dtype=str, keep_default_na=False)
n = n[n.ror_id.isin(o.index)]
n["cc"] = n.ror_id.map(o.country_code)
n["key"] = n.name.map(fold)
acr = defaultdict(set)
names = defaultdict(list)
byword = defaultdict(lambda: defaultdict(set))
for k, cc, rid, kind in zip(n.key, n.cc, n.ror_id, n.name_kind):
    if kind == "acronym":
        acr[(cc, k.replace(" ", ""))].add(rid)
    else:
        names[cc].append((k, rid))
        for w in set(k.split()) - GEN:
            if len(w) > 2:
                byword[cc][w].add(len(names[cc]) - 1)

w = pd.read_csv(W, keep_default_na=False)
if "row" not in w:
    w["row"] = range(len(w))
if "priority" not in w:
    w["priority"] = ""
rows = []
for _, r in w.iterrows():
    cc, raw = r.country, r.raw_institution
    k = fold(raw)
    best = {}

    def add(rid, s, how, best=best):
        if s > best.get(rid, (0, ""))[0]:
            best[rid] = (s, how)

    for a in (
        re.findall(r"\(([A-Za-z][A-Za-z0-9\- ]{1,12})\)", raw)
        + ([raw.strip()] if len(k.split()) == 1 else [])
        + re.findall(r"\b[A-Z]{3,8}\b", raw)
    ):
        for rid in acr.get((cc, fold(a).replace(" ", "")), ()):
            add(rid, 90 if len(acr[(cc, fold(a).replace(" ", ""))]) == 1 else 70, "acronym " + a)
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
            rec[f"c{i + 1}"] = f"{o.at[rid, 'display_name']} ({o.at[rid, 'city']}) [{rid}] {s:.0f} {how}"
            rec[f"c{i + 1}_id"] = rid
            rec[f"c{i + 1}_s"] = round(s)
        else:
            rec[f"c{i + 1}"] = rec[f"c{i + 1}_id"] = ""
            rec[f"c{i + 1}_s"] = 0
    rows.append(rec)
d = pd.DataFrame(rows)
d.to_csv(OUT, index=False)
print(
    len(d),
    "| with a candidate >= 80:",
    (d.c1_s >= 80).sum(),
    "| 60-79:",
    d.c1_s.between(60, 79).sum(),
    "| none:",
    (d.c1_s < 60).sum(),
)
