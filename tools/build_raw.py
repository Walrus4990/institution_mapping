"""Build IN_DIR/raw.csv (the input of run_all.sh) from the client's exports and the pipeline's unmapped lists.
Usage: python3 -I tools/build_raw.py ROR_DIR OUT_CSV [EXTRA_CSV ...]
  Reads, from documents/source files from client/:
    Moodle questionnaire instituion field.csv   text = 'questionnaire institution text', else 'questionnaire other text';
                                                country = 'moodle country', else 'questionnaire country' as ISO code
    moodle curstom field with NORHED.csv        text = 'custom institution text', country, 'n learners'
    moodle inbuilt field institution.csv        text = 'institution', country, 'n users'
  and, from every pipeline output/unmapped_institutions_*.xlsx (columns 'raw institution', 'country', 'learners'), the
  answers that are new under the pipeline's lookup key (other spellings of a known answer are found by the pipeline).
  EXTRA_CSV: optional files with columns source, raw institution, country, learners (rows that were in an earlier
  input but are not in the exports above, e.g. inputs/extra_rows_v23.csv).
Rows with an empty answer are dropped. Personal data is NOT removed here: step 0 (step1.py) removes it in memory, so
OUT_CSV must stay outside the repository (it holds what the learners typed, personal data included)."""
import glob, os, sys
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROR, OUT = sys.argv[1:3]
EXTRA = sys.argv[3:]
D = os.path.join(ROOT, "documents", "source files from client")
r = lambda f: pd.read_csv(os.path.join(D, f), dtype=str, keep_default_na=False, encoding="utf-8-sig")
q = r("Moodle questionnaire instituion field.csv")
c = r("moodle curstom field with NORHED.csv")
b = r("moodle inbuilt field institution.csv")
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False)
cc_of = dict(zip(o.country, o.country_code))
cc_of.update({"Tanzania, the United Republic of": "TZ", "Korea (the Republic of)": "KR",
              "Iran (Islamic Republic of)": "IR", "Viet Nam": "VN"})   # questionnaire spellings ROR writes differently
q["text"] = q["questionnaire institution text"].where(q["questionnaire institution text"] != "", q["questionnaire other text"])
missing = set(q.loc[q["moodle country"] == "", "questionnaire country"]) - set(cc_of) - {""}
assert not missing, f"questionnaire countries without an ISO code: {missing}"
q["cc"] = q["moodle country"].where(q["moodle country"] != "", q["questionnaire country"].map(lambda x: cc_of.get(x, "")))
parts = [
    pd.DataFrame({"source": "questionnaire", "raw institution": q.text, "country": q.cc, "learners": q["n learners"]}),
    pd.DataFrame({"source": "custom field", "raw institution": c["custom institution text"], "country": c.country, "learners": c["n learners"]}),
    pd.DataFrame({"source": "moodle field", "raw institution": b.institution, "country": b.country, "learners": b["n users"]}),
]
for f in EXTRA:
    parts.append(pd.read_csv(f, dtype=str, keep_default_na=False)[["source", "raw institution", "country", "learners"]])
# The pipeline's unmapped lists: only answers whose pipeline key (rulebook 3.6) is new for their country. The pipeline
# normalises both sides when it looks an answer up, so another spelling of an answer already in the exports is found
# without a row of its own; adding it would count its learners twice (the exports already count them).
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import common
known = {(common.pipeline_key(a), c) for d in parts for a, c in zip(d["raw institution"], d.country)}
for f in sorted(glob.glob(os.path.join(ROOT, "pipeline output", "unmapped_institutions_*.xlsx"))):
    u = pd.read_excel(f, dtype=str, keep_default_na=False)
    new = [(common.pipeline_key(a), c) not in known for a, c in zip(u["raw institution"], u.country)]
    print(os.path.basename(f), "| answers", len(u), "| new under the pipeline key", sum(new))
    u = u[new]
    known |= {(common.pipeline_key(a), c) for a, c in zip(u["raw institution"], u.country)}
    parts.append(pd.DataFrame({"source": "pipeline " + os.path.basename(f)[:-5], "raw institution": u["raw institution"],
                               "country": u.country, "learners": u.learners}))
u = pd.concat(parts, ignore_index=True)
u = u[u["raw institution"].str.strip() != ""]
u["learners"] = u.learners.astype(int)
u.to_csv(OUT, index=False)
print("rows", len(u), "| learners", int(u.learners.sum()), "|", u.groupby("source").size().to_dict())
