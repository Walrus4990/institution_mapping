# archive/

Kept for history and provenance only. Nothing here is read by the code.

Rule: the repository keeps the current version and the one before it. Files of older versions go to `archive/old/`,
which is git-ignored; they stay in the git history.

| File | What it is | Replaced by |
|---|---|---|
| `v25/changes_log_v25.csv` | the rows v25 changed from v24 | `docs/releases/changes_log_v26.csv` |
| `v25/codes_to_check_v24.csv` | the judgement calls put to the person in the loop, with their answers (applied in v25) | `coding/decisions.csv` (ledger `D05637`) |
| `v25/QA_REPORT_v24.md` | the v24 QA of code, rules and mapping, with the questions and answers | `coding/RULEBOOK.md`, `CHANGELOG.md` |
| `v25/notes_from_pipeline.md` | the notes exchanged with the M&E pipeline team (23 Oct 2026; acted on in v24) | `HIL.md` |
| `old/` (git-ignored) | v24 and earlier: the v23 files, the v24 changes log and outcome lists, `extra_rows_v23.csv` (5 answers of the v23 input, now carried by the published mapping), v20-v22 decision files and generators | `coding/decisions.csv`, `coding/registries/local_ids.csv`, `output/` |
