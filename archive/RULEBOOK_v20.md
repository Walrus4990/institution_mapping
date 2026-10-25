# Institution name mapping – rulebook (v20)

This rulebook describes how the delivered mapping (`institution_mapping_v20.xlsx`) is produced. It is written so that the same code and rules can code new answers without human review.

## 1. Outcome

Every answer in the input list was processed: 5,250 rows (one row per user-entered name and learner country), 9,941 learners, 156 learner countries. Every row ends in exactly one of these outcomes:

| Outcome | Rows | Learners |
| --- | ---: | ---: |
| Coded with a ROR ID | 3,501 | 7,864 |
| Coded with a LOCAL ID | 666 | 733 |
| NOT_APPLICABLE (the person has no organisation) | 239 | 462 |
| NOT_SPECIFIED (an organisation is implied but not named) | 190 | 208 |
| Type only (a kind of organisation, no name) | 22 | 28 |
| Uncoded (an organisation is named but could not be identified safely) | 632 | 646 |
| **Total** | **5,250** | **9,941** |

The coded rows use 1,778 ROR IDs and 590 LOCAL IDs. Every row that is still uncoded was searched on the web (country + user-entered name); the reason it stays uncoded is recorded in the `evidence` column.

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

## 3. Output file

### 3.1 Sheets
| Sheet | Content |
| --- | --- |
| read me | Outcome counts (formulas on the `mapping` sheet), column definitions, org_type and rule lists. |
| mapping | One row per user-entered name and learner's country. Columns in 3.2. |
| organisations | One row per ROR ID or LOCAL ID used: coded name, other coded names on the same ID (teaching hospital, campus), org_type, learners, number of user-entered names, learners' countries, NORHED partner. |
| local IDs | Every LOCAL ID in use: name, organisation's country (empty where not recorded), source that confirms the organisation exists. |
| retired local IDs | LOCAL IDs no longer used, what replaced them and why. |
| research log | Web research notes behind ROR and LOCAL decisions. |

### 3.2 Columns of the `mapping` sheet
| Column | Content |
| --- | --- |
| `raw_institution` | User-entered name, unchanged. |
| `country` | Learner's country as given. Never changed, except an obvious data-entry slip (GG → GN for a Guinean institute). |
| `learners` | Number of learners who typed this user-entered name in this country. |
| `canonical_name` | Coded name. IF ROR ID: the ROR name, with the additions in section 8. IF LOCAL ID: the organisation's own name (section 7). IF uncoded: the tidied user-entered name (section 8). IF NOT_APPLICABLE, NOT_SPECIFIED or type only: empty. |
| `institution_id` | ROR ID or LOCAL ID. Empty for uncoded, NOT_APPLICABLE, NOT_SPECIFIED and type-only rows. |
| `id_kind` | `ROR`, `LOCAL`, or empty. |
| `ror_url` | `https://ror.org/<ROR ID>` for ROR IDs, otherwise empty. |
| `org_type` | Kind of organisation (3.3). |
| `status` | `final` or `uncoded` (3.4). |
| `rule` | Code of the rule that decided the row (3.5). |
| `rule_description` | The rule code in words. |
| `evidence` | What the decision rests on for this row: the match found, the web source, or the reason the row stays uncoded. |
| `norhed_partner` | `True` if the organisation is a NORHED partner institution. |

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
2. ELSE IF the row has a ROR ID THEN from the ROR record's types, first match in this order: education → EDUCATION; healthcare → HOSPITAL; government → GOVERNMENT; facility → RESEARCH; nonprofit or company → COMPANY_OR_NGO. OTHERWISE (ROR gives only other, funder or archive) from the name, and intergovernmental bodies → GOVERNMENT.
3. ELSE IF the row has a LOCAL ID THEN from the confirmed name: school/college/university/polytechnic/academy → EDUCATION; hospital/clinic/medical centre → HOSPITAL; ministry/department/government/commission/authority/agency/board → GOVERNMENT; research → RESEARCH; OTHERWISE COMPANY_OR_NGO.
4. ELSE (uncoded) from the name when the name shows it; OTHERWISE empty.
5. One organisation, one org_type: all rows with the same ID carry the same org_type, except teaching-hospital rows.

### 3.4 status
| Value | Meaning |
| --- | --- |
| `final` | The row is decided: it has a ROR ID or LOCAL ID, or it is NOT_APPLICABLE, NOT_SPECIFIED or type only. |
| `uncoded` | An organisation is named, but no rule identifies it safely. No ID; the coded name is the tidied user-entered name; the reason is in `evidence`. |

