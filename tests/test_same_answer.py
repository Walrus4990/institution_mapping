"""Test of rulebook 3.6 (same answer, same code) as widened on 25 Oct 2026: the pipeline key and the grouping.
Usage: python3 -I tests/test_same_answer.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import common
import pandas as pd

KEY = {"St. Xavier's College": "st xaviers college", "St Xavier's College": "st xaviers college",       # pipeline note, 23 Oct
       "st xaviers college": "st xaviers college", "Université  de Lomé": "universite de lome",
       ".Bharatpur Eye Hospital": "bharatpur eye hospital", "Geospatial Research Forum (GRF)": "geospatial research forum grf",
       "A & B": "a b", "  Tanzania institute of accountancy ": "tanzania institute of accountancy"}
bad = [f"key {s!r}: {common.pipeline_key(s)!r} != {k!r}" for s, k in KEY.items() if common.pipeline_key(s) != k]
m = pd.DataFrame({"raw_institution": ["St. Xavier's College", "St Xavier's College", "St Xavier's College", "A & B", "A and B", "A B", "Other"],
                  "country": ["NP", "NP", "IN", "GH", "GH", "GH", "GH"]})
g = common.same_answer_groups(m).tolist()
expect = [(0, 1, True), (0, 2, False),   # same key, other country: not the same answer
          (3, 4, True),                  # clean: & -> and
          (3, 5, True),                  # pipeline key: & removed
          (4, 5, True),                  # through the chain 4-3-5
          (5, 6, False)]
bad += [f"group rows {a},{b}: expected {'same' if s else 'different'}" for a, b, s in expect if (g[a] == g[b]) != s]
print("\n".join(bad) or f"OK: {len(KEY)} keys, {len(expect)} groupings")
sys.exit(1 if bad else 0)
