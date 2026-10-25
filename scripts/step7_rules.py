"""Step 7: apply the rulebook (settings.json + research.csv) to a set of spellings.
Output: one row per (spelling, user country) with institution_id, id_kind, canonical_name, org_type, rule, pending.
Usage: step7_rules.py WORKDIR ROR_DIR CLEANS_FILE OUT_CSV   (CLEANS_FILE: csv with column 'clean')"""
import json, re, sys
from collections import defaultdict
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

W, ROR_DIR, CLEANS, OUT = sys.argv[1:5]
S = json.load(open(f"{W}/rules/settings.json"))
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
rn = pd.read_csv(f"{W}/ror_names_clean.csv", dtype=str, keep_default_na=False)
sp = pd.read_csv(f"{W}/spellings.csv", keep_default_na=False).set_index("clean")
sc = pd.read_csv(f"{W}/spelling_country.csv", keep_default_na=False)
cand = pd.read_csv(f"{W}/candidates_step5.csv", keep_default_na=False).set_index("clean")
res = pd.read_csv(f"{W}/rules/research.csv", keep_default_na=False)
import os
if os.path.exists(f"{W}/rules/research_deepdive.csv"):   # deep dive (15 Oct) adds/overrides records
    dd = pd.read_csv(f"{W}/rules/research_deepdive.csv", keep_default_na=False)
    res = pd.concat([res[~res.clean.isin(set(dd.clean))], dd])
res = res.set_index("clean")
m2 = pd.read_csv(f"{W}/matched_step2.csv", keep_default_na=False)
done_cc = m2[m2.country != ""].groupby("clean").country.apply(set).to_dict()
nh = pd.read_csv(f"{W}/norhed.csv", dtype=str, keep_default_na=False)
todo_df = pd.read_csv(CLEANS, keep_default_na=False)
todo = todo_df.clean.tolist()
force_of = dict(zip(todo_df.clean, todo_df.force_type)) if "force_type" in todo_df else {}

key = common.key

active = set(o.index[o.status == "active"])
resolve = common.Ror(ROR_DIR).resolve
cc_of = lambda i: o.at[i, "country_code"]
types = lambda i: [t for t in o.at[i, "types"].split(";") if t]
cname = dict(zip(o.country_code, o.country))
code_of_country = {v.lower(): k for k, v in cname.items()}

name_idx, acr_idx = defaultdict(set), defaultdict(set)
for i, c, kind in zip(rn.ror_id, rn.clean, rn.name_kind):
    f = resolve(i)
    if not f: continue
    if kind == "acronym": acr_idx[re.sub(r"[^0-9a-z]", "", c)].add(f)
    else:
        name_idx[key(c)].add(f)
        if "(" in c: name_idx[key(re.sub(r"\(.*?\)", " ", c))].add(f)
        if kind in ("display", "label") and "," in c and len(c.split(",")[0].split()) >= 2: name_idx[key(c.split(",")[0])].add(f)
id_tokens = defaultdict(set)   # words of official names (display + label) only
for i_, c_, kind_ in zip(rn.ror_id, rn.clean, rn.name_kind):
    if kind_ in ("display", "label"): id_tokens[i_] |= set(key(re.sub(r"\(.*?\)", " ", c_)).split())
country_phr = sorted({key(v) for v in cname.values() if v}, key=lambda x: (-len(x), x))
def strip_countries(k):
    for ph in country_phr:
        k = re.sub(rf"\b{re.escape(ph)}\b", " ", k)
    return re.sub(r"\s+", " ", k).strip()
ids_by_cc = defaultdict(list)
for i_ in active: ids_by_cc[cc_of(i_)].append(i_)
ucs = sc.groupby("clean").country.apply(list).to_dict()
learners = sp.user_count.to_dict()

def kw_type(text):
    t = key(text)
    for pat, typ in S["name_keywords"]:
        if re.search(pat, t): return typ
    return ""

def org_type(i, name):
    if i in S["org_type_overrides"]: return S["org_type_overrides"][i]
    t = next((common.ROR_TYPE[x] for x in types(i) if x in common.ROR_TYPE), "")   # first ROR type that maps
    t2 = kw_type(name)
    if t == "HOSPITAL" and t2 == "TEACHING_HOSPITAL": return t2
    return t or t2

