import re, sys
from collections import defaultdict
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

W, ROR_DIR = sys.argv[1:3]
sp = pd.read_csv(f"{W}/spellings.csv", keep_default_na=False)
sc = pd.read_csv(f"{W}/spelling_country.csv", keep_default_na=False)
rn = pd.read_csv(f"{W}/ror_names_clean.csv", dtype=str, keep_default_na=False)
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
m2 = pd.read_csv(f"{W}/matched_step2.csv", keep_default_na=False)
r2 = pd.read_csv(f"{W}/review_flags_step2.csv", keep_default_na=False)
active = set(o.index[o.status == "active"])

resolve = common.Ror(ROR_DIR).resolve

def key(s):  # punctuation-insensitive word string, used only for containment / acronym lookup
    return re.sub(r"\s+", " ", re.sub(r"[^0-9a-z]+", " ", s)).strip()

done = set(m2.clean) | set(r2.clean)
todo = sp[~sp.clean.isin(done) & (sp.clean != "")]
ucountries = sc[sc.country != ""].groupby("clean")["country"].apply(set).to_dict()

# ---------- 3.1 contained names ----------
nm = rn[rn.name_kind.isin(["display", "label"])].copy()
nm["key"] = nm.clean.map(key)
nm = nm[nm.key.str.count(" ") >= 1]
name_ids = defaultdict(set)
for k, rid in zip(nm.key, nm.ror_id):
    f = resolve(rid)
    if f:
        name_ids[k].add(f)
maxlen = max(k.count(" ") + 1 for k in name_ids)

# families of records that differ only by a city ("Federal University of Technology Akure/Minna/…")
city_key = {rid: key(o.at[rid, "city"].lower()) for rid in active}
family = defaultdict(set)  # base key -> set of cities used by siblings
for k, ids in name_ids.items():
    for rid in ids:
        ck = city_key.get(rid, "")
        if ck and k.endswith(" " + ck):
            family[(k[: -len(ck) - 1], o.at[rid, "country_code"])].add(ck)

def spans(text):
    t = text.split()
    found = []
    for n in range(min(maxlen, len(t)), 1, -1):
        for i in range(len(t) - n + 1):
            k = " ".join(t[i:i + n])
            if k in name_ids and not any(i < e and i + n > s for s, e, _ in found):
                found.append((i, i + n, k))
    return sorted(found)

GENERIC = set("""university universities universite universidad universidade universitas college colleges institute institut instituto institution
school academy centre center national state federal regional international public private medical medicine health sciences science
technology technological technical research studies study education educational teaching hospital hospitals of and the for in on at de la du des
management agriculture agricultural applied polytechnic nursing pharmacy open catholic christian islamic methodist baptist adventist community
development ministry department council authority commission board agency office service services general central city africa african american
european asian arts business law engineering humanities social economic economics environmental training professional higher advanced allied
women memorial new modern global world foundation trust society association network specialist specialized referral district county unit
graduate postgraduate post faculty clinical laboratory laboratories system""".split())

def generic(nk):
    return all(w in GENERIC for w in nk.split())

def delimited(clean_text, nk, s):
    """True if span starts the text or follows punctuation in the cleaned (punctuation-keeping) text"""
    if s == 0:
        return True
    words = key(clean_text).split()
    before = " ".join(words[:s])
    # find the matching position in the punctuation-keeping text
    pat = r"\W+".join(map(re.escape, before.split())) + r"(\W+)" + r"\W+".join(map(re.escape, nk.split()))
    mm = re.search(pat, clean_text)
    return bool(mm and re.search(r"[,;:/()\-|]", mm.group(1)))

UNIT = {"department", "dept", "faculty", "school", "college", "centre", "center", "institute", "unit", "division", "campus",
        "laboratory", "lab", "programme", "program", "hospital", "clinic", "library", "office", "directorate", "the"}

