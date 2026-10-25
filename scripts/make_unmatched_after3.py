"""Writes unmatched_after3.csv (input to step 4): all spellings not matched or flagged in steps 2-3.
This is the inline snippet run on 13 Oct between step 3 and step 4, saved as a script.
Usage: python3 make_unmatched_after3.py WORKDIR"""
import sys
import pandas as pd
W = sys.argv[1]
sp = pd.read_csv(f"{W}/spellings.csv", keep_default_na=False)
done = set()
for f in ["matched_step2", "matched_step3", "review_flags_step2", "review_flags_step3"]:
    done |= set(pd.read_csv(f"{W}/{f}.csv", keep_default_na=False).clean)
sp[~sp.clean.isin(done)].to_csv(f"{W}/unmatched_after3.csv", index=False)
