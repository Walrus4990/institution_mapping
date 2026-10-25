"""Step 11: typo-correction pass on top of the step-10 mapping (R13 in the rulebook).

Works only on rows still 'uncoded' or 'suggested'. Everything already final is left alone.
For each row, in the user's country only:
  A  exact     - spelling, after punctuation removal and typo correction, equals a ROR name
                 (display/label/alias, or the part before the first comma), or an already-coded
                 spelling; also compared with spaces removed ("Leadcity" = "Lead City").
  B  segment   - one part of the text (split on , ; / ( ) | - "at") is such a name.
  C  contained - a ROR name of 2+ words sits inside the text, preceded only by unit words
                 (faculty, department, college of ...) and followed only by places/unit words.
  D  fuzzy     - best score >= 92, 5+ points ahead of any other institution, and every
                 distinctive word matched both ways.
Suggested rows are confirmed only when a pass lands on the same ID; otherwise they stay suggested.
Safeguards: no change to rows the rules deliberately left uncoded (R2/R3, overrides);
a teaching-hospital spelling never lands on a non-hospital record; 'affiliated' texts are skipped.

Usage: step11_typo_pass.py MAPPING_XLSX ROR_DIR SETTINGS_JSON OUT_DIR
"""
import html, json, re, sys, unicodedata
from collections import defaultdict
from difflib import SequenceMatcher
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

MAP, ROR, SET, OUT = sys.argv[1:5]
st = json.load(open(SET))
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from fz import score

# ---------- normalisation and typo correction ----------
TYPO = {  # common misspellings of generic words (R13)
    "university": ["univeristy", "universty", "unversity", "univesity", "univercity", "uiniversity", "universiy",
                   "univerity", "universit", "universisty", "univerisity", "univrsity", "unniversity", "univeresity",
                   "universitiy", "univeersity", "unuversity", "univesrity", "universitty", "universtiy", "univ", "uni"],
    "college": ["collage", "colege", "collège", "colleg", "colledge", "collegue"],
    "institute": ["institue", "insitute", "instutute", "institude", "instiute", "institut", "inst"],
    "technology": ["technolgy", "techonology", "tecnology", "technlogy", "technoloy"],
    "polytechnic": ["polyetcnic", "polytecnic", "politechnic", "polythecnic", "polytechinic"],
    "sciences": ["scienses", "sceinces"], "science": ["sceince", "scince"],
    "nursing": ["nusring", "nurshing"], "hospital": ["hospitl", "hopital", "hosptal"],
    "teaching": ["teachng", "teching"], "federal": ["fedral", "feberal"], "medical": ["medial", "medicial"],
    "agriculture": ["agricultre", "agricuture"], "of": ["0f"],
}
TYPO_MAP = {w: right for right, wrongs in TYPO.items() for w in wrongs}

def base(s):
    s = html.unescape(str(s)).replace("&", " and ").lower()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"['’`]", "", s)
    return re.sub(r"[^0-9a-z]+", " ", s).strip()

def norm(s):
    w = [TYPO_MAP.get(t, t) for t in base(s).split()]
    if w and w[0] == "the":
        w = w[1:]
    return " ".join(w)

compact = lambda s: s.replace(" ", "")

# ---------- ROR index ----------
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
n = pd.read_csv(f"{ROR}/ror_names.csv", dtype=str, keep_default_na=False)

resolve = common.Ror(ROR).resolve   # was a 5th variant: required exactly one successor of any status

n["fid"] = n.ror_id.map(resolve)
n = n[n.fid.notna()]
n["cc"] = n.fid.map(o.country_code)
full = n[n.name_kind.isin(["display", "label", "alias"])].copy()
full["key"] = full.name.map(norm)
pre = full[full.name.str.contains(",")].copy()
pre["key"] = pre.name.str.split(",").str[0].map(norm)
names = pd.concat([full, pre])
names = names[names.key.str.len() > 2]

