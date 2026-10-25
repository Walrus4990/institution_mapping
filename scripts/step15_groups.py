"""Step 15: similar uncoded spellings grouped (step 14), checked against ROR and searched online (16 Oct 2026).
Each decision names the exact raw spellings (+ country) it applies to. New local IDs are appended to the
register; searches go to the research log.
Usage: step15_groups.py MAPPING_CSV ROR_DIR SCRIPTS_DIR OUT_CSV"""
import sys
import pandas as pd
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

M, ROR, SCR, OUT = sys.argv[1:5]
m = pd.read_csv(M, keep_default_na=False, dtype={"institution_id": str})
o = pd.read_csv(f"{ROR}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
DATE = "2026-10-16"
# LOCAL-0070 (CSIR-Water Research Institute) was issued in v5 and retired: it is recorded as retired in local_ids.csv

# decisions (ledger batch groups_16oct): one ledger row per user-entered name; rows of one group share 'extra' (group n)
_g = common.present(common.ledger("groups_16oct"), m, "groups_16oct")
D = []
for _, grp in _g.groupby("extra", sort=False):
    r0 = grp.iloc[0]
    D.append((grp.raw_institution.tolist(), r0.country, r0.target, r0.org_type, r0["name"], r0.source or r0.note))

TYPE = common.ROR_TYPE
canon, typ = common.coded_lookups(m)
REG = common.Register(f"{SCR}/local_ids.csv")
log = []
m["group_16_oct"] = ""
for raws, cc, target, otype, cname, src in D:
    idx = m[m.raw_institution.isin(raws) & (m.country == cc)].index
    assert len(idx) == len(raws), (raws, len(idx))
    if target.startswith("NAME:"):
        rid, name, kind = "", target[5:], ""
    elif target.startswith("LOCAL:"):
        name = target[6:]
        rid = REG.issue(name, cc, source=src, any_country=True)
        kind = "LOCAL"
    else:
        rid, kind = target, "ROR"
        name = cname or canon.get(rid) or o.at[rid, "display_name"]
        if not otype:
            otype = typ.get(rid) or next((TYPE[t] for t in o.at[rid, "types"].split(";") if t in TYPE), "")
    for i in idx:
        m.at[i, "institution_id"] = rid; m.at[i, "id_kind"] = kind; m.at[i, "canonical_name"] = name
        m.at[i, "org_type"] = otype or m.at[i, "org_type"]
        m.at[i, "status"] = "final" if rid else "uncoded"
        m.at[i, "ror_url"] = f"https://ror.org/{rid}" if kind == "ROR" else ""
        m.at[i, "rule"] = "16 Oct grouping: " + ("ROR" if kind == "ROR" else "local ID (verified, 2+ learners)" if kind else "spelling aligned, not verified")
        m.at[i, "group_16_oct"] = "yes"
    log.append(dict(clean=" | ".join(raws), outcome=kind or "NOT_FOUND", ror_id=rid if kind == "ROR" else "", name=name, country=cc,
                    org_type=otype, evidence="web-searched" if src.startswith("http") or "not found" in src else "ROR lookup",
                    source=src if src.startswith("http") else "", note="" if src.startswith("http") else src, date=DATE))
REG.save(OUT.replace(".csv", "_new_local_ids.csv"))
m.to_csv(OUT, index=False)
pd.DataFrame(log).to_csv(OUT.replace(".csv", "_research_16oct.csv"), index=False)
g = m[m.group_16_oct == "yes"]
print("rows changed", len(g), "| learners", g.learners.sum(), "| new local IDs", len(REG.new))
print(g.groupby("id_kind").learners.sum().to_dict())
