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
