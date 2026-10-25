"""Before any web search: which answers of a raw-names file are already decided, or already searched?
Usage: python3 -I check_against_ledger.py RAW_NAMES_CSV LEDGER_CSV [MAPPING_FINAL_CSV] OUT_CSV
  RAW_NAMES_CSV      columns 'raw institution', 'country', 'learners' (as uni names.csv)
  LEDGER_CSV         scripts/ledger.csv
  MAPPING_FINAL_CSV  optional: mapping_final.csv of a run on this file, to list only rows that ended uncoded
Each row gets `ledger_status`:
  same_country   a decision for this user-entered name (or its cleaned spelling) and this country exists: do NOT search again
  other_country  a decision exists for a learner in another country: read it before searching (same organisation?)
  not_in_ledger  never decided: search only if the run leaves it uncoded
Matching uses step 1's cleaning (case, accents, '&', trailing dots), so spelling variants that clean the same match."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import common
import pandas as pd

args = sys.argv[1:]
RAW, LEDGER, OUT = args[0], args[1], args[-1]
MAP = args[2] if len(args) == 4 else None
raw = pd.read_csv(RAW, encoding="utf-8-sig", keep_default_na=False, dtype=str).rename(columns={"raw institution": "raw_institution"})
led = pd.read_csv(LEDGER, keep_default_na=False, dtype=str)
led["k"] = [common.clean(r) if r else c for r, c in zip(led.raw_institution, led.clean)]
raw["k"] = raw.raw_institution.map(common.clean)
last = led.groupby(["k", "country"]).agg(decisions=("id", "size"), last_decision=("target", "last"), last_batch=("batch", "last"),
                                         last_rationale=("rationale_type", "last")).reset_index()
anyc = led.groupby("k").country.agg(lambda s: ";".join(sorted(set(s) - {""}))).rename("decided_for_countries").reset_index()
star = set(led.k[led.country.isin(["", "*"])])          # decisions that apply to a spelling in every country
out = raw.merge(last, on=["k", "country"], how="left").merge(anyc, on="k", how="left").fillna("")
out["ledger_status"] = ["same_country" if d or k in star else ("other_country" if c else "not_in_ledger")
                        for d, k, c in zip(out.decisions, out.k, out.decided_for_countries)]
if MAP:
    f = pd.read_csv(MAP, keep_default_na=False, dtype=str)[["raw_institution", "country", "status", "rule"]]
    out = out.merge(f, on=["raw_institution", "country"], how="left")
    out["needs_search"] = (out.status == "uncoded") & (out.ledger_status == "not_in_ledger")
out.drop(columns="k").to_csv(OUT, index=False)
print(out.ledger_status.value_counts().to_dict(), "| needs a search:", int(out.needs_search.sum()) if MAP else "(give MAPPING_FINAL_CSV)")
