# Institution mapping

Learners type the name of their institution in free text ("Univ. of Nairobi", "KNH", "self employed"). This
repository turns every such answer, per learner country, into one coded row: a **ROR ID** (from the
[Research Organization Registry](https://ror.org)) or a **LOCAL ID** for a confirmed organisation that is not in ROR,
a coded name and an org_type. Answers that name no organisation get NOT_APPLICABLE or NOT_SPECIFIED. An answer that
cannot be identified safely stays "not identified", with the reason recorded.

The result is the workbook `output/institution_mapping_YYYY-MM-DD.xlsx`; the data pipeline reads its `mapping` sheet.
The rules are in [`RULEBOOK.md`](RULEBOOK.md), what changed between versions in [`CHANGELOG.md`](CHANGELOG.md).
For the person who looks after the mapping without running code: [`HIL.md`](HIL.md) (human in the loop).
Current version: v25 (25 Oct 2026): 11,163 answers, 22,086 learners.

## Quick start

```
make install                  # pip install -e ".[dev]": the package, pandas, openpyxl, pytest, ruff, radon
make run OUT=/tmp/im/out      # unzip ROR, build the input, run all stages (about 30 minutes)
make test OUT=/tmp/im/out     # unit tests, and the run compared with tests/reference/
```

`make run` is short for the three commands below. Keep `IN_DIR` and `OUT_DIR` **outside the repository**: `raw.csv`
holds what the learners typed, personal data included, until stage 1 removes it.

```
unzip data/external/ror/ror_small.zip -d ROR_DIR
python -m institution_mapping build-input ROR_DIR IN_DIR/raw.csv data/raw/extra_rows_v23.csv
python -m institution_mapping run IN_DIR ROR_DIR OUT_DIR
```

A run reads only `IN_DIR`, `ROR_DIR` and `data/rules/`, and writes only into `OUT_DIR`. The same inputs always give
the same output.

| Output | What it is |
|---|---|
| `OUT_DIR/institution_mapping_final.xlsx` | the deliverable: read me, mapping, organisations, local IDs, retired local IDs, research log |
| `OUT_DIR/mapping_final.csv` | the mapping sheet as CSV |
| `OUT_DIR/decisions_report.csv` | each recorded decision: applied, refused (and why) or not in this input |
| `OUT_DIR/new_local_ids.csv` | LOCAL IDs this run issued |
| `OUT_DIR/work/` | intermediate files: `mapping_NN_<stage>.csv` after each stage, for tracing a row |

## Repository map

```
src/institution_mapping/      the code (a Python package)
  pipeline.py                 the list of stages, in order, and where each reads and writes
  __main__.py                 command line: build-input, run, release
  build_input.py              builds raw.csv from data/raw/
  core/                       shared building blocks
    text.py                   text keys: cleaning (step 1), pipeline key (3.6), word lists
    ror.py                    the ROR snapshot: records, names, parents, successors
    ledger.py                 ledger.csv: the recorded decisions, by batch
    register.py               local_ids.csv: issuing, finding and retiring LOCAL IDs (7.5)
    table.py                  the mapping table: ID columns, row lookup, shared-name suffixes
    org_types.py              org_type from a ROR record or from a name (3.3)
    personal_data.py          step 0 patterns (step 0, step 8)
    fuzzy.py                  the fuzzy spelling score
    norhed.py                 the NORHED partner list
  stages/                     one module per stage, run in the order of pipeline.STAGES
    replay/                   the recorded decision passes of 16-17 Oct 2026, replayed with their conventions
data/
  rules/                      what the rules and decisions need, versioned with the code:
    ledger.csv                  every decision taken by hand, each with its rationale
    local_ids.csv               the permanent LOCAL ID register
    settings.json               rule parameters: word lists, thresholds, international bodies, step 0 patterns
    international_networks.csv  records of each international organisation (6.4)
    local_parents.csv           organisations run by an NGO with a ROR record (6.7)
  raw/                        the inputs as received: client exports, pipeline feedback, extra rows
  external/ror/               the ROR snapshot (ror_small.zip, made by tools/reduce_ror_dump.py)
tests/                        pytest tests; reference/ holds the workbook the code must reproduce
tools/                        helpers for the web search of new answers (not part of a run)
docs/                         QA reports, the client's codes to check, the pipeline's notes
reports/                      outcome lists of a release (changes log, pipeline feedback outcome, search backlog)
output/                       the delivered workbook
archive/                      the previous version (v23)
```

## How a run works

`pipeline.STAGES` lists the 28 stages; each is a module in `stages/` with a function `run(ctx)`. `ctx`
(`pipeline.Run`) knows the run's folders: a stage reads the mapping of the stage before it
(`ctx.read_previous`) and writes its own (`ctx.write`). The numbers in brackets are rulebook sections.

| Stages | Modules | What they do |
|---|---|---|
| 1-5 | `prepare`, `exact_names`, `contained_names`, `non_institutions`, `fuzzy_candidates` | remove personal data and clean (0-1); exact ROR name (2); ROR name or acronym inside the answer (3); no organisation and type-only answers (4); close ROR spellings as candidates |
| 6 | `rules_engine` | the rules on every open spelling and country, tried in order (`Engine.RULES`): research, units, teaching hospitals, ministries, branches, word coverage, fuzzy |
| 7-8 | `assemble`, `typo_pass` | one outcome per answer and country; typos and close spellings in the learner's country |
| 9-24 | `replay.*` | the decision passes of 16-17 Oct 2026; each applies the ledger batches named after it |
| 25 | `owner_rule` | rule 3a: a ministry named with its institution is the owner, not the organisation |
| 26 | `apply_decisions` | every decision since 18 Oct (ledger batch `decisions`); same answer, same code (3.6); international organisations (6.4) |
| 27-28 | `finalise`, `workbook` | one org_type per ID, coded-name conventions, rule codes (`rule_codes.py`), ROR parents, the checks that stop the run; the workbook |

The run stops, and lists the rows, if the output breaks a consistency rule or holds personal data (rulebook step 8).
`python -m institution_mapping run IN ROR OUT --from-stage apply_decisions` re-runs the last stages on an earlier
run's `OUT/work`, which is quicker when only decisions changed.

## Coding new answers

1. Put the new export in `data/raw/` and run (old answers come out as before: the ledger and the register hold
   every earlier decision and ID).
2. List what still needs a web search, without repeating a search already done:
   ```
   python tools/check_against_ledger.py IN_DIR/raw.csv data/rules/ledger.csv OUT_DIR/mapping_final.csv need_search.csv
   ```
   `same_country` = already decided; `other_country` = decided for a learner elsewhere, read that first;
   `not_in_ledger` and uncoded = search it.
3. Prepare the search: `tools/ror_candidates.py` (ROR candidates per answer), `tools/group_uncoded.py` (similar
   answers grouped, so one search decides them all), `tools/find_ror.py` (look up ROR records by words).
4. Record each result as a row of `data/rules/ledger.csv` with `batch` = `decisions` (by hand, or from a short
   worksheet with `tools/add_decisions.py`):

   | column | content |
   |---|---|
   | `id`, `date` | a new ID (`Dnnnnn`) and the date |
   | `raw_institution`, `country` | the answer, exactly as in the input |
   | `target` | a ROR ID; `TH:<ROR ID>` (teaching hospital on its university's record); `LOCAL` (confirmed, not in ROR); `NS`; `NA`; `TYPE:<org_type>`; `UNC` (stays not identified) |
   | `name` | coded name (required for `LOCAL` and `TH:`) |
   | `org_type`, `org_country` | optional; `org_country` = the organisation's own country for `LOCAL` |
   | `source`, `note` | the web source and what it shows |
   | `rationale_type`, `rationale` | **required**: `source` / `rule` / `client decision` / `human-review decision` / `searched, not found`, and the text |
   | `extra` | `override` to correct a row that is already decided |
   | `rule_code`, `evidence_text` | optional: as they should appear in the output |

   An org_type for all rows of an ID goes in batch `org_type` (`target` = the ID, `org_type`, rationale).
5. Run again and read `OUT_DIR/decisions_report.csv`. A decision is refused without a rationale, on a decided row
   without `override`, for a ROR record abroad that rule 5.2 does not allow, or for `LOCAL` without a name.

## Releasing

```
make run OUT=/tmp/im/out && make test OUT=/tmp/im/out   # the reference test fails where the output changed
python tools/compare_workbooks.py /tmp/im/out/institution_mapping_final.xlsx tests/reference/reference_output.xlsx
python -m institution_mapping release /tmp/im/out      # register -> data/rules/, workbook -> output/ and tests/reference/
```

`output/` holds one workbook only: `release` replaces the previous one (it stays in the git history). IF a row was
added or changed its coding THEN the release gets the next version number: set `VERSION` in
`src/institution_mapping/__init__.py` before the run (it is the workbook's title), add the version to
`CHANGELOG.md` and list the changed rows in `reports/changes_log_vNN.csv`. Then commit.

## Testing and code quality

`pytest` runs the unit tests. With `IM_RUN_DIR` (a run's `OUT_DIR`) and `IM_ROR_DIR` set (as `make test` does) it
also checks that the run reproduces `tests/reference/reference_output.xlsx` cell for cell, and runs the decision
applier on 12 made-up decisions. `make lint` runs ruff; `make quality` prints the measures recorded in
[`docs/qa/code_quality.md`](docs/qa/code_quality.md) (complexity, maintainability, docstring coverage).

Personal data in stored files (step 0 clean-up): `python tools/purge_personal.py data/rules/settings.json FOLDER...`.
