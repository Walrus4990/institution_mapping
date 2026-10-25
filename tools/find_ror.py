"""Looks up ROR records by words (for a web search): prints id, name, city, country, types and status.

Usage: python tools/find_ror.py OUT_DIR/work ROR_DIR 'search words|CC' ...   (CC optional; reads a run's
ror_names_clean.csv, so every word matches as the rules see it)
"""

import re
import sys
import pandas as pd

W, ROR_DIR = sys.argv[1:3]
rn = pd.read_csv(f"{W}/ror_names_clean.csv", dtype=str, keep_default_na=False)
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
rn["key"] = rn.clean.str.replace(r"[^0-9a-z]+", " ", regex=True)
for q in sys.argv[3:]:
    words, _, cc = q.partition("|")
    m = rn
    for w in words.lower().split():
        m = m[m.key.str.contains(r"\b" + re.escape(w), regex=True)]
    if cc:
        m = m[m.country_code == cc]
    ids = list(dict.fromkeys(m.ror_id))[:6]
    print(f"# {q}")
    for i in ids:
        r = o.loc[i]
        print(f"   {i} | {r.display_name} | {r.city}, {r.country_code} | {r.types} | {r.status}")
