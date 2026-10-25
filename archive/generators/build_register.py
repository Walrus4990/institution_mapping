"""One-off (to-do 5): build local_ids.csv, the permanent LOCAL ID register, from what exists today.
Sources: the v20 register (610 IDs, retirements written as text), v21's 'local IDs' and 'retired local IDs' sheets
(names, countries, sources, replacements; adds LOCAL-0611..0614), the NORHED file (LOCAL-0001..0005), and the
issue files of a full run (the names retired IDs were issued under).
Usage: build_register.py V20_REGISTER V21_XLSX NORHED_XLSX RUN_DIR OUT_CSV"""
import glob, re, sys
import pandas as pd
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "new", "scripts"))
import common

REG, V21, NORHED, RUN, OUT = sys.argv[1:6]
reg = pd.read_csv(REG, keep_default_na=False, dtype=str)
v = pd.read_excel(V21, sheet_name=None, keep_default_na=False, dtype=str)
loc = v["local IDs"].set_index("local_id")
ret = v["retired local IDs"].set_index("local_id")
# names under which IDs were issued during a run (new-ID files of every step)
issued = {}
for f in sorted(glob.glob(f"{RUN}/*_new_local_ids.csv")):
    d = pd.read_csv(f, keep_default_na=False, dtype=str)
    for r in d.itertuples(index=False):
        issued.setdefault(r.local_id, (r.name, r.country, getattr(r, "source", "")))
nh = pd.read_excel(NORHED)
nh = nh[nh.ror_id.isna()].reset_index(drop=True)
cc_of = {"Ethiopia": "ET", "Tanzania": "TZ", "Uganda": "UG"}
norhed = {f"LOCAL-{i + 1:04d}": (r.institution_name, cc_of[r.country]) for i, r in nh.iterrows()}
# names of IDs retired before they reached any issue file (from the scripts' own comments)
OLD = {"LOCAL-0006": "Ministry of Health, Cameroon", "LOCAL-0008": "Ministry of Health, Nigeria",
       "LOCAL-0070": "CSIR – Water Research Institute",
       "LOCAL-0075": "Ministry of Fisheries and Livestock, Zambia", "LOCAL-0076": "Ministry of Agriculture, Irrigation and Water Development, Malawi",
       "LOCAL-0147": "Rift Valley National Polytechnic"}

rows = []
for r in reg.itertuples(index=False):
    i, nk, cc = r.local_id, r.name_key, r.country
    if i in ret.index:
        name = issued.get(i, (None,))[0] or OLD.get(i)
        if not name:   # retired before 16 Oct with its old name in the text: 'retired - <name> (now ...)'
            m = re.match(r"retired - (.*?) \(", nk); name = m.group(1) if m else ""
        assert name, i
        rows.append(dict(local_id=i, name=name, country=cc or issued.get(i, ("", "", ""))[1], status="retired",
                         replaced_by=ret.at[i, "replaced by"], reason=ret.at[i, "reason"],
                         source=issued.get(i, ("", "", ""))[2]))
    elif i in loc.index:
        rows.append(dict(local_id=i, name=loc.at[i, "name"], country=loc.at[i, "country"] or cc, status="active",
                         replaced_by="", reason="", source=loc.at[i, "source"]))
    else:
        n, c = norhed[i]
        rows.append(dict(local_id=i, name=n, country=c, status="active", replaced_by="", reason="",
                         source="NORHED partner file (not in ROR); no learner uses it yet"))
for i in loc.index:   # v21 additions
    if i not in set(reg.local_id):
        rows.append(dict(local_id=i, name=loc.at[i, "name"], country=loc.at[i, "country"], status="active",
                         replaced_by="", reason="", source=loc.at[i, "source"]))
out = pd.DataFrame(rows).sort_values("local_id")
out.insert(2, "name_key", out.name.map(common.key))
assert out.local_id.is_unique
act = out[out.status == "active"]
assert not act.duplicated(["name_key", "country"]).any()
out.to_csv(OUT, index=False)
print(len(out), "IDs |", out.status.value_counts().to_dict(), "| max", out.local_id.max(),
      "| active without country", int((act.country == "").sum()))
