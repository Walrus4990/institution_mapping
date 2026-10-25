import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

W, ROR_DIR = sys.argv[1:3]
sp = pd.read_csv(f"{W}/spellings.csv", keep_default_na=False)
sc = pd.read_csv(f"{W}/spelling_country.csv", keep_default_na=False)
rn = pd.read_csv(f"{W}/ror_names_clean.csv", dtype=str, keep_default_na=False)
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
active = set(o.index[o.status == "active"])

R_ = common.Ror(ROR_DIR)
def resolve(rid):
    f = R_.resolve(rid)
    return (f, f != rid) if f else (None, False)

def index_for(kinds):
    t = rn[rn.name_kind.isin(kinds) & (rn.clean != "")]
    return t.groupby("clean")["ror_id"].apply(lambda s: sorted(set(s))).to_dict()

# Tier 1: official names (display/label). Tier 2: aliases, used only if tier 1 finds nothing.
tiers = [("name", index_for(["display", "label"])), ("alias", index_for(["alias"]))]

def candidates(c):
    for tier, idx in tiers:
        out = {}
        for rid in idx.get(c, []):
            fid, via = resolve(rid)
            if fid:
                out[fid] = out.get(fid, True) and via
        if out:
            return tier, out
    return None, {}

matches, review = [], []
for _, r in sp.iterrows():
    c = r["clean"]
    if not c:
        continue
    tier, cands = candidates(c)
    if not cands:
        continue
    ucs = list(sc[(sc.clean == c) & (sc.country != "")].sort_values("learners", ascending=False).country)
    if len(cands) == 1:
        fid, via = next(iter(cands.items()))
        rcc = o.at[fid, "country_code"]
        if rcc in ucs and set(ucs) - {rcc} and not common.specific(common.words(c)):
            # v24, rule 5.1/5.2: learners in other countries get a record abroad only for a unique SPECIFIC name; the
            # others are decided per country by the rules engine (was: every country of the spelling got the record)
            matches.append((c, rcc, fid, "exact+successor" if via else "exact"))
            review.append((c, "exact match is in another country than some users; name not specific", fid))
        elif rcc in ucs or not ucs:
            matches.append((c, "", fid, "exact+successor" if via else "exact"))
        else:
            review.append((c, "exact match is in another country than all users", fid))
        continue
    # several institutions: decide per user country
    picks = {}
    for cc in ucs:
        hit = [f for f in cands if o.at[f, "country_code"] == cc]
        picks[cc] = hit[0] if len(hit) == 1 else None
    ok = {cc: f for cc, f in picks.items() if f}
    rest = [cc for cc, f in picks.items() if not f]
    if ok and not rest and len(set(ok.values())) == 1:
        matches.append((c, "", next(iter(ok.values())), "exact+country"))
    else:
        for cc, f in ok.items():
            matches.append((c, cc, f, "exact+country"))
        if rest or not ok:
            review.append((c, "several institutions with this name; countries " + ",".join(rest or ucs), ";".join(cands)))

m = pd.DataFrame(matches, columns=["clean", "country", "institution_id", "method"])
m = m.merge(sp[["clean", "user_count", "example_raw_spelling", "user_countries"]], on="clean")
m.to_csv(f"{W}/matched_step2.csv", index=False)
rv = pd.DataFrame(review, columns=["clean", "reason", "candidate_ids"]).merge(sp[["clean", "user_count", "user_countries", "example_raw_spelling"]], on="clean")
rv.to_csv(f"{W}/review_flags_step2.csv", index=False)

full = set(m[m.country == ""].clean) - set(rv.clean)
partial = set(m[m.country != ""].clean)
print("fully matched spellings:", len(full), "| learners:", sp[sp.clean.isin(full)].user_count.sum())
print(m[m.clean.isin(full)].drop_duplicates("clean").method.value_counts().to_string())
print("matched for some countries only:", len(partial), "| country rows:", (m.country != "").sum())
print("review:", len(rv), "| learners:", rv.user_count.sum())
print(rv.reason.str.split(";").str[0].value_counts().to_string())
left = sp[~sp.clean.isin(full | set(rv.clean))]
print("still unmatched:", len(left), "| learners:", left.user_count.sum())

def lab(f): return f"{o.at[f,'display_name']} ({o.at[f,'city']}, {o.at[f,'country_code']})"
print("\nrandom exact:")
for _, r in m[m.method == "exact"].sample(10, random_state=3).iterrows():
    print(f"  {r.example_raw_spelling!r} ({r.user_countries}) -> {lab(r.institution_id)}")
print("\nexact+country / successor (sample):")
for _, r in m[m.method != "exact"].sample(10, random_state=3).iterrows():
    print(f"  [{r.method}] {r.example_raw_spelling!r} ({r.country or r.user_countries}) -> {lab(r.institution_id)}")
print("\ntop review rows:")
for _, r in rv.sort_values("user_count", ascending=False).head(12).iterrows():
    ids = r.candidate_ids.split(";")
    print(f"  {r.example_raw_spelling!r} ({r.user_countries}, {r.user_count}) | {r.reason} | {lab(ids[0])}" + (f" +{len(ids)-1} more" if len(ids) > 1 else ""))
