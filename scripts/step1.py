import html, re, sys, unicodedata
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

RAW, ROR_DIR, OUT = sys.argv[1:4]
import norhed

clean = common.clean

# Raw names (work on a copy in memory; original untouched)
u = pd.read_csv(RAW, encoding="utf-8-sig", dtype={"raw institution": str, "country": str}, keep_default_na=False)
u = u.rename(columns={"raw institution": "raw"})
# v23: the input may hold several sources (column `source`): one row per user-entered name and country, learners summed
u["raw"] = u["raw"].str.strip()
# Step 0 (rulebook, 22 Oct 2026): personal data is removed in memory, before any file is written. Only the count
# is reported; the removed text is not written anywhere.
import json
PD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json"), encoding="utf-8"))["personal_data"]
_pd = u["raw"].map(lambda s: common.personal_data(s, PD)) != ""
print(f"step 0: answers removed as personal data: {int(_pd.sum())} rows, {int(u.loc[_pd, 'learners'].astype(int).sum())} learners")
u = u[~_pd]
u = u[u["raw"] != ""].groupby(["raw", "country"], as_index=False, sort=False)["learners"].sum()
u["clean"] = u["raw"].map(clean)
u.to_csv(f"{OUT}/raw_with_clean.csv", index=False)

# per clean spelling
def top_raw(g):
    # most learners; ties by the text itself (v24: was input order, so the result depended on the order of raw.csv)
    return g.sort_values(["learners", "raw"], ascending=[False, True], kind="stable")["raw"].iloc[0]
agg = u.groupby("clean").apply(lambda g: pd.Series({
    "user_count": g["learners"].sum(),
    "user_countries": ";".join(g.groupby("country")["learners"].sum().sort_values(ascending=False, kind="stable").index),
    "example_raw_spelling": top_raw(g),
    "n_raw_variants": g["raw"].nunique(),
}), include_groups=False).reset_index().sort_values("user_count", ascending=False, kind="stable")
agg.to_csv(f"{OUT}/spellings.csv", index=False)

# per clean spelling + country (needed for country-aware matching later)
sc = u.groupby(["clean", "country"], as_index=False)["learners"].sum()
sc.to_csv(f"{OUT}/spelling_country.csv", index=False)

# ROR names cleaned the same way
o = pd.read_csv(f"{ROR_DIR}/ror_orgs.csv", dtype=str, keep_default_na=False)
n = pd.read_csv(f"{ROR_DIR}/ror_names.csv", dtype=str, keep_default_na=False)
n["clean"] = n["name"].map(clean)
n = n.merge(o[["ror_id", "status", "country", "country_code", "city"]], on="ror_id", how="left")
n.to_csv(f"{OUT}/ror_names_clean.csv", index=False)

# NORHED partners; local IDs for those not in ROR
x = norhed.table()          # v23: hardcoded list (was read from NORHED_partners_ROR_matching.xlsx)
miss = x["ror_id"] == ""
x.to_csv(f"{OUT}/norhed.csv", index=False)

print("total rows", len(u), "| learners", u["learners"].sum())
print("distinct raw", u["raw"].nunique(), "| distinct clean", len(agg), "| blank clean", (agg["clean"] == "").sum())
print(agg.head(20)[["clean", "user_count", "user_countries", "n_raw_variants"]].to_string(index=False))
print("\nLOCAL IDs:\n", x.loc[miss, ["institution_id", "institution_name", "country"]].to_string(index=False))
print("\nmerged by cleaning (random):")
mv = agg[agg.n_raw_variants > 1].sample(12, random_state=1)
for c in mv["clean"]:
    print(" ", list(u.loc[u.clean == c, "raw"].unique())[:4], "->", c)
