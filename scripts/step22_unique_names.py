"""Step 22: unique-name rule (client, 16 Oct) - replaces the country rule for non-government bodies.
High confidence: the cleaned spelling equals the name (display, label, alias, or the part before a comma)
of exactly ONE active ROR record worldwide -> code to it, wherever it is (study abroad, distance, online).
Shared name (2+ records): country rule stays (user's country record, else uncoded). Close spellings abroad: never.
Government bodies keep rule 4 (a body named abroad = the user's own country's body).
Earlier client decisions taken under the country rule are flipped so the rules stay reproducible
(Bayero University KE, Hubei University of Medicine NP, International Blantyre Cancer Centre IN).
Usage: step22_unique_names.py MAPPING_CSV ROR_DIR SETTINGS_JSON OUT_CSV"""
import html, json, re, sys, unicodedata
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

M, ROR, SET, OUT = sys.argv[1:5]
TYPO = {"univeristy": "university", "universty": "university", "unversity": "university", "univesity": "university",
        "univ": "university", "universiti": "university", "universitas": "university", "universitat": "university",
        "universidad": "university", "universidade": "university", "universite": "university", "universita": "university",
        "collage": "college", "colledge": "college", "institue": "institute", "centre": "center", "the": ""}
TYPE = common.ROR_TYPE

def norm(s):
    s = html.unescape(str(s)).replace("&", " and ").lower()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"['’`.]", "", s)
    return " ".join(x for x in (TYPO.get(t, t) for t in re.sub(r"[^0-9a-z]+", " ", s).split()) if x)

o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False)
o = o[o.status == "active"].set_index("ror_id")
n = pd.read_csv(f"{ROR}/ror_names.csv", dtype=str, keep_default_na=False)
n = n[n.ror_id.isin(o.index) & n.name_kind.isin(["display", "label"])]   # aliases are too loose (Kings college -> a Thai university)
n["key"] = n.name.map(norm)
pre = n[n.name.str.contains(",")].copy()
pre["key"] = pre.name.str.split(",").str[0].map(norm)
exact = pd.concat([n, pre]).groupby("key").ror_id.agg(lambda s: sorted(set(s))).to_dict()
# word order (client, 16 Oct: "Cambridge University" = "University of Cambridge"): same words as one display/label name
STOPW = {"of", "the", "and", "at", "in", "for", "de", "du", "la", "le", "des", "del", "di", "da", "do", "y", "et"}
wset = lambda k: frozenset(w for w in k.split() if w not in STOPW)
# only for universities and colleges, only against the English display name, only the spelling as given (no
# country/city stripped): looser word sets matched the wrong body ("Enterprise Development Centre", "Universidad de Tennessee")
allk = n[n.name_kind == "display"]
worder = allk.groupby(allk.key.map(wset)).ror_id.agg(lambda s: sorted(set(s))).to_dict()

st = json.load(open(SET))   # read only. The Bayero (KE) override withdrawn here is marked withdrawn_by=step22 in ledger.csv

m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
typ = common.coded_lookups(m)[1]
# Bayero University (KE): earlier client "uncoded" decision is no longer an override; the rules decide
for i in m[(m.raw_institution.str.lower() == "bayero university") & (m.country == "KE") & (m.institution_id == "")].index:
    m.at[i, "status"] = "uncoded"; m.at[i, "rule"] = "close spelling of a ROR record abroad (Bayero University Kano) -> uncoded"
todo = m[(m.institution_id == "") & ~m.org_type.isin(["NOT_APPLICABLE", "NOT_SPECIFIED"])
         & ((m.status == "uncoded") | m.rule.str.contains("override"))]
GENERIC = set("""university universities college institute institution school academy faculty hospital clinic medical medicine
research center health clinical organization organisation national state international city observatory management
child children adolescent mental agriculture agricultural science sciences technology applied of and for in at de la
general community public private central federal regional district specialist teaching training studies development
government governmental graduate postgraduate degree""".split())
# client 16 Oct: names that occur a lot (European University, Southwest University, University of Technology and
# Business) are not unique even if ROR holds one record. A name is specific only if it has a proper-name word
# (a place, a person, a coined name, a subject: Witwatersrand, Munich, Kenyatta, Nehru, Migration).
DESCRIPTIVE = set("""north south east west northern southern eastern western northeast northwest southeast southwest
central european europe africa african asian asia american america arab arabian international global world open modern
new royal metropolitan christian catholic islamic adventist methodist baptist evangelical evangel presbyterian lutheran
anglican technical polytechnic business management technology tourism economics law arts languages language normal
multimedia unity victoria women womens people peoples peace hope grace faith mercy liberal free united first""".split())
def specific(k):
    words = [w for w in k.split() if w not in ("of", "and", "for", "in", "at", "the", "de", "la")]
    return bool(set(words) - GENERIC - DESCRIPTIVE)
