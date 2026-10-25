# Changelog

What changed between versions of the mapping and of the code. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/): newest first; each version says what was added, changed or
removed. Rule numbers refer to `RULEBOOK.md`; ledger IDs (`Dnnnnn`) to `data/rules/ledger.csv`.

## Unreleased – repository restructure (25 Oct 2026)

The code was reorganised to be easier to read and navigate. **The mapping is unchanged**: a run of the new code on
the v24 input reproduces every intermediate file and the delivered workbook of the old code cell for cell (the
workbook title now reads v24, as in the copy delivered by hand).

Changed
- Code: the `scripts/` folder (31 numbered scripts called by `run_all.sh`) became the package
  `src/institution_mapping/`: `core/` (text keys, ROR snapshot, ledger, LOCAL register, mapping helpers),
  `stages/` (one module per stage, named by what it does) and `stages/replay/` (the 16-17 Oct passes).
  `pipeline.py` lists the stages in order; `python -m institution_mapping run` runs them in one process.
- Duplicated code is shared: one function each for cleaning keys (`core/text.py`), the org_type of a ROR record
  (`core/org_types.py`), the ID columns of a row (`core/table.py`), reading a ledger batch (`core/ledger.py`) and
  reading the ROR snapshot (`core/ror.py`, read once per run instead of once per script). The three review passes
  share one function (`stages/replay/review.py`).
- Long scripts are split into functions and classes: the rules engine is a list of rules tried in order
  (`stages/rules_engine.py`); the decision applier, the finalise stage and the workbook are split into one function
  per rule (rule codes in `stages/rule_codes.py`).
- Data and documents by kind: `data/rules/` (ledger, LOCAL register, settings, networks, NGO parents),
  `data/raw/` (client exports with plain file names, pipeline feedback, extra rows), `data/external/ror/`,
  `docs/` (QA reports, the pipeline's notes), `reports/` (outcome lists), `tests/reference/`.
  `RULEBOOK_v24.md` is `RULEBOOK.md`; the version history is in this file instead of the README.
- Intermediate files: in `OUT_DIR/work/`, mappings named after the stage that wrote them
  (`mapping_08_typo_pass.csv` … `mapping_27_finalise.csv`); one `OUT_DIR/new_local_ids.csv` lists every LOCAL ID a
  run issued (was one file per stage).
- `tools/build_raw.py` is `python -m institution_mapping build-input`; copying the register, workbook and reference
  back after a run is `python -m institution_mapping release` (was by hand).
- Tests run with pytest (`tests/`); the workbook comparison is `tools/compare_workbooks.py`.
- Tools named by what they do: `tools/ror_candidates.py` (was `step17_candidates.py`), `tools/find_ror.py`
  (`rorfind.py`), `tools/reduce_ror_dump.py` (`ROR/ror_asia_africa.py`).

Fixed
- `tools/group_uncoded.py` found no rows in a final mapping: it looked for status `uncoded`, which the final
  mapping writes as `not identified` since v23.
- `tools/ror_candidates.py` needed the columns `row` and `priority` of an old worklist; they are now optional, so the
  not-identified rows of `mapping_final.csv` can be passed directly.

Quality: lint findings 672 → 0, docstring coverage 40 % → 100 %, the largest function from complexity 169 to 32
(`docs/qa/code_quality.md`).

Removed (unused; kept in the git history)
- The draft workbook written after assembly (`institution_mapping.xlsx`); the typo pass reads the same table from CSV.
- `step9_review_sheet.py` (review sheet of 15 Oct, no longer read), `step26_unmatched_list.py` (needed the client's
  list `ret.xlsx`, not in the repository), `tools/step6.py` (needed a file no step writes),
  `tools/step14_clusters.py` (replaced by `tools/group_uncoded.py`), `tools/report_coverage.py` (compared with v22).

## v24 – 25 Oct 2026

Added
- Input: `raw.csv` is built from the three client exports, every pipeline unmapped list and
  `data/raw/extra_rows_v23.csv` (the input of v23 was not in the repository). From the pipeline's lists only the
  answers that are new under the pipeline key are added: the pipeline normalises spellings when it looks them up,
  so other spellings need no row (and would count learners twice).
- Rule 6.7: an organisation run by an NGO keeps its own LOCAL ID; the NGO's ROR ID goes in `ror_parent_ids`
  (`data/rules/local_parents.csv`).
- Decisions of 25 Oct (ledger `D05005`-`D05636`): the 4 clashes the pipeline reported, the pipeline's new answers,
  QA corrections and the web searches of the whole search backlog (rulebook section 10).

Changed
- Rule 3.6 widened: answers are the same answer if they clean alike (step 1) OR have the same pipeline key
  (capitals, accents and punctuation ignored). The open spelling takes the code of its decided twin; the final
  check stops the run on a clash and lists the rows.
- A recorded decision for an answer that is not in the input is skipped and counted; v23 stopped the run.
- A decision recorded on a spelling that is not in the input applies to the same answer under the pipeline key.
- Rules 5.1/5.2: one-word and generic NGO/company names are not coded abroad unless the record is in
  `settings.json` `abroad_checked`; a spelling with learners in several countries is coded per country; a unique
  contained ROR name codes learners without a country.

## v23 – 22 Oct 2026

Added
- Step 0: answers that are personal data (e-mail address, phone/ID/student number, document number) are removed in
  memory before any file is written; patterns in `settings.json` (`personal_data`); the run stops if any output cell
  matches. The 7 such answers and the 12 ledger rows about them were deleted from every file.
- Rule 3.6: answers that clean to the same text in the same country get the same code; rule 6.4: international
  organisations follow `international_networks.csv` (built by `tools/make_networks.py`).

Changed
- Input: all free-text sources in one `raw.csv` (column `source`; learners summed per name and country).
- Output columns: `ror_parent_ids` (ROR's own parent chains) instead of `norhed_partner`; status labels
  `coding complete` / `not identified`.
- Final check: the run stops if two answers with the same cleaned text and country have different codes.

## v22 and earlier (14-21 Oct 2026)

The rules engine (13-15 Oct), the typo pass and the decision passes of 16-17 Oct, rule 3a (17 Oct) and the
decision applier (18 Oct). Their files are in the git history (initial commit `9cb70ca`); the v23 files are in
`archive/v23/`.