by_key = defaultdict(set)      # (cc, key) -> ids
by_compact = defaultdict(set)  # (cc, compact key) -> ids
names_cc = defaultdict(list)   # cc -> [(key, id)]
for k, cc, fid in zip(names.key, names.cc, names.fid):
    by_key[(cc, k)].add(fid); by_compact[(cc, compact(k))].add(fid); names_cc[cc].append((k, fid))
vocab_all = set(w for k in names.key for w in k.split())
vocab_cc = defaultdict(set)
for k, cc in zip(names.key, names.cc):
    vocab_cc[cc].update(w for w in k.split() if len(w) >= 5)

def fix_words(s, cc):
    """correct a word that exists nowhere in ROR to its single closest in-country ROR word (ratio >= .86)"""
    out = []
    for w in s.split():
        if len(w) >= 6 and w not in vocab_all:
            best = sorted(((SequenceMatcher(None, w, v).ratio(), v) for v in vocab_cc.get(cc, ()) if abs(len(v) - len(w)) <= 2), reverse=True)[:2]
            if best and best[0][0] >= 0.86 and (len(best) == 1 or best[0][0] - best[1][0] >= 0.04):
                w = best[0][1]
        out.append(w)
    return " ".join(out)

TYPE_MAP = common.ROR_TYPE
def org_type(rid):
    if rid in st["org_type_overrides"]:
        return st["org_type_overrides"][rid]
    for t in o.at[rid, "types"].split(";"):
        if t in TYPE_MAP:
            return TYPE_MAP[t]
    return ""

UNIT = set(st["unit_words"]) | {"faculty", "dept", "department", "of", "the", "and", "school", "college", "graduate",
                                "medicine", "medical", "pharmacy", "nursing", "sciences", "science", "health", "studies"}
STOP = set(st["coverage_stopwords"]) | {"university", "college", "institute", "school", "of", "the", "and", "state",
                                       "federal", "national", "hospital", "teaching", "centre", "center", "polytechnic"}

# ---------- mapping and already-coded spellings ----------
m = pd.read_excel(MAP, sheet_name="mapping", keep_default_na=False, dtype={"institution_id": str})
m["key"] = m.raw_institution.map(norm)
coded = m[(m.status == "final") & (m.institution_id != "")]
canon = coded.groupby("institution_id").canonical_name.agg(lambda s: common.shortest(s)).to_dict()
coded_key = defaultdict(set)
for k, cc, i in zip(coded.key, coded.country, coded.institution_id):
    coded_key[(cc, k)].add(i); coded_key[(cc, compact(k))].add(i)
cc_names = {cc.lower() for cc in o.country.unique()} | {"nigeria", "kenya", "ghana", "uganda", "ethiopia", "tanzania"}
cities = defaultdict(set)
for cc, c in zip(o.country_code, o.city):
    if c:
        cities[cc].add(norm(c))

def one(ids):
    return next(iter(ids)) if len(ids) == 1 else None

def place_or_unit(words, cc):
    rest = " ".join(words)
    for c in sorted(cities[cc] | cc_names, key=lambda x: (-len(x), x)):
        if c:
            rest = re.sub(rf"\b{re.escape(c)}\b", " ", rest)
    return all(w in UNIT or w in STOP or w in cc_names or len(w) <= 2 for w in rest.split())

def lookup(k, cc):
    ids = by_key.get((cc, k)) or by_compact.get((cc, compact(k)))
    if ids:
        return one(ids), "A exact (typo-corrected)"
    ids = coded_key.get((cc, k)) or coded_key.get((cc, compact(k)))
    if ids:
        return one(ids), "A same as a coded spelling"
    return None, ""

GENERIC = STOP | UNIT | set(st["generic_words"]) | set(st["subject_words"]) | {"technology", "research", "studies",
          "development", "university", "my", "our", "group", "society", "foundation", "organisation", "organization"}
