"""Step 30: final output. Runs last.
1. org_type is a property of the organisation: every row with the same ID carries the same org_type, except
   teaching-hospital rows (TEACHING_HOSPITAL). Rows with no org_type or conflicting org_types are set from ORG_TYPE.
2. Answers saying the person has no organisation are NOT_APPLICABLE.
3. The working column `rule` is replaced by three columns: rule (code, see rulebook section 3), rule_description,
   evidence (the reason or source recorded for the row, without pass dates).
4. ror_parent_ids: every ROR parent of the row's ROR record, followed upwards (v23; the pipeline sets the NORHED flag
   from the ID and these parents). Format: each chain from the nearest parent to the top, IDs separated by "/";
   one chain per parent, chains separated by "|"; empty for LOCAL IDs, rows without an ID and ROR records that ROR
   lists without a parent (most universities: they are top-level records).
5. status: "coding complete" (decided: ROR ID, LOCAL ID, NOT_APPLICABLE, NOT_SPECIFIED or type only) or
   "not identified" (an organisation is named but could not be identified safely). No other value is written.
Usage: step30_finalise.py MAPPING_CSV ROR_DIR OUT_CSV"""
import re, sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
M, ROR, OUT = sys.argv[1:4]
m = pd.read_csv(M, keep_default_na=False, dtype=str)
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
# org_type set by hand for these IDs: ledger batch org_type_17oct (17 Oct; rationale added by the client review of 19 Oct)
# and batch org_type (new org_type decisions from 19 Oct: target = the ID, org_type, rationale required).
ORG_TYPE = {r.target: r.org_type for r in common.ledger("org_type_17oct").itertuples(index=False)}
_ot = common.ledger("org_type", required=False)
assert not (_ot.rationale_type.isin(["", "none recorded"])).any(), "org_type decision without a rationale"
ORG_TYPE.update({r.target: r.org_type for r in _ot.itertuples(index=False)})
for i in m.index:
    if m.at[i, "institution_id"] in ORG_TYPE and m.at[i, "org_type"] != "TEACHING_HOSPITAL":
        m.at[i, "org_type"] = ORG_TYPE[m.at[i, "institution_id"]]
