"""One-off migration (to-do 6): collect every recorded decision into ledger.csv.
Sources: the decision CSVs, the decisions written inside the scripts (read with ast, not run), the client's checked v3
workbook, and the frozen 14-15 Oct research files. Row-number keys are converted to (raw_institution, country) using
the raw input order (the mapping keeps that order; checked: same row -> same name for every decision).
Usage: build_ledger.py SCRIPTS_DIR RAW_CSV CHECKED_V3_XLSX OUT_LEDGER_CSV"""
import ast, json, re, sys
import pandas as pd

SCR, RAW, CHK, OUT = sys.argv[1:5]
raw = pd.read_csv(RAW, encoding="utf-8-sig", keep_default_na=False, dtype=str).rename(columns={"raw institution": "raw_institution"})
COLS = ["batch", "raw_institution", "country", "clean", "target", "ror_id", "name", "org_type", "org_country",
        "evidence", "source", "note", "extra", "date"]
rows = []


def add(batch, date, **kw):
    r = {c: "" for c in COLS}
    r.update(batch=batch, date=date)
    r.update({k: ("" if v is None else str(v)) for k, v in kw.items()})
    rows.append(r)


def literal(fname, var):
    tree = ast.parse(open(f"{SCR}/{fname}").read())
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == var for t in n.targets):
            return eval(compile(ast.Expression(n.value), fname, "eval"), {"__builtins__": {}, "dict": dict, "set": set})
    raise KeyError((fname, var))


def by_row(r):
    i = int(r)
    return raw.at[i, "raw_institution"], raw.at[i, "country"]


rd = lambda f: pd.read_csv(f"{SCR}/{f}", keep_default_na=False, dtype=str)
# ---- 13-15 Oct: frozen research records (keyed by cleaned spelling)
for f, batch in [("research.csv", "research_14oct"), ("research_deepdive.csv", "deepdive_15oct")]:
    for r in rd(f).itertuples(index=False):
        add(batch, r.date, clean=r.clean, target=r.outcome, ror_id=r.ror_id, name=r.name, org_type=r.org_type,
            org_country=r.country, evidence=r.evidence, source=r.source, note=r.note)
for r in rd("decisions_expected.csv").itertuples(index=False):
    add("reviewer_14oct", "2026-10-14", clean=r.clean, country=r.country, target=r.exp_kind, ror_id=r.exp_id,
        org_type=r.exp_type, note=r.decision)
for c in sorted(literal("step4.py", "NA_JUDGED")):
    add("na_judged_13oct", "2026-10-13", clean=c, target="NA",
        note="judgement after reading the short leftovers: a person's name, keyboard noise, a code or a country alone")
st = json.load(open(f"{SCR}/settings_before_step22.json"))      # the overrides as they stood before 16 Oct
for k, v in st["decision_overrides"].items():
    if k.startswith("_"): continue
    c, cc = k.split("|")
    note = st["decision_overrides"]["_rule_gg"] if cc == "GG" else st["decision_overrides"]["_rule"]
    extra = ""
    if k == "bayero university|KE":
        note += "; withdrawn 16 Oct: the unique-name rule decides (step 22)"; extra = "withdrawn_by=step22"
    add("overrides_14oct", "2026-10-14", clean=c, country=cc, target=v or "UNC", note=note, extra=extra)
# ---- 16 Oct: client check of the 'to confirm' sheet
chk = pd.read_excel(CHK, sheet_name="to confirm", keep_default_na=False, dtype=str)
for r in chk.itertuples(index=False):
    add("client_check_16oct", "2026-10-16", raw_institution=r.raw_institution, country=r.country, target=r.decision.strip().upper(),
        extra=r.suggestion, note="client check 16 Oct (Y = suggestion accepted)")
for (raw_, cc), fix in literal("step13_client_check.py", "CORRECTIONS").items():
    add("client_corrections_16oct", "2026-10-16", raw_institution=raw_, country=cc, target=fix["institution_id"] or "NO_ID",
        org_type=fix["org_type"], note="client correction 16 Oct: " + {
            "ET": "unclear which one is meant -> Ministry of Health (Ethiopia's ROR record)" if raw_.startswith("MINISTRY") else
                  ("civil servant: government, institution not specified" if "civil" in raw_ else
                   "town name only: may live there or attend the university -> not specified (follow-up; accepted as Y first)"),
            "YE": "town name only: may live there or attend the university -> not specified"}[cc])
