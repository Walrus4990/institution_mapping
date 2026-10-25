import re, sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

W, ROR_DIR = sys.argv[1:3]
t = pd.read_csv(f"{W}/unmatched_after3.csv", keep_default_na=False)
sc = pd.read_csv(f"{W}/spelling_country.csv", keep_default_na=False)
rn = pd.read_csv(f"{W}/ror_names_clean.csv", dtype=str, keep_default_na=False)
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False)
o = o[o.status == "active"]

def key(s): return re.sub(r"\s+", " ", re.sub(r"[^0-9a-z؀-ۿЀ-ӿ]+", " ", s)).strip()

# ---------- NOT_APPLICABLE ----------
NA_EXACT = set("""n/a|na|n a|not applicable|non applicable|no applicable|not ap|none|nil|nill|nilnil|no|non|nope|null|yes|nothing|not|not any|not now
|not available|no one|no organization|no organisation|no affiliation|don't have|i don't have|i dont have|unsure|confidential|other|others|self|myself|me
|self employed|self-employed|self employment|student|students|independent|independent researcher|independent research|independet researcher
|independent consultant|independent learner|individual|private individual|freelance|freelancer|freelance consultant|consultant|retired|unemployed
|personal|private|priv|home|scholar|academic|test|x|xxx|yy|bbb|gg|ninguna|ninguno|independiente|travailleur independant|khong co|tidak ad|لا يوجد|ні
|my organization|organization|institution|institutions|n/b|n/1|nose|he|se|private practice|petty business|home tution|research|public|academia
|none at the moment|not employed|not working|job seeker|nothing yet|nan|no institution|not affiliated|unaffiliated""".replace("\n", "").split("|"))
NA_PATTERNS = [r"^\W*$", r"^[\d\W]+$", r"self[ -]?employ", r"^independent ", r"freelanc", r"unemploy", r"^not (applicable|available)",
               r"^no(t)? (affiliation|institution|organi[sz]ation|company|employer)", r"@[a-z0-9-]+\.(com|org|net)$"]
# judgement after reading the short leftovers: personal names, keyboard noise, a country alone
NA_JUDGED = set(common.ledger("na_judged_13oct").clean)   # case decisions (rulebook 4.2), recorded in ledger.csv
countries = set(o.country.str.lower()) | {"united states", "usa", "uk"}

# ---------- organisation types (only when the text is not about an academic institution) ----------
EDU = r"universit|college|institut|polytechni|school|academ|faculty|campus|research|laborator|\bcentre for\b|\bcenter for\b|seminary|recherche|investigacion|forschung|lycee|liseyi|colegio"
GOV = r"\bministr(y|e|ies|ere|erio)\b|\bministere\b|\bministerio\b|\bgovernment\b|\bgovt\b|\bgov\b|county government|\bcouncil\b|\bagency\b|\bauthority\b|\bcommission\b|\bjudiciary\b|\bpolice\b|\barmy\b|air ?force|\bnavy\b|\bparliament\b|\bbureau\b|\bdirectorate\b|\bsecretariat\b|municipal|\bdistrict health\b|\bhealth (office|directorate|department|service)\b|\beducation service\b|\bbasic education\b|\bstate ministry\b|\bwereda\b|\bworeda\b|hospital management board|\bfcdo\b|\bsenate\b|\bembassy\b"
HOSP = r"hospital|hospitas|hopital|hôpital|clinic|clinique|polyclinic|poly clinic|medical cent(re|er)|health cent(re|er)|dispensary|health post|maternity|\brrh\b|mosptial|مستشفى"
COMP = r"\bltd\b|limited|\bplc\b|\binc\b|\bllc\b|gmbh|company|\bcompanies\b|consult|\bngo\b|\bong\b|foundation|fundation|association|society|\btrust\b|initiative|network|organi[sz]ation|pharmacy|pharma\b|\bbank\b|\bgroup\b|enterprise|ventures|solutions|\bfarms?\b|boutique|designs?\b|\bmedia\b|\bfm\b|magazine|airways|airline|broadband|digital|technologies|\btech\b|entertainment|analytics|partners|partnership|\bchurch\b|\bagency\b|marketing|law firm|cooperative|\bwomen\b.*\bnetwork\b|\bcharity\b|\bfund\b|diagnostics|healthcare|\bindustries\b|\bconstruction\b|\bservices?\b|\bunicef\b|\bwfp\b|\bunhcr\b|\bundp\b|\bunfpa\b|\bfao\b|\bfhi ?360\b|\bgiz\b|\biqvia\b|\bgenpact\b|world vision|save the children|\bmsf\b|red cross|\bamref\b|\bpath\b"