c = m[(m.institution_id != "") & (m.org_type != "TEACHING_HOSPITAL")]
bad = c.groupby("institution_id").org_type.agg(lambda s: set(s)).map(len) > 1
assert not bad.any(), bad[bad].index.tolist()
assert not (c.org_type == "").any(), c[c.org_type == ""].institution_id.tolist()
# Shared ROR names: when 2+ ROR IDs in the output have the same ROR name (ignoring accents and case), the coded name
# is the ROR name + " (Country)", or " (City, Country)" when two of them are in the same country. Rows that already
# carry such a bracket, or a teaching-hospital / campus suffix, keep their name.
import unicodedata
def _n(x):
    x = unicodedata.normalize("NFKD", x.lower()); x = "".join(ch for ch in x if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", x).strip()
ids = m[m.id_kind == "ROR"].institution_id.drop_duplicates()
grp = pd.DataFrame({"id": ids, "k": ids.map(lambda x: _n(o.at[x, "display_name"]))})
grp = grp[grp.k.duplicated(keep=False)]
COUNTRY = {"Tanzania, United Republic of": "Tanzania"}
for k, g in grp.groupby("k"):
    same_cc = g.id.map(lambda x: o.at[x, "country_code"]).duplicated(keep=False)
    for rid, sc in zip(g.id, same_cc):
        ctry = COUNTRY.get(o.at[rid, "country"], o.at[rid, "country"])
        label = f"{o.at[rid, 'display_name']} ({o.at[rid, 'city']}, {ctry})" if sc else f"{o.at[rid, 'display_name']} ({ctry})"
        for i in m[(m.institution_id == rid)].index:
            if _n(m.at[i, "canonical_name"]) == k:          # plain ROR name, no bracket yet
                done = m[(m.institution_id == rid) & m.canonical_name.str.endswith(")")].canonical_name
                m.at[i, "canonical_name"] = done.iloc[0] if len(done) else label
# A teaching hospital that has its own ROR record uses it.
OWN_TH = {r.ror_id: r.target for r in common.ledger("own_teaching_hospital_17oct").itertuples(index=False)}   # rule 6.3
for i in m[(m.org_type == "TEACHING_HOSPITAL") & m.institution_id.isin(OWN_TH)].index:
    rid = OWN_TH[m.at[i, "institution_id"]]
    m.at[i, "institution_id"] = rid; m.at[i, "ror_url"] = f"https://ror.org/{rid}"; m.at[i, "canonical_name"] = o.at[rid, "display_name"]
    m.at[i, "rule"] += " | teaching hospital has its own ROR record"
# Teaching hospital on a university's ROR ID (the ROR record is not itself a hospital): "<ROR name> Teaching Hospital".
for i in m[(m.org_type == "TEACHING_HOSPITAL") & (m.id_kind == "ROR")].index:
    rid = m.at[i, "institution_id"]
    if "healthcare" not in o.at[rid, "types"] and "hospital" not in o.at[rid, "display_name"].lower():
        m.at[i, "canonical_name"] = f"{o.at[rid, 'display_name']} Teaching Hospital"
NOAFF = re.compile(r"\b(?:not affiliated|no affiliation|unaffiliated)\b", re.I)
for i in m[(m.institution_id == "") & m.raw_institution.str.contains(NOAFF)].index:
    m.at[i, "org_type"] = "NOT_APPLICABLE"; m.at[i, "canonical_name"] = ""; m.at[i, "status"] = "final"
    m.at[i, "rule"] = "no-affiliation phrase -> NOT_APPLICABLE"
# v23: a rules-engine suggestion (fuzzy or word coverage) is not a decision. In v22 every suggestion was reviewed;
# new answers that end with one are uncoded until reviewed or searched (rulebook step 7); the candidate is kept in the
# evidence for that search.
for i in m[m.status == "suggested"].index:
    m.at[i, "rule"] = f"not decided by the rules; candidate for review: {m.at[i, 'suggestion']} ({m.at[i, 'rule'].replace(' (suggested)', '')})"
    m.at[i, "status"] = "uncoded"
    for c in ("institution_id", "id_kind", "ror_url"):
        m.at[i, c] = ""

# rule 8.3: the coded name of a not-identified row is the tidied answer, so HTML entities are decoded ("&amp;" -> "&")
import html
for i in m[m.status == "uncoded"].index:
    m.at[i, "canonical_name"] = html.unescape(m.at[i, "canonical_name"])
PLAIN = [  # internal working labels -> plain words (order matters)
    (r"search \(country \+ name\):\s*(search:\s*)?", "web search (country + name): "),
    (r"\bstep[- ]2 exact\+successor\b", "exact ROR name of a former record; its successor record used"),
    (r"\bstep[- ]2 exact\+country\b", "exact ROR name, record in the learner's country"),
    (r"\bstep[- ]2 exact\b", "exact ROR name"),
    (r"\bstep[- ]3 contained\b", "ROR name contained in the answer"),
    (r"\bstep[- ]3 acronym\+country\b", "ROR acronym, record in the learner's country"),
    (r"\bstep[- ]4 keyword\b", "keyword list (section 3, step 4)"),
    (r"\bstep-4 type (\w+)", r"type \1 from the name"),
    (r"\bR2 exact match only in other country -> uncoded", "exact ROR name, but only a record in another country"),
    (r"\bR2 exact in country\b", "exact ROR name, record in the learner's country"),
    (r"\bR2 international/exception\b", "international organisation: ROR record used for learners anywhere"),
    (r"\bR2 in-country alternative\b", "record in the learner's country preferred"),
    (r"\bR2 NHS\b", "NHS body -> National Health Service"),
    (r"\bR1 TH\b", "teaching hospital"), (r"\bR1 teaching hospital\b", "teaching hospital"), (r"\bR1 unit\b", "unit rolls up"), (r"\bR3 branch in ROR\b", "branch named, branch record"),
    (r"\bR4 recoded from NOT_APPLICABLE\b", "not a 'no organisation' answer"), (r"\bR4 generic, type kept\b", "type only"),
    (r"\bR4 generic\b", "type only"), (r"\bR4 no-affiliation phrase\b", "no-affiliation phrase"),
    (r"\bR5 MoH ROR\b", "ministry of health, ROR record"), (r"\bR5 MoH local\b", "ministry of health, LOCAL ID"),
    (r"\bR5 not in ROR\b", "confirmed, not in ROR"), (r"\bR6 cluster\b", "spellings of one organisation grouped"),
    (r"\bR0 type (\w+)", r"type \1"),
    (r"\bR13 confirmed suggestion: ", "typo pass: "), (r"\bR13 ", "typo pass: "),
    (r"-> P5 NHS\b", "-> National Health Service"), (r"\bP1 ", ""), (r"\bP2 ", ""),
    # client's unmatched-universities list: refer to its rows in words
    (r"\brow (\d+) not marked = suggested record approved", r"suggested record approved by the client (unmatched-universities list, row \1)"),
    (r"^row (\d+), ", r"client (unmatched-universities list, row \1): "), (r"\bP3 word coverage\b", "all words of the ROR name in the answer"), (r"\bP4 fuzzy\b", "close spelling"),
    (r"\bresearch \(deep dive\)", "web research"), (r"\bresearch \(ROR lookup\)", "ROR lookup"),
    (r"\bNA check: ", ""), (r"\bgrouping: ", "spellings grouped: "),
]
def ev(t):
    t = re.sub(r"\(client, 1[4-7] Oct\)", "(client)", t)      # first, or the next line leaves '(client, )'
    t = re.sub(r"\b(client( human)? (review|check) )?1[4-7] Oct( 2026)?:?\s*", "", t)
    for a, b in PLAIN:
        t = re.sub(a, b, t)
    return re.sub(r"\s+\|\s+", " | ", t).strip(" |:")

DESC = {
 "ROR-EXACT": "ROR ID: the user-entered name equals a ROR name",
 "ROR-CONTAINED": "ROR ID: a ROR name is contained in the user-entered name",
 "ROR-ACRONYM": "ROR ID: the user-entered name is the ROR acronym of an organisation in the learner's country",
 "ROR-TYPO": "ROR ID: typo or close spelling of a ROR name in the learner's country",
 "ROR-UNIQUE": "ROR ID: the only ROR record worldwide with this name (or these words)",
 "ROR-ROLLUP": "ROR ID of the parent: unit, campus, teaching hospital, country office or ministry department",
 "ROR-SEARCH": "ROR ID found by review or web search",
 "ROR-CLIENT": "ROR ID set by a client decision",
 "LOCAL": "LOCAL ID: organisation confirmed to exist, not in ROR",
 "LOCAL-ROLLUP": "LOCAL ID of the parent: unit or department of an organisation not in ROR",
 "NA": "NOT_APPLICABLE: the person has no organisation",
 "NS": "NOT_SPECIFIED: an organisation is implied but not named",
 "TYPE": "Type only: the answer names a kind of organisation, no ID",
 "UNC-ABROAD": "Uncoded: matches a ROR record only in another country, and the name is not unique",
 "UNC-AMBIGUOUS": "Uncoded: several organisations fit, or two organisations are named",
 "UNC-NOTFOUND": "Uncoded: the organisation could not be found or confirmed",
}
def code(r):
    t = r.rule.lower(); idk = r.id_kind
    if r.status == "uncoded":
        if re.search(r"other country|abroad|not coded abroad|ngo rule", t): return "UNC-ABROAD"
        if re.search(r"ambig|shared|several|two organisations|not unique|not specific|common name|acronym|many|aga khan", t): return "UNC-AMBIGUOUS"
        return "UNC-NOTFOUND"
    if idk == "":
        if r.org_type == "NOT_APPLICABLE": return "NA"
        if r.org_type == "NOT_SPECIFIED": return "NS"
        return "TYPE"
    rollup = ((r.org_type == "TEACHING_HOSPITAL" and (idk == "LOCAL" or r.canonical_name != o.at[r.institution_id, "display_name"])) or " – " in r.canonical_name or re.search(
        r"roll|unit|campus|\bth\b|country office|group rule|network|cluster|ministry|department|part of|constituent|subsidiar|programme of|centre of|institute of|faculty|school of|research group", t))
    if idk == "LOCAL":
        return "LOCAL-ROLLUP" if rollup and re.search(r"roll|unit|department|ministry", t) else "LOCAL"
    if re.search(r"client|reviewer decision|human review|settings", t): return "ROR-CLIENT"
    if rollup: return "ROR-ROLLUP"
    if re.search(r"^step 2 exact|r2 exact in country|exact\+", t): return "ROR-EXACT"
    if re.search(r"^step 3 acronym", t): return "ROR-ACRONYM"
    if re.search(r"^step 3 contained|r13 [bc] |p3 word", t): return "ROR-CONTAINED"
    if re.search(r"r13 a|r13 d|p4 fuzzy|r13 confirmed|typo", t): return "ROR-TYPO"
    if re.search(r"unique name|word-order|word order", t): return "ROR-UNIQUE"
    return "ROR-SEARCH"
m["evidence"] = m.rule.map(ev)
m["rule"] = m.apply(code, axis=1)
# ROR parents (v23, ADR institution_coding decision 4; replaces the NORHED check of v22 rulebook step 8.7).
# ror_parent_ids: each chain of parents from the nearest to the top, IDs separated by "/"; a record with two or more
# parents has one chain per parent, chains separated by "|"; empty for LOCAL IDs and ROR records without a parent.
# ROR stores only the direct parents (parent_ids, separated by ";"), so the chains are built here.


def _chains(rid, seen=()):
    """Every chain of ROR parents above a record, nearest first (guards against a cycle)."""
    if rid not in o.index or rid in seen:
        return []
    out = []
    for p in sorted(x for x in o.at[rid, "parent_ids"].split(";") if x):
        up = _chains(p, seen + (rid,))
        out += [[p] + c for c in up] if up else [[p]]
    return out


_PARENTS = {i: "|".join("/".join(c) for c in _chains(i)) for i in set(m.institution_id[m.id_kind == "ROR"])}
m["ror_parent_ids"] = [_PARENTS.get(i, "") if k == "ROR" else "" for i, k in zip(m.institution_id, m.id_kind)]
# v24 (client 25 Oct 2026, rulebook 6.7): an organisation run by an NGO that has a ROR record (an NGO's hospital) keeps its
# own LOCAL ID; the NGO's ROR ID, with the NGO's own ROR parents, goes in ror_parent_ids (local_parents.csv).
_REG = common.Register(os.path.join(os.path.dirname(os.path.abspath(__file__)), "local_ids.csv"))
for r in pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "local_parents.csv"), dtype=str, keep_default_na=False).itertuples(index=False):
    lid = _REG.find(r.name, r.country)
    assert r.parent_ror_id in o.index, r.parent_ror_id
    up = _chains(r.parent_ror_id)
    if lid:
        m.loc[m.institution_id == lid, "ror_parent_ids"] = "|".join(r.parent_ror_id + "/" + "/".join(c) for c in up) if up else r.parent_ror_id
