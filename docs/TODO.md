# Next steps

## 1. Straighten out the folders (proposal, waiting for approval)

**Principles**
- One folder per role. People put files in **`input/`**; the code reads `input/` and **`rules/`**; the code writes
  **`output/`**; **`docs/`** is for people to read and is never read by the code. This follows the common split
  between source data, documentation and results.
- `input/` is as flat and simple as `output/`. A file in `input/` is named after what it holds, not after a version
  or a person's role.
- Reference material that people read (schemas, lists that explain the code) goes in `docs/reference/`.
- The current and the previous version stay in the repository. Everything older, or no longer read by anything,
  goes to `archive/` (rule of 25 Oct 2026, applied strictly).

**Proposed layout**

```
input/                                  files that people put in (the code reads them; nothing else goes here)
  unmapped_institutions_2026-10-22.xlsx   the M&E pipeline's lists, one per batch, named by date
  moodle_questionnaire_institution.csv    the three Moodle exports, replaced when a new export arrives
  moodle_custom_field_norhed.csv
  moodle_builtin_field_institution.csv
  answers_not_in_exports.csv              was data/raw/extra_rows_v23.csv (see below)
  ror_v2.14_2026-10-06.zip                the ROR snapshot, named after its ROR release
rules/                                  what people decide; the code reads it (next to RULEBOOK.md)
  ledger.csv                              every decision taken by a person
  local_ids.csv                           the LOCAL ID register
  settings.json                           rule parameters
  international_networks.csv              rule 6.4 table
  local_parents.csv                       rule 6.7 table
output/                                 the one deliverable, replaced at each release
  institution_mapping_YYYY-MM-DD.xlsx
docs/                                   for people only; the code never reads it
  TODO.md
  data_dictionary.md                      new: the columns of every input, rules and output file
  reference/norhed_partners_ror_matching.xlsx   source of the NORHED list in core/norhed.py
  releases/changes_log_v25.csv            the rows changed by the current release
  qa/code_quality.md
archive/
  v24/                                    v24 files kept for comparison (see below)
  README.md
```

**Why `rules/` and not `docs/`.** The ledger, the register and the two rule tables are tables, not data in the
input-output sense. They are still read by the code at every run, and a run cannot work without them. Keeping
them out of `docs/` keeps the promise that `docs/` can be edited freely without changing the mapping. Their
columns would be described in `docs/data_dictionary.md`.

**`data/raw/extra_rows_v23.csv`.** It is not superfluous. It holds 5 answers (5 learners) that were in the v23
input but are in none of the Moodle exports of 21 Oct, such as "Chemlabs Limited" (KE). The input is built from
it, so the 5 rows stay in the mapping. Options:
- (a) keep it, renamed `input/answers_not_in_exports.csv`, with a line in the data dictionary (proposed);
- (b) archive it: the 5 answers leave the mapping, which makes a new version (v26).

**Retired to `archive/v24/`** (superseded, or not read by anything):
- `docs/qa/QA_REPORT_v24.md` (the v24 QA; its open points are done);
- `docs/qa/codes_to_check_v24.csv` (answered; the answers are in the ledger as `D05637` and the CHANGELOG);
- `docs/notes_from_pipeline.md` (the notes of 23 Oct; acted on in v24);
- `reports/changes_log_v24.csv`, `reports/pipeline_unmapped_2026-10-22_outcome.csv` (v24 reports);
- `reports/search_backlog_v24.csv` (empty);
- `archive/v23/` moves to the git-ignored `archive/old/`, as v23 is now two versions back.

`reports/` disappears: the current release's change list goes to `docs/releases/`.

**Code and documents to update with it.** The paths in `build_input.py`, `pipeline.py` (`RULES`), `__main__.py`,
the `Makefile`, the tests, `README.md`, `HIL.md`, `RULEBOOK.md` and `archive/README.md`. The proof that nothing
breaks: a full run gives the same workbook as v25.

## 2. Draft the judgement-call list automatically

The weak point: the judgement-call list (`codes_to_check_vNN.csv`, `HIL.md` step 4) is put together by hand. No
code produces it today, so what reaches the person in the loop depends on the operator's care. The v24 list was
assembled that way, and the four flags on it worked as intended. To make it repeatable, add a step that writes a
draft list automatically, for example:
- acronym matches;
- roll-ups to a record in another country (programmes, networks, country offices);
- NGO-run hospitals and other organisations that might belong to their owner.

The operator would then only review the draft before it goes to the person in the loop.
