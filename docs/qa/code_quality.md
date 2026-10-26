# Code quality: before and after the restructure (25 Oct 2026)

Measured on the pipeline code only: before = `scripts/` at `origin/main` (commit `c2045b9`), after =
`src/institution_mapping/`. Same tools and settings for both (`pyproject.toml`); `make quality` repeats the after
column.

## Correctness first

The restructure is checked against the old code, not only by tests:

- The old code was run on the v24 input; its workbook equals `tests/reference/reference_output.xlsx` cell for cell.
- The new code was run on the same input. Every intermediate file the two have in common (46 files: cleaned
  spellings, matches, engine output, every stage's mapping, the LOCAL register, the decisions report) is identical
  cell for cell. The workbook is identical on all six sheets, except the title, which now reads v24 as in the
  delivered copy.
- `pytest` (194 tests): personal-data patterns, same-answer grouping, the rulebook's references to the code and back, 12 made-up ledger decisions through the
  decision applier, and the run against the reference workbook.

## Measures

| Measure | Tool | Before | After | What it says |
|---|---|---|---|---|
| Lint findings | ruff (pycodestyle, pyflakes, bugbear, simplify, naming, complexity) | 672 | 0 | style errors, unused or shadowed names, likely bugs |
| Lines over 120 characters | ruff E501 | 286 | 0 | lines readable without scrolling |
| Several statements on one line | ruff E701/E702 | 253 | 0 | `a = 1; b = 2` hides steps |
| Code inside functions or classes | own count (ast) | 31 % | 84 % | the rest is script code at module level: no name, no docstring, cannot be tested or measured |
| Functions measured | radon cc | 118 | 302 | smaller, named steps |
| Average cyclomatic complexity | radon cc | 6.1 (B) | 5.0 (A/B) | decisions per function; ≤ 10 is easy to follow |
| Most complex function | radon cc | 169 (F, step 7 `decide`) | 32 (E, `ContainedNames.decide`) | the old rules engine was one function of 169 branches; now a list of rules (`Engine.RULES`) tried in order |
| Functions ranked D-F (complexity > 20) | radon cc | 4 (two F: 169 and 60) | 5 (none F; highest 32) | see "Remaining hot spots" |
| Docstring coverage | interrogate | 40 % | 100 % | every module, class and function says what it does |
| Repeated code (examples) | grep | ROR snapshot read in 12 places; `ror_url` built by hand 16 times; ROR type lookup written out 8 times; row lookup + assert 13 times | 1 reader (`core/ror.py`); 1 function (`table.id_fields`); 1 function (`org_types`); 1 function (`table.row_of`) | DRY: one place to change |
| Files written that nothing reads | review | 4 (draft workbook, review sheet, unmatched list, per-stage new-ID files) | 0 | less to run, less to explain |
| Run time, v24 input | `time` | 27.5 min | 25.0 min | the ROR snapshot and ledger are read once per run; no draft workbook |

Total lines grew (3,177 → 4,864 non-blank code lines) because of the docstrings and because `ruff format` puts
each argument of a long call on its own line; the logic itself is shorter (duplicates removed, unused code deleted).

## Remaining hot spots

Five functions are still above complexity 20: `ContainedNames.decide` (32), `TypoMatcher.fuzzy` (28),
`Engine.exact_name` (26), `replay/review.apply_review` (23) and `decide_acronym` (21). Each is one rule of the rulebook
written as an ordered list of IF/THEN cases. They were kept whole because the order of the cases is the rule; splitting
them would spread one rule over several functions. Their docstrings give the rulebook section.

The maintainability index (radon mi) ranks `stages/rules_engine.py` C. It is the longest module (the whole rules
engine, about 700 lines, with many regular expressions), and the index falls with module length and with the number of
distinct operators. All other modules rank A or B.

## Practices applied

- Layout: `src/` package (PyPA), code / data / docs / tests / reports separated (Wilson et al., "Good enough
  practices in scientific computing"; Noble, "A quick guide to organizing computational biology projects"),
  `input/` for what people bring, `coding/` for what the code codes with (rules, decisions and the ROR and LOCAL
  registries side by side), `output/` for the one deliverable (Cookiecutter Data Science, adapted).
- One entry point (`python -m institution_mapping`), one list of stages (`pipeline.STAGES`), one context object for
  paths (`pipeline.Run`), so no stage hard-codes a file location.
- README for orientation (what, quick start, map of the repository); history in `CHANGELOG.md` (Keep a Changelog);
  the rules in `coding/RULEBOOK.md`.
- Automated checks: ruff (lint and format), radon (complexity, maintainability), interrogate (docstrings), pytest.