# guard: do not classify if ROR seems to hold the organisation (step 5 will propose it instead)
GENERIC = set("""the of and for in de la du ministry ministere ministerio government govt council agency authority commission department state national federal
county district regional hospital hospitals clinic clinique medical centre center health general teaching specialist referral polyclinic poly
ltd limited plc inc llc company foundation association society trust initiative network organization organisation pharmacy group services service
private public international africa nigeria kenya ghana uganda tanzania ethiopia ngo""".split()) | {c for c in countries}
ror_acr = set(rn[rn.name_kind == "acronym"].clean.map(lambda s: re.sub(r"[^0-9a-z]", "", s)))
ror_by_cc = {}
city = dict(zip(o.ror_id, o.city.str.lower()))
for rid, cc, n in rn[rn.status == "active"][["ror_id", "country_code", "clean"]].itertuples(index=False):
    ws = set(key(n).split()) | set(key(city.get(rid, "")).split())
    ws |= {"center" for w in ws if w == "centre"} | {"centre" for w in ws if w == "center"}
    ror_by_cc.setdefault(cc, []).append((ws, rid))
ucs = sc[sc.country != ""].groupby("clean").country.apply(set).to_dict()

def ror_may_have(c):
    if re.sub(r"[^0-9a-z]", "", c) in ror_acr:
        return True
    dist = set(key(c).split()) - GENERIC
    if not dist:
        return False
    for cc in ucs.get(c, set()):
        if any(dist <= ws for ws, _ in ror_by_cc.get(cc, [])):
            return True
    return False

out = []
for c in t.clean:
    k = c.strip()
    code = None
    if k in NA_EXACT or k in NA_JUDGED or k in countries or any(re.search(p, k) for p in NA_PATTERNS):
        code = "NOT_APPLICABLE"
    elif not re.search(EDU, k):
        for name, pat in [("GOVERNMENT", r"management board|\bhealth service(s)? commission\b"), ("HOSPITAL", HOSP), ("GOVERNMENT", GOV), ("COMPANY_OR_NGO", COMP)]:
            if re.search(pat, k):
                code = name
                break
        if code and ror_may_have(k):
            code = None
    if code:
        out.append((c, code))

r4 = pd.DataFrame(out, columns=["clean", "code"]).merge(t[["clean", "user_count", "user_countries", "example_raw_spelling"]], on="clean")
r4["method"] = "keyword"
r4.loc[r4.clean.isin(NA_JUDGED), "method"] = "judgement"
r4.to_csv(f"{W}/codes_step4.csv", index=False)
print(r4.groupby("code").agg(spellings=("clean", "size"), learners=("user_count", "sum")).to_string())
print("by judgement:", (r4.method == "judgement").sum())
left = t[~t.clean.isin(r4.clean)]
left.to_csv(f"{W}/unmatched_after4.csv", index=False)
print("still unmatched:", len(left), "| learners:", left.user_count.sum())
for code, g in r4.groupby("code"):
    print(f"\n{code}:", " | ".join(repr(x)[1:-1][:50] for x in g.sample(min(15, len(g)), random_state=5).example_raw_spelling))
