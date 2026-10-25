"""Step 8: assemble the final mapping from steps 2-4 and the step-7 rules engine.
Usage: step8_assemble.py WORKDIR ROR_DIR OUTDIR
Outputs: mapping per raw spelling, institutions list, local-ID register, review sheet v2 data, summary."""
import json, re, sys
from collections import Counter
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

W, ROR_DIR, OUT = sys.argv[1:4]
S = json.load(open(f"{W}/rules/settings.json"))
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
raw = pd.read_csv(f"{W}/raw_with_clean.csv", keep_default_na=False)
sp = pd.read_csv(f"{W}/spellings.csv", keep_default_na=False).set_index("clean")
m2 = pd.read_csv(f"{W}/matched_step2.csv", keep_default_na=False).assign(src="step 2")
m3 = pd.read_csv(f"{W}/matched_step3.csv", keep_default_na=False).assign(src="step 3")
c4 = pd.read_csv(f"{W}/codes_step4.csv", keep_default_na=False).set_index("clean")
eng = pd.read_csv(f"{W}/rules/full_engine.csv", keep_default_na=False, dtype=str)
res = pd.read_csv(f"{W}/rules/research.csv", keep_default_na=False)
import os
if os.path.exists(f"{W}/rules/research_deepdive.csv"):
    _dd = pd.read_csv(f"{W}/rules/research_deepdive.csv", keep_default_na=False)
    res = pd.concat([res[~res.clean.isin(set(_dd.clean))], _dd])
reg = pd.read_csv(f"{W}/rules/local_ids.csv", keep_default_na=False, dtype=str)[["local_id", "name_key", "country"]]
nh = pd.read_csv(f"{W}/norhed.csv", dtype=str, keep_default_na=False)
decided = set(pd.read_csv(f"{W}/rules/decisions_expected.csv", keep_default_na=False).clean)
cname = dict(zip(o.country_code, o.country))

key = common.key

def kw_type(text):
    t = key(text)
    for pat, typ in S["name_keywords"]:
        if re.search(pat, t): return typ
    return ""

def org_type(i, name):
    if i in S["org_type_overrides"]: return S["org_type_overrides"][i]
    t = next((common.ROR_TYPE[x] for x in o.at[i, "types"].split(";") if x in common.ROR_TYPE), "")   # first ROR type that maps
    t2 = kw_type(name)
    if t == "HOSPITAL" and t2 == "TEACHING_HOSPITAL": return t2
    return t or t2

def nhs(i, cc):
    if cc == S["nhs"]["country"] and any(re.search(p, key(o.at[i, "display_name"])) for p in S["nhs"]["patterns"]):
        return S["nhs"]["ror_id"]
    return i

# ---- helpers for re-examining steps 2-3 (R1 unit naming; proper-name prefix) ----
rn = pd.read_csv(f"{W}/ror_names_clean.csv", dtype=str, keep_default_na=False)
id_tokens, names_by_id = {}, {}
for i_, c_, kind_ in zip(rn.ror_id, rn.clean, rn.name_kind):
    if kind_ != "acronym": names_by_id.setdefault(i_, set()).add(key(c_))
    if kind_ in ("display", "label"): id_tokens.setdefault(i_, set()).update(key(re.sub(r"\(.*?\)", " ", c_)).split())
country_phr = sorted({key(v) for v in cname.values() if v}, key=lambda x: (-len(x), x))
def strip_countries(k):
    for ph in country_phr: k = re.sub(rf"\b{re.escape(ph)}\b", " ", k)
    return re.sub(r"\s+", " ", k).strip()
DROP = set(S["generic_words"]) | set(S["subject_words"]) | set(S["unit_words"]) | set(S["coverage_stopwords"]) | {"s"}
spx = sp.example_raw_spelling.to_dict()
def tidy(c):
    r_ = re.sub(r"\s+", " ", str(spx.get(c, c))).strip(" .,;-")
    return r_.title() if r_.isupper() or r_.islower() else r_
NOT_PLACE = DROP | {"main", "north", "south", "east", "west", "northern", "southern", "eastern", "western", "central", "sub", "city", "new",
                    "old", "permanent", "temporary", "the", "and", "regional", "university", "polytechnic", "integrated", "of"}
places_by_cc = {}
for cc_, city_ in zip(o.country_code, o.city):
    if city_: places_by_cc.setdefault(cc_, set()).add(key(city_))
