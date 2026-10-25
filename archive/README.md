# archive/

Kept for history and provenance only. Nothing here is read by the code.

Rule (25 Oct 2026): the repository keeps the current version and the one before it. Files of older versions are moved
to `archive/old/`, which is git-ignored; they stay in the git history (initial commit `9cb70ca`).

| Folder / file | What it is | Replaced by |
|---|---|---|
| `v23/RULEBOOK_v23.md` | The v23 rulebook. | `RULEBOOK.md` |
| `v23/reference_output_v23.xlsx` | The v23 delivered mapping (T1 reference of the v23 code). | `tests/reference/reference_output.xlsx`, `output/` |
| `v23/changes_log_v23.csv` | v22 rows whose ID or status changed in v23. | `reports/changes_log_v24.csv` |
| `v23/institution_mapping_final_diff.csv` | v23 development diff (`tools/compare_workbooks.py` output). | – |
| `v23/org_type_conflicts_v23.csv`, `v23/review_suggested_rows_v23.csv`, `v23/case_variants_different_codes.csv` | v23 review logs (client decisions of 21–22 Oct, recorded in the ledger). | `ledger.csv` |
| `old/` (git-ignored) | v20–v22: rulebook v20, the 14–17 Oct decision files, generators, register snapshots, stale outputs, v21/v22 test diffs, the 19 Oct review logs. Every decision in them is in `data/rules/ledger.csv`. | `data/rules/ledger.csv`, `data/rules/local_ids.csv` |