for (raw_, cc), n in literal("step13_client_check.py", "NAME_FIXES").items():
    add("name_fixes_16oct", "2026-10-16", raw_institution=raw_, country=cc, target="NAME", name=n,
        note="rule 8.3: leading unit number dropped")
for g, (raws, cc, target, otype, cname, src) in enumerate(literal("step15_groups.py", "D"), 1):
    for r_ in raws:
        add("groups_16oct", "2026-10-16", raw_institution=r_, country=cc, target=target, org_type=otype, name=cname,
            source=src if src.startswith("http") else "", note="" if src.startswith("http") else src, extra=f"group {g}")
for f, batch in [("decisions_16oct.csv", "review_16oct"), ("decisions_unis_16oct.csv", "review_unis_16oct"), ("decisions_16oct_b.csv", "review_16oct_b")]:
    for r in rd(f).itertuples(index=False):
        a, b = by_row(r.row)
        add(batch, "2026-10-16", raw_institution=a, country=b, target=r.target, org_type=r.org_type, name=r.name, note=r.note)
for k in sorted(literal("step19_na_check.py", "TO_NS")):
    add("na_check_16oct", "2026-10-16", clean=k, country="*", target="NS",
        note="rule 4.2: no organisation named (role, junk, code, a person's name or e-mail, a country)")
for (k, cc), (n, ot, rid) in literal("step19_na_check.py", "TO_ORG").items():
    add("na_check_16oct", "2026-10-16", clean=k, country=cc, target=rid or "NAME", name=n, org_type=ot,
        note="rule 4.1: a real organisation is never NOT_APPLICABLE")
for (raw_, cc), (t, note) in literal("step20_ministries.py", "D").items():
    add("ministries_16oct", "2026-10-16", raw_institution=raw_, country=cc, target=t, org_type="GOVERNMENT",
        note=("rule 6.5 (ministries)" + (f": {note}" if note else "")))
for (raw_, cc), n in literal("step21_name_fixes.py", "FIX").items():
    add("name_fixes_16oct_b", "2026-10-16", raw_institution=raw_, country=cc, target="NAME", name=n,
        note="rule 6.3: teaching hospital carries '<university> Teaching Hospital'")
for (k, cc), why in literal("step22_unique_names.py", "NOT_UNIQUE").items():
    add("not_unique_16oct", "2026-10-16", clean=k, country=cc, target="NOT_UNIQUE", note=why)
for f, batch in [("decisions_client_unis_16oct.csv", "client_unis_16oct"), ("decisions_search_16oct.csv", "search_16oct"),
                 ("decisions_client_urls_16oct.csv", "client_urls_16oct")]:
    for r in rd(f).itertuples(index=False):
        add(batch, "2026-10-16", raw_institution=r.raw_institution, country=r.country, target=r.target, org_type=r.org_type,
            name=r.name, note=r.note)
add("verified_unis_extra_16oct", "2026-10-16", raw_institution="Anwer Khan Modern Medical", country="BD", target="NAME",
    org_type="EDUCATION", name="Anwer Khan Modern Medical College", note="akmmc.edu.bd (research log 14 Oct)")
for s in sorted(literal("step25_verified_unis.py", "SCHOOLS")):
    add("not_a_university_16oct", "2026-10-16", raw_institution=s, target="SCHOOL",
        note="secondary school: not a university or college (rule 7.1 exception of 16 Oct does not apply)")
# step 27 (written as code there): acronyms coded abroad without a check, and four named organisations
for raw_, cc in [("aerc", "GB"), ("AIH", "SO"), ("CePH", "LK"), ("CGR", "KE"), ("CL", "CA"), ("CU", "EG"), ("ESSA", "GH"),
                 ("FSC", "PK"), ("IOU", "NG"), ("ISEE", "PK"), ("SDN", "NG"), ("UCT", "NA"), ("UHS", "KH"), ("UL", "ZA"), ("WAI", "GB")]:
    add("known_orgs_16oct", "2026-10-16", raw_institution=raw_, country=cc, target="UNC", note="acronym, not coded abroad without a check")
add("known_orgs_16oct", "2026-10-16", raw_institution="Mother and Child Health Foundation", country="NG", target="UNC",
    note="common name, not coded abroad (Japanese record)")
add("known_orgs_16oct", "2026-10-16", raw_institution="African Institute for Mathematical Sciences (AIMS)", country="NG", target="UNC",
    note="shared name: 6 AIMS records, none in Nigeria")