def allowed(i, cc):
    if not cc or cc_of(i) == cc: return True
    t = set(types(i))
    if i in S["international"]["ror_ids"] or (t & set(S["international"]["ror_types"]) and not t & {"education", "healthcare"}): return True
    return any(i == e["ror_id"] and cc in e["countries"] for e in S["country_exceptions"])

def tidy(clean):
    raw = str(sp.at[clean, "example_raw_spelling"]) if clean in sp.index else clean
    raw = re.sub(r"\s+", " ", raw).strip(" .,;-")
    return raw.title() if raw.isupper() or raw.islower() else raw

def unit_name(clean, i):
    return o.at[i, "display_name"]   # unit naming (R1 named colleges/campuses) is applied in step 8 for all ROR rows

# local-ID register (permanent, rulebook 7.5); NORHED partners not in ROR are LOCAL-0001..0005
REG = common.Register(f"{W}/rules/local_ids.csv")
norhed_local = set(nh.institution_id[nh.institution_id.str.startswith("LOCAL")])
def local_id(name, cc):
    return REG.issue(name, cc, source="rules engine (step 7)")

# learners per researched organisation name (all spellings that research maps to that name)
res_name_learners = defaultdict(int)
for c, r in res.iterrows():
    if r["name"]: res_name_learners[key(r["name"])] += learners.get(c, 0)

def in_country_alt(clean, cc):
    if clean not in cand.index: return None
    best = []
    for j in (1, 2, 3):
        i = cand.at[clean, f"c{j}_id"] if f"c{j}_id" in cand.columns else ""
        if i and cc_of(i) == cc and float(cand.at[clean, f"c{j}_score"] or 0) >= S["fuzzy_in_country_alternative"]:
            best.append((float(cand.at[clean, f"c{j}_score"]), i))
    return max(best)[1] if best else None

def fuzzy_accept(clean, cc):
    if clean not in cand.index: return None
    sc_ = sorted([(float(cand.at[clean, f"c{j}_score"] or 0), cand.at[clean, f"c{j}_id"]) for j in (1, 2, 3)
                  if cand.at[clean, f"c{j}_id"] and cc_of(cand.at[clean, f"c{j}_id"]) == cc], reverse=True)
    if sc_ and sc_[0][0] >= S["fuzzy_accept"]["min_score"] and (len(sc_) == 1 or sc_[0][0] - sc_[1][0] >= S["fuzzy_accept"]["margin"]):
        return sc_[0][1]
    return None

def out(kind="", i="", name="", typ="", rule="", pending=False, suggestion=""):
    return dict(id_kind=kind, institution_id=i, canonical_name=name, org_type=typ, rule=rule, pending=pending, suggestion_id=suggestion)

def ror(i, clean, rule, typ=None, cc=""):
    if cc == S["nhs"]["country"] and any(re.search(p, key(o.at[i, "display_name"])) for p in S["nhs"]["patterns"]):
        i = S["nhs"]["ror_id"]; rule = "P5/R2 NHS"
    n = unit_name(clean, i)
    return out("ROR", i, n, typ or org_type(i, n), rule)

def named_not_in_ror(name, cc, typ, verified, n_learn, rule, searched=False):
    if REG.find(name, cc) in norhed_local:   # NORHED partner not in ROR
        return out("LOCAL", REG.find(name, cc), name, typ, rule + " (NORHED local ID)")
    if verified and n_learn >= S["local_min_learners"]:
        return out("LOCAL", local_id(name, cc), name, typ, rule)
    need = n_learn >= S["local_min_learners"] and not verified and not searched
    return out("", "", name, typ, rule + (" (needs online search)" if need else (" (searched, not found)" if searched and not verified else "")), pending=need)