KNOWN = set(S["known_places"])
def unit_name(c, i):
    """R1: a named college/campus in a town ('Huye College', 'Enugu Campus', 'campus Karachi') keeps its own name:
    '<ROR name> – <Town> College/Campus'. Faculties, 'College of Medicine' etc. roll up to the ROR name."""
    dn = o.at[i, "display_name"]
    if set(S["unit_keep_name_words"]) & set(key(dn).split()): return dn
    parent = id_tokens.get(i, set()) | set(key(dn).split())
    home = key(o.at[i, "city"]); towns = places_by_cc.get(o.at[i, "country_code"], set()) | KNOWN
    parts = re.split(r"[,;/()|:]| - | – ", c.lower())
    if any(w in key(c).replace("collage", "college").split() for w in ("college", "campus")):
        parts = parts + [" ".join(parts) + " college"]    # a town named in another comma-part ('College of Agriculture, Ambalavayal')
    for part in parts:
        toks = strip_countries(key(part)).replace("collage", "college").split()
        kinds = [w for w in toks if w in ("college", "campus")]
        if not kinds: continue
        kind = "Campus" if "campus" in kinds else "College"
        from difflib import get_close_matches
        homec = home.replace(" ", "")
        for n in (2, 1):                                   # a known town anywhere in this part (typos tolerated for listed towns)
            for j in range(len(toks) - n + 1):
                ph = " ".join(toks[j:j + n])
                if ph.replace(" ", "") == homec or get_close_matches(ph.replace(" ", ""), [homec], n=1, cutoff=0.85): continue
                if j + n < len(toks) and toks[j + n] == "state": continue
                if set(ph.split()) <= parent: continue
                hit = ph if ph in towns else (get_close_matches(ph, sorted(KNOWN), n=1, cutoff=0.85) or [None])[0]
                if hit: return f"{dn} – {hit.title()} {kind}"
        if kind == "Campus":                               # campuses are named after places: '<x> campus' / 'campus <x>'
            j = toks.index("campus")
            near = [t_ for t_ in toks[max(0, j - 2):j] if t_ not in NOT_PLACE and t_ not in parent and t_ != home and not t_.isdigit()
                    and not get_close_matches(t_, [homec], n=1, cutoff=0.85)]
            if not near and j + 1 < len(toks) and toks[j + 1] not in NOT_PLACE | parent | {home}: near = [toks[j + 1]]
            if near: return f"{dn} – {' '.join(near).title()} Campus"
    return dn
def wrong_contained(c, i):
    """step-3 'contained' match that is really part of another proper name, or an affiliated college"""
    low = c.lower()
    if re.search(r"\baffiliated\b", low): return True
    for n in sorted(names_by_id.get(i, ()), key=lambda x: (-len(x), x)):
        m = re.search(r"\b" + r"\W+".join(map(re.escape, n.split())) + r"\b", low)
        if not m: continue
        mm = re.search(r"([a-z]+) $", low[:m.start()])        # a word joined to the name by a plain space
        return bool(mm) and mm.group(1) not in DROP | {"al", "el", "the", "a", "an", "of", "at", "student", "students"}
    return False

OVR = common.overrides()
res_named = set(res[(res.outcome == "ROR") & (res["name"] != "")].clean)
# ---- 1. outcome per (clean, country) ----
pairs = raw.groupby(["clean", "country"], as_index=False).learners.sum()
final = {}
def put(c, cc, **kw):
    final[(c, cc)] = dict(clean=c, country=cc, **kw)

# steps 2-3 (already coded; kept, R2 not applied retroactively)
for m in (m2, m3):
    for _, r in m.iterrows():
        ccs = [r.country] if r.country else pairs[pairs.clean == r.clean].country.tolist()
        if r.src == "step 3" and r.method == "contained" and wrong_contained(r.clean, r.institution_id):
            first = re.split(r"[,/;()|]| - |\baffiliated\b", tidy(r.clean), flags=re.I)[0].strip(" ,-")
            for cc in ccs:
                put(r.clean, cc, institution_id="", id_kind="", canonical_name=first, org_type=kw_type(first), status="uncoded",
                    rule="step 3 contained -> rejected: part of another name / affiliated college", suggestion_id="")
            continue
        for cc in ccs:
            i = nhs(r.institution_id, cc)
            n = unit_name(r.clean, i) if i == r.institution_id else o.at[i, "display_name"]
            put(r.clean, cc, institution_id=i, id_kind="ROR", canonical_name=n, org_type=org_type(i, n), status="final",
                rule=f"{r.src} {r.method}" + (" -> P5 NHS" if i != r.institution_id else ""), suggestion_id="")