add("known_orgs_16oct", "2026-10-16", raw_institution="NEMA", country="UG", target="LOCAL-0018", org_type="GOVERNMENT",
    name="National Environment Management Authority (Uganda)", note="acronym of a government body = the user's own country's body")
add("known_orgs_16oct", "2026-10-16", raw_institution="INASP Associate", country="TZ", target="05qm91k56", note="associate of INASP rolls up")
for raw_, cc in [("Baylor Colledge of Medicine's Foundation Lesotho", "LS"), ("Baylor College of Medicine Children's Foundation Malawi", "MW"),
                 ("Baylor Children’s Foundation Eswatini", "SZ")]:
    add("known_orgs_16oct", "2026-10-16", raw_institution=raw_, country=cc, target="01e6deg73", org_type="COMPANY_OR_NGO",
        note="country branch of a network rolls up to its ROR record")
add("known_orgs_16oct", "2026-10-16", raw_institution="INASP|ARROW", target="KEEP", note="acronym checked by hand (client: keep)")
for r in rd("search_results_16oct.csv").itertuples(index=False):
    a, b = by_row(r.row)
    add("search_all_16oct", "2026-10-16", raw_institution=a, country=b, target=r.target, name=r.name, source=r.source)
for lid, rid in literal("step20_ministries.py", "RETIRE").items():
    add("local_to_ror_16oct", "2026-10-16", target=rid, ror_id=lid, note="Ministry of Health has a ROR record (rule 6.5)")
for n, (rid, rname, why) in literal("step25_verified_unis.py", "RETIRE").items():
    add("local_to_ror_16oct_b", "2026-10-16", target=rid, ror_id=n, name=rname, note=why)
# ---- 17 Oct
for new, (old, n, why) in literal("step29_review_17oct.py", "MERGE").items():
    add("merge_17oct", "2026-10-17", target=old, ror_id=new, name=n, note=why)
for lid, (rid, rname) in literal("step29_review_17oct.py", "TO_ROR").items():
    add("local_to_ror_17oct", "2026-10-17", target=rid, ror_id=lid, name=rname, note="organisation is in ROR (rule 8.2)")
for r in rd("country_level_17oct.csv").itertuples(index=False):
    add("country_level_17oct", "2026-10-17", raw_institution=r.raw_institution, country=r.country, target="LOCAL", name=r.name, note=r.source)
for r in rd("human_review_17oct.csv").itertuples(index=False):
    add("human_review_17oct", "2026-10-17", raw_institution=r.raw_institution, country=r.country, target=r.ror_id, name=r.name, note=r.note)
for rid, t in literal("step30_finalise.py", "ORG_TYPE").items():
    add("org_type_17oct", "2026-10-17", target=rid, org_type=t, note="")
for uni, th in literal("step30_finalise.py", "OWN_TH").items():
    add("own_teaching_hospital_17oct", "2026-10-17", target=th, ror_id=uni, note="rule 6.3: the teaching hospital has its own ROR record")

L = pd.DataFrame(rows, columns=COLS)
L.insert(0, "id", [f"D{i:05d}" for i in range(1, len(L) + 1)])


# ---- rationale: what each decision rests on
def rationale(r):
    txt = " ".join([r.evidence, r.source, r.note]).strip()
    low = txt.lower()
    if re.search(r"https?://|www\.|\b[a-z0-9-]+\.(org|com|edu|gov|ac|net|int|ng|ke|gh|ug|et|pk|in|bd|lk|np|tz|rw|zm|mw|za)(\.[a-z]{2})?(/|\b)", low):
        return "source", txt
    if "searched, not found" in low or "not found" in low:
        return "searched, not found", txt
    if re.search(r"\bclient\b", low):
        return "client decision", txt
    if r.batch in ("reviewer_14oct", "overrides_14oct") or "reviewer" in low:
        return "reviewer decision", txt
    if re.search(r"\brule\b|\br\d+\b|rolls? up|rulebook|teaching hospital|unique|ministry|acronym|shared name|common name|network|branch", low):
        return "rule", txt
    if "ror lookup" in low:
        return "ROR record", txt
    if r.batch == "client_check_16oct":
        return "client decision", txt
    if txt:
        return "reason given", txt
    return "none recorded", ""


L[["rationale_type", "rationale"]] = [rationale(r) for r in L.itertuples(index=False)]
L.to_csv(OUT, index=False)
print(len(L), "decisions |", L.groupby("batch").size().to_dict())
print(L.rationale_type.value_counts().to_dict())