### 3.5 rule codes
| Code | status | Meaning |
| --- | --- | --- |
| ROR-EXACT | final | The user-entered name equals a ROR name, label or alias (step 2). |
| ROR-CONTAINED | final | A ROR name is contained in the user-entered name (step 3). |
| ROR-ACRONYM | final | The user-entered name is the ROR acronym of a record in the learner's country (step 3). |
| ROR-TYPO | final | Typo or close spelling of a ROR name in the learner's country (step 5). |
| ROR-UNIQUE | final | The only ROR record worldwide with this name, or with exactly these words (step 6). |
| ROR-ROLLUP | final | ROR ID of the parent: unit, campus, teaching hospital, country office, ministry department (section 6). |
| ROR-SEARCH | final | ROR ID found by review or web search (step 7). |
| ROR-CLIENT | final | ROR ID set by a client decision (section 10). |
| LOCAL | final | LOCAL ID: the organisation is confirmed to exist and has no ROR record (section 7). |
| LOCAL-ROLLUP | final | LOCAL ID of the parent (section 6). |
| NA | final | NOT_APPLICABLE (step 4). |
| NS | final | NOT_SPECIFIED (step 4). |
| TYPE | final | Type only (step 4). |
| UNC-ABROAD | uncoded | The name matches a ROR record only in another country, and the name is not unique (section 5). |
| UNC-AMBIGUOUS | uncoded | Several organisations fit, the acronym is shared, or two organisations are named. |
| UNC-NOTFOUND | uncoded | The organisation could not be found or its existence could not be confirmed. |

## 4. How a user-entered name is decided (in this order; the first step that decides the row ends it)

**Step 1 – Clean.** Decode HTML, `&` → "and", lower case, remove accents, trim spaces and punctuation at the ends. The cleaned text is only used for matching; `raw_institution` is never changed.

**Step 2 – Exact ROR name.** IF the cleaned text equals the ROR name, a label or an alias of an active ROR record (also tried: the part before the first comma, the text without brackets, the text without a trailing country or city) THEN that ROR record, subject to the country rules in section 5. IF the record is inactive and has exactly one active successor THEN the successor.

**Step 3 – Contained name or acronym.** IF a ROR name of 2+ words is contained in the text THEN that record (section 5 applies). IF the whole answer is an acronym that ROR stores for exactly one record in the learner's country THEN that record.

**Step 4 – No organisation, unnamed organisation, type only.**

4.1 IF the answer says the person has no organisation (none, n/a, nil, no affiliation, not affiliated, self-employed, freelance, independent researcher or consultant, own practice or petty business, unemployed, retired, "I am not in an institution", in any language) THEN org_type NOT_APPLICABLE, no ID, no coded name. A real organisation is never NOT_APPLICABLE, even when given as an e-mail address or a website (the organisation is coded).

