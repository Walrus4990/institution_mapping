# Notes to the institution mapping process

Running list of what the M&E pipeline needs to tell the institution mapping process, and what it needs from them. The pipeline team does not edit the mapping process's files (rulebook, code, workbook); changes to those go through this note.

Status: draft, not yet sent. Started 23 Oct 2026.

---

## 1. Proposed change: the pipeline will ignore spelling differences when it looks up an answer

**Today.** The pipeline looks up each learner's institution answer in the mapping workbook by its exact text (capitals, accents, punctuation and spaces all count) and the learner's country. Each spelling must therefore be coded separately. "Tanzania institute of accountancy" (244 learners) is uncoded although another spelling of the same name is coded.

**Proposed.** The pipeline normalises both the answer and the mapping's `raw_institution` before comparing them, with the same rule it already uses for matching learner names:

1. lower case;
2. accents removed (é → e, ñ → n);
3. punctuation removed (`. , ; : ' " ! ? ( ) [ ] { } / \ - _ @ # $ % ^ & * + = < > | ~` and backtick);
4. spaces trimmed, and runs of spaces cut to one.

Example: "St. Xavier's College", "St Xavier's College" and "st xaviers college" all become `st xaviers college`. The country must still match.

**Effect, tested offline on 23 Oct** (mapping of 22 Oct against the run 2 unmapped list):

- 801 of the 922 unmapped answers (1,519 of 1,648 learner answers) would find a mapping row. The other 121 are new texts and need coding as usual.
- In the mapping itself, 844 texts share a normalised form with another text. Today each of these spellings has to be coded separately.
- 4 of those groups carry different codes, so normalising would make them clash. See section 2.

**Should the mapping process supply only lower-case spellings without special characters?** No. The pipeline normalises both sides itself when it looks an answer up. The mapping can keep the text as typed, which stays readable and shows what learners actually wrote.

## 2. What we need from the mapping process

1. **Add the normalisation rule (section 1) to the rulebook** (`institution_mapping_rulebook_v23_draft.md`), so variants are grouped the same way on both sides.
2. **One code per normalised text and country.** Two spellings that normalise alike must carry the same `institution_id` and status.
3. **Settle these 4 clashes first** (workbook `institution_mapping_2026-10-22.xlsx`):

   | Country | Spellings | Codes |
   |---|---|---|
   | MW | "St Anne's Community Hospital" / "St. Anne's Community Hospital" | LOCAL-0238 (coding complete) / none (not identified) |
   | NP | "Bharatpur Eye Hospital" / ".Bharatpur Eye Hospital" | 00ck9qk95, Nepal Netra Jyoti Sangh (coding complete) / LOCAL-0833, Bharatpur Eye Hospital (coding complete) |
   | NP | "St Xavier's College" / "St. Xavier's College" | LOCAL-0068 (coding complete) / none (not identified) |
   | UG | "Geospatial Research Forum GRF" / "Geospatial Research Forum (GRF)" | LOCAL-0589 (coding complete) / none (not identified) |

   Until they are settled, the pipeline will take one of the two rows and log a warning naming the clash.

## 3. What the pipeline can offer them (optional)

- An unmapped export grouped by normalised text, one row per group with example spellings and the learner count. Their list would shrink, since today every spelling is a separate row.

## 4. Open questions for them

- None yet.
