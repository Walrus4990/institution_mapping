# Notes for a coding session

Start with `README.md` (repository map, how a run works), `coding/RULEBOOK.md` (the rules, each naming its code),
`HIL.md` (what the person in the loop does) and `docs/TODO.md` (the next steps). To code a client's spreadsheet
(the client path, rulebook section 11), follow `AGENTS.md` instead.

## Running
- `pip install -e ".[dev]"`, then `python -m institution_mapping run OUT_DIR`. A full run takes about 25 minutes:
  run it in the background with a time limit of at least an hour, or it is cut off.
- Keep `OUT_DIR` outside the repository (a scratch folder): `OUT_DIR/work/input/raw.csv` holds personal data.
- `--from-stage apply_decisions` re-runs only the last stages on an earlier run, in a few minutes; enough when only
  `coding/decisions.csv` or those stages changed.
- Tests: `IM_RUN_DIR=OUT_DIR python -m pytest -q`; with `IM_RUN_DIR` they also compare the run with
  `tests/reference/reference_output.xlsx`. Lint: `ruff format` and `ruff check src tests tools`.
- `python tools/compare_workbooks.py OUT_DIR/institution_mapping_final.xlsx tests/reference/reference_output.xlsx`
  lists every changed cell.

## Conventions
- The output must not change unless a rule or decision is meant to change it. Check with the reference workbook.
- Any added or changed row is a new version, numbered in sequence (v26, v27; no v26.1): set `VERSION` in
  `src/institution_mapping/__init__.py`, add a `CHANGELOG.md` entry, list the changed rows in
  `docs/releases/changes_log_vNN.csv`, then `python -m institution_mapping release OUT_DIR`.
- `output/` holds one workbook. `archive/` holds only the previous version; older material leaves the repository
  (it stays in the git history).
- No accumulation of small files: every answer lives in the published mapping (rule 1.4), every person's decision
  in `coding/decisions.csv`, every LOCAL ID in `coding/registries/local_ids.csv`.
- ROR always comes first; a LOCAL ID only stands in for an organisation that has no ROR record (rule 7).
- Every change of rule goes into `coding/RULEBOOK.md` with its `Code:` line; `tests/test_rulebook.py` checks the
  references both ways.
- The person in the loop does not run code. Write to them in plain language, with no code terms.