# step 4 codes not sent to the engine
for c, r in c4.iterrows():
    if c in eng.clean.values: continue
    for cc in pairs[pairs.clean == c].country:
        if c in S["generic_exact"]["NOT_SPECIFIED"]: t, why = "NOT_SPECIFIED", "R4 recoded from NOT_APPLICABLE"
        else: t, why = r.code, "step 4 " + r.method
        put(c, cc, institution_id="", id_kind="", canonical_name="", org_type=t, status="final", rule=why, suggestion_id="")
# engine (review rows + step-4 named organisations)
for _, r in eng.iterrows():
    c, cc = r.clean, r.country
    if (c, cc) in final and OVR.get(f"{c}|{cc}") is None: continue   # steps 2-3 already coded this pair
    ov = OVR.get(f"{c}|{cc}")
    if ov is not None:
        if ov:
            put(c, cc, institution_id=ov, id_kind="ROR", canonical_name=o.at[ov, "display_name"], org_type=org_type(ov, o.at[ov, "display_name"]),
                status="final", rule="reviewer decision (override)", suggestion_id="")
        else:
            put(c, cc, institution_id="", id_kind="", canonical_name=r.canonical_name, org_type=r.org_type, status="final",
                rule="reviewer decision (override): uncoded", suggestion_id="")
        continue
    st = "final"
    if r.suggestion_id:
        if c in decided:   # reviewer already confirmed these in the validation
            i = nhs(r.suggestion_id, cc); n = o.at[i, "display_name"]
            put(c, cc, institution_id=i, id_kind="ROR", canonical_name=n, org_type=org_type(i, n), status="final",
                rule=r.rule.replace("(suggested)", "(confirmed by reviewer)"), suggestion_id="")
            continue
        st = "suggested"
    elif r.id_kind == "":
        st = "uncoded" if r.canonical_name else "final"
    nm = r.canonical_name
    if r.id_kind == "ROR" and r.institution_id in o.index and not r.rule.startswith("R1 TH") and not (c in res_named):
        nm = unit_name(c, r.institution_id)
    put(c, cc, institution_id=r.institution_id, id_kind=r.id_kind, canonical_name=nm, org_type=r.org_type,
        status=st, rule=r.rule, suggestion_id=r.suggestion_id)

f = pd.DataFrame(final.values())
f = pairs.merge(f, on=["clean", "country"], how="left")
missing = f[f.status.isna()]
assert missing.empty, missing.head()

# ---- 2. R6: align spellings of the same uncoded organisation (same country, same words) ----
stop = set(S["coverage_stopwords"])
def wkey(n): return " ".join(sorted(set(key(n).split()) - stop))
u = f[(f.status == "uncoded") & (f.canonical_name != "")].copy()
u["wk"] = u.canonical_name.map(wkey)
best = u.groupby(["country", "wk"]).apply(lambda g: g.sort_values(["learners", "canonical_name"], ascending=[False, True], kind="stable")
                                         .canonical_name.iloc[0], include_groups=False)   # v24: ties by name, not input order
f.loc[u.index, "canonical_name"] = [best[(cc, wk)] for cc, wk in zip(u.country, u.wk)]
aligned = (u.canonical_name.values != f.loc[u.index, "canonical_name"].values).sum()

# ---- 2b. R6 for kept unit names under one ID (e.g. "RP musanze collage" / "RP Musanze College") ----
def ukey(n): return " ".join(sorted(set(key(n).replace("collage", "college").split()) - stop))
k_ = f[(f.id_kind != "") & (f.canonical_name != "")].copy()
k_["uk"] = [i + "|" + ukey(n) for i, n in zip(k_.institution_id, k_.canonical_name)]
bestu = k_.groupby("uk").apply(lambda g: g.groupby("canonical_name").learners.sum().sort_values(ascending=False).index[0], include_groups=False)
f.loc[k_.index, "canonical_name"] = k_.uk.map(bestu).values
# a kept unit name whose words contain (or are contained in) a more common name under the same ID takes that name
k_ = f.loc[k_.index]
for i, g in k_.groupby("institution_id"):
    names = g.groupby("canonical_name").learners.sum().sort_values(ascending=False)
    if len(names) < 2: continue
    ws_ = {n: set(ukey(n).split()) for n in names.index}
    remap = {}
    for n in names.index:
        for m in names.index:
            if m == n or names[m] < names[n] or m in remap: continue
            parent_name = o.at[i, "display_name"] if i in o.index else ""
            if m == parent_name or n == parent_name: continue   # never fold a unit into its parent's own name
            if ws_[n] and ws_[m] and (ws_[n] <= ws_[m] or ws_[m] <= ws_[n]):
                remap[n] = m; break
    for n, m in remap.items():
        f.loc[g.index[g.canonical_name == n], "canonical_name"] = m

