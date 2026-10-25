# Institution name mapping – rulebook (v24 draft, 25 Oct 2026)

> Draft. Changed from v23: 3.6 (same answer = same cleaned text OR same pipeline key: the pipeline's normalisation of
> 23 Oct 2026, punctuation ignored), 3.2 (`raw_institution`: spaces at the ends are trimmed; the pipeline's lookup),
> 4.2 (TVET), 8.9 (final check uses 3.6 as widened), 9 (inputs: the client exports and the pipeline's unmapped lists,
> built by `python -m institution_mapping build-input`; a recorded decision for an answer that is no longer in the input is skipped, not an
> error, and one for another spelling of the same answer applies to it; only the pipeline answers that are new
> under the pipeline key are added), 5.1/5.2 (checked by the rules engine: one-word and generic NGO or company names
> are not coded abroad; a spelling with learners in several countries is coded per country; a unique ROR name codes
> learners without a country), 6.7 (organisations run by an NGO: own LOCAL ID, the NGO's ROR ID as parent), 3.2
> (`ror_parent_ids` for 6.7), 10 (decisions of 25 Oct 2026), 1 (v24 figures).
>
> v23 changes (kept): 3.2 (`ror_parent_ids`, no `norhed_partner`), 3.4 (status labels), step 0 (personal data), 3.6,
> 6.4 (international organisations), 8.7 (NORHED flag in the pipeline), 9, 10 (21–22 Oct 2026).

This rulebook describes how the delivered mapping (`institution_mapping_YYYY-MM-DD.xlsx`) is produced. It is written so that the same code and rules can code new answers without human review.

## 1. Outcome

v24 (25 Oct 2026): every answer from all free-text sources, and the answers on the pipeline's unmapped list of 22 Oct 2026 that are new under the pipeline key, was processed: 11,163 rows (one row per user-entered name and learner country), 22,086 learners, 167 learner countries; 7 answers (7 learners) were removed as personal data (step 0). Every row ends in exactly one of these outcomes:

| Outcome | Rows | Learners |
| --- | ---: | ---: |
| Coded with a ROR ID | 6,784 | 16,665 |
| Coded with a LOCAL ID | 1,692 | 2,081 |
| NOT_APPLICABLE (the person has no organisation) | 475 | 920 |
| NOT_SPECIFIED (an organisation is implied but not named) | 487 | 549 |
| Type only (a kind of organisation, no name) | 81 | 97 |
| Not identified (an organisation is named but could not be identified safely) | 1,644 | 1,774 |
| **Total** | **11,163** | **22,086** |

The coded rows use 2,512 ROR IDs and 1,280 LOCAL IDs. The reason a row is not identified is recorded in the `evidence` column. All 11,041 v23 rows are in v24; 244 changed ID or status (`reports/changes_log_v24.csv`; most of them are answers decided by the web searches of 25 Oct). Of the pipeline's 922 answers, 122 are new texts (rows of v24) and 800 are other spellings of answers in the exports, which the pipeline finds under its key; 888 of the 922 are coding complete and 34 not identified (`reports/pipeline_unmapped_2026-10-22_outcome.csv`).

Principle: a wrong ID is worse than no ID. When a rule cannot decide safely, the row stays uncoded.

## 2. Terms

| Term | Meaning |
| --- | --- |
| user-entered name | The answer exactly as the learner typed it (column `raw_institution`). |
| learner's country | The country the learner gave (column `country`, ISO 2-letter code). Empty if not given. |
| ROR | Research Organization Registry, the reference database of organisations (snapshot in `ror_small.zip`). Only active ROR records are used. |
| ROR record | One organisation in ROR. |
| ROR ID | The 9-character identifier of a ROR record (e.g. `01r22mr83`). |
| ROR name | The display name of a ROR record. ROR also stores labels (other languages), aliases and acronyms. |
| LOCAL ID | An identifier `LOCAL-nnnn` issued here for an organisation that exists but has no ROR record. |
| coded name | The name written in column `canonical_name`. |
| parent | The organisation a unit belongs to (university of a faculty, ministry of a department, network of a country office). |
| cleaned text | The answer after step 1 (lower case, accents removed, `&` → "and", spaces and end punctuation trimmed). |
| international organisation | An organisation with ROR records in several countries: an international NGO network, a UN or other intergovernmental body, a CGIAR research centre, or a company group (6.4). |
| personal data | An e-mail address, or a phone, ID, passport or student number, given as the answer (removed in step 0). |

## 3. Output file

### 3.1 File and sheets
File name: `institution_mapping_YYYY-MM-DD.xlsx` (date of the version). The pipeline takes the file with the latest date in its institution_mapping data folder and reads the `mapping` sheet.

| Sheet | Content |
| --- | --- |
| read me | Outcome counts (formulas on the `mapping` sheet), column definitions (marking the columns the pipeline reads), org_type and rule lists. |
| mapping | One row per user-entered name and learner's country. Columns in 3.2. |
| organisations | One row per ROR ID or LOCAL ID used: coded name, other coded names on the same ID (teaching hospital, campus), org_type, learners, number of user-entered names, learners' countries. |
| local IDs | Every LOCAL ID in use: name, organisation's country (empty where not recorded or international), source that confirms the organisation exists. |
| retired local IDs | LOCAL IDs no longer used, what replaced them and why. |
| research log | Every decision taken by hand (web searches with their source, reviewer, client and human-review decisions), one row per decision, with what it rests on (`rationale_type`). Written from `ledger.csv`. |

No sheet, log or ledger holds an answer removed in step 0.

### 3.2 Columns of the `mapping` sheet
The pipeline reads this sheet directly (pipeline note of 22 Oct 2026). Column names must not change. Columns marked
**P** are read by the pipeline; the others are stored but not used.

| Column | P | Content |
| --- | --- | --- |
| `raw_institution` | P | User-entered name as typed (capitals, inner spaces and punctuation unchanged; spaces at the start and end are trimmed, and answers that differ only by them are one row). Each `raw_institution` + `country` pair appears once. The pipeline looks a learner's answer up by this text and `country`, both sides normalised with its key (3.6: capitals, accents and punctuation ignored); until the pipeline uses that key, it matches the text exactly. Answers that are the same answer under 3.6 are separate rows with the same code. Never an answer removed in step 0. |
| `country` | P | Learner's country, ISO 2-letter code, as given; empty if not given. Never changed, except an obvious data-entry slip (GG → GN for a Guinean institute). |
| `learners` | | Number of learners who typed this user-entered name in this country. |
| `canonical_name` | P | Coded name. IF ROR ID: the ROR name, with the additions in section 8. IF LOCAL ID: the organisation's own name (section 7). IF not identified: the tidied user-entered name (section 8). IF NOT_APPLICABLE, NOT_SPECIFIED or type only: empty. |
| `institution_id` | P | ROR ID (9 characters, e.g. `01r22mr83`) or LOCAL ID (`LOCAL-nnnn`). Empty for not identified, NOT_APPLICABLE, NOT_SPECIFIED and type-only rows. |
| `id_kind` | | `ROR`, `LOCAL`, or empty. |
| `ror_url` | | `https://ror.org/<ROR ID>` for ROR IDs, otherwise empty. |
| `ror_parent_ids` | P | Every ROR parent of the row's ROR record, as recorded in ROR, followed upwards (ADR institution_coding, decision 4): each chain from the nearest parent to the top, IDs separated by `/` (`0abc12345/0def67890`); IF the record has two or more parents THEN one chain per parent, chains separated by `|`. Empty IF the row has no ID, OR ROR lists the record without a parent, OR the row has a LOCAL ID (exception: 6.7). Only ROR's own links are used: no parent is added here (decided 22 Oct 2026), also not for international organisations (6.4); the one exception is 6.7 (decided 25 Oct 2026). Most universities are top-level records in ROR, so the column is mostly empty: in v24, 219 of 2,512 ROR IDs (468 rows) have a parent, and 4 LOCAL IDs (7 rows) carry their NGO's ID (6.7). The pipeline uses it, with `institution_id`, to set the NORHED flag. |
| `org_type` | P | Kind of organisation (3.3). |
| `status` | P | `coding complete` or `not identified` (3.4). No other value. |
| `rule` | | Code of the rule that decided the row (3.5). |
| `rule_description` | | The rule code in words. |
| `evidence` | | What the decision rests on for this row: the match found, the web source, or the reason the row is not identified. |

The v22 column `norhed_partner` is dropped (ADR decision 3): the pipeline sets the NORHED flag.

### 3.3 org_type
| Label | Used for |
| --- | --- |
| EDUCATION | University, college, polytechnic, school, or other teaching institution. |
| TEACHING_HOSPITAL | Teaching hospital of a university or medical college. |
| HOSPITAL | Hospital, clinic or health centre that is not a teaching hospital. |
| RESEARCH | Research institute or centre that is not part of a university. |
| GOVERNMENT | Ministry, government agency, regulator, statutory board or commission, local government, intergovernmental body (UN agencies, WHO). |
| COMPANY_OR_NGO | Company, NGO, foundation, association, professional society, church, or other non-governmental organisation. |
| NOT_APPLICABLE | The person has no organisation (section 4.1). |
| NOT_SPECIFIED | The person has an organisation, but the answer does not name it (section 4.1). |
| (empty) | Only on uncoded rows whose name does not show what kind of organisation it is. |

How org_type is set:
1. IF the row is a teaching hospital (section 6) THEN TEACHING_HOSPITAL.
2. ELSE IF the row has a ROR ID THEN from the ROR record's types: the first type listed on the record that is one of education → EDUCATION; healthcare → HOSPITAL; government → GOVERNMENT; facility → RESEARCH; nonprofit or company → COMPANY_OR_NGO. ROR's own order decides when a record has several of them (Kilimanjaro Clinical Research Institute: facility, healthcare → RESEARCH). OTHERWISE (ROR gives only other, funder or archive) from the name, and intergovernmental bodies → GOVERNMENT.
3. ELSE IF the row has a LOCAL ID THEN from the confirmed name: school/college/university/polytechnic/academy → EDUCATION; hospital/clinic/medical centre → HOSPITAL; ministry/department/government/commission/authority/agency/board → GOVERNMENT; research → RESEARCH; OTHERWISE COMPANY_OR_NGO.
4. ELSE (uncoded) from the name when the name shows it; OTHERWISE empty.
5. One organisation, one org_type: all rows with the same ID carry the same org_type, except teaching-hospital rows.

### 3.4 status
Exactly two values (pipeline note of 22 Oct 2026; any other value stops the pipeline run, so a new label is agreed
with the pipeline first). They replace the v22 labels `final` and `uncoded`.

| Value | v22 label | Meaning |
| --- | --- | --- |
| `coding complete` | `final` | The row is decided: it has a ROR ID or LOCAL ID, or it is NOT_APPLICABLE, NOT_SPECIFIED or type only. |
| `not identified` | `uncoded` | The answer was looked up and names an organisation, but no rule identifies it safely. No ID; the coded name is the tidied user-entered name; the reason is in `evidence`. |

The pipeline itself uses `uncoded` for answers that are not in the mapping yet; the mapping never writes it. Inside the code the old labels are kept; only the output uses the two labels above.

### 3.5 rule codes
| Code | status | Meaning |
| --- | --- | --- |
| ROR-EXACT | final | The user-entered name equals a ROR name, label or alias (step 2). |
| ROR-CONTAINED | final | A ROR name is contained in the user-entered name (step 3). |
| ROR-ACRONYM | final | The user-entered name is the ROR acronym of a record in the learner's country (step 3). |
| ROR-TYPO | final | Typo or close spelling of a ROR name in the learner's country (step 5). |
| ROR-UNIQUE | final | The only ROR record worldwide with this name, or with exactly these words (step 6). |
| ROR-ROLLUP | final | ROR ID of the parent or of the organisation as a whole: unit, campus, teaching hospital, country office (6.4), ministry department (section 6). |
| ROR-SEARCH | final | ROR ID found by review or web search (step 7). |
| ROR-CLIENT | final | ROR ID set by a client decision (section 10). |
| LOCAL | final | LOCAL ID: the organisation is confirmed to exist and has no ROR record (section 7). |
| LOCAL-ROLLUP | final | LOCAL ID of the parent (section 6). |
| NA | final | NOT_APPLICABLE (step 4). |
| NS | final | NOT_SPECIFIED (step 4). |
| TYPE | final | Type only (step 4). |
| UNC-ABROAD | uncoded | The name matches a ROR record only in another country, and the name is not unique (section 5). |
| UNC-AMBIGUOUS | uncoded | Several organisations fit, the acronym is shared, or two organisations are named and none of them can be identified (5.5). |
| UNC-NOTFOUND | uncoded | The organisation could not be found or its existence could not be confirmed. |

Step 0 has no rule code: a removed answer has no row. A row coded as the same answer as another (3.6) keeps that row's rule code; its evidence says which answer it follows.

### 3.6 Same answer, same code
(Decided 22 Oct 2026; widened 25 Oct 2026 to the pipeline's key.) Two answers with the same learner's country are the same answer IF
- their cleaned text (step 1) is the same: "Kaff University" and "KAFF UNIVERSITY" (GH); OR
- their **pipeline key** is the same. The pipeline key is the pipeline's lookup rule (pipeline note of 23 Oct 2026), applied to the answer as typed: (1) lower case; (2) accents removed (é → e, ñ → n); (3) these characters removed, not replaced by a space: `. , ; : ' " ! ? ( ) [ ] { } / \ - _ @ # $ % ^ & * + = < > | ~` and the backtick; (4) spaces trimmed and runs of spaces cut to one. "St. Xavier's College", "St Xavier's College" and "st xaviers college" all have the key `st xaviers college`.

A chain of such pairs is one group (an answer that cleans like a second and has the key of a third makes all three one answer). The mapping keeps the text as typed; it does not supply the keys. They stay separate rows, but they carry the same code:
- IF one or more of them are decided (status final) with one and the same outcome, AND others are still open (uncoded by the rules, or only a fuzzy candidate) THEN the open ones take that outcome. The evidence names the answer they follow.
- Hand decisions in `ledger.csv` are recorded for one exact answer; before a new decision is recorded, the decisions already recorded for the same cleaned text and country are checked (step 7), so that twins are not decided differently.
- Final check (stage `finalise`): IF two answers that are the same answer end with a different ID or status, or (when decided) a different org_type, THEN the run stops and lists them. The org_type of a not-identified row is only a guess from the name and is not compared. They are resolved by a recorded decision.

## 4. How a user-entered name is decided (in this order; the first step that decides the row ends it)

**Step 0 – Remove personal data** (added 22 Oct 2026; applies from v23). Run on the raw answer, before any other step and before anything is written to a file. The answer is removed IF:
- it contains an e-mail address (`text@domain.tld`), anywhere in the answer; OR
- the whole answer consists of digits and separators only (space, `+`, `-`, `.`, `/`, brackets) AND has 6 or more digits (phone, national ID, student number); OR
- the whole answer is 1–3 letters followed by 6 or more digits (passport or document number, e.g. "AE609216").

A removed answer gets no row in the mapping and appears nowhere else: not in `ledger.csv`, the research log, the logs, review sheets or intermediate files. Its learners are counted only as a number in the run report ("answers removed as personal data: n"). It is not coded, even when an e-mail's domain would identify the organisation (decided 22 Oct 2026: removing is simpler and safer than keeping part of the address).

Numbers inside a name are not affected, because the whole answer must be a number: "21 September University", "461 NAF Hospital", "REG/PWF/OO1" stay. "MRC@LSHTM" is not an e-mail address (no domain ending) and stays.

Checked on the exports of 21 Oct 2026 (custom profile field, questionnaire texts, Moodle built-in field): the three patterns catch exactly 7 answers (3 e-mails, 4 numbers), all in the custom profile field, and no organisation name. In v22, two of the e-mails had been coded from their domain (Universidad Nacional de Loja; an autism organisation in Nepal), 1 learner each; these two codes are given up.

The pipeline applies the same three patterns to every source before it matches answers to the mapping and before it writes `unmapped_institutions_YYYY-MM-DD.xlsx` (ADR institution_coding, decision 9), so a removed answer is never sent for coding again.

People's names are not removed: they cannot be told apart from organisation names (many companies, schools and NGOs are named after people). They go through steps 1–8 like any other answer.

**Step 1 – Clean.** Decode HTML, `&` → "and", lower case, remove accents, trim spaces and punctuation at the ends. The cleaned text is only used for matching; `raw_institution` is never changed.

**Step 2 – Exact ROR name.** IF the cleaned text equals the ROR name, a label or an alias of an active ROR record (also tried: the part before the first comma, the text without brackets, the text without a trailing country or city) THEN that ROR record, subject to the country rules in section 5. IF the record is inactive and has exactly one active successor THEN the successor.

**Step 3 – Contained name or acronym.** IF a ROR name of 2+ words is contained in the text THEN that record (section 5 applies). IF the whole answer is an acronym that ROR stores for exactly one record in the learner's country THEN that record.

3a **Owner, not organisation** (added 17 Oct 2026; applies from v21). IF the contained name is a government body (org_type GOVERNMENT: ministry, government, state or local government) AND the text outside that name also names an institution (university, college, polytechnic, academy, school, institute, hospital, clinic) THEN the government body is the institution's owner, not the learner's organisation, and is not used. The row is decided by the institution instead: steps 2–7 are run on the text without the government part. Typical answers: "X University of the Ministry of Health of …", "X College under the Ministry of …", "X Nursing Training College, Ministry of Health", "Ministry of Health, X Hospital". The institution word must be outside the government body's own name: "Ministry of Basic and Secondary School Education" names no institution. Departments, directorates, services and programmes of a ministry still roll up to the ministry (6.5), because they are not institutions.

**Step 4 – No organisation, unnamed organisation, type only.**

4.1 IF the answer says the person has no organisation (none, n/a, nil, no affiliation, not affiliated, self-employed, freelance, independent researcher or consultant, own practice or petty business, unemployed, retired, "I am not in an institution", in any language) THEN org_type NOT_APPLICABLE, no ID, no coded name. A real organisation is never NOT_APPLICABLE, even when given as a website (the organisation is coded). An answer given as an e-mail address does not reach this step (step 0).

4.2 IF the answer implies an organisation but does not name it THEN org_type NOT_SPECIFIED, no ID, no coded name. This covers: university, education, school, faculty of science/sciences/philology/technology/education (or a faculty name used by several universities in the country), institution(s), research, academic, public, private, organization, in any language and with a prefix such as "Student at" or "I study at"; a kind of teaching institution ("TVET", "college of agriculture"); a role ("student", "lecturer", "school teacher"); a sector ("construction industry"); a bare place or country name (also when it is a university's town, e.g. "Jigjiga"); a person's name; codes and junk ("-", "x", "test"); "other", "yes", "confidential", "unsure".

4.3 IF the answer names only a kind of organisation outside the education/research words of 4.2 (hospital, general/private/public hospital, government, civil service, NGO, pharmacy, consultancy) THEN status final, no ID, no coded name, org_type = that kind (HOSPITAL, GOVERNMENT or COMPANY_OR_NGO), rule TYPE.

**Step 5 – Typo pass (learner's country only).** Applied to rows not yet decided. The row is coded IF one of these holds:
- A: after removing punctuation and correcting misspelt generic words (univeristy, collage, institue, polyetcnic …) the text equals a ROR name, or a user-entered name already coded; also compared with spaces removed ("Leadcity" = "Lead City").
- B: one comma- or slash-separated part is such a name, and the other parts are only units, the record's own city or the country.
- C: a ROR name sits inside the text, preceded only by unit words and followed only by its own city, the country or a unit.
- D: close spelling with a score ≥ 92, at least 5 points ahead of the next record, every word matched both ways. NOT accepted IF the text names a place that is not the record's own, or IF another record also contains all the words.
- Safeguard: a hospital answer is never coded to a non-hospital record.

A close spelling that does not meet D is kept as a fuzzy candidate for review only; it does not decide the row, and a decision recorded for such a row is not applied (the row is left for client review, decided 21 Oct 2026), unless 3.6 applies.

**Step 6 – Unique name anywhere in the world.** IF the cleaned text (typos corrected, also without brackets or a trailing country/city) equals the ROR name or label of exactly one active ROR record worldwide AND the name is specific (section 5.2) THEN that record, wherever it is. Also: a university or college answer with exactly the words of one English ROR name worldwide counts as that name ("Cambridge University" = "University of Cambridge").

**Step 7 – Review and web search.** A row not decided by steps 1–6, and not left uncoded by a rule (section 5), is reviewed and searched on the web as "learner's country + user-entered name". Before searching, the decisions already recorded are checked, so that no search is repeated: a decision for the same user-entered name (or the same cleaned text) and country is reused (3.6). Every result is recorded in `ledger.csv` with its source and the rationale it rests on, and applied by code; a decision without a rationale is not applied:
- IF the organisation is in ROR (also under a former name, a typo, or as a unit of a ROR record) THEN its ROR ID (or the parent's, section 6) and the ROR name.
- ELSE IF the organisation is confirmed to exist (its own website, an official register, a news or reference page) THEN a LOCAL ID (section 7).
- ELSE IF the answer is only a type, a role or a sector THEN step 4.
- OTHERWISE uncoded, with the reason: not found; not confirmed; several candidates; acronym shared by several bodies; two organisations named and none identified (5.5); a research project or programme rather than an organisation; a name that does not exist as given.

**Step 8 – Final checks (run on the whole file).**
1. Duplicate LOCAL IDs: IF two LOCAL IDs belong to the same organisation (same country, ignoring word order, punctuation, the country name, a renaming, or an acronym versus the full name) THEN the older ID is kept and the newer one retired.
2. LOCAL IDs for organisations in ROR: IF the organisation has a ROR record (also under a newer or former name that ROR does not list, e.g. Kilimanjaro Christian Medical University College, now KCMC University `01e6x5f94`) THEN its LOCAL ID is retired and the rows get the ROR ID and ROR name.
3. Same-name institution in the learner's country (section 5.3).
4. One org_type per organisation (3.3).
5. Coded-name conventions (section 8).
6. Client decisions (section 10).
7. NORHED: the mapping no longer carries a NORHED flag (ADR decision 3). It carries `ror_parent_ids` (3.2); the pipeline flags a learner IF the coded ID, or an ID in `ror_parent_ids`, is on the NORHED partner list. The NORHED list is still used in the mapping as the tie-breaker of rule 5.5.
8. Personal data: the step 0 patterns are run again on every text column of the mapping and of every sheet of the workbook (ROR IDs, LOCAL IDs and dates are not text); IF any match THEN the run stops.
9. Same answer, same code (3.6): IF two answers that are the same answer (same cleaned text or same pipeline key, same country) end with a different ID or status, or (when decided) a different org_type, THEN the run stops and lists them.

## 5. Country rules: which record, and when an answer is coded abroad

5.1 Default. Matching (steps 2–5) looks for the record in the learner's country first.
- IF exactly one matching record is in the learner's country THEN that record.
- ELSE IF several matching records are in the learner's country THEN: IF the answer names the branch or town THEN that record; ELSE IF one of them is the headquarters THEN the headquarters (IITA in Nigeria → Ibadan); OTHERWISE uncoded.
- ELSE (no matching record in the learner's country) THEN the record abroad is used only IF one of 5.2 applies; OTHERWISE uncoded (UNC-ABROAD).
- Learners with no country keep the match: a ROR name contained in the answer of a learner without a country codes the row when exactly one record in the world has that name (v24, step 3). An international organisation (6.4) named without a country gets the record for the whole organisation.
- A spelling with learners in several countries is coded per country: a record in one learner's country is used for the learners in other countries only IF 5.2 allows it (v24, step 2; v23 used it for all of them).

5.2 A record abroad is used IF one of these holds:
- **Unique specific name:** the name belongs to exactly one active ROR record worldwide (step 6) AND it is specific: it contains a proper-name word (a place, a person, or a coined name). NOT specific, so never coded abroad: one-word answers; names made only of generic words ("College of Agriculture", "Medical City"); names made only of generic and descriptive words, even if ROR holds one record ("European University", "Southwest University", "Multimedia University", "University of Technology and Business").
- **International organisation:** ROR records of intergovernmental bodies (WHO, UN agencies, Africa CDC), international NGO networks, online universities (University of the People, WorldQuant University). These are used for learners in any country, following 6.4.
- **Network branch:** a country office or programme of an international organisation (section 6.4).
- NOT allowed abroad, whatever the name: close spellings (typo pass is in-country only); one-word answers (acronyms, short names) and generic names of NGOs or companies, unless the record was checked by hand (`settings.json`, `abroad_checked`; v24: the rules engine checks this, after v23 had coded acronyms such as CHAM, TRA and IMDC to unrelated records abroad); government bodies (a government body named without a country means the learner's own country's body).
- A name is generic for this test IF all its words are generic or descriptive words (the lists in `src/institution_mapping/core/text.py`), with the generic words of NGO and company names added (association, foundation, society, network, initiative, institute, centre, services, company …).

5.3 Same-name institution in the learner's country. IF the answer matches a ROR record abroad AND an institution of that name exists in the learner's own country THEN the in-country institution (its ROR ID, or its LOCAL ID if it is not in ROR). IF several institutions of that name exist in the learner's country THEN uncoded.

5.4 Shared ROR name (2+ ROR records with the same name, e.g. Aga Khan University, "National University"): the record in the learner's country; OTHERWISE uncoded. International organisations (6.4) are not shared names: they follow 6.4.

5.5 Two or more organisations named ("X / Y", "X and Y", "X, Y"). Amended 17 Oct 2026; applies from v21. It replaces the earlier employer and ministry exceptions.

Not covered by 5.5, because it is one organisation: one name is a unit, campus or programme of the other (6.1, 6.2), the teaching hospital of the other (6.3), or a country office of the other's network (6.4). Those rules apply.

Otherwise each named organisation is first identified on its own with steps 2–7. The candidates are the organisations that get a ROR ID or LOCAL ID. Then these steps run in order. Each step keeps only the candidates that pass it; IF none pass, all candidates go on to the next step. The row is decided as soon as one candidate is left.
1. **Identifiable.** IF no candidate is left THEN uncoded (UNC-AMBIGUOUS). IF one is left THEN that one.
2. **NORHED partner.** Keep the NORHED partners.
3. **Education.** Keep those with org_type EDUCATION (university, college, polytechnic, school or other teaching institution).
4. **Learner's country.** Keep those in the learner's country. Learners with no country: this step keeps all.
5. **ROR record.** Keep those with a ROR ID.
6. **Order.** The one named first.

Rule code: the code that identified the chosen organisation. Evidence: "two organisations named; coded X (<step that decided: NORHED partner, education, learner's country, ROR record, named first>); not coded: Y".

## 6. Parents and units

6.1 **Units roll up.** Departments, faculties, schools, institutes, centres, research groups, laboratories, student clubs and associations of an organisation get the parent's ID and the parent's coded name.

6.2 **Campuses and colleges in another town** keep their own name on the parent's ID: "<ROR name> – <Town> College/Campus" (e.g. "Rwanda Polytechnic – Musanze College"). A campus in the parent's own town rolls up (6.1). A university's branch campus in another country is its own institution: its own ROR record, or a LOCAL ID if it has none.

6.3 **Teaching hospitals.**
- IF the teaching hospital has its own ROR record THEN that record and its ROR name.
- ELSE IF it belongs to a university or medical college THEN the university's ROR ID or LOCAL ID, coded name "<ROR name of the university> Teaching Hospital", org_type TEACHING_HOSPITAL. A "comprehensive specialized hospital" of a university is its teaching hospital.
- ELSE (teaching hospital with no university) its own ROR record or LOCAL ID.

6.4 **International organisations** (rewritten 22 Oct 2026, client decision; applies from v23). An international NGO network, UN or other intergovernmental body, CGIAR research centre or company group with ROR records in several countries (Save the Children, World Vision, CARE, MSF, WHO, IITA, GSK …). For an answer that names the organisation, one of its country offices or one of its programmes:
- IF ROR has a record of the organisation in the learner's country THEN that record (Amref Health Africa, learner in Tanzania → Amref Health Africa Tanzania; WHO, learner in Pakistan → World Health Organization – Pakistan). IF it has several there THEN 5.1 decides (the branch or town named, else the headquarters).
- OTHERWISE the record that stands for the whole organisation: its headquarters record (MSF → Médecins Sans Frontières, Geneva). IF the headquarters has no ROR record THEN the ROR record of the organisation's main member, until ROR adds the headquarters (Save the Children → Save the Children UK, because Save the Children International in London has no ROR record). A ROR record that carries the organisation's global website counts as its headquarters record, even where ROR gives another country (Plan International → `02ytj9t26`, the record with plan-international.org, listed by ROR in Bolivia; the headquarters is in Woking).
- No parent is added: `ror_parent_ids` keeps only the links ROR records (3.2).
- The records of each organisation and the record that stands for it are listed in `international_networks.csv` (built from the ROR snapshot by `tools/make_networks.py`, with the reason for each choice). An organisation not in the list follows the same rule by hand (step 7).
- Organisations that are not one organisation are not covered: national Red Cross and Red Crescent societies are independent organisations, each with its own ID and no network parent (decided 22 Oct 2026); a separately registered national affiliate without its own ROR record (e.g. Population Services Kenya in the PSI network) has its own LOCAL ID.
- A university's programme or foundation in another country rolls up to the university (Baylor College of Medicine foundations, UNC Global Projects Zambia).

6.5 **Ministries and government.**
- One ID per ministry per country: its ROR record if one exists in that country; OTHERWISE one LOCAL ID named "Ministry of <portfolio>, <country>". The ROR name is kept even if the ministry has since been renamed.
- Same ministry = same country and same main portfolio; spelling, language, additions ("…and Wellness"), renaming, merging or splitting do not create a new ministry.
- Departments, directorates, programmes and laboratories of a ministry roll up to the ministry.
- State and provincial ministries and departments are separate organisations, one ID each (e.g. "Kaduna State Ministry of Health"). Somaliland is treated like a state.
- Statutory agencies, regulators, commissions, boards, councils and local governments (county, district, municipal) are organisations in their own right, one ID each.
- Central banks follow the ministry rules. Church "ministries" are COMPANY_OR_NGO.

6.6 **Institutions in their own right** (not rolled up): nursing, health and teacher-training colleges (unless named as part of a university); colleges run by a hospital or by a company; affiliated colleges; research institutes of a national research council that have their own ROR record. A research-council institute without its own ROR record carries the council's ROR ID with its own name, like a campus.

6.7 **Organisations run by an NGO** (client decision 25 Oct 2026; applies from v24). IF an organisation (in practice a hospital or clinic) is run by an NGO AND it has no ROR record of its own THEN it keeps its own LOCAL ID (it does not roll up to the NGO); IF the NGO has a ROR record THEN the NGO's ROR ID, followed by the NGO's own ROR parents, goes in `ror_parent_ids` of the organisation's rows. The pairs are listed in `local_parents.csv` (name, country, the NGO's ROR ID, reason). v24: Bharatpur, Mechi and Himalaya Eye Hospitals (Nepal Netra Jyoti Sangh, `00ck9qk95`); Mildmay Uganda Hospital (Mildmay Uganda, `00xas1432`).

## 7. LOCAL IDs

7.1 **When issued.** IF an organisation is confirmed to exist (its own website, an official register, or a reliable news or reference page) AND it has no ROR record THEN it gets a LOCAL ID, whatever its type and whatever the number of learners. The source goes in the `local IDs` sheet.

7.2 **Before issuing**, the name is compared with ROR (step 2–5 and step 7) and with the existing LOCAL IDs of the same country, by their current and other names (step 8.1). IF a match exists THEN that ID is used. EXCEPTION: an international network is matched in any country (7.3). The comparison ignores capitals and punctuation but needs the same words; so a decision uses the existing ID's name exactly, and other spellings of the name are added to the register as other names ("Asia Pacific Institute of Information Technology (APIIT)" for LOCAL-0061).

7.3 **One organisation, one LOCAL ID.** All user-entered names of the same organisation get the same LOCAL ID. A network active in several countries keeps one LOCAL ID (e.g. Welthungerhilfe for Liberia and Sierra Leone; GiveDirectly; One Acre Fund): its learners in other countries get the same LOCAL ID (org_country `*` in the ledger).

7.4 **Name.** The organisation's own current name as written on its website or in the official source (full name, not an acronym), e.g. "Evangel University, Okpoto".

7.5 **Numbering and retirement.** LOCAL IDs are numbered LOCAL-0001 upwards and are permanent. They are kept in the register `local_ids.csv`: ID, name, other names, organisation's country, status (active or retired), what replaced a retired ID and why, and the source. A new ID is the highest number ever issued + 1. A LOCAL ID is retired when it becomes superfluous: the organisation turns out to have a ROR record, or it duplicates another LOCAL ID. Its rows move to the ROR ID or to the older LOCAL ID. A retired number is never reused. Retired LOCAL IDs are listed in the `retired local IDs` sheet.

## 8. Coded names

8.1 **With a ROR ID**: the ROR name. Additions:
- teaching hospital or campus on the parent's ID: section 6.2–6.3;
- IF two or more ROR IDs in the output have the same ROR name (ignoring accents and capitals) THEN the country is added in brackets, or the city and country IF two of them are in the same country: "Ministry of Health (Ghana)", "Federal Medical Centre (Owo, Nigeria)", "Northeastern University (United States)".

8.2 **With a LOCAL ID**: section 7.4.

8.3 **Uncoded rows** keep a tidied version of the user-entered name:
- acronyms keep their capitals (one-word answers, all-capital words in mixed-case answers, words in brackets); a lower-case one-word acronym is capitalised (aiims → AIIMS); other all-capital words become normal case;
- small words inside a name stay lower case (of, for, and); "Children's", not "Children'S";
- leading unit numbers are dropped ("461 NAF Hospital" → "NAF Hospital"), unless the number is part of a ROR name ("21 September University").

## 9. How the code runs

- All steps are code: `python -m institution_mapping run` runs the stages listed in `src/institution_mapping/pipeline.py` in order, from removing personal data (step 0) and cleaning (stage `prepare`) to the final output (stage `finalise`: org_type per organisation, coded-name conventions, rule codes, `ror_parent_ids`, status labels, consistency checks; stage `workbook`: the workbook). A run starts from the same inputs and gives the same result; it writes only to its output folder.
- Step 0 runs on the input in memory, before the first file is written, so no intermediate file (`work/mapping_*.csv`, logs) holds a removed answer. The three patterns are kept in `settings.json` (`personal_data`) and are the same as those used by the pipeline.
- Inputs: the user-entered names, the ROR snapshot, and the files in `data/rules/`. The user-entered names (`raw.csv`) are built by `python -m institution_mapping build-input` from the client's three exports (`data/raw/client/`: Moodle questionnaire, Moodle custom profile field, Moodle built-in field) and every unmapped list the pipeline has sent back (`data/raw/pipeline_feedback/unmapped_institutions_YYYY-MM-DD.xlsx`), plus `data/raw/extra_rows_v23.csv` (5 answers of the v23 input that are not in the 21 Oct exports). From the pipeline's lists only the answers that are new under the pipeline key (3.6) for their country are added (v24, client 25 Oct 2026): the pipeline normalises both sides when it looks an answer up, so another spelling of an answer in the exports is found without a row of its own, and adding it would count its learners twice. `raw.csv` holds the answers as typed, personal data included, so it is kept outside the repository; step 0 removes the personal data in memory. Answers that are in two sources are one row (learners summed). The NORHED partner list is in the code (`norhed.py`, used only as the tie-breaker of 5.5 and for the partners' LOCAL IDs). The files kept with the code:
  - `ledger.csv`: every decision taken by hand – web search results with their sources, reviewer decisions, client decisions and human-review case decisions – keyed by user-entered name and learner's country, each with its rationale;
  - `local_ids.csv`: the LOCAL ID register (7.5);
  - `international_networks.csv`: the ROR records of each international organisation and the record that stands for it (6.4);
  - `local_parents.csv`: organisations run by an NGO and the NGO's ROR ID (6.7);
  - `settings.json`: rule parameters (word lists, thresholds, international organisations, ROR records abroad checked by hand (5.2), step 0 patterns).
- New decisions are added to `ledger.csv` (batch `decisions`) and applied by the stage `apply_decisions`, in this order:
  1. each decision, only to a row that is still uncoded (or, marked as a correction, to a decided row), only with a rationale, and a ROR record abroad only where section 5.2 allows it. A decision on a row that has only a fuzzy candidate is not applied (step 5) and is reported as refused;
  2. same answer, same code (3.6);
  3. international organisations (6.4).
  A re-run needs no new searches. A recorded decision whose spelling is not in the input applies to the row with the same pipeline key in the same country (3.6), if that row is still open; a decision whose answer is not in the input at all (an export that no longer holds it) is skipped and counted in the run log; it is not an error (v24: the v23 code stopped the run).
- Human-review case decisions apply only to the named rows. They are not rules and are never applied to new names. Case decisions of 17 Oct 2026: "Broward County" (US) → NOT_SPECIFIED; "Mechi Eye Hospital" (NP) → its own LOCAL ID, not rolled up to Nepal Netra Jyoti Sangh; "Northeastern University" (CA) → Northeastern University in the United States (`04t5xt781`), not the record in China.
- New answers: run the same code on the full list (old and new answers). New user-entered names go through steps 0–8; only rows that end uncoded, and are not left uncoded by a rule, need a web search (step 7). The decisions already recorded are listed against the new list first (`tools/check_against_ledger.py`), so that nothing is searched twice and twins are not decided differently.
- Moving from v22 to v23: the 7 answers caught by step 0 are deleted from the mapping, `ledger.csv` (12 decision rows), the research log and every log, archive and test file in the delivery.

## 10. Client decisions for named organisations

These are applied by code: decisions for named user-entered names are recorded in `ledger.csv`; the ones that apply to every learner of a country or to an organisation everywhere (UNISA in Eswatini, HealthNet TPO, WorldQuant University, NHS bodies) are rule settings in `settings.json`:
- UNISA (University of South Africa) is also used for learners in Eswatini.
- USIU-Africa (learners in Rwanda) → `05qj64q37`.
- Vietnam National University (learners in Vietnam) → `02jmfj006`.
- Aga Khan University: learners in Uganda → uncoded; learners in Kenya → "Aga Khan University Nairobi".
- Jhpiego (learners in Nigeria) → `038wq4t12`.
- HealthNet TPO (learners in Afghanistan) → `0088fqs38`, COMPANY_OR_NGO.
- Ministry of Health Sri Lanka → `054pkye94`.
- Colegio Médico de Honduras → LOCAL ID, COMPANY_OR_NGO.
- WorldQuant University → WorldQuant Foundation's ROR ID `057ftxp55`, coded name "WorldQuant University".
- NHS bodies (learners in the United Kingdom) → National Health Service `02wnqcb97`.
- African Population and Health Research Center (APHRC, Kenya) `032ztsj35` → org_type RESEARCH (decided 19 Oct 2026; its ROR type 'healthcare' would give HOSPITAL under 3.3).
- Personal data (22 Oct 2026): answers that are an e-mail address or a phone, ID or document number are removed before coding (step 0), also where the e-mail's domain would identify the organisation.
- Withdrawn 17 Oct 2026: "MINISTRY OF HEALTH- Addis Ababa University" (Ethiopia) was coded to the Federal Ministry of Health. It now follows rules 3a and 5.5 → Addis Ababa University `038b8e254`.
- Decisions of 21–22 Oct 2026:
  - International organisations follow the new 6.4 (in-country record, else the record for the whole organisation, no added parents); CGIAR centres and company groups are included. FAO is a UN body (international organisation, 5.2).
  - GIZ → GOVERNMENT, like USAID and Enabel. Six other records whose ROR types give no org_type are typed from the name (3.3): Consortium for Economic and Social Research, Museum and Institute of Zoology, KIT Royal Tropical Institute → RESEARCH; British Red Cross, Rotary International, Aga Khan Development Network → COMPANY_OR_NGO.
  - Eight LOCAL IDs that had two org_types follow rule 3.3 point 3 strictly (`archive/v23/org_type_conflicts_v23.csv`); three v22 IDs change from RESEARCH to COMPANY_OR_NGO (LOCAL-0207, LOCAL-0579, LOCAL-0585).
  - Rows with only a fuzzy candidate on which a decision was recorded are left for client review (`archive/v23/review_suggested_rows_v23.csv`); no code change.
  - "USAID Quality Healthcare Activity" (Ethiopia) → JSI, the organisation that runs it.
  - "National school of commerce and management" (Morocco, no city given; 3 answers) → one LOCAL ID "Écoles Nationales de Commerce et de Gestion (ENCG), Morocco", EDUCATION: a deliberate exception to rule 7.1, because the ENCGs are 12 separate schools of different universities, not one organisation (the two in ROR, Settat and Tanger, keep their own records when the city is named).
  - Duplicate IDs merged: DI Skin Health and Referral Centre (NP) → LOCAL-0264; Asia Pacific Institute of Information Technology (LK) → LOCAL-0061; KAAF University (GH) → `03ykqg675`.
- Decisions of 25 Oct 2026 (v24; ledger `D05005`–`D05636`, each with its rationale; `docs/qa/QA_REPORT_v24.md`):
  - The pipeline's unmapped list of 22 Oct 2026 (922 answers) is part of the input. 800 of them are other spellings of answers already coded and follow them (3.6); the new texts were decided by the rules or by recorded decisions. Most of the new texts are faculty, department or subject names without a university (often without a country): NOT_SPECIFIED (4.2). Units that name their university roll up (6.1), also for learners without a country (5.1).
  - The four clashes the pipeline reported (rule 3.6 widened): "St Anne's Community Hospital" (MW) is St. Anne's Community Hospital, Chilumba (LOCAL-0876; v23 had LOCAL-0238, St Anne's Hospital, Nkhotakota, which is another hospital); "Bharatpur Eye Hospital" (NP) keeps its own LOCAL-0833, as Mechi Eye Hospital (no roll-up to Nepal Netra Jyoti Sangh; Himalaya Eye Hospital now the same, 6.7); "St. Xavier's College" (NP) and "Geospatial Research Forum (GRF)" (UG) follow their decided spellings.
  - Rule 5.2 applied to v23 rows that broke it: acronyms, short and generic names coded to an unrelated NGO or company record abroad (CHAM, TRA, IMDC, iDE, CARE, MIT …) are recoded to the organisation in the learner's country or left uncoded; national ministries and agencies named without a country, which v23 left as "abroad", get the learner's own country's body (6.5).
  - Other QA corrections: Bowen University Teaching Hospital has its own ROR record (6.3); SIDRA Institute is in ROR (`04trsx227`, LOCAL-1022 retired, 8.2); TVET → NOT_SPECIFIED (4.2); Independent Electoral and Boundaries Commission (KE) → LOCAL ID; African Institute for Mathematical Sciences (GH) → AIMS Ghana (5.1); IITA without a country → the headquarters record.
  - Rule 5.2 is now checked by the rules engine (step 7) and by step 2: four v24 rows that the stricter check uncodes are kept by hand decision (unique, specific names checked by hand: EngenderHealth (ET), University of Medical Sciences and Technology (SA), International University of Africa (YE), University for Development Studies (GB)); "CSRS" (SN, an acronym of the Swiss Centre for Scientific Research in Côte d'Ivoire) is now uncoded. UNDP is an international organisation (`settings.json`, like WHO and UNICEF).
  - Organisations run by an NGO (6.7, client decision): Himalaya Eye Hospital (NP) gets its own LOCAL ID, like Bharatpur and Mechi Eye Hospitals; Mildmay Uganda Hospital (UG) gets its own LOCAL ID instead of Mildmay Uganda's record; in both cases the NGO's ROR ID is in `ror_parent_ids`.
  - "Jimma" (ET and no country) → NOT_SPECIFIED (4.2, a bare town name, as "Jigjiga"; the 14 Oct decision is replaced). A church ministry typed GOVERNMENT by the word "ministries" → COMPANY_OR_NGO (6.5).
  - Departments named without a university stay NOT_SPECIFIED (client, 25 Oct 2026: they are merged with the NORHED row after the mapping).
  - Search backlog: all 464 answers decided (ledger `D05166`–`D05393`, `D05398` and `D05402`–`D05636`): 152 LOCAL IDs, 32 ROR IDs, 3 NOT_SPECIFIED and 277 not identified with the search result (or the reason) as evidence. Programmes, journals, centres and hubs are coded to the organisation that runs them (6.1); company groups and international churches and NGOs without an in-country record get the whole organisation's record (6.4: Samsung, Coca-Cola, BRAC, ByteDance for TikTok, CNOOC, the United Methodist Church). No row is left without a recorded search (`reports/search_backlog_v24.csv` is empty).
  - From the search backlog: RP-Gishari (RW) → Rwanda Polytechnic – Gishari College; MoH Somaliland → one LOCAL ID (6.5, Somaliland like a state); Ligula Regional Referral Hospital (TZ) → LOCAL ID; "federal Teaching Hospital" (NG) → uncoded (several).
