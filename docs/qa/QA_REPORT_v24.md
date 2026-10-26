# QA report – institution mapping v23 → v24 (25 Oct 2026)

> File paths in this report are those of 25 Oct 2026, before the repository restructure; `CHANGELOG.md` lists where each file is now (`scripts/` → `src/institution_mapping/` and `data/rules/`, `documents/` → `docs/` and `data/raw/`, `logs/` → `reports/`).

Scope of this session: (1) bring the pipeline's feedback (unmapped list of 22 Oct, `documents/notes_to_institution_mapping.md`)
into the next version of the mapping; (2) quality-assure all v23 outputs: the code (does it run top to bottom), the
rules (are they clear, does the code and the pipeline follow them) and the mapping itself, including the new codes.

Everything below was checked by running the code in a clean container; numbers are from those runs.

---

## 0. Summary

| | Result |
|---|---|
| v23 code, top to bottom | **Runs**, but only on an input that is not in the repository. Rebuilt from the client exports, the first run **stopped after 28 min** (one earlier answer missing). With the 5 missing answers added, the v23 code **reproduces the v23 reference exactly**: every ID, status, org_type, rule, LOCAL ID and research-log row. The only difference is 17 coded names of not-identified rows, which depended on the order of the input rows. Fixed in v24. |
| Tests | T1 (vs reference) fixed so that row order does not matter; T3 (personal data) passes; `test_apply_decisions.py` passes; new T4 (rule 3.6 key) passes. |
| Pipeline feedback | All 922 unmapped answers are covered: 122 new texts are rows of v24, and 800 other spellings are found by the pipeline under its key. 888 are coding complete and 34 not identified (25 of them follow a spelling that was already not identified). The 4 clashes the pipeline found are resolved; rule 3.6 now uses the pipeline's key, and the final check stops the run on any clash. |
| Rules | Mostly clear and followed. Found 8 places where the code or the v23 output does not do what the rulebook says (§3.2). The largest is the NGO/company exception, which coded acronyms to unrelated records abroad. Found 5 places where the rulebook is unclear or silent (§3.1). |
| Mapping | No technical errors: no inactive or unknown IDs, one org_type per ID, every decided row has evidence. 244 v23 rows changed (QA corrections, the code fixes and the web searches); all are in `tests/changes_log_v24.csv`. |
| Open | Your answers to §5 are carried out (§6). The search backlog is done: every not-identified row now has a recorded search or reason (`logs/search_backlog_v24.csv` is empty). Judgement calls for you to check: `documents/QA/codes_to_check_v24.csv`. |

---

## 1. Pipeline feedback (item 1)

**What the pipeline sent.** `pipeline output/unmapped_institutions_2026-10-22.xlsx`: 922 answers (1,648 learners) that
the pipeline could not find in `institution_mapping_2026-10-22.xlsx`, plus the draft note asking for (a) its
normalisation rule in the rulebook, (b) one code per normalised text and country, (c) the 4 clashes settled.

**What I found in it.**
- None of the 922 is in the mapping as typed. That is consistent with the pipeline's exact lookup (rulebook 3.2).
- 799 are the same as a mapping row under the mapping's own cleaning (capitals, accents, end punctuation). One more
  is the same only under the pipeline key (punctuation). That leaves 122 new texts. The pipeline's own count was
  801 / 121; the one-row difference is one answer with a zero-width character, "Pha‌rmacy".
- No personal data in the list (step 0 patterns: 0 hits). Countries are all ISO-2; 76 rows have no country.
- **Why so many spellings were missing (hypothesis, needs your check):** the client exports look grouped
  case- and space-insensitively. One example is "TANZANIA INSTITUTE OF ACCOUNTANCY " (548 learners, with a trailing
  space) in the questionnaire export, while the pipeline sees "Tanzania institute of accountancy" (244 learners) as a
  separate answer. That pattern fits a MySQL-style collation in the export query. If so, the mapping never sees the
  real spellings and its `learners` column belongs to the representative spelling only. See question Q1.
- Many of the 122 new texts are faculty, department and subject names ("Biology", "School of Law",
  "Mekelle University, Philosophy Department"), mostly with no country and mostly around Jimma and Mekelle
  universities. They look like answers to a department question, or "other" texts given next to a NORHED dropdown
  choice (Q2).

**What v24 does with it.**
- `tools/build_raw.py` builds the input from the three client exports **plus every pipeline unmapped list**, so the
  pipeline's spellings become rows of the mapping. Until the pipeline normalises, its exact lookup then finds them.
