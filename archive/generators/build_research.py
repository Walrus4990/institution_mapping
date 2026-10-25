"""One-off: turn the step-5b web research (web_suggestions_src.py) into research.csv, the research record the rules engine reads.
Evidence levels and names below are the record of what was actually done during research (14 Oct 2026)."""
import runpy, sys
import pandas as pd

W = sys.argv[1]
S = runpy.run_path(f"{W}/web_suggestions_src.py")["S"]
todo = pd.read_csv(f"{W}/web_todo.csv", keep_default_na=False)

# rows where a web search was actually run (index into web_todo.csv)
WEB_SEARCHED = {5, 9, 12, 14, 22, 23, 26, 32, 33, 47, 50, 53, 64, 68, 69, 71, 74, 75, 79, 81, 82, 86, 95, 97, 99, 100,
                112, 117, 122, 137, 140, 144, 145, 180, 190, 191, 197, 198}
# proper names for organisations recorded as a category code in 5b
NAMES = {9: ("Colegio Médico de Honduras", "HN"), 12: ("Federal Teaching Hospital Gombe", "NG"), 14: ("ISPOR", ""),
         26: ("Babcock University Teaching Hospital", "NG"), 33: ("International Youth Neuroscience Association", ""),
         71: ("International Youth Neuroscience Association", ""), 50: ("Coast General Teaching and Referral Hospital", "KE"),
         69: ("International Blantyre Cancer Centre", "MW")}
# reviewer decisions that change a research record (14 Oct)
REVISED = {43: dict(outcome="ROR", ror_id="057ftxp55", name="WorldQuant University",
                    note="Reviewer: link to the WorldQuant Foundation ROR record, keep the university name.")}
# research done after 5b
EXTRA = [
    dict(clean="institute of gender and children's health research", outcome="NOT_IN_ROR", ror_id="",
         name="Institute of Gender and Children's Health Research (IGCHR)", country="SL", org_type="RESEARCH",
         evidence="web-searched", source="https://iatiregistry.org/publisher/about/igchr_sierraleone",
         note="Registered IATI publisher in Sierra Leone; not in ROR."),
]

# round 2 searches (14 Oct, unattended run): every not-in-ROR organisation with more than one learner
def R2(clean, outcome, name="", cc="", typ="", src="", ror_id="", ev="web-searched", note=""):
    return dict(clean=clean, outcome=outcome, ror_id=ror_id, name=name, country=cc, org_type=typ, evidence=ev, source=src, note=note)
