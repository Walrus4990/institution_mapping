"""Regression test: compare a delivered workbook (or mapping CSV) with a reference workbook, row by row.
Usage: python3 -I compare.py CANDIDATE(.xlsx|.csv) REFERENCE.xlsx [ALLOWED_DIFFS.csv]
Rows are matched on (raw_institution, country) and position. Compared columns: everything the client sees.
ALLOWED_DIFFS.csv (optional): raw_institution,country,column -> differences listed there are expected (logged), not failures.
Exit code 0 = identical apart from allowed differences; 1 = unexpected differences (printed)."""
import sys
import pandas as pd

CAND, REF = sys.argv[1:3]
ARGS = [a for a in sys.argv[3:] if a != "-v"]
ALLOW = ARGS[0] if ARGS else None
COLS = ["canonical_name", "institution_id", "id_kind", "ror_url", "org_type", "status", "rule", "rule_description", "evidence", "norhed_partner", "ror_parent_ids"]


def load(p):
    if p.endswith(".csv"):
        return {"mapping": pd.read_csv(p, keep_default_na=False, dtype=str)}
    return pd.read_excel(p, sheet_name=None, keep_default_na=False, dtype=str)


c, r = load(CAND), load(REF)
a, b = c["mapping"], r["mapping"]
fail = 0
ka, kb = list(zip(a.raw_institution, a.country)), list(zip(b.raw_institution, b.country))
if len(a) != len(b) or set(ka) != set(kb):
    print("FAIL: rows differ", len(a), len(b), "| only in candidate", len(set(ka) - set(kb)), "| only in reference", len(set(kb) - set(ka)))
    sys.exit(1)
if ka != kb:   # same rows in another order (the order of raw.csv): compare row by row on (raw_institution, country)
    print("rows in another order: matched on (raw_institution, country)")
    b = b.set_index(["raw_institution", "country"]).loc[ka].reset_index()
allowed = set()
if ALLOW:
    al = pd.read_csv(ALLOW, keep_default_na=False, dtype=str)
    allowed = set(zip(al.raw_institution, al.country, al.column))
cols = [x for x in COLS if x in a.columns and x in b.columns]
diffs = []
for col in cols:
    for i in a.index[a[col].values != b[col].values]:
        k = (a.at[i, "raw_institution"], a.at[i, "country"], col)
        diffs.append(dict(row=i, raw_institution=k[0], country=k[1], column=col, candidate=a.at[i, col], reference=b.at[i, col],
                          allowed=k in allowed or (k[0], k[1], "*") in allowed))
d = pd.DataFrame(diffs, columns=["row", "raw_institution", "country", "column", "candidate", "reference", "allowed"])
unexp = d[~d.allowed] if len(d) else d
print(f"mapping: {len(a)} rows | differing cells {len(d)} (allowed {int(d.allowed.sum()) if len(d) else 0}, unexpected {len(unexp)})")
if len(unexp):
    print(unexp.groupby("column").size().to_string())
    print(unexp.head(40).to_string(max_colwidth=60))
    fail = 1
# other sheets: compare as sets of rows (order-free)
for sh in ["local IDs", "retired local IDs", "organisations"]:
    if sh in c and sh in r:
        x = set(map(tuple, c[sh].astype(str).values)); y = set(map(tuple, r[sh].astype(str).values))
        print(f"{sh}: candidate {len(c[sh])} rows, reference {len(r[sh])} | only in candidate {len(x - y)}, only in reference {len(y - x)}")
        if (x - y or y - x) and "-v" in sys.argv:
            for t in sorted(x - y)[:10]: print("   +", t)
            for t in sorted(y - x)[:10]: print("   -", t)
if len(d):
    import os
    d.to_csv(os.path.basename(CAND).rsplit(".", 1)[0] + "_diff.csv", index=False)   # written to the current folder, never next to an input
print("RESULT:", "FAIL" if fail else "PASS")
sys.exit(fail)
