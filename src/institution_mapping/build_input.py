"""Builds IN_DIR/raw.csv, the input of a run, from the client's exports and the pipeline's unmapped lists.

Reads data/raw/client/:
  moodle_questionnaire_institution.csv   text = 'questionnaire institution text', else 'questionnaire other text';
                                         country = 'moodle country', else 'questionnaire country' as an ISO code
  moodle_custom_field_norhed.csv         text = 'custom institution text', country, 'n learners'
  moodle_builtin_field_institution.csv   text = 'institution', country, 'n users'
then every data/raw/pipeline_feedback/unmapped_institutions_*.xlsx (columns 'raw institution', 'country',
'learners'), keeping only answers that are new under the pipeline's lookup key, and optional extra CSVs with columns
source, raw institution, country, learners (rows of an earlier input not in the exports: data/raw/extra_rows_v23.csv).
Rows with an empty answer are dropped. Personal data is NOT removed here: stage 1 removes it in memory, so raw.csv
must stay outside the repository (it holds what the learners typed).
"""

from pathlib import Path

import pandas as pd

from .core.ror import read_orgs
from .core.text import pipeline_key
from .pipeline import REPO

RAW = REPO / "data" / "raw"
# questionnaire country spellings that ROR writes differently
COUNTRY_SPELLINGS = {
    "Tanzania, the United Republic of": "TZ",
    "Korea (the Republic of)": "KR",
    "Iran (Islamic Republic of)": "IR",
    "Viet Nam": "VN",
}
COLUMNS = ["source", "raw institution", "country", "learners"]


def _read(name):
    """A client export from data/raw/client/, as text."""
    return pd.read_csv(RAW / "client" / name, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def client_exports(ror_dir):
    """The three client exports as tables with columns source, raw institution, country, learners."""
    q = _read("moodle_questionnaire_institution.csv")
    c = _read("moodle_custom_field_norhed.csv")
    b = _read("moodle_builtin_field_institution.csv")
    o = read_orgs(ror_dir)
    code_of = dict(zip(o.country, o.country_code)) | COUNTRY_SPELLINGS
    text = q["questionnaire institution text"].where(
        q["questionnaire institution text"] != "", q["questionnaire other text"]
    )
    missing = set(q.loc[q["moodle country"] == "", "questionnaire country"]) - set(code_of) - {""}
    assert not missing, f"questionnaire countries without an ISO code: {missing}"
    cc = q["moodle country"].where(
        q["moodle country"] != "", q["questionnaire country"].map(lambda x: code_of.get(x, ""))
    )
    return [
        pd.DataFrame({"source": "questionnaire", "raw institution": text, "country": cc, "learners": q["n learners"]}),
        pd.DataFrame(
            {
                "source": "custom field",
                "raw institution": c["custom institution text"],
                "country": c.country,
                "learners": c["n learners"],
            }
        ),
        pd.DataFrame(
            {"source": "moodle field", "raw institution": b.institution, "country": b.country, "learners": b["n users"]}
        ),
    ]


def new_pipeline_answers(parts):
    """The pipeline's unmapped lists: only answers whose pipeline key (rulebook 3.6) is new for their country. The
    pipeline normalises both sides of a lookup, so another spelling of a known answer is found without a row of its
    own; adding it would count its learners twice."""
    known = {(pipeline_key(a), c) for d in parts for a, c in zip(d["raw institution"], d.country)}
    out = []
    for f in sorted((RAW / "pipeline_feedback").glob("unmapped_institutions_*.xlsx")):
        u = pd.read_excel(f, dtype=str, keep_default_na=False)
        new = [(pipeline_key(a), c) not in known for a, c in zip(u["raw institution"], u.country)]
        print(f.name, "| answers", len(u), "| new under the pipeline key", sum(new))
        u = u[new]
        known |= {(pipeline_key(a), c) for a, c in zip(u["raw institution"], u.country)}
        out.append(
            pd.DataFrame(
                {
                    "source": "pipeline " + f.stem,
                    "raw institution": u["raw institution"],
                    "country": u.country,
                    "learners": u.learners,
                }
            )
        )
    return out


def build(ror_dir, out_csv, extra=()):
    """Write raw.csv: the client exports, the extra rows and the pipeline's new answers."""
    parts = client_exports(ror_dir)
    parts += [pd.read_csv(f, dtype=str, keep_default_na=False)[COLUMNS] for f in extra]
    parts += new_pipeline_answers(parts)
    u = pd.concat(parts, ignore_index=True)
    u = u[u["raw institution"].str.strip() != ""]
    u["learners"] = u.learners.astype(int)
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    u.to_csv(out_csv, index=False)
    print("rows", len(u), "| learners", int(u.learners.sum()), "|", u.groupby("source").size().to_dict())
