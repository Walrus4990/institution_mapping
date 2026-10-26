"""Before the web search (rulebook step 7): group the uncoded rows so that similar answers are searched together.
Usage: python tools/group_uncoded.py MAPPING_FINAL_CSV LEDGER_CSV CANDIDATES_CSV OUT_CSV [SKIP_PAIRS_CSV]
  MAPPING_FINAL_CSV  mapping_final.csv of a run
  LEDGER_CSV         data/rules/ledger.csv: rows already decided for this name and country are left out
  CANDIDATES_CSV     output of tools/ror_candidates.py for the same rows (ROR candidates in the learner's country)
  SKIP_PAIRS_CSV     optional: raw_institution,country pairs to leave out (e.g. the rows of an earlier mapping)
Groups, in this order:
  1. country (most uncoded learners first)
  2. kind: no organisation / not named (text that looks like a sentence or a role), university or college, hospital,
     government, research, company or NGO, school, other
  3. cluster: answers that name the same organisation in different spellings (same distinctive words, or a close
     spelling score >= 88), so that one search decides the whole cluster
Output: one row per uncoded row with group, kind, cluster and the best ROR candidates; sorted for the search."""

import re
import sys
import pandas as pd
from institution_mapping.core.fuzzy import score
from institution_mapping.core.text import clean

M, LEDGER, CAND, OUT = sys.argv[1:5]
SKIP = sys.argv[5] if len(sys.argv) > 5 else None

m = pd.read_csv(M, keep_default_na=False, dtype=str)
m["learners"] = m.learners.astype(int)
# not identified (an earlier mapping may say "uncoded"); UNC-ABROAD is left uncoded by rule 5: no search
u = m[m.status.isin(["uncoded", "not identified"]) & (m.rule != "UNC-ABROAD")].copy()
if SKIP:
    s = pd.read_csv(SKIP, keep_default_na=False, dtype=str)
    skip = set(zip(s.raw_institution, s.country))
    u = u[[(a, b) not in skip for a, b in zip(u.raw_institution, u.country)]]
led = pd.read_csv(LEDGER, keep_default_na=False, dtype=str)
done = set(zip(led.raw_institution, led.country))
u = u[[(a, b) not in done for a, b in zip(u.raw_institution, u.country)]]

KINDS = [  # first match wins; on the cleaned text
    (
        "1 no organisation / not named",
        r"^(i |i'm |im |my |we |work |working |currently |not |no |none|nil|n/a|na$"
        r"|student|lecturer|teacher|self|retired|unemployed|independent|freelanc)",
    ),
    (
        "2 university or college",
        r"universit|college|polytechnic|academy|faculty"
        r"|institute of (technology|science|management|education|health|accountancy)|seminary",
    ),
    ("3 hospital", r"hospital|clinic|medical cent|health cent|dispensary|maternity"),
    (
        "4 government",
        r"ministry|government|county|council|municipal|district|authority|agency|commission|bureau|directorate"
        r"|department of|state of|national .* (service|board)",
    ),
    ("5 research", r"research|laborator|observatory|centre for|center for"),
    (
        "6 company or NGO",
        r"ltd|limited|plc|inc\b|company|consult|foundation|association|ngo|society|trust|initiative|network|group|bank|church|ministries|enterprise",
    ),
    ("7 school", r"school|secondary|primary|academy"),
]


def kind(raw, org_type):
    k = clean(raw)
    for name, pat in KINDS:
        if re.search(pat, k):
            return name
    return "8 other"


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


def distinct(raw):
    return frozenset(t for t in re.sub(r"[^0-9a-z]+", " ", clean(raw)).split() if t not in GEN and len(t) > 1)


u["kind"] = [kind(a, t) for a, t in zip(u.raw_institution, u.org_type)]
u["k"] = u.raw_institution.map(clean)
u["d"] = u.raw_institution.map(distinct)
# clusters within a country: union-find on same distinctive words or close spelling
cl = {}


def find(i):
    while cl[i] != i:
        cl[i] = cl[cl[i]]
        i = cl[i]
    return i


for i in u.index:
    cl[i] = i
for _, g in u.groupby("country"):
    idx = list(g.index)
    for a_i, a in enumerate(idx):
        for b in idx[a_i + 1 :]:
            da, db = u.at[a, "d"], u.at[b, "d"]
            if (da and da == db) or score(u.at[a, "k"], u.at[b, "k"]) >= 88:
                ra, rb = find(a), find(b)
                if ra != rb:
                    cl[rb] = ra
u["cluster"] = [find(i) for i in u.index]
cs = u.groupby("cluster").agg(cluster_learners=("learners", "sum"), cluster_size=("learners", "size"))
u = u.join(cs, on="cluster")
cn = u.groupby("country").learners.sum().rename("country_learners")
u = u.join(cn, on="country")
# ROR candidates
c = pd.read_csv(CAND, keep_default_na=False, dtype=str)
c = c.rename(columns={"raw": "raw_institution"})[["raw_institution", "country", "c1", "c2", "c3"]].drop_duplicates(
    ["raw_institution", "country"]
)
u = u.merge(c, on=["raw_institution", "country"], how="left").fillna("")
u = u.sort_values(
    ["country_learners", "country", "kind", "cluster_learners", "cluster", "learners"],
    ascending=[False, True, True, False, True, False],
)
# readable cluster numbers per country
u["group"] = u.country + " | " + u.kind
u["cluster"] = u.groupby("country").cluster.transform(lambda s: pd.factorize(s)[0] + 1)
cols = [
    "group",
    "country",
    "kind",
    "cluster",
    "cluster_size",
    "raw_institution",
    "learners",
    "org_type",
    "evidence",
    "c1",
    "c2",
    "c3",
]
u[cols].to_csv(OUT, index=False)
print(
    "uncoded rows to search:",
    len(u),
    "| learners:",
    u.learners.sum(),
    "| clusters:",
    u.groupby(["country", "cluster"]).ngroups,
    "| countries:",
    u.country.nunique(),
)
print(u.groupby("kind").agg(rows=("learners", "size"), learners=("learners", "sum")).to_string())