def boundaries_ok(clean_text, k, s, e):
    """the matched name must stand on its own: not glued to other name words before or after it"""
    w = k.split()
    tail = w[e:e + 1]
    if tail and tail[0] in {"of", "for", "and", "in", "de"} and not delimited_after(clean_text, w, e):
        return False
    if s == 0 or delimited(clean_text, " ".join(w[s:e]), s):
        return True
    return bool(UNIT & set(w[:s]))

def delimited_after(clean_text, w, e):
    pat = r"\W+".join(map(re.escape, w[:e])) + r"(\W+)" + re.escape(w[e])
    mm = re.search(pat, clean_text)
    return bool(mm and re.search(r"[,;:/()\-|]", mm.group(1)))

def types(f): return o.at[f, "types"].split(";")
def parent_uni(f):
    ps = [x for x in o.at[f, "parent_ids"].split(";") if x in active]
    if len(ps) == 1 and "education" in types(ps[0]) and not {"education", "healthcare"} & set(types(f)):
        return ps[0]
    return None

contained, review = [], []
for _, r in todo.iterrows():
    c, U = r.clean, ucountries.get(r.clean, set())
    k = key(c)
    sps = [x for x in spans(k) if any(len(t) > 1 for t in x[2].split())
           and (not generic(x[2]) or delimited(c, x[2], x[0])) and boundaries_ok(c, k, x[0], x[1])]
    if not sps:
        continue
    picks = []
    for s, e, nk in sps:
        ids = name_ids[nk]
        inside = sorted(i for i in ids if o.at[i, "country_code"] in U)
        if not U and len(ids) == 1:   # v24, rule 5.1: learners without a country keep the match (one record worldwide)
            inside = sorted(ids)
        picks.append((nk, s, e, inside, ids))
    insts = {(p[3] or list(p[4]))[0] for p in picks if len(p[3]) == 1 or (not p[3] and len(p[4]) == 1)}
    # a unit named together with its own parent university -> the parent
    insts = {parent_uni(i) if parent_uni(i) in insts else i for i in insts}
    if len(insts) > 1:
        review.append((c, "yes", "text names more than one institution", ";".join(sorted(insts))))
        continue
    nk, s, e, inside, ids = max(picks, key=lambda p: p[2] - p[1])
    left = k.split()[:s] + k.split()[e:]
    if len(inside) == 1:
        fid = inside[0]
        if parent_uni(fid) and len(picks) > 1:
            fid = parent_uni(fid)
        cc = o.at[fid, "country_code"]
        sibs = family.get((nk, cc), set())
        if sibs and city_key.get(fid, "") not in left:
            review.append((c, "", "name has campuses in other cities", fid))
        elif "hospital" in left and "healthcare" not in types(fid):
            review.append((c, "", "teaching hospital: use hospital record, not university", fid))
        elif len(ids) > 1 and U - {cc}:
            review.append((c, "", "users in several countries; same name exists elsewhere", ";".join(sorted(ids))))
        else:
            contained.append((c, "", fid, "contained"))
    elif len(inside) > 1:
        review.append((c, "", "contained name matches several institutions in country", ";".join(sorted(inside))))
    # name only found in other countries: leave for the fuzzy step

cdone = {x[0] for x in contained} | {x[0] for x in review}

# ---------- 3.2 acronyms ----------
NON = {"na", "n a", "nil", "none", "no", "non", "nan", "null", "self", "nill", "nothing", "not", "yes", "student", "private", "test"}
ac = rn[rn.name_kind == "acronym"].copy()
ac["k"] = ac.clean.map(lambda s: re.sub(r"[^0-9a-z]", "", s))
acr = defaultdict(set)
for k, rid in zip(ac.k, ac.ror_id):
    f = resolve(rid)
    if f and len(k) >= 2:
        acr[k].add(f)