place_words = defaultdict(set)
for cc_, c in zip(o.country_code, o.city):
    place_words[cc_].update(norm(c).split())
for cc_, c in zip(o.country_code, o.country):
    place_words[cc_].update(norm(c).split())
ccc = {}  # code -> country name words
for cc_, c in zip(o.country_code, o.country):
    ccc[cc_] = set(norm(c).split())

def distinctive(s, cc=""):
    return [w for w in s.split() if w not in GENERIC and w not in place_words.get(cc, ()) and len(w) > 2]

SMALL = set(st["unit_words"]) | set(st["subject_words"]) | {"faculty", "department", "dept", "of", "the", "and", "in", "at", "for",
         "graduate", "postgraduate", "studies", "medicine", "medical", "pharmacy", "nursing", "sciences", "science", "health"}

def tail_ok(words, cc, rid):
    """words around a matched name may only be unit words, the record's own city or the user's country"""
    city = o.at[rid, "city"] if rid in o.index else ""
    ok = SMALL | set(norm(city).split()) | ccc.get(cc, set())
    return all(w in ok for w in words)

def wsim(x, y):
    r = SequenceMatcher(None, x, y).ratio()
    return r >= 0.8 if abs(len(x) - len(y)) <= 1 else r >= 0.9

LITTLE = {"of", "the", "and", "in", "for", "at", "de", "la", "du", "da", "a"}
def covered(a, b, cc=""):
    wb = b.split()
    return all(any(wsim(x, y) for y in wb) for x in a.split() if x not in LITTLE and len(x) > 1)

def places_in(k, cc):
    return {w for w in k.split() if w in place_words.get(cc, ()) and w not in ccc.get(cc, set()) and w not in GENERIC}

def match(raw, cc):
    low = base(raw)
    if "affiliat" in low:
        return None, ""
    k = fix_words(norm(raw), cc)
    rid, how = lookup(k, cc)
    if rid:
        return rid, how
    # B segments
    segs = [fix_words(norm(p), cc) for p in re.split(r"[,;/()|]| - |–| at ", html.unescape(str(raw)), flags=re.I) if p.strip()]
    if len(segs) > 1:
        hits = {}
        for sgm in segs:
            r, _ = lookup(sgm, cc)
            if r:
                hits[sgm] = r
        others = [s for s in segs if s not in hits]
        if len(set(hits.values())) == 1:
            rid0 = next(iter(hits.values()))
            if all(tail_ok(s.split(), cc, rid0) for s in others):
                return rid0, "B part of the text"
    # C contained
    best = None
    for key, fid in names_cc.get(cc, ()):
        if len(key.split()) < 2 or not distinctive(key, cc) or key == k:
            continue
        mm = re.search(rf"(?:^| ){re.escape(key)}(?: |$)", k)
        if mm and (best is None or len(key) > len(best[0])):
            best = (key, fid, mm)
    if best:
        key, fid, mm = best
        same = {f for kk, f in names_cc[cc] if kk == key}
        before, after = k[:mm.start()].split(), k[mm.end():].split()
        units = {"faculty", "department", "dept", "school", "college", "campus", "centre", "center", "unit", "division"}
        after_ok = tail_ok(after, cc, fid) and (not after or after[0] in units or
                   all(w in set(norm(o.at[fid, "city"] if fid in o.index else "").split()) | ccc.get(cc, set()) for w in after))
        if len(same) == 1 and all(w in SMALL for w in before) and after_ok:
            return fid, "C name inside the text"
    # D strict fuzzy
    sc = defaultdict(float)
    kd = [w for w in k.split() if w not in GENERIC and len(w) > 2]   # names incl. places
    if not kd:
        return None, ""
    for key, fid in names_cc.get(cc, ()):
        if abs(len(key) - len(k)) > 15 or key[0] != k[0] and not set(kd) & set(key.split()):
            continue
        s = score(k, key)
        if s > sc[fid]:
            sc[fid] = s
            if s >= 92 and not (covered(k, key, cc) and covered(key, k, cc)):
                sc[fid] = 0
    top = sorted(sc.items(), key=lambda x: -x[1])[:2]
    if top and top[0][1] >= 92 and (len(top) == 1 or top[0][1] - top[1][1] >= 5):
        rid = top[0][0]
        own = set(norm(o.at[rid, "city"] if rid in o.index else "").split()) | {w for kk, f in names_cc[cc] if f == rid for w in kk.split()}
        if not places_in(k, cc) <= own:
            return None, ""
        rivals = {f for kk, f in names_cc[cc] if f != rid and all(any(wsim(x, y) for y in kk.split()) for x in kd) and score(k, kk) >= 88}
        if rivals:
            return None, ""
        return rid, "D close spelling (score %d)" % top[0][1]
    return None, ""

