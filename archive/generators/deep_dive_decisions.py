"""Turn the deep dive (rules/deep_dive.csv) into research records the rules engine reads.
Links to an already-coded organisation are applied automatically (R6: near-identical spellings take the same decision),
except the judgement calls listed below. Clusters of uncoded spellings were looked up in ROR / searched online (15 Oct)."""
import sys
import pandas as pd

W = sys.argv[1]
import os
passes = [f"{W}/rules/deep_dive_pass1.csv", f"{W}/rules/deep_dive_pass2.csv"]
L = pd.concat([pd.read_csv(p_, keep_default_na=False) for p_ in passes if os.path.exists(p_)])
L = L.assign(_has=(L.link != "") | (L.cluster != "")).sort_values("_has", ascending=False).drop_duplicates(["clean", "country"]).drop(columns="_has")
reg = pd.read_csv(f"{W}/rules/local_ids.csv", keep_default_na=False, dtype=str)
f = pd.read_csv(f"{W}/rules/final_pairs.csv", keep_default_na=False)   # frozen 15 Oct file shipped with the scripts (not this run's step 8)
loc_name = dict(zip(f.institution_id, f.canonical_name))
loc_cc = dict(zip(reg.local_id, reg.country))

# judgement calls on automatic links (Claude, 15 Oct) -> keep uncoded, or make it a suggestion for the reviewer
KEEP = {  # ambiguous or wrong link: leave uncoded
    "lasustech": "Lagos State University of Science and Technology, not LAUTECH",
    "bmc": "acronym used by several Pakistani medical colleges", "cms": "ambiguous acronym", "fsu": "ambiguous acronym",
    "kmc": "KMC in Nepal is usually Kathmandu Medical College, not KIST", "hust": "reviewer decided HUST stays uncoded",
    "makerere/nvri": "names two organisations", "nihr gsu nigeria hub": "unclear which GSU",
    "jkuat/aphrc": "names two organisations",
    "national institute for medical research/mwanza intervention trials unit(mitu)": "names two organisations",
}
SUGGEST = {  # plausible but not certain: pre-filled suggestion in the review sheet
    "khyber medical": "", "mansoura new national university": "", "ministry of health- addis ababa university": "",
    "vietnam national university of science": "05w54hk79", "ziauddin university hospital": "",
    "lautechth": "03bag5a72",
}
FIX = {  # link corrected by hand
    "mrc/uvri and lshtm": "02qzk8434",
    "nepal injury research centre (nirc), department of community medicine, kathmandu medical college (kmc)": "00tcmr651",
}
# clusters of uncoded spellings (all with 2+ learners): ROR lookups and online searches, 15 Oct
CL = {
    "center for injury prevention and research bangladesh": ("NOT_IN_ROR", "", "Centre for Injury Prevention and Research Bangladesh (CIPRB)", "BD", "RESEARCH", "https://ciprb.org/about-ciprb"),
    "yirgalem hospital medical college": ("TYPE", "", "Yirgalem Hospital Medical College", "ET", "EDUCATION", "searched, not found"),
    "community health nurses training school, akim oda": ("NOT_IN_ROR", "", "Community Health Nursing Training College, Akim Oda", "GH", "EDUCATION", "https://www.graphic.com.gh/news/education/450-graduate-from-oda-community-health-training-college.html"),
    "csir soil research institute": ("ROR", "03ad6kn10", "", "", "", "R1: CSIR institute rolls up to CSIR"),
    "euracare multi specialist hospital": ("NOT_IN_ROR", "", "Euracare Multi-Specialist Hospital", "GH", "HOSPITAL", "https://citinewsroom.com/2024/01/euracare-hospital-celebrates-dr-sarkodies-milestone-in-medical-history/"),
    "ministry of trade, agribusiness and industry": ("NOT_IN_ROR", "", "Ministry of Trade, Agribusiness and Industry", "GH", "GOVERNMENT", "https://www.graphic.com.gh/news/general-news/ghana-to-shift-from-raw-material-exports-to-job-creating-economy-trade-minister.html"),
    "mrc@lshtm": ("ROR", "025wfj672", "", "", "", "MRC Unit The Gambia at LSHTM"),
    "modern college of arts, commerce and science": ("NOT_IN_ROR", "", "Modern College of Arts, Science and Commerce, Pune", "IN", "EDUCATION", "https://en.wikipedia.org/wiki/Modern_College_of_Arts,_Science_and_Commerce"),
    "chemical society of lesotho": ("TYPE", "", "Chemical Society of Lesotho", "LS", "COMPANY_OR_NGO", "searched, not found"),
    "malawi liverpool wellcome programme": ("ROR", "03tebt685", "", "", "", "spelling of MLW"),
    "center for clinical care and clinical research": ("ROR", "00tgp6v56", "", "", "", "Center for Clinical Care and Research in Nigeria"),
    "evangel university akaeze": ("NOT_IN_ROR", "", "Evangel University, Akaeze", "NG", "EDUCATION", "https://en.wikipedia.org/wiki/Evangel_University,_Okpoto"),
    "ispor - heor unn": ("ROR", "01sn1yx84", "", "", "", "ISPOR student chapter at UNN (as reviewer accepted for 'ISPOR UNN')"),
    "osun state hospital management board": ("NOT_IN_ROR", "", "Osun State Hospital Management Board", "NG", "GOVERNMENT", "https://newtelegraphng.com/adeleke-has-saved-lives-with-modern-facilities-in-osun-phcs-osshmb-chair/"),
    "university of the people": ("ROR", "008w8py05", "", "", "", "online university: international, like WorldQuant (reviewer decision)"),
    "usmanu dan fodiyo university sokoto": ("ROR", "006er0w72", "", "", "", "spelling of Usmanu Danfodiyo University"),
    "apara innovations": ("TYPE", "", "Apara Innovations", "", "COMPANY_OR_NGO", "searched, not found"),
    "nepal injury research centre": ("ROR", "00tcmr651", "", "", "", "R1: research centre of Kathmandu Medical College (https://kmc.edu.np/knowledge/research/nihr-global-health-research-group-on-nepal-injury-research)"),
    "jinnah postgraduate medical centre, karachi": ("ROR", "00952fj37", "", "", "", "spelling of JPMC"),
    "people university of medical and health sciences, nawabshah": ("ROR", "024m1xa82", "", "", "", "spelling"),
    "faculty of organizational sciences": ("ROR", "02qsmb048", "", "", "", "R1: faculty of University of Belgrade"),
    "innovation centre of faculty of technology and metallurgy": ("ROR", "02qsmb048", "", "", "", "R1: unit of University of Belgrade"),
    "iprc musanze": ("ROR", "00w5bze11", "Rwanda Polytechnic – Musanze College", "", "", "IPRC Musanze is the former name of RP Musanze College"),
    "rp-gishari college": ("ROR", "00w5bze11", "", "", "", "college of Rwanda Polytechnic"),
    "nm-aist arusha": ("ROR", "041vsn055", "", "", "", "Nelson Mandela African Institution of Science and Technology"),
    "centre for rapid evidence synthesis": ("ROR", "03dmz0111", "", "", "", "R1: ACRES is a centre of Makerere University (https://ingsa.org/resources/acres/)"),
    "training, education and empowerment for neighborhood sustainability": ("TYPE", "", "Training, Education and Empowerment for Neighbourhoods", "UG", "COMPANY_OR_NGO", "searched, not found"),
    "hcm-ussh": ("ROR", "02c6yhw44", "", "", "", "HCMC University of Social Sciences and Humanities"),
    "vnuhcm-university of science": ("ROR", "05jfbgm49", "", "", "", "Ho Chi Minh City University of Science"),
}

