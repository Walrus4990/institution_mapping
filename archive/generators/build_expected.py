"""Turn the reviewer's 106 decisions into expected outcomes per (spelling, user country).
1/2/3 and W are read from the sheet. OTHER notes are written out below as the reviewer's intent,
updated with the rule decisions agreed on 14 Oct (rulebook R7). '?' = not compared."""
import sys
import pandas as pd

SHEET, W = sys.argv[1:3]
d = pd.read_excel(SHEET, sheet_name="review", engine="odf", keep_default_na=False)
d = d[d.reviewer_decision.astype(str).str.strip() != ""]
sc = pd.read_csv(f"{W}/spelling_country.csv", keep_default_na=False)
m2 = pd.read_csv(f"{W}/matched_step2.csv", keep_default_na=False)
done_cc = m2[m2.country != ""].groupby("clean").country.apply(set).to_dict()

ROR = lambda i: ("ROR", i)
LOCAL = ("LOCAL", "?")
NONE = ("", "")
ANY = ("?", "?")
# OTHER notes -> {country or '*': (id_kind, id, org_type)}
OTHER = {
    "ministry of health": {"*": ("MOH", "?", "GOVERNMENT")},
    "rp musanze college": {"*": (*ROR("00w5bze11"), "EDUCATION")},
    "university": {"*": (*NONE, "NOT_SPECIFIED")},
    "aga khan university": {"KE": (*ROR("01zv98a09"), "EDUCATION"), "UG": (*NONE, "EDUCATION")},
    "colegio medico de honduras": {"*": (*LOCAL, "COMPANY_OR_NGO")},
    "al azhar university": {"EG": (*ROR("05fnp1145"), "EDUCATION"), "PK": (*NONE, "EDUCATION")},
    "bayero university": {"NG": (*ROR("049pzty39"), "EDUCATION"), "KE": (*NONE, "EDUCATION")},
    "federal teaching hospital gombe": {"*": (*LOCAL, "TEACHING_HOSPITAL")},
    "hust": {"*": (*NONE, "?")},
    "hubei university of medicine": {"*": (*NONE, "EDUCATION")},
    "nhs": {"*": (*ROR("02wnqcb97"), "HOSPITAL")},
    "unisa": {"*": (*ROR("048cwvf49"), "EDUCATION")},
    "arusha technical college": {"*": (*LOCAL, "EDUCATION")},
    "babcock university teaching hospital": {"*": (*ROR("00k0k7y87"), "TEACHING_HOSPITAL")},
    "education": {"*": (*NONE, "NOT_SPECIFIED")},
    "healthnet tpo": {"*": (*ROR("0088fqs38"), "COMPANY_OR_NGO")},
    "iyna-nigeria": {"*": (*LOCAL, "COMPANY_OR_NGO")},
    "international institute of tropical agriculture": {"NG": (*ROR("00va88c89"), "?")},
    "ministry of health sri lanka": {"*": (*ROR("054pkye94"), "GOVERNMENT")},
    "national environment management authority": {"*": (*LOCAL, "GOVERNMENT")},
    "northeastern university": {"CA": (*NONE, "EDUCATION")},
    "school": {"*": (*NONE, "NOT_SPECIFIED")},
    "world quant university": {"*": (*ROR("057ftxp55"), "EDUCATION")},
    "abia state university teaching hospital": {"*": (*ROR("03a39z514"), "TEACHING_HOSPITAL")},
    "african leadership excellence academy": {"*": (*ANY, "?")},
    "agakhan university": {"KE": (*ROR("01zv98a09"), "EDUCATION"), "SA": (*NONE, "EDUCATION")},
    "alpha university": {"*": (*NONE, "EDUCATION")},
    "coast general teaching and referral hospital": {"*": (*LOCAL, "TEACHING_HOSPITAL")},
    "college of agriculture": {"*": (*NONE, "EDUCATION")},
    "development dynamics": {"*": (*ANY, "?")},
    "faculty of philology": {"*": (*NONE, "NOT_SPECIFIED")},
    "faculty of science": {"*": (*NONE, "NOT_SPECIFIED")},
    "federal medical centre": {"*": (*NONE, "HOSPITAL")},
    "federal medical centre yenagoa": {"*": (*LOCAL, "HOSPITAL")},
    "federal university of technology akure teaching hospital": {"*": (*ROR("01pvx8v81"), "TEACHING_HOSPITAL")},
    "green growth africa": {"*": (*ANY, "COMPANY_OR_NGO")},
    "greenpath research and development champions": {"*": (*ANY, "?")},
    "iyna": {"*": (*LOCAL, "COMPANY_OR_NGO")},
    "institute of gender and children's health research": {"*": (*LOCAL, "?")},
    "international blantyre cancer centre": {"MW": (*LOCAL, "HOSPITAL"), "IN": (*NONE, "HOSPITAL")},
    "jhpiego": {"*": (*ROR("038wq4t12"), "COMPANY_OR_NGO")},
    "jomo kenyatta university": {"*": (*ROR("015h5sy57"), "EDUCATION")},
    "ليس لدي منظمة اعمل على نفسي": {"*": (*NONE, "NOT_APPLICABLE")},
    "مستشفى خاص": {"*": (*NONE, "HOSPITAL")},
}

def w_outcome(kind, val):
    if kind == "ROR":
        return ("ROR", val, "?")
    if kind == "NOT_IN_ROR":
        return ("LOCAL", "?", "?")
    if kind.startswith("CODE:"):
        return ("?", "?", kind[5:])
    return ("", "", "?")

rows, missing = [], []
for _, r in d.iterrows():
    c, dec = r.clean_spelling, str(r.reviewer_decision).strip()
    ccs = [x for x in sc[sc.clean == c].country if x not in done_cc.get(c, set())]
    if dec in ("1", "2", "3", "1.0", "2.0", "3.0"):
        exp = {"*": ("ROR", r[f"candidate_{dec[0]}_id"], "?")}
    elif dec.upper() == "W":
        exp = {"*": w_outcome(r.web_kind, r.web_value) if r.web_kind else ("ROR", r.candidate_1_id, "?")}
    elif c in OTHER:
        exp = OTHER[c]
    else:
        missing.append(c)
        continue
    for cc in ccs:
        e = exp.get(cc, exp.get("*"))
        if e is None:
            continue
        rows.append(dict(clean=c, country=cc, decision=dec[:60], exp_kind=e[0], exp_id=e[1], exp_type=e[2]))
out = pd.DataFrame(rows)
out.to_csv(f"{W}/rules/decisions_expected.csv", index=False)
print("decided rows:", len(d), "| expected (spelling, country) pairs:", len(out), "| OTHER rows not mapped:", missing)