# ---------- apply ----------
skip_rules = re.compile(r"^R2 |^R3 |override|R7")
todo = m[m.status.isin(["uncoded", "suggested"]) & ~m.rule.str.contains(skip_rules)
         & ~m.org_type.isin(["NOT_APPLICABLE", "NOT_SPECIFIED"])].copy()
over = common.overrides()
res = []
for i, r in todo.iterrows():
    if f"{norm(r.raw_institution)}|{r.country}" in over:
        continue
    rid, how = match(r.raw_institution, r.country) if r.country else (None, "")
    if not rid:
        continue
    # v23: the LOCAL test comes first, so that a LOCAL ID is never looked up in ROR (crashed on new answers)
    if re.search(r"hospital|\bclinic", r.key) and not str(rid).startswith("LOCAL") and org_type(rid) != "HOSPITAL":
        continue
    if r.country == "GB" and rid in o.index and re.search(r"\bnhs\b|national health service", o.at[rid, "display_name"].lower()):
        rid, how = st["nhs"]["ror_id"], how + " -> NHS (R2)"
    if r.status == "suggested":
        sug = re.findall(r"\[([0-9a-zA-Z-]+)\]", r.suggestion)
        if rid in sug:
            res.append((i, rid, "confirmed suggestion: " + how))
    else:
        res.append((i, rid, how))

new = m.copy()
new["typo_pass"] = ""
for i, rid, how in res:
    new.at[i, "institution_id"] = rid
    new.at[i, "id_kind"] = "LOCAL" if str(rid).startswith("LOCAL") else "ROR"
    new.at[i, "canonical_name"] = canon.get(rid) or o.at[rid, "display_name"]
    new.at[i, "org_type"] = new.at[i, "org_type"] if str(rid).startswith("LOCAL") else (org_type(rid) or new.at[i, "org_type"])
    new.at[i, "status"] = "final"
    new.at[i, "rule"] = "R13 " + how
    new.at[i, "ror_url"] = "" if str(rid).startswith("LOCAL") else f"https://ror.org/{rid}"
    new.at[i, "typo_pass"] = "yes"
new.drop(columns=["key"]).to_csv(f"{OUT}/mapping_after_typo_pass.csv", index=False)

L = lambda d: int(d.learners.sum())
def summ(d, label):
    idd = d[d.institution_id != ""]
    print(f"{label}: rows with an ID {len(idd)} ({L(idd)} learners) | suggested {len(d[d.status=='suggested'])} | uncoded {len(d[d.status=='uncoded'])} ({L(d[d.status=='uncoded'])} learners)")
summ(m[m.status == "final"].assign(status="final").pipe(lambda d: pd.concat([d, m[m.status != "final"].assign(institution_id="")])), "before")
summ(new.assign(institution_id=new.institution_id.where(new.status == "final", "")), "after ")
print(new[new.typo_pass == "yes"].rule.str.replace(r" \(score \d+\)", "", regex=True).value_counts().to_string())
