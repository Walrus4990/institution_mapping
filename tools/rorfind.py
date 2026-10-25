"""look up ROR records: each argument is 'search words|CC' (CC optional); prints id, name, city, country, types"""
import re, sys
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
        print(f"   {i} | {o.at[i,'display_name']} | {o.at[i,'city']}, {o.at[i,'country_code']} | {o.at[i,'types']} | {o.at[i,'status']}")