acro = []
for _, r in todo[~todo.clean.isin(cdone)].iterrows():
    c = r.clean
    if key(c) in NON or " " in key(c) and len(key(c).replace(" ", "")) > 8:
        continue
    k = re.sub(r"[^0-9a-z]", "", c)
    if k not in acr:
        continue
    U = sc[(sc.clean == c) & (sc.country != "")].sort_values("learners", ascending=False).country.tolist()
    ok, unclear = {}, []
    for cc in U:
        hit = [i for i in acr[k] if o.at[i, "country_code"] == cc]
        if len(hit) == 1:
            ok[cc] = hit[0]
        elif len(hit) > 1:
            unclear.append(cc)
    if ok and len(set(ok.values())) == 1 and not unclear and len(ok) == len(U):
        acro.append((c, "", next(iter(ok.values())), "acronym+country"))
    else:
        if len(ok) and len(U) > 1:
            for cc, f in ok.items():
                acro.append((c, cc, f, "acronym+country"))
        elif len(ok) == 1:
            acro.append((c, "", next(iter(ok.values())), "acronym+country"))
        if unclear:
            ids = {i for i in acr[k] if o.at[i, "country_code"] in unclear}
            review.append((c, "", "acronym fits several institutions in country " + ",".join(unclear), ";".join(sorted(ids))))

m3 = pd.DataFrame(contained + acro, columns=["clean", "country", "institution_id", "method"])
# roll research units up to their parent university (both steps)
def roll(df):
    df["rolled_up_from"] = df.institution_id.map(lambda f: f if parent_uni(f) else "")
    df["institution_id"] = df.institution_id.map(lambda f: parent_uni(f) or f)
    return df
m3 = roll(m3)
m2r = roll(m2.copy()); m2r.to_csv(f"{W}/matched_step2.csv", index=False)
print("rolled up to parent university: step2", (m2r.rolled_up_from!="").sum(), "| step3", (m3.rolled_up_from!="").sum())
for _, r in pd.concat([m2r, m3])[lambda d: d.rolled_up_from != ""].iterrows():
    print("   ", o.at[r.rolled_up_from, "display_name"], "->", o.at[r.institution_id, "display_name"])
m3 = m3.merge(sp[["clean", "user_count", "example_raw_spelling", "user_countries"]], on="clean")
m3.to_csv(f"{W}/matched_step3.csv", index=False)
rv = pd.DataFrame(review, columns=["clean", "multi", "reason", "candidate_ids"]).merge(sp[["clean", "user_count", "user_countries", "example_raw_spelling"]], on="clean")
rv.to_csv(f"{W}/review_flags_step3.csv", index=False)

def lab(f): return f"{o.at[f,'display_name']} ({o.at[f,'city']}, {o.at[f,'country_code']})"
print("spellings considered:", len(todo))
for meth, g in m3.groupby("method"):
    print(f"{meth}: {g.clean.nunique()} spellings, {g.drop_duplicates('clean').user_count.sum()} learners, {(g.country!='').sum()} country rows")
print("email_domain: 0 (no email column)")
print("review:", len(rv), "learners", rv.user_count.sum())
print(rv.reason.str.replace(r"'.*'", "X", regex=True).str.replace(r"country [A-Z,]+", "country", regex=True).value_counts().to_string())
left = todo[~todo.clean.isin(set(m3.clean) | set(rv.clean))]
print("still unmatched:", len(left), "learners", left.user_count.sum())
for meth in ["contained", "acronym+country"]:
    g = m3[m3.method == meth]
    print(f"\n{meth} examples:")
    for _, r in g.sample(min(12, len(g)), random_state=4).iterrows():
        print(f"  {r.example_raw_spelling!r} ({r.country or r.user_countries}) -> {lab(r.institution_id)}")
print("\nreview examples (top by learners):")
for _, r in rv.sort_values("user_count", ascending=False).head(15).iterrows():
    print(f"  {r.example_raw_spelling!r} ({r.user_countries},{r.user_count}) | {r.reason} | " + " / ".join(lab(i) for i in r.candidate_ids.split(";")[:2]))
