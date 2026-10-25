"""Writes the list of spellings the rules engine (step 7) decides: full_input.csv (clean, force_type, source).
Was a frozen hand-made file; it is three lists from the earlier steps:
  review        every spelling that went to the fuzzy step (step 5 candidates: unmatched after step 4 + review flags of steps 2-3)
  step4         named organisations step 4 typed by keyword (HOSPITAL, GOVERNMENT, COMPANY_OR_NGO), except generic answers
  step3 partial spellings matched in step 3 for some of their countries only
Usage: make_engine_input.py WORKDIR SETTINGS_JSON OUT_CSV"""
import json, sys
import pandas as pd
W, SET, OUT = sys.argv[1:4]
S = json.load(open(SET))
rd = lambda f: pd.read_csv(f"{W}/{f}", keep_default_na=False, dtype=str)
cand, c4, m3 = rd("candidates_step5.csv"), rd("codes_step4.csv"), rd("matched_step3.csv")
generic = set(S["generic_keep_type_no_name"])
rows = [dict(clean=c, force_type="", source="review") for c in cand.clean]
rows += [dict(clean=r.clean, force_type=r.code, source="step4") for r in c4.itertuples(index=False)
         if r.code in ("HOSPITAL", "GOVERNMENT", "COMPANY_OR_NGO") and r.clean not in generic]
done = {r["clean"] for r in rows}
rows += [dict(clean=c, force_type="", source="step3 partial") for c in dict.fromkeys(m3[m3.country != ""].clean) if c not in done]
pd.DataFrame(rows).to_csv(OUT, index=False)
print("engine input:", pd.DataFrame(rows).source.value_counts().to_dict())
