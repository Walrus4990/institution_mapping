"""Step 21: name fixes after the university pass (16 Oct): teaching hospitals carry "<university> Teaching Hospital".
Usage: step21_name_fixes.py MAPPING_CSV OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common
M, OUT = sys.argv[1:3]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
FIX = {(r.raw_institution, r.country): r["name"] for _, r in common.present(common.ledger("name_fixes_16oct_b"), m, "name_fixes_16oct_b").iterrows()}   # rule 6.3 (ledger)
for (raw, cc), name in FIX.items():
    idx = m[(m.raw_institution == raw) & (m.country == cc)].index
    assert len(idx) == 1, raw
    m.at[idx[0], "canonical_name"] = name
m.to_csv(OUT, index=False)