# a same-name institution exists in the user's country but is not in ROR (found in the data or known)
# a same-name institution exists in the user's country but is not in ROR (ledger batch not_unique_16oct)
NOT_UNIQUE = {(r.clean, r.country): r.note for r in common.ledger("not_unique_16oct").itertuples(index=False)}
m["unique_16_oct"] = ""
COUNTRY_WORDS = {norm(c) for c in o.country.unique()} | {"uk", "usa", "us", "ksa", "uae"}
def variants(raw):
    """the spelling as given, without brackets, and without a trailing country or city ("University of Leicester, UK")"""
    base = norm(re.sub(r"\([^)]*\)", " ", raw))
    out = [norm(raw), base]
    parts = [norm(p) for p in re.split(r"[,/]", re.sub(r"\([^)]*\)", " ", raw)) if norm(p)]
    if len(parts) > 1 and all(p in COUNTRY_WORDS or p in CITY_WORDS for p in parts[1:]):
        out.append(parts[0])
    w = base.split()
    while len(w) > 2 and (w[-1] in COUNTRY_WORDS or w[-1] in CITY_WORDS or " ".join(w[-2:]) in COUNTRY_WORDS):
        w = w[:-2] if " ".join(w[-2:]) in COUNTRY_WORDS else w[:-1]
        out.append(" ".join(w))
    return list(dict.fromkeys(out))
CITY_WORDS = {norm(c) for c in o.city.unique() if c}
for i, r in todo.iterrows():
    k, ids = norm(r.raw_institution), []
    how = "only ROR record with this name worldwide"
    for v in variants(r.raw_institution):
        if exact.get(v):
            k, ids = v, exact[v]
            break
    else:
        for v in dict.fromkeys([norm(r.raw_institution), norm(re.sub(r"\([^)]*\)", " ", r.raw_institution))]):
            if ({"university", "college"} & set(v.split())) and worder.get(wset(v)):
                k, ids, how = v, worder[wset(v)], "only ROR record with these words worldwide (word order)"
                break
    if len(k.split()) < 2 or len(ids) != 1:      # one-word answers and shared names: not unique enough
        continue
    if not specific(k) or (k, r.country) in NOT_UNIQUE:   # generic or common names are not unique, however rare in ROR
        continue
    rid = ids[0]
    if r.country and o.at[rid, "country_code"] == r.country:
        continue                                  # in-country exact matches were decided by the earlier steps
    if "government" in o.at[rid, "types"]:
        continue                                  # rule 4: government bodies abroad -> user's own country's body
    m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = "ROR"; m.at[i, "ror_url"] = f"https://ror.org/{rid}"
    m.at[i, "canonical_name"] = o.at[rid, "display_name"]
    m.at[i, "org_type"] = next((TYPE[x] for x in o.at[rid, "types"].split(";") if x in TYPE), "") or typ.get(rid, "")
    m.at[i, "status"] = "final"
    m.at[i, "rule"] = f"16 Oct unique name: {how} ({o.at[rid, 'country_code']})"
    m.at[i, "unique_16_oct"] = "yes"
# same test for local IDs (verified unique organisations not in ROR): exact name of exactly one local ID
loc = m[(m.id_kind == "LOCAL") & (m.status == "final")]
lname = loc.groupby(loc.canonical_name.map(norm)).institution_id.agg(lambda s: sorted(set(s))).to_dict()
lcanon = loc.groupby("institution_id").canonical_name.first().to_dict()
for i, r in m[(m.status == "uncoded") & (m.institution_id == "")].iterrows():
    k = norm(r.raw_institution)
    ids = lname.get(k, [])
    if len(ids) != 1 or len(k.split()) < 2 or not specific(k):
        continue
    lid = ids[0]
    if loc[loc.institution_id == lid].org_type.iloc[0] == "GOVERNMENT":
        continue
    m.at[i, "institution_id"] = lid; m.at[i, "id_kind"] = "LOCAL"; m.at[i, "canonical_name"] = lcanon[lid]
    m.at[i, "org_type"] = loc[loc.institution_id == lid].org_type.iloc[0]; m.at[i, "status"] = "final"
    m.at[i, "rule"] = "16 Oct unique name: only local ID with this name"; m.at[i, "unique_16_oct"] = "yes"
m.to_csv(OUT, index=False)
x = m[m.unique_16_oct == "yes"]
print("coded", len(x), "| learners", x.learners.sum())
