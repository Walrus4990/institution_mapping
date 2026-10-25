"""Writes the three frozen 14-15 Oct research views the rules engine reads (research.csv, research_deepdive.csv,
decisions_expected.csv) and the validation list (validation_cleans.csv) from ledger.csv. They are views: the ledger is the only place these decisions are kept.
Usage: export_ledger.py RULES_DIR"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I does not add the script folder
import common

R = sys.argv[1]
r = common.ledger("research_14oct")
r.rename(columns={"target": "outcome", "org_country": "country_"}).assign(country=lambda d: d.country_)[
    ["clean", "ror_id", "name", "country", "org_type", "evidence", "source", "note", "outcome", "date"]].to_csv(f"{R}/research.csv", index=False)
d = common.ledger("deepdive_15oct")
d.rename(columns={"target": "outcome"}).assign(country=lambda x: x.org_country)[
    ["clean", "outcome", "ror_id", "name", "country", "org_type", "evidence", "source", "note", "date"]].to_csv(f"{R}/research_deepdive.csv", index=False)
e = common.ledger("reviewer_14oct")
e.rename(columns={"note": "decision", "target": "exp_kind", "ror_id": "exp_id", "org_type": "exp_type"})[
    ["clean", "country", "decision", "exp_kind", "exp_id", "exp_type"]].to_csv(f"{R}/decisions_expected.csv", index=False)
# the spellings the reviewer decided on 14 Oct: the rules engine is validated against them (validate.py)
import pandas as pd
pd.DataFrame({"clean": list(dict.fromkeys(e.clean))}).to_csv(f"{R}/validation_cleans.csv", index=False)
print("research views and validation list written from the ledger")