4.2 IF the answer implies an organisation but does not name it THEN org_type NOT_SPECIFIED, no ID, no coded name. This covers: university, education, school, faculty of science/sciences/philology/technology/education (or a faculty name used by several universities in the country), institution(s), research, academic, public, private, organization, in any language and with a prefix such as "Student at" or "I study at"; a role ("student", "lecturer", "school teacher"); a sector ("construction industry"); a bare place or country name (also when it is a university's town, e.g. "Jigjiga"); a person's name or e-mail; codes and junk ("-", "x", "test"); "other", "yes", "confidential", "unsure".

4.3 IF the answer names only a kind of organisation outside the education/research words of 4.2 (hospital, general/private/public hospital, government, civil service, NGO, pharmacy, consultancy) THEN status final, no ID, no coded name, org_type = that kind (HOSPITAL, GOVERNMENT or COMPANY_OR_NGO), rule TYPE.

**Step 5 – Typo pass (learner's country only).** Applied to rows not yet decided. The row is coded IF one of these holds:
- A: after removing punctuation and correcting misspelt generic words (univeristy, collage, institue, polyetcnic …) the text equals a ROR name, or a user-entered name already coded; also compared with spaces removed ("Leadcity" = "Lead City").
- B: one comma- or slash-separated part is such a name, and the other parts are only units, the record's own city or the country.
- C: a ROR name sits inside the text, preceded only by unit words and followed only by its own city, the country or a unit.
- D: close spelling with a score ≥ 92, at least 5 points ahead of the next record, every word matched both ways. NOT accepted IF the text names a place that is not the record's own, or IF another record also contains all the words.
- Safeguard: a hospital answer is never coded to a non-hospital record.

**Step 6 – Unique name anywhere in the world.** IF the cleaned text (typos corrected, also without brackets or a trailing country/city) equals the ROR name or label of exactly one active ROR record worldwide AND the name is specific (section 5.2) THEN that record, wherever it is. Also: a university or college answer with exactly the words of one English ROR name worldwide counts as that name ("Cambridge University" = "University of Cambridge").

**Step 7 – Review and web search.** Every row not decided by steps 1–6 was reviewed and searched on the web as "learner's country + user-entered name". The result is stored with its source and applied by code:
- IF the organisation is in ROR (also under a former name, a typo, or as a unit of a ROR record) THEN its ROR ID (or the parent's, section 6) and the ROR name.
- ELSE IF the organisation is confirmed to exist (its own website, an official register, a news or reference page) THEN a LOCAL ID (section 7).
- ELSE IF the answer is only a type, a role or a sector THEN step 4.
- OTHERWISE uncoded, with the reason: not found; not confirmed; several candidates; acronym shared by several bodies; two organisations named; a research project or programme rather than an organisation; a name that does not exist as given.

**Step 8 – Final checks (run on the whole file).**
1. Duplicate LOCAL IDs: IF two LOCAL IDs belong to the same organisation (same country, ignoring word order, punctuation, the country name, a renaming, or an acronym versus the full name) THEN the older ID is kept and the newer one retired.
2. LOCAL IDs for organisations in ROR: IF the organisation has a ROR record THEN its LOCAL ID is retired and the rows get the ROR ID and ROR name.
3. Same-name institution in the learner's country (section 5.3).
4. One org_type per organisation (3.3).
5. Coded-name conventions (section 8).
6. Client decisions (section 10).

## 5. Country rules: which record, and when an answer is coded abroad

5.1 Default. Matching (steps 2–5) looks for the record in the learner's country first.
- IF exactly one matching record is in the learner's country THEN that record.
- ELSE IF several matching records are in the learner's country THEN: IF the answer names the branch or town THEN that record; ELSE IF one of them is the headquarters THEN the headquarters (IITA in Nigeria → Ibadan); OTHERWISE uncoded.
- ELSE (no matching record in the learner's country) THEN the record abroad is used only IF one of 5.2 applies; OTHERWISE uncoded (UNC-ABROAD).
- Learners with no country keep the match.

5.2 A record abroad is used IF one of these holds:
- **Unique specific name:** the name belongs to exactly one active ROR record worldwide (step 6) AND it is specific: it contains a proper-name word (a place, a person, or a coined name). NOT specific, so never coded abroad: one-word answers; names made only of generic words ("College of Agriculture", "Medical City"); names made only of generic and descriptive words, even if ROR holds one record ("European University", "Southwest University", "Multimedia University", "University of Technology and Business").
- **International organisation:** ROR records of intergovernmental bodies (WHO, UN agencies, Africa CDC), international NGO networks, online universities (University of the People, WorldQuant University). These are used for learners in any country.
- **Network branch:** a country office or programme of an international network rolls up to the network's ROR record (section 6.4).
- NOT allowed abroad, whatever the name: close spellings (typo pass is in-country only); acronyms and short names of NGOs or companies unless checked by hand; government bodies (a government body named without a country means the learner's own country's body).

5.3 Same-name institution in the learner's country. IF the answer matches a ROR record abroad AND an institution of that name exists in the learner's own country THEN the in-country institution (its ROR ID, or its LOCAL ID if it is not in ROR). IF several institutions of that name exist in the learner's country THEN uncoded.

5.4 Shared ROR name (2+ ROR records with the same name, e.g. Aga Khan University, "National University"): the record in the learner's country; OTHERWISE uncoded.

5.5 Two organisations named ("X / Y", "X and Y"): uncoded, UNLESS one is clearly the employer ("working for X, PhD at Y" → X), or one is a ministry (a ministry plus another body → the ministry).

## 6. Parents and units

6.1 **Units roll up.** Departments, faculties, schools, institutes, centres, research groups, laboratories, student clubs and associations of an organisation get the parent's ID and the parent's coded name.

6.2 **Campuses and colleges in another town** keep their own name on the parent's ID: "<ROR name> – <Town> College/Campus" (e.g. "Rwanda Polytechnic – Musanze College"). A campus in the parent's own town rolls up (6.1). A university's branch campus in another country is its own institution: its own ROR record, or a LOCAL ID if it has none.

6.3 **Teaching hospitals.**
- IF the teaching hospital has its own ROR record THEN that record and its ROR name.
- ELSE IF it belongs to a university or medical college THEN the university's ROR ID or LOCAL ID, coded name "<ROR name of the university> Teaching Hospital", org_type TEACHING_HOSPITAL. A "comprehensive specialized hospital" of a university is its teaching hospital.
- ELSE (teaching hospital with no university) its own ROR record or LOCAL ID.

6.4 **Networks and groups.** A country office, branch or programme of an international NGO, UN agency, donor agency or company group (Save the Children, UNICEF, World Vision, CARE, Oxfam, Welthungerhilfe, SOS Children's Villages, ActionAid, GSK …) gets the network's ID. EXCEPTION: IF ROR has a record for that country's branch THEN that record (UNICEF India). A university's programme or foundation in another country rolls up to the university (Baylor College of Medicine foundations, UNC Global Projects Zambia).

6.5 **Ministries and government.**
- One ID per ministry per country: its ROR record if one exists in that country; OTHERWISE one LOCAL ID named "Ministry of <portfolio>, <country>". The ROR name is kept even if the ministry has since been renamed.
- Same ministry = same country and same main portfolio; spelling, language, additions ("…and Wellness"), renaming, merging or splitting do not create a new ministry.
- Departments, directorates, programmes and laboratories of a ministry roll up to the ministry.
- State and provincial ministries and departments are separate organisations, one ID each (e.g. "Kaduna State Ministry of Health"). Somaliland is treated like a state.
- Statutory agencies, regulators, commissions, boards, councils and local governments (county, district, municipal) are organisations in their own right, one ID each.
- Central banks follow the ministry rules. Church "ministries" are COMPANY_OR_NGO.

6.6 **Institutions in their own right** (not rolled up): nursing, health and teacher-training colleges (unless named as part of a university); colleges run by a hospital or by a company; affiliated colleges; research institutes of a national research council that have their own ROR record. A research-council institute without its own ROR record carries the council's ROR ID with its own name, like a campus.

## 7. LOCAL IDs

7.1 **When issued.** IF an organisation is confirmed to exist (its own website, an official register, or a reliable news or reference page) AND it has no ROR record THEN it gets a LOCAL ID, whatever its type and whatever the number of learners. The source goes in the `local IDs` sheet.

7.2 **Before issuing**, the name is compared with ROR (step 2–5 and step 7) and with the existing LOCAL IDs of the same country (step 8.1). IF a match exists THEN that ID is used.

7.3 **One organisation, one LOCAL ID.** All user-entered names of the same organisation get the same LOCAL ID. A network active in several countries keeps one LOCAL ID (e.g. Welthungerhilfe for Liberia and Sierra Leone).

7.4 **Name.** The organisation's own current name as written on its website or in the official source (full name, not an acronym), e.g. "Evangel University, Okpoto".

7.5 **Numbering and retirement.** LOCAL IDs are numbered LOCAL-0001 upwards and are permanent (`local_ids_fixed.csv`). A LOCAL ID is retired when it becomes superfluous: the organisation turns out to have a ROR record, or it duplicates another LOCAL ID. Its rows move to the ROR ID or to the older LOCAL ID. A retired number is never reused. Retired LOCAL IDs are listed in the `retired local IDs` sheet.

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

- All steps are code: `run_all.sh` runs the scripts in order, from cleaning (step1.py) to the final output (`step30_finalise.py`: org_type per organisation, coded-name conventions, rule codes; `step31_workbook.py`: the workbook).
- Manual input is limited to: web search results with their sources (`research.csv`, `decisions_*.csv`, `search_results_16oct.csv`), the client decisions (`settings.json`, `decisions_client_unis_16oct.csv`), and human-review case decisions (`human_review_17oct.csv`). A re-run needs no new searches.
- Human-review case decisions apply only to the named rows. They are not rules and are never applied to new names.
- New answers: run the same code. New user-entered names go through steps 1–8; only rows that end uncoded need a web search (step 7).

## 10. Client decisions for named organisations

These are applied by code to the user-entered names listed in `settings.json`:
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