# ---- 3. duplicate canonical names across IDs -> add the institution's country ----
ids = f[f.institution_id != ""].drop_duplicates("institution_id")[["institution_id", "canonical_name", "id_kind"]]
loc_cc = dict(zip(reg.local_id, reg.country))
def inst_country(i): return cname.get(o.at[i, "country_code"], "") if i in o.index else cname.get(loc_cc.get(i, ""), loc_cc.get(i, ""))
dup = ids.groupby("canonical_name").institution_id.nunique()
dup = set(dup[dup > 1].index)
mask = f.canonical_name.isin(dup) & (f.institution_id != "")
def where(n, i):   # country, or city + country when the same name repeats within one country
    same = ids[ids.canonical_name == n].institution_id
    if len({inst_country(j) for j in same}) < len(set(same)) and i in o.index: return f"{o.at[i, 'city']}, {inst_country(i)}"
    return inst_country(i)
f.loc[mask, "canonical_name"] = [f"{n} ({where(n, i)})" if where(n, i) else n for n, i in zip(f.loc[mask, "canonical_name"], f.loc[mask, "institution_id"])]

# ---- 4. labels and flags ----
norhed_ids = set(nh.institution_id)   # v23: no norhed_partner column; the pipeline sets the NORHED flag
f["suggestion"] = [f"{o.at[i,'display_name']} ({o.at[i,'city']}, {o.at[i,'country_code']}) [{i}]" if i else "" for i in f.suggestion_id]
f["ror_url"] = ["https://ror.org/" + i if k == "ROR" else "" for i, k in zip(f.institution_id, f.id_kind)]
f.to_csv(f"{W}/rules/final_pairs.csv", index=False)

# mapping per raw spelling
mp = raw.merge(f.drop(columns=["learners"]), on=["clean", "country"], how="left")
mp = mp.rename(columns={"raw": "raw_institution"})[["raw_institution", "country", "learners", "canonical_name", "institution_id", "id_kind",
                                                    "org_type", "status", "suggestion", "rule", "ror_url", "clean"]]
mp.to_csv(f"{OUT}/mapping_by_raw_spelling.csv", index=False)

# institutions list
inst = f[f.institution_id != ""].groupby(["institution_id", "id_kind"]).agg(
    canonical_name=("canonical_name", lambda s: Counter(s).most_common(1)[0][0]), org_type=("org_type", lambda s: Counter(s).most_common(1)[0][0]),
    learners=("learners", "sum"), spellings=("clean", "nunique"), user_countries=("country", lambda s: ";".join(sorted(set(s) - {""})))).reset_index()
inst["institution_country"] = inst.institution_id.map(inst_country)
inst.sort_values("learners", ascending=False).to_csv(f"{OUT}/institutions.csv", index=False)

# local-ID register with sources
src = res[res.outcome.isin(["NOT_IN_ROR", "TYPE"]) & (res.evidence == "web-searched")].assign(nk=lambda d: d["name"].map(key))
reg2 = reg.merge(src[["nk", "source", "evidence"]].drop_duplicates("nk"), left_on="name_key", right_on="nk", how="left").drop(columns="nk")
reg2["name"] = reg2.local_id.map(dict(zip(f.institution_id, f.canonical_name)))
reg2.loc[reg2.local_id.isin(norhed_ids), "source"] = "NORHED partner file"
reg2.loc[reg2.name_key.str.startswith("ministry of health"), "source"] = "rule R5: national Ministry of Health, one ID per country"
reg2 = reg2[reg2.local_id.isin(set(f.institution_id))]
reg2[["local_id", "name", "country", "source"]].to_csv(f"{OUT}/local_id_register.csv", index=False)

# ---- 5. summary ----
L = lambda d: int(d.learners.sum())
print("total learners", L(f), "(expected 9941) | spelling-country pairs", len(f))
s = f.assign(k=f.id_kind.replace("", "none")).groupby(["status", "k"]).agg(pairs=("clean", "size"), learners=("learners", "sum"))
print(s.to_string())
print("org_type:", f.groupby("org_type").learners.sum().sort_values(ascending=False).to_dict())
print("local IDs:", len(reg2), "| institutions with ID:", len(inst), "| uncoded names aligned:", aligned, "| duplicate names given a country:", sorted(dup))