NF = "searched, not found"
EXTRA += [
    R2("mwai kibaki referral hospital", "NOT_IN_ROR", "Mwai Kibaki Referral Hospital", "KE", "HOSPITAL", "https://capitalfm.africa/mwai-kibaki-referral-hospital-begins-independent-operations-after-handover-from-knh/", note="Level 6 hospital, Othaya"),
    R2("arusha technical college", "NOT_IN_ROR", "Arusha Technical College", "TZ", "EDUCATION", "https://en.wikipedia.org/wiki/Arusha_Technical_College"),
    R2("corona management systems", "NOT_IN_ROR", "Corona Management Systems", "", "COMPANY_OR_NGO", "https://www.gatesfoundation.org/about/committed-grants/2024/10/inv-076140"),
    R2("national environment management authority", "NOT_IN_ROR", "National Environment Management Authority (Uganda)", "UG", "GOVERNMENT", "https://en.wikipedia.org/wiki/National_Environment_Management_Authority_of_Uganda"),
    R2("apara innovations", "TYPE", "Apara Innovations", "", "COMPANY_OR_NGO", ev=NF),
    R2("african leadership excellence academy", "NOT_IN_ROR", "Africa Leadership Excellence Academy", "ET", "EDUCATION", "https://www.fanabc.com/english/africa-leadership-excellence-academy-ethiopian-airlines-sign-mou/"),
    R2("development dynamics", "NOT_IN_ROR", "Development Dynamics", "", "COMPANY_OR_NGO", "https://onthinktanks.org/think-tank/development-dynamics/"),
    R2("federal medical centre yenagoa", "NOT_IN_ROR", "Federal Medical Centre, Yenagoa", "NG", "HOSPITAL", "https://fmcyenagoa.org.ng/about-us/"),
    R2("ethiopian engineering corporation", "NOT_IN_ROR", "Ethiopian Engineering Corporation", "", "COMPANY_OR_NGO", "https://eih.et/eec-revenue-hits-8-9-billion-birr-surpassing-annual-plan-by-17/"),
    R2("green growth africa", "NOT_IN_ROR", "Green Growth Africa", "", "COMPANY_OR_NGO", "https://en.wikipedia.org/wiki/Green_Growth_Africa"),
    R2("greenpath research and development champions", "TYPE", "Greenpath Research and Development Champions", "", "RESEARCH", ev=NF),
    R2("impactled africa", "TYPE", "ImpactLed Africa", "", "COMPANY_OR_NGO", ev=NF),
    R2("gcaa", "NOT_IN_ROR", "Ghana Civil Aviation Authority", "GH", "GOVERNMENT", "https://en.wikipedia.org/wiki/Ghana_Civil_Aviation_Authority"),
    R2("kathmandu medical college and teaching hospital", "ROR", "", "", "", "https://ror.org/00tcmr651", ror_id="00tcmr651", ev="ROR lookup"),
    R2("management university of africa", "NOT_IN_ROR", "Management University of Africa", "KE", "EDUCATION", "https://mua.ac.ke/about-mua/"),
    R2("medvax health", "NOT_IN_ROR", "Medvax Health", "", "COMPANY_OR_NGO", "https://thesun.ng/nigerian-startup-medvax-health-beat-usa-86-others-in-global-entrepreneurship-competition-in-dublin-ireland/"),
    R2("methodist university ghana", "ROR", "", "", "", "https://ror.org/05a9sj961", ror_id="05a9sj961", ev="ROR lookup"),
    R2("national university of bangladesh", "ROR", "", "", "", "https://ror.org/045p37n96", ror_id="045p37n96", ev="ROR lookup"),
    R2("reb", "NOT_IN_ROR", "Rwanda Basic Education Board", "RW", "GOVERNMENT", "https://www.devex.com/organizations/rwanda-education-board-reb-131126"),
    R2("south ethiopia agricultural research institute", "NOT_IN_ROR", "South Ethiopia Agricultural Research Institute", "ET", "RESEARCH", "https://dspace7test.ilri.org/items/f734c144-6b3c-4ef2-a16e-13a7c8127523/full"),
    R2("karachi metropolitan university", "NOT_IN_ROR", "Karachi Metropolitan University", "PK", "EDUCATION", "https://en.wikipedia.org/wiki/Karachi_Metropolitan_University"),
    R2("state hospital abeokuta", "TYPE", "State Hospital Abeokuta", "NG", "HOSPITAL", ev=NF),
    R2("we are open co-op", "NOT_IN_ROR", "We Are Open Co-op", "", "COMPANY_OR_NGO", "https://www.uk.coop/directory/we-are-open-co-op"),
    R2("youthrise nigeria", "NOT_IN_ROR", "YouthRISE Nigeria", "NG", "COMPANY_OR_NGO", "https://www.devex.com/organizations/youthrise-nigeria-137329"),
    R2("kiruddu national referral hospital", "NOT_IN_ROR", "Kiruddu National Referral Hospital", "UG", "HOSPITAL", "https://chs.mak.ac.ug/programs/kiruddu-national-referral-hospital"),
    R2("federal medical center onitsha", "NOT_IN_ROR", "Federal Medical Centre, Onitsha", "NG", "HOSPITAL", "https://en.wikipedia.org/wiki/Federal_Medical_Centre,_Onitsha"),
    R2("yobe state hospital management board", "TYPE", "Yobe State Hospital Management Board", "NG", "GOVERNMENT", ev=NF),
    R2("world vision ethiopia", "ROR", "World Vision Ethiopia", "", "COMPANY_OR_NGO", "https://ror.org/01s0tbj55", ror_id="01s0tbj55", note="Country office; international NGO -> its ROR record"),
    R2("systematic reviews network (srn)", "NOT_IN_ROR", "Systematic Reviews Network (SRN)", "", "COMPANY_OR_NGO", "https://risingscholars.net/en/community/srn/"),
    R2("ministry of gender, children, and social protection", "NOT_IN_ROR", "Ministry of Gender, Children and Social Protection", "GH", "GOVERNMENT", "https://www.mogcsp.gov.gh/eu/"),
    R2("probation and aftercare services", "NOT_IN_ROR", "Probation and Aftercare Service", "KE", "GOVERNMENT", "https://probation.go.ke/mandate"),
    R2("directorate of occupational safety and health services", "NOT_IN_ROR", "Directorate of Occupational Safety and Health Services", "KE", "GOVERNMENT", "https://www.doshmis.go.ke/cms/our-history"),
    R2("uganda civil aviation authority", "NOT_IN_ROR", "Uganda Civil Aviation Authority", "UG", "GOVERNMENT", "https://caa.go.ug/about-uganda-caa/"),
    R2("pharmaceutical association of nigeria students", "NOT_IN_ROR", "Pharmaceutical Association of Nigerian Students (PANS)", "NG", "COMPANY_OR_NGO", "https://medicalmirror.org/posts/the-pharmaceutical-association-of-nigeria-students-pans-inaugurates-her-first-ever-physical-youth-leadership-summit"),
    R2("nigerian red cross", "NOT_IN_ROR", "Nigerian Red Cross Society", "NG", "COMPANY_OR_NGO", "https://redcrossnigeria.org/about-us"),
    R2("west african centre for cell biology of infectious pathogens (waccbip), university of ghana", "ROR", "", "", "", "https://ror.org/01r22mr83", ror_id="01r22mr83", ev="ROR lookup", note="R1: research centre of University of Ghana rolls up to the university"),
    R2("cancer health initiative", "TYPE", "Cancer Health Initiative", "", "COMPANY_OR_NGO", ev=NF),
]

rows = []
for i, r in todo.iterrows():
    kind, val, reason, src = S[i]
    ev = "web-searched" if i in WEB_SEARCHED else ("not searched" if ("not searched" in reason or kind == "UNKNOWN" or kind.startswith("CODE:")) else "ROR lookup")
    row = dict(clean=r.clean, ror_id="", name="", country="", org_type="", evidence=ev, source=src, note=reason)
    if kind == "ROR":
        row.update(outcome="ROR", ror_id=val)
    elif kind == "NOT_IN_ROR":
        n, cc, city, web = val.split("|")
        row.update(outcome="NOT_IN_ROR", name=n, country=cc)
    elif kind.startswith("CODE:"):
        n, cc = NAMES.get(i, ("", ""))
        row.update(outcome="TYPE", org_type=kind[5:], name=n, country=cc)
    else:
        row.update(outcome="UNKNOWN")
    row.update(REVISED.get(i, {}))
    rows.append(row)
ext = pd.DataFrame(EXTRA)
rows = [r for r in rows if r["clean"] not in set(ext.clean)] + EXTRA   # later research replaces earlier
out = pd.DataFrame(rows)
out["date"] = "2026-10-14"
out.to_csv(f"{W}/rules/research.csv", index=False)
print(out.outcome.value_counts().to_dict(), "|", out.evidence.value_counts().to_dict())
