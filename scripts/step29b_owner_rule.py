"""Rule 3a (rulebook, added 17 Oct 2026, applies from v21): owner, not organisation.
IF a row is coded to a government body (a ministry, a government, a state or local government) AND the text outside
that body's name also names an institution (university, college, polytechnic, academy, school, institute, hospital,
clinic) THEN the government body is the institution's owner and is not used. The row is decided by the institution:
  - the rest of the text is (or contains) the name of exactly one ROR record in the learner's country -> that record
    (rulebook steps 2-3, rule code ROR-EXACT / ROR-CONTAINED);
  - otherwise the row is released (uncoded, reason recorded) so that a recorded decision (ledger batch 'decisions',
    applied next by apply_decisions.py) or a web search decides it.
Departments, directorates, services and programmes of a ministry are not institutions: they still roll up (6.5).
Usage: step29b_owner_rule.py MAPPING_CSV ROR_DIR OUT_CSV"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
import pandas as pd

M, ROR, OUT = sys.argv[1:4]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
R = common.Ror(ROR); o = R.orgs; nm = R.names
for c in ("rule_code", "evidence_text"):
    if c not in m:
        m[c] = ""
GOVNAME = r"\b(ministry|ministere|ministerio|ministerium|government|govt|state government|local government|county government|district council)\b"
INST = r"\b(universit\w*|college|polytechnic|academy|school|institute|institut|hospital|clinic)\b"
UNIT = r"^\W*(department|directorate|division|unit|programme|program|service|laboratory)\b"
GOVSPAN = (r"\b(federal |state |national )?(ministry|ministere|ministerio)( of| de la| du| de)? [a-z ,]*?"
           r"(health|education|agriculture|defen[cs]e|justice|finance|interior|planning|labour|labor)( and [a-z ]+?)?\b"
           r"|\b[a-z]+ (state|county|district|local) government\b|\bgovernment of [a-z ]+\b")
countries = sorted({common.fold(x) for x in o.country.unique() if x}, key=lambda x: (-len(x), x))

# ROR names per country, for steps 2-3 on the rest of the text (display, label, alias; not acronyms; not government records)
nm = nm[nm.ror_id.isin(R.active) & (nm.name_kind != "acronym")]
by_cc = {}
for rid, n in zip(nm.ror_id, nm.name):
    if "government" in R.types(rid):
        continue
    by_cc.setdefault(R.cc(rid), []).append((common.fold(n), rid))


def rest_of(text):
    t = re.sub(GOVSPAN, " ", common.fold(text))
    t = re.sub(r"\b(ministry|ministere|government)\b", " ", t)
    for c in countries:
        t = re.sub(rf"\b{re.escape(c)}\b", " ", t)
    t = re.sub(r"\b(of the|of|the|under|affiliated to)\s*$", " ", re.sub(r"\s+", " ", t).strip())
    return re.sub(r"^\s*(of the|of|the)\b", " ", t).strip()


done = []
gov = m[(m.status == "final") & (m.institution_id != "") & (m.org_type == "GOVERNMENT")
        & m.canonical_name.map(lambda x: bool(re.search(GOVNAME, common.fold(x))))]
for i, r in gov.iterrows():
    rest = rest_of(r.raw_institution)
    if not re.search(INST, rest) or re.search(UNIT, rest):
        continue
    owner = re.sub(r"\s*\([^()]*\)$", "", r.canonical_name)
    cands = by_cc.get(r.country, [])
    exact = sorted({rid for n, rid in cands if n == rest})
    inside = sorted({rid for n, rid in cands if len(n.split()) >= 2 and re.search(rf"(^| ){re.escape(n)}( |$)", rest)})
    hit, code = (exact, "ROR-EXACT") if len(exact) == 1 else ((inside, "ROR-CONTAINED") if len(inside) == 1 else ([], ""))
    prior = " Earlier client decision withdrawn 17 Oct 2026" if "client" in r.rule else ""
    if hit:
        rid = hit[0]
        m.loc[i, ["institution_id", "id_kind", "ror_url", "canonical_name", "org_type", "status"]] = [
            rid, "ROR", f"https://ror.org/{rid}", o.at[rid, "display_name"], common.org_type_from_ror(R.types(rid)), "final"]
        m.at[i, "rule"] = f"rule 3a: {owner} is the owner, not the organisation; {o.at[rid, 'display_name']} (ROR name in the answer)"
        m.at[i, "rule_code"] = code
        m.at[i, "evidence_text"] = f"rule 3a: {owner} is the owner, not the organisation; coded {o.at[rid, 'display_name']} (ROR name in the answer).{prior}"
    else:   # released: the institution has to be identified by a recorded decision or a search
        m.loc[i, ["institution_id", "id_kind", "ror_url", "status"]] = ["", "", "", "uncoded"]
        m.at[i, "canonical_name"] = re.sub(r"\s+", " ", rest).strip().title()
        m.at[i, "org_type"] = common.type_from_name(rest)
        m.at[i, "rule"] = f"rule 3a: {owner} is the owner, not the organisation; institution not in ROR in the learner's country -> needs a decision"
        m.at[i, "rule_code"] = "UNC-NOTFOUND"
        m.at[i, "evidence_text"] = m.at[i, "rule"] + prior
    done.append((i, r.raw_institution, r.country, owner, m.at[i, "institution_id"] or "released"))
m.to_csv(OUT, index=False)
print("rule 3a rows:", len(done))
for d in done:
    print("  ", d)