rows = []
def add(clean, outcome, ror_id="", name="", cc="", typ="", evidence="deep dive", source="", note=""):
    rows.append(dict(clean=clean, outcome=outcome, ror_id=ror_id, name=name, country=cc, org_type=typ, evidence=evidence,
                     source=source, note=note, date="2026-10-15"))

for r in L.itertuples(index=False):
    c = r.clean
    if c in FIX:
        add(c, "ROR", FIX[c], evidence="deep dive", note="link corrected by hand"); continue
    if r.cluster:   # handled below
        continue
    if not r.link: continue
    if c in KEEP or any(c.startswith(k) and len(k) > 12 for k in KEEP): continue
    if c in SUGGEST:
        add(c, "SUGGEST", SUGGEST[c] or r.target_id, evidence="deep dive", note=f"possible match: {r.target_name}"); continue
    if r.target_id.startswith("LOCAL"):
        add(c, "NOT_IN_ROR", name=loc_name[r.target_id], cc=loc_cc.get(r.target_id, ""), evidence="web-searched",
            note=f"R6: same organisation as coded spelling ({r.link})")
    else:
        add(c, "ROR", r.target_id, note=f"R6: same organisation as coded spelling ({r.link}, score {r.score})")

for cl, g in L[L.cluster != ""].groupby("cluster"):
    members = g.clean.tolist()
    hit = next((CL[m] for m in members if m in CL), None) or next((v for k, v in CL.items() if any(k in m or m in k for m in members)), None)
    if hit is None:
        print("cluster without decision:", members); continue
    outcome, rid, name, cc, typ, src = hit
    ev = "searched, not found" if src == "searched, not found" else ("web-searched" if src.startswith("http") else "deep dive")
    for m in members:
        add(m, outcome, rid, name, cc, typ, ev, src if src.startswith("http") else "", f"R6 cluster: {' | '.join(members)}" + ("" if src.startswith("http") or ev != "deep dive" else f" ({src})"))

out = pd.DataFrame(rows)
out.to_csv(f"{W}/rules/research_deepdive.csv", index=False)
print(out.outcome.value_counts().to_dict(), "| spellings:", len(out))