# rows decided by a rule or decision that records its own rule code / evidence (rule 3a, apply_decisions.py) keep them
# rows decided by a rule or decision that records its own rule code / evidence (rule 3a, apply_decisions.py) keep them
for c, tgt in (("rule_code", "rule"), ("evidence_text", "evidence")):
    if c in m:
        k = m[c] != ""
        m.loc[k, tgt] = m.loc[k, c]
m["rule_description"] = m.rule.map(DESC)
# ---- consistency checks (rulebook 3.4-3.5): a row that breaks one stops the run
m["rule_description"] = m.rule.map(DESC)
chk = {
    "rule code not in the rulebook list": m.rule_description.isna(),
    "uncoded row without an UNC code / UNC code on a decided row": (m.status == "uncoded") != m.rule.str.startswith("UNC"),
    "ID without a ROR/LOCAL code, or such a code without an ID": (m.institution_id != "") != m.rule.str.match(r"^(ROR|LOCAL)"),
    "ROR code on a LOCAL ID, or LOCAL code on a ROR ID": (m.rule.str.startswith("ROR") & (m.id_kind != "ROR")) | (m.rule.str.startswith("LOCAL") & (m.id_kind != "LOCAL")),
    "id_kind does not match the ID": m.id_kind != m.institution_id.map(lambda x: "" if not x else ("LOCAL" if x.startswith("LOCAL-") else "ROR")),
    "ror_url does not match the ID": m.ror_url != m.apply(lambda r: f"https://ror.org/{r.institution_id}" if r.id_kind == "ROR" else "", axis=1),
    "NA/NS/TYPE row with a coded name": m.rule.isin(["NA", "NS", "TYPE"]) & (m.canonical_name != ""),
    # rule 3.6: answers that clean to the same text in the same country carry the same code
    # (v24: same answer = same cleaned text OR same pipeline key, in the same country; common.same_answer_groups)
    "same answer (rule 3.6) with different codes": m.assign(_k=common.same_answer_groups(m)).groupby("_k")
        .apply(lambda g: g.assign(_t=g.org_type.where(g.status == "final", ""))[["institution_id", "status", "_t"]]
               .drop_duplicates().shape[0] > 1, include_groups=False)   # org_type of a not-identified row is only a guess
        .reindex(common.same_answer_groups(m)).fillna(False).values,
}
bad = {k: m.index[v].tolist()[:10] for k, v in chk.items() if v.any()}
if bad:   # list the rows, so that they can be resolved by a recorded decision (rulebook 3.6, 8.9)
    for k, v in chk.items():
        if v.any():
            print("STOP:", k); print(m.loc[v, ["raw_institution", "country", "institution_id", "status", "org_type", "rule"]].head(40).to_string())
assert not bad, bad
cols = ["raw_institution", "country", "learners", "canonical_name", "institution_id", "id_kind", "ror_url",
        "ror_parent_ids", "org_type", "status", "rule", "rule_description", "evidence"]
# status labels written for the pipeline (pipeline note of 22 Oct 2026; rulebook 3.4). Internally the code keeps
# final / uncoded; the output has exactly two labels, and any other value stops the pipeline, so it stops here first.
STATUS_OUT = {"final": "coding complete", "uncoded": "not identified"}
assert set(m.status) <= set(STATUS_OUT), set(m.status) - set(STATUS_OUT)
m["status"] = m.status.map(STATUS_OUT)
# rulebook 8.8: personal data (step 0 patterns) must not reach the output
import json
_PD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json"), encoding="utf-8"))["personal_data"]
_hits = common.personal_data_in_table(m[cols], _PD, "mapping")
assert not _hits, f"personal data in the mapping (rulebook 8.8): {_hits[:20]}"
m[cols].to_csv(OUT, index=False)
print(m.rule.value_counts().to_dict())