- **Rule 3.6 widened** (rulebook 3.6, `common.pipeline_key`, `common.same_answer_groups`). Two answers in the same
  country are the same answer if they clean alike (step 1) **or** have the same pipeline key. The key follows the
  pipeline note exactly: lower case, accents removed, the listed punctuation removed, spaces collapsed. Groups are
  closed under both keys. An open spelling takes the code of its decided twin. The final check (step 30, 8.9) stops
  the run and lists the rows if two spellings of one answer carry different codes. The mapping keeps the text as
  typed and does not supply keys (as the note proposes).
- The 4 clashes:

  | Country | Spellings | v24 outcome |
  |---|---|---|
  | MW | St Anne's / St. Anne's Community Hospital | both **LOCAL-0876, St. Anne's Community Hospital, Chilumba**. v23's LOCAL-0238 is St Anne's *Hospital*, Nkhotakota, a different hospital ([Inter Care](https://intercare.org.uk/?p=7356), [Karonga Diocese](https://www.karongadiocese.org/?p=329)): the v23 code was wrong. |
  | NP | Bharatpur Eye Hospital / .Bharatpur Eye Hospital | both **LOCAL-0833** (own ID, as Mechi Eye Hospital by human review); the 16 Oct roll-up to Nepal Netra Jyoti Sangh is replaced. See Q3. |
  | NP | St Xavier's / St. Xavier's College | both **LOCAL-0068** (St. Xavier's College, Maitighar) |
  | UG | Geospatial Research Forum GRF / (GRF) | both **LOCAL-0589** |

- New texts: of the 122 new texts, 113 are coding complete (70 NOT_SPECIFIED: faculty, department and subject names; 18 roll up to their university; 21 ROR matches; 1 LOCAL; 3 type only or NOT_APPLICABLE) and 9 not identified. 800 spellings of known answers follow those answers; 26 of them were already not identified in v23 and stay so. Outcome per answer: `logs/pipeline_unmapped_2026-10-22_outcome.csv`.

---

## 2. Code (item 2a): does it run top to bottom?

| # | Finding | Severity | v24 |
|---|---|---|---|
| C1 | **The run is not reproducible from the repository.** `raw.csv` (the v23 input) is not in the repo, no script builds it, and 5 of its answers are in none of the three client exports ("Chemlabs Limited" KE, "DDSB" CA, "Rwanda Polytechnic – Integrated Polytechnic Regional College Musanze" RW, "um" MY, "University of Aden" YE). | high | `tools/build_raw.py` + `inputs/extra_rows_v23.csv`. The built `raw.csv` holds personal data until step 0, so it stays outside the repo. |
| C2 | **The run stops when an earlier answer is not in a new export.** Steps 13–29 assert that every ledger row is in the input. The first run stopped after 28 min on "Chemlabs Limited". In the cycle with the pipeline this will happen whenever an export changes. | high | Fixed: `common.present()` skips and counts such decisions (13 steps changed); rulebook 9. |
| C3 | Output depended on the order of the rows in `raw.csv`: ties in "most learners" were broken by input order (17 coded names of not-identified rows changed). | medium | Fixed: ties broken by the text (steps 1, 8). Verified: a second full v24 run on the input rows in random order gives an identical mapping, LOCAL IDs and organisations. |
| C4 | With the same input the v23 code **reproduces `tests/reference_output.xlsx` exactly** (mapping, organisations, local IDs, retired local IDs, research log), apart from C3. | – | – |
| C5 | Tests: T1 failed on any change of row order. T3 and `test_apply_decisions.py` pass. | low | T1 matches rows on (answer, country). New T4 for rule 3.6. |
| C6 | New LOCAL IDs issued during a run are written only to `OUT/work/rules/local_ids.csv`. The permanent register in `scripts/` is not updated, so the IDs are "permanent" only because the next run issues the same numbers. | medium | v24 register copied back (LOCAL-1147 … LOCAL-1161). Recommend making this a step of the release (Q6). |
| C7 | `apply_decisions.py`: the rule 3.6 twin step needed the decided twins to agree on org_type and coded name, so "National youth service corps" (NG) stayed open next to two coded spellings. A UNC correction of a coded row kept the wrong record's name. A LOCAL decision whose ID was retired for a ROR record kept rule code LOCAL. An org_type was empty for ROR records whose types give none (rule 3.3 point 2 says: from the name). | medium | All fixed; step 30 also checks that ROR codes go with ROR IDs and LOCAL codes with LOCAL IDs. |
| C8 | Run time: 28 min in this container (README said 13); steps 5 and 11 take most of it. | info | README. |
| C9 | Stale documentation: README listed `norhed.xlsx` as an input (the list is hard-coded in `norhed.py`); archive README said 614 IDs; a comment in `common.py` contradicted rulebook 3.3. | low | Fixed. |

## 3. Rules (item 2b)

### 3.1 Clarity: where the rulebook is silent or unclear
| # | Point | v24 |
|---|---|---|
| R1 | Rule 3.6 covered capitals, accents and end punctuation; the pipeline also ignores inner punctuation. | Widened (pipeline key). |
| R2 | 3.2 says `raw_institution` is "exactly as typed", but step 1 trims spaces at the ends, and answers that differ only by them are one row. | Stated in 3.2. |
| R3 | 4.2/4.3: "TVET" was typed EDUCATION under 4.3, which covers only kinds outside the education words. | TVET added to 4.2 (NOT_SPECIFIED). |
| R4 | Hospitals run by a national NGO network (Nepal Netra Jyoti Sangh): the 16 Oct search rolled them up ("group rule"), the 17 Oct human review gave Mechi Eye Hospital its own ID, the 21 Oct search gave .Bharatpur its own ID. The rulebook says nothing. | Q3. |
| R5 | 4.2 says a bare town name is NOT_SPECIFIED ("Jigjiga"), but a 14 Oct research decision codes "Jimma" (no country) to Jimma University. v24 codes "Mekelle" as NOT_SPECIFIED by the rule. | Q4. |

### 3.2 Does the code follow the rules?
| # | Rule | What the code does | Effect | v24 |
|---|---|---|---|---|
| F1 | **5.2**: "acronyms and short names of NGOs or companies [are not coded abroad] unless checked by hand" | The rules engine (`step7_rules.allowed`) accepts **any** ROR record of type nonprofit or company abroad, including for acronyms and generic names. | v23 had wrong IDs, e.g. CHAM (MW) → *Concentration Heat and Momentum* (UK); TRA (TZ) → *Textile Recycling Association*; IMDC (PK) → *International Marine and Dredging Consultants*; iDE (BD) → *Institut für Dokumentologie und Editorik*; CARE (NG, SO) → *Irene Levi Sala Care Archaeological Foundation*; nira (SO), CDC (TZ), SLA (NP), LMC (PK), NRM, CHEC, Ol (NG); "Health research", "National Institute of Technology", "Institute of Public Health" … and in v24 the new "MIT" (ET) → a German company. | 17 v23 rows and 3 new answers (MIT, iDE, Institute of development studies) corrected by decision (right organisation or uncoded). **Code fixed** (Q5, §6): one-word and generic NGO/company names are no longer coded abroad unless the record is in `settings.json` `abroad_checked`. |
| F2 | **5.2 / 6.5**: a government body named without a country is the learner's own country's body; one ID per ministry per country | About 25 national ministries and agencies were left "not identified – abroad", e.g. Ministry of Education (MW ×2, ZM ×2), Ministry of Defence (KE ×2), Ministry of Transport (GH). | 25 rows coded: ROR record in the country, else a LOCAL ID "Ministry of <portfolio>, <country>". 2 left uncoded with a reason (ZW has two education ministries; NG has no federal religious-affairs ministry). |
| F3 | **5.1**: "Learners with no country keep the match" | Steps 3 (contained names) and 11 (typo pass) skip rows without a country, so "Mekelle University, Philosophy Department" (no country) stayed uncoded. Step 3's acronym rule codes *every* country of a spelling once all known countries agree, which moved "IITA" (no country) to the Burundi record when a Burundi learner appeared. | New rows decided by recorded decisions; IITA corrected. **Code fixed** (§6): step 3 codes a learner without a country when exactly one record in the world has the contained name; an international organisation without a country gets the whole organisation's record (6.4). |
| F4 | **5.1**: a record abroad only under 5.2 | Step 2 codes a spelling in all its learner countries when one of them has the record. A few non-specific names are therefore coded abroad: University for Development Studies (GB, 2 rows), University of Medical Sciences and Technology (SA), International University of Africa (YE). | **Code fixed** (§6): step 2 now codes each country separately. The 4 rows were checked by hand and are kept by recorded decisions (`codes_to_check_v24.csv`). |
| F5 | **6.3**: a teaching hospital with its own ROR record uses it | One Bowen University Teaching Hospital row was on the university's ID, next to the hospital's own record. | Fixed (ledger `own_teaching_hospital_17oct`). |
| F6 | **8.2**: an organisation in ROR does not keep a LOCAL ID | SIDRA Institute had LOCAL-1022 next to its ROR record `04trsx227`. | LOCAL-1022 retired. |
| F7 | **7.1**: a confirmed organisation gets an ID | "Independent Electoral and Boundaries Commission" (KE) was recorded as a real organisation on 16 Oct but left uncoded. | LOCAL ID. |
| F8 | **Step 7**: every row not decided by a rule is searched | 474 not-identified rows (476 learners) have no decision in the ledger (evidence "no match"). | Listed in `logs/search_backlog_v24.csv`; not searched in this session (Q7). |

Checked and consistent: step 0 patterns (code = settings = rulebook = test); status labels; rule codes; org_type
from the first ROR type (3.3 point 2); one org_type per ID; shared ROR names get a country; typo pass D threshold
92/5; LOCAL numbering (highest + 1, never reused); every hand decision has a rationale.

### 3.3 Does the pipeline follow them?
Only its output and its note are in the repository, not its code, so this is what can be checked:
- Step 0: the unmapped list holds no answer matching the patterns ✓ (rulebook step 0 and 9).
- Exact lookup by `raw_institution` + `country` ✓: none of the 922 is in the mapping as typed.
- Status values: the note confirms the two labels; the mapping writes only those ✓.
- NORHED flag from `institution_id` and `ror_parent_ids`: the pipeline's code was not available to check.
- The proposed key leaves zero-width characters ("Pha‌rmacy") and typographic apostrophes (’) in place;
  suggest adding them to the pipeline's punctuation list (the mapping would follow; Q8).

## 4. Mapping (item 2c): checks run on v23 and v24

| Check | v23 | v24 |
|---|---|---|
| ROR IDs not in the snapshot / inactive | 0 / 0 | 0 / 0 |
| LOCAL IDs retired or not in the register | 0 | 0 |
| Same answer (3.6, pipeline key) with different codes | 4 groups | 0 (the run stops otherwise) |
| One coded name on two IDs | 2 (Bowen TH, SIDRA) | 0 |
| Acronym/generic name on an unrelated NGO/company record abroad | 17 found | 0 known (see F1) |
| Ministries/agencies named without country left "abroad" | 27 found (incl. 3 new answers) | 2 (with reason) |
| Coded abroad, not international/NGO, name shared in ROR | 3, all justified (named city or client decision) | same |
| Coded abroad with a non-specific name (5.2) | 9, all plausible (F4) | same |
| NOT_APPLICABLE/NOT_SPECIFIED answers that name an organisation | 1 (IEBC) | 0 |
| Not identified, but equal to exactly one in-country ROR name | 0 | 0 |
| Decided rows without evidence | 0 | 0 |
| Uncoded names with HTML entities ("&amp;") | 1 | 0 |
| Not identified with no recorded search (step 7) | about 470 | 0 (all searched) |

Outcome of v24: see `RULEBOOK_v24.md` section 1 and the workbook's read-me sheet. Every v23 row whose ID or status
changed is in `tests/changes_log_v24.csv` with its rule and evidence.

## 5. Questions for you

- **Q1 (exports).** Are the client exports grouped case-insensitively (database collation)? If yes, either export
  with a binary collation, or treat the pipeline's unmapped lists as the main source of spellings. Learners are
  currently counted twice for the pipeline's spellings: once under the export's representative spelling, once on
  the pipeline's row. Only the `learners` column, which the pipeline does not read, is affected.
- **Q2 (departments).** The new no-country answers look like department or "other" texts given next to a NORHED
  dropdown choice. Does the pipeline have the dropdown value for these learners? If yes, "School of Law" with
  dropdown "Jimma University" could roll up to Jimma University instead of NOT_SPECIFIED.
- **Q3 (NGO-run hospitals).** Should hospitals of a national NGO network (Nepal Netra Jyoti Sangh) roll up to the
  network or have their own IDs? v24: own ID for Bharatpur and Mechi; Himalaya Eye Hospital still rolls up.
- **Q4 (bare town names).** "Jimma" (no country) is coded to Jimma University by a 14 Oct decision; rule 4.2 says
  NOT_SPECIFIED. Withdraw the decision?
- **Q5 (code fixes).** May I change the code so that new answers follow 5.1/5.2 (F1, F3, F4)? That means blocking
  acronyms and generic names from the NGO/company exception, giving learners without a country contained and typo
  matches, and step 3 acronyms per country. It changes a few dozen v23 rows; I would list every one, as for v24.
- **Q6 (register).** Copy the run's `local_ids.csv` back into `scripts/` as part of each release (done for v24)?
- **Q7 (search backlog).** 474 rows were never searched. Search them now, by country and cluster
  (`tools/group_uncoded.py`)?
- **Q8 (pipeline key).** Ask the pipeline to also remove zero-width characters and ’ ‘ “ ”?
- **Q9 (personal data in the repository).** `documents/source files from client/moodle curstom field with NORHED.csv`
  holds the 7 answers removed in step 0 (e-mails and numbers), in the working tree and the git history. Rulebook
  3.1/9 says no file holds them. Remove them from the file (and the history)? I have not touched the client's file.
- **Q10 (NOT_APPLICABLE wording).** "Recently passed out from Garden High School (India), currently not…" is
  NOT_APPLICABLE; fine?

## 6. Your answers (25 Oct 2026) and what was done

| Q | Your answer | Done |
|---|---|---|
| Q1 | The pipeline now normalises spellings before it looks them up. | `build_raw.py` adds a pipeline answer only if its pipeline key is new for its country: 122 of the 922. The other 800 are found by the pipeline under the export's spelling, so their learners are no longer counted twice. v24 now has 800 fewer rows than the first v24 draft; the codes are unchanged. Decisions recorded on a dropped spelling apply to the same answer under the pipeline key (`apply_decisions.py`). |
| Q2 | Leave departments NOT_SPECIFIED; they are merged with the NORHED row after the mapping. | Unchanged (rulebook 10). |
| Q3 | An NGO-run hospital gets its own ID; if the NGO has a ROR record, it goes in the parent column. | New **rule 6.7** and `scripts/local_parents.csv`. Himalaya Eye Hospital gets its own LOCAL ID (LOCAL-1162), as Bharatpur and Mechi did. Mildmay Uganda Hospital gets LOCAL-1163 instead of Mildmay Uganda's record. All four have the NGO's ROR ID in `ror_parent_ids` (step 30). |
| Q4 | (Not answered separately.) | Rule 4.2 applied: "Jimma" (ET and no country) is now NOT_SPECIFIED, as "Jigjiga" is (listed in `codes_to_check_v24.csv`). |
| Q5 | Yes, fix the code. | F1: `step7_rules.py` + `common.specific()` + `settings.json` `abroad_checked`. F3: `step3.py` (no country, unique name) and `apply_decisions.py` (6.4 without a country). F4: `step2.py` (per country, review flag). Effect on the mapping: 5 v24 rows lost their code abroad; 4 of them are unique, specific names and are kept by recorded decisions; "CSRS" (SN) is now uncoded. UNDP was added to the international list (like WHO and UNICEF). |
| Q6/Q7 | Yes, search the backlog. | Done in three rounds of web searches (ledger D05166–D05393, D05398, D05402–D05636): 152 LOCAL IDs, 32 ROR IDs, 3 NOT_SPECIFIED and 277 not identified with the search result as evidence. The backlog is empty. |
| Q9 | Delete the personal-data rows. | The 7 rows are deleted from `documents/source files from client/moodle curstom field with NORHED.csv`. A scan of the whole repository finds no other copy. **They remain in the git history** (initial commit 9cb70ca on `main`). Removing them from the history needs a history rewrite and a force-push by the repository owner (e.g. `git filter-repo`). |
| Tidy | Move old files to the archive; keep only v23; ignore older ones; remove code zips; give the final mapping a standard folder. | `archive/v23/` holds the v23 files. `archive/old/` (v22 and earlier) is git-ignored and no longer tracked. The code zip and the v23 draft duplicate are removed. The final mapping is in `output/`. This report is in `documents/QA/`. |
| Codes to check | – | `documents/QA/codes_to_check_v24.csv`: 29 judgement calls (acronyms read in-country, journals rolled up to their publisher, programmes rolled up to a ministry, records abroad kept by hand, org_type GOVERNMENT for St John Ambulance Ghana, the 6.7 hospitals). |

### ROR snapshot (your question of 25 Oct)
`ROR/ror_small.zip` is not a regional subset: it holds the whole ROR v2.14 dump (6 Oct 2026), 141,387 active records in 232 countries (Norway 2,030, Sweden 1,753, United Kingdom 8,341, United States 35,585), plus the inactive and withdrawn records that name a successor. Only inactive records without a successor are left out (`ROR/ror_asia_africa.py`, `KEEP_COUNTRIES = None`). All 2,512 ROR IDs in v24 are in the snapshot; none is missing. Pulling the full dump would therefore add no northern institutions.
