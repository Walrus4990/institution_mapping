# Institution mapping – code (v24, 25 Oct 2026)

Maps user-entered institution names (one row per name and learner country) to a ROR ID or a LOCAL ID, a coded name
and an org_type, following the rulebook (`RULEBOOK_v24.md`; v23 in `archive/v23/`). Output: `output/institution_mapping_YYYY-MM-DD.xlsx`, read directly by
the pipeline (its `mapping` sheet).

What changed from v23 (details in the rulebook, QA in `documents/QA/QA_REPORT_v24.md`):
- Input: `tools/build_raw.py` builds `raw.csv` from the three client exports, every pipeline unmapped list
  (`pipeline output/`) and `inputs/extra_rows_v23.csv` (the input of v23 was not in the repository). From the
  pipeline's lists only the answers that are new under the pipeline key are added: the pipeline normalises
  spellings when it looks them up, so other spellings need no row (and would count learners twice).
- Rule 3.6 widened: answers are the same answer if they clean alike (step 1) OR have the same pipeline key (the
  pipeline's normalisation of 23 Oct: capitals, accents and punctuation ignored; `common.pipeline_key`). The open
  spelling takes the code of its decided twin; the final check stops the run on a clash and lists the rows.
- A recorded decision for an answer that is not in the input is skipped and counted (`common.present`); v23 stopped
  the run (e.g. when one earlier answer was missing from a new export).
- A decision recorded on a spelling that is not in the input applies to the same answer under the pipeline key.
- Rules 5.1/5.2 in the code: one-word and generic NGO/company names are not coded abroad unless the record is in
  `settings.json` `abroad_checked` (step 7); a spelling with learners in several countries is coded per country
  (step 2); a unique contained ROR name codes learners without a country (step 3).
- Rule 6.7: an organisation run by an NGO keeps its own LOCAL ID; the NGO's ROR ID goes in `ror_parent_ids`
  (`scripts/local_parents.csv`, step 30).
- Decisions of 25 Oct (ledger `D05005`-`D05603`): the 4 clashes the pipeline reported, the pipeline's new answers, QA
  corrections and about 430 web searches of the search backlog (see the rulebook, section 10).

What changed from v22 to v23:
- Input: all free-text sources in one `raw.csv` (column `source`; learners summed per name and country).
- Step 0: answers that are personal data (e-mail address, phone/ID/student number, document number) are removed in
  memory before any file is written; patterns in `settings.json` (`personal_data`); the run stops if any output cell
  matches (step30, step31). The 7 such answers and the 12 ledger rows about them were deleted from every file.
- Output columns: `ror_parent_ids` (ROR's own parent chains) instead of `norhed_partner`; status labels
  `coding complete` / `not identified` (step30 writes them; the code keeps final/uncoded inside).
- `apply_decisions.py`: after the ledger decisions, (1) answers that clean to the same text in the same country get
  the same code (rule 3.6), (2) international organisations follow rule 6.4 with `international_networks.csv`
  (rebuild with `python3 -I tools/make_networks.py ROR_DIR scripts/international_networks.csv`).
- Final check: the run stops if two answers with the same cleaned text and country have different codes.

## Run

```
python3 -I tools/build_raw.py ROR_DIR IN_DIR/raw.csv inputs/extra_rows_v23.csv   # keep IN_DIR outside the repo
sh scripts/run_all.sh IN_DIR ROR_DIR OUT_DIR
```

| Input | Where |
|---|---|
| `IN_DIR/raw.csv` | the user-entered names: columns `source`, `raw institution`, `country`, `learners` (built by `tools/build_raw.py`; holds personal data until step 0, so never committed) |
| `IN_DIR/ret.xlsx` | optional: the client's unmatched-universities list, only for the `unmatched_universities.xlsx` report |
| `ROR_DIR/ror_orgs.csv`, `ror_names.csv` | the ROR snapshot (`ror_small.zip`) |
| `scripts/ledger.csv` | every decision taken by hand (web searches, reviewer, client, human review), each with its rationale |
| `scripts/local_ids.csv` | the permanent LOCAL ID register (rulebook 7.5) |
| `scripts/settings.json` | rule parameters (word lists, thresholds, international organisations, personal-data patterns) |
| `scripts/international_networks.csv` | ROR records of each international organisation and the record that stands for it (rule 6.4) |
| `scripts/local_parents.csv` | organisations run by an NGO and the NGO's ROR ID (rule 6.7) |

The run copies `scripts/` into `OUT_DIR/work/rules` and writes only into `OUT_DIR`; nothing next to the scripts is
changed, so a run can be repeated and gives the same result (checked: two runs, byte-identical in all files).
It takes about 13 minutes on a fast machine (28 minutes in the 25 Oct QA container), most of it in step 5 (fuzzy
candidates) and step 11 (typo pass). A faster fuzzy library would score slightly
differently and change which candidates are found, so the standard-library version is kept.

Output: `OUT_DIR/institution_mapping_final.xlsx` (sheets: read me, mapping, organisations, local IDs, retired local IDs,
research log) and `OUT_DIR/mapping_final.csv`. Intermediate files (`mapping_v*.csv`) are left for tracing a row.

## What runs, in order

| Stage | Scripts | Applies to |
|---|---|---|
| Rules engine (13-15 Oct design) | `step1`-`step5` (clean, exact, contained/acronym, non-institutions, fuzzy), `make_unmatched_after3`, `make_engine_input`, `export_ledger`, `step7_rules` + `validate`, `step8_assemble`, `step9`, `step10` | every answer |
| Typo pass | `step11_typo_pass` | every answer still open |
| 16-17 Oct history | `step13`-`step29` | re-applies the decisions recorded for those passes (ledger batches named after them) with the conventions of their day; also holds rules (word order 16, NA check 19, unique names 22, website-confirmed 25, known organisations 27) |
| Rule 3a (17 Oct, v21) | `step29b_owner_rule` | every answer coded to a ministry/government whose text names an institution |
| New decisions | `apply_decisions` | ledger batch `decisions` (one documented behaviour, see below) |
| Final output | `step30_finalise` (one org_type per ID, coded-name conventions, rule codes, consistency checks), `step31_workbook` | all rows |

Steps 18, 23, 24 and 28 apply their decisions with slightly different conventions (see `logs/questions_for_client.csv`).
They are kept as they are so that v21 is reproduced; new decisions never go through them.

## Coding new answers

1. Put the new export in `IN_DIR/raw.csv` (all rows, old and new) and run `run_all.sh`.
   Old rows come out as before: the ledger and the register hold every earlier decision and ID.
2. List what still needs a search, without repeating searches already done:
   ```
   python3 -I tools/check_against_ledger.py IN_DIR/raw.csv scripts/ledger.csv OUT_DIR/mapping_final.csv need_search.csv
   ```
   `ledger_status`: `same_country` = already decided, do not search; `other_country` = decided for a learner elsewhere,
   read that decision first; `not_in_ledger` + uncoded = search it (`needs_search` = True).
3. Add one row per search result to `scripts/ledger.csv` with `batch` = `decisions`, a new `id`, the date, and:

   | column | content |
   |---|---|
   | `raw_institution`, `country` | the row, exactly as in the input |
   | `target` | a ROR ID; `TH:<ROR ID>` (teaching hospital on its university's record); `LOCAL` (confirmed, not in ROR); `NS`; `NA`; `TYPE:<org_type>`; `UNC` (stays uncoded) |
   | `name` | coded name (required for `LOCAL` and `TH:`) |
   | `org_type`, `org_country` | optional; `org_country` = the organisation's own country for `LOCAL` |
   | `source`, `note` | the web source and what it shows |
   | `rationale_type`, `rationale` | `source` / `rule` / `client decision` / `human-review decision` / `searched, not found` and the text; **required** |
   | `extra` | `override` to correct a row that is already decided (a deliberate correction) |
   | `rule_code`, `evidence_text` | optional: as they should appear in the output |

   An org_type decision for an organisation (all its rows) goes in batch `org_type`: `target` = the ROR or LOCAL ID,
   `org_type`, and the rationale (applied in step 30).
4. Run again. `apply_decisions.py` applies each decision to its row and writes `mapping_v19_decisions_report.csv`:
   `applied`, `refused` (no rationale; row already decided without `override`; ROR record abroad not allowed by rule 5.2;
   LOCAL without a name) or `not in this input`. A LOCAL decision reuses the organisation's existing LOCAL ID
   (lookup by name, former names and country); a new ID is the highest number ever issued + 1.

## Tests

```
sh tests/run_tests.sh OUT_DIR/institution_mapping_final.xlsx
python3 -I tests/test_apply_decisions.py OUT_DIR ROR_DIR
python3 -I tests/test_personal_data.py
python3 -I tests/test_same_answer.py
```
T1: identical to `tests/reference_output.xlsx` (the v24 output: the sources of 21 Oct 2026 and the pipeline's
unmapped list of 22 Oct; the v23 reference is `archive/v23/reference_output_v23.xlsx`). T3: the step 0
patterns remove made-up e-mails and numbers and keep names with numbers in them. `archive/v23/changes_log_v23.csv` lists
every v22 row whose ID or status changed in v23, with its rule and evidence (`archive/v23/`; `tests/changes_log_v24.csv` does the same for v23 → v24).
The second command is a synthetic test of the decision applier (12 cases).
Coverage report: `python3 -I tools/report_coverage.py OUT_DIR institution_mapping_v22.xlsx`.
Personal data in stored files (step 0 clean-up): `python3 -I tools/purge_personal.py scripts/settings.json FOLDER...`.

After a run that issued new LOCAL IDs, copy `OUT_DIR/work/rules/local_ids.csv` back to `scripts/local_ids.csv` (the run
never writes next to the scripts, so the permanent register is updated by hand at each release; v24: LOCAL-1147–1298).
The delivered workbook is `OUT_DIR/institution_mapping_final.xlsx`; v24's copy is `output/institution_mapping_2026-10-25.xlsx`.

## Logs for review

| File | Content |
|---|---|
| `logs/wrong_mappings_log.csv` | rows that looked wrong under the rulebook, with the client's decision of 19 Oct |
| `logs/decisions_without_rationale.csv` | the 174 decisions that had no reason or source; confirmed by the client on 19 Oct (rationale now recorded) |
| `logs/stale_norhed_flags.csv` | the 73 rows whose `norhed_partner` flag did not match their ID in v21 (corrected by the NORHED check) |
| `logs/norhed_false_check.csv` | 19 Oct check of the `False` rows in NORHED countries: 53 rows that looked like a partner, with the outcome of each |
| `logs/pipeline_unmapped_2026-10-22_outcome.csv` | v24: the outcome of each of the 922 answers on the pipeline's unmapped list of 22 Oct |
| `logs/search_backlog_v24.csv` | v24: not-identified rows with no recorded search (rulebook step 7), still to be searched |
| `documents/QA/QA_REPORT_v24.md` | v24 QA of code, rules and mapping, the questions and the answers |
| `documents/QA/codes_to_check_v24.csv` | v24 judgement calls for the client to check |
| `logs/questions_for_client.csv` | points where the rulebook and the code disagreed or were unclear, with the client's answer of 19 Oct |

## Folders

`scripts/` code and the three data files above · `tools/` pre-search check and review helpers (step 14 clusters,
step 17 candidates, step 6, `rorfind.py`; not run by `run_all.sh`) · `tests/` · `logs/` · `output/` the delivered mapping · `documents/QA/` QA reports · `archive/v23/` the previous version
(`archive/old/`, v22 and earlier, is kept locally and ignored by git; see `archive/README.md`).
