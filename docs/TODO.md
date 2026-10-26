# Next steps

## 1. Draft the judgement-call list automatically

The weak point: the judgement-call list (`codes_to_check_vNN.csv`, `HIL.md` step 4) is put together by hand. No
code produces it today, so what reaches the person in the loop depends on the operator's care. The v24 list was
assembled that way, and the four flags on it worked as intended. To make it repeatable, add a step that writes a
draft list automatically, for example:
- acronym matches;
- roll-ups to a record in another country (programmes, networks, country offices);
- NGO-run hospitals and other organisations that might belong to their owner.

The operator would then only review the draft before it goes to the person in the loop.

## 2. Use LOCAL names inside longer answers

Rule 7.6 matches an answer to a LOCAL ID when the answer is exactly the ID's name. ROR names are also found inside
longer answers ("Department of X, <university>", step 3). Doing the same for LOCAL names would treat the two
registries fully alike. In v26 no not-identified answer contains a LOCAL name of three or more words, so this is
for future batches.

## 3. The learner's city in the input

Ask the M&E pipeline for one complete list of every free-text institution answer from all sources, with the
learner's country and, where available, the learner's city. Feed it back as the next batch in `input/`.

What it is for:
- Choosing between organisations with the same name in one country (5.4, 7.6). The learner's city is evidence
  for which one is meant, though not proof: it is where the learner is, not necessarily where the organisation is.
- Naming LOCAL IDs that share a name with a ROR record ("St. Mary's Hospital, Mumias", rule 7.4), and an optional
  `city` column in the LOCAL register, so that rule 8.1 can name LOCAL IDs as it names ROR IDs.

Needed in the code: a `city` column carried from the input through the mapping's working files (not the delivered
`mapping` sheet, whose columns the pipeline reads), and used by the rules above.
