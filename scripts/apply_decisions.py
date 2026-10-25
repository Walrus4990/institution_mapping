"""Apply new decisions (web searches, reviews, client decisions) recorded in ledger.csv, batch `decisions`.
This is the ONE way to add a decision from now on (rulebook step 7). Steps 13-29 are the frozen history of 16-17 Oct:
they apply their own batches with their own (slightly different) conventions and are not used for new decisions.

A decision row: raw_institution, country, target, name, org_type, org_country, source/note, rationale_type, rationale.
  target   ROR id      the organisation's ROR record (name: optional coded name, e.g. a campus)
           TH:<ROR id> teaching hospital on its university's ROR record (rulebook 6.3); name required
           LOCAL       confirmed to exist, not in ROR (rulebook 7.1); name required; org_country = organisation's country
           NS / NA     NOT_SPECIFIED / NOT_APPLICABLE (rulebook 4.1-4.2)
           TYPE:<org_type>  type only (rulebook 4.3)
           UNC         searched, stays uncoded; the reason goes in note
Safeguards (a decision that fails one is refused and reported, never half-applied):
  - it needs a rationale (rationale_type other than 'none recorded'): a source, a rule, or a named client decision;
  - it applies only to a row that is still uncoded, unless extra contains 'override' (a deliberate correction);
  - a ROR record in another country than the learner's is refused unless rule 5.2 allows it
    (international organisation in settings.json, or a ROR nonprofit/company record);
  - a LOCAL decision reuses the organisation's existing LOCAL ID (register lookup by name and country).
Optional columns rule_code and evidence_text are written to the mapping as given (else derived from the target).
Usage: apply_decisions.py MAPPING_CSV ROR_DIR SCRIPTS_DIR OUT_CSV"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
import pandas as pd

M, ROR, SCR, OUT = sys.argv[1:5]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
R = common.Ror(ROR); o = R.orgs
S = json.load(open(f"{SCR}/settings.json"))
INTL = set(S["international"]["ror_ids"])
REG = common.Register(f"{SCR}/local_ids.csv")
d = common.ledger("decisions", required=False)
canon, typ = common.coded_lookups(m)
m["decision_applied"] = ""
for c in ("rule_code", "evidence_text"):
    if c not in m:
        m[c] = ""
DEFAULT_CODE = {"NS": "NS", "NA": "NA", "UNC": "UNC-NOTFOUND", "LOCAL": "LOCAL"}
report = []
m["_key"] = m.raw_institution.map(common.pipeline_key)


def refuse(r, why):
    report.append(dict(id=r.id, raw_institution=r.raw_institution, country=r.country, target=r.target, result="refused", reason=why))


for _, r in d.iterrows():
    idx = m.index[(m.raw_institution == r.raw_institution) & (m.country == r.country)]
    if len(idx) == 0:   # v24: the spelling decided on is not in this input; the same answer under the pipeline key (3.6) is
        idx = m.index[(m["_key"] == common.pipeline_key(r.raw_institution)) & (m.country == r.country)]
    if len(idx) == 0:
        report.append(dict(id=r.id, raw_institution=r.raw_institution, country=r.country, target=r.target, result="not in this input", reason=""))
        continue
    i = idx[0]
    via_key = m.at[i, "raw_institution"] != r.raw_institution
    if via_key and m.at[i, "status"] != "uncoded" and "override" not in r.extra:
        report.append(dict(id=r.id, raw_institution=r.raw_institution, country=r.country, target=r.target,
                           result="same answer already decided", reason=f"as '{m.at[i, 'raw_institution']}'"))
        continue
    if r.rationale_type in ("", "none recorded"):
        refuse(r, "no rationale recorded"); continue
    if m.at[i, "status"] != "uncoded" and "override" not in r.extra:
        refuse(r, f"row is already decided ({m.at[i, 'rule']}); use extra=override for a deliberate correction"); continue
    t, why = r.target, (r.note or r.source or r.rationale)
    new = dict(institution_id="", id_kind="", ror_url="", canonical_name="", org_type=m.at[i, "org_type"], status="final")
    if t in ("NS", "NA"):
        new["org_type"] = "NOT_SPECIFIED" if t == "NS" else "NOT_APPLICABLE"
    elif t.startswith("TYPE:"):
        new["org_type"] = t[5:]
    elif t == "UNC":
        nm = m.at[i, "canonical_name"]
        if m.at[i, "institution_id"]:   # a correction of a coded row: the coded name was the record's; use the answer (rule 8.3)
            nm = " ".join(r.raw_institution.split()).strip(" .,;-")
            nm = nm.upper() if " " not in nm and nm.islower() and len(nm) <= 6 else nm
        new.update(canonical_name=nm, status="uncoded", org_type=r.org_type or ("" if m.at[i, "institution_id"] else m.at[i, "org_type"]))
    elif t == "LOCAL":
        if not r["name"]:
            refuse(r, "LOCAL decision without the organisation's name"); continue
        # org_country "*": an international organisation or network (rulebook 7.3) - one LOCAL ID whatever the country
        lid = REG.issue(r["name"], "" if r.org_country == "*" else (r.org_country or r.country), source=r.source or r.rationale)
        if REG.df.loc[REG.df.local_id == lid, "status"].iloc[0] == "retired":   # retired ID: use what replaced it
            lid = REG.df.loc[REG.df.local_id == lid, "replaced_by"].iloc[0]
        if lid.startswith("LOCAL-"):
            new.update(institution_id=lid, id_kind="LOCAL", canonical_name=r["name"],
                       org_type=r.org_type or typ.get(lid) or common.type_from_name(r["name"]))
        else:
            new.update(institution_id=lid, id_kind="ROR", ror_url=f"https://ror.org/{lid}", canonical_name=canon.get(lid) or o.at[lid, "display_name"],
                       org_type=r.org_type or typ.get(lid) or common.org_type_from_ror(R.types(lid)))
    else:
        th = t.startswith("TH:")
        rid = t[3:] if th else t
        if rid not in R.active:
            refuse(r, f"{rid} is not an active ROR record"); continue
        cc = R.cc(rid)
        abroad_ok = rid in INTL or {"nonprofit", "company"} & set(R.types(rid)) or "rule 5.2" in r.rationale
        if r.country and cc != r.country and not abroad_ok:
            refuse(r, f"ROR record is in {cc}, learner in {r.country}: not allowed by rule 5.2"); continue
        if th and not r["name"]:
            refuse(r, "teaching hospital decision without its name"); continue
        new.update(institution_id=rid, id_kind="ROR", ror_url=f"https://ror.org/{rid}",
                   canonical_name=r["name"] or canon.get(rid) or o.at[rid, "display_name"],
                   org_type="TEACHING_HOSPITAL" if th else (r.org_type or typ.get(rid) or common.org_type_from_ror(R.types(rid))
                                                            or common.type_from_name(o.at[rid, "display_name"])))   # rule 3.3 point 2: else from the name
    for k, v in new.items():
        m.at[i, k] = v
    m.at[i, "rule"] = f"web search: {why}" if t != "UNC" else f"search (country + name): {why}"
    m.at[i, "decision_applied"] = r.id
    # rule code and evidence: as recorded with the decision, else the code that fits the target (rulebook 3.5)
    m.at[i, "rule_code"] = r.get("rule_code", "") or DEFAULT_CODE.get(t, "TYPE" if t.startswith("TYPE:") else ("ROR-ROLLUP" if t.startswith("TH:") else "ROR-SEARCH"))
    if m.at[i, "rule_code"] == "LOCAL" and m.at[i, "id_kind"] == "ROR":   # v24: the LOCAL ID was retired for its ROR record
        m.at[i, "rule_code"] = "ROR-SEARCH"
    m.at[i, "evidence_text"] = r.get("evidence_text", "") or m.at[i, "rule"]
    report.append(dict(id=r.id, raw_institution=r.raw_institution, country=r.country, target=t, result="applied", reason=""))

# rulebook 3.6 (client, 22 Oct 2026; widened 25 Oct 2026 to the pipeline's lookup key): answers in the same country
# that clean to the same text (step 1: capitals, accents, "&", spaces and trailing dots/commas) OR have the same
# pipeline key (capitals, accents and punctuation ignored) are the same answer and get the same code. A row that is
# still open (uncoded or only a fuzzy candidate) takes the outcome of its decided twin IF all decided twins agree.
# Twins that are decided differently are left as they are; step 30 stops the run and lists them.
m["_clean"] = common.same_answer_groups(m)
OUTCOME = ["canonical_name", "institution_id", "id_kind", "ror_url", "org_type", "status", "rule", "rule_code", "evidence_text"]
n_twin = 0
for cl, g in m.groupby("_clean"):
    if len(g) < 2:
        continue
    done = g[g.status == "final"]
    open_ = g[g.status.isin(["uncoded", "suggested"])]
    # the decided twins agree IF they have one ID (or, without an ID, one org_type: NA, NS or type only). v24: a
    # different coded name or org_type on the same ID no longer blocks it (step 30 sets one org_type per ID; a campus
    # name stays a campus name); the twin with the most learners is followed.
    if done.empty or open_.empty:
        continue
    if done.institution_id.nunique() != 1 or (done.institution_id.iloc[0] == "" and done.org_type.nunique() != 1):
        continue
    src = done.assign(_n=done.learners.astype(int)).sort_values(["_n", "raw_institution"], ascending=[False, True], kind="stable").iloc[0]
    for i in open_.index:
        for c in OUTCOME:
            m.at[i, c] = src[c]
        note = f"same answer as '{src.raw_institution}' (differs only in capitals, accents or punctuation; rule 3.6)"
        m.at[i, "rule"] = (src.rule + " | " if src.rule else "") + note
        m.at[i, "evidence_text"] = (src.evidence_text + " | " if src.evidence_text else "") + note
        m.at[i, "decision_applied"] = "twin"
        n_twin += 1
m = m.drop(columns=["_clean", "_key"])
print("rule 3.6 same-answer twins coded:", n_twin)

# rulebook 6.4 (client, 22 Oct 2026): an international organisation (NGO network, UN body, CGIAR centre, company group)
# with ROR records in several countries. IF ROR has a record of it in the learner's country THEN that record (the
# record already chosen is kept when it is in the learner's country, or when there are several there); OTHERWISE the
# record that stands for the whole organisation: its headquarters, or, where the headquarters has no ROR record, the
# main member's record (international_networks.csv, built by tools/make_networks.py). No parent is added: the
# column ror_parent_ids keeps only what ROR records.
NETF = f"{SCR}/international_networks.csv"
if os.path.exists(NETF):
    net = pd.read_csv(NETF, dtype=str, keep_default_na=False)
    fam = {}                                                     # any record of the organisation -> its records
    for nm, g in net.groupby("network"):
        recs = [g.international_ror_id.iloc[0]] + g.member_ror_id.tolist()
        for r_ in recs:
            fam[r_] = (nm, g.international_ror_id.iloc[0], recs)
    moved = 0
    for i in m.index[(m.id_kind == "ROR") & m.institution_id.isin(list(fam))]:
        cc = m.at[i, "country"]; old = m.at[i, "institution_id"]
        nm, hq, recs = fam[old]
        if cc and R.cc(old) == cc:
            continue
        inc = [r_ for r_ in recs if R.cc(r_) == cc] if cc else []   # v24: no learner country -> the whole organisation
        if len(inc) > 1:
            continue
        new_id = inc[0] if inc else hq
        if new_id == old:
            continue
        why = "the record in the learner's country" if inc else "the record for the whole organisation"
        m.at[i, "institution_id"] = new_id; m.at[i, "ror_url"] = f"https://ror.org/{new_id}"
        m.at[i, "canonical_name"] = canon.get(new_id) or o.at[new_id, "display_name"]
        ot = common.org_type_from_ror(R.types(new_id))
        if ot:
            m.at[i, "org_type"] = ot
        note = f"rule 6.4: {nm}, {why} ({new_id}; was {old}, {R.cc(old)})"
        m.at[i, "rule"] += " | " + note
        m.at[i, "rule_code"] = "ROR-ROLLUP"
        m.at[i, "evidence_text"] = ((m.at[i, "evidence_text"] + " | ") if m.at[i, "evidence_text"] else "") + note
        moved += 1
    print("rule 6.4 international organisations:", moved, "rows moved")

REG.save(OUT.replace(".csv", "_new_local_ids.csv"))
m.to_csv(OUT, index=False)
rep = pd.DataFrame(report, columns=["id", "raw_institution", "country", "target", "result", "reason"])
rep.to_csv(OUT.replace(".csv", "_decisions_report.csv"), index=False)
print("decisions:", len(d), "|", rep.result.value_counts().to_dict(), "| new LOCAL IDs:", [x["local_id"] for x in REG.new])
