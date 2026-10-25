# archive/

Kept for history and provenance only. Nothing here is read by `scripts/run_all.sh`.

| Folder / file | What it is | Replaced by |
|---|---|---|
| `decision_sources/` | The decision files of 14-17 Oct (row-number keyed CSVs, research files, the deep-dive passes, settings before 16 Oct). | `scripts/ledger.csv` (every decision, keyed by user-entered name + country, with its rationale). Migrated by `generators/build_ledger.py` and checked: every rebuilt structure equals the original. |
| `generators/` | Scripts that produced the decision files once: `build_research.py` (from the step-5b web research), `build_expected.py` (from the reviewed .ods), `deep_dive.py`, `deep_dive_decisions.py`, `step12_workbook.py` (the chain of intermediate workbooks), `build_ledger.py`, `build_register.py`. | The files they produced are frozen in the ledger / register. |
| `old_registers/` | The LOCAL ID register as it was at each step (snapshots copied back by the old `run_all.sh`), and the 14 Oct register. | `scripts/local_ids.csv` (every ID ever issued, with status, former names, replacement, reason, source). |
| `stale_outputs/` | Output files of older runs that were shipped next to the scripts. | Written by every run into the output folder. |
| `RULEBOOK_v20.md` | The rulebook as shipped with the v20 scripts. | `RULEBOOK_v24.md` in the repository root. |
| `RULEBOOK_v23.md`, `institution_mapping_rulebook_v23_draft.md` | The v23 rulebook (two identical copies). | `RULEBOOK_v24.md`. |
| `reference_output_v23.xlsx` | The v23 output (T1 reference of the v23 code). | `tests/reference_output.xlsx` (v24). |