def decide(clean, cc):
    k = key(clean)
    if clean in S["generic_keep_type_no_name"]: return out(typ=kw_type(clean), rule="R4 generic, type kept")
    if any(re.search(p_, k) for p_ in S["not_applicable_patterns"]): return out(typ="NOT_APPLICABLE", rule="R4 no-affiliation phrase")
    if clean in S["uncoded_no_search"]: return out(name=tidy(clean), typ=kw_type(clean), rule="R4 unnamed but specific -> uncoded")
    # R6 spelling clusters (named organisations with many spellings)
    for cl in S["name_clusters"]:
        if re.search(cl["pattern"], k):
            n = cl["name"]; nl = sum(v for c_, v in learners.items() if re.search(cl["pattern"], key(c_)))
            hit = [i for i in name_idx.get(key(n), ()) if allowed(i, cc)]
            if len(hit) == 1: return ror(hit[0], clean, "R6 cluster", cl["org_type"], cc)
            return named_not_in_ror(n, cl.get("country") or "", cl["org_type"], cl.get("verified", False), nl, "R6 cluster")
    # R4 generic answers
    for typ, lst in S["generic_exact"].items():
        if typ.startswith("_"): continue
        if re.sub(r"\s+", " ", clean).strip() in lst: return out(typ=typ, rule="R4 generic")
    # R5 Ministry of Health per country
    stripped = " ".join(w for w in strip_countries(k).split() if w != "the")
    for g, conf in S["per_country_generic"].items():
        if g.startswith("_") or stripped != g: continue
        if not cc: return out(typ=conf["org_type"], name=tidy(clean), rule="R5 MoH, no country")
        hits = [i for i in sorted(active) if cc_of(i) == cc and "government" in types(i) and key(o.at[i, "display_name"]).startswith(g)]
        hits.sort(key=lambda i: (len(o.at[i, "display_name"]), i))
        if not hits:   # v23: the national ministry under a 'Federal' name (Ethiopia: Federal Ministry of Health; rule 6.5)
            hits = sorted((i for i in active if cc_of(i) == cc and "government" in types(i) and key(o.at[i, "display_name"]).startswith("federal " + g)),
                          key=lambda i: (len(o.at[i, "display_name"]), i))
        if hits: return out("ROR", hits[0], o.at[hits[0], "display_name"], conf["org_type"], "R5 MoH ROR")
        n = conf["local_name"].format(country=cname.get(cc, cc))
        return out("LOCAL", local_id(n, cc), n, conf["org_type"], "R5 MoH local")
    # R2 NHS
    if cc == S["nhs"]["country"] and any(re.search(p, k) for p in S["nhs"]["patterns"]):
        i = S["nhs"]["ror_id"]; return out("ROR", i, o.at[i, "display_name"], org_type(i, o.at[i, "display_name"]), "R2 NHS")
    force = None
    # R1 teaching hospitals
    if "teaching" in k.split() and "hospital" in k.split():
        force = "TEACHING_HOSPITAL"
        own = [i for i in name_idx.get(k, ()) if cc_of(i) == cc and "healthcare" in types(i)]
        if len(own) == 1: return out("ROR", own[0], o.at[own[0], "display_name"], force, "R1 TH own ROR")
        words = k.split("teaching hospital")[0].split()
        while len(words) >= 2:
            unis = [i for i in name_idx.get(" ".join(words), ()) if cc_of(i) == cc and "education" in types(i)]
            if len(unis) == 1:
                u = o.at[unis[0], "display_name"]
                if ((o.display_name == u).sum() > 1 or key(o.at[unis[0], "city"]) in k) and key(o.at[unis[0], "city"]) not in key(u): u += " " + o.at[unis[0], "city"]
                return out("ROR", unis[0], u + " Teaching Hospital", force, "R1 TH -> university ID")
            words = words[:-1]
    # research record
    if clean in res.index:
        r = res.loc[clean]
        verified = r.evidence == "web-searched"
        searched = r.evidence in ("web-searched", "searched, not found")
        if r.outcome == "SUGGEST":
            i = r.ror_id
            return out(name=tidy(clean), typ=force or org_type(i, o.at[i, "display_name"]), rule=f"deep dive (suggested): {r.note}", suggestion=i)
        if r.outcome == "ROR":
            i = resolve(r.ror_id) or r.ror_id
            if allowed(i, cc):
                o_ = ror(i, clean, f"research ({r.evidence})", force, cc)
                if r["name"]:
                    o_["canonical_name"] = r["name"]; o_["org_type"] = force or kw_type(r["name"]) or o_["org_type"]
                return o_
            alt = in_country_alt(clean, cc)
            if alt: return ror(alt, clean, "R2 in-country alternative", force, cc)
            return out(name=tidy(clean), typ=force or kw_type(clean), rule="R2 research match in other country -> uncoded")
        if r.outcome == "NOT_IN_ROR":
            if cc and r.country and cc != r.country:
                return out(name=r["name"], typ=force or r.org_type or kw_type(r["name"]), rule="R2 not-in-ROR org in other country -> uncoded")
            return named_not_in_ror(r["name"], r.country, force or r.org_type or kw_type(r["name"]), verified, res_name_learners[key(r["name"])], "R5 not in ROR", searched)
        if r.outcome == "TYPE" and r.org_type in ("NOT_APPLICABLE", "NOT_SPECIFIED"):
            return out(typ=r.org_type, rule="research: no organisation")
        if r.outcome == "TYPE":
            n = r["name"] or tidy(clean)
            if cc and r.country and cc != r.country:
                return out(name=n, typ=force or r.org_type, rule="R2 named org in other country -> uncoded")
            hit = [i for i in name_idx.get(key(n), ()) if allowed(i, cc)]
            if len(hit) == 1: return ror(hit[0], clean, "research name in ROR", force or r.org_type, cc)
            nl = res_name_learners[key(n)] if r["name"] else learners.get(clean, 0)
            return named_not_in_ror(n, r.country if r["name"] else cc, force or r.org_type, verified, nl, f"R0 type {r.org_type}", searched)
        # UNKNOWN
        if verified: return out(name=tidy(clean), typ=force or kw_type(clean), rule="searched, not identified -> uncoded")
    # R1 unit roll-up: "<unit>, <university>" where one part is exactly one in-country university and the others are units
    parts = [key(x) for x in re.split(r"[,/;()|]| - ", clean) if key(x)]
    if len(parts) > 1:
        hit = {i for p_ in parts for i in name_idx.get(p_, ()) if cc_of(i) == cc and "education" in types(i)}
        rest = [p_ for p_ in parts if not any(cc_of(i) == cc for i in name_idx.get(p_, ()))]
        unit_words = {"college", "faculty", "department", "dept", "school", "institute", "centre", "center", "unit", "campus", "division", "programme", "program", "laboratory", "lab"}
        if len(hit) == 1 and rest and not any("hospital" in p_.split() for p_ in rest) and all(set(p_.split()) & unit_words or strip_countries(p_) == "" for p_ in rest):
            i = hit.pop(); return out("ROR", i, o.at[i, "display_name"], org_type(i, o.at[i, "display_name"]), "R1 unit -> university")
    # exact name (official + alternative names, punctuation-insensitive)
    ids = set(name_idx.get(k, set())) or set(name_idx.get(key(re.sub(r"\(.*?\)", " ", clean)), set()))
    if " " not in k and 2 <= len(k) <= 8: ids |= acr_idx.get(re.sub(r"[^0-9a-z]", "", k), set())
    if ids:
        inc = sorted(i for i in ids if cc_of(i) == cc)
        if len(inc) == 1 or (not cc and len(ids) == 1): return ror((inc or list(ids))[0], clean, "R2 exact in country", force, cc)
        if len(inc) > 1:
            # headquarters = the one in-country record that other records with this name hang under
            same = {i for i in active if key(o.at[i, "display_name"]) == key(o.at[inc[0], "display_name"])}
            hq = [i for i in inc if any(i in o.at[j, "parent_ids"].split(";") for j in same)]
            if len(hq) == 1:
                return ror(hq[0], clean, "P1 several in country -> headquarters", force, cc)
            return out(name=tidy(clean), typ=force or kw_type(clean), rule="R3 several institutions in country -> uncoded")
        ok = [i for i in ids if allowed(i, cc)]
        # v24, rule 5.2: the NGO/company exception does not cover one-word answers (acronyms, short names) or generic
        # names, unless the record was checked by hand (settings abroad_checked); international bodies and the country
        # exceptions are not affected
        if len(ok) == 1 and cc and cc_of(ok[0]) != cc and ok[0] not in S["international"]["ror_ids"] and ok[0] not in S["abroad_checked"]["ror_ids"] \
                and not any(ok[0] == e["ror_id"] and cc in e["countries"] for e in S["country_exceptions"]) \
                and (" " not in k or not common.specific(k, ngo=True)):
            ok = []
        if len(ok) == 1: return ror(ok[0], clean, "R2 international/exception", force, cc)
        alt = in_country_alt(clean, cc)
        if alt: return ror(alt, clean, "R2 in-country alternative", force, cc)
        if " " in k and all(types(i) and types(i)[0] == "government" for i in ids):
            return named_not_in_ror(tidy(clean), cc, "GOVERNMENT", False, learners.get(clean, 0), "P2 government body abroad -> own country's body")
        return out(name=tidy(clean), typ=force or kw_type(clean), rule="R2 exact match only in other country -> uncoded")
    # R3 branches: '<shared name> <place>'
    for n in range(len(k.split()) - 1, 1, -1):
        base = " ".join(k.split()[:n]); rest = k.split()[n:]
        inc = sorted(i for i in name_idx.get(base, ()) if cc_of(i) == cc)
        if len(inc) > 1:
            br = [i for i in inc if key(o.at[i, "city"]) and key(o.at[i, "city"]) in " ".join(rest)]
            if len(br) == 1: return ror(br[0], clean, "R3 branch in ROR", force, cc)
            return named_not_in_ror(tidy(clean), cc, force or kw_type(clean), False, learners.get(clean, 0), "R3 branch not in ROR")
    # proposed: exactly one in-country candidate contains every distinctive word of the spelling
    words = set(strip_countries(k).split()) - set(S["coverage_stopwords"])
    distinctive = words - set(S["generic_words"])
    if clean in cand.index and distinctive:
        gen = set(S["generic_words"]) | set(S["coverage_stopwords"])
        def extra_distinctive(i):  # distinctive words in the candidate's display name that the spelling lacks
            return set(strip_countries(key(re.sub(r"\(.*?\)", " ", o.at[i, "display_name"]))).split()) - gen - words - {key(o.at[i, "city"])}
        cov = [cand.at[clean, f"c{j}_id"] for j in (1, 2, 3) if cand.at[clean, f"c{j}_id"]
               and cc_of(cand.at[clean, f"c{j}_id"]) == cc and words <= id_tokens[cand.at[clean, f"c{j}_id"]]
               and not extra_distinctive(cand.at[clean, f"c{j}_id"])]
        rivals = [j for j in ids_by_cc.get(cc, ()) if j not in cov and words <= id_tokens.get(j, set())]
        if len(set(cov)) == 1 and not rivals:
            return out(name=tidy(clean), typ=force or org_type(cov[0], o.at[cov[0], "display_name"]), rule="P3 word coverage (suggested)", suggestion=cov[0])
    # proposed: accept a clear in-country fuzzy candidate
    f = fuzzy_accept(clean, cc) if distinctive else None
    if f:  # every distinctive word of the spelling must have a close match in the candidate's official names
        from difflib import get_close_matches
        if any(len(w) >= 3 and not get_close_matches(w, list(id_tokens[f]), n=1, cutoff=0.75) for w in distinctive):
            f = None
    if f: return out(name=tidy(clean), typ=force or org_type(f, o.at[f, "display_name"]), rule="P4 fuzzy (suggested)", suggestion=f)
    return named_not_in_ror(tidy(clean), cc, force or kw_type(clean), False, learners.get(clean, 0), "no match")

rows = []
for c in todo:
    for cc in [x for x in dict.fromkeys(ucs.get(c, [""])) if x not in done_cc.get(c, set())]:
        r_ = decide(c, cc)
        ft = force_of.get(c, "")
        if ft and r_["id_kind"] != "ROR" and r_["org_type"] != "TEACHING_HOSPITAL" and not r_["suggestion_id"]:
            kt = kw_type(r_["canonical_name"] or c)
            r_["org_type"] = kt if kt in ("HOSPITAL", "GOVERNMENT", "EDUCATION", "RESEARCH") else ft
            r_["rule"] += f" | step-4 type {ft}" + (f" -> name says {kt}" if r_["org_type"] != ft else "")
        rows.append(dict(clean=c, country=cc, **r_))
res_df = pd.DataFrame(rows)
res_df.to_csv(OUT, index=False)
REG.save()
print("new LOCAL IDs issued by the rules engine:", [x["local_id"] + " " + x["name"] for x in REG.new])
print("rows:", len(res_df), "|", res_df.id_kind.replace("", "none").value_counts().to_dict(), "| pending research:", int(res_df.pending.sum()))
